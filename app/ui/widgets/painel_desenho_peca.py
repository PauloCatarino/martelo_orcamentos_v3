"""O desenho da peça ao lado da tabela das Peças (Lista Material Integrada, 04-12-2026).

Duas imagens: a que o iMos grava do programa da CNC (com as mecanizações) e o contorno da
peça no desenho. Os ficheiros estão na rede e o XML de uma obra grande demora segundos a ler:
lêem-se uma vez, em segundo plano, e a tabela nunca fica presa à espera.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QBitmap, QColor, QDesktopServices, QImage, QPainter, QPixmap, QRegion
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QSizePolicy, QSplitter, QToolButton, QVBoxLayout, QWidget,
)

from app.ui.widgets.colagem_desenho import ContornoPeca


def sem_margens(imagem: QImage) -> QPixmap:
    """A imagem do iMos sem as margens brancas, para a peça encher o painel."""
    if imagem.isNull():
        return QPixmap()
    branca = QImage(imagem.size(), QImage.Format.Format_RGB32)
    branca.fill(QColor("#FFFFFF"))
    painter = QPainter(branca)
    painter.drawImage(0, 0, imagem)
    painter.end()
    fundo = branca.createMaskFromColor(QColor("#FFFFFF").rgb(), Qt.MaskMode.MaskInColor)
    zona = QRegion(QBitmap.fromImage(fundo)).boundingRect()
    if zona.isEmpty():
        zona = branca.rect()
    return QPixmap.fromImage(branca.copy(zona.adjusted(-8, -8, 8, 8).intersected(branca.rect())))


class ImagemAjustada(QLabel):
    """Uma imagem que acompanha o tamanho do painel; duplo clique abre o ficheiro."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.ficheiro: Path | None = None
        self._original = QPixmap()
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWordWrap(True)
        self.setMinimumSize(160, 120)
        # Sem isto a própria imagem empurrava o painel e ele nunca mais encolhia.
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.setStyleSheet("background:#FFFFFF; border:1px solid #D5D8DC; color:#7F8C8D;")

    def mostrar(self, ficheiro: Path | None, texto: str = "") -> None:
        self.ficheiro = ficheiro
        self._original = sem_margens(QImage(str(ficheiro))) if ficheiro is not None else QPixmap()
        if self._original.isNull():
            self.ficheiro = None
            self.setPixmap(QPixmap())
            self.setText(texto)
        else:
            self._ajustar()

    def _ajustar(self) -> None:
        if self._original.isNull():
            return
        reduzida = self._original.scaled(
            self.contentsRect().size(), Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation)
        # Reduzidos, os traços finos e os furos ficam quase brancos: escurecem-se.
        escura = QPixmap(reduzida)
        painter = QPainter(escura)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Multiply)
        for _vez in range(3):
            painter.drawPixmap(0, 0, reduzida)
        painter.end()
        self.setPixmap(escura)

    def resizeEvent(self, evento) -> None:  # noqa: N802
        super().resizeEvent(evento)
        self._ajustar()

    def mouseDoubleClickEvent(self, _evento) -> None:  # noqa: N802
        if self.ficheiro is not None:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.ficheiro)))


class PainelDesenhoPeca(QWidget):
    """``ler`` devolve (NCNO -> imagens, NCNO -> (percurso, arestas a corrigir)) da obra."""

    ocultar = Signal()

    def __init__(self, ler: Callable[[], tuple[dict, dict]], parent=None) -> None:
        super().__init__(parent)
        self._ler = ler
        self._leitura: dict | None = None  # {} enquanto lê; {"imagens", "contornos"} no fim
        self._peca: tuple[str, list[str]] | None = None
        self._imagens: list[Path] = []
        self._indice = 0
        self._espera = QTimer(self)
        self._espera.setInterval(100)
        self._espera.timeout.connect(self._ver_leitura)

        v = QVBoxLayout(self)
        v.setContentsMargins(4, 0, 0, 0)
        topo = QHBoxLayout()
        self.titulo = QLabel()
        self.titulo.setWordWrap(True)
        topo.addWidget(self.titulo, 1)
        fechar = QToolButton()
        fechar.setText("✕")
        fechar.setToolTip("Ocultar o desenho. Volta a abrir no botão «Desenho da peça».")
        fechar.clicked.connect(self.ocultar)
        topo.addWidget(fechar, 0, Qt.AlignmentFlag.AlignTop)
        v.addLayout(topo)

        divisor = QSplitter(Qt.Orientation.Vertical)
        cima = QWidget()
        vc = QVBoxLayout(cima)
        vc.setContentsMargins(0, 0, 0, 0)
        barra = QHBoxLayout()
        self.maquina = QLabel()
        self.maquina.setStyleSheet("color:#7F8C8D")
        barra.addWidget(self.maquina, 1)
        self.anterior, self.seguinte = QToolButton(), QToolButton()
        for botao, texto, passo, dica in (
            (self.anterior, "◀", -1, "Ver a imagem da máquina anterior."),
            (self.seguinte, "▶", 1, "Ver a imagem da máquina seguinte."),
        ):
            botao.setText(texto)
            botao.setToolTip(dica)
            botao.clicked.connect(lambda _x=False, p=passo: self._mudar_imagem(p))
            barra.addWidget(botao)
        vc.addLayout(barra)
        self.imagem = ImagemAjustada()
        self.imagem.setToolTip("A peça com as mecanizações, como o iMos a grava para a CNC. "
                               "Duplo clique abre a imagem em grande.")
        vc.addWidget(self.imagem, 1)
        divisor.addWidget(cima)
        self.contorno = ContornoPeca()
        self.contorno.setToolTip("O contorno da peça no iMos, com o número das arestas. A "
                                 "vermelho: as que a CNC não vai recortar.")
        divisor.addWidget(self.contorno)
        divisor.setChildrenCollapsible(False)
        divisor.setStretchFactor(0, 3)
        divisor.setStretchFactor(1, 2)
        divisor.setSizes([360, 300])
        v.addWidget(divisor, 1)
        self._pintar()

    def esquecer(self) -> None:
        """O iMos foi lido outra vez: os desenhos lêem-se de novo quando forem precisos."""
        self._leitura = None
        if self._peca is not None and self.isVisible():
            self.mostrar(*self._peca)

    def mostrar(self, titulo: str, ncnos: list[str]) -> None:
        self._peca = (titulo, list(ncnos))
        if self._leitura is None:
            self._leitura = leitura = {}

            def trabalho() -> None:
                try:
                    imagens, contornos = self._ler()
                except Exception:  # rede ou ficheiro estragado: fica sem desenho
                    imagens, contornos = {}, {}
                leitura.update(contornos=contornos, imagens=imagens)

            threading.Thread(target=trabalho, daemon=True).start()
            self._espera.start()
        self._indice = 0
        self._pintar()

    def _ver_leitura(self) -> None:
        if not self._leitura or "imagens" not in self._leitura:
            return
        self._espera.stop()
        self._pintar()

    def _mudar_imagem(self, passo: int) -> None:
        if self._imagens:
            self._indice = (self._indice + passo) % len(self._imagens)
            self._pintar_imagem("")

    def _pintar(self) -> None:
        titulo, ncnos = self._peca or ("Escolha uma linha da tabela.", [])
        self.titulo.setText(titulo)
        self._imagens, percurso, mal = [], [], []
        if self._peca is None:
            texto = ""
        elif not ncnos:
            texto = "Linha feita à mão: não tem peça no iMos."
        elif not self._leitura or "imagens" not in self._leitura:
            texto = "A ler os desenhos da obra…"
        else:
            texto = "O iMos não tem imagem desta peça\n(gere o CAM da obra no iMos)."
            self._imagens = next(
                (self._leitura["imagens"][n] for n in ncnos if self._leitura["imagens"].get(n)), [])
            percurso, mal = next(
                (self._leitura["contornos"][n] for n in ncnos if n in self._leitura["contornos"]),
                ([], []))
        self._pintar_imagem(texto)
        self.contorno.mostrar(percurso, mal, texto if not self._imagens else "")

    def _pintar_imagem(self, texto: str) -> None:
        varias = len(self._imagens) > 1
        self.anterior.setVisible(varias)
        self.seguinte.setVisible(varias)
        if not self._imagens:
            self.maquina.setText("")
            self.imagem.mostrar(None, texto)
            return
        ficheiro = self._imagens[self._indice]
        # A pasta é PXM / máquina / PxmReport / ... / imagem.png
        maquina = ficheiro.parts[-4] if len(ficheiro.parts) >= 4 else ""
        if maquina.casefold().startswith("dummy"):
            maquina = "Sem programa de CNC"
        self.maquina.setText(
            maquina + (f" ({self._indice + 1} de {len(self._imagens)})" if varias else ""))
        self.imagem.mostrar(ficheiro, "Não foi possível abrir a imagem.")
