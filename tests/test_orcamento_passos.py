"""Janela «Montar por passos»: o preço vem do custeio e nada fica gravado sem querer."""

from __future__ import annotations

import json
from decimal import Decimal
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models import (
    Cliente,
    DefMateriaPrima,
    Orcamento,
    OrcamentoItem,
    OrcamentoItemCusteioLinha,
    OrcamentoValuesetLinha,
    OrcamentoVersao,
)
from app.repositories.def_peca_repository import DefPecaRepository
from app.services import orcamento_passos_dados_service as dados
from app.services.def_modulo_service import (
    CriarDefModuloData,
    CriarDefModuloLinhaData,
    DefModuloService,
)
from app.services.orcamento_passos_service import OrcamentoPassosService


@pytest.fixture()
def base(tmp_path):
    """Budget with one ValueSet board and a one-piece module (file database)."""
    engine = create_engine(f"sqlite:///{tmp_path / 'b.sqlite'}")

    # O pysqlite só respeita savepoints se o BEGIN for nosso.
    @event.listens_for(engine, "connect")
    def _sem_begin(ligacao, _registo):
        ligacao.isolation_level = None

    @event.listens_for(engine, "begin")
    def _begin(ligacao):
        ligacao.exec_driver_sql("BEGIN")

    Base.metadata.create_all(engine)
    with Session(engine) as s:
        cliente = Cliente(nome="Cliente de teste")
        s.add(cliente)
        s.flush()
        orcamento = Orcamento(ano=2026, num_orcamento="269999", cliente_id=cliente.id)
        s.add(orcamento)
        s.flush()
        versao = OrcamentoVersao(
            orcamento_id=orcamento.id,
            numero_versao=1,
            codigo_versao="269999_01",
            estado="Falta Orçamentar",
        )
        s.add(versao)
        s.flush()
        for ref, nome, preco, un in (
            ("PLC1", "AGL BRANCO 19MM", "6", "M2"),
            ("PLC2", "AGL CARVALHO 19MM", "12", "M2"),
            ("FER1", "PORTA CALCAS PRETO", "20", "UND"),
        ):
            s.add(
                DefMateriaPrima(
                    ref_le=ref,
                    descricao=nome,
                    preco_tabela=Decimal(preco),
                    preco_liquido=Decimal(preco),
                    unidade=un,
                    comprimento=Decimal("2750"),
                    largura=Decimal("1830"),
                    espessura=Decimal("19"),
                )
            )
        s.add(
            OrcamentoValuesetLinha(
                orcamento_versao_id=versao.id,
                chave="MATERIAL_LATERAIS",
                codigo_opcao="BRANCO",
                nome_opcao="Branco",
                padrao=True,
                prioridade=1,
                ordem=1,
                ref_le="PLC1",
                descricao_no_orcamento="AGL BRANCO 19MM",
                preco_liquido=Decimal("6"),
                unidade="M2",
                comp_mp=Decimal("2750"),
                larg_mp=Decimal("1830"),
                esp_mp=Decimal("19"),
                ativo=True,
            )
        )
        lateral = DefPecaRepository(s).create_def_peca(
            codigo="LATERAL",
            nome="Lateral",
            descricao=None,
            grupo="LATERAIS",
            tipo_peca="SIMPLES",
            chave_valueset_material="MATERIAL_LATERAIS",
        )
        s.flush()
        modulo = DefModuloService(s).criar(
            CriarDefModuloData(
                codigo="ROUP",
                nome="Roupeiro",
                user_id=7,
                categoria="ROUPEIROS",
                linhas=[
                    CriarDefModuloLinhaData(
                        ordem=1,
                        tipo_linha="DIVISAO_INDEPENDENTE",
                        qt_mod="1",
                        comp="H",
                        larg="L",
                        esp="P",
                    ),
                    CriarDefModuloLinhaData(
                        ordem=2,
                        tipo_linha="PECA",
                        def_peca_id=lateral.id,
                        def_peca_codigo="LATERAL",
                        comp="HM",
                        larg="PM",
                        chave_valueset="MATERIAL_LATERAIS",
                        qt_und="2",
                    ),
                ],
            )
        )
        s.commit()
        ids = SimpleNamespace(
            engine=engine, versao=versao.id, modulo=modulo.modulo.id, peca=lateral.id
        )
    yield ids
    engine.dispose()


def _artigo(base, **extra) -> dict:
    modulo = {"u": "m1", "modulo_id": base.modulo, "comp": "H", "larg": "L", "esp": "P"}
    return {
        "codigo": "R1", "nome": "R1", "qt": 1, "H": 2500, "L": 1000, "P": 600,
        "mods": [modulo], **extra,
    }  # fmt: skip


def _contar(base, modelo) -> int:
    with Session(base.engine) as s:
        return s.scalar(select(func.count()).select_from(modelo))


def _linha(montado, codigo):
    return next(linha for linha in montado.linhas if linha["cod"] == codigo)


def test_simular_calcula_e_nao_grava_nada(base) -> None:
    montado = OrcamentoPassosService(base.engine).simular(base.versao, _artigo(base))

    lateral = _linha(montado, "LATERAL")
    assert (lateral["c"], lateral["l"], lateral["qt"]) == (2500, 600, 2)
    assert lateral["custo"] > 0
    assert montado.preco_unitario > 0
    for modelo in (OrcamentoItem, OrcamentoItemCusteioLinha):
        assert _contar(base, modelo) == 0


def test_criar_grava_o_item_com_o_preco_simulado(base) -> None:
    servico = OrcamentoPassosService(base.engine)
    simulado = servico.simular(base.versao, _artigo(base))

    criado = servico.criar(base.versao, _artigo(base, descricao="ROUPEIRO"))

    assert criado.preco_unitario == simulado.preco_unitario
    with Session(base.engine) as s:
        item = s.get(OrcamentoItem, criado.item_id)
        assert (item.codigo, item.descricao) == ("R1", "ROUPEIRO")
        assert item.preco_unitario == criado.preco_unitario


def test_criar_que_falha_a_meio_nao_deixa_item(base) -> None:
    artigo = _artigo(base, pecas=[{"u": "p1", "mod": "m1", "ref": "PLC2"}])

    with pytest.raises(ValueError, match="placa"):
        OrcamentoPassosService(base.engine).criar(base.versao, artigo)

    assert _contar(base, OrcamentoItem) == 0


def test_material_no_artigo_e_so_numa_linha(base) -> None:
    servico = OrcamentoPassosService(base.engine)
    normal = servico.simular(base.versao, _artigo(base))
    chave = _linha(normal, "LATERAL")["k"]

    no_artigo = servico.simular(
        base.versao, _artigo(base, vs={"MATERIAL_LATERAIS": {"ref": "PLC2"}})
    )
    na_linha = servico.simular(
        base.versao, _artigo(base, aj={chave: {"ref": "PLC2", "qt": 1}})
    )

    assert _linha(no_artigo, "LATERAL")["ref"] == "PLC2"
    assert no_artigo.preco_unitario > normal.preco_unitario
    assert _linha(na_linha, "LATERAL")["ref"] == "PLC2"
    assert _linha(na_linha, "LATERAL")["qt"] == 1


def test_juntar_ferragem_peca_e_tirar_linha(base) -> None:
    servico = OrcamentoPassosService(base.engine)
    chave = _linha(servico.simular(base.versao, _artigo(base)), "LATERAL")["k"]

    montado = servico.simular(
        base.versao,
        _artigo(
            base,
            pecas=[
                {"u": "p1", "mod": "m1", "ref": "FER1", "qt": 2},
                {"u": "p2", "mod": "m1", "peca_id": base.peca, "qt": 1},
            ],
            aj={chave: {"fora": True}, "m9:1:ANTIGA": {"qt": 1}},
        ),
    )

    assert _linha(montado, "FER1")["qt"] == 2
    assert _linha(montado, "FER1")["custo"] >= 40
    assert chave not in [linha["k"] for linha in montado.linhas]
    assert any(linha["u"] == "p2" for linha in montado.linhas)
    assert any("ANTIGA" in aviso for aviso in montado.avisos)


def test_material_do_orcamento_passa_a_primeira_opcao(base) -> None:
    servico = OrcamentoPassosService(base.engine)

    servico.gravar_valueset_orcamento(
        base.versao, {"MATERIAL_LATERAIS": {"ref": "PLC2"}}
    )

    with Session(base.engine) as s:
        linhas = s.scalars(
            select(OrcamentoValuesetLinha).order_by(OrcamentoValuesetLinha.prioridade)
        ).all()
        assert [(l.ref_le, l.prioridade, l.padrao) for l in linhas] == [
            ("PLC2", 1, True),
            ("PLC1", 2, False),
        ]
    montado = servico.simular(base.versao, _artigo(base))
    assert _linha(montado, "LATERAL")["ref"] == "PLC2"


def test_artigo_com_preco_a_mao(base) -> None:
    artigo = {"nome": "Porta WC", "tipo": "OUTRO", "qt": 1, "preco_manual": 350}

    criado = OrcamentoPassosService(base.engine).criar(base.versao, artigo)

    assert criado.preco_unitario == Decimal("350")


def test_dados_iniciais_e_pesquisa(base) -> None:
    with Session(base.engine) as s:
        inicio = dados.dados_iniciais(s, base.versao, 7)
        achados = dados.procurar_materias(s, "preto calcas", placas=False)

    assert inicio["orcamento"]["codigo"] == "269999_01"
    assert inicio["vs"]["MATERIAL_LATERAIS"]["ops"][0]["ref"] == "PLC1"
    assert inicio["modulos"][0]["roupeiro"]
    assert [m["ref"] for m in achados] == ["FER1"]
    json.dumps(inicio)  # vai para a página: tem de passar a JSON


def test_resumo_do_modulo_multiplica_pelos_pais() -> None:
    def linha(ordem, tipo, codigo, qt, pai=None):
        return SimpleNamespace(
            ordem=ordem, tipo_linha=tipo, codigo=codigo, qt_mod="1", qt_und=qt,
            linha_pai_ordem=pai,
        )  # fmt: skip

    resumo = dados.resumo_modulo(
        [
            linha(1, "PECA_COMPOSTA", "PORTA_DUPLA+DOBRADICA", "1"),
            linha(2, "PECA", "PORTA_ABRIR", "2", pai=1),
            linha(3, "PECA_COMPOSTA", "GAVETA", "3"),
            linha(4, "PECA", "FRENTE_GAVETA", "1", pai=3),
            linha(5, "FERRAGEM", "VARAO", "1"),
        ]
    )

    assert resumo == {"portas": 2, "gavetas": 3, "prateleiras": 0, "varoes": 1}


def test_desenhos_deixa_de_fora_o_que_o_martelo_escreve(tmp_path, monkeypatch) -> None:
    (tmp_path / "01").mkdir()
    for nome in ("01/Roup.jpg", "ORC_1.png", "261168_01_JF.pdf", "Resumo_Custos_1.pdf", "x.txt"):
        (tmp_path / nome).write_bytes(b"x")
    monkeypatch.setattr(
        dados,
        "OrcamentoExportService",
        lambda _s: SimpleNamespace(pasta_orcamento_atual=lambda _v: tmp_path),
    )

    assert [f["nome"] for f in dados.desenhos(None, 1)] == ["Roup.jpg", "ORC_1.png"]


def test_rascunho_fica_no_computador(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    caminho = dados.caminho_rascunho("martelo_v3", 5)

    assert dados.ler_rascunho(caminho) is None
    dados.guardar_rascunho(caminho, {"a": ["ç"]})
    assert dados.ler_rascunho(caminho) == {"a": ["ç"]}


def test_botao_na_pagina_de_items_abre_e_atualiza(monkeypatch) -> None:
    from PySide6.QtWidgets import QApplication

    from app.ui.dialogs import orcamento_passos_dialog as janela
    from app.ui.pages import orcamento_items_page as pagina_mod

    QApplication.instance() or QApplication([])
    chamadas = []
    monkeypatch.setattr(
        pagina_mod.OrcamentoItemsPage,
        "carregar_items",
        lambda self: chamadas.append("carregar"),
    )
    monkeypatch.setattr(
        janela,
        "abrir_orcamento_passos",
        lambda v, c, p, ao_mudar=None: (chamadas.append((v, c)), ao_mudar(), True)[-1],
    )
    pagina = pagina_mod.OrcamentoItemsPage(
        7, "269999_01", on_items_changed=lambda: chamadas.append("mudou")
    )
    assert pagina.passos_button.toolTip()
    assert pagina.passos_button.text() == "Configurar 3D"
    chamadas.clear()

    pagina.passos_button.click()

    assert chamadas == [(7, "269999_01"), "carregar", "mudou"]
    pagina.close()


def test_pedidos_da_pagina_so_abrem_desenhos_listados(base, monkeypatch) -> None:
    from app.ui.dialogs.orcamento_passos_dialog import PAGINA, PedidosPassos

    pedidos = PedidosPassos(base.engine, base.versao, 7)

    assert pedidos.responder("pagina", {"caminho": "C:/outro.pdf", "pagina": 0}) is None
    assert PAGINA.exists()


def _criar_e_ler(base):
    servico = OrcamentoPassosService(base.engine)
    item_id = servico.criar(base.versao, _artigo(base)).item_id
    return servico, item_id, servico.ler_item(base.versao, item_id)


def _mudar(lido, **extra) -> dict:
    return {"item_id": lido["item"]["id"], "marca": lido["marca"], **extra}


def test_item_reaberto_sem_mexer_fica_igual(base) -> None:
    servico, item_id, lido = _criar_e_ler(base)

    assert (lido["item"]["H"], lido["item"]["L"]) == (2500, 1000)
    igual = servico.criar(base.versao, _mudar(lido))

    assert float(igual.preco_unitario) == lido["item"]["preco"]
    assert servico.ler_item(base.versao, item_id)["marca"] == lido["marca"]
    assert _contar(base, OrcamentoItem) == 1


def test_alteracao_no_custeio_aparece_a_mao_e_nao_se_perde(base) -> None:
    servico, item_id, antigo = _criar_e_ler(base)
    with Session(base.engine) as s:
        linha = s.scalar(
            select(OrcamentoItemCusteioLinha).where(
                OrcamentoItemCusteioLinha.orcamento_item_id == item_id,
                OrcamentoItemCusteioLinha.codigo == "LATERAL",
            )
        )
        linha.ref_le, linha.material_editado_localmente = "PLC2", True
        s.commit()

    with pytest.raises(ValueError, match="alterado no Martelo"):
        servico.criar(base.versao, _mudar(antigo, H=2600))

    lido = servico.ler_item(base.versao, item_id)
    lateral = next(linha for linha in lido["linhas"] if linha["cod"] == "LATERAL")
    assert (lateral["ref"], lateral["mao"]) == ("PLC2", ["material"])
    montado = servico.criar(
        base.versao, _mudar(lido, H=2600, vs={"MATERIAL_LATERAIS": {"ref": "PLC1"}})
    )
    assert _linha(montado, "LATERAL")["ref"] == "PLC2"
    assert _linha(montado, "LATERAL")["c"] == 2600


def test_juntar_e_tirar_modulo_num_item_que_ja_existe(base) -> None:
    servico, item_id, lido = _criar_e_ler(base)
    novo = {**_artigo(base)["mods"][0], "u": "novo"}

    dois = servico.criar(base.versao, _mudar(lido, mods=[novo]))
    assert dois.preco_unitario > lido["item"]["preco"]

    lido = servico.ler_item(base.versao, item_id)
    blocos = [bloco["u"] for bloco in lido["blocos"]]
    assert len(blocos) == 2
    servico.criar(base.versao, _mudar(lido, tirar=[blocos[1]]))
    final = servico.ler_item(base.versao, item_id)
    assert [bloco["u"] for bloco in final["blocos"]] == blocos[:1]


def test_modulos_iguais_contam_todos(base) -> None:
    servico = OrcamentoPassosService(base.engine)
    um = servico.simular(base.versao, _artigo(base))
    modulo = {**_artigo(base)["mods"][0], "iguais": 3}

    tres = servico.simular(base.versao, _artigo(base, mods=[modulo]))

    assert _linha(tres, "LATERAL")["qt"] == _linha(um, "LATERAL")["qt"]
    assert tres.preco_unitario > um.preco_unitario * 2


def test_aplicar_modelo_de_valueset_nao_apaga_as_outras_opcoes(base) -> None:
    from app.models import DefValuesetModelo, DefValuesetModeloLinha

    with Session(base.engine) as s:
        modelo = DefValuesetModelo(codigo="CARV", nome="Carvalho")
        s.add(modelo)
        s.flush()
        s.add(
            DefValuesetModeloLinha(
                def_valueset_modelo_id=modelo.id, chave="MATERIAL_LATERAIS",
                codigo_opcao="CARVALHO", nome_opcao="Carvalho", padrao=True,
                prioridade=1, ordem=1, ref_le="PLC2", preco_liquido=Decimal("12"),
                unidade="M2", ativo=True,
            )
        )  # fmt: skip
        s.commit()
        modelo_id = modelo.id

    OrcamentoPassosService(base.engine).aplicar_modelo(base.versao, modelo_id)

    with Session(base.engine) as s:
        refs = s.scalars(
            select(OrcamentoValuesetLinha.ref_le).order_by(
                OrcamentoValuesetLinha.prioridade
            )
        ).all()
    assert refs == ["PLC2", "PLC1"]


def test_leitura_por_ia_so_envia_imagens(monkeypatch) -> None:
    import sys

    from app.services import desenho_ia_service as ia

    pedidos = []
    leitura = ia.LeituraDesenho(roupeiros=[], materiais=[], notas=[])

    class Cliente:
        def __init__(self, **_):
            self.messages = self

        def parse(self, **pedido):
            pedidos.append(pedido)
            return SimpleNamespace(parsed_output=leitura)

    monkeypatch.setitem(sys.modules, "anthropic", SimpleNamespace(Anthropic=Cliente))
    monkeypatch.setattr(ia, "_ler_chave", lambda: None)
    with pytest.raises(ValueError, match="chave"):
        ia.ler_desenho([b"x"])
    monkeypatch.setattr(ia, "_ler_chave", lambda: "sk-ant-teste")

    assert ia.ler_desenho([b"a", b"b"]) is leitura
    partes = pedidos[0]["messages"][0]["content"]
    assert [parte["type"] for parte in partes].count("image") == 2
    assert {p["text"] for p in partes if p["type"] == "text"} == {
        "Imagem 1:", "Imagem 2:", "Lê este pedido.",
    }  # fmt: skip


def test_chave_da_ia_tem_de_parecer_uma_chave() -> None:
    from app.services import desenho_ia_service as ia

    with pytest.raises(ValueError, match="sk-ant"):
        ia.guardar_chave("password")


def _folha_jpeg() -> bytes:
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QImage

    imagem = QImage(1000, 1400, QImage.Format.Format_RGB32)
    imagem.fill(0xFFFFFFFF)
    memoria = QBuffer()
    memoria.open(QIODevice.OpenModeFlag.WriteOnly)
    imagem.save(memoria, "JPG")
    return bytes(memoria.data())


def _ollama_simulado(monkeypatch, respostas: list) -> list:
    import io

    from app.services import ollama_local

    pedidos = []
    monkeypatch.setattr(
        ollama_local,
        "_modelos",
        lambda: [
            {"name": "texto:8b", "capabilities": ["completion"]},
            {"name": "olhos:9b", "capabilities": ["completion", "vision"]},
        ],
    )

    def abrir(pedido, **_):
        pedidos.append(json.loads(pedido.data))
        conteudo = json.dumps(respostas.pop(0))
        return io.BytesIO(json.dumps({"message": {"content": conteudo}}).encode())

    monkeypatch.setattr(ollama_local, "abrir", abrir)
    return pedidos


def test_leitura_local_ve_a_pagina_e_depois_cada_roupeiro(monkeypatch) -> None:
    from app.services import desenho_local_service as local

    roupeiro = {
        "nome": "R1", "quantidade": 1, "altura": 2570, "largura": 2300,
        "profundidade": 600, "led": False, "portas": "de abrir", "caixa": [40, 10, 640, 200],
    }  # fmt: skip
    pedidos = _ollama_simulado(
        monkeypatch,
        [
            {
                "roupeiros": [roupeiro, {**roupeiro, "nome": "R2", "caixa": []}],
                "materiais": [{"onde": "interior", "texto": "linho"}],
            },
            {
                "escrito_a_esquerda": "Parede",
                "escrito_a_direita": "Linda",
                "largura_cm": 280,
            },
        ],
    )
    passos = []

    leitura = local.ler_desenho([_folha_jpeg()], passos.append)

    assert {pedido["model"] for pedido in pedidos} == {"olhos:9b"}
    assert len(pedidos) == 2  # o R2 não tem recorte: só leva a primeira leitura
    r1, r2 = leitura.roupeiros
    assert (r1.lado_esquerdo, r1.lado_direito) == ("parede", "não se vê")
    assert "Largura: 2300 ou 2800 mm?" in r1.duvidas
    assert (r2.nome, r2.lado_esquerdo) == ("R2", "não se vê")
    assert leitura.materiais[0].texto == "linho"
    assert len(passos) == 3


def test_leitura_local_para_quando_a_janela_fecha(monkeypatch) -> None:
    from app.services import desenho_local_service as local

    roupeiro = {
        "nome": "R1", "quantidade": 1, "altura": None, "largura": None,
        "profundidade": None, "led": False, "portas": "de abrir", "caixa": [0, 0, 900, 900],
    }  # fmt: skip
    pedidos = _ollama_simulado(
        monkeypatch, [{"roupeiros": [roupeiro], "materiais": []}]
    )

    with pytest.raises(ValueError, match="interrompida"):
        local.ler_desenho([_folha_jpeg()], parar=lambda: True)
    assert len(pedidos) == 1


def test_leitura_local_sem_modelo_que_veja_imagens(monkeypatch) -> None:
    from app.services import desenho_local_service as local
    from app.services import ollama_local

    monkeypatch.setattr(ollama_local, "_modelos", lambda: [])

    with pytest.raises(ValueError, match="Ollama"):
        local.ler_desenho([b""])
