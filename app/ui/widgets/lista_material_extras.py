"""Lista Material Integrada (4.ª ronda, 29-11-2026): linha do tempo das fases, ícones do
menu, amostras de material (imagem e tracejado do iMos), preferências e exportar.

Só Qt; os dados vêm de :mod:`app.services.lista_material_integrada_service`.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout,
    QLabel, QMenu, QPushButton, QTabWidget, QToolButton, QVBoxLayout, QWidget,
    QWidgetAction,
)

from app.services import lista_material_integrada_service as lmi
from app.ui.widgets.combo_sem_scroll import SpinSemScroll

COR_FEITA = QColor("#2E7D4F")
COR_CURSO = QColor("#2471A3")
COR_SALTADA = QColor("#B9770E")
COR_DESAT = QColor("#C0392B")
COR_POR = QColor("#AAB7B8")


# ---------------------------------------------------------------------------
# Ícones
# ---------------------------------------------------------------------------

def icone_cor(cor: str | None, lado: int = 16) -> QIcon:
    """Quadradinho da cor (None = sem cor: quadrado com um X)."""
    pixmap = QPixmap(lado, lado)
    pixmap.fill(Qt.GlobalColor.transparent)
    pintor = QPainter(pixmap)
    pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
    pintor.setPen(QPen(QColor("#7F8C8D"), 1))
    pintor.setBrush(QColor(cor) if cor else QColor("#FFFFFF"))
    pintor.drawRect(QRectF(1.5, 1.5, lado - 3, lado - 3))
    if not cor:
        pintor.drawLine(QPointF(3, 3), QPointF(lado - 3, lado - 3))
        pintor.drawLine(QPointF(lado - 3, 3), QPointF(3, lado - 3))
    pintor.end()
    return QIcon(pixmap)


def icone_simbolo(simbolo: str, cor: str = "#5D4037", lado: int = 18) -> QIcon:
    """Ícone feito com um símbolo de texto (✂, ⧉, ↺…), na cor dos ícones do Martelo."""
    pixmap = QPixmap(lado * 2, lado * 2)
    pixmap.fill(Qt.GlobalColor.transparent)
    pintor = QPainter(pixmap)
    pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
    fonte = QFont("Segoe UI Symbol")
    fonte.setPixelSize(int(lado * 1.5))
    pintor.setFont(fonte)
    pintor.setPen(QColor(cor))
    pintor.drawText(QRectF(0, 0, lado * 2, lado * 2), Qt.AlignmentFlag.AlignCenter, simbolo)
    pintor.end()
    return QIcon(pixmap)


def menu_de_cores(menu: QMenu, cores, ao_escolher: Callable[[str | None], None]) -> None:
    """«Cor de preenchimento:» com as cores lado a lado, dentro do menu (como o Excel)."""
    caixa = QWidget()
    v = QVBoxLayout(caixa)
    v.setContentsMargins(28, 2, 8, 4)
    v.setSpacing(2)
    v.addWidget(QLabel("Cor de preenchimento:"))
    linha = QHBoxLayout()
    linha.setSpacing(3)
    for nome, cor in list(cores) + [("Sem cor", None)]:
        botao = QToolButton()
        botao.setIcon(icone_cor(cor, 18))
        botao.setIconSize(QSize(18, 18))
        botao.setAutoRaise(True)
        botao.setToolTip(nome)

        def escolher(_x=False, c=cor):
            menu.close()
            ao_escolher(c)

        botao.clicked.connect(escolher)
        linha.addWidget(botao)
    linha.addStretch(1)
    v.addLayout(linha)
    acao = QWidgetAction(menu)
    acao.setDefaultWidget(caixa)
    menu.addAction(acao)


# ---------------------------------------------------------------------------
# Amostras de material: imagem do iMos e tracejado (.PAT)
# ---------------------------------------------------------------------------

def pixmap_textura(caminho: Path | None, largura: int = 90, altura: int = 44) -> QPixmap | None:
    if not caminho:
        return None
    origem = QPixmap(str(caminho))
    if origem.isNull():
        return None
    return origem.scaled(largura, altura, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                         Qt.TransformationMode.SmoothTransformation).copy(0, 0, largura, altura)


def pixmap_tracejado(familias, cor_fundo: int | None = None, largura: int = 90,
                     altura: int = 44, escala: float = 12.0) -> QPixmap:
    """Desenha as famílias de linhas de um .PAT (ângulo, x0, y0, dx, dy) num retângulo."""
    pixmap = QPixmap(largura, altura)
    fundo = QColor("#FFFFFF")
    if cor_fundo is not None:
        valor = cor_fundo & 0xFFFFFF
        fundo = QColor(valor & 0xFF, (valor >> 8) & 0xFF, (valor >> 16) & 0xFF)  # BGR
    pixmap.fill(fundo)
    pintor = QPainter(pixmap)
    pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
    pintor.setPen(QPen(QColor("#4E342E"), 1))
    diagonal = math.hypot(largura, altura)
    for angulo, x0, y0, _dx, dy in familias:
        espaco = max(abs(dy) * escala, 3.0)
        pintor.save()
        pintor.translate(largura / 2 + x0 * escala, altura / 2 - y0 * escala)
        pintor.rotate(-angulo)  # o .PAT mede o ângulo no sentido contrário ao do ecrã
        n = int(diagonal / espaco) + 1
        for i in range(-n, n + 1):
            pintor.drawLine(QPointF(-diagonal, i * espaco), QPointF(diagonal, i * espaco))
        pintor.restore()
    pintor.setPen(QPen(QColor("#7F8C8D"), 1))
    pintor.setBrush(Qt.BrushStyle.NoBrush)
    pintor.drawRect(0, 0, largura - 1, altura - 1)
    pintor.end()
    return pixmap


# ---------------------------------------------------------------------------
# Linha do tempo das fases
# ---------------------------------------------------------------------------

class LinhaFases(QWidget):
    """As fases da lista em linha, com o estado de cada uma. Clique escolhe a fase."""

    fase_escolhida = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.estados: dict[str, dict] = {}
        self.ativa = "importar"
        self.setMinimumHeight(64)
        self.setToolTip("As fases da lista: clique numa para a abrir e marcar como feita, "
                        "em curso ou saltada. Pode saltar fases.")

    def mostrar(self, estados: dict[str, dict], ativa: str | None = None) -> None:
        self.estados = estados
        if ativa:
            self.ativa = ativa
        self.update()

    def _posicoes(self) -> list[float]:
        n = len(lmi.FASES)
        passo = (self.width() - 120) / max(n - 1, 1)
        return [60 + i * passo for i in range(n)]

    def paintEvent(self, _evento) -> None:  # noqa: N802
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
        xs = self._posicoes()
        y = 16
        cores = {"feita": COR_FEITA, "curso": COR_CURSO, "saltada": COR_SALTADA,
                 "desat": COR_DESAT, "por": COR_POR}
        for i in range(len(xs) - 1):
            e = self.estados.get(lmi.FASES[i][0], {}).get("estado", "por")
            pintor.setPen(QPen(COR_FEITA if e == "feita" else QColor("#D5D8DC"), 3))
            pintor.drawLine(QPointF(xs[i] + 12, y), QPointF(xs[i + 1] - 12, y))
        fonte = pintor.font()
        for i, (codigo, nome) in enumerate(lmi.FASES):
            estado = self.estados.get(codigo, {})
            e = estado.get("estado", "por")
            cor = cores.get(e, COR_POR)
            if codigo == self.ativa:
                pintor.setPen(QPen(QColor("#5D4037"), 2))
                pintor.setBrush(Qt.BrushStyle.NoBrush)
                pintor.drawEllipse(QPointF(xs[i], y), 15, 15)
            pintor.setPen(QPen(cor, 2))
            pintor.setBrush(QBrush(cor if e in ("feita", "curso", "saltada", "desat")
                                   else QColor("#FFFFFF")))
            pintor.drawEllipse(QPointF(xs[i], y), 11, 11)
            simbolo = {"feita": "✓", "curso": "●", "saltada": "⤼", "desat": "!"}.get(e, str(i + 1))
            pintor.setPen(QColor("#FFFFFF") if e != "por" else QColor("#5D6D7E"))
            fonte.setBold(True)
            fonte.setPointSize(8)
            pintor.setFont(fonte)
            pintor.drawText(QRectF(xs[i] - 11, y - 11, 22, 22), Qt.AlignmentFlag.AlignCenter,
                            simbolo)
            fonte.setBold(codigo == self.ativa)
            pintor.setFont(fonte)
            pintor.setPen(QColor("#2C3E50"))
            pintor.drawText(QRectF(xs[i] - 50, y + 14, 100, 16), Qt.AlignmentFlag.AlignCenter,
                            nome)
            fonte.setBold(False)
            fonte.setPointSize(7)
            pintor.setFont(fonte)
            pintor.setPen(QColor("#7F8C8D"))
            info = lmi.ESTADOS_FASE.get(e, e)
            if e in ("feita", "curso") and estado.get("quando"):
                info = f"{str(estado['quando'])[5:16]} {estado.get('quem', '')}".strip()
            elif e == "saltada" and estado.get("motivo"):
                info = estado["motivo"]
            pintor.drawText(QRectF(xs[i] - 55, y + 29, 110, 14), Qt.AlignmentFlag.AlignCenter,
                            info)
        pintor.end()

    def mousePressEvent(self, evento) -> None:  # noqa: N802
        xs = self._posicoes()
        x = evento.position().x()
        i = min(range(len(xs)), key=lambda k: abs(xs[k] - x))
        if abs(xs[i] - x) < 50:
            self.ativa = lmi.FASES[i][0]
            self.update()
            self.fase_escolhida.emit(self.ativa)


# ---------------------------------------------------------------------------
# Preferências
# ---------------------------------------------------------------------------

class PreferenciasDialog(QDialog):
    """Preferências de quem faz a lista (só para si). Vão crescendo com regras novas."""

    def __init__(self, prefs: dict, ao_editar_ordem: Callable[[], None] | None = None,
                 parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Preferências da Lista Material Integrada (só para si)")
        self.resize(560, 520)
        self.prefs = dict(prefs)
        layout = QVBoxLayout(self)
        separadores = QTabWidget()
        layout.addWidget(separadores, 1)

        geral = QWidget()
        f = QFormLayout(geral)
        self.margem = SpinSemScroll()
        self.margem.setRange(0, 100)
        self.margem.setSuffix(" %")
        self.margem.setValue(int(prefs.get("margem_orlas", 10)))
        self.margem.setToolTip("Margem somada aos metros lineares de orla (separador Orlas).")
        self.desperdicio = SpinSemScroll()
        self.desperdicio.setRange(0, 100)
        self.desperdicio.setSuffix(" %")
        self.desperdicio.setValue(int(prefs.get("desperdicio_placas", 20)))
        self.desperdicio.setToolTip("Desperdício somado aos m² das placas (separador Placas).")
        f.addRow("Margem nas orlas:", self.margem)
        f.addRow("Desperdício nas placas:", self.desperdicio)
        ordem = QPushButton("Ordem das peças…")
        ordem.setToolTip("A lista de descrições que dá a ordem das peças (só para si).")
        if ao_editar_ordem:
            ordem.clicked.connect(ao_editar_ordem)
        f.addRow("Ordem das peças:", ordem)
        separadores.addTab(geral, "Geral")

        colunas = QWidget()
        g = QGridLayout(colunas)
        self.caixas_colunas: dict[str, QCheckBox] = {}
        ocultas = set(prefs.get("colunas_ocultas", []))
        for i, coluna in enumerate(c for c in lmi.COLUNAS if c != "ID"):
            caixa = QCheckBox(lmi.TITULOS.get(coluna, coluna))
            caixa.setChecked(coluna not in ocultas)
            caixa.setToolTip("Marcada = a coluna aparece nas Peças. Escondida continua na "
                             "lista e no Excel/Cut-Rite, pela mesma ordem.")
            self.caixas_colunas[coluna] = caixa
            g.addWidget(caixa, i // 3, i % 3)
        separadores.addTab(colunas, "Colunas à vista")

        revisor = QWidget()
        vr = QVBoxLayout(revisor)
        vr.addWidget(QLabel("Regras que o Revisor verifica sempre que a lista muda:"))
        self.caixas_regras: dict[str, QCheckBox] = {}
        desligadas = set(prefs.get("regras_desligadas", []))
        for codigo, (nome, explica) in lmi.REGRAS.items():
            caixa = QCheckBox(nome)
            caixa.setChecked(codigo not in desligadas)
            caixa.setToolTip(explica)
            self.caixas_regras[codigo] = caixa
            vr.addWidget(caixa)
        vr.addStretch(1)
        separadores.addTab(revisor, "Revisor")

        caixa = QDialogButtonBox()
        ok = caixa.addButton("Gravar", QDialogButtonBox.ButtonRole.AcceptRole)
        ok.setToolTip("Gravar as preferências (só para si).")
        cancelar = caixa.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Fechar sem gravar.")
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)
        layout.addWidget(caixa)
        self.status_label = QLabel("As preferências ficam guardadas para o seu utilizador.")
        layout.addWidget(self.status_label)

    def resultado(self) -> dict:
        prefs = dict(self.prefs)
        prefs["margem_orlas"] = self.margem.value()
        prefs["desperdicio_placas"] = self.desperdicio.value()
        prefs["colunas_ocultas"] = [c for c, cx in self.caixas_colunas.items() if not cx.isChecked()]
        prefs["regras_desligadas"] = [c for c, cx in self.caixas_regras.items() if not cx.isChecked()]
        return prefs


# ---------------------------------------------------------------------------
# Exportar
# ---------------------------------------------------------------------------

EXPORTACOES: tuple[tuple[str, str, str], ...] = (
    ("pdf_pecas", "PDF — Lista de peças (A3 horizontal)", "Todas as peças, pela ordem da lista."),
    ("pdf_artigo", "PDF — Listagem por artigo (A3 horizontal)",
     "As peças por artigo, com uma cor por artigo (como o Excel)."),
    ("pdf_colagens", "PDF — Colagens (A4 ao alto)", "Os conjuntos a colar, com desenho."),
    ("pdf_orlas", "PDF — Resumo de orlas", "Metros lineares por material + orla."),
    ("pdf_placas", "PDF — Resumo de placas", "m² e nº de placas por material."),
    ("pdf_lacagens", "PDF — Lacagens", "As peças para lacar, com o Tipo_Lacagem e as Notas."),
    ("excel", "Excel — Lista Material (formato do Excel atual)",
     "LISTAGEM_CUT_RITE pela ordem das colunas do Excel, e as folhas de resumo."),
)


class ExportarDialog(QDialog):
    """Escolher o que exportar (memorizado para cada utilizador)."""

    def __init__(self, escolhidos, pasta: Path, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Exportar a lista")
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"Os ficheiros vão para a pasta:<br><b>{pasta}</b>"))
        grupo = QGroupBox("O que exportar")
        vg = QVBoxLayout(grupo)
        self.caixas: dict[str, QCheckBox] = {}
        for codigo, nome, explica in EXPORTACOES:
            caixa = QCheckBox(nome)
            caixa.setToolTip(explica)
            caixa.setChecked(codigo in set(escolhidos or ()))
            self.caixas[codigo] = caixa
            vg.addWidget(caixa)
        layout.addWidget(grupo)
        self.abrir = QCheckBox("Abrir a pasta no fim")
        self.abrir.setChecked(True)
        self.abrir.setToolTip("Abrir a pasta com os ficheiros exportados.")
        layout.addWidget(self.abrir)
        caixa = QDialogButtonBox()
        ok = caixa.addButton("Exportar", QDialogButtonBox.ButtonRole.AcceptRole)
        ok.setToolTip("Criar os ficheiros marcados (a escolha fica memorizada).")
        cancelar = caixa.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Fechar sem exportar.")
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)
        layout.addWidget(caixa)
        self.status_label = QLabel("Um ficheiro aberto noutro programa não se pode substituir.")
        layout.addWidget(self.status_label)

    def escolhidos(self) -> list[str]:
        return [c for c, cx in self.caixas.items() if cx.isChecked()]
