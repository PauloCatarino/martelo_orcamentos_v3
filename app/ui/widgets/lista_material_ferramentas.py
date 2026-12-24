"""Lista Material Integrada — ferramentas da 8.ª ronda (o Paulo, 30-11-2026):

- **Corretor de rasgos de gaveta** (era o ``frmCorrigirRasgo`` do Excel): uma correção de
  cada vez, com as notas atuais e as novas e o fundo da gaveta que deu o valor.
- **Agrupar duplicados (gaveteiro)** (era o ``frmAgruparGaveteiro``): escolher as descrições
  a agrupar, com o nº de linhas e de duplicados de cada uma.
- **Pré-visualizar o PDF por artigo**, maior, com as colunas do separador e as quebras de
  página por artigo **e por linha**: na lista das linhas, a linha azul marca onde começa cada
  página (tracejada = automática; cheia = escolhida) e arrasta-se como no Excel.

Só Qt; as regras estão em :mod:`app.services.lista_material_integrada_service`.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QDialog, QDialogButtonBox, QGridLayout, QHBoxLayout,
    QHeaderView, QLabel, QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton, QScrollArea,
    QSplitter, QStyledItemDelegate, QTableWidget, QTableWidgetItem, QTabWidget, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QWidget,
)

from app.services import lista_material_integrada_service as lmi
from app.ui.widgets.combo_sem_scroll import ComboSemScroll


def _estilo_listas(widget) -> None:
    try:
        from app.ui import tema  # noqa: PLC0415

        widget.setStyleSheet(tema.ESTILO_LISTAS)
    except Exception:  # pragma: no cover - sem tema
        pass


# ---------------------------------------------------------------------------
# Corretor de rasgos de gaveta
# ---------------------------------------------------------------------------

class RasgosDialog(QDialog):
    """Uma correção de cada vez, como o formulário do Excel: Aplicar, Ignorar, Aplicar a esta
    Posição, Aplicar as restantes, Ignorar as restantes. ``aplicar(correcao)`` escreve as
    notas novas na lista."""

    def __init__(self, itens: list, aplicar: Callable, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Corretor de rasgos de gaveta")
        self.resize(820, 470)
        self.itens = list(itens)
        self._aplicar = aplicar
        self.aplicadas = 0
        self.ignoradas = 0
        self.ignoradas_ids: list[int] = []
        self.indice = 0
        layout = QVBoxLayout(self)
        topo = QHBoxLayout()
        self.anterior = QPushButton("◀")
        self.anterior.setToolTip("Correção anterior.")
        self.seguinte = QPushButton("▶")
        self.seguinte.setToolTip("Correção seguinte.")
        self.contador = QLabel()
        for w in (self.contador, self.anterior, self.seguinte):
            topo.addWidget(w)
        self.anterior.clicked.connect(lambda: self._ir(-1))
        self.seguinte.clicked.connect(lambda: self._ir(1))
        topo.addStretch(1)
        layout.addLayout(topo)
        self.info = QLabel()
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        grelha = QGridLayout()
        grelha.addWidget(QLabel("<b>Notas atuais</b>"), 0, 0)
        grelha.addWidget(QLabel("<b>Notas novas</b>"), 0, 1)
        self.atual = QPlainTextEdit()
        self.atual.setReadOnly(True)
        self.atual.setToolTip("As notas como estão na lista.")
        self.nova = QPlainTextEdit()
        self.nova.setReadOnly(True)
        self.nova.setToolTip("As notas depois de corrigir o rasgo.")
        grelha.addWidget(self.atual, 1, 0)
        grelha.addWidget(self.nova, 1, 1)
        layout.addLayout(grelha, 1)
        self.fundo = QLabel()
        self.fundo.setWordWrap(True)
        self.fundo.setStyleSheet("background:#FFFFFF; border:1px solid #D5D8DC; padding:6px;")
        layout.addWidget(self.fundo)
        botoes = QHBoxLayout()
        for texto, dica, funcao, cor in (
            ("Aplicar", "Escrever as notas novas nesta peça.", lambda: self._decidir(True), "#198754"),
            ("Ignorar", "Deixar esta peça como está.", lambda: self._decidir(False), "#6C757D"),
            ("Aplicar a esta Posição", "Corrigir todas as peças desta Posição (RP).",
             self._aplicar_posicao, "#0D6EFD"),
            ("Aplicar as restantes", "Corrigir esta e todas as que faltam.",
             lambda: self._restantes(True), "#0D6EFD"),
            ("Ignorar as restantes", "Fechar sem corrigir as que faltam.",
             lambda: self._restantes(False), "#343A40"),
        ):
            b = QPushButton(texto)
            b.setToolTip(dica)
            b.setStyleSheet(f"QPushButton{{background:{cor}; color:white; font-weight:bold;"
                            "padding:6px 10px;}")
            b.clicked.connect(funcao)
            botoes.addWidget(b)
        botoes.addStretch(1)
        fechar = QPushButton("Fechar")
        fechar.setToolTip("Fechar (as correções já aplicadas ficam).")
        fechar.clicked.connect(self.accept)
        botoes.addWidget(fechar)
        layout.addLayout(botoes)
        self.status_label = QLabel("Regra: Rasgo = espessura do fundo da gaveta + folga "
                                   "(Preferências › Rasgos). Ctrl+Z na lista desfaz.")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        self._mostrar()

    def _mostrar(self) -> None:
        if not self.itens:
            self.accept()
            return
        self.indice = max(0, min(self.indice, len(self.itens) - 1))
        r = self.itens[self.indice]
        self.contador.setText(f"<b>{self.indice + 1} / {len(self.itens)}</b>")
        self.anterior.setEnabled(self.indice > 0)
        self.seguinte.setEnabled(self.indice < len(self.itens) - 1)
        self.info.setText(f"ID <b>{r.id_linha}</b> · Posição (RP): <b>{r.rp or '—'}</b> · "
                          f"{r.descricao}")
        self.atual.setPlainText(r.notas)
        self.nova.setPlainText(r.notas_nova)
        if r.fundo_id:
            self.fundo.setText(f"<b>Fundo da gaveta</b> (mesma Posição): ID {r.fundo_id} · "
                               f"{r.fundo_material} · espessura {r.fundo_esp} mm → "
                               f"<b>Rasgo {r.rasgo} mm</b>")
        else:
            self.fundo.setText(f"<b>Sem fundo na mesma Posição</b> — {r.origem}: espessura "
                               f"{r.fundo_esp} mm → <b>Rasgo {r.rasgo} mm</b>")

    def _ir(self, passo: int) -> None:
        self.indice += passo
        self._mostrar()

    def _decidir(self, aplicar: bool) -> None:
        if not self.itens:
            return
        r = self.itens.pop(self.indice)
        if aplicar:
            self._aplicar(r)
            self.aplicadas += 1
        else:
            self.ignoradas += 1
            self.ignoradas_ids.append(r.id_linha)
        self._mostrar()

    def _aplicar_posicao(self) -> None:
        if not self.itens:
            return
        rp = self.itens[self.indice].rp
        for r in [x for x in self.itens if x.rp == rp]:
            self._aplicar(r)
            self.aplicadas += 1
            self.itens.remove(r)
        self._mostrar()

    def _restantes(self, aplicar: bool) -> None:
        for r in list(self.itens):
            if aplicar:
                self._aplicar(r)
                self.aplicadas += 1
            else:
                self.ignoradas += 1
                self.ignoradas_ids.append(r.id_linha)
        self.itens = []
        self.accept()


# ---------------------------------------------------------------------------
# Agrupar duplicados (gaveteiro)
# ---------------------------------------------------------------------------

class SutadosDialog(QDialog):
    """Peças com orla numa aresta cortada em ângulo (o Paulo, 24-12-2026), agrupadas por artigo
    e definição. Aceitar = ignorar as marcadas e seguir; rejeitar = vai alterar no CAD."""

    COLUNAS = ("Artigo / Nº da peça", "Descrição", "Medidas", "Definição de peça",
               "Lados com orla e ângulo", "Medida de corte mais curta", "Definição sugerida")

    def __init__(self, avisos: list[dict], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Orla em corte em ângulo")
        self.resize(1150, 520)
        self._avisos = avisos
        self._itens: list[QTreeWidgetItem] = []
        layout = QVBoxLayout(self)
        texto = QLabel(
            f"<b>{len(avisos)} peça(s) têm orla numa aresta cortada em ângulo.</b> O iMos dá a "
            "medida de corte umas décimas mais curta e a CNC corta recuado do vértice. É uma "
            "chamada de atenção: a diferença pode ser tolerável.<br>"
            "Se possível, use no CAD uma definição de peça sem orla nessas arestas. Depois de "
            "mudar no CAD é preciso <b>gravar e gerar o CAM outra vez</b>.")
        texto.setWordWrap(True)
        layout.addWidget(texto)
        self.arvore = QTreeWidget()
        self.arvore.setHeaderLabels(list(self.COLUNAS))
        self.arvore.setToolTip("Marque as peças a ignorar. O visto do grupo marca todas as dele.")
        _estilo_listas(self.arvore)
        grupos: dict[tuple[str, str], QTreeWidgetItem] = {}
        for aviso in avisos:
            chave = (aviso["artigo"], aviso["definicao"])
            grupo = grupos.get(chave)
            if grupo is None:
                grupo = grupos[chave] = QTreeWidgetItem(self.arvore)
                grupo.setFlags(grupo.flags() | Qt.ItemFlag.ItemIsUserCheckable
                               | Qt.ItemFlag.ItemIsAutoTristate)
            item = QTreeWidgetItem(grupo, [
                aviso["ncno"] or "—", aviso["descricao"], aviso["medidas"], aviso["definicao"],
                lmi.texto_lados_sutado(aviso), lmi.texto_falta_sutado(aviso), aviso["sugestao"]])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(0, Qt.CheckState.Checked)
            self._itens.append(item)
        for (artigo, definicao), grupo in grupos.items():
            grupo.setText(0, f"{artigo or '(sem artigo)'} ({grupo.childCount()})")
            grupo.setText(3, definicao)
        self.arvore.expandAll()
        for coluna in range(len(self.COLUNAS)):
            self.arvore.resizeColumnToContents(coluna)
        layout.addWidget(self.arvore, 1)
        botoes = QDialogButtonBox()
        self.cad_btn = botoes.addButton("Vou alterar no CAD", QDialogButtonBox.ButtonRole.RejectRole)
        self.cad_btn.setToolTip("Não gera nem atualiza a lista. Mude a definição no CAD, grave, "
                                "gere o CAM outra vez e volte a ler o iMos.")
        self.ignorar_btn = botoes.addButton("Ignorar", QDialogButtonBox.ButtonRole.AcceptRole)
        self.ignorar_btn.setToolTip("Segue com a lista. As peças marcadas não voltam a ser "
                                    "perguntadas, a não ser que mudem a definição, a orla ou o "
                                    "ângulo; as outras perguntam-se na próxima leitura do iMos.")
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        layout.addWidget(botoes)
        self.status_label = QLabel()
        layout.addWidget(self.status_label)
        self.arvore.itemChanged.connect(lambda *_: self._contar())
        self._contar()

    def _contar(self) -> None:
        self.status_label.setText(f"{len(self.escolhidas())} de {len(self._avisos)} peça(s) "
                                  "marcadas para ignorar. Ficam sempre visíveis no Revisor.")

    def escolhidas(self) -> list[dict]:
        return [a for a, item in zip(self._avisos, self._itens)
                if item.checkState(0) == Qt.CheckState.Checked]


class AgruparGaveteiroDialog(QDialog):
    """«Selecione os tipos que deseja agrupar», com (linhas / duplicados) em cada um."""

    def __init__(self, estatisticas: dict[str, tuple[int, int]], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Agrupar duplicados (gaveteiro)")
        self.resize(460, 280)
        self.estatisticas = estatisticas
        layout = QVBoxLayout(self)
        explica = QLabel("Peças iguais (descrição, material, Comp, Larg e CNC_1) passam a uma "
                         "linha com a soma das quantidades. As outras ficam apagadas (riscadas; "
                         "pode recuperá-las).")
        explica.setWordWrap(True)
        layout.addWidget(explica)
        self.caixas: dict[str, QCheckBox] = {}
        for descricao, (total, duplicados) in estatisticas.items():
            caixa = QCheckBox(f"{descricao} ({total} linhas / {duplicados} duplicados)")
            caixa.setToolTip(f"Agrupar as peças «{descricao}» iguais.")
            caixa.setEnabled(duplicados > 0)
            caixa.toggled.connect(self._previa)
            self.caixas[descricao] = caixa
            layout.addWidget(caixa)
        layout.addStretch(1)
        self.previa = QLabel()
        layout.addWidget(self.previa)
        botoes = QHBoxLayout()
        limpar = QPushButton("Limpar")
        limpar.setToolTip("Desmarcar tudo.")
        limpar.clicked.connect(lambda: self._marcar(False))
        tudo = QPushButton("Selecionar tudo")
        tudo.setToolTip("Marcar todas as descrições com duplicados.")
        tudo.clicked.connect(lambda: self._marcar(True))
        botoes.addWidget(limpar)
        botoes.addWidget(tudo)
        botoes.addStretch(1)
        caixa = QDialogButtonBox()
        ok = caixa.addButton("Agrupar", QDialogButtonBox.ButtonRole.AcceptRole)
        ok.setToolTip("Agrupar as marcadas (Ctrl+Z na lista desfaz).")
        cancelar = caixa.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Fechar sem agrupar.")
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)
        botoes.addWidget(caixa)
        layout.addLayout(botoes)
        self.status_label = QLabel("A lista de descrições muda-se nas Preferências › Gaveteiro.")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        self._previa()

    def _marcar(self, marcar: bool) -> None:
        for caixa in self.caixas.values():
            if caixa.isEnabled():
                caixa.setChecked(marcar)

    def _previa(self, *_x) -> None:
        n = sum(self.estatisticas[d][1] for d in self.selecionadas())
        self.previa.setText(f"Se agrupar, saem <b>{n}</b> linha(s) duplicada(s)." if n
                            else "Selecione os tipos que deseja agrupar.")

    def selecionadas(self) -> list[str]:
        return [d for d, c in self.caixas.items() if c.isChecked() and c.isEnabled()]


# ---------------------------------------------------------------------------
# Pré-visualização do PDF por artigo, com as quebras de página
# ---------------------------------------------------------------------------

AZUL_QUEBRA = QColor("#1F5FBF")


class _DelegadoQuebras(QStyledItemDelegate):
    """Desenha a linha azul por cima da linha que começa uma página."""

    def __init__(self, tabela: "TabelaQuebras") -> None:
        super().__init__(tabela)
        self.tabela = tabela

    def paint(self, pintor, opcao, indice):  # noqa: D401
        super().paint(pintor, opcao, indice)
        r = indice.row()
        tipo = self.tabela.tipo_quebra(r)
        if not tipo or r == 0:
            return
        pintor.save()
        caneta = QPen(AZUL_QUEBRA, 3 if tipo == "manual" else 2)
        if tipo == "auto":
            caneta.setStyle(Qt.PenStyle.DashLine)
        pintor.setPen(caneta)
        y = opcao.rect.top() + 1
        pintor.drawLine(opcao.rect.left(), y, opcao.rect.right(), y)
        pintor.restore()


class TabelaQuebras(QTableWidget):
    """As linhas do PDF por artigo; a linha azul por cima de uma linha = começa página nova.
    Arrastar a linha azul (como no Excel, «Pré-visualização de quebras de página») muda o
    sítio da quebra; duplo clique põe ou tira uma quebra antes da linha."""

    quebra_movida = Signal(int, int)       # linha de onde sai, linha para onde vai
    quebra_alternada = Signal(int)

    MARGEM = 5

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.manuais: set[int] = set()
        self.automaticas: set[int] = set()
        self._arrastar: int | None = None
        self._alvo: int | None = None
        self.setMouseTracking(True)
        self.setItemDelegate(_DelegadoQuebras(self))
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(22)
        self.cellDoubleClicked.connect(lambda r, _c: self.quebra_alternada.emit(r))

    def tipo_quebra(self, r: int) -> str:
        if r in self.manuais:
            return "manual"
        if r in self.automaticas:
            return "auto"
        return ""

    def _linha_na_borda(self, pos: QPoint) -> int | None:
        indice = self.indexAt(pos)
        if not indice.isValid():
            return None
        r = indice.row()
        topo = self.visualRect(indice).top()
        if abs(pos.y() - topo) <= self.MARGEM and self.tipo_quebra(r) and r > 0:
            return r
        fundo = self.visualRect(indice).bottom()
        if abs(pos.y() - fundo) <= self.MARGEM and self.tipo_quebra(r + 1):
            return r + 1
        return None

    def mousePressEvent(self, evento) -> None:  # noqa: N802
        r = self._linha_na_borda(evento.position().toPoint())
        if r is not None and evento.button() == Qt.MouseButton.LeftButton:
            self._arrastar = r
            self._alvo = r
            return
        super().mousePressEvent(evento)

    def mouseMoveEvent(self, evento) -> None:  # noqa: N802
        pos = evento.position().toPoint()
        if self._arrastar is not None:
            indice = self.indexAt(pos)
            if indice.isValid():
                self._alvo = indice.row()
                self.viewport().update()
            return
        perto = self._linha_na_borda(pos) is not None
        self.viewport().setCursor(Qt.CursorShape.SplitVCursor if perto else Qt.CursorShape.ArrowCursor)
        super().mouseMoveEvent(evento)

    def mouseReleaseEvent(self, evento) -> None:  # noqa: N802
        if self._arrastar is not None:
            origem, alvo = self._arrastar, self._alvo
            self._arrastar = self._alvo = None
            self.viewport().update()
            if alvo is not None and alvo != origem:
                self.quebra_movida.emit(origem, alvo)
            return
        super().mouseReleaseEvent(evento)

    def paintEvent(self, evento) -> None:  # noqa: N802
        super().paintEvent(evento)
        if self._arrastar is None or self._alvo is None:
            return
        item = self.item(self._alvo, 0)
        if item is None:
            return
        rect = self.visualItemRect(item)
        pintor = QPainter(self.viewport())
        pintor.setPen(QPen(QColor("#E67E22"), 3))
        pintor.drawLine(0, rect.top(), self.viewport().width(), rect.top())
        pintor.end()


class PreVisualizacaoArtigoDialog(QDialog):
    """À esquerda as quebras (por artigo e por linha); à direita as páginas do PDF A3, do
    tamanho da janela. As colunas são as que estão à vista no separador Por artigo."""

    def __init__(self, lista: dict, ocultar, quebras: list[str], parent=None, *,
                 colunas_ocultas=(), quebras_linhas=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Por artigo — pré-visualizar e escolher as quebras de página")
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.resize(1700, 980)
        self.setWindowState(Qt.WindowState.WindowMaximized)
        from app.services import lista_material_integrada_export as exportar  # noqa: PLC0415

        self._exportar = exportar
        self.lista_obra = lista
        self.ocultar = ocultar
        self.colunas_ocultas = list(colunas_ocultas or ())
        self.pares = exportar.linhas_por_artigo(lista, ocultar)
        self._quebras_linhas: set[int] = {int(i) for i in quebras_linhas or () if str(i).isdigit()}
        self._paginas: list[tuple[int, int]] = []
        self._imagens: list[QPixmap] = []
        layout = QHBoxLayout(self)
        divisao = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(divisao)

        esquerda = QWidget()
        ve = QVBoxLayout(esquerda)
        abas = QTabWidget()
        # Artigos
        caixa_artigos = QWidget()
        va = QVBoxLayout(caixa_artigos)
        va.addWidget(QLabel("<b>Página nova antes do artigo:</b>"))
        self.artigos = QListWidget()
        self.artigos.setToolTip("Marque um artigo para ele começar numa página nova do PDF.")
        _estilo_listas(self.artigos)
        for nome in dict.fromkeys(a for a, _ in self.pares):
            item = QListWidgetItem(nome)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if nome in set(quebras)
                               else Qt.CheckState.Unchecked)
            self.artigos.addItem(item)
        self.artigos.itemChanged.connect(lambda _i: self._desenhar())
        va.addWidget(self.artigos, 1)
        linha = QHBoxLayout()
        auto = QPushButton("Automáticas")
        auto.setToolTip("Página nova sempre que muda o artigo principal (ex.: RP_K_40 → RP_K_41), "
                        "como o «Inteligente» do Excel.")
        auto.clicked.connect(self._automaticas)
        limpar = QPushButton("Limpar")
        limpar.setToolTip("Tirar todas as quebras escolhidas (por artigo e por linha).")
        limpar.clicked.connect(self._limpar)
        linha.addWidget(auto)
        linha.addWidget(limpar)
        va.addLayout(linha)
        abas.addTab(caixa_artigos, "Artigos")
        # Linhas
        caixa_linhas = QWidget()
        vl = QVBoxLayout(caixa_linhas)
        dica = QLabel("A <span style='color:#1F5FBF'><b>linha azul</b></span> marca onde começa cada "
                      "página: <b>tracejada</b> = automática (a folha encheu), <b>cheia</b> = "
                      "escolhida. Arraste a linha azul para outra linha (como no Excel) ou dê duplo "
                      "clique numa linha para pôr/tirar uma quebra antes dela.")
        dica.setWordWrap(True)
        vl.addWidget(dica)
        self.linhas = TabelaQuebras()
        self.linhas.setColumnCount(6)
        self.linhas.setHorizontalHeaderLabels(["Pág.", "ID", "Artigo", "Descrição", "Comp", "Larg"])
        self.linhas.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.linhas.setToolTip("Arraste a linha azul para mudar a quebra; duplo clique põe/tira.")
        self.linhas.quebra_movida.connect(self._mover_quebra)
        self.linhas.quebra_alternada.connect(self._alternar_quebra)
        vl.addWidget(self.linhas, 1)
        botoes_linhas = QHBoxLayout()
        por = QPushButton("Quebra antes desta linha")
        por.setToolTip("A linha escolhida começa uma página nova.")
        por.clicked.connect(lambda: self._alternar_quebra(self.linhas.currentRow(), True))
        tirar = QPushButton("Tirar a quebra")
        tirar.setToolTip("Tirar a quebra escolhida antes da linha escolhida.")
        tirar.clicked.connect(lambda: self._alternar_quebra(self.linhas.currentRow(), False))
        botoes_linhas.addWidget(por)
        botoes_linhas.addWidget(tirar)
        vl.addLayout(botoes_linhas)
        abas.addTab(caixa_linhas, "Linhas (quebras à mão)")
        abas.setCurrentIndex(1)
        ve.addWidget(abas, 1)
        zoom = QHBoxLayout()
        zoom.addWidget(QLabel("Tamanho das páginas:"))
        self.zoom = ComboSemScroll()
        self.zoom.addItems(["Ajustar à largura", "50 %", "75 %", "100 %", "150 %"])
        self.zoom.setToolTip("O tamanho das páginas à direita (Ajustar = da largura da janela).")
        self.zoom.currentIndexChanged.connect(lambda _i: self._mostrar_paginas())
        zoom.addWidget(self.zoom)
        atualizar = QPushButton("Atualizar")
        atualizar.setToolTip("Voltar a desenhar as páginas.")
        atualizar.clicked.connect(self._desenhar)
        zoom.addWidget(atualizar)
        ve.addLayout(zoom)
        caixa = QDialogButtonBox()
        ok = caixa.addButton("Guardar quebras", QDialogButtonBox.ButtonRole.AcceptRole)
        ok.setToolTip("Guardar as quebras na lista (usadas no PDF e no Excel por artigo).")
        cancelar = caixa.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Fechar sem mudar as quebras.")
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)
        ve.addWidget(caixa)
        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        ve.addWidget(self.status_label)
        divisao.addWidget(esquerda)

        self.paginas = QScrollArea()
        self.paginas.setWidgetResizable(True)
        self.paginas.setToolTip("As páginas do PDF A3 horizontal, como vão sair.")
        divisao.addWidget(self.paginas)
        divisao.setSizes([560, 1140])
        divisao.setStretchFactor(1, 1)
        self._encher_linhas()
        self._desenhar()

    # ---- quebras ----
    def quebras(self) -> list[str]:
        return [self.artigos.item(i).text() for i in range(self.artigos.count())
                if self.artigos.item(i).checkState() == Qt.CheckState.Checked]

    def quebras_linhas(self) -> list[int]:
        return sorted(self._quebras_linhas)

    def _inicios_manuais(self) -> set[int]:
        """Índices das linhas que começam página por escolha (artigo marcado ou linha)."""
        marcados = set(self.quebras())
        inicios, anterior = set(), None
        for i, (artigo, linha) in enumerate(self.pares):
            if (artigo != anterior and artigo in marcados) or linha["id"] in self._quebras_linhas:
                inicios.add(i)
            anterior = artigo
        return inicios

    def _marcar_artigos(self, nomes: set[str]) -> None:
        self.artigos.blockSignals(True)
        for i in range(self.artigos.count()):
            item = self.artigos.item(i)
            item.setCheckState(Qt.CheckState.Checked if item.text() in nomes
                               else Qt.CheckState.Unchecked)
        self.artigos.blockSignals(False)

    def _automaticas(self) -> None:
        nomes = [self.artigos.item(i).text() for i in range(self.artigos.count())]
        self._marcar_artigos(set(lmi.quebras_automaticas(nomes)))
        self._desenhar()

    def _limpar(self) -> None:
        self._marcar_artigos(set())
        self._quebras_linhas.clear()
        self._desenhar()

    def _tirar_inicio(self, r: int) -> None:
        """Tira a quebra escolhida que começa na linha ``r`` (de artigo ou de linha)."""
        artigo, linha = self.pares[r]
        self._quebras_linhas.discard(linha["id"])
        if r == 0 or self.pares[r - 1][0] != artigo:
            self._marcar_artigos(set(self.quebras()) - {artigo})

    def _mover_quebra(self, origem: int, alvo: int) -> None:
        if not (0 <= alvo < len(self.pares)):
            return
        if origem in self._inicios_manuais():
            self._tirar_inicio(origem)
        if alvo > 0:
            self._quebras_linhas.add(self.pares[alvo][1]["id"])
        self.status_label.setText(f"Quebra passou para antes do ID {self.pares[alvo][1]['id']}.")
        self._desenhar()

    def _alternar_quebra(self, r: int, por: bool | None = None) -> None:
        if not (0 < r < len(self.pares)):
            return
        manual = r in self._inicios_manuais()
        if por is None:
            por = not manual
        if por and not manual:
            self._quebras_linhas.add(self.pares[r][1]["id"])
        elif not por and manual:
            self._tirar_inicio(r)
        self._desenhar()

    # ---- desenho ----
    def _encher_linhas(self) -> None:
        self.linhas.setRowCount(len(self.pares))
        for r, (artigo, linha) in enumerate(self.pares):
            v = linha["v"]
            for c, texto in enumerate(("", str(linha["id"]), artigo, v.get("Descricao", ""),
                                       v.get("Comp.", ""), v.get("Larg.", ""))):
                item = QTableWidgetItem(str(texto))
                item.setBackground(QColor(self._exportar.cor_do_artigo(
                    list(dict.fromkeys(a for a, _ in self.pares)), artigo)) if c in (1, 2)
                    else QColor("#FFFFFF"))
                self.linhas.setItem(r, c, item)
        self.linhas.resizeColumnsToContents()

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
        registo: list[tuple[int, int]] = []
        try:
            self._exportar.pdf_por_artigo(destino, self.lista_obra, self.ocultar, self.quebras(),
                                          colunas_ocultas=self.colunas_ocultas,
                                          quebras_linhas=self.quebras_linhas(), registo=registo)
            dados = destino.read_bytes()
        except OSError as erro:
            self.status_label.setText(f"Não foi possível desenhar: {erro}")
            return
        try:
            destino.unlink()
        except OSError:
            pass
        self._paginas = registo
        manuais = self._inicios_manuais()
        inicios = {i for _p, i in registo}
        self.linhas.manuais = manuais
        self.linhas.automaticas = inicios - manuais - {0}
        pagina_de = {}
        pagina = 0
        comecos = dict((i, p) for p, i in registo)
        for r in range(len(self.pares)):
            pagina = comecos.get(r, pagina)
            pagina_de[r] = pagina
            item = self.linhas.item(r, 0)
            if item is not None:
                item.setText(str(pagina) if r in comecos else "")
        self.linhas.viewport().update()
        self._buffer = QBuffer(self)
        self._buffer.setData(QByteArray(dados))
        self._buffer.open(QBuffer.OpenModeFlag.ReadOnly)
        documento = QPdfDocument(self)
        documento.load(self._buffer)
        self._imagens = []
        for n in range(documento.pageCount()):
            tamanho = documento.pagePointSize(n)
            escala = 1800 / max(tamanho.width(), 1)  # nítido mesmo ampliado
            imagem = documento.render(n, QSize(int(tamanho.width() * escala),
                                               int(tamanho.height() * escala)))
            self._imagens.append(QPixmap.fromImage(imagem))
        documento.close()
        self._mostrar_paginas()
        self.status_label.setText(
            f"{len(self._imagens)} página(s) · {len(manuais - {0})} quebra(s) escolhida(s), "
            f"{len(self.linhas.automaticas)} automática(s). As páginas à direita são o PDF como vai "
            "sair (A3 horizontal), com as colunas à vista no separador.")

    def _largura_paginas(self) -> int:
        texto = self.zoom.currentText()
        if texto.endswith("%"):
            return int(1190 * int(texto.split()[0]) / 100)  # A3 horizontal ≈ 1190 pt
        return max(self.paginas.viewport().width() - 30, 400)

    def _mostrar_paginas(self) -> None:
        if not self._imagens:
            return
        largura = self._largura_paginas()
        comeca = {p: i for p, i in self._paginas}
        caixa = QWidget()
        v = QVBoxLayout(caixa)
        for n, pixmap in enumerate(self._imagens, start=1):
            texto = f"Página {n} de {len(self._imagens)}"
            if n in comeca and comeca[n] < len(self.pares):
                artigo, linha = self.pares[comeca[n]]
                texto += f" — começa no ID {linha['id']} ({artigo})"
            v.addWidget(QLabel(f"<b>{texto}</b>"))
            rotulo = QLabel()
            rotulo.setPixmap(pixmap.scaledToWidth(largura, Qt.TransformationMode.SmoothTransformation))
            rotulo.setStyleSheet("border:1px solid #AAB7B8; background:#FFFFFF;")
            v.addWidget(rotulo)
        self.paginas.setWidget(caixa)

    def resizeEvent(self, evento) -> None:  # noqa: N802
        super().resizeEvent(evento)
        if self.zoom.currentIndex() == 0 and self._imagens:
            self._mostrar_paginas()


def guardar_imagem_da_area_de_transferencia(pasta: Path, nome: str) -> Path | None:
    """Grava a imagem copiada (ex.: recortada da Internet) num .png na pasta. None = não há
    imagem na área de transferência. Um ficheiro com o mesmo nome passa para _ARQUIVO."""
    from PySide6.QtGui import QGuiApplication  # noqa: PLC0415

    imagem = QGuiApplication.clipboard().image()
    if imagem.isNull():
        caminho = QGuiApplication.clipboard().text().strip().strip('"')
        if caminho and Path(caminho).is_file() and Path(caminho).suffix.lower() in (
                ".png", ".jpg", ".jpeg", ".bmp"):
            from PySide6.QtGui import QImage  # noqa: PLC0415

            imagem = QImage(caminho)
        if imagem.isNull():
            return None
    pasta.mkdir(parents=True, exist_ok=True)
    import re  # noqa: PLC0415

    destino = pasta / (re.sub(r"[^A-Za-z0-9_.-]+", "_", nome).strip("_") + ".png")
    if destino.exists():
        from app.services.lista_material_integrada_export import guardar_antigo  # noqa: PLC0415

        guardar_antigo(destino)
    if not imagem.save(str(destino), "PNG"):
        return None
    return destino


__all__ = [
    "AgruparGaveteiroDialog", "PreVisualizacaoArtigoDialog", "RasgosDialog", "TabelaQuebras",
    "guardar_imagem_da_area_de_transferencia",
]



# ---------------------------------------------------------------------------
# Escolher a placa no Woodstore (o Paulo, 05-12-2026): o nome do iMos nem sempre é o do
# Woodstore; consulta-se a tabela e, se se quiser, troca-se o material nas peças.
# ---------------------------------------------------------------------------

class EscolherPlacaWoodstoreDialog(QDialog):
    """A tabela das placas do Woodstore, já filtrada pelo mais parecido com o material."""

    COLUNAS = ("Código Woodstore", "Decor", "Esp", "Comp × Larg", "Disponível", "Parecença")

    def __init__(self, material: str, placas: list[dict], termo: str, n_todas: int,
                 n_escolhidas: int = 0, so_ver: bool = False, parent=None) -> None:
        super().__init__(parent)
        from PySide6.QtWidgets import (  # noqa: PLC0415
            QAbstractItemView, QHBoxLayout, QHeaderView, QLineEdit, QRadioButton,
            QTableWidget, QTableWidgetItem,
        )

        self._item_cls = QTableWidgetItem
        self.setWindowTitle(f"Placas do Woodstore — {material}")
        self.resize(900, 560)
        self.material = material
        self.placas = placas
        v = QVBoxLayout(self)
        topo = QLabel(f"Material na lista: <b>{material}</b>. Escolha a placa do Woodstore "
                      "correspondente. As sugestões (★) vêm primeiro.")
        topo.setWordWrap(True)
        v.addWidget(topo)
        linha = QHBoxLayout()
        self.procura = QLineEdit(termo)
        self.procura.setPlaceholderText(
            "Procurar no código ou no decor: vários pedaços separados por % (ex.: branco%mdf%19)…")
        self.procura.setToolTip(
            "Começa com o código da cor do material; apague para ver todas.\n"
            "Pode escrever vários pedaços separados por % (ou por espaço): têm de existir todos,\n"
            "por qualquer ordem, no código ou no decor. Ex.: branco%mdf%19.\n"
            "Maiúsculas e acentos não contam.")
        linha.addWidget(self.procura, 1)
        self.mesma_esp = QCheckBox("Só a mesma espessura")
        self.esp = _espessura_do_nome(material)
        self.mesma_esp.setChecked(self.esp > 0)
        self.mesma_esp.setEnabled(self.esp > 0)
        self.mesma_esp.setToolTip("Mostrar só as placas com a espessura do nome do material.")
        linha.addWidget(self.mesma_esp)
        v.addLayout(linha)
        self.tabela = QTableWidget(0, len(self.COLUNAS))
        self.tabela.setHorizontalHeaderLabels(self.COLUNAS)
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tabela.setToolTip("Duplo clique = usar esta placa.")
        v.addWidget(self.tabela, 1)
        self.todas = QRadioButton(f"Trocar em todas as peças com este material ({n_todas})")
        self.todas.setToolTip("Muda o Material em todas as linhas da lista com este nome.")
        self.escolhidas = QRadioButton(f"Só nas linhas escolhidas ({n_escolhidas})")
        self.escolhidas.setToolTip("Muda só as linhas escolhidas na grelha das Peças.")
        self.todas.setChecked(True)
        self.escolhidas.setVisible(n_escolhidas > 0 and n_escolhidas < n_todas)
        v.addWidget(self.todas)
        v.addWidget(self.escolhidas)
        self.status_label = QLabel("")
        v.addWidget(self.status_label)
        botoes = QDialogButtonBox()
        self.usar = botoes.addButton("Usar esta placa", QDialogButtonBox.ButtonRole.AcceptRole)
        self.usar.setToolTip("Troca o Material nas peças pelo código do Woodstore escolhido "
                             "(Ctrl+Z desfaz).")
        self.usar.setEnabled(False)
        self.usar.setVisible(not so_ver)
        fechar = botoes.addButton("Só consultar / Fechar", QDialogButtonBox.ButtonRole.RejectRole)
        fechar.setToolTip("Fechar sem mudar nada.")
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        v.addWidget(botoes)
        self.procura.textChanged.connect(self._encher)
        self.mesma_esp.toggled.connect(self._encher)
        self.tabela.itemSelectionChanged.connect(
            lambda: self.usar.setEnabled(self.escolhido() not in ("", material)))
        self.tabela.itemDoubleClicked.connect(lambda _i: self.usar.isEnabled() and self.accept())
        if termo and not self.visiveis():
            # O código da cor não aparece no Woodstore (ex.: um erro no nome do iMos): mostra
            # as sugestões pela parecença do nome todo.
            self.procura.blockSignals(True)
            self.procura.setText("")
            self.procura.blockSignals(False)
            self._sem_termo = termo
        self._encher()

    def visiveis(self) -> list[dict]:
        # Pesquisa multitexto, como nas outras pesquisas do Martelo (o Paulo, 20-12-2026): os
        # pedaços separam-se por «%» (ou espaço) e têm de existir TODOS, por qualquer ordem,
        # sem olhar a maiúsculas nem a acentos.
        from app.domain.modulo_pesquisa import termo_tokens  # noqa: PLC0415
        from app.domain.pesquisa_texto import normalizar  # noqa: PLC0415

        palavras = [t for pedaco in termo_tokens(self.procura.text())
                    for t in normalizar(pedaco).split()]
        resultado = []
        for p in self.placas:
            texto = normalizar(f"{p['codigo']} {p['decor']} {p['esp']:g}")
            if any(t not in texto for t in palavras):
                continue
            if self.mesma_esp.isChecked() and self.esp > 0 and abs(round(p["esp"]) - self.esp) > 1:
                continue
            resultado.append(p)
        return resultado

    def _encher(self, *_a) -> None:
        placas = self.visiveis()
        self.tabela.setRowCount(len(placas))
        for r, p in enumerate(placas):
            estrela = "= igual" if p["igual"] else (
                f"★ {p['parecenca']:.0%}" if p["parecenca"] else "")
            valores = (p["codigo"], p["decor"], f"{p['esp']:g}",
                       f"{p['comp']:.0f} × {p['larg']:.0f}", f"{p['disponivel']:.0f}", estrela)
            for c, texto in enumerate(valores):
                item = self._item_cls(texto)
                item.setData(Qt.ItemDataRole.UserRole, p["codigo"])
                item.setToolTip(p["motivo"] or texto)
                self.tabela.setItem(r, c, item)
        self.tabela.resizeColumnsToContents()
        if placas:
            self.tabela.selectRow(0)
        aviso = ""
        if getattr(self, "_sem_termo", "") and not self.procura.text():
            aviso = f" «{self._sem_termo}» não aparece no Woodstore: as sugestões (★) vêm primeiro."
        self.status_label.setText(f"{len(placas)} de {len(self.placas)} placas do Woodstore.{aviso}")

    def escolhido(self) -> str:
        linhas = self.tabela.selectionModel().selectedRows() if self.tabela.selectionModel() else []
        if not linhas:
            return ""
        item = self.tabela.item(linhas[0].row(), 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else ""

    def so_escolhidas(self) -> bool:
        return self.escolhidas.isVisible() and self.escolhidas.isChecked()


def _espessura_do_nome(material: str) -> int:
    import re  # noqa: PLC0415

    achado = re.search(r"(\d+(?:[.,]\d+)?)\s*MM\b", str(material or ""), re.I)
    return round(float(achado.group(1).replace(",", "."))) if achado else 0
