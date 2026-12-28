"""Migração 127: a peça «Enchimento Guarnição[2200]» nasce como cópia da [2000]."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from sqlalchemy import select

from app.models import DefOperacao, DefPeca, DefPecaOperacao, DefPecaUserPref, User
from scripts.create_remates_guarnicoes import seed_remates_guarnicoes

_CAMINHO = Path(__file__).resolve().parents[1] / "alembic" / "versions" / "20261228_127_enchimento_guarnicao_2200.py"
_spec = importlib.util.spec_from_file_location("migracao_127", _CAMINHO)
migracao = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(migracao)


def _peca(session, codigo: str) -> DefPeca | None:
    return session.execute(select(DefPeca).where(DefPeca.codigo == codigo)).scalar_one_or_none()


def test_cadeia_de_revisoes() -> None:
    assert migracao.revision == "20261228_127"
    assert migracao.down_revision == "20261226_126"


def test_sem_a_2000_nao_faz_nada(session) -> None:
    assert migracao.criar_enchimento_2200(session.connection()) is False
    assert _peca(session, migracao.NOVA) is None


def test_copia_a_2000_e_nao_duplica(session) -> None:
    for codigo in ("CORTE_PAINEL", "ORLAGEM_PECA"):
        session.add(DefOperacao(codigo=codigo, nome=codigo.title(), ativo=True))
    utilizador = User(username="paulo", nome="Paulo", email="p@x.pt", password_hash="x", role="user")
    session.add(utilizador)
    session.flush()
    seed_remates_guarnicoes(session)
    origem = _peca(session, migracao.ORIGEM)
    session.add(DefPecaUserPref(user_id=utilizador.id, def_peca_id=origem.id, favorito=True))
    session.commit()
    total = len(session.execute(select(DefPeca)).scalars().all())

    assert migracao.criar_enchimento_2200(session.connection()) is True
    assert migracao.criar_enchimento_2200(session.connection()) is False  # segunda vez: nada
    session.expire_all()

    nova = _peca(session, migracao.NOVA)
    assert len(session.execute(select(DefPeca)).scalars().all()) == total + 1
    assert nova.nome == "Enchimento Guarnição[2200]"
    assert (nova.orla_c1, nova.orla_c2, nova.orla_l1, nova.orla_l2) == (2, 2, 0, 0)
    assert (origem.orla_c1, origem.orla_c2, origem.orla_l1, origem.orla_l2) == (2, 0, 0, 0)  # a [2000] não muda
    for campo in ("grupo", "tipo_peca", "natureza", "orientacao", "funcao", "formula_comp", "formula_larg",
                  "chave_valueset_material", "permite_acabamento", "sem_material", "ativo", "usa_orlas"):  # fmt: skip
        assert getattr(nova, campo) == getattr(origem, campo), campo
    assert nova.revisao_serie != origem.revisao_serie and nova.revisao_numero == 1

    def operacoes(peca_id: int) -> list[tuple]:
        linhas = session.execute(select(DefPecaOperacao).where(DefPecaOperacao.def_peca_id == peca_id)).scalars().all()
        return sorted((l.def_operacao_id, l.ordem, l.regra_calculo, l.obrigatorio, l.ativo) for l in linhas)

    assert operacoes(nova.id) == operacoes(origem.id) and len(operacoes(nova.id)) == 2
    prefs = session.execute(select(DefPecaUserPref).where(DefPecaUserPref.def_peca_id == nova.id)).scalars().all()
    assert [(p.user_id, p.favorito) for p in prefs] == [(utilizador.id, True)]
