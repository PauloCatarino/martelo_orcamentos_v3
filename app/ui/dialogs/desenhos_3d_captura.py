"""Tira as imagens 3D dos itens de um orçamento para o PDF «Desenhos 3D» (Relatórios).

Abre, sem a mostrar, a mesma página do «Configurar 3D», só com os desenhos que estão
gravados nos itens (o rascunho de quem está a montar não entra), e pede-lhe duas
fotografias por item: portas fechadas e portas abertas. Daqui nada é gravado no
orçamento: a página só pode ler.
"""

from __future__ import annotations

import base64
import json

from PySide6.QtCore import QObject, QTimer, QUrl, Signal

from app.core import diario_bordo
from app.db.session import SessionLocal
from app.ui.dialogs import orcamento_passos_dialog as janela_3d

#: Tamanho de cada fotografia (px). Chega bem para meia página A4.
LARGURA, ALTURA = 1700, 1500
#: De quanto em quanto tempo se pergunta à página se já está pronta, e até quando.
_ESPERA_MS, _TENTATIVAS = 400, 90
_PREFIXO = "data:image/png;base64,"


class PedidosSoLeitura(janela_3d.PedidosPassos):
    """The page may read the budget; nothing it asks is written anywhere."""

    def responder(self, acao: str, dados: dict):
        if acao == "cfg_inicio":
            saida = super().responder(acao, dados)
            # só o que está gravado nos itens: nem o rascunho, nem o «Pedido», nem a biblioteca
            saida.update(rascunho=None, pedido=[], biblioteca=[], recuperado=[])
            return saida
        if acao == "cfg_textura":
            return super().responder(acao, dados)
        if acao == "cfg_guardar":
            return True
        raise ValueError("a exportação dos desenhos 3D só lê o orçamento")


class Captura3D(QObject):
    """Ask the hidden 3D page for the pictures of each item, one at a time."""

    #: id do item -> {"fechado": png, "aberto": png}
    terminou = Signal(object)  # (object: num Signal(dict) as chaves inteiras perdiam-se)
    falhou = Signal(str)
    cancelou = Signal()
    progresso = Signal(str)

    def __init__(
        self, orcamento_versao_id: int, itens: list[tuple[int, str]], parent=None, confirmar=None
    ) -> None:
        """``confirmar(lista) -> bool``: perguntado se o desenho tiver lembretes «Falta alguma coisa?»."""
        super().__init__(parent)
        self._confirmar = confirmar
        from PySide6.QtWebChannel import QWebChannel
        from PySide6.QtWebEngineWidgets import QWebEngineView

        self._itens = list(itens)
        self._imagens: dict[int, dict[str, bytes]] = {}
        self._tentativas = 0
        self._esperas_textura = 0
        self._acabou = False
        self.ponte = janela_3d.PontePassos(
            PedidosSoLeitura(SessionLocal.kw["bind"], orcamento_versao_id, None), self
        )
        # Sem pai e nunca mostrada: a página desenha na mesma, e as fotografias saem dela.
        self.vista = QWebEngineView()
        self.vista.resize(1600, 1000)
        canal = QWebChannel(self.vista.page())
        canal.registerObject("martelo", self.ponte)
        self.vista.page().setWebChannel(canal)
        janela_3d.injetar_materias_primas(self.vista)
        self.vista.loadFinished.connect(self._carregou)

    def comecar(self) -> None:
        self.progresso.emit("Desenhos 3D: a abrir o configurador…")
        self.vista.load(QUrl.fromLocalFile(str(janela_3d.PAGINA_3D)))

    # ---- passos -----------------------------------------------------------
    def _carregou(self, ok: bool) -> None:
        if not ok:
            return self._falhar("não foi possível abrir a página do configurador 3D.")
        self._esperar_pronta()

    def _esperar_pronta(self) -> None:
        if self._acabou:
            return
        self.vista.page().runJavaScript(
            "window.SIM ? !!(window.MARTELO_CFG && MARTELO_CFG.pronto && MARTELO_CFG.fotos) : 'sem3d'",
            self._pronta,
        )

    def _pronta(self, resposta) -> None:
        if self._acabou:
            return
        if resposta == "sem3d":
            return self._falhar(
                "o desenho 3D não arrancou neste computador (gráficos 3D não disponíveis)."
            )
        if resposta is True:
            return self._ver_faltas()
        self._tentativas += 1
        if self._tentativas > _TENTATIVAS:
            return self._falhar("o configurador 3D demorou demasiado a abrir.")
        QTimer.singleShot(_ESPERA_MS, self._esperar_pronta)

    def _ver_faltas(self) -> None:
        """Antes das fotografias: lembretes do desenho (porta sem puxador, coluna vazia…)."""
        if self._confirmar is None:
            return self._seguinte(0)
        ids = json.dumps([item_id for item_id, _nome in self._itens])
        self.vista.page().runJavaScript(
            "(function(){ try { return JSON.stringify(MARTELO_CFG.faltas ? MARTELO_CFG.faltas(%s) : []); }"
            " catch (e) { return '[]'; } })()" % ids,
            self._recebeu_faltas,
        )

    def _recebeu_faltas(self, texto) -> None:
        if self._acabou:
            return
        try:
            faltas = [str(f) for f in json.loads(texto or "[]")]
        except (TypeError, ValueError):
            faltas = []
        if faltas and not self._confirmar(faltas):
            self._fechar()
            return self.cancelou.emit()
        self._seguinte(0)

    def _seguinte(self, indice: int) -> None:
        if self._acabou:
            return
        if indice >= len(self._itens):
            return self._acabar()
        item_id, nome = self._itens[indice]
        self.progresso.emit(f"Desenhos 3D: {nome} ({indice + 1} de {len(self._itens)})…")
        codigo = (
            "(function(){ try { return JSON.stringify(MARTELO_CFG.fotos(%d, %d, %d)); }"
            " catch (e) { return JSON.stringify({erro: String(e)}); } })()"
            % (item_id, LARGURA, ALTURA)
        )
        self.vista.page().runJavaScript(
            codigo, lambda texto: self._recebeu(indice, item_id, nome, texto)
        )

    def _recebeu(self, indice: int, item_id: int, nome: str, texto) -> None:
        try:
            fotos = json.loads(texto or "null") or {}
        except (TypeError, ValueError):
            fotos = {}
        if self._acabou:
            return
        if fotos.get("aguardar"):
            self._esperas_textura += 1
            if self._esperas_textura > _TENTATIVAS:
                return self._falhar(f"{nome} · tempo excedido a carregar texturas IVIS. Verifique a ligação à biblioteca.")
            QTimer.singleShot(_ESPERA_MS, lambda: self._seguinte(indice))
            return
        self._esperas_textura = 0
        if fotos.get("erro"):
            diario_bordo.registar_erro("Desenhos 3D", f"{nome}: {fotos['erro']}")
        imagens = {
            qual: base64.b64decode(fotos[qual][len(_PREFIXO):])
            for qual in ("fechado", "aberto")
            if isinstance(fotos.get(qual), str) and fotos[qual].startswith(_PREFIXO)
        }
        if imagens:
            self._imagens[item_id] = imagens
        # um passo de cada vez, para a janela do Martelo não ficar presa
        QTimer.singleShot(0, lambda: self._seguinte(indice + 1))

    def _acabar(self) -> None:
        self._fechar()
        self.terminou.emit(self._imagens)

    def _falhar(self, motivo: str) -> None:
        self._fechar()
        self.falhou.emit(motivo)

    def _fechar(self) -> None:
        if self._acabou:
            return
        self._acabou = True
        self.ponte.esperar()
        self.vista.deleteLater()
