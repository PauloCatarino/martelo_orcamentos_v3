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
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu, QPlainTextEdit, QPushButton,
    QScrollArea, QTabWidget, QToolButton, QVBoxLayout, QWidget,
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
                 parent=None, descricoes_obra: list[str] | None = None) -> None:
        super().__init__(parent)
        self.descricoes_obra = list(dict.fromkeys(d for d in descricoes_obra or [] if d))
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
        self.margem.setValue(int(prefs.get("margem_orlas", 8)))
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
        repor = QPushButton("Repor as larguras e mostrar todas as colunas")
        repor.setToolTip("Esquecer as larguras que arrastou e as colunas que escondeu em todas as "
                         "tabelas da lista. (Para esconder uma coluna: botão direito no título dela.)")
        repor.clicked.connect(self._repor_larguras)
        f.addRow("Colunas:", repor)
        separadores.addTab(geral, "Geral")

        artigo = QWidget()
        va = QVBoxLayout(artigo)
        self.ocultar_gaveteiro = QCheckBox("Ocultar estas peças na listagem por artigo")
        self.ocultar_gaveteiro.setChecked(bool(prefs.get("ocultar_gaveteiro")))
        self.ocultar_gaveteiro.setToolTip(
            "As descrições abaixo não aparecem no separador Por artigo nem no PDF/Excel por artigo "
            "(a folha A3 dos operadores fica mais simples). Continuam nas Peças e no Cut-Rite."
        )
        va.addWidget(self.ocultar_gaveteiro)
        va.addWidget(QLabel("Peças a ocultar (descrições; maiúsculas, acentos e «_» não contam):"))
        self.descricoes_gaveteiro = QListWidget()
        self.descricoes_gaveteiro.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.descricoes_gaveteiro.setToolTip("Duplo clique para mudar o texto de uma linha.")
        try:
            from app.ui import tema  # noqa: PLC0415

            self.descricoes_gaveteiro.setStyleSheet(tema.ESTILO_LISTAS)
        except Exception:  # pragma: no cover
            pass
        for texto in prefs.get("descricoes_gaveteiro") or lmi.PREFERENCIAS_PADRAO["descricoes_gaveteiro"]:
            self._mais_descricao(texto)
        va.addWidget(self.descricoes_gaveteiro, 1)
        botoes = QHBoxLayout()
        for texto, dica, funcao in (
            ("Acrescentar…", "Escrever uma descrição nova.", self._acrescentar_descricao),
            ("Da obra…", "Escolher das descrições da obra aberta.", self._descricao_da_obra),
            ("Editar", "Mudar o texto da descrição escolhida.", self._editar_descricao),
            ("Remover", "Tirar as descrições escolhidas da lista.", self._remover_descricao),
            ("Repor", "Voltar à lista de origem (gaveteiro).", self._repor_descricoes),
        ):
            b = QPushButton(texto)
            b.setToolTip(dica)
            b.clicked.connect(funcao)
            botoes.addWidget(b)
        va.addLayout(botoes)
        separadores.addTab(artigo, "Por artigo")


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

    def _repor_larguras(self) -> None:
        self.prefs["larguras"] = {}
        self.prefs["colunas_ocultas"] = list(lmi.OCULTAS_PADRAO)
        self.prefs["colunas_ocultas_tabelas"] = {}
        self.status_label.setText("Larguras automáticas e todas as colunas à vista depois de Gravar.")

    # ---- peças a ocultar no Por artigo ----
    def _mais_descricao(self, texto: str) -> None:
        item = QListWidgetItem(texto)
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
        self.descricoes_gaveteiro.addItem(item)

    def _descricoes(self) -> list[str]:
        return [self.descricoes_gaveteiro.item(i).text().strip()
                for i in range(self.descricoes_gaveteiro.count())
                if self.descricoes_gaveteiro.item(i).text().strip()]

    def _acrescentar_descricao(self) -> None:
        from PySide6.QtWidgets import QInputDialog  # noqa: PLC0415

        texto, ok = QInputDialog.getText(self, "Peça a ocultar", "Descrição:")
        if ok and texto.strip():
            self._mais_descricao(texto.strip())

    def _descricao_da_obra(self) -> None:
        from PySide6.QtWidgets import QInputDialog  # noqa: PLC0415

        ja = {lmi._norma_descricao(d) for d in self._descricoes()}
        faltam = [d for d in self.descricoes_obra if lmi._norma_descricao(d) not in ja]
        if not faltam:
            self.status_label.setText("Todas as descrições da obra já estão na lista (ou não há obra).")
            return
        texto, ok = QInputDialog.getItem(self, "Peça a ocultar", "Descrição da obra:",
                                         sorted(faltam, key=str.casefold), 0, False)
        if ok and texto:
            self._mais_descricao(texto)

    def _editar_descricao(self) -> None:
        item = self.descricoes_gaveteiro.currentItem()
        if item is not None:
            self.descricoes_gaveteiro.editItem(item)

    def _remover_descricao(self) -> None:
        for item in self.descricoes_gaveteiro.selectedItems():
            self.descricoes_gaveteiro.takeItem(self.descricoes_gaveteiro.row(item))

    def _repor_descricoes(self) -> None:
        self.descricoes_gaveteiro.clear()
        for texto in lmi.PREFERENCIAS_PADRAO["descricoes_gaveteiro"]:
            self._mais_descricao(texto)

    def resultado(self) -> dict:
        prefs = dict(self.prefs)
        prefs["margem_orlas"] = self.margem.value()
        prefs["desperdicio_placas"] = self.desperdicio.value()
        prefs["regras_desligadas"] = [c for c, cx in self.caixas_regras.items() if not cx.isChecked()]
        prefs["ocultar_gaveteiro"] = self.ocultar_gaveteiro.isChecked()
        prefs["descricoes_gaveteiro"] = self._descricoes()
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
    ("pdf_lacagens", "PDF — Lacagem para o fornecedor",
     "Cabeçalho do fornecedor e as peças com Tipo_Lacagem (cópia fornecedor e cliente)."),
    ("pdf_ferragens", "PDF — Ferragens para o armazém",
     "Ferragens, perfis/SPP, comprados e extra, com Receb e Envia."),
    ("pdf_ferragens_artigo", "PDF — Ferragens por artigo",
     "Cada ferragem com o artigo onde entra e a quantidade nesse artigo (para a produção)."),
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


# ---------------------------------------------------------------------------
# Imagem em grande ao passar o rato
# ---------------------------------------------------------------------------

def dica_imagem(caminho: Path | None, texto: str = "", largura: int = 420) -> str:
    """Dica (tooltip) com a imagem em grande, para perceber bem o material/ferragem."""
    if not caminho:
        return texto
    from urllib.request import pathname2url  # noqa: PLC0415

    url = "file:" + pathname2url(str(caminho))
    return (f"<div style='text-align:center'><b>{texto}</b><br>"
            f"<img src='{url}' width='{largura}'><br><small>{caminho}</small></div>")


# ---------------------------------------------------------------------------
# Ferragem extra (não desenhada no iMos)
# ---------------------------------------------------------------------------

class FerragemExtraDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Acrescentar ferragem extra")
        layout = QVBoxLayout(self)
        f = QFormLayout()
        self.ref = QLineEdit()
        self.ref.setToolTip("Ref PHC (ex.: FF01295). Se existir nas Matérias-Primas e a descrição "
                            "ficar vazia, a descrição e a unidade vêm de lá.")
        self.descricao = QLineEdit()
        self.descricao.setToolTip("O que é (ex.: Transformador LED 60 W).")
        self.qt = QLineEdit("1")
        self.qt.setToolTip("Quantidade (pode escrever contas: 2*3).")
        self.un = QLineEdit("UN")
        self.un.setToolTip("Unidade: UN, ml, PAR, KG…")
        self.obs = QLineEdit()
        self.obs.setToolTip("Observações para o armazém.")
        f.addRow("Ref PHC:", self.ref)
        f.addRow("Descrição:", self.descricao)
        f.addRow("Quantidade:", self.qt)
        f.addRow("Unidade:", self.un)
        f.addRow("Obs.:", self.obs)
        layout.addLayout(f)
        caixa = QDialogButtonBox()
        ok = caixa.addButton("Acrescentar", QDialogButtonBox.ButtonRole.AcceptRole)
        ok.setToolTip("Acrescentar a ferragem às Extra desta lista.")
        cancelar = caixa.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Fechar sem acrescentar.")
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)
        layout.addWidget(caixa)
        self.status_label = QLabel("Fica nas Extra (linha verde) e vai no PDF do armazém.")
        layout.addWidget(self.status_label)

    def dados(self) -> dict:
        qt = lmi._f(lmi.avaliar(self.qt.text())) or 1
        return {"ref_phc": self.ref.text().strip(), "descricao": self.descricao.text().strip(),
                "qt": qt, "un": self.un.text().strip() or "UN", "obs": self.obs.text().strip()}


# ---------------------------------------------------------------------------
# Pré-visualização do PDF por artigo, com as quebras de página
# ---------------------------------------------------------------------------

class PreVisualizacaoArtigoDialog(QDialog):
    """À esquerda os artigos (marcado = começa página nova); à direita as páginas do PDF A3."""

    def __init__(self, lista: dict, ocultar, quebras: list[str], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Por artigo — pré-visualizar e escolher as quebras de página")
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.resize(1500, 900)
        self.lista_obra = lista
        self.ocultar = ocultar
        layout = QHBoxLayout(self)
        esquerda = QVBoxLayout()
        esquerda.addWidget(QLabel("<b>Página nova antes de:</b>"))
        self.artigos = QListWidget()
        self.artigos.setToolTip("Marque um artigo para ele começar numa página nova do PDF.")
        try:
            from app.ui import tema  # noqa: PLC0415

            self.artigos.setStyleSheet(tema.ESTILO_LISTAS)
        except Exception:  # pragma: no cover
            pass
        from app.services import lista_material_integrada_export as exportar  # noqa: PLC0415

        self._exportar = exportar
        nomes = list(dict.fromkeys(a for a, _ in exportar.linhas_por_artigo(lista, ocultar)))
        for nome in nomes:
            item = QListWidgetItem(nome)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if nome in set(quebras)
                               else Qt.CheckState.Unchecked)
            self.artigos.addItem(item)
        esquerda.addWidget(self.artigos, 1)
        linha = QHBoxLayout()
        auto = QPushButton("Automáticas")
        auto.setToolTip("Página nova sempre que muda o artigo principal (ex.: RP_K_40 → RP_K_41), "
                        "como o «Inteligente» do Excel.")
        auto.clicked.connect(self._automaticas)
        limpar = QPushButton("Limpar")
        limpar.setToolTip("Tirar todas as quebras (o PDF corre seguido).")
        limpar.clicked.connect(lambda: self._marcar(set()))
        atualizar = QPushButton("Atualizar pré-visualização")
        atualizar.setToolTip("Voltar a desenhar as páginas com as quebras marcadas.")
        atualizar.clicked.connect(self._desenhar)
        for b in (auto, limpar, atualizar):
            linha.addWidget(b)
        esquerda.addLayout(linha)
        caixa = QDialogButtonBox()
        ok = caixa.addButton("Guardar quebras", QDialogButtonBox.ButtonRole.AcceptRole)
        ok.setToolTip("Guardar as quebras na lista (usadas no PDF e no Excel por artigo).")
        cancelar = caixa.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Fechar sem mudar as quebras.")
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)
        esquerda.addWidget(caixa)
        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        esquerda.addWidget(self.status_label)
        caixa_esq = QWidget()
        caixa_esq.setLayout(esquerda)
        caixa_esq.setMaximumWidth(380)
        layout.addWidget(caixa_esq)
        self.paginas = QScrollArea()
        self.paginas.setWidgetResizable(True)
        self.paginas.setToolTip("As páginas do PDF A3 horizontal, como vão sair.")
        layout.addWidget(self.paginas, 1)
        self._desenhar()

    def quebras(self) -> list[str]:
        return [self.artigos.item(i).text() for i in range(self.artigos.count())
                if self.artigos.item(i).checkState() == Qt.CheckState.Checked]

    def _marcar(self, nomes: set[str]) -> None:
        for i in range(self.artigos.count()):
            item = self.artigos.item(i)
            item.setCheckState(Qt.CheckState.Checked if item.text() in nomes
                               else Qt.CheckState.Unchecked)
        self._desenhar()

    def _automaticas(self) -> None:
        nomes = [self.artigos.item(i).text() for i in range(self.artigos.count())]
        self._marcar(set(lmi.quebras_automaticas(nomes)))

    def _desenhar(self) -> None:
        import tempfile  # noqa: PLC0415
        import uuid  # noqa: PLC0415

        from PySide6.QtCore import QBuffer, QByteArray, QSize  # noqa: PLC0415
        from PySide6.QtPdf import QPdfDocument  # noqa: PLC0415

        # Um ficheiro novo de cada vez e lido para a memória: o Windows não deixava escrever
        # por cima do anterior enquanto estava aberto («WinError 32», o Paulo, 30-11).
        pasta = Path(tempfile.gettempdir()) / "martelo_previsualizacao"
        pasta.mkdir(exist_ok=True)
        destino = pasta / f"previa_{uuid.uuid4().hex}.pdf"
        try:
            self._exportar.pdf_por_artigo(destino, self.lista_obra, self.ocultar, self.quebras())
            dados = destino.read_bytes()
        except OSError as erro:
            self.status_label.setText(f"Não foi possível desenhar: {erro}")
            return
        try:
            destino.unlink()
        except OSError:
            pass
        self._buffer = QBuffer(self)
        self._buffer.setData(QByteArray(dados))
        self._buffer.open(QBuffer.OpenModeFlag.ReadOnly)
        documento = QPdfDocument(self)
        documento.load(self._buffer)
        caixa = QWidget()
        v = QVBoxLayout(caixa)
        for n in range(documento.pageCount()):
            tamanho = documento.pagePointSize(n)
            escala = 1000 / max(tamanho.width(), 1)
            imagem = documento.render(n, QSize(int(tamanho.width() * escala),
                                               int(tamanho.height() * escala)))
            rotulo = QLabel()
            rotulo.setPixmap(QPixmap.fromImage(imagem))
            rotulo.setStyleSheet("border:1px solid #AAB7B8; background:#FFFFFF;")
            v.addWidget(QLabel(f"Página {n + 1} de {documento.pageCount()}"))
            v.addWidget(rotulo)
        documento.close()
        self.paginas.setWidget(caixa)
        self.status_label.setText(f"{len(self.quebras())} quebra(s) · as páginas à direita são o "
                                  "PDF como vai sair (A3 horizontal).")


# ---------------------------------------------------------------------------
# Assistente do código Colar (como o frmColar do Excel)
# ---------------------------------------------------------------------------

class ColarDialog(QDialog):
    """Colar as linhas escolhidas (ou editar uma colagem já feita, ``codigo_antigo``).

    Pedido do Paulo (30-11): sobremedida +Comp/+Larg (20 por defeito, para o Cut-Rite cortar
    maior e retificar depois de colar), quantidade de conjuntos (a Qt das linhas passa a
    conjuntos × peças, com a conta no «f»), limpar as orlas das peças (se estão preenchidas
    quer dizer que se orlam ANTES de colar) e a orla que se põe depois de colar."""

    def __init__(self, linhas: list[dict], parent=None, codigo_antigo: str = "") -> None:
        super().__init__(parent)
        from app.domain import codigo_colar  # noqa: PLC0415

        self._cc = codigo_colar
        self.linhas = linhas
        self.codigo_antigo = codigo_antigo
        antigo = None
        if codigo_antigo:
            try:
                antigo = codigo_colar.ler(codigo_antigo)
            except ValueError:
                antigo = None
        qts_antigas = dict(antigo.pecas) if antigo else {}
        self.setWindowTitle(f"Editar a colagem {codigo_antigo}" if codigo_antigo
                            else "Colar as linhas escolhidas")
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Quantas peças de cada linha entram num conjunto colado:"))
        grelha = QFormLayout()
        self.quantidades: dict[int, SpinSemScroll] = {}
        for linha in linhas:
            spin = SpinSemScroll()
            spin.setRange(1, 20)
            spin.setValue(qts_antigas.get(linha["id"], 2 if len(linhas) == 1 else 1))
            spin.setToolTip("Peças desta linha em cada conjunto (2 = duas peças iguais coladas).")
            spin.valueChanged.connect(self._atualizar)
            v = linha["v"]
            grelha.addRow(f"ID {linha['id']} — {v.get('Descricao', '')} "
                          f"({v.get('Comp.', '')} x {v.get('Larg.', '')} · {v.get('Material', '')}):",
                          spin)
            self.quantidades[linha["id"]] = spin
        layout.addLayout(grelha)

        caixa_qt = QGroupBox("Conjuntos e corte")
        fq = QFormLayout(caixa_qt)
        self.n_conjuntos = SpinSemScroll()
        self.n_conjuntos.setRange(1, 999)
        self.n_conjuntos.setValue(lmi.conjuntos_sugeridos(linhas, self.pecas()))
        self.n_conjuntos.setToolTip("Quantos conjuntos colados se fazem. A Qt a cortar de cada linha "
                                    "passa a ser conjuntos × peças por conjunto (fica a conta no «f»).")
        self.spin_mais_comp = SpinSemScroll()
        self.spin_mais_comp.setRange(0, 500)
        self.spin_mais_comp.setSuffix(" mm")
        self.spin_mais_larg = SpinSemScroll()
        self.spin_mais_larg.setRange(0, 500)
        self.spin_mais_larg.setSuffix(" mm")
        primeira = linhas[0]["v"] if linhas else {}
        for spin, coluna in ((self.spin_mais_comp, "+Comp"), (self.spin_mais_larg, "+Larg")):
            atual = str(primeira.get(coluna, "") or "").strip()
            spin.setValue(int(lmi._f(atual)) if (codigo_antigo and atual) else
                          lmi.SOBREMEDIDA_COLAGEM)
            spin.setToolTip("Sobremedida no corte (coluna " + coluna + "): o Cut-Rite corta a peça "
                            "maior e depois de colar retifica-se para a medida final.")
            spin.valueChanged.connect(self._atualizar)
        self.n_conjuntos.valueChanged.connect(self._atualizar)
        fq.addRow("Nº de conjuntos:", self.n_conjuntos)
        fq.addRow("+Comp:", self.spin_mais_comp)
        fq.addRow("+Larg:", self.spin_mais_larg)
        layout.addWidget(caixa_qt)

        caixa_antes = QGroupBox("Orlas ANTES de colar")
        fa = QVBoxLayout(caixa_antes)
        orlas_pecas = sorted({l["v"].get(c, "") for l in linhas for c in lmi.COLUNAS_ORLA} - {""})
        self.limpar_orlas = QCheckBox("Limpar as orlas das peças (não levam orla antes de colar)")
        self.limpar_orlas.setToolTip("Apaga Orla ESQ/DIR/CIMA/BAIXO destas linhas. Se ficarem "
                                     "preenchidas, as peças são orladas antes de colar.")
        self.limpar_orlas.setEnabled(bool(orlas_pecas))
        fa.addWidget(QLabel("Orlas nas peças: " + (", ".join(orlas_pecas) if orlas_pecas
                                                    else "nenhuma")))
        fa.addWidget(self.limpar_orlas)
        layout.addWidget(caixa_antes)

        caixa_orla = QGroupBox("Orla DEPOIS de colar")
        fo = QFormLayout(caixa_orla)
        self.comprimentos = SpinSemScroll()
        self.comprimentos.setRange(0, 2)
        self.comprimentos.setToolTip("Quantos comprimentos levam orla depois de colar (0, 1 ou 2).")
        self.larguras = SpinSemScroll()
        self.larguras.setRange(0, 2)
        self.larguras.setToolTip("Quantas larguras levam orla depois de colar (0, 1 ou 2).")
        self.raio = QCheckBox("Raio / meia-lua")
        self.raio.setToolTip("A orla vai também no raio (OR).")
        self.orla = QLineEdit()
        self.orla.setPlaceholderText("ex.: PVC_1.0_LINHO")
        self.orla.setToolTip("A orla que se põe depois de colar (fica nas Notas como «Orla depois "
                             "de colar: …» e entra no resumo de orlas com a espessura colada).")
        import re  # noqa: PLC0415

        for linha in linhas:
            achado = re.search(r"orla depois de colar\s*:\s*(\S+)", str(linha["v"].get("Notas", "")),
                               re.I)
            if achado:
                self.orla.setText(achado.group(1))
                break
        if not self.orla.text() and orlas_pecas:
            self.orla.setText(next((o for o in orlas_pecas if lmi.familia_orla(o)), ""))
        if antigo:
            orlas = set(antigo.orlas)
            self.comprimentos.setValue(2 if orlas & {"O4L", "OC2"} else 1 if "OC1" in orlas else 0)
            self.larguras.setValue(2 if orlas & {"O4L", "OL2"} else 1 if "OL1" in orlas else 0)
            self.raio.setChecked("OR" in orlas)
        fo.addRow("Comprimentos:", self.comprimentos)
        fo.addRow("Larguras:", self.larguras)
        fo.addRow(self.raio)
        fo.addRow("Orla:", self.orla)
        layout.addWidget(caixa_orla)
        self.cnc_antes = QCheckBox("CNC antes de colar")
        self.cnc_antes.setToolTip("As peças passam na CNC soltas, antes de colar.")
        self.cnc_depois = QCheckBox("CNC depois de colar")
        self.cnc_depois.setToolTip("O conjunto já colado passa na CNC.")
        if antigo:
            self.cnc_antes.setChecked(antigo.cnc_inicio)
            self.cnc_depois.setChecked(antigo.cnc_fim)
        for caixa in (self.cnc_antes, self.cnc_depois):
            layout.addWidget(caixa)
        for w in (self.comprimentos, self.larguras):
            w.valueChanged.connect(self._atualizar)
        for w in (self.raio, self.cnc_antes, self.cnc_depois):
            w.toggled.connect(self._atualizar)
        self.previa = QLabel()
        self.previa.setWordWrap(True)
        layout.addWidget(self.previa)
        caixa = QDialogButtonBox()
        ok = caixa.addButton("Gravar a colagem" if codigo_antigo else "Escrever o código",
                             QDialogButtonBox.ButtonRole.AcceptRole)
        ok.setToolTip("Escrever o código Colar, a Qt, +Comp/+Larg e as orlas nas linhas.")
        cancelar = caixa.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Fechar sem escrever.")
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)
        layout.addWidget(caixa)
        self.status_label = QLabel("As linhas com o mesmo código formam um conjunto (separador Colagens).")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        self._atualizar()

    def pecas(self) -> list[tuple[int, int]]:
        return [(ident, spin.value()) for ident, spin in self.quantidades.items()]

    def conjuntos(self) -> int:
        return self.n_conjuntos.value()

    def mais_comp(self) -> int:
        return self.spin_mais_comp.value()

    def mais_larg(self) -> int:
        return self.spin_mais_larg.value()

    def codigo(self):
        orlas = self._cc.orlas_depois(self.comprimentos.value(), self.larguras.value(),
                                      self.raio.isChecked())
        return self._cc.CodigoColar(tuple(self.pecas()), orlas, self.cnc_antes.isChecked(),
                                    self.cnc_depois.isChecked())

    def orla_depois(self) -> str:
        if not self.codigo().orlas:
            return ""
        return self.orla.text().strip()

    def _atualizar(self, *_x) -> None:
        if not hasattr(self, "n_conjuntos"):
            return
        texto = self._cc.montar(self.codigo())
        qts = " · ".join(f"ID {i}: {self.conjuntos()} × {q} = {self.conjuntos() * q}"
                         for i, q in self.pecas())
        try:
            self._cc.ler(texto)
            self.previa.setText(f"Código: <b>{texto}</b><br>Qt a cortar: {qts}")
        except ValueError as erro:
            self.previa.setText(f"<span style='color:#C0392B'>Código «{texto}» {erro}.</span>")
