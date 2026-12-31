"""Dialog for picking a raw material from the catalog."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import SessionLocal
from app.domain.materia_prima_snapshot import (
    coresp_orla_0_4,
    coresp_orla_1_0,
    familia_materia_prima,
    tipo_materia_prima,
)
from app.domain.numeros import formatar_percentagem, normalize_percentagem_humana
from app.repositories.def_materia_prima_repository import DefMateriaPrimaResumo
from app.services.def_materia_prima_service import DefMateriaPrimaService
from app.ui.widgets.table_item import criar_item_tabela
from app.ui.widgets.larguras_colunas import ligar_persistencia_larguras
from app.utils.formatters import format_currency, format_quantity
from app.ui.widgets.combo_sem_scroll import ComboSemScroll

_CHAVE_ORDEM = Qt.ItemDataRole.UserRole + 1


class _ItemOrdenavel(QTableWidgetItem):
    """Célula que ordena pelo número (preços, medidas) e não pelo texto «14,28 €»."""

    def __lt__(self, other: QTableWidgetItem) -> bool:
        a, b = self.data(_CHAVE_ORDEM), other.data(_CHAVE_ORDEM)
        if a is not None and b is not None:
            return a < b
        return self.text().casefold() < other.text().casefold()


class MateriaPrimaPickerDialog(QDialog):
    """Modal dialog to search and select a raw material."""

    TABLE_HEADERS = [
        "Ref LE",
        "Descrição orçamento",
        "Unidade",
        "Preço tabela",
        "Margem %",
        "Desconto %",
        "Preço líquido",
        "Desp %",
        "Tipo",
        "Família",
        "Orla 0.4",
        "Orla 1.0",
        "Comp MP",
        "Larg MP",
        "Esp MP",
        "Ativo",
    ]

    OPCAO_TODOS = "(Todos)"

    def __init__(
        self,
        parent=None,
        initial_tipo: str | None = None,
        initial_familia: str | None = None,
        apenas_orlas: bool = False,
    ) -> None:
        super().__init__(parent)

        self.selected_materia: DefMateriaPrimaResumo | None = None
        self._materias_by_row: dict[int, DefMateriaPrimaResumo] = {}
        self._aplicando_filtros = False
        self.apenas_orlas = apenas_orlas
        self.setWindowTitle(
            "Selecionar Orla (família ORLA / Ref LE ORL*)"
            if self.apenas_orlas
            else "Selecionar Matéria-Prima"
        )
        self.setModal(True)
        self.setMinimumSize(900, 540)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Pesquisar por referência, descrição, tipo ou família..."
        )
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setToolTip(
            "A lista vai-se filtrando à medida que escreve. O X limpa a pesquisa."
        )
        self.search_input.returnPressed.connect(self.pesquisar)
        # Filtrar enquanto se escreve, como no resto do programa. Havia de
        # carregar em Enter para ver alguma coisa, e quem não sabia disso ficava
        # a olhar para a lista toda. Cada tecla adia a pesquisa uns milésimos —
        # aqui a pesquisa vai à base de dados, e sem esta pausa fazia uma
        # consulta por letra escrita.
        self._temporizador_pesquisa = QTimer(self)
        self._temporizador_pesquisa.setSingleShot(True)
        self._temporizador_pesquisa.setInterval(250)
        self._temporizador_pesquisa.timeout.connect(self.pesquisar)
        self.search_input.textChanged.connect(
            lambda _texto: self._temporizador_pesquisa.start()
        )

        self.search_button = QPushButton("Pesquisar")
        self.search_button.setToolTip("Procurar agora, sem esperar.")
        self.search_button.clicked.connect(self.pesquisar)
        self.refresh_button = QPushButton("Atualizar")
        self.refresh_button.setToolTip(
            "Voltar a ler as matérias-primas da base de dados."
        )
        self.refresh_button.clicked.connect(self.pesquisar)

        search_layout = QHBoxLayout()
        search_layout.addWidget(self.search_input, stretch=1)
        search_layout.addWidget(self.search_button)
        search_layout.addWidget(self.refresh_button)

        # Tipo / Família filters (pre-filled from the cost line when opened there).
        self.tipo_filter = ComboSemScroll()
        self.tipo_filter.setToolTip(
            "Tipo de material. Vem pre'-preenchido com o da linha; mude-o ou ponha "
            "(Todos) para ver o catalogo inteiro."
        )
        self.familia_filter = ComboSemScroll()
        self.familia_filter.setToolTip(
            "Familia do material. Vem pre'-preenchida com a da linha; mude-a ou ponha "
            "(Todos) para ver o catalogo inteiro."
        )
        self.limpar_filtros_button = QPushButton("Limpar filtros")
        self.limpar_filtros_button.setToolTip(
            "Poe os dois filtros em (Todos) e mostra o catalogo completo."
        )
        self.limpar_filtros_button.clicked.connect(self.limpar_filtros)

        filtros_layout = QHBoxLayout()
        filtros_layout.addWidget(QLabel("Tipo:"))
        filtros_layout.addWidget(self.tipo_filter)
        filtros_layout.addWidget(QLabel("Família:"))
        filtros_layout.addWidget(self.familia_filter)
        filtros_layout.addWidget(self.limpar_filtros_button)
        filtros_layout.addStretch()

        self.status_label = QLabel("")
        self.status_label.setObjectName("materiaPrimaPickerStatus")

        self.table = QTableWidget(0, len(self.TABLE_HEADERS))
        self.table.setHorizontalHeaderLabels(self.TABLE_HEADERS)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(False)
        ligar_persistencia_larguras(self.table, "selecionar_materia_prima")
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setToolTip("Clique no título de uma coluna para ordenar por ela.")
        self.table.cellDoubleClicked.connect(self._handle_double_click)

        self.select_button = QPushButton("Selecionar")
        self.select_button.clicked.connect(self._selecionar)
        self.cancel_button = QPushButton("Cancelar")
        self.cancel_button.clicked.connect(self.reject)

        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.select_button)
        buttons_layout.addWidget(self.cancel_button)

        layout = QVBoxLayout()
        layout.addLayout(search_layout)
        layout.addLayout(filtros_layout)
        layout.addWidget(self.status_label)
        layout.addWidget(self.table, stretch=1)
        layout.addLayout(buttons_layout)
        self.setLayout(layout)

        self._carregar_opcoes_filtros()
        self._definir_filtro_inicial(self.tipo_filter, initial_tipo)
        self._definir_filtro_inicial(self.familia_filter, initial_familia)
        self.tipo_filter.currentIndexChanged.connect(self._on_filtro_changed)
        self.familia_filter.currentIndexChanged.connect(self._on_filtro_changed)

        self.pesquisar()

    def _carregar_opcoes_filtros(self) -> None:
        """Populate the Tipo/Família combos with the catalog's distinct values."""
        try:
            with SessionLocal() as session:
                materias = DefMateriaPrimaService(session).listar_materias_primas_ativas()
        except SQLAlchemyError:
            materias = []

        tipos = sorted(
            {
                (tipo_materia_prima(m) or "").strip()
                for m in materias
                if (tipo_materia_prima(m) or "").strip()
            }
        )
        familias = sorted(
            {
                (familia_materia_prima(m) or "").strip()
                for m in materias
                if (familia_materia_prima(m) or "").strip()
            }
        )

        self._aplicando_filtros = True
        for combo, valores in (
            (self.tipo_filter, tipos),
            (self.familia_filter, familias),
        ):
            combo.clear()
            combo.addItem(self.OPCAO_TODOS, None)
            for valor in valores:
                combo.addItem(valor, valor)
        self._aplicando_filtros = False

    def _definir_filtro_inicial(self, combo: QComboBox, valor: str | None) -> None:
        """Pre-select a combo value (tolerant of case/plural), if it still exists.

        Um filtro que o catalogo ja' nao tem abriria a janela com a lista vazia,
        e quem a abriu nem percebia porque'. Nesse caso fica em "(Todos)": ve'-se
        tudo, que e' o que havia antes de haver pre'-filtro nenhum.
        """
        if not valor:
            return

        valor_norm = valor.strip()
        if not valor_norm:
            return

        alvo = valor_norm.upper()
        indice = -1
        for i in range(combo.count()):
            texto = (combo.itemText(i) or "").strip().upper()
            if texto and (
                texto == alvo or texto.startswith(alvo) or alvo.startswith(texto)
            ):
                indice = i
                break

        if indice < 0:
            return

        self._aplicando_filtros = True
        combo.setCurrentIndex(indice)
        self._aplicando_filtros = False

    def _on_filtro_changed(self, _index: int) -> None:
        """Re-run the search when a filter changes (ignoring programmatic changes)."""
        if self._aplicando_filtros:
            return
        self.pesquisar()

    def limpar_filtros(self) -> None:
        """Reset both Tipo/Família filters to "(Todos)" and refresh the table."""
        self._aplicando_filtros = True
        self.tipo_filter.setCurrentIndex(0)
        self.familia_filter.setCurrentIndex(0)
        self._aplicando_filtros = False
        self.pesquisar()

    def pesquisar(self) -> None:
        """Search raw materials by term, then apply the Tipo/Família filters."""
        self.status_label.clear()
        termo = self.search_input.text()

        tipo_filtro = self._filtro_atual(self.tipo_filter)
        familia_filtro = self._filtro_atual(self.familia_filter)
        try:
            with SessionLocal() as session:
                service = DefMateriaPrimaService(session)
                # The generic search is capped at 200 records.  An empty
                # search must instead use the complete active catalog, so a
                # family filter such as ORLA sees every matching reference.
                materias = (
                    service.pesquisar(termo)
                    if termo.strip()
                    else service.listar_materias_primas_ativas()
                )
        except SQLAlchemyError:
            self.status_label.setText("Nao foi possivel pesquisar as materias-primas.")
            return

        materias = self._aplicar_filtros(
            materias, tipo_filtro, familia_filtro, self.apenas_orlas
        )

        self._preencher(materias)

        if not materias:
            if tipo_filtro or familia_filtro:
                self.status_label.setText("Sem resultados para os filtros aplicados.")
            else:
                self.status_label.setText("Sem materias-primas para mostrar.")

    def _filtro_atual(self, combo: QComboBox) -> str | None:
        """Return the active filter value of a combo, or None for "(Todos)"."""
        valor = combo.currentData()
        return (valor or "").strip().upper() or None

    @classmethod
    def _aplicar_filtros(
        cls,
        materias: list[DefMateriaPrimaResumo],
        tipo_filtro: str | None,
        familia_filtro: str | None,
        apenas_orlas: bool,
    ) -> list[DefMateriaPrimaResumo]:
        """Apply the dialog filters to the complete catalog result set."""
        if apenas_orlas:
            return [
                materia
                for materia in materias
                if (materia.ref_le or "").strip().upper().startswith("ORL")
                or cls._corresponde(familia_materia_prima(materia), "ORLA")
                or cls._corresponde(tipo_materia_prima(materia), "ORLA")
            ]

        if tipo_filtro:
            materias = [
                materia
                for materia in materias
                if cls._corresponde(tipo_materia_prima(materia), tipo_filtro)
            ]
        if familia_filtro:
            materias = [
                materia
                for materia in materias
                if cls._corresponde(familia_materia_prima(materia), familia_filtro)
            ]
        return materias

    @staticmethod
    def _corresponde(valor, filtro: str) -> bool:
        """Match a material's type/family against a filter (case/plural tolerant)."""
        texto = (valor or "").strip().upper()
        if not texto:
            return False

        return texto == filtro or texto.startswith(filtro) or filtro.startswith(texto)

    def _preencher(self, materias: list[DefMateriaPrimaResumo]) -> None:
        """Fill the table with raw materials."""
        self._materias_by_row = {}
        self.table.setSortingEnabled(False)  # ordenar a meio do enchimento baralha as linhas
        self.table.setRowCount(len(materias))

        for row_index, materia in enumerate(materias):
            self._materias_by_row[row_index] = materia
            values = [
                materia.ref_le or "",
                materia.descricao or "",
                materia.unidade or "",
                format_currency(materia.preco_tabela),
                formatar_percentagem(normalize_percentagem_humana(materia.margem)),
                formatar_percentagem(normalize_percentagem_humana(materia.desconto)),
                format_currency(materia.preco_liquido),
                formatar_percentagem(
                    materia.desperdicio_percentagem
                ),
                tipo_materia_prima(materia) or "",
                familia_materia_prima(materia) or "",
                coresp_orla_0_4(materia) or "",
                coresp_orla_1_0(materia) or "",
                format_quantity(materia.comprimento),
                format_quantity(materia.largura),
                format_quantity(materia.espessura),
                "Sim" if materia.ativo else "Não",
            ]

            numeros = {
                3: materia.preco_tabela,
                4: materia.margem,
                5: materia.desconto,
                6: materia.preco_liquido,
                7: materia.desperdicio_percentagem,
                12: materia.comprimento,
                13: materia.largura,
                14: materia.espessura,
            }
            for column_index, value in enumerate(values):
                item = _ItemOrdenavel(criar_item_tabela(value))
                if column_index in numeros:
                    item.setData(_CHAVE_ORDEM, float(numeros[column_index] or 0))
                item.setData(Qt.ItemDataRole.UserRole, row_index)
                self.table.setItem(row_index, column_index, item)
        self.table.setSortingEnabled(True)

    def _get_selected(self) -> DefMateriaPrimaResumo | None:
        """Return the selected raw material."""
        item = self.table.item(self.table.currentRow(), 0)
        if item is None:
            return None

        # com a tabela ordenada a linha à vista já não é a da lista: vale o índice guardado no item
        return self._materias_by_row.get(item.data(Qt.ItemDataRole.UserRole))

    def _selecionar(self) -> None:
        """Confirm the selection and close the dialog."""
        materia = self._get_selected()
        if materia is None:
            self.status_label.setText("Selecione uma materia-prima.")
            return

        self.selected_materia = materia
        self.accept()

    def _handle_double_click(self, row: int, _column: int) -> None:
        """Select a raw material when the user double-clicks its row."""
        self.table.selectRow(row)
        self._selecionar()
