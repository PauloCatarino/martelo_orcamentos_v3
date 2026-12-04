"""Desenho das colagens à escala e do contorno das peças (Lista Material Integrada).

- :class:`ColagemDesenho`: vista de cima da peça base com as outras por cima, à escala;
  clicar escolhe uma peça e arrastá-la muda o desvio ao longo do lado onde encosta;
- :func:`desenhar_conjunto`: o mesmo desenho num ``QPainter`` qualquer (ecrã ou PDF);
- :func:`exportar_pdf_colagens`: PDF A4 ao alto com VÁRIOS conjuntos por folha, cada um
  com a tabela das peças (como na lista) e o desenho (pedido do Paulo, 28-11-2026);
- :class:`ContornoPeca`: o contorno de uma peça com forma, com as arestas em falta a
  vermelho (avisos de CAM, quando o iMos não tem imagem da peça).
"""

from __future__ import annotations

import math
from pathlib import Path

from PySide6.QtCore import QMarginsF, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush, QColor, QFont, QPageLayout, QPageSize, QPainter, QPainterPath, QPdfWriter, QPen,
    QPolygonF,
)
from PySide6.QtWidgets import QWidget

from app.services.lista_material_integrada_service import (
    ENCOSTO_TEXTO, Conjunto, PecaColagem, _f, passos_colagem, posicionar,
)

COR_ORLA_DEPOIS = QColor("#D35400")

CORES = ("#2E86C1", "#E67E22", "#27AE60", "#8E44AD", "#C0392B", "#16A085", "#D35400")
COR_BASE = QColor("#D5D8DC")


def _n(valor: float) -> str:
    return f"{valor:.0f}" if abs(valor - round(valor)) < 0.05 else f"{valor:.1f}"


def instrucao(conjunto: Conjunto, peca: PecaColagem) -> str:
    """A frase para o operador sobre onde vai cada peça."""
    base = conjunto.base
    if abs(peca.comp - base.comp) < 0.5 and abs(peca.larg - base.larg) < 0.5 and not peca.rodar:
        return f"ID {peca.id_linha}: igual à base, cola por cima, faces e topos alinhados."
    texto = (
        f"ID {peca.id_linha} ({_n(peca.comp)} x {_n(peca.larg)}) "
        f"{ENCOSTO_TEXTO.get(peca.encosto, peca.encosto)} da base ID {base.id_linha}"
    )
    if peca.rodar:
        texto += ", rodada 90°"
    if peca.encosto in ("C1", "C2"):
        texto += f", a {_n(peca.x)} mm do topo L1"
    elif peca.encosto in ("L1", "L2"):
        texto += f", a {_n(peca.y)} mm do lado C1"
    elif peca.desvio:
        texto += f", desviada {_n(peca.desvio)} mm"
    return texto + "."


def _transformar(area: QRectF, conjunto: Conjunto, margem: float):
    base = conjunto.base
    largura = max(base.comp, 1.0)
    altura = max(base.larg, 1.0)
    for p in conjunto.pecas:
        largura = max(largura, p.x + p.w)
        altura = max(altura, p.y + p.h)
    esc = min((area.width() - 2 * margem) / largura, (area.height() - 2 * margem) / altura)
    esc = max(esc, 0.0001)
    x0 = area.left() + margem + (area.width() - 2 * margem - largura * esc) / 2
    y0 = area.bottom() - margem - (area.height() - 2 * margem - altura * esc) / 2

    def para_ecra(x: float, y: float) -> QPointF:
        return QPointF(x0 + x * esc, y0 - y * esc)

    return esc, para_ecra


def desenhar_conjunto(
    painter: QPainter, area: QRectF, conjunto: Conjunto, *,
    selecionada: int | None = None, letra: float = 9.0,
) -> list[tuple[int, QRectF]]:
    """Desenha a vista de cima. Devolve onde ficou cada peça (para os cliques)."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    fonte = QFont("Segoe UI")
    fonte.setPointSizeF(letra)
    painter.setFont(fonte)
    alt_letra = painter.fontMetrics().height()
    margem = alt_letra * 1.6
    esc, para_ecra = _transformar(area, conjunto, margem)
    base = conjunto.base
    zonas: list[tuple[int, QRectF]] = []

    def retangulo(p: PecaColagem) -> QRectF:
        a = para_ecra(p.x, p.y + p.h)
        b = para_ecra(p.x + p.w, p.y)
        return QRectF(a, b).normalized()

    # Peça base
    r = retangulo(base)
    v_base = base.linha.get("v", {}) if isinstance(base.linha, dict) else {}
    mais_c, mais_l = _f(v_base.get("+Comp")), _f(v_base.get("+Larg"))
    if mais_c or mais_l:  # corte com sobremedida, a tracejado
        painter.setPen(QPen(QColor("#7F8C8D"), 1.0, Qt.PenStyle.DashLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(r.adjusted(-mais_c / 2 * esc, -mais_l / 2 * esc,
                                    mais_c / 2 * esc, mais_l / 2 * esc))
    painter.setPen(QPen(QColor("#5D6D7E"), 1.4))
    painter.setBrush(QBrush(COR_BASE))
    painter.drawRect(r)
    zonas.append((base.id_linha, r))
    # Orlas depois de colar: os lados a laranja grosso.
    lados = conjunto.lados_orla
    if lados:
        painter.setPen(QPen(COR_ORLA_DEPOIS, 4.5))
        if "C1" in lados:
            painter.drawLine(r.bottomLeft(), r.bottomRight())
        if "C2" in lados:
            painter.drawLine(r.topLeft(), r.topRight())
        if "L1" in lados:
            painter.drawLine(r.topLeft(), r.bottomLeft())
        if "L2" in lados:
            painter.drawLine(r.topRight(), r.bottomRight())
    painter.setPen(QColor("#34495E"))
    a = alt_letra
    painter.drawText(QRectF(r.left(), r.bottom() + 1, r.width(), a * 1.2),
                     Qt.AlignmentFlag.AlignHCenter, f"{_n(base.comp)}  (C1)")
    painter.drawText(QRectF(r.left(), r.top() - a * 1.25, r.width(), a * 1.2),
                     Qt.AlignmentFlag.AlignHCenter, "C2")
    texto_l1 = f"{_n(base.larg)}  (L1)"
    largura_l1 = painter.fontMetrics().horizontalAdvance(texto_l1)
    if largura_l1 < r.height():
        painter.save()
        painter.translate(r.left() - 1, r.center().y())
        painter.rotate(-90)
        painter.drawText(QRectF(-r.height() / 2, -a * 1.25, r.height(), a * 1.2),
                         Qt.AlignmentFlag.AlignHCenter, texto_l1)
        painter.restore()
        painter.save()
        painter.translate(r.right() + 1, r.center().y())
        painter.rotate(90)
        painter.drawText(QRectF(-r.height() / 2, -a * 1.25, r.height(), a * 1.2),
                         Qt.AlignmentFlag.AlignHCenter, "L2")
        painter.restore()
    else:  # base muito estreita: as cotas dos lados ficam na horizontal
        painter.drawText(QRectF(r.left() - largura_l1 - a * 0.4, r.center().y() - a * 0.6,
                                largura_l1, a * 1.2), Qt.AlignmentFlag.AlignRight, texto_l1)
        painter.drawText(QRectF(r.right() + a * 0.4, r.center().y() - a * 0.6, a * 2, a * 1.2),
                         Qt.AlignmentFlag.AlignLeft, "L2")

    # Peças por cima
    outras = [p for p in conjunto.pecas if not p.base]
    for indice, peca in enumerate(outras):
        cor = QColor(CORES[indice % len(CORES)])
        rp = retangulo(peca)
        preench = QColor(cor)
        preench.setAlpha(110)
        painter.setBrush(QBrush(preench))
        largura_linha = 3.0 if peca.id_linha == selecionada else 1.6
        painter.setPen(QPen(cor.darker(130), largura_linha))
        painter.drawRect(rp)
        zonas.append((peca.id_linha, rp))
        # O lado onde encosta, mais grosso.
        painter.setPen(QPen(cor.darker(160), 4.0))
        if peca.encosto == "C1":
            painter.drawLine(rp.bottomLeft(), rp.bottomRight())
        elif peca.encosto == "C2":
            painter.drawLine(rp.topLeft(), rp.topRight())
        elif peca.encosto == "L1":
            painter.drawLine(rp.topLeft(), rp.bottomLeft())
        elif peca.encosto == "L2":
            painter.drawLine(rp.topRight(), rp.bottomRight())
        if not conjunto.iguais:
            painter.setPen(QColor("#17202A"))
            if rp.height() < alt_letra * 2.3 or rp.width() < alt_letra * 5:
                # Peça estreita: o texto vai por fora, numa linha, do lado livre.
                linha = f"ID {peca.id_linha} · {_n(peca.w)} x {_n(peca.h)}"
                por_cima = peca.encosto != "C2"
                topo = rp.top() - alt_letra * 1.25 if por_cima else rp.bottom() + 1
                largura_texto = painter.fontMetrics().horizontalAdvance(linha) + alt_letra
                caixa = QRectF(rp.center().x() - largura_texto / 2, topo, largura_texto,
                               alt_letra * 1.2)
                painter.drawText(caixa, Qt.AlignmentFlag.AlignHCenter, linha)
                continue
            painter.drawText(rp, Qt.AlignmentFlag.AlignCenter,
                             f"ID {peca.id_linha}\n{_n(peca.w)} x {_n(peca.h)}")
    if not outras or conjunto.iguais:
        painter.setPen(QColor("#17202A"))
        texto = f"ID {base.id_linha} (base)"
        if conjunto.iguais and outras:
            texto += " + " + " + ".join(f"ID {p.id_linha}" for p in outras) + "\npeças iguais"
        painter.drawText(r, Qt.AlignmentFlag.AlignCenter, texto)
    else:
        painter.setPen(QColor("#34495E"))
        painter.drawText(QRectF(r.left() + 3, r.top() + 1, r.width(), alt_letra * 1.2),
                         Qt.AlignmentFlag.AlignLeft, f"base ID {base.id_linha}")
    painter.restore()
    return zonas


def desenhar_corte(painter: QPainter, area: QRectF, conjunto: Conjunto, letra: float = 8.0) -> None:
    """Vista de lado (ao longo do comprimento): as espessuras empilhadas."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    base = conjunto.base
    total = conjunto.esp_total or 1.0
    largura = max([base.comp] + [p.x + p.w for p in conjunto.pecas]) or 1.0
    fonte = QFont("Segoe UI")
    fonte.setPointSizeF(letra)
    painter.setFont(fonte)
    texto_total = f"{_n(total)} mm"
    largura_texto = painter.fontMetrics().horizontalAdvance(texto_total) + 6
    esc_x = (area.width() - largura_texto - 4) / largura
    esc_y = min((area.height() - 2) / total, esc_x * 4)
    x0, y = area.left() + 2, area.bottom() - 1
    ordem = [base] * max(base.qt_no_conjunto, 1)
    for p in conjunto.pecas:
        if not p.base:
            ordem += [p] * max(p.qt_no_conjunto, 1)
    for indice, peca in enumerate(ordem):
        cor = COR_BASE if peca.base else QColor(CORES[(indice - 1) % len(CORES)])
        altura = peca.esp * esc_y
        r = QRectF(x0 + peca.x * esc_x, y - altura, max(peca.w * esc_x, 1), altura)
        painter.setPen(QPen(cor.darker(140), 1))
        painter.setBrush(QBrush(cor))
        painter.drawRect(r)
        y -= altura
    painter.setPen(QColor("#34495E"))
    painter.drawText(QRectF(area.right() - largura_texto, area.top(), largura_texto, area.height()),
                     Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, texto_total)
    painter.restore()


class ColagemDesenho(QWidget):
    """O desenho de um conjunto no ecrã: clicar escolhe a peça, arrastar mexe-a."""

    peca_escolhida = Signal(int)
    peca_movida = Signal(int, float)  # id da linha, desvio novo (mm)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMinimumSize(360, 260)
        self.setMouseTracking(True)
        self.conjunto: Conjunto | None = None
        self.selecionada: int | None = None
        self._zonas: list[tuple[int, QRectF]] = []
        self._arrasto: tuple[QPointF, float] | None = None
        self.setToolTip(
            "Vista de cima, à escala. Clique numa peça para a escolher; arraste-a para a "
            "mudar de sítio ao longo do lado onde encosta (o desvio, em mm)."
        )

    def mostrar(self, conjunto: Conjunto | None, selecionada: int | None = None) -> None:
        self.conjunto = conjunto
        self.selecionada = selecionada
        self.update()

    def _area_planta(self) -> QRectF:
        return QRectF(self.rect()).adjusted(4, 4, -4, -60)

    def paintEvent(self, _evento) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#FFFFFF"))
        if self.conjunto is None:
            painter.setPen(QColor("#7F8C8D"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Escolha um conjunto à esquerda.")
            return
        self._zonas = desenhar_conjunto(
            painter, self._area_planta(), self.conjunto, selecionada=self.selecionada
        )
        desenhar_corte(painter, QRectF(self.rect()).adjusted(30, self.height() - 52, -30, -4),
                       self.conjunto)

    def _peca(self, ident: int | None) -> PecaColagem | None:
        if self.conjunto is None:
            return None
        return next((p for p in self.conjunto.pecas if p.id_linha == ident), None)

    def mousePressEvent(self, evento) -> None:  # noqa: N802
        ponto = evento.position()
        for ident, zona in reversed(self._zonas):
            if zona.contains(ponto):
                self.selecionada = ident
                self.peca_escolhida.emit(ident)
                peca = self._peca(ident)
                if peca is not None and not peca.base:
                    self._arrasto = (ponto, peca.desvio)
                self.update()
                return

    def mouseMoveEvent(self, evento) -> None:  # noqa: N802
        if self._arrasto is None or self.conjunto is None:
            return
        peca = self._peca(self.selecionada)
        if peca is None or peca.base:
            return
        inicio, desvio0 = self._arrasto
        zona_base = next((z for i, z in self._zonas if i == self.conjunto.base.id_linha), None)
        if zona_base is None or not self.conjunto.base.comp:
            return
        esc = zona_base.width() / self.conjunto.base.comp
        dx = (evento.position().x() - inicio.x()) / esc
        dy = -(evento.position().y() - inicio.y()) / esc
        base = self.conjunto.base
        if peca.encosto in ("C1", "C2", "CENTRO"):
            novo = desvio0 + dx
            limite = base.comp - peca.w if peca.encosto != "CENTRO" else (base.comp - peca.w) / 2
        else:
            novo = desvio0 + dy
            limite = base.larg - peca.h
        if peca.encosto == "CENTRO":
            novo = max(-abs(limite), min(abs(limite), novo))
        else:
            novo = max(0.0, min(max(limite, 0.0), novo))
        peca.desvio = round(novo)
        posicionar(base, peca)
        self.update()

    def mouseReleaseEvent(self, _evento) -> None:  # noqa: N802
        if self._arrasto is not None:
            peca = self._peca(self.selecionada)
            self._arrasto = None
            if peca is not None:
                self.peca_movida.emit(peca.id_linha, peca.desvio)


# ---------------------------------------------------------------------------
# PDF das colagens (A4 ao alto, vários conjuntos por folha)
# ---------------------------------------------------------------------------

ALTURA_DESENHO_MM = 40.0
COLUNAS_PDF = (
    ("ID", 7), ("Descricao", 30), ("Material", 34), ("Comp.", 11), ("Larg.", 11),
    ("Esp", 8), ("Qt.", 7), ("CNC_1", 13), ("CNC_2", 13), ("Artigo", 26), ("Notas", 22),
)


def _altura_bloco(conjunto: Conjunto, linha_mm: float) -> float:
    linhas_texto = 2 + len([p for p in conjunto.pecas if not p.base]) + len(conjunto.avisos)
    linhas_texto += len(passos_colagem(conjunto))
    return 8 + linha_mm * (len(conjunto.pecas) + 1) + 4.2 * linhas_texto + ALTURA_DESENHO_MM + 8


def exportar_pdf_colagens(caminho: Path, obra: str, conjuntos: list[Conjunto]) -> Path:
    """O PDF para a fábrica: cada conjunto com a tabela das peças e o desenho."""
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    pdf = QPdfWriter(str(caminho))
    pdf.setResolution(300)
    pdf.setPageLayout(QPageLayout(
        QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
        QMarginsF(5, 5, 5, 5), QPageLayout.Unit.Millimeter,  # margens mínimas (o Paulo, 30-11)
    ))
    pdf.setTitle(f"Colagens {obra}")
    painter = QPainter(pdf)
    mm = pdf.resolution() / 25.4
    pagina = pdf.pageLayout().paintRectPixels(pdf.resolution())
    largura_mm = pagina.width() / mm
    altura_mm = pagina.height() / mm
    soma = sum(l for _, l in COLUNAS_PDF)
    escala_col = largura_mm / soma
    linha_mm = 5.0
    numero_pagina = [1]

    def r(x, y, w, h) -> QRectF:
        return QRectF(x * mm, y * mm, w * mm, h * mm)

    def fonte(pt: float, negrito: bool = False) -> None:
        f = QFont("Segoe UI")
        f.setPointSizeF(pt)
        f.setBold(negrito)
        painter.setFont(f)

    def cabecalho() -> float:
        fonte(13, True)
        painter.setPen(QColor("#17202A"))
        painter.drawText(r(0, 0, largura_mm, 8), Qt.AlignmentFlag.AlignLeft, f"COLAGENS — {obra}")
        fonte(8)
        painter.drawText(
            r(0, 0, largura_mm, 8), Qt.AlignmentFlag.AlignRight,
            f"{len(conjuntos)} conjunto(s) · folha {numero_pagina[0]}",
        )
        painter.setPen(QPen(QColor("#5D6D7E"), 0.3 * mm))
        painter.drawLine(QPointF(0, 9 * mm), QPointF(largura_mm * mm, 9 * mm))
        return 12.0

    util_mm = altura_mm - 6  # o fundo da folha leva «pag: 1/3»
    total_paginas, y_sim = 1, 12.0
    for conjunto in conjuntos:
        altura = _altura_bloco(conjunto, linha_mm)
        if y_sim + altura > util_mm and y_sim > 12.5:
            total_paginas += 1
            y_sim = 12.0
        y_sim += altura

    def rodape() -> None:
        fonte(7)
        painter.setPen(QColor("#5D6D7E"))
        painter.drawText(r(0, altura_mm - 4, largura_mm, 4), Qt.AlignmentFlag.AlignRight,
                         f"pag: {numero_pagina[0]}/{total_paginas}")

    y = cabecalho()
    rodape()
    for conjunto in conjuntos:
        altura = _altura_bloco(conjunto, linha_mm)
        if y + altura > util_mm and y > 12.5:
            pdf.newPage()
            numero_pagina[0] += 1
            y = cabecalho()
            rodape()
        fonte(10.5, True)
        painter.setPen(QColor("#17202A"))
        n = conjunto.n_conjuntos
        texto_n = f"{n:.0f}" if abs(n - round(n)) < 0.01 else f"{n:.2f}"
        painter.drawText(r(0, y, largura_mm, 6), Qt.AlignmentFlag.AlignLeft,
                         f"{conjunto.codigo}   ·   {texto_n} conjunto(s)")
        y += 7
        # Tabela
        fonte(7, True)
        x = 0.0
        painter.setPen(QPen(QColor("#AAB7B8"), 0.15 * mm))
        painter.setBrush(QBrush(QColor("#EAEDED")))
        painter.drawRect(r(0, y, largura_mm, linha_mm))
        painter.setPen(QColor("#17202A"))
        for nome, largura in COLUNAS_PDF:
            w = largura * escala_col
            painter.drawText(r(x + 0.8, y, w - 1, linha_mm), Qt.AlignmentFlag.AlignVCenter, nome)
            x += w
        y += linha_mm
        fonte(7)
        for indice, peca in enumerate(sorted(conjunto.pecas, key=lambda p: not p.base)):
            v = peca.linha["v"]
            cor = COR_BASE if peca.base else QColor(CORES[(indice - 1) % len(CORES)]).lighter(170)
            painter.setPen(QPen(QColor("#AAB7B8"), 0.15 * mm))
            painter.setBrush(QBrush(cor))
            painter.drawRect(r(0, y, largura_mm, linha_mm))
            painter.setPen(QColor("#17202A"))
            x = 0.0
            for nome, largura in COLUNAS_PDF:
                w = largura * escala_col
                valor = str(v.get(nome, ""))
                if nome == "ID" and peca.base:
                    valor += " B"
                elidido = painter.fontMetrics().elidedText(
                    valor, Qt.TextElideMode.ElideRight, int((w - 1.2) * mm)
                )
                painter.drawText(r(x + 0.8, y, w - 1, linha_mm), Qt.AlignmentFlag.AlignVCenter,
                                 elidido)
                x += w
            y += linha_mm
        y += 1.5
        fonte(8)
        frases = ["B = peça base (fica por baixo e recebe as outras). A laranja: orla depois "
                  "de colar."]
        frases += [instrucao(conjunto, p) for p in conjunto.pecas if not p.base]
        frases += passos_colagem(conjunto)
        frases += [f"ATENÇÃO: {a}" for a in conjunto.avisos]
        for frase in frases:
            painter.setPen(QColor("#C0392B") if frase.startswith("ATENÇÃO") else QColor("#17202A"))
            painter.drawText(r(0, y, largura_mm, 4.2), Qt.AlignmentFlag.AlignVCenter, frase)
            y += 4.2
        # Desenho
        desenhar_conjunto(painter, r(0, y, largura_mm * 0.72, ALTURA_DESENHO_MM), conjunto,
                          letra=7.5)
        fonte(7)
        painter.setPen(QColor("#5D6D7E"))
        painter.drawText(r(largura_mm * 0.75, y + 8, largura_mm * 0.25, 4),
                         Qt.AlignmentFlag.AlignLeft, "Vista de lado (espessuras):")
        desenhar_corte(painter, r(largura_mm * 0.75, y + 13, largura_mm * 0.25, 12), conjunto,
                       letra=7)
        y += ALTURA_DESENHO_MM + 4
        painter.setPen(QPen(QColor("#D5D8DC"), 0.2 * mm))
        painter.drawLine(QPointF(0, y * mm), QPointF(largura_mm * mm, y * mm))
        y += 4
    painter.end()
    return caminho


# ---------------------------------------------------------------------------
# Contorno de uma peça com forma (avisos de CAM)
# ---------------------------------------------------------------------------

class ContornoPeca(QWidget):
    """O contorno lido do XML do iMos; as arestas a corrigir ficam a vermelho."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMinimumSize(260, 200)
        self.percurso: list = []
        self.arestas_mal: set[int] = set()
        self.texto = "Escolha uma peça da lista."

    def mostrar(self, percurso, arestas_mal, texto: str = "") -> None:
        self.percurso = list(percurso or [])
        self.arestas_mal = set(arestas_mal or [])
        self.texto = texto or "Sem contorno no XML do iMos (a obra ainda não tem CAM?)."
        self.update()

    def paintEvent(self, _evento) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#FFFFFF"))
        if len(self.percurso) < 2:
            painter.setPen(QColor("#7F8C8D"))
            painter.drawText(self.rect().adjusted(8, 8, -8, -8),
                             Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.texto)
            return
        xs = [p[0] for p in self.percurso]
        ys = [p[1] for p in self.percurso]
        largura = max(max(xs) - min(xs), 1.0)
        altura = max(max(ys) - min(ys), 1.0)
        # Espaço à volta: números das arestas por fora, pinos de encosto e eixos (em baixo e à
        # esquerda, como a peça fica na máquina) e duas linhas de texto.
        area = QRectF(self.rect()).adjusted(58, 30, -34, -84)
        esc = min(area.width() / largura, area.height() / altura)

        def ecra(x, y) -> QPointF:
            # Espelhado em X, para ficar como a imagem que o iMos grava da peça
            # (confirmado na 1424_01, peça 10446, 28-11-2026).
            return QPointF(area.left() + (max(xs) - x) * esc,
                           area.bottom() - (y - min(ys)) * esc)

        poligono = QPolygonF([ecra(p[0], p[1]) for p in self.percurso])
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#FBF8F3"))
        painter.drawPolygon(poligono)
        canto = QPointF(area.left(), area.bottom())  # zero da máquina (em baixo à esquerda)
        self._desenhar_maquina(painter, canto, largura * esc, altura * esc, esc)
        # A aresta mais comprida de cada número leva o número (as arestas em arco vêm aos
        # bocados com o mesmo número).
        onde_numerar: dict[int, tuple[float, int]] = {}
        for k, (anterior, ponto) in enumerate(zip(self.percurso, self.percurso[1:])):
            cid = int(ponto[3])
            if cid:
                tamanho = math.hypot(ponto[0] - anterior[0], ponto[1] - anterior[1])
                if tamanho > onde_numerar.get(cid, (-1, 0))[0]:
                    onde_numerar[cid] = (tamanho, k)
        numerar = {k for _t, k in onde_numerar.values()}

        for k, (anterior, ponto) in enumerate(zip(self.percurso, self.percurso[1:])):
            x0, y0 = anterior[0], anterior[1]
            x1, y1, bulge, cid = ponto[0], ponto[1], ponto[2], int(ponto[3])
            mal = cid in self.arestas_mal
            painter.setPen(QPen(QColor("#E74C3C") if mal else QColor("#2C3E50"),
                                3.0 if mal else 1.6))
            caminho = QPainterPath(ecra(x0, y0))
            if bulge:
                # Arco pelo bulge (tan(ângulo/4)): ponto do meio do arco.
                mx, my = (x0 + x1) / 2, (y0 + y1) / 2
                dx, dy = x1 - x0, y1 - y0
                sagita = bulge * math.hypot(dx, dy) / 2
                comprimento = math.hypot(dx, dy) or 1
                px, py = mx + sagita * dy / comprimento, my - sagita * dx / comprimento
                caminho.quadTo(ecra(2 * px - mx, 2 * py - my), ecra(x1, y1))
            else:
                caminho.lineTo(ecra(x1, y1))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(caminho)
            if cid and k in numerar:
                # O número fica FORA da peça, afastado da aresta (não em cima da linha).
                centro = posicao_numero_aresta(ecra(x0, y0), ecra(x1, y1), poligono, 15)
                fonte = QFont(self.font())
                fonte.setPointSizeF(11)
                fonte.setBold(True)
                painter.setFont(fonte)
                painter.setPen(QColor("#E74C3C") if mal else QColor("#1F4E99"))
                painter.drawText(QRectF(centro.x() - 14, centro.y() - 10, 28, 20),
                                 Qt.AlignmentFlag.AlignCenter, str(cid))
                painter.setFont(self.font())
        # Início do contorno (onde começa o lado 1), como o ponto vermelho das imagens do iMos.
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#E74C3C"))
        painter.drawEllipse(ecra(self.percurso[0][0], self.percurso[0][1]), 4, 4)
        painter.setPen(QColor("#34495E"))
        aviso = " · a vermelho: arestas a corrigir no iMos" if self.arestas_mal else ""
        texto = (f"{_n(largura)} x {_n(altura)} mm{aviso}.\n"
                 "Na máquina: lado 1 = referência (ponto vermelho = início), 2 pinos de "
                 "encosto em XX e 1 em YY (só representação).")
        if altura > largura * 1.05:
            texto += "\nO lado maior está em YY: rode a peça no iMos (lado maior em XX)."
        painter.drawText(QRectF(self.rect()).adjusted(6, self.height() - 52, -6, -2),
                         Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextWordWrap, texto)

    def _desenhar_maquina(self, painter: QPainter, canto: QPointF, w: float, h: float,
                          esc: float) -> None:
        """Só a representação gráfica da mesa da CNC: os eixos XX (vermelho) e YY (verde) a
        partir do zero e os pinos de encosto — 2 no eixo XX (por baixo da peça) e 1 no eixo
        YY (à esquerda), como nas imagens do iMos."""
        raio = 7.0
        painter.setPen(QPen(QColor("#7F8C8D"), 1))
        painter.setBrush(QColor("#A6ACAF"))
        for dist in (min(150 * esc, w * 0.15), min(450 * esc, w * 0.40)):
            painter.drawEllipse(QPointF(canto.x() + max(dist, raio * 2), canto.y() + raio + 1),
                                raio, raio)
        painter.drawEllipse(QPointF(canto.x() - raio - 1,
                                    canto.y() - max(min(150 * esc, h * 0.15), raio * 2)),
                            raio, raio)
        # Eixos
        origem = QPointF(canto.x() - 34, canto.y() + 30)
        for cor, fim, nome in ((QColor("#E74C3C"), QPointF(origem.x() + 30, origem.y()), "X"),
                               (QColor("#27AE60"), QPointF(origem.x(), origem.y() - 30), "Y")):
            painter.setPen(QPen(cor, 2))
            painter.drawLine(origem, fim)
            painter.setPen(cor)
            painter.drawText(QRectF(fim.x() - 2, fim.y() - 14, 14, 14),
                             Qt.AlignmentFlag.AlignCenter, nome)
        painter.setBrush(Qt.BrushStyle.NoBrush)


def posicao_numero_aresta(p0: QPointF, p1: QPointF, poligono, distancia: float) -> QPointF:
    """O sítio do número de uma aresta: no meio dela, afastado ``distancia`` para FORA da
    peça (das duas normais, a que cai fora do polígono), para não ficar em cima da linha."""
    meio = QPointF((p0.x() + p1.x()) / 2, (p0.y() + p1.y()) / 2)
    dx, dy = p1.x() - p0.x(), p1.y() - p0.y()
    comprimento = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / comprimento, dx / comprimento
    for sinal in (1, -1):
        ponto = QPointF(meio.x() + sinal * nx * distancia, meio.y() + sinal * ny * distancia)
        perto = QPointF(meio.x() + sinal * nx * 2, meio.y() + sinal * ny * 2)
        if not poligono.containsPoint(perto, Qt.FillRule.OddEvenFill):
            return ponto
    return QPointF(meio.x() + nx * distancia, meio.y() + ny * distancia)
