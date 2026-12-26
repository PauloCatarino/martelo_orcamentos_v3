"""Abrir a lista de Itens ou o separador Custeio com custos por atualizar: só avisa; recalcula só no botão.

Decisão do Paulo (26-12-2026, auditoria): «só avisar». Substitui a resposta de 14-12-2026 («deve recalcular se for
editado»): consultar deixou de escrever na base, porque com dois colegas no mesmo orçamento o recálculo ao abrir
gravava custos velhos por cima. Uma versão já enviada ou bloqueada continua a manter os preços gravados.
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


def test_separador_custeio_so_avisa_ao_abrir():
    from app.ui.pages.orcamento_custeio_page import OrcamentoCusteioPage

    fonte = inspect.getsource(OrcamentoCusteioPage.carregar)
    assert "recalcular_versao_se_necessario" not in fonte
    assert "custeio_desatualizado" in fonte
    assert "Custos por atualizar" in fonte
    # O recálculo fica só no botão Atualizar (forcar).
    assert fonte.count("recalcular_versao(") == 1
    assert fonte.index("if forcar:") < fonte.index("recalcular_versao(")


def test_lista_de_itens_so_avisa_ao_abrir():
    from app.ui.pages.orcamento_items_page import OrcamentoItemsPage

    fonte = inspect.getsource(OrcamentoItemsPage.carregar_items)
    assert "aplicar_precos_da_versao" not in fonte
    assert "recalcular_versao" not in fonte
    assert "custeio_desatualizado" in fonte
    assert "Custos por atualizar" in fonte
