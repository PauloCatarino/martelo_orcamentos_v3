"""Mensagens com muito texto: os botões ficam sempre dentro do ecrã (03-12-2026)."""

from __future__ import annotations

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox, QScrollArea

from app.ui import mensagens_compridas


@pytest.fixture
def mostrar():
    app = QApplication.instance() or QApplication([])
    filtro = mensagens_compridas._MensagensCompridas()
    app.installEventFilter(filtro)
    caixas = []

    def _mostrar(texto, informativo=""):
        caixa = QMessageBox(QMessageBox.Icon.Question, "Teste", texto,
                            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        caixa.setInformativeText(informativo)
        caixa.show()
        app.processEvents()
        caixas.append(caixa)
        return caixa

    yield _mostrar
    app.removeEventFilter(filtro)
    for caixa in caixas:
        caixa.close()


LINHA = "  - 10114 | Costa | AGL_MLM_CINZA_CLARO_L166/SC_08MM | 2114.4 x 570.0: base 1, CSV 2"


@pytest.mark.parametrize("informativo", ["", "Continuar?"])
def test_mensagem_enorme_cabe_no_ecra_e_fica_na_horizontal(mostrar, informativo) -> None:
    caixa = mostrar("\n".join([LINHA] * 80), informativo)

    area = caixa.screen().availableGeometry()
    assert caixa.height() < area.height()
    botao = caixa.button(QMessageBox.StandardButton.Yes)
    assert botao.isVisible()
    assert botao.mapTo(caixa, botao.rect().bottomRight()).y() <= caixa.height()
    rolar = caixa.findChild(QScrollArea)
    assert rolar is not None and rolar.isVisible()
    assert rolar.height() > 150 and rolar.width() >= 400
    if area.width() >= 1200:
        assert caixa.width() > caixa.height()


def test_mensagem_normal_fica_como_sempre(mostrar) -> None:
    assert mostrar("Quer gravar as alterações?").findChild(QScrollArea) is None


def test_mostrar_outra_vez_nao_estraga(mostrar) -> None:
    caixa = mostrar("\n".join([LINHA] * 80))
    caixa.hide()
    caixa.show()
    assert len(caixa.findChildren(QScrollArea)) == 1
