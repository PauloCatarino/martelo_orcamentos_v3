"""Abrir no browser um link que veio de um campo gravado (auditoria 26-12-2026).

Um link guardado na base pode ter sido escrito por qualquer pessoa. Só se abrem
moradas ``http``/``https``: um caminho de ficheiro ou de rede (``C:\\…``,
``\\\\servidor\\…``, ``file:``) faria o Windows executar o que lá estivesse.
"""

from __future__ import annotations

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices

ESQUEMAS_WEB = ("http", "https")


def url_web(morada: str | None) -> QUrl | None:
    """O ``QUrl`` da morada se for uma página web; senão ``None``."""
    url = QUrl.fromUserInput((morada or "").strip())
    if url.isValid() and url.scheme().lower() in ESQUEMAS_WEB:
        return url
    return None


def abrir_link_web(morada: str | None) -> bool:
    """Abre a morada no browser. Falso se não for http/https ou se não abrir."""
    url = url_web(morada)
    return url is not None and bool(QDesktopServices.openUrl(url))
