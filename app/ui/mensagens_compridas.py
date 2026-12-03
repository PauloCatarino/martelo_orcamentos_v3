"""Mensagens compridas sempre com os botões à vista.

Uma QMessageBox cresce para baixo com o texto: com muita informação ficava mais alta do
que o ecrã e os botões saíam fora (obra _319_01_26_CRW, 03-12-2026). Em vez de mexer em
cada mensagem, um filtro na aplicação trata de todas: quando o texto não cabe, a janela
abre na horizontal e o texto passa a ter barra de deslocamento.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QFrame, QLabel, QMessageBox, QScrollArea

#: Largura com que o Qt faz as mensagens normais.
_LARGURA_NORMAL = 400
#: Parte da altura do ecrã que o texto pode ocupar; o resto é para os botões e margens.
_PARTE_DO_ECRA = 0.5
_NOMES_TEXTO = ("qt_msgbox_label", "qt_msgbox_informativelabel")


def _altura(texto: QLabel, largura: int) -> int:
    texto.setWordWrap(True)
    return texto.heightForWidth(largura)


def ajustar_mensagem(caixa: QMessageBox) -> bool:
    """Pôr o texto da mensagem a rolar se ela não couber no ecrã; True se mexeu."""
    grelha = caixa.layout()
    textos = [t for nome in _NOMES_TEXTO if (t := caixa.findChild(QLabel, nome)) is not None]
    # Já ajustada (a mesma caixa pode ser mostrada outra vez).
    textos = [t for t in textos if grelha is not None and grelha.indexOf(t) >= 0]
    ecra = caixa.screen() or QGuiApplication.primaryScreen()
    if not textos or ecra is None:
        return False
    area = ecra.availableGeometry()
    limite = int(area.height() * _PARTE_DO_ECRA)
    alturas = {t: _altura(t, _LARGURA_NORMAL) for t in textos}
    if sum(alturas.values()) <= limite:
        return False

    texto = max(textos, key=alturas.get)
    # O Qt não deixa a mensagem passar dos 1000 px; 120 são do ícone e das margens.
    largura = max(_LARGURA_NORMAL, min(area.width() - 480, 1000) - 120)
    resto = sum(a for t, a in alturas.items() if t is not texto)
    altura = min(_altura(texto, largura - 30) + 10, max(limite - resto, 150))

    linha, coluna, n_linhas, n_colunas = grelha.getItemPosition(grelha.indexOf(texto))
    grelha.removeWidget(texto)
    rolar = QScrollArea(caixa)
    rolar.setFrameShape(QFrame.Shape.NoFrame)
    rolar.setWidgetResizable(True)
    rolar.setMinimumSize(largura, altura)
    texto.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
    rolar.setWidget(texto)
    grelha.addWidget(rolar, linha, coluna, n_linhas, n_colunas)
    rolar.show()  # a caixa pode já estar visível; escondido não contava para o tamanho
    return True


class _MensagensCompridas(QObject):
    def eventFilter(self, obj, event) -> bool:  # noqa: N802 (Qt)
        try:
            # O filtro corre antes de o Qt calcular o tamanho da mensagem.
            if event.type() == QEvent.Type.Show and isinstance(obj, QMessageBox):
                ajustar_mensagem(obj)
        except Exception:  # noqa: BLE001 - a mensagem tem de aparecer sempre
            pass
        return False


_filtro: _MensagensCompridas | None = None


def instalar_mensagens_compridas(qt_app) -> None:
    """Ligar o ajuste a todas as mensagens (chamar uma vez, no arranque)."""
    global _filtro

    if _filtro is None:
        _filtro = _MensagensCompridas()
        qt_app.installEventFilter(_filtro)
