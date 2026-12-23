"""Relógios de uma só vez que param com a janela."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QObject, QTimer


def chamar_daqui_a(dono: QObject, ms: int, funcao: Callable[[], None]) -> None:
    """Como o `QTimer.singleShot`, mas filho do `dono`: o `parar_relogios` apanha-o."""
    relogio = QTimer(dono)
    relogio.setSingleShot(True)
    relogio.timeout.connect(funcao)
    relogio.timeout.connect(relogio.deleteLater)
    relogio.start(ms)
