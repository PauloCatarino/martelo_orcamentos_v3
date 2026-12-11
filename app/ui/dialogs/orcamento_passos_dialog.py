"""Janela «Configurar 3D» (antes «Montar por passos»): desenho 3D e preço à vista.

Abre numa janela independente, sem pai, com o seu botão na barra de tarefas, para o
utilizador continuar a usar o Martelo com ela aberta ao lado (uma por orçamento).

O ecrã é uma página local (``app/ui/assets/passos``) e só guarda escolhas. Tudo o
que tem a ver com dados passa por aqui: cada pedido da página corre fora da
thread da janela e a resposta volta por sinal.
"""

from __future__ import annotations

import base64
import json
import threading
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import (
    QBuffer,
    QEvent,
    QEventLoop,
    QIODevice,
    QObject,
    QRunnable,
    Qt,
    QThreadPool,
    QTimer,
    QUrl,
    Signal,
    Slot,
)
from PySide6.QtGui import QImage, QPainter, QTransform
from PySide6.QtWidgets import QDialog, QLabel, QMessageBox, QVBoxLayout

from app.core import diario_bordo
from app.core.session import app_session
from app.db.session import SessionLocal
from app.repositories.def_modulo_repository import DefModuloRepository
from app.services import desenho_ia_service, desenho_local_service
from app.services import orcamento_passos_dados_service as dados_passos
from app.services.configurador_service import ConfiguradorService, ItemAlteradoNoCusteio
from app.services.orcamento_passos_service import OrcamentoPassosService

PAGINA = Path(__file__).resolve().parents[1] / "assets" / "passos" / "passos.html"
#: Ecrã novo do configurador 3D (gerado a partir do simulador; ver o cabeçalho dos ficheiros).
PAGINA_3D = Path(__file__).resolve().parents[1] / "assets" / "configurador" / "index.html"


class PedidosPassos:
    """Answers each request of the page (no widgets here: runs in a worker)."""

    def __init__(self, engine, orcamento_versao_id: int, user_id: int | None) -> None:
        self.engine = engine
        self.versao_id = orcamento_versao_id
        self.user_id = user_id
        self.servico = OrcamentoPassosService(engine)
        self.rascunho = dados_passos.caminho_rascunho(
            engine.url.database or "", orcamento_versao_id
        )
        self.configurador = ConfiguradorService(engine)
        #: Rascunho do ecrã 3D novo: o projeto inteiro do configurador, por orçamento.
        self.rascunho_3d = self.rascunho.with_name(self.rascunho.stem + "_3d.json")
        #: Os modelos que o utilizador grava («Gravar na biblioteca»): um ficheiro por computador,
        #: comum a todos os orçamentos (o navegador interno não guarda nada entre sessões).
        self.biblioteca_3d = self.rascunho.with_name("configurador_biblioteca.json")
        #: Só se abrem ficheiros que a própria listagem mostrou.
        self._desenhos: set[str] = set()
        #: A leitura no PC demora minutos: diz em que ponto vai e pára se fecharem.
        self.progresso: Callable[[str], None] = lambda _texto: None
        self.fechada = False

    def responder(self, acao: str, dados: dict):
        acoes: dict[str, Callable[[dict], object]] = {
            "inicio": self._inicio,
            "simular": self._simular,
            "criar": self._criar,
            "item": self._item,
            "valueset": self._valueset,
            "modelo": self._modelo,
            "materias": self._materias,
            "imagem_modulo": self._imagem_modulo,
            "desenhos": self._listar_desenhos,
            "pagina": self._pagina,
            "guardar": self._guardar,
            "ia_estado": lambda _dados: desenho_ia_service.estado(),
            "ia_chave": self._ia_chave,
            "ia_ler": self._ia_ler,
            "cfg_inicio": self._cfg_inicio,
            "cfg_simular": self._cfg_simular,
            "cfg_criar": self._cfg_criar,
            "cfg_guardar": self._cfg_guardar,
            "cfg_atualizar": self._cfg_atualizar,
        }
        return acoes[acao](dados)

    def _inicio(self, _dados: dict) -> dict:
        with SessionLocal() as session:
            saida = dados_passos.dados_iniciais(session, self.versao_id, self.user_id)
        saida["rascunho"] = dados_passos.ler_rascunho(self.rascunho)
        return saida

    # ---- ecrã 3D novo (configurador) --------------------------------------
    def _cfg_inicio(self, _dados: dict) -> dict:
        with SessionLocal() as session:
            saida = dados_passos.dados_configurador(session, self.versao_id)
            itens = dados_passos.itens_para_configurador(session, self.versao_id)
            saida["vs"] = dados_passos.valueset_simples(session, self.versao_id)
            saida["modulos"] = dados_passos.modulos_para_configurador(session, self.user_id)
            saida["maquinas"] = dados_passos.maquinas_para_configurador(session)
            for item in itens:
                # ValueSet do item: só o que é diferente do orçamento (quase sempre nada)
                do_item = dados_passos.valueset_simples_do_item(session, item["id"])
                item["vs"] = {
                    chave: ref for chave, ref in do_item.items() if saida["vs"].get(chave) != ref
                }
        for item in itens:
            # desenho guardado com o item (só os feitos no configurador 3D o têm)
            desenho = self.configurador.ler(item["id"])
            item["desenho"] = (desenho or {}).get("desenho")
        saida["itens"] = itens
        saida["rascunho"] = dados_passos.ler_rascunho(self.rascunho_3d)
        saida["biblioteca"] = (dados_passos.ler_rascunho(self.biblioteca_3d) or {}).get("modelos")
        saida["pedido"] = dados_passos.pedido_do_rascunho(
            dados_passos.ler_rascunho(self.rascunho)
        )
        return saida

    def _cfg_simular(self, dados: dict) -> dict:
        return _resposta(self.configurador.simular(self.versao_id, dados["config"]))

    def _cfg_criar(self, dados: dict) -> dict:
        config = dados["config"]
        montado = self.configurador.criar(self.versao_id, config)
        diario_bordo.registar_acao(
            "Configurar 3D: item criado", f"versão {self.versao_id}, {config.get('nome')}"
        )
        saida = _resposta(montado)
        saida["desenho_guardado"] = self.configurador.ler(montado.item_id) is not None
        return saida

    def _cfg_atualizar(self, dados: dict) -> dict:
        config = dados["config"]
        try:
            montado = self.configurador.atualizar(
                self.versao_id, int(dados["item_id"]), config, forcar=bool(dados.get("forcar"))
            )
        except ItemAlteradoNoCusteio as aviso:
            return {"alterado": str(aviso)}
        diario_bordo.registar_acao(
            "Configurar 3D: item atualizado", f"versão {self.versao_id}, {config.get('nome')}"
        )
        return _resposta(montado)

    def _cfg_guardar(self, dados: dict) -> bool:
        if dados.get("projeto"):
            dados_passos.guardar_rascunho(self.rascunho_3d, {"projeto": dados["projeto"]})
        if isinstance(dados.get("biblioteca"), list):
            dados_passos.guardar_rascunho(self.biblioteca_3d, {"modelos": dados["biblioteca"]})
        return True

    def _simular(self, dados: dict) -> dict:
        return _resposta(
            self.servico.simular(self.versao_id, dados["artigo"], dados.get("vs"))
        )

    def _criar(self, dados: dict) -> dict:
        montado = self.servico.criar(self.versao_id, dados)
        feito = "alterado" if dados.get("item_id") else "criado"
        diario_bordo.registar_acao(
            f"Montar por passos: item {feito}",
            f"versão {self.versao_id}, {dados.get('nome')}",
        )
        return _resposta(montado)

    def _item(self, dados: dict) -> dict:
        item_id = int(dados["id"])
        saida = self.servico.ler_item(self.versao_id, item_id)
        with SessionLocal() as session:
            saida["vs"] = dados_passos.valueset_do_item(session, item_id)
        return saida

    def _valueset(self, dados: dict) -> dict:
        self.servico.gravar_valueset_orcamento(self.versao_id, dados)
        return self._inicio({})["vs"]

    def _modelo(self, dados: dict) -> dict:
        self.servico.aplicar_modelo(self.versao_id, int(dados["id"]))
        return {"vs": self._inicio({})["vs"]}

    def _materias(self, dados: dict) -> list:
        with SessionLocal() as session:
            return dados_passos.procurar_materias(
                session, dados["termo"], dados.get("placas")
            )

    def _imagem_modulo(self, dados: dict) -> str | None:
        with SessionLocal() as session:
            modulo = DefModuloRepository(session).get_by_id(int(dados["id"]))
            caminho = modulo.imagem_path if modulo else None
        imagem = QImage(caminho) if caminho else QImage()
        if imagem.isNull():
            return None
        return _data_url(
            imagem.scaledToHeight(150, Qt.TransformationMode.SmoothTransformation)
        )

    def _listar_desenhos(self, _dados: dict) -> list:
        with SessionLocal() as session:
            lista = dados_passos.desenhos(session, self.versao_id)
        self._desenhos = {ficheiro["caminho"] for ficheiro in lista}
        return lista

    def _pagina(self, dados: dict) -> str | None:
        if dados["caminho"] not in self._desenhos:
            return None
        imagem = self._imagem(dados)
        return None if imagem is None else _data_url(imagem)

    @staticmethod
    def _imagem(dados: dict, largura: int = 1800) -> QImage | None:
        imagem = dados_passos.imagem_desenho(
            dados["caminho"], int(dados["pagina"]), largura
        )
        quartos = int(dados.get("rodar") or 0)
        if imagem is None or not quartos:
            return imagem
        return imagem.transformed(QTransform().rotate(90 * quartos))

    def _ia_chave(self, dados: dict) -> dict:
        desenho_ia_service.guardar_chave(dados["chave"])
        return desenho_ia_service.estado()

    def _ia_ler(self, dados: dict) -> dict:
        """Send only the chosen pages; nothing else of the budget goes out."""
        paginas = []
        for pagina in dados["paginas"]:
            if pagina["caminho"] not in self._desenhos:
                continue
            imagem = self._imagem(pagina, 2200)
            if imagem is None:
                continue
            if max(imagem.width(), imagem.height()) > 2400:
                imagem = imagem.scaled(
                    2400,
                    2400,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            paginas.append(_jpeg(imagem))
        if not paginas:
            raise ValueError("Não há nenhuma página para ler.")
        if dados.get("modo") == "local":
            leitura = desenho_local_service.ler_desenho(
                paginas, self.progresso, lambda: self.fechada
            )
        else:
            leitura = desenho_ia_service.ler_desenho(paginas)
        diario_bordo.registar_acao(
            "Montar por passos: desenho lido", f"{len(paginas)} página(s)"
        )
        return leitura.model_dump()

    def _guardar(self, dados: dict) -> bool:
        dados_passos.guardar_rascunho(self.rascunho, dados)
        return True


def _resposta(montado) -> dict:
    return {
        "item_id": montado.item_id,
        "preco": float(montado.preco_unitario),
        "custo": float(montado.custo_produzido),
        "linhas": montado.linhas,
        "avisos": montado.avisos,
    }


def _data_url(imagem: QImage) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(_jpeg(imagem)).decode()


def _jpeg(imagem: QImage) -> bytes:
    # JPEG não tem transparência: sem fundo branco, as zonas vazias saíam pretas.
    if imagem.hasAlphaChannel():
        fundo = QImage(imagem.size(), QImage.Format.Format_RGB32)
        fundo.fill(Qt.GlobalColor.white)
        pintor = QPainter(fundo)
        pintor.drawImage(0, 0, imagem)
        pintor.end()
        imagem = fundo
    memoria = QBuffer()
    memoria.open(QIODevice.OpenModeFlag.WriteOnly)
    imagem.save(memoria, "JPG", 85)
    return bytes(memoria.data())


#: Pedidos da página que deixam alguma coisa gravada no orçamento.
_ACOES_QUE_GRAVAM = ("criar", "valueset", "modelo", "cfg_criar", "cfg_atualizar")
#: Janelas abertas, uma por versão de orçamento.
_JANELAS: dict[int, "OrcamentoPassosDialog"] = {}


class _Tarefa(QRunnable):
    def __init__(self, ponte: "PontePassos", pedido: int, acao: str, dados: str):
        super().__init__()
        self._args = (ponte, pedido, acao, dados)

    def run(self) -> None:
        ponte, pedido, acao, dados = self._args
        try:
            saida = {"ok": ponte.pedidos.responder(acao, json.loads(dados))}
            if acao in _ACOES_QUE_GRAVAM:
                ponte.gravou.emit()
        except Exception as erro:  # noqa: BLE001 -- a página mostra o motivo
            diario_bordo.registar_erro("Montar por passos", f"{acao}: {erro}", erro=erro)
            saida = {"erro": _mensagem(erro)}
        try:
            ponte.resposta.emit(
                pedido, json.dumps(saida, ensure_ascii=False, default=str)
            )
        except RuntimeError:
            pass  # a janela já fechou


def _mensagem(erro: Exception) -> str:
    if isinstance(erro, ValueError):
        return str(erro)
    return "não foi possível ler ou gravar no Martelo. Tente outra vez."


class PontePassos(QObject):
    """What the page can call; each answer comes back by signal."""

    resposta = Signal(int, str)
    texto = Signal(str)
    pedir_fecho = Signal()
    pedir_imagem = Signal()
    gravou = Signal()

    def __init__(self, pedidos: PedidosPassos, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.pedidos = pedidos
        pedidos.progresso = self._dizer_progresso
        self._fila = QThreadPool(self)
        self._fila.setMaxThreadCount(3)

    @Slot(int, str, str)
    def pedir(self, pedido: int, acao: str, dados: str) -> None:
        tarefa = _Tarefa(self, pedido, acao, dados)
        if acao == "ia_ler":
            # Fora da fila: pode demorar minutos e fechar a janela não espera por ela.
            threading.Thread(target=tarefa.run, daemon=True).start()
        else:
            self._fila.start(tarefa)

    @Slot(str)
    def dizer(self, texto: str) -> None:
        self.texto.emit(texto)

    @Slot()
    def fechar(self) -> None:
        self.pedir_fecho.emit()

    @Slot()
    def acordar(self) -> None:
        self.pedir_imagem.emit()

    def _dizer_progresso(self, texto: str) -> None:
        if not self.pedidos.fechada:
            self.texto.emit(texto)

    def esperar(self) -> None:
        self.pedidos.fechada = True
        self._fila.waitForDone()


def injetar_materias_primas(vista) -> None:
    """Give a 3D page the raw materials straight from the database.

    Vão num script que corre antes dos da página (``window.MATERIAS_PRIMAS``): assim
    os preços são os de agora e não ficam em nenhum ficheiro do programa. Serve a janela
    «Configurar 3D» e a página escondida que tira as imagens para o PDF «Desenhos 3D».
    """
    from PySide6.QtWebEngineCore import QWebEngineScript

    try:
        with SessionLocal() as session:
            materias = dados_passos.materias_para_configurador(session)
    except Exception as erro:  # noqa: BLE001 -- sem materiais a página abre na mesma
        diario_bordo.registar_erro("Configurar 3D", f"matérias-primas: {erro}", erro=erro)
        materias = {}
    script = QWebEngineScript()
    script.setName("martelo-materias-primas")
    script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
    script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
    script.setRunsOnSubFrames(False)
    script.setSourceCode(
        "window.MATERIAS_PRIMAS = " + json.dumps(materias, ensure_ascii=False, default=str) + ";"
    )
    vista.page().scripts().insert(script)


class OrcamentoPassosDialog(QDialog):
    """Full-size window with the steps, the 3D view and the real cost."""

    AJUDA = (
        "Valide ou altere cada passo. Os itens só mudam no orçamento quando carregar "
        "em «Gravar»."
    )

    def __init__(
        self, orcamento_versao_id: int, orcamento_codigo: str | None = None, parent=None
    ) -> None:
        super().__init__(parent)
        self.orcamento_versao_id = orcamento_versao_id
        # O navegador interno só é carregado aqui: quem não abrir esta janela
        # não fica com o Martelo mais lento a arrancar.
        from PySide6.QtWebChannel import QWebChannel
        from PySide6.QtWebEngineWidgets import QWebEngineView

        self.setWindowTitle(f"Configurar 3D — {orcamento_codigo or ''}".rstrip(" —"))
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowMinMaxButtonsHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.resize(1500, 900)

        utilizador = app_session.current_user
        self.ponte = PontePassos(
            PedidosPassos(
                SessionLocal.kw["bind"],
                orcamento_versao_id,
                utilizador.id if utilizador else None,
            ),
            self,
        )
        self.vista = QWebEngineView(self)
        self.vista.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        canal = QWebChannel(self.vista.page())
        canal.registerObject("martelo", self.ponte)
        self.vista.page().setWebChannel(canal)
        self._injetar_materias_primas()

        self.status_label = QLabel(self.AJUDA)
        self.status_label.setObjectName("orcamentoPassosStatus")
        self.ponte.texto.connect(lambda t: self.status_label.setText(t or self.AJUDA))
        self.ponte.pedir_fecho.connect(self.close)
        self.ponte.pedir_imagem.connect(self._acordar_imagem)
        self._acordar_ao_voltar = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 6)
        layout.setSpacing(4)
        tamanho = self.vista.sizePolicy()
        tamanho.setRetainSizeWhenHidden(True)
        self.vista.setSizePolicy(tamanho)
        layout.addWidget(self.vista, stretch=1)
        self.status_label.setContentsMargins(12, 0, 12, 0)
        layout.addWidget(self.status_label)

        self.vista.load(QUrl.fromLocalFile(str(PAGINA)))

    def _injetar_materias_primas(self) -> None:
        injetar_materias_primas(self.vista)

    def _acordar_imagem(self) -> None:
        """Make the browser draw again after a long reading.

        Visto a 04-12-2026: a leitura acabou e a página já tinha a proposta, mas o ecrã
        ficou parado em «A ler…». Esconder e mostrar obriga o navegador a desenhar tudo.
        """
        self._acordar_ao_voltar = not self.isActiveWindow()
        self.vista.hide()
        QTimer.singleShot(60, self._mostrar_imagem)

    def _mostrar_imagem(self) -> None:
        self.vista.show()
        self.vista.setFocus()

    def changeEvent(self, evento) -> None:  # noqa: N802 -- nome do Qt
        """Once more when the user comes back, if the reading ended meanwhile."""
        super().changeEvent(evento)
        if (
            evento.type() == QEvent.Type.ActivationChange
            and self.isActiveWindow()
            and getattr(self, "_acordar_ao_voltar", False)
        ):
            self._acordar_imagem()

    def keyPressEvent(self, evento) -> None:  # noqa: N802 -- nome do Qt
        """Esc fecha as escolhas dentro da página, não a janela inteira."""
        if evento.key() != Qt.Key.Key_Escape:
            super().keyPressEvent(evento)

    def done(self, resultado: int) -> None:
        """Save what was being typed and wait for the running work."""
        espera = QEventLoop()
        self.vista.page().runJavaScript(
            "window.guardaJa ? guardaJa() : 0", lambda _: espera.quit()
        )
        QTimer.singleShot(1500, espera.quit)
        espera.exec(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
        self.ponte.esperar()
        super().done(resultado)


def abrir_orcamento_passos(
    orcamento_versao_id: int,
    orcamento_codigo: str | None,
    parent=None,
    ao_mudar: Callable[[], None] | None = None,
) -> bool:
    """Open the window on its own (not modal); False when this computer cannot show it.

    ``ao_mudar`` is called every time the window saves something in the budget and
    once more when it closes, so the page behind can refresh its list.
    """
    aberta = _JANELAS.get(orcamento_versao_id)
    if aberta is not None:
        # Já está aberta: traz essa para a frente.
        aberta.showNormal() if aberta.isMinimized() else aberta.show()
        aberta.raise_()
        aberta.activateWindow()
        return True

    def avisar(*_args) -> None:
        if ao_mudar is None:
            return
        try:
            ao_mudar()
        except RuntimeError:
            pass  # a página que abriu a janela já foi fechada

    try:
        dialogo = OrcamentoPassosDialog(orcamento_versao_id, orcamento_codigo, None)
    except ImportError as erro:
        diario_bordo.registar_erro("Montar por passos", str(erro), erro=erro)
        QMessageBox.warning(
            parent,
            "Configurar 3D",
            "Esta janela não abre neste computador porque falta um componente do "
            "Martelo. O resto do orçamento funciona como sempre.",
        )
        return False
    diario_bordo.registar_acao("Configurar 3D", orcamento_codigo or "")
    dialogo.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
    _JANELAS[orcamento_versao_id] = dialogo
    dialogo.ponte.gravou.connect(avisar)
    dialogo.finished.connect(lambda _r=0, v=orcamento_versao_id: _JANELAS.pop(v, None))
    dialogo.finished.connect(avisar)
    dialogo.setWindowState(Qt.WindowState.WindowMaximized)
    dialogo.show()
    return True


def fechar_janelas_passos() -> bool:
    """Ao sair do Martelo: fecha as janelas «Configurar 3D» que estiverem abertas."""
    for janela in list(_JANELAS.values()):
        if not janela.close():
            return False
    return True
