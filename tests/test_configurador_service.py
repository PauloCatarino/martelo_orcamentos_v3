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
