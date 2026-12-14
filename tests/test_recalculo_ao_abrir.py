"""Abrir a lista de Itens ou o separador Custeio: recalcula se o custeio foi editado, mas só em versões em trabalho.

Resposta do Paulo (14-12-2026): «deve recalcular se for editado»: num orçamento há itens feitos pelo configurador 3D
e itens custeados à mão na tabela. Uma versão já enviada ou bloqueada mantém os preços gravados quando é consultada.
"""
import inspect

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.models import OrcamentoVersao
from app.services.relatorio_consumos_service import RelatorioConsumosService


@pytest.fixture()
def session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine, tables=[OrcamentoVersao.__table__])
    with Session(engine) as s:
        yield s


def _versao(session, estado, bloqueada=False) -> int:
    numero = session.query(OrcamentoVersao).count() + 1
    versao = OrcamentoVersao(
        orcamento_id=1, numero_versao=numero, codigo_versao=f"V{numero}", estado=estado, is_locked=bloqueada,
    )
    session.add(versao)
    session.flush()
    return versao.id


def test_versao_por_enviar_esta_em_trabalho(session):
    from app.domain.orcamento_estados import ESTADO_INICIAL

    servico = RelatorioConsumosService(session)
    assert servico.versao_em_trabalho(_versao(session, ESTADO_INICIAL)) is True
    assert servico.versao_em_trabalho(_versao(session, "Não Enviado")) is True


def test_versao_enviada_ou_bloqueada_nao_esta_em_trabalho(session):
    from app.domain.orcamento_estados import ESTADO_ENVIADO, ESTADO_INICIAL

    servico = RelatorioConsumosService(session)
    assert servico.versao_em_trabalho(_versao(session, ESTADO_ENVIADO)) is False
    assert servico.versao_em_trabalho(_versao(session, ESTADO_INICIAL, bloqueada=True)) is False
    assert servico.versao_em_trabalho(999999) is False


def test_separador_custeio_recalcula_so_em_versao_em_trabalho():
    from app.ui.pages.orcamento_custeio_page import OrcamentoCusteioPage

    fonte = inspect.getsource(OrcamentoCusteioPage.carregar)
    antes, depois = fonte.split("versao_em_trabalho", 1)
    assert "recalcular_versao_se_necessario" in depois
    assert "recalcular_versao_se_necessario" not in antes


def test_lista_de_itens_acompanha_o_custeio_so_em_versao_em_trabalho():
    from app.ui.pages.orcamento_items_page import OrcamentoItemsPage

    fonte = inspect.getsource(OrcamentoItemsPage.carregar_items)
    antes, depois = fonte.split("versao_em_trabalho", 1)
    assert "aplicar_precos_da_versao" in depois
    assert "aplicar_precos_da_versao" not in antes
