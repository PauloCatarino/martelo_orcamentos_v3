"""Auditoria de 26-12-2026 (achado 8): avisar no login quando o programa e a base de dados
não são da mesma versão."""

from __future__ import annotations

from pathlib import Path

from alembic.script import ScriptDirectory

from app.services import versoes_postos
from app.services.versoes_postos import REVISAO_ESPERADA, aviso_versao


def test_revisao_esperada_e_a_cabeca_do_alembic():
    """Migração nova? Subir ``REVISAO_ESPERADA`` em ``app/services/versoes_postos.py``."""
    cabeca = ScriptDirectory(str(Path(__file__).parents[1] / "alembic")).get_current_head()
    assert REVISAO_ESPERADA == cabeca


def test_aviso_de_versao():
    assert aviso_versao("20261213_125", "20261213_125") is None
    antigo = aviso_versao("20270105_126", "20261213_125", "1.0.44")
    assert "versão antiga do Martelo (1.0.44)" in antigo and "Atualize" in antigo
    por_migrar = aviso_versao("20261213_124", "20261213_125")
    assert "ainda não foi atualizada" in por_migrar and "Paulo" in por_migrar
    assert aviso_versao(None, "20261213_125") is None       # não se leu: não se avisa
    assert "Fale com o Paulo" in aviso_versao("abc", "20261213_125")


def test_falha_a_ler_a_revisao_nao_impede_o_login(monkeypatch):
    from app.db import session

    def rebenta():
        raise RuntimeError("sem ligação")

    monkeypatch.setattr(session, "SessionLocal", rebenta)
    assert versoes_postos.revisao_da_base() is None


def test_falha_a_ler_a_revisao_deixa_o_codigo_do_mysql_no_diario(monkeypatch, caplog):
    """Auditoria de 31-12-2026: o aviso de versão nunca aparecia e o diário só dizia
    «OperationalError». Com o código (1142 = conta sem direito a ler a tabela) vê-se porquê."""
    from sqlalchemy.exc import OperationalError

    from app.db import session

    def rebenta():
        raise OperationalError("SELECT", {}, Exception(1142, "SELECT command denied to user 'x'@'pc'"))

    monkeypatch.setattr(session, "SessionLocal", rebenta)
    with caplog.at_level("WARNING"):
        assert versoes_postos.revisao_da_base() is None
    assert "OperationalError 1142" in caplog.text
    assert "denied" not in caplog.text and "'x'@'pc'" not in caplog.text
