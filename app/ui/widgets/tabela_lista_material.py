"""Peças da Lista Material Integrada: a grelha «tipo Excel» e as janelas que a servem.

Pedido do Paulo (29-11-2026, depois de testar na 1885_02): os comandos do Excel que
ainda faltavam — selecionar e copiar uma ou várias células, colar, preencher, desfazer,
filtros por coluna, pesquisar e substituir, cor de preenchimento — e a lista da ordem
das peças (a folha DEFENICOES do Excel) dentro do Martelo, para cada um a arrumar.

Aqui só há Qt; o que muda nos dados faz-se no diálogo, através das funções que a
grelha chama (``acoes``).
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QKeySequence, QPainter
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QDialog, QDialogButtonBox, QFormLayout,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMessageBox, QPushButton, QTableWidget, QTreeWidget, QVBoxLayout,
)

from app.ui.widgets.combo_sem_scroll import ComboSemScroll


COR_LINHA = QColor(121, 85, 61, 34)           # tom suave por cima da linha toda
COR_LINHA_CONTORNO = QColor(121, 85, 61, 150)


def realcar_linhas(vista, faixas) -> None:
    """Véu suave por cima das linhas das células escolhidas ([(y, altura, largura)]), para se
    ver em que linha se está. É transparente: as cores das células continuam a ver-se."""
    pintor = QPainter(vista.viewport())
    pintor.setPen(COR_LINHA_CONTORNO)
    for y, altura, largura in faixas:
        pintor.fillRect(0, y, largura, altura, COR_LINHA)
        pintor.drawLine(0, y, largura - 1, y)
        pintor.drawLine(0, y + altura - 1, largura - 1, y + altura - 1)
    pintor.end()


class TabelaRealcada(QTableWidget):
    """Tabela com a linha da célula escolhida num tom suave (todos os separadores da Lista
    Material Integrada; o Paulo, 04-12-2026)."""

    def selectionChanged(self, escolhidas, largadas) -> None:  # noqa: N802
        super().selectionChanged(escolhidas, largadas)
        self.viewport().update()  # a linha toda muda de tom, não só a célula

    def linhas_realcadas(self) -> list[int]:
        """As linhas à vista com alguma célula escolhida."""
        escolha = self.selectionModel()
        primeira = self.rowAt(0)
        if escolha is None or primeira < 0:
            return []
        ultima = self.rowAt(self.viewport().height() - 1)
        ultima = self.rowCount() - 1 if ultima < 0 else ultima
        return [r for r in range(primeira, ultima + 1) if not self.isRowHidden(r)
                and escolha.rowIntersectsSelection(r, self.rootIndex())]

    def paintEvent(self, evento) -> None:  # noqa: N802
        super().paintEvent(evento)
        linhas = self.linhas_realcadas()
        if linhas:
            cabecalho = self.horizontalHeader()
            largura = min(cabecalho.length() - cabecalho.offset(), self.viewport().width())
            realcar_linhas(self, [(self.rowViewportPosition(r), self.rowHeight(r), largura)
                                  for r in linhas])


class ArvoreRealcada(QTreeWidget):
    """O mesmo tom suave na linha escolhida, nas árvores (Ferragens, Custo da obra)."""

    def selectionChanged(self, escolhidas, largadas) -> None:  # noqa: N802
        super().selectionChanged(escolhidas, largadas)
        self.viewport().update()

    def paintEvent(self, evento) -> None:  # noqa: N802
        super().paintEvent(evento)
        cabecalho = self.header()
        largura = min(cabecalho.length() - cabecalho.offset(), self.viewport().width())
        area = self.viewport().rect()
        caixas = [self.visualItemRect(i) for i in self.selectedItems()]
        faixas = [(c.y(), c.height(), largura) for c in caixas if c.isValid() and c.intersects(area)]
        if faixas:
            realcar_linhas(self, faixas)


class TabelaPecas(TabelaRealcada):
    """``QTableWidget`` com as teclas do Excel. ``acoes`` = nome -> função do diálogo:
    copiar, colar, cortar, limpar, preencher_baixo, preencher_direita, desfazer,
    refazer, pesquisar."""

    def __init__(self, linhas: int, colunas: int, parent=None) -> None:
        super().__init__(linhas, colunas, parent)
        self.acoes: dict[str, Callable[[], None]] = {}

    def _correr(self, nome: str) -> bool:
        funcao = self.acoes.get(nome)
        if funcao is None:
            return False
        funcao()
        return True

    def keyPressEvent(self, evento) -> None:  # noqa: N802
        if self.state() == QAbstractItemView.State.EditingState:
            super().keyPressEvent(evento)
            return
        ctrl = bool(evento.modifiers() & Qt.KeyboardModifier.ControlModifier)
        tecla = evento.key()
        teclas = {
            QKeySequence.StandardKey.Copy: "copiar",
            QKeySequence.StandardKey.Paste: "colar",
            QKeySequence.StandardKey.Cut: "cortar",
            QKeySequence.StandardKey.Undo: "desfazer",
            QKeySequence.StandardKey.Redo: "refazer",
            QKeySequence.StandardKey.Find: "pesquisar",
            QKeySequence.StandardKey.Replace: "pesquisar",
        }
        for sequencia, nome in teclas.items():
            if evento.matches(sequencia) and self._correr(nome):
                return
        if ctrl and tecla == Qt.Key.Key_D and self._correr("preencher_baixo"):
            return
        if ctrl and tecla == Qt.Key.Key_R and self._correr("preencher_direita"):
            return
        if ctrl and tecla == Qt.Key.Key_Y and self._correr("refazer"):
            return
        if tecla in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace) and not ctrl \
                and len(self.selectedIndexes()) > 0 and self._correr("limpar"):
            return
        super().keyPressEvent(evento)


class FiltroColunaDialog(QDialog):
    """O filtro de uma coluna, como no Excel: marcar os valores a mostrar."""

    def __init__(self, titulo: str, valores: list[str], escolhidos: set[str] | None,
                 parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Filtrar «{titulo}»")
        self.resize(360, 460)
        layout = QVBoxLayout(self)
        self.procura = QLineEdit()
        self.procura.setPlaceholderText("Procurar valores…")
        self.procura.setToolTip("Mostra só os valores com este texto.")
        layout.addWidget(self.procura)
        self.todos = QCheckBox("(Selecionar tudo)")
        self.todos.setToolTip("Marcar ou desmarcar todos os valores à vista.")
        self.todos.setChecked(escolhidos is None)
        layout.addWidget(self.todos)
        self.lista = QListWidget()
        self.lista.setToolTip("Só as linhas com os valores marcados ficam à vista. Clicar no "
                              "nome também marca ou desmarca.")
        # Linha escolhida legível (castanho com letra branca) e sem edição ao clicar.
        from app.ui import tema  # noqa: PLC0415

        self.lista.setStyleSheet(tema.ESTILO_LISTAS)
        self.lista.setEditTriggers(QListWidget.EditTrigger.NoEditTriggers)
        self._estado_ao_carregar = None
        self.lista.itemPressed.connect(lambda item: setattr(self, "_estado_ao_carregar",
                                                            item.checkState()))
        self.lista.itemClicked.connect(self._clique_no_nome)
        for texto in valores:
            item = QListWidgetItem(texto if texto else "(vazias)")
            item.setData(Qt.ItemDataRole.UserRole, texto)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            marcado = escolhidos is None or texto in escolhidos
            item.setCheckState(Qt.CheckState.Checked if marcado else Qt.CheckState.Unchecked)
            self.lista.addItem(item)
        layout.addWidget(self.lista, 1)
        caixa = QDialogButtonBox()
        ok = caixa.addButton("Filtrar", QDialogButtonBox.ButtonRole.AcceptRole)
        ok.setToolTip("Aplicar o filtro a esta coluna.")
        limpar = caixa.addButton("Limpar filtro", QDialogButtonBox.ButtonRole.ResetRole)
        limpar.setToolTip("Mostrar todos os valores desta coluna.")
        cancelar = caixa.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Fechar sem mudar o filtro.")
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)
        limpar.clicked.connect(self._limpar)
        layout.addWidget(caixa)
        self.status_label = QLabel(f"{len(valores)} valor(es) diferentes nesta coluna.")
        layout.addWidget(self.status_label)
        self.limpo = False
        self.procura.textChanged.connect(self._procurar)
        self.todos.toggled.connect(self._marcar_todos)

    def _clique_no_nome(self, item) -> None:
        """Um clique no nome marca/desmarca (no quadrado, o Qt já o fez)."""
        if item.checkState() == self._estado_ao_carregar:
            item.setCheckState(Qt.CheckState.Unchecked if item.checkState() == Qt.CheckState.Checked
                               else Qt.CheckState.Checked)
        self._estado_ao_carregar = None

    def _procurar(self, texto: str) -> None:
        texto = texto.casefold()
        for i in range(self.lista.count()):
            item = self.lista.item(i)
            item.setHidden(bool(texto) and texto not in item.text().casefold())

    def _marcar_todos(self, marcado: bool) -> None:
        estado = Qt.CheckState.Checked if marcado else Qt.CheckState.Unchecked
        for i in range(self.lista.count()):
            if not self.lista.item(i).isHidden():
                self.lista.item(i).setCheckState(estado)

    def _limpar(self) -> None:
        self.limpo = True
        self.accept()

    def escolhidos(self) -> set[str] | None:
        """None = sem filtro (todos marcados)."""
        if self.limpo:
            return None
        marcados = {
            self.lista.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self.lista.count())
            if self.lista.item(i).checkState() == Qt.CheckState.Checked
        }
        return None if len(marcados) == self.lista.count() else marcados


class PesquisarSubstituirDialog(QDialog):
    """Pesquisar e substituir nas células editáveis (Ctrl+H no Excel)."""

    def __init__(self, colunas: list[str], coluna_atual: str = "", parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Pesquisar e substituir")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.pesquisar = QLineEdit()
        self.pesquisar.setToolTip("O texto a procurar (parte da célula).")
        self.substituir = QLineEdit()
        self.substituir.setToolTip("O texto que fica no lugar do que foi encontrado.")
        self.coluna = ComboSemScroll()
        self.coluna.addItem("Todas as colunas editáveis", "")
        for coluna in colunas:
            self.coluna.addItem(coluna, coluna)
        if coluna_atual in colunas:
            self.coluna.setCurrentIndex(self.coluna.findData(coluna_atual))
        self.coluna.setToolTip("Onde procurar.")
        self.so_selecao = QCheckBox("Só nas células selecionadas")
        self.so_selecao.setToolTip("Substituir apenas dentro da seleção feita na grelha.")
        self.celula_inteira = QCheckBox("Célula inteira igual")
        self.celula_inteira.setToolTip(
            "Só substitui quando a célula é exatamente o texto procurado."
        )
        form.addRow("Pesquisar:", self.pesquisar)
        form.addRow("Substituir por:", self.substituir)
        form.addRow("Em:", self.coluna)
        form.addRow(self.so_selecao)
        form.addRow(self.celula_inteira)
        layout.addLayout(form)
        caixa = QDialogButtonBox()
        ok = caixa.addButton("Substituir tudo", QDialogButtonBox.ButtonRole.AcceptRole)
        ok.setToolTip("Substituir em todas as células encontradas (Ctrl+Z desfaz).")
        cancelar = caixa.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Fechar sem substituir.")
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)
        layout.addWidget(caixa)
        self.status_label = QLabel("As colunas que vêm calculadas ou do iMos só de leitura ficam de fora.")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)


class OrdemPecasDialog(QDialog):
    """A lista que dá a ordem das peças (era a coluna A da folha DEFENICOES)."""

    def __init__(self, ordem: list[str], padrao: list[str], descricoes_obra: list[str],
                 parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Ordem das peças")
        self.resize(520, 640)
        self.padrao = list(padrao)
        self.descricoes_obra = list(descricoes_obra)
        layout = QVBoxLayout(self)
        explica = QLabel(
            "As peças ficam pela ordem desta lista (e, dentro de cada descrição, a maior "
            "medida primeiro). As descrições que não estão na lista ficam no fim. "
            "Maiúsculas, acentos e «_» não contam: «Painel_canto» = «Painel Canto». "
            "Arraste para mudar a ordem. A lista fica nas suas preferências (só para si)."
        )
        explica.setWordWrap(True)
        layout.addWidget(explica)
        self.lista = QListWidget()
        self.lista.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.lista.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.lista.setToolTip("Arraste as descrições para mudar a ordem.")
        self.lista.addItems(ordem)
        layout.addWidget(self.lista, 1)
        botoes = QHBoxLayout()
        acrescentar = QPushButton("Acrescentar…")
        acrescentar.setToolTip("Escrever uma descrição nova (entra por baixo da escolhida).")
        da_obra = QPushButton("Da obra…")
        da_obra.setToolTip("Acrescentar as descrições desta obra que ainda não estão na lista.")
        remover = QPushButton("Remover")
        remover.setToolTip("Tirar da lista as descrições escolhidas.")
        subir = QPushButton("Subir")
        subir.setToolTip("Passar a descrição escolhida para cima.")
        descer = QPushButton("Descer")
        descer.setToolTip("Passar a descrição escolhida para baixo.")
        repor = QPushButton("Repor a do Excel")
        repor.setToolTip("Voltar à lista da folha DEFENICOES do Excel.")
        for b in (acrescentar, da_obra, remover, subir, descer, repor):
            botoes.addWidget(b)
        layout.addLayout(botoes)
        caixa = QDialogButtonBox()
        ok = caixa.addButton("Gravar", QDialogButtonBox.ButtonRole.AcceptRole)
        ok.setToolTip("Gravar a lista nas suas preferências.")
        cancelar = caixa.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Fechar sem gravar.")
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)
        layout.addWidget(caixa)
        self.status_label = QLabel(f"{len(ordem)} descrições na lista.")
        layout.addWidget(self.status_label)
        acrescentar.clicked.connect(self._acrescentar)
        da_obra.clicked.connect(self._da_obra)
        remover.clicked.connect(self._remover)
        subir.clicked.connect(lambda: self._mover(-1))
        descer.clicked.connect(lambda: self._mover(1))
        repor.clicked.connect(self._repor)

    def ordem(self) -> list[str]:
        return [self.lista.item(i).text() for i in range(self.lista.count())]

    def _contar(self) -> None:
        self.status_label.setText(f"{self.lista.count()} descrições na lista.")

    def _acrescentar(self) -> None:
        texto, ok = QInputDialog.getText(self, "Acrescentar", "Descrição da peça:")
        texto = texto.strip()
        if not ok or not texto:
            return
        linha = self.lista.currentRow()
        self.lista.insertItem(linha + 1 if linha >= 0 else self.lista.count(), texto)
        self._contar()

    def _da_obra(self) -> None:
        from app.services.lista_material_integrada_service import posicoes_da_ordem  # noqa

        conhecidas = posicoes_da_ordem(self.ordem())
        from app.services.lista_material_integrada_service import _norma_descricao  # noqa

        faltam = [d for d in dict.fromkeys(self.descricoes_obra)
                  if d and _norma_descricao(d) not in conhecidas]
        if not faltam:
            QMessageBox.information(self, "Ordem das peças",
                                    "Todas as descrições desta obra já estão na lista.")
            return
        escolha = QListWidget()
        escolha.addItems(faltam)
        for i in range(escolha.count()):
            item = escolha.item(i)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
        janela = QDialog(self)
        janela.setWindowTitle("Descrições da obra que faltam")
        v = QVBoxLayout(janela)
        v.addWidget(QLabel("Marque as que quer acrescentar (entram no fim da lista):"))
        v.addWidget(escolha)
        caixa = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                 | QDialogButtonBox.StandardButton.Cancel)
        caixa.accepted.connect(janela.accept)
        caixa.rejected.connect(janela.reject)
        v.addWidget(caixa)
        if janela.exec() != QDialog.DialogCode.Accepted:
            return
        for i in range(escolha.count()):
            if escolha.item(i).checkState() == Qt.CheckState.Checked:
                self.lista.addItem(escolha.item(i).text())
        self._contar()

    def _remover(self) -> None:
        for item in self.lista.selectedItems():
            self.lista.takeItem(self.lista.row(item))
        self._contar()

    def _mover(self, passo: int) -> None:
        linha = self.lista.currentRow()
        destino = linha + passo
        if linha < 0 or not 0 <= destino < self.lista.count():
            return
        item = self.lista.takeItem(linha)
        self.lista.insertItem(destino, item)
        self.lista.setCurrentRow(destino)

    def _repor(self) -> None:
        self.lista.clear()
        self.lista.addItems(self.padrao)
        self._contar()
