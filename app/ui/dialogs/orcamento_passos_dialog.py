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
import re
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
from PySide6.QtWidgets import QDialog, QFileDialog, QLabel, QMessageBox, QVBoxLayout

from app.core import diario_bordo
from app.core.session import app_session
from app.db.session import SessionLocal
from app.repositories.def_modulo_repository import DefModuloRepository
from app.services import desenho_ia_service, desenho_local_service
from app.services import orcamento_passos_dados_service as dados_passos
from app.services.configurador_service import ConfiguradorService, ItemAlteradoNoCusteio, assinatura_custeio, estado_custeio
from app.services.orcamento_passos_service import OrcamentoPassosService, _Edicao, bloqueio_3d, origens_seguras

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
        # Biblioteca por conta Martelo. O ficheiro anterior permanece disponível para importação.
        self.biblioteca_anterior = self.rascunho.with_name("configurador_biblioteca.json")
        prefixo = self.rascunho.stem.rsplit("_", 1)[0]
        self.biblioteca_3d = self.rascunho.with_name(
            f"{prefixo}_biblioteca_3d_u{int(user_id or 0)}.json"
        )
        #: Só se abrem ficheiros que a própria listagem mostrou.
        self._desenhos: set[str] = set()
        #: A leitura no PC demora minutos: diz em que ponto vai e pára se fecharem.
        self.progresso: Callable[[str], None] = lambda _texto: None
        self.fechada = False
        #: Motivo da última gravação do rascunho que falhou (``None`` = a última correu bem).
        self.falha_rascunho: str | None = None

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
            "cfg_transferir": self._cfg_transferir,
            "cfg_inicio": self._cfg_inicio,
            "cfg_remover_pedido": self._remover_pedido,
            "cfg_textura": self._cfg_textura,
            "cfg_modelo_vs": self._cfg_modelo_vs,
            "cfg_impacto_valueset": self._cfg_impacto_valueset,
            "cfg_valueset": self._cfg_valueset,
            "cfg_simular": self._cfg_simular,
            "cfg_criar": self._cfg_criar,
            "cfg_guardar": self._cfg_guardar,
            "cfg_atualizar": self._cfg_atualizar,
            "cfg_arquivo": self._arquivo,
            "cfg_desbloquear": self._cfg_desbloquear,
            "cfg_duplicar_versao": self._duplicar_versao,
            "cfg_prever_precos": lambda d: self._precos_linhas(d, False),
            "cfg_aplicar_precos": lambda d: self._precos_linhas(d, True),
            "cfg_prever_seletiva": lambda d: self._seletiva(d, False),
            "cfg_aplicar_seletiva": lambda d: self._seletiva(d, True),
        }
        return acoes[acao](dados)

    def _inicio(self, _dados: dict) -> dict:
        with SessionLocal() as session:
            saida = dados_passos.dados_iniciais(session, self.versao_id, self.user_id)
            saida["bloqueio"] = bloqueio_3d(session, self.versao_id)
            saida["artigos3d"] = dados_passos.itens_para_configurador(session, self.versao_id)
        for it in saida["artigos3d"]:
            desenho = self.configurador.ler(it["id"], com_marca=True) or {}
            it["desenhado"] = bool(desenho.get("desenho"))
            it["item_led"] = desenho.get("_item_led")
        saida["rascunho"] = dados_passos.ler_rascunho(self.rascunho)
        return saida

    # ---- ecrã 3D novo (configurador) --------------------------------------
    def _remover_pedido(self, dados):
        from app.models import OrcamentoItem, OrcamentoItemConfiguracao
        from app.services.orcamento_item_service import OrcamentoItemService
        from sqlalchemy import select
        mid = int(dados["id"])
        with SessionLocal() as db:
            bloqueio_3d(db, self.versao_id, escrita=True)
            it = db.get(OrcamentoItem, mid, with_for_update=True)
            if not it or it.orcamento_versao_id != self.versao_id or it.preco_manual or it.preco_unitario:
                raise ValueError("Só é possível remover pedidos sem preço. Reveja o item no Martelo.")
            if db.scalar(select(OrcamentoItemConfiguracao).where(
                OrcamentoItemConfiguracao.orcamento_item_id == mid
            )) or self.servico.ler_item(self.versao_id, mid)["linhas"]:
                raise ValueError("Já existe desenho ou custeio. Remova o item diretamente no Martelo.")
            projeto = (dados_passos.ler_rascunho(self.rascunho_3d) or {}).get("projeto", {})
            if any((m.get("martelo") or {}).get("item_id") == mid for m in projeto.get("modules", [])):
                raise ValueError("Este item tem um rascunho 3D. Reveja-o antes de remover.")
            return OrcamentoItemService(db).remover_item(mid)

    def _cfg_textura(self, dados: dict) -> str | None:
        from sqlalchemy import select
        from app.models.def_materia_prima import DefMateriaPrima
        from app.services.system_setting_service import SystemSettingService

        with SessionLocal() as session:
            mp = session.scalar(select(DefMateriaPrima).where(
                DefMateriaPrima.ref_le == dados["ref"], DefMateriaPrima.ativo.is_(True)
            ))
            if mp is None:
                return None
            nome = mp.imagem_ficheiro
            alternativas = dados_passos.texturas_imos(mp)
            descricao = str(dados.get("descricao") or "").strip()[:500]
            if descricao:
                from types import SimpleNamespace
                locais = dados_passos.texturas_imos(SimpleNamespace(nome_imos="", descricao=descricao))
                if locais:
                    nome, alternativas = None, locais
            pasta = (SystemSettingService(session).obter_valor("pasta_imagens_imos", "") or "").strip()
        if not pasta or not Path(pasta).is_absolute():
            return None
        raiz = Path(pasta).resolve()
        ivis = raiz.parent.parent / "IVIS" if raiz.name.upper() == "BITMAPS" and raiz.parent.name.upper() == "INFO" else raiz
        extensoes = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
        candidatos = []
        if nome and Path(nome).name == nome and ":" not in nome:
            candidatos.extend([(raiz, nome), (ivis, nome)])
        candidatos.extend((ivis, n + ext) for n in alternativas for ext in extensoes)
        def imagens():
            yield from candidatos
            for n in alternativas:
                decor = re.fullmatch(r"(EG_[HFWUDEQ]\d{3,5})(?:_[A-Z0-9]+)?", n.upper())
                if decor:
                    prefixo = decor[1]
                    yield ivis, prefixo + ".jpg"
                    for jpg in sorted(ivis.glob(prefixo + "_*.jpg"), key=lambda p: p.name.upper()):
                        if re.fullmatch(prefixo + "_[A-Z0-9]+", jpg.stem.upper()):
                            yield ivis, jpg.name

        for base, ficheiro in imagens():
            caminho = (base / ficheiro).resolve()
            if caminho.parent != base or caminho.suffix.lower() not in extensoes or not caminho.is_file():
                continue
            imagem = QImage(str(caminho))
            if not imagem.isNull():
                return _data_url(imagem.scaled(1024, 1024, Qt.AspectRatioMode.KeepAspectRatio,
                                              Qt.TransformationMode.SmoothTransformation))
        return None

    def _cfg_modelo_vs(self, dados):
        with SessionLocal() as session:
            return dados_passos.referencias_modelo_3d(session, self.user_id, dados["id"])

    def _cfg_impacto_valueset(self, dados: dict) -> dict:
        from app.services.configurador_impacto_service import impacto_valueset
        return impacto_valueset(self.configurador, self.versao_id, dados["escolhas"], dados["base"])

    def _cfg_valueset(self, dados: dict) -> dict:
        from app.services.configurador_impacto_service import impacto_valueset
        if not dados.get("token"):
            raise ValueError("Simule o impacto no orçamento antes de gravar o ValueSet.")
        impacto_valueset(self.configurador, self.versao_id, dados["escolhas"], dados["base"],
                         confirmar=dados["token"])
        with SessionLocal() as session:
            return {"vs": dados_passos.valueset_simples(session, self.versao_id),
                    "vs_ops": dados_passos.opcoes_valueset(session, self.versao_id),
                    "vs_prioridades": dados_passos.opcoes_valueset(session, self.versao_id, todas=True)}

    def _cfg_desbloquear(self, _dados: dict) -> dict:
        """Correção de uma versão já enviada, pedida e confirmada pelo utilizador; acaba ao fechar a janela."""
        import logging
        from app.models import OrcamentoVersao
        from app.services import orcamento_passos_service
        with SessionLocal() as session:
            versao = session.get(OrcamentoVersao, self.versao_id)
            dono = versao.orcamento.created_by if versao else None
            # só quem criou o orçamento o desbloqueia (orçamento antigo sem dono registado: qualquer um)
            if dono and dono.id != self.user_id:
                raise ValueError(f"Só {dono.nome or dono.username}, que criou este orçamento, o pode desbloquear.")
        orcamento_passos_service.DESBLOQUEADAS.add(self.versao_id)
        logging.getLogger(__name__).warning(
            "Configurador 3D: versão %s desbloqueada para corrigir pelo utilizador %s", self.versao_id, self.user_id)
        return {"bloqueio": ""}

    def _cfg_inicio(self, _dados: dict) -> dict:
        with SessionLocal() as session:
            saida = dados_passos.dados_configurador(session, self.versao_id)
            saida["bloqueio"] = bloqueio_3d(session, self.versao_id)
            itens = dados_passos.itens_para_configurador(session, self.versao_id)
            saida["vs"] = dados_passos.valueset_simples(session, self.versao_id)
            saida["modulos"] = dados_passos.modulos_para_configurador(session, self.user_id)
            saida["maquinas"] = dados_passos.maquinas_para_configurador(session)
            for item in itens:
                # ValueSet do item: só o que é diferente do orçamento (quase sempre nada)
                do_item = dados_passos.valueset_simples_do_item(session, item["id"])
                from app.repositories.orcamento_item_valueset_linha_repository import OrcamentoItemValuesetLinhaRepository
                linhas_item = OrcamentoItemValuesetLinhaRepository(session).list_active_by_orcamento_item(item["id"])
                item["vs_ops"] = dados_passos.opcoes_ativas(linhas_item)
                locais = {l.chave: {"ref": l.ref_le, "nome": l.descricao_no_orcamento or l.nome_opcao}
                          for l in linhas_item
                          if l.origem_dados == "EDITADO_LOCALMENTE" and l.prioridade == 1}
                item["vs_nomes"] = locais
                item["vs"] = {
                    chave: ref for chave, ref in do_item.items() if saida["vs"].get(chave) != ref or chave in locais
                }
        for item in itens:
            # desenho guardado com o item (só os feitos no configurador 3D o têm)
            desenho = self.configurador.ler(item["id"], com_marca=True)
            item["item_led"] = (desenho or {}).get("_item_led")
            item["revisao"] = (desenho or {}).get("_revisao", "inicial")
            item["desenho"] = (desenho or {}).get("desenho")
            if desenho:
                item["protegido"] = "Desenho anterior à conferência completa"
                if not origens_seguras(desenho):
                    item["sem_origens_3d"] = True
                    item["protegido"] = "Desenho sem ligações seguras · só para conferência"
                elif desenho.get("_preservar"):
                    item["protegido"] = "Linhas manuais preservadas"
                elif desenho.get("_estado"):
                    with SessionLocal() as db:
                        editor = _Edicao(db, self.versao_id)
                        try:
                            atual = estado_custeio(editor, item["id"], item["item_led"])
                            item["protegido"] = "" if atual == desenho["_estado"] else "Custeio ou ValueSet alterado"
                        except ValueError:
                            item["protegido"] = "Associação do item por rever"
            if not desenho and item["editavel"]:
                atual = self.servico.ler_item(self.versao_id, item["id"])
                item["revisao"] = "pedido-" + str(atual["marca"])
                item["tem_custeio"] = bool(atual["linhas"])
                if item["tem_custeio"]:
                    item["protegido"] = "Item com custeio anterior ao desenho"
        if saida["bloqueio"]:
            for item in itens:
                item["protegido"] = saida["bloqueio"]
        saida["itens"] = itens
        saida["versao"] = self.versao_id
        saida["rascunho"], rascunho_antigo = dados_passos.ler_rascunho_com_estado(self.rascunho_3d)
        biblioteca, biblioteca_antiga = dados_passos.ler_rascunho_com_estado(self.biblioteca_3d)
        saida["biblioteca"] = (biblioteca or {}).get("modelos")
        # O ficheiro principal faltava ou estava ilegivel: a pagina avisa que abriu a copia anterior.
        saida["recuperado"] = [nome for nome, antigo in (("rascunho", rascunho_antigo),
                                                         ("biblioteca", biblioteca_antiga)) if antigo]
        saida["tem_legado"] = self.biblioteca_anterior.is_file()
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
        saida["desenho_guardado"] = montado.revisao is not None
        return saida

    def _arquivo(self, dados):
        from app.services import orcamento_retrato_service as arquivo
        with SessionLocal() as db:
            if "id" not in dados:
                return arquivo.listar(db, self.versao_id)
            rid = int(dados["id"])
            if dados.get("recuperar") is not True:
                return arquivo.comparar(db, self.versao_id, rid)
            nova = arquivo.recuperar(db, self.versao_id, rid, self.user_id)
            db.commit()
            return {"codigo": nova.codigo_versao}

    def _duplicar_versao(self, dados):
        from app.services.orcamento_service import OrcamentoService
        with SessionLocal() as db:
            nova = OrcamentoService(db).duplicar_versao(self.versao_id, created_by_id=self.user_id)
            return {"codigo": nova.codigo_versao, "id": nova.orcamento_versao_id}

    def _precos_linhas(self, dados, aplicar):
        if aplicar and not dados.get("confirmar"):
            raise ValueError("Pré-visualize os preços selecionados antes de gravar.")
        return self.configurador.precos_linhas(self.versao_id, int(dados["item_id"]),
            dados["config"], dados["revisao"], dados.get("aceites", []),
            dados["confirmar"] if aplicar else None, componentes=dados.get("componentes") is True)

    def _seletiva(self, dados, aplicar):
        if aplicar and not dados.get("confirmar"):
            raise ValueError("Pré-visualize a atualização antes de aplicar.")
        resultado, plano, n = self.configurador.seletiva(
            self.versao_id, int(dados["item_id"]), dados["config"], dados["revisao"],
            confirmar=dados["confirmar"] if aplicar else None,
        )
        return {**_resposta(resultado), "plano":plano, "n":n}

    def _cfg_atualizar(self, dados: dict) -> dict:
        config = dados["config"]
        if dados.get("forcar") and (not dados.get("revisao") or not config.get("_confirmado")):
            raise ValueError("Custeio protegido. Reabra e compare o artigo.")
        try:
            montado = self.configurador.atualizar(
                self.versao_id, int(dados["item_id"]), config, forcar=bool(dados.get("forcar")),
                revisao=dados.get("revisao"), substituir=bool(dados.get("substituir")),
            )
        except ItemAlteradoNoCusteio as aviso:
            return {"alterado": str(aviso), "estado": aviso.estado}
        diario_bordo.registar_acao(
            "Configurar 3D: item atualizado", f"versão {self.versao_id}, {config.get('nome')}"
        )
        return _resposta(montado)

    def _cfg_transferir(self, dados: dict) -> dict:
        if not self.user_id:
            raise ValueError("Inicie sessão para transferir artigos.")
        ficheiro = self.biblioteca_3d.with_suffix(".transferencia.json")
        copiar = "artigo" in dados
        artigo = dados["artigo"] if copiar else (dados_passos.ler_rascunho(ficheiro) or {}).get("artigo")
        if not isinstance(artigo, dict) or not isinstance(artigo.get("root"), dict) or not isinstance(artigo.get("estrutura"), list):
            raise ValueError("Copie primeiro um artigo no configurador deste posto.")
        def validar(obj):
            if isinstance(obj, dict):
                if obj.keys() & {"__proto__", "constructor", "prototype", "martelo", "martelo_preco", "refaz", "pedido", "vsLocal", "vsGrupos"}:
                    raise ValueError("O artigo contém ligações ao orçamento original.")
                for valor in obj.values():
                    validar(valor)
            elif isinstance(obj, list):
                for valor in obj:
                    validar(valor)
        validar(artigo)
        if copiar:
            dados_passos.guardar_rascunho(ficheiro, {"artigo": artigo})
        return artigo

    def _cfg_guardar(self, dados: dict) -> bool:
        projeto, biblioteca = dados.get("projeto"), dados.get("biblioteca")
        if not isinstance(projeto, dict) or not projeto:
            projeto = None
        if projeto is None and not isinstance(biblioteca, list):
            raise ValueError("nada para guardar: o rascunho que estava neste computador mantém-se.")
        try:
            if projeto is not None:
                dados_passos.guardar_rascunho(self.rascunho_3d, {"projeto": projeto})
            if isinstance(biblioteca, list):
                dados_passos.guardar_rascunho(self.biblioteca_3d, {"modelos": biblioteca})
        except OSError as erro:
            self.falha_rascunho = str(erro)
            raise ValueError(
                "o rascunho não ficou guardado neste computador. A última cópia válida mantém-se em "
                + str(self.rascunho_3d.parent)
            ) from erro
        self.falha_rascunho = None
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
        saida = self.servico.ler_item(self.versao_id, item_id, comparar_3d=True) if dados.get("comparar_3d") else self.servico.ler_item(self.versao_id, item_id)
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
        "revisao": montado.revisao,
        "led": _resposta(montado.led) if montado.led else None,
        "preco": float(montado.preco_unitario),
        "custo": float(montado.custo_produzido),
        "linhas": montado.linhas,
        "composicao": assinatura_custeio(montado),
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
_ACOES_QUE_GRAVAM = ("cfg_aplicar_precos", "cfg_aplicar_seletiva", "cfg_duplicar_versao", "cfg_remover_pedido", "criar", "valueset", "modelo", "cfg_valueset", "cfg_criar", "cfg_atualizar")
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
        self._gravacoes = QThreadPool(self)
        self._gravacoes.setMaxThreadCount(1)

    @Slot(int, str, str)
    def pedir(self, pedido: int, acao: str, dados: str) -> None:
        if acao == "cfg_remover_pedido":
            codigo = str(json.loads(dados).get("codigo") or "")
            if QMessageBox.question(self.parent(), "Remover pedido",
                    f"Eliminar o item {codigo} e o seu ValueSet deste orçamento?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
                self.resposta.emit(pedido, '{"ok":false}')
                return
        if acao == "cfg_linha_local":
            try:
                resultado = {"ok": self._linha_local(json.loads(dados))}
            except Exception as erro:
                resultado = {"erro": _mensagem(erro)}
            self.resposta.emit(pedido, json.dumps(resultado, default=str))
            return
        if acao == "cfg_escolher_vs":
            from app.ui.dialogs.importar_valueset_modelo_dialog import ImportarValuesetModeloDialog

            dialogo = ImportarValuesetModeloDialog(self.parent())
            try:
                if not dialogo.exec() or not dialogo.selected_modelo:
                    self.resposta.emit(pedido, json.dumps({"ok": None}))
                    return
                acao = "cfg_modelo_vs"
                dados = json.dumps({"id": dialogo.selected_modelo.id})
            finally:
                dialogo.deleteLater()
        if acao in ("modelo_exportar", "modelo_importar", "modelo_anterior"):
            try:
                resposta = {"ok": self._transferir(acao, json.loads(dados))}
            except (OSError, ValueError, TypeError, KeyError, RecursionError):
                resposta = {"erro": "Não foi possível ler ou guardar o modelo."}
            self.resposta.emit(pedido, json.dumps(resposta, ensure_ascii=False))
            return
        tarefa = _Tarefa(self, pedido, acao, dados)
        if acao in ("cfg_guardar", "guardar"):
            self._gravacoes.start(tarefa)
        elif acao == "ia_ler":
            # Fora da fila: pode demorar minutos e fechar a janela não espera por ela.
            threading.Thread(target=tarefa.run, daemon=True).start()
        else:
            self._fila.start(tarefa)

    def _linha_local(self, dados):
        from dataclasses import asdict, fields
        from types import SimpleNamespace
        from decimal import Decimal
        from app.services.orcamento_passos_service import _campos_materia_prima, _materia_por_ref, _prioridade
        from app.ui.dialogs.orcamento_item_valueset_linha_dialog import (
            OrcamentoItemValuesetLinhaDialog, OrcamentoItemValuesetLinhaDialogData,
        )
        chave, ref = dados["chave"], dados["ref"]
        with SessionLocal() as db:
            from app.models import OrcamentoItem
            from app.repositories.orcamento_item_valueset_linha_repository import OrcamentoItemValuesetLinhaRepository
            from app.repositories.orcamento_valueset_linha_repository import OrcamentoValuesetLinhaRepository
            item_id = dados.get("item")
            linhas = []
            if item_id:
                item = db.get(OrcamentoItem, item_id)
                if not item or item.orcamento_versao_id != self.pedidos.versao_id:
                    raise ValueError("Item de outra versão.")
                linhas = OrcamentoItemValuesetLinhaRepository(db).list_active_by_orcamento_item(item_id)
            orc = OrcamentoValuesetLinhaRepository(db).list_by_orcamento_versao(self.pedidos.versao_id)
            atual = next((l for l in [*sorted(linhas,key=_prioridade), *sorted(orc,key=_prioridade)]
                          if l.ativo and l.chave == chave and l.ref_le == ref), None)
            valores = _campos_materia_prima(db, chave, _materia_por_ref(db, ref), 1)
            valores.update(ativo=True, codigo_opcao="", ordem=1)
            if atual:
                valores.update({f.name:getattr(atual, f.name, valores.get(f.name))
                                for f in fields(OrcamentoItemValuesetLinhaDialogData)})
        for f in fields(OrcamentoItemValuesetLinhaDialogData):
            v = (dados.get("local") or {}).get(f.name, valores.get(f.name))
            valores[f.name] = Decimal(str(v)) if v is not None and "Decimal" in str(f.type) else v
        dlg = OrcamentoItemValuesetLinhaDialog(SimpleNamespace(**valores), self.parent())
        dlg.setWindowTitle("Editar linha local · " + dados["destino"])
        dlg.operacoes_button.hide()
        dlg.save_as_button.hide()
        for campo in (dlg.ativo_input, dlg.ordem_input, dlg.prioridade_input, dlg.origem_dados_input,
                      dlg.editado_localmente_input, dlg.ref_le_input, dlg.ref_materia_prima_input):
            campo.setEnabled(False)
        try:
            if dlg.exec():
                return asdict(dlg.get_data())
        finally:
            dlg.deleteLater()

    def _transferir(self, acao, dados):
        if type(self.pedidos) is not PedidosPassos:
            raise ValueError("Só leitura")
        if acao == "modelo_anterior":
            return (dados_passos.ler_rascunho(self.pedidos.biblioteca_anterior) or {}).get("modelos", [])
        if acao == "modelo_exportar":
            nome, _ = QFileDialog.getSaveFileName(
                self.parent(), "Guardar cópia do modelo", "modelo.martelo3d", "Modelo 3D (*.martelo3d)"
            )
            if nome:
                if Path(nome).suffix.lower() != ".martelo3d":
                    raise ValueError("Extensão inválida")
                Path(nome).write_text(json.dumps({"formato": 1, "modelo": dados["modelo"]},
                                                ensure_ascii=False), encoding="utf-8")
            return bool(nome)
        nome, _ = QFileDialog.getOpenFileName(
            self.parent(), "Importar modelo", "", "Modelo 3D (*.martelo3d)"
        )
        if not nome:
            return []
        caminho = Path(nome)
        if caminho.suffix.lower() != ".martelo3d" or caminho.stat().st_size > 4_000_000:
            raise ValueError("Modelo inválido")
        origem = json.loads(caminho.read_text(encoding="utf-8"))
        if not isinstance(origem, dict) or origem.get("formato") != 1:
            raise ValueError("Formato inválido")
        return [origem["modelo"]]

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
        self._gravacoes.waitForDone()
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


def _aviso_fecho_3d(parent, artigos, bloqueio):
    caixa = QMessageBox(parent)
    caixa.setWindowTitle("Alterações no configurador 3D")
    caixa.setTextFormat(Qt.TextFormat.PlainText)
    n = len(artigos)
    caixa.setText("1 artigo por atualizar" if n == 1 else f"{n} artigos por atualizar")
    nomes = ["• " + a["nome"] + (" · só rascunho" if a["protegido"] and not bloqueio else "")
             for a in artigos]
    if len(nomes) > 10:
        caixa.setDetailedText("\n".join(nomes))
        nomes = nomes[:10] + [f"Mais {n-10} nos detalhes."]
    atualizar = not bloqueio and any(not a["protegido"] for a in artigos)
    aviso = bloqueio or ("Atualizar apenas os artigos disponíveis antes de fechar?" if atualizar
                         else "Todos os artigos estão protegidos. O custeio será mantido.")
    caixa.setInformativeText("\n".join(nomes) + "\n\n" + aviso)
    if atualizar:
        sim = caixa.addButton("Atualizar orçamento", QMessageBox.ButtonRole.AcceptRole)
        sim.setToolTip("Cria ou recalcula os artigos indicados sem proteção. Pode substituir linhas de custeio. Os protegidos ficam em rascunho.")
    local = caixa.addButton("Só guardar rascunho", QMessageBox.ButtonRole.ActionRole)
    local.setToolTip("Guarda o desenho localmente e fecha o 3D. Mantém os itens, preços e custeios gravados no Martelo.")
    voltar = caixa.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
    voltar.setToolTip("Volta ao configurador para rever os artigos sem atualizar o orçamento.")
    caixa.setDefaultButton(voltar)
    caixa.setEscapeButton(voltar)
    return caixa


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
        self.ponte.pedir_fecho.connect(self._fim_confirmado)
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

    def _fim_confirmado(self):
        self._pode_fechar = True
        self.close()

    def closeEvent(self, evento):
        if getattr(self, "_pode_fechar", False) or self.vista.url().fileName() != "index.html":
            return super().closeEvent(evento)
        evento.ignore()
        if getattr(self, "_a_fechar", False):
            return
        self._a_fechar = True

        def decidir(n):
            self._a_fechar = False
            if n == -1:
                self.status_label.setText("Conclua a operação ou feche o painel aberto antes de sair.")
                return
            gravar = False
            if n:
                info = json.loads(n)
                artigos = info["artigos"]
                if artigos:
                    caixa = _aviso_fecho_3d(self, artigos, info["bloqueio"])
                    caixa.exec()
                    botao = caixa.clickedButton()
                    if not botao or caixa.buttonRole(botao) == QMessageBox.ButtonRole.RejectRole:
                        return
                    gravar = caixa.buttonRole(botao) == QMessageBox.ButtonRole.AcceptRole
            if n is None:
                self._fim_confirmado()
            else:
                self.vista.page().runJavaScript("window.finalizar3D(" + json.dumps(gravar) + ")")

        self.vista.page().runJavaScript("window.detalhesFecho3D?.()", decidir)

    def done(self, resultado: int) -> None:
        """Save what was being typed and wait for the running work."""
        from app.services import orcamento_passos_service
        orcamento_passos_service.DESBLOQUEADAS.discard(self.orcamento_versao_id)  # volta a ficar bloqueada
        espera = QEventLoop()
        self.vista.page().runJavaScript(
            "window.guardaJa ? guardaJa() : 0", lambda _: espera.quit()
        )
        QTimer.singleShot(1500, espera.quit)
        espera.exec(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
        self.ponte.esperar()
        falha = getattr(self.ponte.pedidos, "falha_rascunho", None)
        if falha:
            # A última gravação do rascunho falhou: dizê-lo, em vez de fechar como se estivesse guardado.
            diario_bordo.registar_erro("Configurar 3D", f"rascunho por guardar ao fechar: {falha}")
            QMessageBox.warning(
                self,
                "Rascunho 3D por guardar",
                "As últimas alterações ao desenho 3D não ficaram guardadas neste computador.\n\n"
                "A última cópia válida do rascunho mantém-se e é a que abre da próxima vez.\n"
                "O custeio e os itens já gravados no orçamento não foram alterados.",
            )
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
