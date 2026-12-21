"""Separador «Custo da obra» da Lista Material Integrada (pedido do Paulo, 01-12-2026).

Réplica do mockup aprovado (``CUSTEIO_OBRA_mockup_v1_20261201.html``): indicadores no topo,
resumo por categoria com as margens desta obra, mini painel com 4 gráficos e o detalhe por
categoria, onde se mudam descrições, quantidades e preços (só nesta obra). As contas estão em
``lista_material_custo_service``; aqui só se juntam as fontes e se desenha.
"""

from __future__ import annotations

import copy
import time
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QHeaderView,
    QLabel, QMenu, QMessageBox, QPushButton, QSizePolicy, QSplitter, QTableWidget,
    QTableWidgetItem, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from app.services import lista_material_custo_service as c
from app.services import lista_material_integrada_service as lmi
from app.ui import tema
from app.ui.widgets.combo_sem_scroll import SpinDuploSemScroll
from app.ui.widgets.lista_material_extras import icone_simbolo
from app.ui.widgets.tabela_lista_material import ArvoreRealcada, TabelaRealcada

#: Cor de cada origem do preço (o «chip» na tabela e o gráfico «Origem dos preços»).
CORES_ORIGEM = {
    c.ORIGEM_MP: ("#DCEAD8", "#315C35"), c.ORIGEM_PHC: ("#D8E7F3", "#244A63"),
    c.ORIGEM_STREAMLIT: ("#D8E7F3", "#244A63"), c.ORIGEM_MEDIDO: ("#D5E8E4", "#24544C"),
    c.ORIGEM_IMOS: ("#F2DEB3", "#6D4B16"), c.ORIGEM_FAMILIA: ("#F2DEB3", "#6D4B16"),
    c.ORIGEM_ESTIMADO: ("#F2DEB3", "#6D4B16"), c.ORIGEM_MAO: ("#E3E0DC", "#4A4641"),
    c.ORIGEM_LISTA: ("#E3E0DC", "#4A4641"), c.ORIGEM_SEM: ("#E8C7C1", "#7A231C"),
    c.ORIGEM_PHC_PARECIDA: ("#F2DEB3", "#6D4B16"),
}
COR_EDITADA = QColor("#D8E7F3")
COR_CONFIRMAR = QColor("#F2DEB3")
COR_SEM_PRECO = QColor("#E8C7C1")
COR_CATEGORIA = QColor(tema.BEGE_AREIA)

PASTA_CUTRITE_PADRAO = r"I:\Cutrite\V12-Data\Data"

#: Segundos seguidos no separador que contam como «esteve a validar os preços» (o Paulo, 21-12-2026).
SEGUNDOS_A_VALIDAR = 30

#: «12,5», «20+20», «8,62 €» → número (a mesma leitura das ferragens da lista).
ler_numero = lmi.ler_numero


def _num(valor: float, casas: int = 2) -> str:
    return c._num(valor, casas)


def _euros(valor: float) -> str:
    """Preço unitário com o símbolo: «8,01 €», «0,143 €» (abaixo de 1 € com 3 casas)."""
    return f"{_num(valor, 3 if 0 < abs(valor) < 1 else 2)} €"


class _TemposWorker(QThread):
    """Lê o Streamlit (só SELECT) fora do ecrã, como na Análise."""

    pronto = Signal(object)
    falhou = Signal(str)

    def __init__(self, ligacao: str, ano: int, ordem: str, modelo: str, parent=None) -> None:
        super().__init__(parent)
        self._args = (ligacao, ano, ordem, modelo)

    def run(self) -> None:
        from app.services import tempos_lista_material_service as tempos  # noqa: PLC0415

        try:
            self.pronto.emit(tempos.fetch(*self._args))
        except Exception:  # noqa: BLE001 - os erros do driver trazem a ligação
            self.falhou.emit("Não foi possível consultar os tempos no Streamlit (ligação ou acesso "
                             "às tabelas).")
        finally:
            self._args = None


# ---------------------------------------------------------------------------
# Mini painel: 4 gráficos desenhados à mão (QPainter), como no mockup
# ---------------------------------------------------------------------------

class PainelCusto(QWidget):
    """Para onde vai o custo · Origem dos preços · Horas por setor · As 8 linhas mais caras."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.resumo: c.Resumo | None = None
        self.linhas: list[c.LinhaCusto] = []
        self.setMinimumSize(420, 300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setToolTip("Mini painel do custo desta obra. Muda logo que se muda uma margem, "
                        "uma quantidade ou um preço.")

    def mostrar(self, resumo: c.Resumo, linhas: list[c.LinhaCusto]) -> None:
        self.resumo, self.linhas = resumo, linhas
        self.update()

    def paintEvent(self, _evento) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor("#FFFFFF"))
        if self.resumo is None:
            p.end()
            return
        w, h = self.width(), self.height()
        meio_x, meio_y = w / 2, h * 0.42
        caixas = (QRectF(8, 6, meio_x - 16, meio_y - 10), QRectF(meio_x + 8, 6, meio_x - 16, meio_y - 10),
                  QRectF(8, meio_y + 4, meio_x - 16, h - meio_y - 10),
                  QRectF(meio_x + 8, meio_y + 4, meio_x - 16, h - meio_y - 10))
        p.setPen(QPen(QColor(tema.CINZA_CASTANHO)))
        p.drawLine(QPointF(meio_x, 6), QPointF(meio_x, h - 6))
        p.drawLine(QPointF(8, meio_y), QPointF(w - 8, meio_y))
        self._categorias(p, caixas[0])
        self._origens(p, caixas[1])
        self._horas(p, caixas[2])
        self._mais_caras(p, caixas[3])
        p.end()

    @staticmethod
    def _titulo(p: QPainter, caixa: QRectF, texto: str) -> float:
        fonte = QFont(p.font())
        fonte.setBold(True)
        fonte.setPointSizeF(9)
        p.setFont(fonte)
        p.setPen(QColor(tema.CASTANHO_ESCURO))
        p.drawText(QRectF(caixa.left(), caixa.top(), caixa.width(), 18),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, texto)
        fonte.setBold(False)
        fonte.setPointSizeF(8)
        p.setFont(fonte)
        return caixa.top() + 22

    def _barra_e_legenda(self, p: QPainter, caixa: QRectF, y: float,
                         partes: list[tuple[str, float, QColor]], total: float) -> None:
        x = caixa.left()
        for _nome, valor, cor in partes:
            largura = caixa.width() * valor / total if total else 0
            p.fillRect(QRectF(x, y, max(largura - 1, 0), 20), cor)
            x += largura
        y += 28
        x = caixa.left()
        for nome, valor, cor in partes:
            texto = f"{nome} {valor / total * 100:.0f} %" if total else nome
            largura = p.fontMetrics().horizontalAdvance(texto) + 22
            if x + largura > caixa.right():
                x, y = caixa.left(), y + 15
            if y > caixa.bottom() - 4:
                break
            p.fillRect(QRectF(x, y + 2, 9, 9), cor)
            p.setPen(QColor(tema.CINZA_ESCURO))
            p.drawText(QPointF(x + 12, y + 10), texto)
            x += largura

    def _categorias(self, p: QPainter, caixa: QRectF) -> None:
        y = self._titulo(p, caixa, "Para onde vai o custo")
        partes = [(c.NOME_CATEGORIA[k].split(" (")[0], g["custo"], QColor(c.COR_CATEGORIA[k]))
                  for k, g in self.resumo.por_cat.items() if g["custo"] > 0]
        partes.sort(key=lambda t: -t[1])
        self._barra_e_legenda(p, caixa, y, partes, self.resumo.custo)

    def _origens(self, p: QPainter, caixa: QRectF) -> None:
        y = self._titulo(p, caixa, "Origem dos preços (peso no custo)")
        pesos = c.peso_por_origem(self.linhas)
        partes = [(o, v, QColor(CORES_ORIGEM.get(o, ("#CCCCCC", "#555555"))[1]))
                  for o, v in sorted(pesos.items(), key=lambda t: -t[1])]
        self._barra_e_legenda(p, caixa, y, partes, sum(pesos.values()))
        sem = sum(1 for l in self.linhas if l.sem_preco)
        confirmar = sum(1 for l in self.linhas if l.a_confirmar)
        p.setPen(QColor("#7A231C" if sem else tema.CINZA_ESCURO))
        p.drawText(QPointF(caixa.left(), caixa.bottom() - 4),
                   f"{sem} linha(s) sem preço · {confirmar} a confirmar")

    def _horas(self, p: QPainter, caixa: QRectF) -> None:
        y = self._titulo(p, caixa, "Horas por setor: contadas vs estimadas")
        linhas = [l for l in self.linhas if l.cat in c.CATEGORIAS_HORAS]
        if not linhas:
            return
        maximo = max(max(l.qt, l.estimadas or 0) for l in linhas) or 1
        rotulo = 110
        altura = min(18.0, (caixa.bottom() - y - 18) / max(len(linhas), 1))
        largura = caixa.width() - rotulo - 70
        for l in linhas:
            nome = l.descricao.split(" — ")[0].split(" (")[0]
            p.setPen(QColor(tema.TEXTO_NORMAL))
            p.drawText(QRectF(caixa.left(), y, rotulo - 6, altura),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, nome[:18])
            if l.estimadas:
                p.fillRect(QRectF(caixa.left() + rotulo, y + 2, largura * l.estimadas / maximo,
                                  altura - 4), QColor(tema.CINZA_CASTANHO))
            cor = QColor(tema.CASTANHO_ESCURO) if l.origem != c.ORIGEM_ESTIMADO else QColor("#C49A5A")
            p.fillRect(QRectF(caixa.left() + rotulo, y + altura / 2 - 3, largura * l.qt / maximo, 6), cor)
            fim = caixa.left() + rotulo + largura * max(l.qt, l.estimadas or 0) / maximo + 4
            p.setPen(QColor(tema.CINZA_ESCURO))
            texto = f"{_num(l.qt, 1)}" + (f"/{_num(l.estimadas, 1)}" if l.estimadas else "") + " h"
            p.drawText(QPointF(fim, y + altura / 2 + 4), texto)
            y += altura
        p.fillRect(QRectF(caixa.left(), caixa.bottom() - 10, 9, 9), QColor(tema.CASTANHO_ESCURO))
        p.drawText(QPointF(caixa.left() + 12, caixa.bottom() - 2), "contadas")
        p.fillRect(QRectF(caixa.left() + 80, caixa.bottom() - 10, 9, 9), QColor(tema.CINZA_CASTANHO))
        p.drawText(QPointF(caixa.left() + 92, caixa.bottom() - 2), "estimadas")

    def _mais_caras(self, p: QPainter, caixa: QRectF) -> None:
        y = self._titulo(p, caixa, "As 8 linhas mais caras")
        top = c.mais_caras(self.linhas, 8)
        if not top:
            return
        maximo = top[0].custo or 1
        rotulo = 150
        altura = min(18.0, (caixa.bottom() - y) / len(top))
        largura = caixa.width() - rotulo - 80
        for l in top:
            nome = l.descricao.replace("AGL_MLM_", "").replace("MDF_MR_MLM_", "MDF ")
            nome = p.fontMetrics().elidedText(nome, Qt.TextElideMode.ElideRight, rotulo - 8)
            p.setPen(QColor(tema.TEXTO_NORMAL))
            p.drawText(QRectF(caixa.left(), y, rotulo - 6, altura),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, nome)
            comprimento = largura * l.custo / maximo
            p.fillRect(QRectF(caixa.left() + rotulo, y + 3, comprimento, altura - 6),
                       QColor(c.COR_CATEGORIA.get(l.cat, "#999999")))
            p.setPen(QColor(tema.CINZA_ESCURO))
            p.drawText(QPointF(caixa.left() + rotulo + comprimento + 4, y + altura / 2 + 4),
                       c.eur(l.custo))
            y += altura


# ---------------------------------------------------------------------------
# «Atualizar preços…»: as diferenças entre o preço fixado e o de hoje
# ---------------------------------------------------------------------------

class DiferencasPrecoDialog(QDialog):
    def __init__(self, diferencas: list[c.Diferenca], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Atualizar preços")
        self.diferencas = diferencas
        v = QVBoxLayout(self)
        v.addWidget(QLabel(f"<b>{len(diferencas)} preço(s) fixado(s) que hoje são outros.</b> "
                           "Marque os que quer passar para o preço de hoje."))
        self.tabela = QTableWidget(len(diferencas), 5)
        self.tabela.setHorizontalHeaderLabels(["Aplicar", "Linha", "Fixado", "Hoje", "Origem de hoje"])
        self.tabela.setToolTip("Os preços marcados passam a ser os de hoje nesta obra.")
        for r, d in enumerate(diferencas):
            marca = QTableWidgetItem()
            marca.setFlags(marca.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            marca.setCheckState(Qt.CheckState.Checked)
            self.tabela.setItem(r, 0, marca)
            for col, texto in enumerate((d.descricao, _num(d.fixado, 3), _num(d.hoje, 3), d.origem), 1):
                item = QTableWidgetItem(texto)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.tabela.setItem(r, col, item)
        self.tabela.resizeColumnsToContents()
        self.tabela.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        v.addWidget(self.tabela, 1)
        botoes = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        botoes.button(QDialogButtonBox.StandardButton.Ok).setText("Aplicar os marcados")
        botoes.button(QDialogButtonBox.StandardButton.Ok).setToolTip("Passar os preços marcados para os de hoje.")
        botoes.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        botoes.button(QDialogButtonBox.StandardButton.Cancel).setToolTip("Deixar os preços fixados como estão.")
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        v.addWidget(botoes)
        self.resize(820, 460)

    def escolhidas(self) -> list[c.Diferenca]:
        return [d for r, d in enumerate(self.diferencas)
                if self.tabela.item(r, 0).checkState() == Qt.CheckState.Checked]


# ---------------------------------------------------------------------------
# O separador
# ---------------------------------------------------------------------------

class SeparadorCustoObra(QWidget):
    """O custo da obra a partir da lista. ``dialogo`` = a ListaMaterialIntegradaDialog."""

    COLUNAS = (("incluir", "Incluir"), ("descricao", "Descrição"), ("conta", "Conta / de onde vem"),
               ("estimadas", "Estimadas"), ("qt", "Qt"), ("un", "Un"), ("preco", "Preço"),
               ("origem", "Origem do preço"), ("ref", "Ref"), ("descricao_phc", "Descrição PHC"),
               ("custo", "Custo"))
    EDITAVEIS = {"descricao", "qt", "preco"}

    def __init__(self, dialogo) -> None:
        super().__init__(dialogo)
        self.d = dialogo
        self._fontes: c.Fontes | None = None
        self._consumo: dict[str, c.ConsumoMaterial] = {}
        self._avisos: list[str] = []
        self._medido = (0, 0)
        self._linhas: list[c.LinhaCusto] = []
        self._resumo: c.Resumo | None = None
        self._a_encher = False
        self._worker: _TemposWorker | None = None
        # Aviso «Pretende fixar os preços?» (o Paulo, 21-12-2026): mexeu num campo, ou ficou
        # SEGUNDOS_A_VALIDAR seguidos no separador; um «Não» cala-o até à próxima edição.
        self._mexeu = False
        self._desde: float | None = None
        self._calado = False
        self._montar()

    # ---- montagem ---------------------------------------------------------

    def _botao(self, texto: str, simbolo: str, dica: str, acao) -> QPushButton:
        botao = QPushButton(texto)
        botao.setIcon(icone_simbolo(simbolo))
        botao.setToolTip(dica)
        botao.clicked.connect(lambda _x=False: acao())
        return botao

    def _montar(self) -> None:
        v = QVBoxLayout(self)
        barra = QHBoxLayout()
        self.fixar_btn = self._botao(
            "Fixar preços", "📌", "Guarda nesta obra uma fotografia dos preços de hoje (placas, "
            "orlas, ferragens, lacagens). Daqui em diante só mudam com «Atualizar preços…».",
            self._fixar)
        self.atualizar_btn = self._botao(
            "Atualizar preços…", "↻", "Volta a ler os preços (Matérias-Primas, PHC só leitura, "
            "iMos) e mostra os que mudaram desde que foram fixados, para escolher quais aplicar.",
            self._atualizar_precos)
        self.tempos_btn = self._botao(
            "Consultar tempos Streamlit", "⏱", "Lê no Streamlit (só leitura) as horas registadas e "
            "estimadas por setor e as do Caderno de Encargos (desenho, Cut-Rite).",
            self._consultar_tempos)
        self.cutrite_btn = self._botao(
            "Reler Cut-Rite e fontes", "⟳", "Volta a ler o consumo de placas dos planos do Cut-Rite "
            "(placas inteiras FM e restos X), as Matérias-Primas e o tempo medido.",
            self._reler)
        self.extra_btn = self._botao(
            "Linha extra", "+", "Acrescenta uma linha escrita à mão (transporte, montagem em obra, "
            "subcontratado…). Texto livre.", self._linha_extra)
        self.pdf_btn = self._botao(
            "PDF A3", "🖨", "PDF A3 deitado com o resumo, as margens, o mini painel e todas as linhas.",
            lambda: self._exportar("pdf"))
        self.excel_btn = self._botao(
            "Excel", "▦", "Excel com o resumo e todas as linhas, com fórmulas (custo = Qt × Preço).",
            lambda: self._exportar("excel"))
        for b in (self.fixar_btn, self.atualizar_btn, self.tempos_btn, self.cutrite_btn,
                  self.extra_btn, self.pdf_btn, self.excel_btn):
            barra.addWidget(b)
        barra.addStretch(1)
        self.selo = QLabel()
        self.selo.setToolTip("Quando os preços desta obra foram fixados, e por quem.")
        barra.addWidget(self.selo)
        v.addLayout(barra)

        self.kpis = QHBoxLayout()
        self.cartoes: dict[str, tuple[QLabel, QLabel]] = {}
        for chave, titulo, dica in (
            ("materiais", "CUSTO MATERIAIS", "Placas, orlas, ferragens, perfis, comprados e lacagens."),
            ("horas", "MÃO DE OBRA E EXTRAS", "Horas × €/h das máquinas do Martelo, mais as linhas extra."),
            ("total", "CUSTO TOTAL", "A soma de todas as linhas incluídas (sem margens)."),
            ("sugerido", "PREÇO SUGERIDO", "Custo + margens de cada categoria + coeficiente de segurança."),
            ("orcamento", "PREÇO DO ORÇAMENTO", "O preço do orçamento desta obra e a margem real que dá."),
        ):
            cartao = QFrame()
            cartao.setObjectName("cartao")
            destaque = chave == "sugerido"
            cartao.setStyleSheet(
                f"QFrame#cartao{{border:1px solid {tema.CASTANHO_MEDIO if destaque else tema.CINZA_CASTANHO};"
                f"border-radius:5px;background:{tema.BEGE_AREIA if destaque else '#FFFFFF'};}}")
            cartao.setToolTip(dica)
            cv = QVBoxLayout(cartao)
            cv.setContentsMargins(10, 6, 10, 6)
            cv.setSpacing(1)
            t = QLabel(titulo)
            t.setStyleSheet(f"color:{tema.CINZA_ESCURO};font-size:8pt;letter-spacing:1px;border:none")
            valor = QLabel("—")
            valor.setStyleSheet(f"color:{tema.CASTANHO_ESCURO};font-size:16pt;font-weight:600;border:none")
            sub = QLabel("")
            sub.setWordWrap(True)
            sub.setStyleSheet(f"color:{tema.CINZA_ESCURO};font-size:8pt;border:none")
            for w in (t, valor, sub):
                cv.addWidget(w)
            self.cartoes[chave] = (valor, sub)
            self.kpis.addWidget(cartao, 1)

        topo = QWidget()
        tv = QVBoxLayout(topo)
        tv.setContentsMargins(0, 0, 0, 0)
        tv.addLayout(self.kpis)
        meio = QSplitter(Qt.Orientation.Horizontal)
        caixa_resumo = QWidget()
        rv = QVBoxLayout(caixa_resumo)
        rv.setContentsMargins(0, 0, 0, 0)
        rotulo = QLabel("<b>Resumo por categoria</b> · margem desta obra (só muda aqui)")
        rv.addWidget(rotulo)
        self.tabela_resumo = TabelaRealcada(0, 6)
        self.tabela_resumo.setHorizontalHeaderLabels(["Categoria", "Linhas", "Custo", "Margem %",
                                                      "Com margem", "Peso"])
        self.tabela_resumo.verticalHeader().setVisible(False)
        self.tabela_resumo.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_resumo.setToolTip("Custo por categoria. A margem muda-se só nesta obra; o valor "
                                      "por defeito é o da Análise da Lista Material.")
        self.tabela_resumo.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tabela_resumo.setStyleSheet(tema.ESTILO_LISTAS)
        self.tabela_resumo.setWordWrap(False)
        self.tabela_resumo.setMinimumHeight(13 * 25 + 30)
        rv.addWidget(self.tabela_resumo, 1)
        meio.addWidget(caixa_resumo)
        caixa_painel = QWidget()
        pv = QVBoxLayout(caixa_painel)
        pv.setContentsMargins(0, 0, 0, 0)
        pv.addWidget(QLabel("<b>Mini painel</b> · atualiza ao editar"))
        self.painel = PainelCusto()
        pv.addWidget(self.painel, 1)
        meio.addWidget(caixa_painel)
        meio.setSizes([600, 600])
        tv.addWidget(meio, 1)

        self.arvore = ArvoreRealcada()
        self.arvore.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.arvore.setColumnCount(len(self.COLUNAS))
        self.arvore.setHeaderLabels([t for _c, t in self.COLUNAS])
        self.arvore.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.arvore.setAlternatingRowColors(True)
        self.arvore.setUniformRowHeights(True)
        self.arvore.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.arvore.setStyleSheet(tema.ESTILO_LISTAS)
        self.arvore.setToolTip(
            "Linhas do custo por categoria. Duplo clique na Descrição, na Qt ou no Preço para "
            "mudar só nesta obra (aceita contas: 20+20, (400-20)/3). Azul = mudado à mão; ocre = "
            "preço sugerido a confirmar; rosa = sem preço. Botão direito › Repor o calculado.")
        self.arvore.itemDoubleClicked.connect(self._duplo_clique)
        self.arvore.itemChanged.connect(self._item_mudou)
        self.arvore.customContextMenuRequested.connect(self._menu)

        vertical = QSplitter(Qt.Orientation.Vertical)
        vertical.addWidget(topo)
        vertical.addWidget(self.arvore)
        vertical.setSizes([520, 380])
        v.addWidget(vertical, 1)
        self.supervisor = QLabel("")
        self.supervisor.setWordWrap(True)
        self.supervisor.setStyleSheet(f"background:{tema.BEGE_CLARO};border-top:1px solid "
                                      f"{tema.CINZA_CASTANHO};padding:4px 8px")
        self.supervisor.setToolTip("O estado do custo: linhas sem preço, preços a confirmar, "
                                   "de onde vêm as placas e as horas.")
        v.addWidget(self.supervisor)

    # ---- dados ----------------------------------------------------------------

    @property
    def lista(self) -> dict | None:
        return self.d.lista

    def custo(self) -> dict:
        return self.lista.setdefault("custo", {})

    def _ler_custo(self) -> dict:
        return (self.lista or {}).get("custo", {})

    def mostrar(self) -> None:
        """Chamado quando o separador fica à vista: lê as fontes na 1.ª vez e refaz as contas."""
        if self.lista is None:
            return
        if self._desde is None:
            self._desde = time.monotonic()
        if self._fontes is None:
            self._reler(silencioso=True)
            return
        self.recalcular()

    def _reler(self, silencioso: bool = False) -> None:
        if self.lista is None:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        self._avisos = []
        try:
            cab = {**(self.lista.get("cabecalho") or {}), **(self.d.cabecalho_obra or {})}
            pasta = PASTA_CUTRITE_PADRAO
            try:
                from app.db.session import SessionLocal  # noqa: PLC0415
                from app.services.system_setting_service import SystemSettingService  # noqa: PLC0415

                with SessionLocal() as session:
                    pasta = SystemSettingService(session).obter_valor(
                        "pasta_dados_cut_rite", "") or PASTA_CUTRITE_PADRAO
            except Exception:  # noqa: BLE001
                pass
            try:
                self._consumo, avisos = c.consumo_cutrite(Path(pasta), self.lista.get("obra", self.d.obra),
                                                          cab.get("plano_cutrite", ""))
                self._avisos += avisos
            except OSError as erro:
                self._consumo = {}
                self._avisos.append(f"Pasta do Cut-Rite indisponível ({erro}).")
            materiais = list(dict.fromkeys(
                [g["material"] for g in lmi.resumo_placas(self.lista)] + list(self._consumo)))
            try:
                from app.db.session import SessionLocal  # noqa: PLC0415

                with SessionLocal() as session:
                    # As placas do Woodstore (código FM…) servem para ir buscar ao PHC o
                    # preço das que não estão nas Matérias-Primas (o Paulo, 19-12-2026).
                    self._fontes = c.ler_fontes(session, materiais, cab,
                                                getattr(self.d, "_placas", {}) or {})
                    if self._fontes.phc_placas and isinstance(getattr(self.d, "_phc", None), dict):
                        self.d._phc.update(self._fontes.phc_placas)   # Descrição PHC no ecrã
                    self._medido = self._tempo_medido(session, cab)
            except Exception:  # noqa: BLE001 - sem base abre na mesma, com aviso
                self._fontes = self._fontes or c.Fontes()
                self._avisos.append("Sem ligação à base do Martelo: preços e €/h por ler.")
            self._avisos += self._fontes.avisos
        finally:
            QApplication.restoreOverrideCursor()
        self.recalcular()
        if not silencioso:
            self.d.status_label.setText("Custo da obra: Cut-Rite, Matérias-Primas e tempo medido relidos.")

    def _tempo_medido(self, session, cab: dict) -> tuple[int, int]:
        """Segundos medidos pelo Martelo no iMos (desenho) e na lista (Excel + Integrada)."""
        from app.models.producao import Producao  # noqa: PLC0415
        from app.services.producao_tempo_atividade_service import (  # noqa: PLC0415
            ProducaoTempoAtividadeService,
        )

        if not cab.get("producao_id"):
            self._avisos.append("Obra sem ligação à Produção nesta lista: tempo de desenho por ler "
                                "(abra a lista outra vez a partir da Produção).")
            return 0, 0
        processo = session.get(Producao, int(cab["producao_id"]))
        if processo is None:
            return 0, 0
        tempo = ProducaoTempoAtividadeService(session).tempos_por_obra([processo]).get(processo.id)
        return (tempo.desenho, tempo.excel) if tempo else (0, 0)

    def _calculadas(self) -> list[c.LinhaCusto]:
        """As linhas com os preços de hoje (sem fixados nem edições)."""
        lista, d = self.lista, self.d
        fontes = self._fontes or c.Fontes()
        custo = self._ler_custo()
        prefs = getattr(d, "prefs", {}) or {}
        linhas = c.linhas_placas(lmi.resumo_placas(lista), self._consumo, fontes.precos_placas,
                                 float(prefs.get("desperdicio_placas", c.DESPERDICIO_PADRAO)))
        margem = float(prefs.get("margem_orlas", 8)) / 100
        encomenda = lmi.encomenda_orlas(
            lmi.resumo_orlas(lista, margem=margem), getattr(d, "_refs_orla", {}),
            lista.get("orlas_encomenda", {}), manuais=lista.get("orlas_manuais", []),
            lembradas=prefs.get("refs_orla_escolhidas") or {})
        mp_refs, phc = getattr(d, "_mp_refs", {}), getattr(d, "_phc", {})
        linhas += c.linhas_orlas(encomenda, mp_refs, phc, getattr(d, "_mp_materiais", {}),
                                 fontes.familias_orla)
        ferragens = lmi.ferragens_da_lista(lista)
        precos = {g.get("chave", ""): lmi.preco_ferragem(g, mp_refs, phc) for g in ferragens}
        linhas += c.linhas_ferragens(ferragens, precos)
        linhas += c.linhas_lacagens(lmi.candidatas_lacagem(lista),
                                    (lista.get("lacagem") or {}).get("cor", ""), fontes.lacagens)
        linhas += c.linhas_producao(custo.get("tempos"), c.tarifa_da_maquina(fontes.maquinas))
        linhas += c.linhas_preparacao(custo.get("tempos"), self._medido[0], self._medido[1],
                                      fontes.preco_desenho, fontes.maquina_desenho)
        linhas += c.linhas_extras(custo)
        return linhas

    def recalcular(self) -> None:
        if self.lista is None:
            return
        custo = self._ler_custo()
        self._linhas = c.aplicar(self._calculadas(), copy.deepcopy(custo))
        self._resumo = c.resumir(self._linhas, custo)
        self._encher_kpis()
        self._encher_resumo()
        self.painel.mostrar(self._resumo, self._linhas)
        self._encher_arvore()
        self._encher_supervisor()
        so_ver = bool(getattr(self.d, "so_ver", False))
        for b in (self.fixar_btn, self.atualizar_btn, self.tempos_btn, self.extra_btn):
            b.setEnabled(not so_ver)

    # ---- desenho -------------------------------------------------------------

    def _encher_kpis(self) -> None:
        r = self._resumo
        self.cartoes["materiais"][0].setText(c.eur(r.materiais))
        self.cartoes["materiais"][1].setText("placas, orlas, ferragens, perfis, comprados, lacagens")
        self.cartoes["horas"][0].setText(c.eur(r.horas_custo))
        self.cartoes["horas"][1].setText(f"{_num(r.horas, 1)} h × €/h das máquinas V3 + extras")
        self.cartoes["total"][0].setText(c.eur(r.custo))
        avisos = []
        if r.sem_preco:
            avisos.append(f"<span style='color:#7A231C'>{r.sem_preco} sem preço</span>")
        if r.a_confirmar:
            avisos.append(f"<span style='color:#6D4B16'>{r.a_confirmar} a confirmar</span>")
        self.cartoes["total"][1].setText(" · ".join(avisos) or "todas as linhas com preço")
        self.cartoes["sugerido"][0].setText(c.eur(r.sugerido))
        self.cartoes["sugerido"][1].setText(f"custo + margens + coeficiente {r.coeficiente:g} %")
        orc = (self._fontes.orcamento if self._fontes else {}) or {}
        valor, sub = self.cartoes["orcamento"]
        preco = float(orc.get("preco") or 0)
        if preco > 0:
            valor.setText(c.eur(preco))
            margem = c.margem_real(preco, r.custo)
            cor = "#315C35" if margem >= 20 else ("#7A231C" if margem < 10 else tema.CASTANHO_ESCURO)
            valor.setStyleSheet(f"color:{cor};font-size:16pt;font-weight:600;border:none")
            diferenca = preco - r.sugerido
            texto = (f"Orç. {orc.get('numero', '')} v{orc.get('versao', '')} · margem real "
                     f"{_num(margem, 1)} % · {'acima' if diferenca >= 0 else 'abaixo'} do sugerido "
                     f"em {c.eur(abs(diferenca))}")
            if orc.get("partilhado_com"):
                texto = ("<span style='color:#6D4B16'>⚠ Orçamento partilhado com "
                         f"{', '.join(orc['partilhado_com'])}: o preço é de todas juntas.</span><br>"
                         + texto)
                valor.setStyleSheet(f"color:{tema.TEXTO_AVISO};font-size:16pt;font-weight:600;border:none")
            sub.setText(texto)
        else:
            valor.setText("sem orçamento")
            valor.setStyleSheet(f"color:{tema.CINZA_ESCURO};font-size:13pt;font-weight:600;border:none")
            sub.setText("Obra sem preço de orçamento: o preço sugerido serve de referência.")

    def _encher_resumo(self) -> None:
        r = self._resumo
        cats = [k for k, *_ in c.CATEGORIAS]
        self.tabela_resumo.setRowCount(0)          # tira as caixas das margens antigas
        self.tabela_resumo.setRowCount(len(cats) + 3)
        negrito = QFont()
        negrito.setBold(True)

        def celula(linha, coluna, texto, alinhar=True, fonte=None, fundo=None):
            item = QTableWidgetItem(texto)
            if alinhar:
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            if fonte is not None:
                item.setFont(fonte)
            if fundo is not None:
                item.setBackground(QBrush(QColor(fundo)))
            self.tabela_resumo.setItem(linha, coluna, item)
            return item

        for i, k in enumerate(cats):
            g = r.por_cat[k]
            nome = c.NOME_CATEGORIA[k]
            item = celula(i, 0, nome, alinhar=False)
            item.setForeground(QBrush(QColor(c.COR_CATEGORIA[k])))
            item.setFont(negrito)
            avisos = []
            if g["sem_preco"]:
                avisos.append(f"{g['sem_preco']} sem preço")
            if g["a_confirmar"]:
                avisos.append(f"{g['a_confirmar']} a confirmar")
            if avisos:
                item.setText(f"{nome}   ⚠ {' · '.join(avisos)}")
                item.setToolTip("Veja as linhas desta categoria em baixo (rosa = sem preço, ocre = "
                                "sugerido a confirmar).")
            celula(i, 1, str(g["linhas"]))
            celula(i, 2, c.eur(g["custo"]))
            spin = SpinDuploSemScroll()
            spin.setRange(0, 300)
            spin.setDecimals(1)
            spin.setSuffix(" %")
            spin.setValue(g["margem"])
            spin.setEnabled(not getattr(self.d, "so_ver", False))
            spin.setToolTip(f"Margem de {nome} só nesta obra (por defeito "
                            f"{c.MARGENS_PADRAO.get(k, 0):g} %, a da Análise).")
            spin.editingFinished.connect(lambda k=k, s=spin: self._mudar_margem(k, s.value()))
            self.tabela_resumo.setCellWidget(i, 3, spin)
            celula(i, 4, c.eur(g["com_margem"]))
            celula(i, 5, f"{_num(g['custo'] / r.custo * 100 if r.custo else 0, 1)} %")
        n = len(cats)
        fundo = tema.BEGE_AREIA
        celula(n, 0, "Total", alinhar=False, fonte=negrito, fundo=fundo)
        celula(n, 1, str(len(self._linhas)), fonte=negrito, fundo=fundo)
        celula(n, 2, c.eur(r.custo), fonte=negrito, fundo=fundo)
        celula(n, 3, f"{_num((r.com_margens / r.custo - 1) * 100 if r.custo else 0, 1)} %",
               fonte=negrito, fundo=fundo)
        celula(n, 4, c.eur(r.com_margens), fonte=negrito, fundo=fundo)
        celula(n, 5, "100 %", fonte=negrito, fundo=fundo)
        self.tabela_resumo.removeCellWidget(n, 3)
        celula(n + 1, 0, "Coeficiente de segurança (sobre o total com margens)", alinhar=False)
        for col in (1, 2, 5):
            celula(n + 1, col, "")
        spin = SpinDuploSemScroll()
        spin.setRange(0, 100)
        spin.setDecimals(1)
        spin.setSuffix(" %")
        spin.setValue(r.coeficiente)
        spin.setEnabled(not getattr(self.d, "so_ver", False))
        spin.setToolTip("Percentagem para imprevistos, sobre o total já com as margens (por defeito "
                        f"{c.COEFICIENTE_PADRAO:g} %).")
        spin.editingFinished.connect(lambda s=spin: self._mudar_coeficiente(s.value()))
        self.tabela_resumo.setCellWidget(n + 1, 3, spin)
        celula(n + 1, 4, c.eur(r.valor_coeficiente))
        grande = QFont()
        grande.setBold(True)
        grande.setPointSizeF(grande.pointSizeF() + 1.5)
        celula(n + 2, 0, "PREÇO SUGERIDO (custo + margens + coeficiente)", alinhar=False,
               fonte=grande, fundo="#E7D6B8")
        for col in (1, 2, 3, 5):
            celula(n + 2, col, "", fundo="#E7D6B8")
        self.tabela_resumo.removeCellWidget(n + 2, 3)
        celula(n + 2, 4, c.eur(r.sugerido), fonte=grande, fundo="#E7D6B8")
        self.tabela_resumo.resizeColumnsToContents()
        self.tabela_resumo.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tabela_resumo.setColumnWidth(3, 105)
        for linha in range(self.tabela_resumo.rowCount()):
            self.tabela_resumo.setRowHeight(linha, 25)

    def _encher_arvore(self) -> None:
        indice = {k: i for i, (k, _t) in enumerate(self.COLUNAS)}
        abertas = {self.arvore.topLevelItem(i).data(0, Qt.ItemDataRole.UserRole)
                   for i in range(self.arvore.topLevelItemCount())
                   if self.arvore.topLevelItem(i).isExpanded()}
        primeira_vez = self.arvore.topLevelItemCount() == 0
        barra = self.arvore.verticalScrollBar().value()
        self._a_encher = True
        self.arvore.clear()
        negrito = QFont()
        negrito.setBold(True)
        so_ver = bool(getattr(self.d, "so_ver", False))
        for k, nome, _m, cor in c.CATEGORIAS:
            linhas = [l for l in self._linhas if l.cat == k]
            g = self._resumo.por_cat[k]
            pai = QTreeWidgetItem()
            pai.setData(0, Qt.ItemDataRole.UserRole, k)
            texto = f"{nome}  ({len(linhas)})"
            if g["sem_preco"]:
                texto += f"   ⚠ {g['sem_preco']} sem preço"
            if g["a_confirmar"]:
                texto += f"   ● {g['a_confirmar']} a confirmar"
            pai.setText(indice["descricao"], texto)
            pai.setText(indice["preco"], f"+{g['margem']:g} %")
            pai.setText(indice["origem"], f"com margem {c.eur(g['com_margem'])}")
            pai.setText(indice["custo"], c.eur(g["custo"]))
            for col in range(len(self.COLUNAS)):
                pai.setBackground(col, QBrush(COR_CATEGORIA))
                pai.setFont(col, negrito)
            pai.setForeground(indice["descricao"], QBrush(QColor(cor)))
            pai.setTextAlignment(indice["custo"], Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            pai.setTextAlignment(indice["preco"], Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            pai.setFlags(pai.flags() & ~Qt.ItemFlag.ItemIsEditable & ~Qt.ItemFlag.ItemIsUserCheckable)
            for l in linhas:
                filho = QTreeWidgetItem()
                filho.setData(0, Qt.ItemDataRole.UserRole, l.chave)
                casas_qt = 0 if l.un.upper() in ("UN", "UND", "PAR", "%", "VB") else 2
                valores = {
                    "incluir": "", "descricao": l.descricao, "conta": l.conta,
                    "estimadas": _num(l.estimadas, 1) if l.estimadas else "",
                    "qt": _num(l.qt, casas_qt), "un": l.un,
                    "preco": _euros(l.preco) if l.preco else "—",
                    "origem": l.origem + (f" · fixado {l.fixado}" if l.fixado and "preco" not in l.editadas else ""),
                    "ref": l.ref, "descricao_phc": self._descricao_phc(l.ref),
                    "custo": c.eur(l.custo),
                }
                for col, (campo, _t) in enumerate(self.COLUNAS):
                    filho.setText(col, valores[campo])
                    if campo in ("qt", "preco", "custo", "estimadas"):
                        filho.setTextAlignment(col, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                filho.setFlags((filho.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEditable)
                               if not so_ver else filho.flags() & ~Qt.ItemFlag.ItemIsUserCheckable)
                filho.setCheckState(0, Qt.CheckState.Checked if l.incluir else Qt.CheckState.Unchecked)
                filho.setToolTip(indice["conta"], l.conta)
                if valores["descricao_phc"]:
                    filho.setToolTip(indice["descricao_phc"], valores["descricao_phc"]
                                     + " (Descrição no PHC: só para ver, não se muda aqui.)")
                    filho.setForeground(indice["descricao_phc"], QBrush(QColor(tema.CINZA_ESCURO)))
                fundo, texto_cor = CORES_ORIGEM.get(l.origem, ("#FFFFFF", "#000000"))
                filho.setBackground(indice["origem"], QBrush(QColor(fundo)))
                filho.setForeground(indice["origem"], QBrush(QColor(texto_cor)))
                if l.sem_preco:
                    filho.setBackground(indice["preco"], QBrush(COR_SEM_PRECO))
                elif l.a_confirmar:
                    filho.setBackground(indice["preco"], QBrush(COR_CONFIRMAR))
                if l.aviso:
                    filho.setToolTip(indice["preco"], l.aviso)
                    filho.setToolTip(indice["origem"], l.aviso)
                if l.origem == c.ORIGEM_ESTIMADO:
                    filho.setBackground(indice["qt"], QBrush(COR_CONFIRMAR))
                for campo, antes in l.editadas.items():
                    if campo in indice:
                        filho.setBackground(indice[campo], QBrush(COR_EDITADA))
                        antes_txt = _num(antes, 3) if isinstance(antes, float) else str(antes)
                        filho.setToolTip(indice[campo], f"Mudado à mão nesta obra. Calculado: «{antes_txt}». "
                                                        "Botão direito › Repor o calculado.")
                if "_preco_hoje" in l.editadas and "preco" not in l.editadas:
                    filho.setToolTip(indice["preco"], f"Preço fixado a {l.fixado}. Hoje: "
                                                      f"{_num(l.editadas['_preco_hoje'], 3)} "
                                                      "(«Atualizar preços…» para mudar).")
                if not l.incluir:
                    fonte = QFont()
                    fonte.setStrikeOut(True)
                    for col in range(1, len(self.COLUNAS)):
                        filho.setFont(col, fonte)
                        filho.setForeground(col, QBrush(QColor("#A59C90")))
                pai.addChild(filho)
            self.arvore.addTopLevelItem(pai)
            pai.setFirstColumnSpanned(False)
            pai.setExpanded(k in abertas if not primeira_vez else k == "placas")
        for col in range(len(self.COLUNAS)):
            self.arvore.resizeColumnToContents(col)
        self.arvore.setColumnWidth(indice["descricao"], min(self.arvore.columnWidth(indice["descricao"]), 380))
        self.arvore.setColumnWidth(indice["conta"], min(self.arvore.columnWidth(indice["conta"]), 330))
        self.arvore.setColumnWidth(indice["origem"], min(self.arvore.columnWidth(indice["origem"]), 230))
        self.arvore.setColumnWidth(indice["descricao_phc"], 280)
        self.arvore.setColumnWidth(indice["ref"], min(self.arvore.columnWidth(indice["ref"]), 200))
        self.arvore.verticalScrollBar().setValue(barra)
        self._a_encher = False

    def _descricao_phc(self, ref: str) -> str:
        """A descrição do artigo no PHC (ou nas Matérias-Primas) da Ref: só para ver."""
        ref = str(ref or "").strip()
        if not ref or " — " in ref or not hasattr(self.d, "_descricao_ref"):
            return ""
        try:
            return str(self.d._descricao_ref(ref) or "")
        except Exception:  # noqa: BLE001
            return ""

    def _encher_supervisor(self) -> None:
        r = self._resumo
        placas = [l for l in self._linhas if l.cat == "placas"]
        do_cutrite = sum(1 for l in placas if l.conta.startswith("Cut-Rite"))
        tempos = self._ler_custo().get("tempos")
        partes = [f"<b>Custo:</b> {c.eur(r.custo)} · <b>sugerido:</b> {c.eur(r.sugerido)}"]
        if r.sem_preco:
            partes.append(f"<span style='color:#7A231C'>{r.sem_preco} sem preço (contam 0 €)</span>")
        if r.a_confirmar:
            partes.append(f"<span style='color:#6D4B16'>{r.a_confirmar} preço(s) sugerido(s) a confirmar</span>")
        partes.append(f"Placas: {do_cutrite} de {len(placas)} materiais pelo Cut-Rite"
                      + ("" if do_cutrite == len(placas) else ", os outros por m² + desperdício"))
        partes.append(f"Tempos Streamlit lidos a {tempos.get('queried_at', '')[:16].replace('T', ' ')}"
                      if tempos else "Tempos do Streamlit por consultar")
        partes += self._avisos[:3]
        self.supervisor.setText(" · ".join(partes))
        fixados = self._ler_custo().get("precos_fixados")
        self.selo.setText(f"📌 Preços fixados a {fixados['quando']} por {fixados.get('quem', '')}"
                          if fixados else "Preços de hoje (ainda não fixados)")

    # ---- edição ------------------------------------------------------------------

    def _marcar_alterada(self) -> None:
        self._mexeu = True
        self._calado = False
        self.d._marcar_alterada()

    def deve_perguntar_fixar(self) -> bool:
        """Preços por fixar e o utilizador mexeu aqui ou ficou a validar o que está proposto."""
        if not self._pode_editar() or self._calado or self._ler_custo().get("precos_fixados"):
            return False
        return self._mexeu or (self._desde is not None
                               and time.monotonic() - self._desde >= SEGUNDOS_A_VALIDAR)

    def perguntar_fixar(self, ao_fechar: bool = False) -> bool:
        """«Pretende fixar os preços?». False = Cancelar (fica onde está). Ao fechar, o «Sim»
        fixa e grava logo a lista (o Paulo, 21-12-2026)."""
        resposta = QMessageBox.question(
            self.d, "Custo da obra",
            "Os preços do Custo da obra ainda não estão fixados.\n\n"
            "Se não os fixar, da próxima vez que abrir a lista os preços podem ser outros "
            "(passam a ser os de hoje).\n\nPretende fixar os preços?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            | QMessageBox.StandardButton.Cancel,
        )
        if resposta == QMessageBox.StandardButton.Cancel:
            return False
        if resposta == QMessageBox.StandardButton.Yes:
            self._fixar()
            if ao_fechar:
                self.d._gravar()
        else:
            self._calado = True
        self._mexeu = False
        return True

    def saiu(self) -> None:
        """O separador deixou de estar à vista: o tempo «a validar» volta a contar do zero."""
        self._desde = None

    def _linha(self, chave: str) -> c.LinhaCusto | None:
        return next((l for l in self._linhas if l.chave == chave), None)

    def _pode_editar(self) -> bool:
        return self.lista is not None and not getattr(self.d, "so_ver", False)

    def _duplo_clique(self, item: QTreeWidgetItem, coluna: int) -> None:
        campo = self.COLUNAS[coluna][0]
        if item.parent() is None or campo not in self.EDITAVEIS or not self._pode_editar():
            return
        self.arvore.editItem(item, coluna)

    def _item_mudou(self, item: QTreeWidgetItem, coluna: int) -> None:
        if self._a_encher or item.parent() is None or not self._pode_editar():
            return
        linha = self._linha(item.data(0, Qt.ItemDataRole.UserRole))
        if linha is None:
            return
        campo = self.COLUNAS[coluna][0]
        if campo == "incluir":
            valor = item.checkState(0) == Qt.CheckState.Checked
            if valor == linha.incluir:
                return
        elif campo == "descricao":
            valor = item.text(coluna).strip()
            if not valor or valor == linha.descricao:
                QTimer.singleShot(0, self.recalcular)
                return
        elif campo in ("qt", "preco"):
            valor = ler_numero(item.text(coluna))
            if valor is None or valor < 0:
                self.d.status_label.setText(f"«{item.text(coluna)}» não é um número: ficou como estava.")
                QTimer.singleShot(0, self.recalcular)
                return
        else:
            return
        c.editar(self.custo(), linha, campo, valor)
        self._marcar_alterada()
        self.d.status_label.setText(f"Custo da obra: «{linha.descricao}» mudado só nesta obra.")
        QTimer.singleShot(0, self.recalcular)

    def _mudar_margem(self, cat: str, valor: float) -> None:
        if not self._pode_editar():
            return
        margens = self.custo().setdefault("margens", {})
        if abs(margens.get(cat, c.MARGENS_PADRAO.get(cat, 0)) - valor) < 1e-9:
            return
        margens[cat] = valor
        self._marcar_alterada()
        QTimer.singleShot(0, self.recalcular)

    def _mudar_coeficiente(self, valor: float) -> None:
        if not self._pode_editar() or abs(c.coeficiente(self._ler_custo()) - valor) < 1e-9:
            return
        self.custo()["coeficiente"] = valor
        self._marcar_alterada()
        QTimer.singleShot(0, self.recalcular)

    def _menu(self, posicao) -> None:
        item = self.arvore.itemAt(posicao)
        if item is None or item.parent() is None or not self._pode_editar():
            return
        linha = self._linha(item.data(0, Qt.ItemDataRole.UserRole))
        if linha is None:
            return
        menu = QMenu(self)
        menu.setToolTipsVisible(True)
        if linha.manual:
            acao = menu.addAction(icone_simbolo("✕"), "Remover esta linha extra")
            acao.setToolTip("Tira a linha escrita à mão do custo desta obra.")
            acao.triggered.connect(lambda: self._remover_extra(linha))
        else:
            acao = menu.addAction(icone_simbolo("↺"), "Repor o calculado nesta linha")
            acao.setToolTip("Volta à descrição, quantidade e preço calculados (tira o que se mudou à mão).")
            acao.setEnabled(bool(set(linha.editadas) - {"_preco_hoje"}))
            acao.triggered.connect(lambda: self._repor(linha))
        menu.exec(self.arvore.viewport().mapToGlobal(posicao))

    def _repor(self, linha: c.LinhaCusto) -> None:
        c.repor(self.custo(), linha.chave)
        self._marcar_alterada()
        self.recalcular()

    def _remover_extra(self, linha: c.LinhaCusto) -> None:
        extras = self.custo().get("extras", [])
        self.custo()["extras"] = [e for e in extras if e["chave"] != linha.chave]
        self._marcar_alterada()
        self.recalcular()

    def _linha_extra(self) -> None:
        if not self._pode_editar():
            return
        c.nova_extra(self.custo(), lmi.utilizador_atual(), "Linha nova (escreva a descrição)")
        self._marcar_alterada()
        self.recalcular()
        for i in range(self.arvore.topLevelItemCount()):
            pai = self.arvore.topLevelItem(i)
            if pai.data(0, Qt.ItemDataRole.UserRole) == "extras" and pai.childCount():
                pai.setExpanded(True)
                ultimo = pai.child(pai.childCount() - 1)
                self.arvore.setCurrentItem(ultimo)
                self.arvore.editItem(ultimo, 1)
        self.d.status_label.setText("Linha extra acrescentada: escreva a descrição, a Qt e o preço.")

    # ---- preços e tempos -------------------------------------------------------------

    def _fixar(self) -> None:
        if not self._pode_editar():
            return
        n = c.fixar_precos(self.custo(), self._calculadas(), lmi.utilizador_atual())
        self._marcar_alterada()
        self.recalcular()
        self.d.status_label.setText(f"Custo da obra: {n} preços fixados. Grave a lista para os guardar.")

    def _atualizar_precos(self) -> None:
        if not self._pode_editar():
            return
        self._reler(silencioso=True)
        if not self._ler_custo().get("precos_fixados"):
            QMessageBox.information(self, "Atualizar preços",
                                    "Os preços desta obra ainda não foram fixados: são sempre os de hoje.")
            return
        diferencas = c.diferencas_de_preco(self._calculadas(), self._ler_custo())
        if not diferencas:
            QMessageBox.information(self, "Atualizar preços", "Os preços fixados são iguais aos de hoje.")
            return
        janela = DiferencasPrecoDialog(diferencas, self)
        if janela.exec() != QDialog.DialogCode.Accepted:
            return
        n = c.aplicar_precos_de_hoje(self.custo(), janela.escolhidas())
        self._marcar_alterada()
        self.recalcular()
        self.d.status_label.setText(f"Custo da obra: {n} preço(s) passaram para os de hoje.")

    def rever_obra_arquivada(self) -> dict:
        """Obra arquivada (produzida e entregue): relê os preços (PHC, WoodStore e
        Matérias-Primas), pede os tempos ao Streamlit e conta o que mudou (o Paulo, 05-12-2026).

        Devolve ``{"diferencas", "sem_preco", "tempos", "custo", "orcamento"}``.
        """
        if self._fontes is None:
            self._reler(silencioso=True)
        else:
            self.recalcular()
        custo = self._ler_custo()
        diferencas = (c.diferencas_de_preco(self._calculadas(), custo)
                      if custo.get("precos_fixados") else [])
        orc = (self._fontes.orcamento if self._fontes else {}) or {}
        return {
            "diferencas": diferencas,
            "sem_preco": [l for l in self._linhas if l.sem_preco],
            "tempos": self._consultar_tempos(avisar=False),
            "custo": self._resumo.custo if self._resumo else 0.0,
            "orcamento": float(orc.get("preco") or 0),
            "fixados": bool(custo.get("precos_fixados")),
        }

    def _consultar_tempos(self, avisar: bool = True) -> bool:
        """Pede os tempos ao Streamlit numa thread. False = não foi possível pedir."""
        if not self._pode_editar() or (self._worker and self._worker.isRunning()):
            return False
        obra = str(self.lista.get("obra") or self.d.obra)
        cab = {**(self.lista.get("cabecalho") or {}), **(self.d.cabecalho_obra or {})}
        partes = c._PLANO.match(str(cab.get("plano_cutrite") or ""))
        if partes:
            ordem, versao, _p, ano, _cl = partes.groups()
        else:
            partes = c._OBRA.match(obra)
            if not partes:
                if avisar:
                    QMessageBox.warning(self, "Tempos", f"Não sei ler o nº da obra em «{obra}».")
                return False
            ordem, versao, ano, _cl = partes.groups()
        try:
            from app.db.session import SessionLocal  # noqa: PLC0415
            from app.services import streamlit_sql_service as streamlit  # noqa: PLC0415

            with SessionLocal() as session:
                ligacao = streamlit.build_connection_string(streamlit.load_streamlit_config(session))
        except Exception:  # noqa: BLE001
            if avisar:
                QMessageBox.warning(self, "Tempos", "Sem a configuração da ligação ao Streamlit.")
            return False
        self._worker = _TemposWorker(ligacao, 2000 + int(ano), ordem, versao, self)
        self._worker.pronto.connect(self._tempos_lidos)
        self._worker.falhou.connect(lambda texto: self.d.status_label.setText(texto))
        self._worker.finished.connect(lambda: self.tempos_btn.setEnabled(True))
        self.tempos_btn.setEnabled(False)
        self.d.status_label.setText("A consultar os tempos no Streamlit…")
        self._worker.start()
        return True

    def _tempos_lidos(self, dados: dict) -> None:
        guardar = {k: dados.get(k) for k in ("year", "order", "model", "queried_at", "versions",
                                              "sectors", "lines", "warnings")}
        guardar["lines"] = [{k: v for k, v in l.items() if isinstance(v, (str, int, float, type(None)))}
                            for l in guardar.get("lines") or []]
        self.custo()["tempos"] = guardar
        self._marcar_alterada()
        self.recalcular()
        registadas = sum(c._f(s.get("hours")) for s in dados.get("sectors", [])
                         if s.get("sector") in dict(c.SETORES))
        self.d.status_label.setText(f"Tempos do Streamlit lidos: {_num(registadas, 1)} h registadas na "
                                    "fábrica. Grave a lista para os guardar.")

    # ---- exportar ---------------------------------------------------------------------

    def _exportar(self, tipo: str) -> None:
        if self.lista is None or self._resumo is None:
            return
        from app.services import lista_material_custo_export as exportar  # noqa: PLC0415

        # Na subpasta da lista, não na pasta principal: o «Imprimir» da Produção traz todos
        # os PDF de lá já marcados, e os custos e margens iam para a fábrica.
        pasta = self.d.caminho.parent
        obra = str(self.lista.get("obra") or self.d.obra)
        orc = (self._fontes.orcamento if self._fontes else {}) or {}
        try:
            if tipo == "pdf":
                destino = exportar.pdf_custo(pasta / f"Custo_Obra_{obra}.pdf", self.lista, self._linhas,
                                             self._resumo, orc)
            else:
                destino = exportar.excel_custo(pasta / f"Custo_Obra_{obra}.xlsx", self.lista, self._linhas,
                                               self._ler_custo(), orc)
        except (OSError, PermissionError) as erro:
            QMessageBox.warning(self, "Exportar", f"Não foi possível gravar:\n{erro}\n\n"
                                "Se o ficheiro estiver aberto, feche-o e tente outra vez.")
            return
        self.d.status_label.setText(f"Custo da obra gravado em {destino}.")
        from PySide6.QtCore import QUrl  # noqa: PLC0415
        from PySide6.QtGui import QDesktopServices  # noqa: PLC0415

        QDesktopServices.openUrl(QUrl.fromLocalFile(str(destino)))


__all__ = ["SeparadorCustoObra", "PainelCusto", "ler_numero"]
