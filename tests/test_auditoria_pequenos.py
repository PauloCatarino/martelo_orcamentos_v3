"""Auditoria 26-12-2026, correções pequenas: links, formatadores e regras."""

from __future__ import annotations

from decimal import Decimal

import pytest

from app.domain.regras_quantidade_expr import MAX_EXPRESSAO, avaliar_regra_quantidade
from app.ui.helpers import abrir_link
from app.utils.formatters import (
    format_currency,
    format_eur,
    format_medida_real,
    format_mm,
    format_numero_pt,
    format_quantity,
    format_quantity_2,
)

# ------------------------------------------------------------------ links


@pytest.mark.parametrize(
    "morada",
    ["https://www.egger.com/pt", "http://exemplo.pt/x?a=1", "www.exemplo.pt", "HTTPS://EXEMPLO.PT"],
)
def test_paginas_web_abrem(monkeypatch, morada) -> None:
    abertos = []
    monkeypatch.setattr(
        abrir_link.QDesktopServices, "openUrl", lambda url: abertos.append(url) or True
    )

    assert abrir_link.abrir_link_web(morada) is True
    assert abertos[0].scheme() in ("http", "https")


@pytest.mark.parametrize(
    "morada",
    [
        "C:\\Windows\\System32\\calc.exe",
        "\\\\servidor\\partilha\\programa.exe",
        "file:///C:/Windows/System32/calc.exe",
        "ftp://exemplo.pt/x",
        "javascript:alert(1)",
        "mailto:alguem@exemplo.pt",
        "",
        None,
    ],
)
def test_ficheiros_e_outros_esquemas_nao_abrem(monkeypatch, morada) -> None:
    abertos = []
    monkeypatch.setattr(
        abrir_link.QDesktopServices, "openUrl", lambda url: abertos.append(url) or True
    )

    assert abrir_link.abrir_link_web(morada) is False
    assert abertos == []


def test_dialogo_da_materia_prima_usa_o_auxiliar() -> None:
    import inspect

    from app.ui.dialogs.materia_prima_dialog import MateriaPrimaDialog

    fonte = inspect.getsource(MateriaPrimaDialog._abrir_link)
    assert "abrir_link_web" in fonte
    assert "QDesktopServices" not in fonte


# ------------------------------------------------------------ formatadores


@pytest.mark.parametrize(
    "valor",
    [float("inf"), float("-inf"), float("nan"), Decimal("Infinity"), Decimal("NaN"), "inf", "nan"],
)
def test_formatadores_nao_rebentam_com_infinito(valor) -> None:
    for formatar in (
        format_currency,
        format_eur,
        format_numero_pt,
        format_medida_real,
        format_mm,
        format_quantity,
        format_quantity_2,
    ):
        assert formatar(valor) == ""


def test_formatadores_continuam_iguais_para_numeros_normais() -> None:
    assert format_currency(Decimal("2484.55")) == "2484,55 €"
    assert format_eur(2484.55) == "2.484,55 €"
    assert format_medida_real("613,3333") == "613,3"


# ------------------------------------------------------------------ regras


def test_regra_demasiado_longa_devolve_motivo() -> None:
    quantidade, motivo = avaliar_regra_quantidade("1+" * 300 + "1")

    assert quantidade is None
    assert str(MAX_EXPRESSAO) in motivo


def test_regra_muito_aninhada_devolve_motivo_e_nao_rebenta(monkeypatch) -> None:
    import app.domain.regras_quantidade_expr as modulo

    # Sem o limite de tamanho, é o ``except`` que tem de segurar.
    monkeypatch.setattr(modulo, "MAX_EXPRESSAO", 10**9)

    quantidade, motivo = modulo.avaliar_regra_quantidade("(" * 5000 + "1" + ")" * 5000)
    assert quantidade is None and motivo

    quantidade, motivo = modulo.avaliar_regra_quantidade("-" * 20000 + "1")
    assert quantidade is None and motivo


def test_regra_normal_continua_a_funcionar() -> None:
    assert avaliar_regra_quantidade("CEIL(COMP/500)", {"COMP": 2000}) == (4, None)
