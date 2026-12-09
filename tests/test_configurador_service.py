"""Testes do serviço do configurador 3D: guardar o desenho de um item (fase C)."""

from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models import OrcamentoItem, OrcamentoItemConfiguracao
from app.services.configurador_service import VERSAO_FORMATO, ConfiguradorService
from test_configurador_traducao import _config
from test_orcamento_passos import _contar, base  # noqa: F401 - fixture partilhada


def test_criar_grava_o_item_e_o_desenho(base) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)
    config = _config(base.peca)

    montado = servico.criar(base.versao, config)

    assert montado.preco_unitario > 0
    assert servico.ler(montado.item_id) == config
    with Session(base.engine) as s:
        linha = s.query(OrcamentoItemConfiguracao).one()
        assert (linha.orcamento_item_id, linha.versao_formato) == (montado.item_id, VERSAO_FORMATO)


def test_simular_nao_grava_item_nem_desenho(base) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)

    simulado = servico.simular(base.versao, _config(base.peca))

    assert simulado.preco_unitario > 0
    assert _contar(base, OrcamentoItem) == 0
    assert _contar(base, OrcamentoItemConfiguracao) == 0


def test_guardar_outra_vez_substitui_o_desenho(base) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)
    item_id = servico.criar(base.versao, _config(base.peca)).item_id
    novo = _config(base.peca, nome="R1 alterado")

    assert servico.guardar(item_id, novo) is True

    assert servico.ler(item_id)["nome"] == "R1 alterado"
    assert _contar(base, OrcamentoItemConfiguracao) == 1


def test_item_sem_desenho(base) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)

    assert servico.ler(999) is None
    assert servico.itens_com_desenho([999]) == set()
    assert servico.itens_com_desenho([]) == set()


def test_itens_com_desenho(base) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)
    item_id = servico.criar(base.versao, _config(base.peca)).item_id

    assert servico.itens_com_desenho([item_id, 999]) == {item_id}


def test_base_sem_a_tabela_nova_nao_da_erro(base) -> None:  # noqa: F811
    """Antes de a migração ser aplicada, o Martelo trabalha como sempre."""
    with base.engine.begin() as ligacao:
        ligacao.execute(text("DROP TABLE orcamento_item_configuracoes"))
    servico = ConfiguradorService(base.engine)

    montado = servico.criar(base.versao, _config(base.peca))

    assert montado.preco_unitario > 0
    assert _contar(base, OrcamentoItem) == 1
    assert servico.ler(montado.item_id) is None
    assert servico.guardar(montado.item_id, {"H": 1}) is False
    assert servico.itens_com_desenho([montado.item_id]) == set()


def test_desenho_de_uma_versao_mais_recente_nao_abre(base) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)
    item_id = servico.criar(base.versao, _config(base.peca)).item_id
    with Session(base.engine) as s:
        s.query(OrcamentoItemConfiguracao).update({"versao_formato": VERSAO_FORMATO + 1})
        s.commit()

    with pytest.raises(ValueError, match="mais recente"):
        servico.ler(item_id)


# ---------- pedidos da página 3D (janela «Configurar 3D») ----------

def _pedidos(base, monkeypatch, tmp_path):  # noqa: F811
    from sqlalchemy.orm import sessionmaker

    from app.ui.dialogs import orcamento_passos_dialog as janela

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(janela, "SessionLocal", sessionmaker(bind=base.engine, future=True))
    return janela.PedidosPassos(base.engine, base.versao, 7)


def test_pagina_3d_arranca_com_os_codigos_da_biblioteca(base, monkeypatch, tmp_path) -> None:  # noqa: F811
    pedidos = _pedidos(base, monkeypatch, tmp_path)

    inicio = pedidos.responder("cfg_inicio", {})

    assert inicio["codigo"] == "269999_01"
    assert inicio["cliente"] == "Cliente de teste"
    assert inicio["pecas"] == {"LATERAL": base.peca}
    assert inicio["rascunho"] is None


def test_pagina_3d_simula_cria_e_guarda_o_rascunho(base, monkeypatch, tmp_path) -> None:  # noqa: F811
    from app.ui.dialogs.orcamento_passos_dialog import _ACOES_QUE_GRAVAM, PAGINA_3D

    pedidos = _pedidos(base, monkeypatch, tmp_path)
    config = _config(base.peca)

    simulado = pedidos.responder("cfg_simular", {"config": config})
    assert simulado["preco"] > 0
    assert _contar(base, OrcamentoItem) == 0

    criado = pedidos.responder("cfg_criar", {"config": config})
    assert criado["preco"] == simulado["preco"]
    assert criado["desenho_guardado"] is True
    assert _contar(base, OrcamentoItem) == 1
    assert "cfg_criar" in _ACOES_QUE_GRAVAM

    assert pedidos.responder("cfg_guardar", {"projeto": {"modules": [], "title": "x"}}) is True
    assert pedidos.responder("cfg_inicio", {})["rascunho"]["projeto"]["title"] == "x"
    assert pedidos.rascunho_3d != pedidos.rascunho
    assert PAGINA_3D.exists()


def test_materias_primas_para_a_pagina_3d(base) -> None:  # noqa: F811
    from app.services.orcamento_passos_dados_service import materias_para_configurador

    with Session(base.engine) as s:
        materias = materias_para_configurador(s)

    assert set(materias) == {"PLC1", "PLC2", "FER1"}
    assert materias["PLC1"]["preco"] == 6.0
    assert (materias["PLC1"]["un"], materias["PLC1"]["esp"]) == ("M2", 19.0)


def test_os_ficheiros_da_pagina_3d_nao_levam_precos() -> None:
    """O repositório é público: preços e tarifas só chegam à página vindos da base."""
    from app.ui.dialogs.orcamento_passos_dialog import PAGINA_3D

    pasta = PAGINA_3D.parent
    assert "window.MATERIAS_PRIMAS || {}" in (pasta / "materias_primas.js").read_text(encoding="utf-8")
    assert '"preco"' not in (pasta / "materias_primas.js").read_text(encoding="utf-8")
    assert "materials: {}" in (pasta / "catalogo.js").read_text(encoding="utf-8")


def test_pagina_3d_recebe_os_itens_do_orcamento_e_o_pedido(base, monkeypatch, tmp_path) -> None:  # noqa: F811
    from app.services import orcamento_passos_dados_service as dados

    pedidos = _pedidos(base, monkeypatch, tmp_path)
    criado = pedidos.responder("cfg_criar", {"config": {**_config(base.peca), "desenho": {"name": "R1", "w": 1000}}})
    dados.guardar_rascunho(
        pedidos.rascunho,
        {"a": [
            {"u": "a1", "n": "R7", "H": 2500, "L": 1200, "P": 600, "qt": 2},
            {"u": "a2", "n": "R8", "H": 2500, "L": None, "P": 600},      # sem largura: ainda não entra
            {"u": "a3", "n": "R1", "H": 2500, "L": 1000, "P": 600, "item": criado["item_id"]},  # já está no Martelo
            {"u": "a4", "man": True, "n": "Porta de passagem", "pm": 150},  # preço à mão: não é um roupeiro
        ]},
    )

    inicio = pedidos.responder("cfg_inicio", {})

    assert [(i["id"], i["nome"], i["H"], i["L"], i["P"]) for i in inicio["itens"]] == [(criado["item_id"], "R1", 2500.0, 1000.0, 600.0)]
    assert inicio["itens"][0]["desenho"] == {"name": "R1", "w": 1000}
    assert inicio["itens"][0]["preco"] == criado["preco"]
    assert inicio["pedido"] == [{"u": "a1", "n": "R7", "qt": 2, "H": 2500.0, "L": 1200.0, "P": 600.0}]


def test_pedido_do_rascunho_vazio() -> None:
    from app.services.orcamento_passos_dados_service import pedido_do_rascunho

    assert pedido_do_rascunho(None) == []
    assert pedido_do_rascunho({}) == []
