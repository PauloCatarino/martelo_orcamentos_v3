"""Auditoria 26-12-2026, achado 19: eliminar obra.

A pasta só é apagada DEPOIS de a base confirmar que o registo saiu, e a
confirmação diz quantas ocorrências (tickets) vão com a obra.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy.exc import OperationalError

from app.models import Producao
from app.services import producao_service


@pytest.fixture()
def obra(session):
    processo = Producao(
        codigo_processo="26.1134_01_01_JF_VIVA",
        ano="2026",
        num_enc_phc="1134",
        versao_obra="01",
        versao_plano="01",
        estado="Desenho",
    )
    session.add(processo)
    session.commit()
    return processo


@pytest.fixture(autouse=True)
def pasta_valida(monkeypatch):
    """Por defeito a pasta passa nas verificações de segurança."""
    monkeypatch.setattr(
        producao_service, "validar_pasta_versao", lambda session, caminho, *, nome_esperado: None
    )


def test_pasta_com_nome_inesperado_sai_sem_apagar_nada(
    session, obra, pasta_simulada, monkeypatch
) -> None:
    def recusa(session, caminho, *, nome_esperado):
        raise ValueError("Nome da pasta de versao inesperado")

    monkeypatch.setattr(producao_service, "validar_pasta_versao", recusa)

    with pytest.raises(ValueError):
        producao_service.eliminar_processo_completo(
            session, processo_id=obra.id, apagar_registo=True, apagar_pasta=True
        )

    assert pasta_simulada == []
    session.expire_all()
    assert session.get(Producao, obra.id) is not None


@pytest.fixture()
def pasta_simulada(monkeypatch, tmp_path):
    """Troca a eliminação da pasta por um registo das chamadas."""
    chamadas: list[Path] = []
    caminho = tmp_path / "1134_JF_VIVA" / "01" / "01"
    monkeypatch.setattr(
        producao_service, "caminho_versao_de_processo", lambda session, processo: caminho
    )
    monkeypatch.setattr(
        producao_service,
        "eliminar_pasta_versao",
        lambda session, caminho, *, nome_esperado: chamadas.append(caminho),
    )
    return chamadas


def test_commit_falha_e_a_pasta_nao_e_tocada(session, obra, pasta_simulada, monkeypatch) -> None:
    def commit_que_falha() -> None:
        raise OperationalError("COMMIT", {}, Exception("ligação perdida"))

    monkeypatch.setattr(session, "commit", commit_que_falha)

    with pytest.raises(OperationalError):
        producao_service.eliminar_processo_completo(
            session, processo_id=obra.id, apagar_registo=True, apagar_pasta=True
        )

    assert pasta_simulada == []


def test_registo_sai_primeiro_e_so_depois_a_pasta(session, obra, pasta_simulada) -> None:
    obra_id = obra.id
    producao_service.eliminar_processo_completo(
        session, processo_id=obra_id, apagar_registo=True, apagar_pasta=True
    )

    assert len(pasta_simulada) == 1
    session.expire_all()
    assert session.get(Producao, obra_id) is None


def test_pasta_que_nao_sai_avisa_que_o_registo_ja_foi(session, obra, monkeypatch, tmp_path) -> None:
    obra_id = obra.id
    caminho = tmp_path / "1134_JF_VIVA" / "01" / "01"
    monkeypatch.setattr(
        producao_service, "caminho_versao_de_processo", lambda session, processo: caminho
    )

    def falha(session, caminho, *, nome_esperado):
        raise PermissionError("ficheiro em uso")

    monkeypatch.setattr(producao_service, "eliminar_pasta_versao", falha)

    with pytest.raises(producao_service.PastaNaoApagadaError) as info:
        producao_service.eliminar_processo_completo(
            session, processo_id=obra_id, apagar_registo=True, apagar_pasta=True
        )

    assert str(caminho) in str(info.value)
    assert "NÃO foi apagada" in str(info.value)
    session.expire_all()
    assert session.get(Producao, obra_id) is None


def test_so_a_pasta_o_erro_passa_tal_e_qual(session, obra, monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(
        producao_service,
        "caminho_versao_de_processo",
        lambda session, processo: tmp_path / "x",
    )

    def falha(session, caminho, *, nome_esperado):
        raise PermissionError("ficheiro em uso")

    monkeypatch.setattr(producao_service, "eliminar_pasta_versao", falha)

    with pytest.raises(PermissionError) as info:
        producao_service.eliminar_processo_completo(
            session, processo_id=obra.id, apagar_registo=False, apagar_pasta=True
        )

    assert not isinstance(info.value, producao_service.PastaNaoApagadaError)
    assert session.get(Producao, obra.id) is not None


def test_confirmacao_diz_quantas_ocorrencias_se_perdem() -> None:
    from types import SimpleNamespace

    from app.ui.pages.producao_page import ProducaoPage

    falso = SimpleNamespace(_format_value=lambda valor: str(valor))
    processo = SimpleNamespace(codigo_processo="26.1134_01_01")

    def mensagem(**kwargs) -> str:
        return ProducaoPage._mensagem_confirmacao_eliminacao(
            falso, processo, caminho_pasta="P:\\obra", **kwargs
        )

    com = mensagem(apagar_registo=True, apagar_pasta=True, ocorrencias=3)
    assert "3 ocorrência(s) (tickets)" in com
    assert "3 ocorrência(s)" in mensagem(
        apagar_registo=True, apagar_pasta=False, ocorrencias=3
    )
    # Sem ocorrências não diz nada; só a pasta também não (os tickets ficam).
    assert "ocorrência" not in mensagem(apagar_registo=True, apagar_pasta=True)
    assert "ocorrência" not in mensagem(
        apagar_registo=False, apagar_pasta=True, ocorrencias=3
    )
