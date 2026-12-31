"""O seletor de matérias-primas ordena por coluna e devolve a linha certa depois de ordenado."""

from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from app.ui.dialogs import materia_prima_picker_dialog as modulo


def _materia(ref: str, preco: str) -> SimpleNamespace:
    return SimpleNamespace(
        ref_le=ref, descricao="MP " + ref, unidade="UND", preco_tabela=Decimal(preco), margem=None,
        desconto=None, preco_liquido=Decimal(preco), desperdicio_percentagem=None,
        tipo_original_excel="T", familia_original_excel="F", tipo=None, familia=None,
        coresp_orla_0_4=None, coresp_orla_1_0=None, comprimento=None, largura=None, espessura=None, ativo=True,
    )


def test_ordenar_por_preco_e_escolher(monkeypatch) -> None:
    QApplication.instance() or QApplication([])
    monkeypatch.setattr(modulo.MateriaPrimaPickerDialog, "pesquisar", lambda self: None)
    monkeypatch.setattr(modulo.MateriaPrimaPickerDialog, "_carregar_opcoes_filtros", lambda self: None)
    dialogo = modulo.MateriaPrimaPickerDialog()
    dialogo._preencher([_materia("A", "14.28"), _materia("B", "4.50"), _materia("C", "100")])

    dialogo.table.sortItems(3, Qt.SortOrder.AscendingOrder)  # como texto, «100,00» viria antes de «4,50»

    assert [dialogo.table.item(i, 0).text() for i in range(3)] == ["B", "A", "C"]
    dialogo.table.selectRow(0)
    assert dialogo._get_selected().ref_le == "B"
