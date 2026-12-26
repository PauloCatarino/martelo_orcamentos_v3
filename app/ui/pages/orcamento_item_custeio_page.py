"""Budget item costing page."""

from __future__ import annotations

from app.domain.perfis_correr import usa_selecao_comprimento, ordenar_perfis, descricao_comprimento, comprimento_positivo

import re
from collections.abc import Callable
from dataclasses import replace
from decimal import Decimal, InvalidOperation

from PySide6.QtCore import Qt, QTimer, QSize, QEvent
from PySide6.QtGui import QColor, QFont, QGuiApplication, QIcon, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemDelegate,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QSplitter,
    QStyle,
    QStyleOptionViewItem,
    QStyledItemDelegate,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import SessionLocal
from app.domain.colar_excel import parse_bloco_medidas_excel
from app.domain.custos import eh_unidade_ml, fator_desperdicio
from app.domain.medidas import (
    construir_contexto_item,
    normalizar_numero,
    normalizar_variaveis_medida,
)
from app.domain.orla_types import ORLA_FINA, ORLA_GROSSA
from app.domain.orlas import digitos_orla
from app.domain.quantidades import (
    LinhaQuantidade,
    ResultadoQuantidade,
    calcular_quantidades,
    formatar_cadeia,
)
from app.domain.custeio_colapso import (
    descendentes_por_composta,
    eh_ferragem_auto,
    ferragens_associadas_por_peca,
    resumo_composta,
)
from app.domain.custeio_linha_types import (
    DIVISAO_INDEPENDENTE,
    FERRAGEM,
    OPERACAO_MANUAL,
    PECA,
    PECA_COMPOSTA,
    SEPARADOR,
    get_custeio_linha_type_label,
    normalize_custeio_linha_type,
)
from app.domain.valueset_compat import opcoes_valueset_compativeis
from app.domain.custo_producao import (
    escolher_tarifa,
    preco_peca_escalao,
    selecionar_escalao_area,
)
from app.domain.producao_types import (
    TIPO_PRODUCAO_SERIE,
    TIPO_PRODUCAO_STD,
    normalize_tipo_producao,
    tipo_producao_efetivo,
)
from app.domain.custeio_simplificado import (
    MODALIDADE_CUSTEIO_SIMPLIFICADO,
    ORLAGEM_SIMPLIFICADA_LASER,
    ORLAGEM_SIMPLIFICADA_PUR,
)
from app.domain.numeros import (
    formatar_percentagem,
    mensagem_milhar_ambiguo,
    milhar_ambiguo,
)
from app.domain.peca_funcao_types import PECA_FUNCAO_LABELS
from app.domain.peca_biblioteca import texto_biblioteca_peca
from app.domain.peca_types import COMPOSTA
from app.repositories.def_peca_repository import DefPecaResumo
from app.repositories.def_peca_operacao_repository import DefPecaOperacaoResumo
from app.repositories.orcamento_item_custeio_linha_repository import (
    OrcamentoItemCusteioLinhaResumo,
)
from app.repositories.orcamento_item_repository import OrcamentoItemResumo
from app.services.orcamento_item_custeio_linha_service import (
    NAO_MEXER,
    ClipboardCusteio,
    EntradasCusteioInvalidas,
    ErroEntradaCusteio,
    OperacaoLocalData,
    OrcamentoItemCusteioLinhaService,
)
from app.services.def_maquina_escalao_area_service import DefMaquinaEscalaoAreaService
from app.services.def_maquina_service import DefMaquinaService
from app.domain.modulo_imagem import (
    copiar_imagem_para_pasta,
    tooltip_imagem_html,
)
from app.services.def_modulo_service import DefModuloService
from app.services.system_setting_service import SystemSettingService
from app.services.def_peca_service import DefPecaService
from app.services.def_peca_user_pref_service import (
    SEM_PREFERENCIAS,
    DefPecaUserPrefService,
)
from app.services.def_operacao_service import DefOperacaoService
from app.services.orcamento_item_service import OrcamentoItemService
from app.services.orcamento_historico_service import OrcamentoHistoricoService
from app.services.custeio_supervisor import (
    CRITICO,
    ORIGEM_OPERACOES,
    ORIGEM_RESOLVER_MATERIAL,
    PAGINA_MAQUINAS_TARIFAS,
    PAGINA_MATERIAS_PRIMAS,
    alvo_de_chave,
    diagnosticar_observacoes,
    origem_resolver_material,
    pagina_de_chave,
    tem_erro_grave,
)
from app.core import diario_bordo
from app.core.session import app_session
from app.ui.dialogs.custeio_supervisor_dialog import CusteioSupervisorDialog
from app.ui.dialogs.diferencas_valueset_custeio_dialog import (
    DiferencasValuesetCusteioDialog,
)
from app.ui.dialogs.custeio_linha_acabamento_dialog import CusteioLinhaAcabamentoDialog
from app.ui.dialogs.guardar_modulo_dialog import (
    GuardarModuloDialog,
    GuardarModuloDialogData,
)
from app.ui.dialogs.importar_modulo_dialog import ImportarModuloDialog
from app.ui.dialogs.custeio_linha_material_dialog import CusteioLinhaMaterialDialog
from app.ui.widgets.combo_sem_scroll import ComboSemScroll
from app.ui.helpers.erros import mensagem_erro_bd
from app.ui.dialogs.materia_prima_picker_dialog import MateriaPrimaPickerDialog
from app.ui.dialogs.operacao_manual_dialog import OperacaoManualDialog
from app.ui.dialogs.custeio_linha_operacoes_dialog import CusteioLinhaOperacoesDialog
from app.ui.dialogs.custeio_operacoes_auditoria_dialog import (
    CusteioOperacoesAuditoriaDialog,
)
from app.ui.dialogs.def_peca_operacao_dialog import (
    DefPecaOperacaoDialog,
    DefPecaOperacaoDialogData,
)
from app.ui.pages.orcamento_item_valueset_page import OrcamentoItemValuesetPage
from app.ui import tema
from app.ui.tema import (
    BEGE_AREIA,
    COLUNAS_REALCE_COMPOSTA,
    PLACA_INTEIRA_FUNDO,
    PLACA_INTEIRA_TEXTO,
    cor_zebra,
    estilo_linha_custeio,
)
from app.ui.widgets.breadcrumb import Breadcrumb, BreadcrumbItem
from app.ui.widgets.barra_cabecalho import BarraCabecalho
from app.ui.widgets.barra_pesquisa import CampoPesquisa
from app.ui.widgets.colunas_visiveis import ligar_menu_colunas
from app.ui.widgets.icone_eliminar import (
    COR_X_NORMAL,
    COR_X_REALCE,
    icone_x_eliminar,
)
from app.ui.widgets.larguras_colunas import ligar_persistencia_larguras
from app.ui.widgets.miniatura_ferragem import (
    FERRAGEM_VISUAL_LABELS,
    criar_miniatura_ferragem,
    resolver_ferragem_visual,
)
from app.ui.widgets.ordem_grupos_biblioteca import ordenar_grupos
from app.ui.widgets.miniatura_estrutura import (
    PUXADOR,
    criar_miniatura_estrutura,
    criar_miniatura_estrutura_componentes,
    resolver_funcao_estrutural,
    tem_previsao_estrutural,
)
from app.ui.icones import decorar_barra, icone
from app.ui.widgets.table_item import criar_item_tabela
from app.utils.formatters import (
    format_eur,
    format_medida_real,
    format_mm,
    format_quantity,
)


def _clipboard_tem_bloco_medidas_multicelula() -> bool:
    """True when the system clipboard holds a multi-cell numeric Excel block."""
    bloco = parse_bloco_medidas_excel(QGuiApplication.clipboard().text())
    return bloco is not None and (len(bloco) > 1 or len(bloco[0]) > 1)


class BibliotecaPecasDelegate(QStyledItemDelegate):
    """Keep checked library pieces highlighted with an explicit visible tick."""

    def initStyleOption(  # noqa: N802 (Qt override)
        self, option: QStyleOptionViewItem, index
    ) -> None:
        super().initStyleOption(option, index)
        if (
            index.data(Qt.ItemDataRole.CheckStateRole)
            == Qt.CheckState.Checked.value
        ):
            option.state |= QStyle.StateFlag.State_Selected

    def paint(self, painter, option, index) -> None:  # noqa: N802 (Qt override)
        super().paint(painter, option, index)
        if (
            index.data(Qt.ItemDataRole.CheckStateRole)
            != Qt.CheckState.Checked.value
        ):
            return

        # Some native Windows/Qt styles paint the checked indicator as an empty
        # white square once the whole row has the selected state.  Draw a clear
        # brown tick over that native indicator so the persistent selection is
        # always visible, independently of the active platform style.
        visual = QStyleOptionViewItem(option)
        self.initStyleOption(visual, index)
        view = self.parent()
        indicador = view.style().subElementRect(
            QStyle.SubElement.SE_ItemViewItemCheckIndicator,
            visual,
            view,
        )
        painter.save()
        caneta = painter.pen()
        caneta.setColor(QColor(tema.CASTANHO_ESCURO))
        caneta.setWidth(2)
        painter.setPen(caneta)
        centro = indicador.center()
        painter.drawLine(
            indicador.left() + 3,
            centro.y(),
            centro.x() - 1,
            indicador.bottom() - 3,
        )
        painter.drawLine(
            centro.x() - 1,
            indicador.bottom() - 3,
            indicador.right() - 2,
            indicador.top() + 3,
        )
        painter.restore()


class CusteioEnterDelegate(QStyledItemDelegate):
    """Delegate that makes Enter/Tab advance within the fast-edit flow while EDITING.

    The default Enter end-edit hint varies across Qt/PySide6 versions (and the
    view's default "move down" can win), so we intercept Enter/Tab in the
    editor's eventFilter, commit + close the editor, and ask the table to advance
    to the next fast-flow editable cell — independent of the close hint.

    Ctrl+V with a MULTI-CELL numeric Excel block on a Comp/Larg cell is also
    intercepted here: with the CurrentChanged edit trigger the cell editor is
    already open when the user pastes, so without this the whole block would
    land horizontally inside one editor. A single value keeps the editor's own
    normal paste.
    """

    def eventFilter(self, editor, event) -> bool:  # noqa: N802 (Qt override)
        if (
            event.type() == QEvent.Type.KeyPress
            and event.matches(QKeySequence.StandardKey.Paste)
        ):
            tabela = self.parent()
            handler = getattr(tabela, "colar_medidas_excel_handler", None)
            coluna = tabela.currentColumn() if isinstance(tabela, QTableWidget) else -1
            header = (
                tabela.horizontalHeaderItem(coluna).text()
                if coluna >= 0 and tabela.horizontalHeaderItem(coluna) is not None
                else ""
            )
            if (
                handler is not None
                and header in ("Comp", "Larg")
                and _clipboard_tem_bloco_medidas_multicelula()
            ):
                # Close the editor WITHOUT committing its pending text; the
                # paste below rewrites the measures and reloads the table.
                self.closeEditor.emit(editor, QAbstractItemDelegate.EndEditHint.NoHint)
                handler()
                return True
        if (
            event.type() == QEvent.Type.KeyPress
            and event.key()
            in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Tab)
            and not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        ):
            self.commitData.emit(editor)
            self.closeEditor.emit(editor, QAbstractItemDelegate.EndEditHint.NoHint)
            tabela = self.parent()
            if isinstance(tabela, CusteioLinhasTable):
                tabela.avancar_celula_editavel()
            return True
        return super().eventFilter(editor, event)


class CusteioLinhasTable(QTableWidget):
    """Costing table with Excel-like editing restricted to a FAST-EDIT FLOW.

    Enter and Tab move only between the fast-flow columns (Descrição livre, QT
    mod, QT und, Comp, Larg, Esp): to the next of those that is EDITABLE on the
    row (skipping the ones read-only there — e.g. QT mod only on a division,
    Comp/Larg only on pieces), wrapping to the FIRST editable fast-flow column of
    the next row (typically "Descrição livre"), and opening its editor. Columns
    outside the flow (Fator série, Ajuste, Mat. default, Excluir*, ...) are never
    visited by Enter/Tab — they stay editable by click only. The flow is resolved
    from the header texts, so it survives a future column reordering. Driven by
    ``CusteioEnterDelegate`` while editing and by ``keyPressEvent`` when a cell is
    merely selected — both consume the event so Qt does not move down. Esc
    cancels and Shift+Tab keeps Qt's default (move left).
    """

    # Ordered set of fast-edit columns (by HEADER text, resolved to indices).
    FAST_FLOW_HEADERS = (
        "Descrição livre",
        "QT mod",
        "QT und",
        "Comp",
        "Larg",
        "Esp",
    )

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        # The delegate drives the Enter/Tab-advance behaviour while editing.
        self.setItemDelegate(CusteioEnterDelegate(self))
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setStyleSheet(tema.ESTILO_REALCE_VISTAS_DADOS + """
            QScrollBar:horizontal { height: 17px; background: #e4dbce; margin: 0; }
            QScrollBar::handle:horizontal { background: #795b42; min-width: 42px; border: 2px solid #e4dbce; border-radius: 6px; }
            QScrollBar::handle:horizontal:hover { background: #462e1c; }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
            QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }
        """)

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        """Enter/Tab on a selected (not editing) cell advances within the flow."""
        if event.key() in (
            Qt.Key.Key_Return,
            Qt.Key.Key_Enter,
            Qt.Key.Key_Tab,
        ) and not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            self.avancar_celula_editavel()
            event.accept()
            return
        super().keyPressEvent(event)

    def avancar_celula_editavel(self) -> None:
        """Open the editor of the next fast-flow editable cell."""
        proxima = self._proxima_celula_editavel(
            self.currentRow(), self.currentColumn()
        )
        if proxima is not None:
            QTimer.singleShot(0, lambda rc=proxima: self._editar_celula(*rc))

    def _colunas_fluxo_rapido(self) -> list[int]:
        """Column indices of the fast-edit flow, ordered left-to-right.

        Resolved from the header texts so it does not break if the columns are
        reordered in the future.
        """
        nomes = set(self.FAST_FLOW_HEADERS)
        indices: list[int] = []
        for col in range(self.columnCount()):
            header = self.horizontalHeaderItem(col)
            if header is not None and header.text() in nomes:
                indices.append(col)
        return indices

    def _celula_editavel(self, row: int, col: int) -> bool:
        item = self.item(row, col)
        return item is not None and bool(item.flags() & Qt.ItemFlag.ItemIsEditable)

    def _proxima_celula_editavel(self, row: int, col: int):
        """Return the next EDITABLE fast-flow cell (right in the row, then wrap).

        Only the fast-flow columns are visited; the search wraps to the first
        editable fast-flow column of the next rows.
        """
        if row < 0 or row >= self.rowCount():
            return None

        fluxo = self._colunas_fluxo_rapido()
        if not fluxo:
            return None

        # Same row: the next fast-flow column to the right that is editable here.
        for c in fluxo:
            if c > col and self._celula_editavel(row, c):
                return row, c

        # Next rows: the first editable fast-flow column.
        for r in range(row + 1, self.rowCount()):
            for c in fluxo:
                if self._celula_editavel(r, c):
                    return r, c

        return None

    def _editar_celula(self, row: int, col: int) -> None:
        """Select a cell and open its editor when it is editable."""
        if not (0 <= row < self.rowCount() and 0 <= col < self.columnCount()):
            return

        self.setCurrentCell(row, col)
        item = self.item(row, col)
        if item is not None and bool(item.flags() & Qt.ItemFlag.ItemIsEditable):
            self.editItem(item)


class OrcamentoItemCusteioPage(QWidget):
    """Page for the costing workspace of one budget item."""

    # Size of the module thumbnail shown in the "Módulo" column (phase 8U.4).
    _TAMANHO_MINIATURA_MODULO = 28
    # Slightly shorter row for the discreet separator line (phase 8V.4).
    _ALTURA_SEPARADOR = 16
    # Um botão só para as duas funções: o texto diz o que o próximo clique faz.
    _TEXTO_EXPANDIR_TUDO = "▼ Expandir tudo"
    _TEXTO_AGRUPAR_TUDO = "▶ Agrupar tudo"
    # Session-level clipboard for copy/cut of cost lines, shared across page
    # instances so lines can be pasted BETWEEN items (phase 8V.5).
    _clipboard_custeio: ClipboardCusteio | None = None

    TABLE_HEADERS = [
        # Identificacao
        "Ordem",
        "Tipo linha",
        "C\u00f3digo",
        "Descri\u00e7\u00e3o livre",
        "Def. Pe\u00e7a",
        "Descri\u00e7\u00e3o",
        "M\u00f3dulo",
        "Linha pai",
        "N\u00edvel",
        # Quantidades e medidas
        "QT mod",
        "QT und",
        "Comp",
        "Larg",
        "Esp",
        "QT total",
        "Comp real",
        "Larg real",
        "Esp real",
        "\u00c1rea m\u00b2",
        "Per\u00edmetro ML",
        # ValueSet / materia-prima
        "Chave ValueSet",
        "Prioridade",
        "Mat. default",
        "Ref LE",
        "Descri\u00e7\u00e3o no or\u00e7amento",
        "Unidade",
        "Pre\u00e7o l\u00edquido",
        "Desp %",
        "Tipo MP",
        "Fam\u00edlia",
        "Comp MP",
        "Larg MP",
        "Esp MP",
        "SPP ML und",
        "SPP ML total",
        # Orlas
        "C\u00f3digo orlas",
        "Orla 0.4",
        "Orla 1.0",
        "ML orla fina",
        "ML orla grossa",
        "Custo orla fina",
        "Custo orla grossa",
        # Acabamentos
        "Acab. face sup",
        "Acab. face inf",
        "\u00c1rea acab. sup",
        "\u00c1rea acab. inf",
        "Custo acabamento",
        # Operacoes / producao
        "M\u00e1quina",
        "Opera\u00e7\u00f5es",
        "Tempo corte",
        "Tempo orlagem",
        "Tempo CNC",
        "Tempo montagem",
        "Tempo manual",
        "Tempo setup",
        "Custo corte",
        "Orlagem simp.",
        "Custo orlagem",
        "Custo CNC",
        "Custo mont./manual",
        "Custo produ\u00e7\u00e3o",
        # Flags de inclusao
        "Excluir MP",
        "Excluir Orla",
        "Excluir Ferragem",
        "Excluir Produ\u00e7\u00e3o",
        "Excluir Acabamento",
        "Excluir MO",
        # Serie / STD
        "Tipo produ\u00e7\u00e3o",
        "Fator s\u00e9rie",
        "Observa\u00e7\u00f5es produ\u00e7\u00e3o",
        # Assistente de resolucao: botao dinamico so nas linhas com erro grave.
        "Resolver",
        # Custos
        "Custo MP",
        "Custo ferragem",
        "Custo orlas",
        "Custo acabamento",
        "Custo opera\u00e7\u00f5es",
        "Custo total",
        "Margem %",
        "Pre\u00e7o total",
        # Controlo
        "Origem",
        "Editado localmente",
        "Ativo",
    ]

    # Editable columns mapped to the cost line field they update.
    EDITABLE_COLUMNS = {
        "QT mod": "qt_mod",
        "QT und": "qt_und",
        "Comp": "comp",
        "Larg": "larg",
        "Esp": "esp",
    }

    # Cost-exclusion checkbox columns mapped to the line flag they toggle.
    # Checked = exclude that cost from custo_total; unchecked = include it.
    EXCLUSAO_COLUMNS = {
        "Excluir MP": "excluir_mp",
        "Excluir Orla": "excluir_orla",
        "Excluir Ferragem": "excluir_ferragem",
        "Excluir Produção": "excluir_producao",
        "Excluir Acabamento": "excluir_acabamento",
        "Excluir MO": "excluir_mo",
    }
    EXCLUSAO_TOOLTIP = (
        "Visto ativo = excluir este custo do cálculo. Sem visto = incluir no cálculo."
    )

    # Production times are estimates for planning only — they never enter the cost.
    TEMPO_INFORMATIVO = (
        "Minutos estimados de produção (informativo, não entra no custo)."
    )

    # Header tooltips explaining each column (the formula tooltips are per cell).
    HEADER_TOOLTIPS = {
        "Comp": "Comprimento da peça (editável; aceita expressões).",
        "Larg": "Largura da peça (editável; aceita expressões).",
        "Esp": "Espessura da peça (normalmente vem do material).",
        "QT mod": "Cadeia de quantidades (módulos × peça × componente), ex.: "
        "\"3 x 3 x 1\". Só editável na linha de divisão (nº de módulos do bloco); "
        "nas peças é read-only — a quantidade edita-se em QT und.",
        "QT und": "Quantidade por módulo/peça (editável nas peças). Na linha de "
        "divisão fica vazia (a divisão só comanda os módulos das linhas abaixo).",
        "QT total": "Quantidade total da linha = qt_mod efetivo × qt_und "
        "(× peça principal se for componente). Entra nas áreas, custos e tempos.",
        "Mat. default": "Material da linha, escolhível das opções do ValueSet do "
        "item (dropdown). Placas: troca entre materiais; Ferragens/sistemas: só a "
        "mesma família. ORLA/ACABAMENTO têm tratamento próprio.",
        "Prioridade": "Prioridade exata da opção ValueSet aplicada à linha. "
        "Atualiza ao escolher Mat. default e é preservada ao gravar módulos.",
        "Área m²": "Área por unidade da peça (Comp × Larg).",
        "Perímetro ML": "Perímetro por unidade, em metros lineares.",
        "ML orla fina": "Metros lineares de orla fina (total da linha).",
        "ML orla grossa": "Metros lineares de orla grossa (total da linha).",
        "SPP ML und": "Consumo em metro linear por unidade.",
        "SPP ML total": "Consumo em metro linear total (× QT total).",
        "Custo MP": "Custo da matéria-prima (M2): área × qt × preço × (1+desp).",
        "Custo ferragem": "Custo de ferragens à unidade (UND: Qt × preço × "
        "(1+desp)) ou de materiais ao metro linear (ML: SPP ML total × preço × "
        "(1+desp)). A fórmula no tooltip da célula adapta-se à unidade da linha.",
        "Tempo corte": "Minutos estimados de corte (informativo, não entra no custo).",
        "Tempo orlagem": "Minutos estimados de orlagem (informativo, não entra "
        "no custo).",
        "Tempo CNC": "Minutos estimados de CNC (informativo, não entra no custo).",
        "Tempo montagem": "Minutos estimados de montagem (informativo, não entra "
        "no custo). Os mesmos minutos que geram o Custo mont./manual.",
        "Tempo manual": "Minutos estimados de trabalho manual (informativo, não "
        "entra no custo). Os mesmos minutos que geram o Custo mont./manual.",
        "Tempo setup": "Minutos estimados de setup das operações (informativo, "
        "não entra no custo).",
        "Custo orla fina": "Custo da orla fina: ML × preço/ml.",
        "Custo orla grossa": "Custo da orla grossa: ML × preço/ml.",
        "Custo orlas": "Soma do custo das orlas (fina + grossa).",
        "Custo acabamento": "Custo de acabamento: área acab. × preço × (1+desp), por face.",
        "Custo corte": "Custo de corte: perímetro × qt × €/ML + qt × setup.",
        "Custo orlagem": "Custo de orlagem: preço por lado orlado (2 escalões "
        "pela medida do lado; ≤/> limite da máquina) × QT + QT × setup.",
        "Custo CNC": "Custo de CNC por escalão de área (painéis) ou por tempo (ferragens).",
        "Custo mont./manual": "Montagem/manual: (tempo / 60) × custo/hora da máquina.",
        "Custo produção": "Soma da produção (corte + orlagem + CNC + mont./manual) "
        "× fator série (quando definido).",
        "Custo total": "Soma dos custos da linha, respeitando os checks Excluir.",
        "Tipo produção": "Tipo de produção usado nos custos da linha (STD ou "
        "SERIE). Vem do padrão da versão ou da exceção do item — muda-se na "
        "página de Items.",
        "Fator série": "Fator manual que multiplica APENAS o custo de produção "
        "da linha (vazio = 1,00; ex.: 0,90).",
        "Editado localmente": "Sim quando o material/acabamento foi editado na linha.",
    }

    def __init__(
        self,
        item: OrcamentoItemResumo,
        orcamento_codigo: str | None = None,
        orcamento_versao_id: int | None = None,
        on_back: Callable[[], None] | None = None,
        on_navegar_menu: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__()

        self.item_id = item.id
        self.item = item
        self.orcamento_codigo = orcamento_codigo
        self.orcamento_versao_id = orcamento_versao_id
        self.on_back = on_back
        # Assistente de resolução (Fase 2): leva o utilizador a um menu externo
        # (Matérias-Primas, Máquinas/Tarifas, …). None => sem saltos externos.
        self._on_navegar_menu = on_navegar_menu
        #: linha_id -> "CNC 5 Eixos" para as linhas de operacao manual, para
        #: a coluna "Def. Peca" nao ficar so com OPERACAO_MANUAL repetido.
        self._operacoes_manuais: dict[int, str] = {}
        self._biblioteca_pecas: list[DefPecaResumo] = []
        self._prefs_biblioteca = SEM_PREFERENCIAS
        self._selecionados: set[int] = set()
        self._custeio_by_row: dict[int, OrcamentoItemCusteioLinhaResumo] = {}
        # Composite pieces are collapsed by default; this set holds the line ids
        # the user has expanded (kept across reloads so an edit doesn't re-hide).
        self._compostas_expandidas: set[int] = set()
        self._descendentes_composta: dict[int, list[int]] = {}
        self._ferragens_associadas_por_peca: dict[int, list[int]] = {}
        # Line id under the floating "✕ delete" button (hover over a hardware row).
        self._x_ferragem_target_id: int | None = None
        self._erros_entrada: list[ErroEntradaCusteio] = []
        # Medidas válidas mas sem valor (H/L/P de um item sem medidas, HM/LM/PM
        # de uma divisão ainda por preencher): assinaladas a âmbar, sem bloquear.
        self._avisos_medidas: list[ErroEntradaCusteio] = []
        self._quantidades_por_linha: dict[int, ResultadoQuantidade] = {}
        self._valueset_opcoes: list = []
        self._chave_tipos: dict[str, str | None] = {}
        self._carregando_tabela = False
        self._tipo_producao_default = TIPO_PRODUCAO_STD
        self._maquinas_por_codigo: dict = {}
        self._maquinas_por_id: dict = {}
        self._escaloes_por_maquina: dict = {}

        self.breadcrumb = Breadcrumb(self._build_breadcrumb_items())
        self.cabecalho = BarraCabecalho(self._titulo_cabecalho())

        self.back_button = QPushButton("Voltar aos Items")

        self.back_button.setIcon(icone("acao_voltar"))

        self.back_button.setToolTip("Voltar à lista de items deste orçamento.")
        self.back_button.clicked.connect(self._handle_back)

        self.refresh_button = QPushButton("Atualizar")
        self.refresh_button.clicked.connect(self.atualizar_geral)

        self.refresh_library_piece_button = QPushButton("Atualizar peça da biblioteca")
        self.refresh_library_piece_button.setToolTip(
            "Atualiza explicitamente a peça selecionada e os seus associados "
            "a partir do catálogo. As medidas e quantidades da peça no orçamento "
            "são mantidas."
        )
        self.refresh_library_piece_button.setEnabled(False)
        self.refresh_library_piece_button.clicked.connect(
            self.atualizar_peca_da_biblioteca
        )

        self.operacoes_peca_button = QPushButton("Operações da peça…")
        self.operacoes_peca_button.setToolTip(
            "Mostra as operações efetivas dentro da peça selecionada, sem criar "
            "linhas adicionais no custeio."
        )
        self.operacoes_peca_button.setEnabled(False)
        self.operacoes_peca_button.clicked.connect(self.abrir_operacoes_da_linha)

        self.auditar_operacoes_button = QPushButton("Auditar operações")
        self.auditar_operacoes_button.setToolTip(
            "Analisa todas as peças e ferragens deste item e destaca linhas sem "
            "operações ou com custo de produção vazio/zero. Não altera o orçamento."
        )
        self.auditar_operacoes_button.clicked.connect(self.auditar_operacoes_do_item)

        self.producao_label = QLabel("")
        self.producao_label.setObjectName("orcamentoItemCusteioProducao")
        self.producao_label.setToolTip(
            "Tipo de produção do item (padrão da versão ou exceção do item). "
            "A alteração faz-se na página de Items do orçamento."
        )
        self.modalidade_label = QLabel("")
        self.modalidade_label.setObjectName("orcamentoItemCusteioModalidade")
        self.opcoes_simplificado_button = QPushButton("Opções Simplificado")
        self.opcoes_simplificado_button.setToolTip(
            "Urgência (valor único por item, escolhido pelo escalão) e acréscimo "
            "por peça sem listagem Excel, aplicados no fim do custo do item."
        )
        self.opcoes_simplificado_button.clicked.connect(self._abrir_opcoes_simplificado)

        self.colar_medidas_excel_button = QPushButton("Colar Medidas Excel")
        self.colar_medidas_excel_button.setToolTip(
            "Copie no Excel uma coluna de medidas (Comp) ou duas colunas "
            "contíguas (Comp e Larg), selecione a primeira célula Comp/Larg "
            "no custeio e clique aqui. Também pode usar Ctrl+V."
        )
        self.colar_medidas_excel_button.clicked.connect(
            self.colar_medidas_excel_com_aviso
        )

        # Recalcular Medidas is part of the full Atualizar pipeline below, so
        # users have one clear action for refreshing measures and all costs.

        self.insert_division_button = QPushButton("Inserir Divis\u00e3o")
        self.insert_division_button.clicked.connect(self.inserir_divisao)

        # Um bot\u00e3o s\u00f3, com as duas fun\u00e7\u00f5es: abre tudo, e no clique seguinte
        # agrupa tudo. O texto diz sempre o que o PR\u00d3XIMO clique vai fazer.
        self.expandir_tudo_button = QPushButton(self._TEXTO_EXPANDIR_TUDO)
        self.expandir_tudo_button.clicked.connect(self.alternar_expandir_tudo)

        # The library visibility toggle is kept beside the splitter so it stays
        # available even after the collapsible panel is hidden.
        self.import_module_button = QPushButton("Importar M\u00f3dulo")
        self.import_module_button.setToolTip(
            "Importa um m\u00f3dulo guardado para o fim do custeio deste item "
            "(a estrutura re-avalia contra as vari\u00e1veis e o material do item)."
        )
        self.import_module_button.clicked.connect(self.importar_modulo)

        # Save the selected costing lines as a reusable module (phase 8U.1):
        # only the parametric structure (no material/price). Enabled on selection.
        self.guardar_modulo_button = QPushButton("Guardar como Módulo")
        self.guardar_modulo_button.setToolTip(
            "Guarda as linhas selecionadas como um módulo reutilizável (só a "
            "estrutura — peças, divisões, fórmulas, chave ValueSet e orlas; "
            "sem material nem preço)."
        )
        self.guardar_modulo_button.setEnabled(False)
        self.guardar_modulo_button.clicked.connect(self.guardar_como_modulo)

        # Highlighted, read-only reference price the item carries to the items
        # list (produced cost, unit price and total). Updated on load/Atualizar.
        self.preco_item_label = QLabel("")
        self.preco_item_label.setObjectName("orcamentoItemCusteioPrecoBox")
        self.preco_item_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.preco_item_label.setStyleSheet(
            "QLabel#orcamentoItemCusteioPrecoBox {"
            " border: 1px solid #6c7a89; border-radius: 4px;"
            " padding: 4px 10px; font-weight: bold;"
            " background: #eef3f8; }"
        )

        actions_layout = QHBoxLayout()
        actions_layout.addWidget(self.back_button)
        actions_layout.addWidget(self.refresh_button)
        actions_layout.addWidget(self.refresh_library_piece_button)
        actions_layout.addWidget(self.operacoes_peca_button)
        actions_layout.addWidget(self.auditar_operacoes_button)
        actions_layout.addWidget(self.producao_label)
        actions_layout.addWidget(self.modalidade_label)
        actions_layout.addWidget(self.opcoes_simplificado_button)
        actions_layout.addWidget(self.colar_medidas_excel_button)
        actions_layout.addWidget(self.insert_division_button)
        actions_layout.addWidget(self.expandir_tudo_button)
        actions_layout.addSpacing(12)
        actions_layout.addWidget(self.import_module_button)
        actions_layout.addWidget(self.guardar_modulo_button)
        actions_layout.addStretch()
        # Os icones vem do TEXTO de cada botao (ver app/ui/icones.py): a
        # mesma acao fica com a mesma cara em todas as paginas.
        decorar_barra(actions_layout)
        actions_layout.addWidget(self.preco_item_label)

        self.status_label = QLabel("")
        self.status_label.setObjectName("orcamentoItemCusteioStatus")

        # Auto-hide state for the parts library panel (phase 8V.2).
        self._biblioteca_visivel = True
        self._biblioteca_sizes: list[int] | None = None
        self._biblioteca_pressed_states: dict[int, Qt.CheckState] = {}
        # Leaves per piece id: a favorite piece has a twin leaf in the
        # Favoritos group whose check state is kept in sync with the original.
        self._biblioteca_folhas_por_peca: dict[int, list[QTreeWidgetItem]] = {}
        # The toggle_biblioteca_button now lives in the library header rather
        # than the old actions_layout.addWidget(self.toggle_biblioteca_button)
        # toolbar slot, keeping the costing bar focused on actions.
        self.library_panel = self._create_library_panel()

        self.table = CusteioLinhasTable(0, len(self.TABLE_HEADERS))
        self.table.setHorizontalHeaderLabels(self.TABLE_HEADERS)
        # O delegate usa este handler para colar blocos Comp/Larg do Excel
        # mesmo com o editor da célula aberto (edição rápida CurrentChanged).
        self.table.colar_medidas_excel_handler = self._colar_medidas_do_excel
        for column_index, header in enumerate(self.TABLE_HEADERS):
            header_item = self.table.horizontalHeaderItem(column_index)
            if header_item is None:
                continue
            if header in self.EXCLUSAO_COLUMNS:
                header_item.setToolTip(self.EXCLUSAO_TOOLTIP)
            elif header in self.HEADER_TOOLTIPS:
                header_item.setToolTip(self.HEADER_TOOLTIPS[header])
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setMouseTracking(True)

        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
        # Fast (Excel-like) editing: one click / typing enters edit; read-only
        # cells stay blocked (they have no ItemIsEditable flag).
        self.table.setEditTriggers(
            QTableWidget.EditTrigger.CurrentChanged
            | QTableWidget.EditTrigger.SelectedClicked
            | QTableWidget.EditTrigger.DoubleClicked
            | QTableWidget.EditTrigger.EditKeyPressed
            | QTableWidget.EditTrigger.AnyKeyPressed
        )
        # Excel-like resizable columns: the user can drag the column borders.
        # Initial widths are seeded once from the content (see _preencher_tabela).
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )
        self.table.horizontalHeader().setStretchLastSection(False)
        # Small thumbnails in the "Módulo" column (phase 8U.4).
        self.table.setIconSize(QSize(self._TAMANHO_MINIATURA_MODULO, self._TAMANHO_MINIATURA_MODULO))
        self._larguras_iniciais_aplicadas = False
        self.table.cellChanged.connect(self._on_cell_changed_sinal)
        self.table.cellClicked.connect(self._on_cell_clicked_composta)
        self.table.itemSelectionChanged.connect(self._atualizar_botao_modulo)
        self.table.itemSelectionChanged.connect(self._atualizar_botao_biblioteca)
        self.table.itemSelectionChanged.connect(self._atualizar_botao_operacoes)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._menu_contexto_material)
        self._instalar_botao_apagar_ferragem()
        self._instalar_atalhos_clipboard()
        # Restaura larguras guardadas; se restaurou, salta o seed por conteúdo.
        if ligar_persistencia_larguras(self.table, "orcamento_item_custeio"):
            self._larguras_iniciais_aplicadas = True
        ligar_menu_colunas(
            self.table,
            "orcamento_item_custeio",
            ocultas_por_defeito=(
                "C\u00f3digo",
                "Descri\u00e7\u00e3o",
                "Chave ValueSet",
                "Prioridade",
            ),
        )

        lines_layout = QVBoxLayout()
        lines_title = QLabel("Linhas de custeio do item")
        lines_title.setObjectName("orcamentoItemCusteioLinesTitle")
        lines_layout.addWidget(lines_title)
        lines_layout.addWidget(self.table, stretch=1)

        center_widget = QWidget()
        center_widget.setLayout(lines_layout)

        # Resizable split between the parts library (left) and the lines table
        # (right): the user can drag the handle to widen the library.
        self.workspace_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.workspace_splitter.addWidget(self.library_panel)
        self.workspace_splitter.addWidget(center_widget)
        self.workspace_splitter.setStretchFactor(0, 0)
        self.workspace_splitter.setStretchFactor(1, 1)
        self.workspace_splitter.setSizes([320, 1000])

        workspace_layout = QHBoxLayout()
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(4)
        # Keep the arrow outside the collapsible panel so it remains available
        # to restore the library after it has been hidden.
        workspace_layout.addWidget(
            self.toggle_biblioteca_button,
            alignment=Qt.AlignmentFlag.AlignTop,
        )
        workspace_layout.addWidget(self.workspace_splitter)

        custeio_tab = QWidget()
        custeio_tab.setLayout(workspace_layout)

        self.valueset_page = OrcamentoItemValuesetPage(item.id)
        self.tabs = QTabWidget()
        self.tabs.addTab(custeio_tab, "Custeio")
        self.tabs.addTab(self.valueset_page, "ValueSet")
        # Ao voltar do ValueSet para o Custeio, avisar se ficaram materiais por
        # levar para as linhas. Guarda-se a assinatura do que o utilizador já
        # dispensou, para não voltar a perguntar o mesmo a cada mudança de
        # separador.
        self._divergencias_dispensadas: frozenset | None = None
        self._separador_anterior = self.tabs.currentIndex()
        self.tabs.currentChanged.connect(self._on_separador_mudou)
        self.valueset_page.pedido_rever_diferencas.connect(
            self._on_pedido_rever_diferencas
        )

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(6)
        layout.addWidget(self.breadcrumb)
        layout.addWidget(self.cabecalho)
        layout.addLayout(actions_layout)
        layout.addWidget(self.status_label)
        layout.addWidget(self.tabs, stretch=1)

        self.setLayout(layout)
        self._update_item_info()
        self.carregar()
        # A new item without ValueSet opens directly on the ValueSet tab, so
        # the user fills the materials before inserting pieces.
        if not getattr(self, "_valueset_opcoes", None):
            self._abrir_separador_valueset(
                "O ValueSet do item está vazio: preencha os materiais e "
                "ferragens neste separador antes de inserir peças no custeio."
            )

    def carregar(self) -> None:
        """Reload the item data, its costing lines and the parts library."""
        self.status_label.clear()
        self._carregar_biblioteca()

        try:
            with SessionLocal() as session:
                item_service = OrcamentoItemService(session)
                item = item_service.get_item_by_id(self.item_id)
                if item is None:
                    self.status_label.setText("Item selecionado nao foi encontrado.")
                    self.table.setRowCount(0)
                    return

                tipo_default = item_service.get_tipo_producao_default(
                    item.orcamento_versao_id
                )
                custeio_service = OrcamentoItemCusteioLinhaService(session)
                linhas = custeio_service.listar_linhas_do_item(self.item_id)
                self._operacoes_manuais = custeio_service.operacoes_das_linhas_manuais(
                    self.item_id
                )
                erros_entrada = custeio_service.validar_entradas_do_item(self.item_id)
                avisos_medidas = custeio_service.medidas_sem_valor_do_item(
                    self.item_id
                )
                # Cache the item ValueSet options + key types once, for the
                # per-row 'Mat. default' dropdown (filtered by compatibility).
                self._valueset_opcoes = custeio_service.opcoes_valueset_do_item(
                    self.item_id
                )
                self._chave_tipos = custeio_service.tipos_das_chaves()
                self._modos_perfil = {
                    peca.id: peca.selecao_perfil
                    for peca in DefPecaService(session).listar_pecas()
                }
                self._carregar_tarifas_maquinas(session)
                self._funcoes_estruturais_por_peca = {
                    peca.id: peca.funcao
                    for peca in DefPecaService(session).listar_pecas()
                }
        except SQLAlchemyError:
            self.status_label.setText("Nao foi possivel carregar o custeio do item.")
            return

        self.item = item
        self._tipo_producao_default = tipo_default
        self._update_item_info()
        self._atualizar_producao_label()
        self._atualizar_modalidade_custeio()
        self._preencher_tabela(linhas)
        self._erros_entrada = erros_entrada
        self._avisos_medidas = avisos_medidas
        self._aplicar_avisos_medidas()
        self._aplicar_erros_entrada()

        if self._erros_entrada:
            self.preco_item_label.setText(
                "Preço bloqueado: corrija as entradas assinaladas no custeio."
            )
            self.preco_item_label.setToolTip(
                "O preço não é recalculado enquanto existirem medidas ou "
                "quantidades inválidas."
            )
            self.status_label.setText(self._resumo_erros_entrada())
        else:
            self._atualizar_caixa_preco()
            if self._avisos_medidas:
                self.status_label.setText(self._resumo_avisos_medidas())

        if not linhas:
            self.status_label.setText("Sem linhas de custeio para este item.")

    def _atualizar_caixa_preco(self) -> None:
        """A primeira consulta não grava. Recalcular só depois de mudar os blocos."""
        versao_id = self.item.orcamento_versao_id
        try:
            with SessionLocal() as session:
                service = OrcamentoItemService(session)
                from app.services.orcamento_item_service import PrecoItemResult
                from app.services.orcamento_passos_service import bloqueio_3d
                margens = service.get_margens_versao(versao_id)
                blocos = service.get_blocos_custo_por_item(versao_id).get(self.item_id)
                atual = (self.item_id, blocos, self.item.quantidade, self.item.ajuste_eur)
                if (getattr(self, "_ultima_base_preco", atual) != atual
                        and not bloqueio_3d(session, versao_id)):
                    resultado = service.recalcular_preco_item(self.item_id)
                else:
                    resultado = PrecoItemResult(
                        custo_produzido=blocos.custo_produzido if blocos else Decimal("0"),
                        preco_unitario=self.item.preco_unitario,
                        preco_total=self.item.preco_total,
                    )
                self._ultima_base_preco = atual
        except (SQLAlchemyError, ValueError):
            self.preco_item_label.setText("Preço do item indisponível.")
            self.preco_item_label.setToolTip("")
            return

        self.preco_item_label.setText(
            f"Custo produzido: {format_eur(resultado.custo_produzido)}"
            f"   |   Preço unitário: {format_eur(resultado.preco_unitario)}"
            f"   |   Preço total (×qt): {format_eur(resultado.preco_total)}"
        )
        self.preco_item_label.setToolTip(
            self._tooltip_preco_item(resultado, margens, blocos)
        )

    def _tooltip_preco_item(self, resultado, margens, blocos) -> str:
        """3-block tooltip with the item price formula and the version margins."""
        if blocos is None:
            return (
                "Preço manual do item (sem linhas de custeio).\n"
                "O preço unitário e total vêm do valor introduzido no item; "
                "o custo produzido é 0."
            )

        def pct(valor) -> str:
            return (formatar_percentagem(valor) or "0%").replace(".", ",")

        substituicao = (
            f"= [{format_eur(blocos.bloco_mp)}×(1+{pct(margens.margem_mp_pct)}) + "
            f"{format_eur(blocos.bloco_producao)}×"
            f"(1+{pct(margens.margem_mao_obra_pct)}) + "
            f"{format_eur(blocos.bloco_acabamento)}×"
            f"(1+{pct(margens.margem_acabamentos_pct)})] "
            f"× (1+{pct(margens.custos_administrativos_pct)} admin) "
            f"× (1+{pct(margens.margem_lucro_pct)} lucro) "
            f"+ ajuste {format_eur(self.item.ajuste_eur)} "
            f"→ unitário {format_eur(resultado.preco_unitario)} × qt "
            f"{format_quantity(self.item.quantidade)} = "
            f"{format_eur(resultado.preco_total)}"
        )
        return self._tooltip_3(
            "Preço de referência do item, calculado dos blocos de custo com as "
            "margens da versão (o valor que o item leva para a lista de items).",
            "Preço = [MP×(1+m.MP) + Prod×(1+m.MO) + Acab×(1+m.Acab)] × (1+admin) "
            "× (1+lucro) + ajuste",
            substituicao,
        )

    def _carregar_tarifas_maquinas(self, session) -> None:
        """Cache the active machines (and CNC tiers) for the tariff tooltips."""
        maquinas = DefMaquinaService(session).listar_maquinas_ativas()
        self._maquinas_por_codigo = {m.codigo: m for m in maquinas}
        self._maquinas_por_id = {m.id: m for m in maquinas}
        escalao_service = DefMaquinaEscalaoAreaService(session)
        self._escaloes_por_maquina = {
            m.id: escalao_service.listar_escaloes_ativos_da_maquina(m.id)
            for m in maquinas
            if (m.tipo or "").upper() == "CNC"
        }

    def _atualizar_producao_label(self) -> None:
        """Refresh the read-only production type label next to Atualizar."""
        excecao = normalize_tipo_producao(self.item.tipo_producao) is not None
        efetivo = tipo_producao_efetivo(
            self.item.tipo_producao, self._tipo_producao_default
        )
        origem = "exceção" if excecao else "padrão"
        self.producao_label.setText(f"Produção: {efetivo} ({origem})")

    # Lembrete da linha supervisor em Simplificado (peças soltas): mostrado
    # sempre que nenhuma ação acabou de escrever uma mensagem mais recente.
    AVISO_SIMPLIFICADO_MEDIDAS = (
        "Custeio Simplificado (peças soltas): copie no Excel uma coluna (Comp) "
        "ou duas colunas contíguas (Comp/Larg), selecione a primeira célula Comp "
        "e use Ctrl+V ou Colar Medidas Excel."
    )

    def _atualizar_modalidade_custeio(self) -> None:
        """Show the independent costing mode and the restricted options menu."""
        simplificado = self.item.modalidade_custeio == MODALIDADE_CUSTEIO_SIMPLIFICADO
        self.modalidade_label.setText(
            "Custeio: Simplificado" if simplificado else "Custeio: Standard"
        )
        self.opcoes_simplificado_button.setVisible(simplificado)
        self.colar_medidas_excel_button.setVisible(simplificado)
        # Supervisor: em Simplificado, com a linha de estado livre, lembra que
        # as medidas são escritas em números (variáveis suprimidas).
        if simplificado and not self.status_label.text():
            self.status_label.setText(self.AVISO_SIMPLIFICADO_MEDIDAS)
        elif not simplificado and self.status_label.text() == self.AVISO_SIMPLIFICADO_MEDIDAS:
            self.status_label.setText("")

    def _abrir_opcoes_simplificado(self) -> None:
        """Small per-item menu, only available in Simplificado mode."""
        menu = QMenu(self)
        urgente = menu.addAction("Urgente")
        urgente.setCheckable(True)
        urgente.setChecked(bool(self.item.simplificado_urgente))
        sem_excel = menu.addAction("Sem listagem Excel (+ €0,10/peça)")
        sem_excel.setCheckable(True)
        sem_excel.setChecked(bool(self.item.simplificado_sem_excel))
        escolha = menu.exec(self.opcoes_simplificado_button.mapToGlobal(self.opcoes_simplificado_button.rect().bottomLeft()))
        if escolha is None:
            return
        novo_urgente = urgente.isChecked()
        novo_sem_excel = sem_excel.isChecked()
        try:
            with SessionLocal() as session:
                OrcamentoItemService(session).definir_opcoes_simplificado_item(
                    self.item_id, urgente=novo_urgente, sem_excel=novo_sem_excel
                )
                self._recalcular_item_completo(OrcamentoItemCusteioLinhaService(session))
                OrcamentoItemService(session).recalcular_preco_item(self.item_id)
                session.commit()
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível guardar as opções Simplificado.")
            return
        self.carregar()
        self.status_label.setText("Opções Simplificado atualizadas.")

    def recalcular_medidas(self) -> None:
        """Recompute quantities, real measures, area and perimeter of the item."""
        try:
            with SessionLocal() as session:
                OrcamentoItemCusteioLinhaService(session).recalcular_medidas_do_item(
                    self.item_id
                )
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível recalcular as medidas.")
            return

        self.carregar()
        self.status_label.setText("Medidas recalculadas.")

    def atualizar_geral(self) -> None:
        """Main refresh: recompute measures and orlas, then reload the table."""
        excessos_material = []
        avisos_observacoes = []
        try:
            with SessionLocal() as session:
                service = OrcamentoItemCusteioLinhaService(session)
                self._recalcular_item_completo(service)
                linhas = service.listar_linhas_ativas_do_item(self.item_id)
                excessos_material = self._recolher_excessos_material(linhas)
                avisos_observacoes = self._recolher_avisos_observacoes(linhas)
        except EntradasCusteioInvalidas as error:
            self.carregar()
            self.status_label.setText(str(error))
            return
        except (SQLAlchemyError, ValueError):
            self.carregar()
            self.status_label.setText("Não foi possível atualizar o item.")
            return

        self.carregar()
        self.status_label.setText(
            "Item atualizado (medidas, orlas, custos parciais e custo total "
            "recalculados)."
        )
        if excessos_material:
            rever = self._mostrar_excessos_material(excessos_material)
            if rever:
                self._selecionar_linha_excedida(excessos_material[0])
                self.status_label.setText(
                    f"{len(excessos_material)} linha(s) excedem o formato do "
                    "material. Reveja as medidas ou fórmulas de origem."
                )
            else:
                self.status_label.setText(
                    f"Item atualizado com {len(excessos_material)} aviso(s) de "
                    "dimensão mantido(s)."
                )

        if avisos_observacoes:
            self._avisar_observacoes_producao(avisos_observacoes)

    # --- Avisos escritos na coluna "Observações produção" --------------------
    #
    # Essa coluna é a última da tabela e fica muito à direita: o utilizador tem
    # de a ir procurar, e quando não o faz perde avisos que mexem no preço. Foi
    # o que aconteceu no 260881_01 — a linha dos pés dizia lá que a regra da
    # quantidade tinha sido ignorada, e ninguém viu. Agora o «Atualizar» traz
    # esses avisos à frente.

    @staticmethod
    def _recolher_avisos_observacoes(linhas) -> list:
        """Classificar as observações de produção que mexem no custo."""
        avisos = []
        for linha in linhas:
            diagnosticos = diagnosticar_observacoes(linha.observacoes)
            if diagnosticos:
                avisos.append((linha, diagnosticos))
        return avisos

    def _avisar_observacoes_producao(self, avisos: list) -> None:
        """Mostrar num só sítio o que ficou escrito nas observações de produção."""
        graves = [
            (linha, diagnosticos)
            for linha, diagnosticos in avisos
            if any(d.severidade == CRITICO for d in diagnosticos)
        ]
        blocos = [self._texto_aviso_observacao(item) for item in avisos]
        limite_visivel = 8
        texto_visivel = "\n\n".join(blocos[:limite_visivel])
        if len(blocos) > limite_visivel:
            texto_visivel += (
                f"\n\n… e mais {len(blocos) - limite_visivel} linha(s). "
                "Use Mostrar detalhes para ver todas."
            )

        box = QMessageBox(self)
        box.setIcon(
            QMessageBox.Icon.Warning if graves else QMessageBox.Icon.Information
        )
        box.setWindowTitle("Observações de produção")
        resumo = (
            f"{len(avisos)} linha(s) ficaram com observações de produção"
        )
        if graves:
            resumo += f", {len(graves)} delas com erro grave"
        box.setText(resumo + ".")
        box.setInformativeText(
            texto_visivel
            + "\n\nEstas notas costumam ter impacto no preço — vale a pena "
            "resolvê-las antes de enviar o orçamento."
        )
        if len(blocos) > limite_visivel:
            box.setDetailedText("\n\n".join(blocos))

        rever = box.addButton("Rever no Custeio", QMessageBox.ButtonRole.AcceptRole)
        rever.setToolTip(
            "Fecha o aviso e leva-te à primeira linha, já na coluna das observações."
        )
        continuar = box.addButton("Continuar", QMessageBox.ButtonRole.RejectRole)
        continuar.setToolTip("Fecha o aviso e deixa tudo como está.")
        box.setDefaultButton(rever)
        box.exec()

        if box.clickedButton() is not rever:
            self.status_label.setText(
                f"Item atualizado. {len(avisos)} linha(s) com observações de "
                "produção por rever (coluna «Observações produção»)."
            )
            return

        primeira = (graves or avisos)[0][0]
        self._focar_observacoes_da_linha(primeira)

    @staticmethod
    def _texto_aviso_observacao(aviso) -> str:
        """Formatar uma linha e as suas observações para o aviso conjunto."""
        linha, diagnosticos = aviso
        identificacao = (
            getattr(linha, "def_peca_codigo", None)
            or getattr(linha, "codigo", None)
            or getattr(linha, "descricao", None)
            or f"Linha {linha.id}"
        )
        cabecalho = f"• {get_custeio_linha_type_label(linha.tipo_linha)}: {identificacao}"
        detalhes = [
            f"  [{diagnostico.severidade}] {diagnostico.mensagem}"
            for diagnostico in diagnosticos
        ]
        return "\n".join([cabecalho, *detalhes])

    def _focar_observacoes_da_linha(self, linha) -> None:
        """Selecionar a linha e trazer a coluna das observações para a vista."""
        row = next(
            (
                atual_row
                for atual_row, atual in self._custeio_by_row.items()
                if atual.id == linha.id
            ),
            None,
        )
        if row is None:
            return

        try:
            column = self.TABLE_HEADERS.index("Observações produção")
        except ValueError:
            column = self.table.columnCount() - 1

        self.table.setCurrentCell(row, column)
        item = self.table.item(row, column)
        if item is not None:
            self.table.scrollToItem(item)
        self.status_label.setText(
            "Observações de produção desta linha — resolva a origem e volte a "
            "carregar em «Atualizar»."
        )

    def atualizar_peca_da_biblioteca(self) -> None:
        """Refresh every selected library piece, including module-origin lines."""
        linhas = self._linhas_biblioteca_selecionadas()
        if not linhas:
            self.status_label.setText("Selecione uma ou mais peças/associados.")
            return

        try:
            with SessionLocal() as session:
                service = OrcamentoItemCusteioLinhaService(session)
                analises_por_raiz = {}
                for linha in linhas:
                    analise = service.analisar_atualizacao_da_biblioteca(linha.id)
                    analises_por_raiz[analise.linha_raiz_id] = analise
                analises = list(analises_por_raiz.values())
        except (SQLAlchemyError, ValueError) as error:
            self.status_label.setText(str(error) or "Não foi possível analisar as peças.")
            return

        mensagem = (
            f"Atualizar {len(analises)} peça(s) a partir da biblioteca?\n\n"
            + "\n".join(f"• {analise.peca_codigo}" for analise in analises[:12])
            + (f"\n• … e mais {len(analises) - 12}" if len(analises) > 12 else "")
            + "\n\nMedidas, quantidades e alterações locais das linhas principais serão mantidas. "
            "Nas peças de módulo, a estrutura/desvios do módulo são preservados "
            "e o ValueSet atual do item é reaplicado."
        )
        editadas = sum(a.linhas_editadas_localmente for a in analises)
        if editadas:
            mensagem += (
                f"\n\nATENÇÃO: {editadas} associado(s) "
                "têm edições locais. Essas edições serão perdidas."
            )

        confirmar = QMessageBox.question(
            self,
            "Atualizar peça da biblioteca",
            mensagem,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirmar != QMessageBox.StandardButton.Yes:
            return

        try:
            with SessionLocal() as session:
                service = OrcamentoItemCusteioLinhaService(session)
                resultado = service.atualizar_pecas_da_biblioteca(
                    [linha.id for linha in linhas],
                    confirmar_perda_edicoes=bool(editadas),
                )
                self._recalcular_item_completo(service)
        except EntradasCusteioInvalidas as error:
            self.carregar()
            self.status_label.setText(str(error))
            return
        except (SQLAlchemyError, ValueError) as error:
            self.carregar()
            self.status_label.setText(
                str(error) or "Não foi possível atualizar a peça da biblioteca."
            )
            return

        self.carregar()
        mensagem_resultado = (
            f"{resultado.pecas_atualizadas} peça(s) atualizada(s): "
            f"{resultado.associados_removidos} associado(s) substituído(s), "
            f"{resultado.associados_criados} criado(s)."
        )
        if resultado.avisos:
            mensagem_resultado += " " + " ".join(resultado.avisos)
        self.status_label.setText(mensagem_resultado)

    def _recalcular_item_completo(self, service) -> None:
        """Run the full costing pipeline for the item (shared by Atualizar and the
        Mat. default dropdown). Delegates to the single service orchestrator."""
        service.recalcular_item_completo(self.item_id)

    def inserir_divisao(self) -> None:
        """Insert an independent-division line (local HM/LM/PM measure context).

        The line lands right below the selected row (after the whole block when
        the selection is a composite piece), or at the end when nothing is
        selected.
        """
        linha = self._get_linha_selecionada()
        try:
            with SessionLocal() as session:
                OrcamentoItemCusteioLinhaService(session).inserir_divisao_independente(
                    self.item_id, linha.id if linha is not None else None
                )
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível inserir a divisão.")
            return

        self.carregar()
        em_falta = self._item_sem_medidas_relevante()
        if not em_falta:
            self.status_label.setText("Divisão independente inserida.")
            return

        # Proteção: num item sem medidas a divisão nasce com H/L/P, que aqui não
        # têm valor. Avisar logo, em vez de o utilizador dar com as peças a 0 €.
        variaveis = ", ".join(em_falta)
        celulas = " / ".join(
            {"H": "Comp", "L": "Larg", "P": "Esp"}[variavel] for variavel in em_falta
        )
        self.status_label.setText(
            f"Divisão independente inserida — o item não tem medidas ({variaveis} "
            f"sem valor): edite manualmente {celulas} da divisão."
        )
        QMessageBox.information(
            self,
            "Item sem medidas",
            "Este item não tem Altura / Largura / Prof. preenchidas, por isso "
            f"as variáveis {variaveis} não têm valor e não permitem cálculos.\n\n"
            "Edite manualmente as medidas da Divisão independente: escreva em "
            f"números {celulas} (ex.: 2590 / 850 / 20). As células por "
            "preencher estão assinaladas a âmbar.\n\n"
            "As peças que inserir abaixo da divisão usam esses valores "
            "(HM / LM / PM).",
        )

    # --- Import a saved module into the item (phase 8U.2) ---------------------

    def _abrir_separador_valueset(self, mensagem: str) -> None:
        """Show the guidance message and open the ValueSet tab."""
        self.status_label.setText(mensagem)
        self.tabs.setCurrentWidget(self.valueset_page)

    def _valueset_vazio_redireciona(self) -> bool:
        """True when the item ValueSet is empty: guide the user to fill it first.

        Checked against the database (not the cached options), because the
        user may have just filled the ValueSet tab without reloading the
        costing. Pieces inserted with an empty ValueSet would get no material
        assigned, so insertion is refused and the ValueSet tab is opened.
        """
        try:
            with SessionLocal() as session:
                opcoes = OrcamentoItemCusteioLinhaService(
                    session
                ).opcoes_valueset_do_item(self.item_id)
        except SQLAlchemyError:
            return False  # never block on a read error; the action reports it
        if opcoes:
            return False
        mensagem = (
            "O ValueSet do item ainda está vazio, por isso as peças ficariam "
            "sem materiais atribuídos. Preencha primeiro o separador ValueSet "
            "— por exemplo com «Importar Modelo» ou «Criar a partir do "
            "Orçamento» — e só depois insira peças."
        )
        QMessageBox.information(self, "Preencher ValueSet primeiro", mensagem)
        self._abrir_separador_valueset(mensagem)
        return True

    # --- ValueSet -> Custeio: aviso ao voltar ao separador do custeio --------

    def _on_separador_mudou(self, indice: int) -> None:
        """Warn about pending ValueSet changes when coming back to Custeio."""
        anterior = getattr(self, "_separador_anterior", indice)
        self._separador_anterior = indice

        veio_do_valueset = self.tabs.widget(anterior) is self.valueset_page
        if not veio_do_valueset or self.tabs.widget(indice) is self.valueset_page:
            return

        QTimer.singleShot(0, self.rever_diferencas_valueset)

    def _on_pedido_rever_diferencas(self) -> None:
        """Adiar o quadro pedido pelo botão do ValueSet para fora do clique.

        O «Atualizar Custeio» sem linha selecionada emite o sinal a meio do
        clique do botão; rever as diferenças ali mesmo abria o quadro modal e
        redesenhava a tabela do custeio (escondida, noutro separador) antes de
        o Qt acabar o clique. A 28-09-2026 o Martelo fechou-se sem mensagem
        assim (260954_02, RP_08): ``setCellWidget`` em
        ``_montar_combo_material`` <- ``carregar`` <- ``rever_diferencas_valueset``
        <- ``atualizar_custeio_da_linha``. Passa a correr como o caminho do
        separador, que já era adiado e nunca falhou.
        """
        QTimer.singleShot(0, lambda: self.rever_diferencas_valueset(forcar=True))

    def rever_diferencas_valueset(self, *, forcar: bool = False) -> None:
        """Ask about (and optionally apply) ValueSet/costing material differences.

        ``forcar`` ignora o que o utilizador já dispensou e abre sempre o quadro
        — é o que o botão do ValueSet usa.
        """
        try:
            with SessionLocal() as session:
                divergencias = OrcamentoItemCusteioLinhaService(
                    session
                ).listar_divergencias_valueset_do_item(self.item_id)
        except SQLAlchemyError as error:
            self.status_label.setText(
                mensagem_erro_bd(
                    "Não foi possível comparar o ValueSet com o custeio.", error
                )
            )
            return

        if not divergencias:
            self._divergencias_dispensadas = None
            if forcar:
                self.status_label.setText(
                    "O custeio já está de acordo com o ValueSet do item."
                )
            return

        assinatura = frozenset(
            (divergencia.linha_id, divergencia.valueset_linha_id)
            for divergencia in divergencias
        )
        if not forcar:
            if self._divergencias_dispensadas == assinatura:
                return
            if not self._perguntar_rever_diferencas(divergencias):
                self._divergencias_dispensadas = assinatura
                self.status_label.setText(
                    f"{len(divergencias)} linha(s) continuam com material diferente "
                    "do ValueSet. Use 'Atualizar Custeio' no separador ValueSet "
                    "quando quiser rever."
                )
                return

        dialog = DiferencasValuesetCusteioDialog(divergencias, parent=self)
        if not dialog.exec() or not dialog.selecionadas:
            self._divergencias_dispensadas = assinatura
            return

        try:
            with SessionLocal() as session:
                service = OrcamentoItemCusteioLinhaService(session)
                atualizadas = service.aplicar_divergencias_valueset(dialog.selecionadas)
                self._recalcular_item_completo(service)
                OrcamentoItemService(session).recalcular_preco_item(self.item_id)
                session.commit()
        except SQLAlchemyError as error:
            self.status_label.setText(
                mensagem_erro_bd(
                    "Não foi possível aplicar o ValueSet às linhas de custeio.", error
                )
            )
            return
        except (EntradasCusteioInvalidas, ValueError) as error:
            self.status_label.setText(
                f"Não foi possível aplicar o ValueSet às linhas: {error}"
            )
            return

        self._divergencias_dispensadas = None
        self.carregar()
        self.status_label.setText(
            f"{atualizadas} linha(s) de custeio atualizadas a partir do ValueSet "
            "(custos recalculados)."
        )

    def _perguntar_rever_diferencas(self, divergencias: list) -> bool:
        """Ask whether to open the differences table."""
        sugeridas = sum(1 for divergencia in divergencias if divergencia.sugerido)
        detalhe = (
            f"{len(divergencias)} linha(s) de custeio têm material diferente do "
            "ValueSet do item."
        )
        if sugeridas != len(divergencias):
            detalhe += (
                f" {sugeridas} seguem o ValueSet; as restantes têm material "
                "escolhido à mão."
            )

        box = QMessageBox(self)
        box.setWindowTitle("Atualizar o custeio a partir do ValueSet?")
        box.setText(detalhe)
        box.setInformativeText("Quer ver as diferenças e escolher o que atualizar?")
        ver_button = box.addButton("Ver diferenças", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Agora não", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return box.clickedButton() is ver_button

    def importar_modulo(self) -> None:
        """Open the import dialog and append the chosen module to the costing."""
        diario_bordo.registar_acao("Importar módulo para o custeio")
        if self._valueset_vazio_redireciona():
            return

        utilizador = app_session.current_user
        user_id = utilizador.id if utilizador is not None else None

        try:
            with SessionLocal() as session:
                modulos_utilizador, modulos_globais = DefModuloService(
                    session
                ).listar_modulos_para_dialogo(user_id)
        except SQLAlchemyError:
            self.status_label.setText(
                "Não foi possível carregar os módulos guardados."
            )
            return

        if not modulos_utilizador and not modulos_globais:
            self.status_label.setText("Não há módulos guardados para importar.")
            return

        def carregar_linhas(modulo_id: int):
            try:
                with SessionLocal() as session:
                    com_linhas = DefModuloService(session).obter_com_linhas(modulo_id)
                    return com_linhas.linhas if com_linhas else []
            except SQLAlchemyError:
                return []

        dialog = ImportarModuloDialog(
            self,
            modulos_utilizador=modulos_utilizador,
            modulos_globais=modulos_globais,
            obter_linhas=carregar_linhas,
        )
        if not dialog.exec() or dialog.modulo_id_selecionado is None:
            return

        try:
            with SessionLocal() as session:
                service = OrcamentoItemCusteioLinhaService(session)
                resultado = service.inserir_modulo_no_item(
                    self.item_id, dialog.modulo_id_selecionado
                )
                self._recalcular_item_completo(service)
        except ValueError as error:
            self.status_label.setText(str(error))
            QMessageBox.warning(self, "Importar módulo", str(error))
            return
        except SQLAlchemyError:
            self.status_label.setText("Não foi possível importar o módulo.")
            return

        # Mostrar logo a estrutura completa acabada de importar. Sem isto, os
        # descendentes das peças compostas existem mas nascem recolhidos, o que
        # faz um módulo de 17 linhas parecer ter importado apenas as 10 de topo.
        self._compostas_expandidas.update(resultado.linha_ids_criados)
        self.carregar()
        total_linhas = resultado.criadas + resultado.componentes
        mensagem = (
            f"Módulo {resultado.modulo_codigo} importado: "
            f"{total_linhas} linha(s) "
            f"({resultado.criadas} principais + "
            f"{resultado.componentes} componentes)."
        )
        if resultado.avisos:
            mensagem += " " + " ".join(resultado.avisos)
        self.status_label.setText(mensagem)

    # --- Save selection as a reusable module (phase 8U.1) ---------------------

    def _ids_linhas_selecionadas(self) -> list[int]:
        """Return the cost-line ids of the currently selected rows."""
        rows = sorted(idx.row() for idx in self.table.selectionModel().selectedRows())
        return [
            self._custeio_by_row[row].id
            for row in rows
            if row in self._custeio_by_row
        ]

    def _atualizar_botao_modulo(self) -> None:
        """Enable 'Guardar como Módulo' only when lines are selected."""
        self.guardar_modulo_button.setEnabled(bool(self._ids_linhas_selecionadas()))

    def _atualizar_botao_biblioteca(self) -> None:
        """Enable catalog refresh when at least one refreshable line is selected."""
        linhas = self._linhas_biblioteca_selecionadas()
        self.refresh_library_piece_button.setEnabled(bool(linhas))
        self.refresh_library_piece_button.setText(
            "Atualizar peças da biblioteca" if len(linhas) > 1
            else "Atualizar peça da biblioteca"
        )

    def _atualizar_botao_operacoes(self) -> None:
        linha = self._get_linha_selecionada()
        self.operacoes_peca_button.setEnabled(
            linha is not None and linha.tipo_linha in (PECA, FERRAGEM)
        )

    def abrir_operacoes_da_linha(self) -> None:
        linha = self._get_linha_selecionada()
        if linha is None or linha.tipo_linha not in (PECA, FERRAGEM):
            self.status_label.setText("Selecione uma linha de peça ou ferragem.")
            return

        linha_id = linha.id

        def carregar_detalhe():
            with SessionLocal() as session:
                service = OrcamentoItemCusteioLinhaService(session)
                linha_atual = service.obter_por_id(linha_id)
                if linha_atual is None:
                    raise ValueError("Linha de custeio não encontrada.")
                return (
                    linha_atual,
                    service.listar_operacoes_efetivas_da_linha(linha_id),
                    service.tem_edicao_operacoes_local(linha_id),
                )

        def converter_dados(data: DefPecaOperacaoDialogData) -> OperacaoLocalData:
            return OperacaoLocalData(
                def_operacao_id=int(data.def_operacao_id),
                ordem=data.ordem,
                metodo_calculo=data.metodo_calculo,
                regra_calculo=data.regra_calculo,
                quantidade_base=data.quantidade_base,
                rasgo_qt_comp=data.rasgo_qt_comp,
                rasgo_qt_larg=data.rasgo_qt_larg,
                tempo_setup_minutos=data.tempo_setup_minutos,
                tempo_por_unidade_minutos=data.tempo_por_unidade_minutos,
                unidade_tempo=data.unidade_tempo,
                obrigatorio=data.obrigatorio,
                observacoes=data.observacoes,
            )

        def abrir_editor(operacao=None) -> bool:
            try:
                with SessionLocal() as session:
                    disponiveis = DefOperacaoService(session).listar_operacoes_ativas()
            except SQLAlchemyError:
                QMessageBox.warning(
                    self, "Operações", "Não foi possível carregar as operações."
                )
                return False
            if not disponiveis:
                QMessageBox.information(
                    self, "Operações", "Não existem operações ativas no catálogo."
                )
                return False

            ligacao = None
            if operacao is not None:
                ligacao = DefPecaOperacaoResumo(
                    id=operacao.local_id or 0,
                    def_peca_id=linha.def_peca_id or 0,
                    def_operacao_id=int(operacao.def_operacao_id),
                    ordem=operacao.ordem,
                    regra_calculo=operacao.regra_calculo,
                    quantidade_base=operacao.quantidade_base,
                    obrigatorio=operacao.obrigatorio,
                    ativo=True,
                    observacoes=getattr(operacao, "observacoes", None),
                    rasgo_qt_comp=operacao.rasgo_qt_comp,
                    rasgo_qt_larg=operacao.rasgo_qt_larg,
                    tempo_setup_minutos=operacao.tempo_setup_minutos,
                    tempo_por_unidade_minutos=operacao.tempo_por_unidade_minutos,
                    unidade_tempo=operacao.unidade_tempo,
                    metodo_calculo=getattr(operacao, "metodo_calculo", None),
                )

            guardado = False

            def guardar(data: DefPecaOperacaoDialogData) -> bool:
                nonlocal guardado
                try:
                    with SessionLocal() as session:
                        service = OrcamentoItemCusteioLinhaService(session)
                        dados = converter_dados(data)
                        if operacao is None:
                            service.adicionar_operacao_local(linha_id, dados)
                        else:
                            service.editar_operacao_efetiva_local(
                                linha_id,
                                int(operacao.def_operacao_id),
                                dados,
                                local_id=getattr(operacao, "local_id", None),
                            )
                    guardado = True
                    return True
                except (SQLAlchemyError, ValueError) as error:
                    QMessageBox.warning(self, "Operações", str(error))
                    return False

            dialog = DefPecaOperacaoDialog(
                disponiveis,
                ligacao=ligacao,
                parent=self,
                on_save=guardar,
                natureza_peca=linha.tipo_linha,
                tipo_producao=linha.tipo_producao,
            )
            dialog.exec()
            return guardado

        def remover(operacao) -> bool:
            resposta = QMessageBox.question(
                self,
                "Remover operação local",
                f"Remover {operacao.codigo} apenas desta linha de custeio?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if resposta != QMessageBox.StandardButton.Yes:
                return False
            try:
                with SessionLocal() as session:
                    OrcamentoItemCusteioLinhaService(
                        session
                    ).remover_operacao_local(
                        linha_id,
                        int(operacao.def_operacao_id),
                        local_id=getattr(operacao, "local_id", None),
                    )
                return True
            except (SQLAlchemyError, ValueError) as error:
                QMessageBox.warning(self, "Operações", str(error))
                return False

        def repor() -> bool:
            resposta = QMessageBox.question(
                self,
                "Repor operações da origem",
                "Eliminar todas as edições locais desta linha e voltar às "
                "operações congeladas da peça e às regras ValueSet do item?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if resposta != QMessageBox.StandardButton.Yes:
                return False
            try:
                with SessionLocal() as session:
                    OrcamentoItemCusteioLinhaService(
                        session
                    ).repor_operacoes_da_origem(linha_id)
                return True
            except (SQLAlchemyError, ValueError) as error:
                QMessageBox.warning(self, "Operações", str(error))
                return False

        try:
            linha_atual, operacoes, tem_edicao_local = carregar_detalhe()
        except (SQLAlchemyError, ValueError) as error:
            self.status_label.setText(str(error))
            return

        operacoes_mudaram = {"v": False}

        def _regista_mudanca(fn):
            """Marca que houve edição (para recalcular só quando algo mudou)."""
            def wrapper(*args, **kwargs):
                ok = fn(*args, **kwargs)
                if ok:
                    operacoes_mudaram["v"] = True
                return ok
            return wrapper

        CusteioLinhaOperacoesDialog(
            linha_atual,
            operacoes,
            self,
            on_recarregar=carregar_detalhe,
            on_adicionar=_regista_mudanca(lambda: abrir_editor()),
            on_editar=_regista_mudanca(abrir_editor),
            on_remover=_regista_mudanca(remover),
            on_repor=_regista_mudanca(repor),
            tem_edicao_local=tem_edicao_local,
        ).exec()
        # Fase 3A: editar as operações muda tempos/custos de produção; recalcular
        # para o custo (e os avisos "custo X não calculado") refletirem já, sem o
        # utilizador ter de carregar em "Atualizar".
        if operacoes_mudaram["v"]:
            try:
                with SessionLocal() as session:
                    self._recalcular_item_completo(
                        OrcamentoItemCusteioLinhaService(session)
                    )
                self.status_label.setText("Operações atualizadas e item recalculado.")
            except SQLAlchemyError:
                pass
        self.carregar()

    def auditar_operacoes_do_item(self) -> None:
        """Show all operation coverage warnings for this item, read-only."""
        try:
            with SessionLocal() as session:
                linhas = OrcamentoItemCusteioLinhaService(
                    session
                ).auditar_operacoes_do_item(self.item_id)
        except (SQLAlchemyError, ValueError) as error:
            self.status_label.setText(
                str(error) or "Não foi possível auditar as operações do item."
            )
            return

        linha_alvo: dict[str, int] = {}
        menu_alvo: dict[str, str] = {}

        def abrir(linha_id: int) -> None:
            linha_alvo["id"] = linha_id

        def navegar_menu(pagina: str) -> None:
            menu_alvo["pagina"] = pagina

        CusteioOperacoesAuditoriaDialog(
            linhas,
            self,
            on_abrir_linha=abrir,
            on_navegar_menu=navegar_menu,
        ).exec()
        # Navegação externa (assistente) só depois de o modal fechar.
        pagina = menu_alvo.get("pagina")
        if pagina is not None:
            if self._on_navegar_menu is not None:
                self._on_navegar_menu(pagina)
            return
        linha_id = linha_alvo.get("id")
        if linha_id is None:
            return
        if self.selecionar_linha_por_id(linha_id):
            self.abrir_operacoes_da_linha()

    def _linhas_biblioteca_selecionadas(self) -> list:
        """Return selected rows that can resolve to a library piece block."""
        rows = sorted(idx.row() for idx in self.table.selectionModel().selectedRows())
        return [
            self._custeio_by_row[row]
            for row in rows
            if row in self._custeio_by_row
            and (
                self._custeio_by_row[row].def_peca_id is not None
                or self._custeio_by_row[row].linha_pai_id is not None
            )
        ]

    def _copiar_imagem_modulo(
        self,
        origem: str | None,
        codigo: str,
        *,
        ambito: str | None = None,
        user_id=None,
    ) -> tuple[str | None, str | None]:
        """Copy the chosen image into the configured module-images folder.

        Returns (caminho_final, aviso). On any problem keeps the original path
        and returns a friendly warning (never raises).
        """
        if not origem:
            return None, None
        try:
            with SessionLocal() as session:
                pasta = SystemSettingService(session).obter_valor(
                    "pasta_imagens_modulos"
                )
        except SQLAlchemyError:
            pasta = None
        resultado = copiar_imagem_para_pasta(
            origem, pasta, codigo, ambito=ambito, user_id=user_id
        )
        return resultado.caminho, resultado.aviso

    def guardar_como_modulo(self) -> None:
        """Save the selected costing lines as a reusable module."""
        diario_bordo.registar_acao("Guardar linhas como módulo")
        linha_ids = self._ids_linhas_selecionadas()
        if not linha_ids:
            self.status_label.setText("Selecione pelo menos uma linha para guardar.")
            return

        utilizador = app_session.current_user
        user_id = utilizador.id if utilizador is not None else None

        try:
            with SessionLocal() as session:
                modulos_utilizador, modulos_globais = DefModuloService(
                    session
                ).listar_modulos_para_dialogo(user_id)
                pasta_imagens_modulos = SystemSettingService(session).obter_valor(
                    "pasta_imagens_modulos"
                )
        except SQLAlchemyError:
            modulos_utilizador, modulos_globais = [], []
            pasta_imagens_modulos = None

        guardado: dict = {}

        def handle_save(dados: GuardarModuloDialogData) -> bool:
            imagem_path, aviso_imagem = self._copiar_imagem_modulo(
                dados.imagem_path,
                dados.codigo,
                ambito=dados.ambito,
                user_id=user_id,
            )
            try:
                with SessionLocal() as session:
                    service = DefModuloService(session)
                    if dados.modulo_id is not None:
                        resultado = service.substituir_de_linhas_custeio(
                            modulo_id=dados.modulo_id,
                            orcamento_item_id=self.item_id,
                            linha_ids=linha_ids,
                            nome=dados.nome,
                            descricao=dados.descricao,
                            ambito=dados.ambito,
                            user_id=user_id,
                            categoria=dados.categoria,
                            subcategoria=dados.subcategoria,
                            imagem_path=imagem_path,
                        )
                    else:
                        resultado = service.guardar_de_linhas_custeio(
                            orcamento_item_id=self.item_id,
                            linha_ids=linha_ids,
                            codigo=dados.codigo,
                            nome=dados.nome,
                            descricao=dados.descricao,
                            ambito=dados.ambito,
                            user_id=user_id,
                            categoria=dados.categoria,
                            subcategoria=dados.subcategoria,
                            imagem_path=imagem_path,
                        )
            except ValueError as error:
                dialog.set_error(str(error))
                return False
            except SQLAlchemyError:
                dialog.set_error("Não foi possível guardar o módulo.")
                return False

            guardado["resultado"] = resultado
            guardado["substituido"] = dados.modulo_id is not None
            guardado["aviso_imagem"] = aviso_imagem
            return True

        dialog = GuardarModuloDialog(
            self,
            on_save=handle_save,
            num_linhas=len(linha_ids),
            modulos_utilizador=modulos_utilizador,
            modulos_globais=modulos_globais,
            pasta_imagens_modulos=pasta_imagens_modulos,
        )
        if dialog.exec() and guardado:
            resultado = guardado["resultado"]
            verbo = "substituído" if guardado.get("substituido") else "guardado"
            mensagem = (
                f"Módulo {resultado.modulo.codigo} {verbo} "
                f"({len(resultado.linhas)} linhas)."
            )
            if guardado.get("aviso_imagem"):
                mensagem += " " + guardado["aviso_imagem"]
            self.status_label.setText(mensagem)

    def _coluna_editavel(
        self, header: str, linha: OrcamentoItemCusteioLinhaResumo
    ) -> bool:
        """Return True when the given column is editable for the given line."""
        # A separator is purely visual: only its optional free-text label edits.
        if linha.tipo_linha == SEPARADOR:
            return header == "Descrição livre"

        if header in self.EDITABLE_COLUMNS:
            if linha.tipo_linha == OPERACAO_MANUAL:
                # Manual-operation lines have no measures: only the quantity is
                # editable (editing it recomputes the time and cost).
                return header in ("QT mod", "QT und")
            # The QT mod chain is derived: only a division's module count is
            # editable; on pieces/components QT mod is read-only.
            if header == "QT mod":
                return linha.tipo_linha == DIVISAO_INDEPENDENTE
            # The division has no per-unit quantity (it only multiplies below);
            # on pieces/components QT und is where quantities are entered.
            if header == "QT und":
                return linha.tipo_linha != DIVISAO_INDEPENDENTE
            return True  # Comp / Larg / Esp

        # Free-text note: editable on every line (informative; phase 8V.1).
        if header == "Descrição livre":
            return True

        if header == "Fator série":
            return self._linha_calcula_total(linha)

        return False

    def _create_library_panel(self) -> QWidget:
        """Build the parts library panel (search + tree + selection tools).

        The panel is hidden/shown as a whole by ``toggle_biblioteca`` (the toggle
        button lives in the costing button bar), so when hidden it collapses
        completely — no residual strip is left (phase 8V.2).
        """
        panel = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(8, 8, 8, 8)

        self.library_title = QLabel("Biblioteca de peças")
        self.library_title.setObjectName("orcamentoItemCusteioLibraryTitle")

        self.preferencias_biblioteca_button = QPushButton()
        self.preferencias_biblioteca_button.setObjectName(
            "orcamentoItemCusteioPreferenciasBiblioteca"
        )
        self.preferencias_biblioteca_button.setFixedSize(30, 28)
        self.preferencias_biblioteca_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_DirHomeIcon)
        )
        self.preferencias_biblioteca_button.setAccessibleName(
            "Abrir A Minha Biblioteca de Peças"
        )
        self.preferencias_biblioteca_button.setToolTip(
            "Abrir A Minha Biblioteca de Peças: escolher as peças disponíveis e "
            "favoritas deste utilizador (o mesmo menu existe em Configurações)."
        )
        self.preferencias_biblioteca_button.clicked.connect(
            self._abrir_preferencias_biblioteca
        )

        self.toggle_biblioteca_button = QPushButton()
        self.toggle_biblioteca_button.setObjectName("orcamentoItemCusteioToggleBiblioteca")
        self.toggle_biblioteca_button.setFixedSize(30, 28)
        self.toggle_biblioteca_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowLeft)
        )
        self.toggle_biblioteca_button.setAccessibleName("Ocultar biblioteca de peças")
        self.toggle_biblioteca_button.setToolTip(
            "Ocultar a biblioteca de peças para a tabela ocupar todo o espaço."
        )
        self.toggle_biblioteca_button.clicked.connect(self.toggle_biblioteca)

        self.library_search = CampoPesquisa(placeholder="Pesquisar peça…")
        self.library_search.pesquisa_mudou.connect(self._aplicar_filtro_biblioteca)

        self.tree_biblioteca_pecas = QTreeWidget()
        # Keep child rows close to the group label so the check indicator and
        # the useful part of the piece name remain visible in this narrow panel.
        self.tree_biblioteca_pecas.setIndentation(10)
        self.tree_biblioteca_pecas.setUniformRowHeights(True)
        self.tree_biblioteca_pecas.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.tree_biblioteca_pecas.setHeaderLabel("Peças")
        self.tree_biblioteca_pecas.setAlternatingRowColors(True)
        self.tree_biblioteca_pecas.setMouseTracking(True)
        self.tree_biblioteca_pecas.setStyleSheet(tema.ESTILO_REALCE_VISTAS_DADOS)
        self.tree_biblioteca_pecas.setItemDelegate(
            BibliotecaPecasDelegate(self.tree_biblioteca_pecas)
        )
        self.tree_biblioteca_pecas.itemPressed.connect(self._on_biblioteca_item_pressed)
        self.tree_biblioteca_pecas.itemClicked.connect(self._on_biblioteca_item_clicked)
        self.tree_biblioteca_pecas.itemChanged.connect(self._on_biblioteca_item_changed)

        self.so_selecionados_check = QCheckBox("Só selecionados")
        self.so_selecionados_check.stateChanged.connect(self._aplicar_filtro_biblioteca)

        self.selecionados_label = QLabel("Selecionados: 0")
        self.selecionados_label.setObjectName("orcamentoItemCusteioSelecionados")

        self.add_selections_button = QPushButton("Adicionar Seleções")
        self.add_selections_button.clicked.connect(self.adicionar_selecoes)

        library_header_layout = QHBoxLayout()
        library_header_layout.addWidget(self.library_title)
        library_header_layout.addStretch()
        library_header_layout.addWidget(self.preferencias_biblioteca_button)

        layout.addLayout(library_header_layout)
        layout.addWidget(self.library_search)
        layout.addWidget(self.tree_biblioteca_pecas, stretch=1)
        layout.addWidget(self.so_selecionados_check)
        layout.addWidget(self.selecionados_label)
        layout.addWidget(self.add_selections_button)

        panel.setLayout(layout)
        # No hard minimum so the splitter can collapse the panel completely.
        panel.setMinimumWidth(0)
        return panel

    def toggle_biblioteca(self) -> None:
        """Fully hide the parts library (table takes all the width), or restore it.

        The arrow replaces the former text action ("Mostrar Biblioteca").
        """
        if self._biblioteca_visivel:
            # Remember the current widths to restore them later.
            self._biblioteca_sizes = self.workspace_splitter.sizes()
            self.library_panel.setVisible(False)
            total = sum(self.workspace_splitter.sizes()) or 1000
            # Give ALL the space to the table: no residual strip on the left.
            self.workspace_splitter.setSizes([0, total])
            self.toggle_biblioteca_button.setIcon(
                self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowRight)
            )
            self.toggle_biblioteca_button.setAccessibleName("Mostrar biblioteca de peças")
            self.toggle_biblioteca_button.setToolTip(
                "Mostrar novamente a biblioteca de peças."
            )
            self._biblioteca_visivel = False
        else:
            self.library_panel.setVisible(True)
            self.workspace_splitter.setSizes(self._biblioteca_sizes or [320, 1000])
            self.toggle_biblioteca_button.setIcon(
                self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowLeft)
            )
            self.toggle_biblioteca_button.setAccessibleName("Ocultar biblioteca de peças")
            self.toggle_biblioteca_button.setToolTip(
                "Ocultar a biblioteca de peças para a tabela ocupar todo o espaço."
            )
            self._biblioteca_visivel = True

    def _abrir_preferencias_biblioteca(self) -> None:
        """Open the per-user library preferences and reload on change."""
        from app.ui.dialogs.preferencias_biblioteca_pecas_dialog import (
            PreferenciasBibliotecaPecasDialog,
        )

        dialog = PreferenciasBibliotecaPecasDialog(self)
        dialog.exec()
        if dialog.alterado:
            self._carregar_biblioteca()

    def _carregar_biblioteca(self) -> None:
        """Load active piece definitions and user preferences for the library."""
        user_id = getattr(app_session.current_user, "id", None)
        try:
            with SessionLocal() as session:
                self._biblioteca_pecas = DefPecaService(
                    session
                ).listar_ativas_para_biblioteca()
                self._prefs_biblioteca = DefPecaUserPrefService(
                    session
                ).obter_preferencias(user_id)
        except SQLAlchemyError:
            self._biblioteca_pecas = []
            self._prefs_biblioteca = SEM_PREFERENCIAS

        self._preencher_biblioteca()

    def _preencher_biblioteca(self) -> None:
        """Fill the library tree, grouped by piece group and filtered."""
        termo = self.library_search.texto().strip().lower()
        so_selecionados = self.so_selecionados_check.isChecked()

        self.tree_biblioteca_pecas.blockSignals(True)
        self.tree_biblioteca_pecas.clear()

        self._biblioteca_folhas_por_peca = {}
        pecas_por_grupo: dict[str, list[tuple[DefPecaResumo, str]]] = {}
        favoritos_grupo: QTreeWidgetItem | None = None
        for peca in self._biblioteca_pecas:
            if not self._prefs_biblioteca.peca_visivel(peca.id):
                continue

            codigo_orlas = self._format_codigo_orlas(peca)

            if termo and not self._peca_matches(peca, codigo_orlas, termo):
                continue
            if so_selecionados and peca.id not in self._selecionados:
                continue

            # Favorites shortcut: the same piece appears in the Favoritos
            # group AND in its normal group (twin leaves kept in sync).
            if peca.id in self._prefs_biblioteca.favoritas:
                if favoritos_grupo is None:
                    favoritos_grupo = QTreeWidgetItem(["⭐ FAVORITOS"])
                    self.tree_biblioteca_pecas.addTopLevelItem(favoritos_grupo)
                favoritos_grupo.addChild(
                    self._criar_folha_biblioteca(peca, codigo_orlas)
                )

            grupo = (peca.grupo or "").strip().upper() or "SEM GRUPO"
            pecas_por_grupo.setdefault(grupo, []).append((peca, codigo_orlas))

        for grupo in ordenar_grupos(pecas_por_grupo):
            parent = QTreeWidgetItem([grupo])
            self.tree_biblioteca_pecas.addTopLevelItem(parent)
            subgrupos: dict[str, QTreeWidgetItem] = {}
            for peca, codigo_orlas in pecas_por_grupo[grupo]:
                destino = parent
                subgrupo = (peca.subgrupo or "").strip().upper()
                if subgrupo:
                    # Sub-family level: só as peças que a têm ganham este nível.
                    destino = subgrupos.get(subgrupo)
                    if destino is None:
                        destino = QTreeWidgetItem([subgrupo])
                        parent.addChild(destino)
                        subgrupos[subgrupo] = destino
                destino.addChild(self._criar_folha_biblioteca(peca, codigo_orlas))

        self.tree_biblioteca_pecas.expandAll()
        self.tree_biblioteca_pecas.blockSignals(False)
        self._atualizar_contador()

    def _criar_folha_biblioteca(
        self, peca: DefPecaResumo, codigo_orlas: str
    ) -> QTreeWidgetItem:
        """Build one checkable library leaf and register it for twin syncing."""
        leaf = QTreeWidgetItem([texto_biblioteca_peca(peca)])
        leaf.setFlags(leaf.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        leaf.setCheckState(
            0,
            Qt.CheckState.Checked
            if peca.id in self._selecionados
            else Qt.CheckState.Unchecked,
        )
        leaf.setData(
            0, Qt.ItemDataRole.UserRole, self._peca_para_dados(peca, codigo_orlas)
        )
        leaf.setToolTip(0, self._biblioteca_tooltip(peca, codigo_orlas))
        self._biblioteca_folhas_por_peca.setdefault(peca.id, []).append(leaf)
        return leaf

    def _peca_para_dados(self, peca: DefPecaResumo, codigo_orlas: str) -> dict:
        """Build the data stored on a leaf tree item."""
        return {
            "def_peca_id": peca.id,
            "codigo": peca.codigo,
            "nome": peca.nome,
            "tipo": peca.tipo_peca,
            "grupo": peca.grupo,
            "codigo_orlas": codigo_orlas,
            "chave_valueset_material": peca.chave_valueset_material,
            "permite_acabamento": peca.permite_acabamento,
        }

    def _format_codigo_orlas(self, peca: DefPecaResumo) -> str:
        """Build the orla code (e.g. 2200) from the four orla sides."""
        return f"{peca.orla_c1}{peca.orla_c2}{peca.orla_l1}{peca.orla_l2}"

    def _biblioteca_tooltip(self, peca: DefPecaResumo, codigo_orlas: str) -> str:
        """Multiline detail tooltip for a library leaf (the tree column is narrow).

        Uses only the data already on DefPecaResumo; the components line is
        omitted (the resumo carries no component codes — no per-leaf DB query).
        """
        if peca.sem_material:
            tipo = "Peça de serviço (sem material)"
        elif peca.tipo_peca == COMPOSTA:
            tipo = "Composta"
        else:
            tipo = "Simples"

        return "\n".join(
            [
                f"Código: {peca.codigo}",
                f"Nome: {peca.nome}",
                f"Nome na biblioteca: {peca.nome_biblioteca or '—'}",
                f"Tipo: {tipo}",
                f"Grupo: {peca.grupo or '—'}",
                f"Sub-família: {peca.subgrupo or '—'}",
                f"Código de orlas: [{codigo_orlas}]",
                f"Chave ValueSet: {peca.chave_valueset_material or '—'}",
            ]
        )

    def _peca_matches(self, peca: DefPecaResumo, codigo_orlas: str, termo: str) -> bool:
        """Return True when a piece matches the search term."""
        campos = [
            peca.codigo,
            peca.nome,
            peca.nome_biblioteca or "",
            peca.grupo or "",
            peca.subgrupo or "",
            peca.tipo_peca,
            codigo_orlas,
        ]
        return any(termo in (campo or "").lower() for campo in campos)

    def _aplicar_filtro_biblioteca(self, *_args) -> None:
        """Re-fill the library tree applying the search and selection filter."""
        self._preencher_biblioteca()

    def _on_biblioteca_item_changed(self, item: QTreeWidgetItem, _column: int) -> None:
        """Track the selected pieces when a leaf checkbox changes."""
        dados = item.data(0, Qt.ItemDataRole.UserRole)
        if dados is None:
            return

        peca_id = dados["def_peca_id"]
        estado = item.checkState(0)
        if estado == Qt.CheckState.Checked:
            self._selecionados.add(peca_id)
        else:
            self._selecionados.discard(peca_id)

        # A favorite piece has a twin leaf in the Favoritos group; keep every
        # leaf of the same piece with one single check state.
        self.tree_biblioteca_pecas.blockSignals(True)
        for gemea in self._biblioteca_folhas_por_peca.get(peca_id, []):
            if gemea is not item and gemea.checkState(0) != estado:
                gemea.setCheckState(0, estado)
        self.tree_biblioteca_pecas.blockSignals(False)

        self._atualizar_contador()

    def _on_biblioteca_item_pressed(self, item: QTreeWidgetItem, _column: int) -> None:
        """Remember the state before a click, including clicks on the checkbox."""
        dados = item.data(0, Qt.ItemDataRole.UserRole)
        if dados is not None:
            self._biblioteca_pressed_states[id(item)] = item.checkState(0)

    def _on_biblioteca_item_clicked(self, item: QTreeWidgetItem, _column: int) -> None:
        """Make the whole piece row act as its checkbox."""
        dados = item.data(0, Qt.ItemDataRole.UserRole)
        antes = self._biblioteca_pressed_states.pop(id(item), None)
        if dados is None or antes is None:
            return
        # Qt has already toggled when the indicator itself was clicked.  If the
        # state did not change, the user clicked the row text, so toggle it now.
        if item.checkState(0) == antes:
            item.setCheckState(
                0,
                Qt.CheckState.Unchecked
                if antes == Qt.CheckState.Checked
                else Qt.CheckState.Checked,
            )

    def _atualizar_contador(self) -> None:
        """Update the selected pieces counter label."""
        self.selecionados_label.setText(f"Selecionados: {len(self._selecionados)}")

    def adicionar_selecoes(self) -> None:
        """Create cost lines for the selected simple library pieces."""
        if self._valueset_vazio_redireciona():
            return

        if not self._selecionados:
            self.status_label.setText("Selecione pelo menos uma peça.")
            return

        def_peca_ids = list(self._selecionados)
        try:
            with SessionLocal() as session:
                result = OrcamentoItemCusteioLinhaService(
                    session
                ).adicionar_pecas_da_biblioteca(self.item_id, def_peca_ids)
        except ValueError as error:
            self.status_label.setText(str(error))
            QMessageBox.warning(self, "Divisão independente necessária", str(error))
            return
        except SQLAlchemyError:
            self.status_label.setText("Não foi possível adicionar as peças ao custeio.")
            return

        self._selecionados.clear()
        self.carregar()
        self.status_label.setText(
            f"Peças adicionadas: {result.criadas}. "
            f"Componentes adicionados: {result.componentes}. "
            f"Ignoradas: {result.ignoradas}."
        )

    def _update_item_info(self) -> None:
        """Atualiza a barra de cabeçalho (nome do item + dims) e o breadcrumb."""
        campos = [
            f"Altura: {format_mm(self.item.altura)}",
            f"Largura: {format_mm(self.item.largura)}",
            f"Prof: {format_mm(self.item.profundidade)}",
            f"Qtd: {format_quantity(self.item.quantidade)}",
        ]
        # Item sem medidas (ex.: pedido de peças soltas): H/L/P não têm valor e
        # não dão para calcular. O cabeçalho di-lo logo, e a dica explica o que
        # fazer em vez de o utilizador descobrir pelo erro.
        em_falta = self._item_sem_medidas_relevante()
        if em_falta:
            campos.append(
                f"⚠ Item sem medidas: {'/'.join(em_falta)} sem valor — "
                "edite as medidas à mão"
            )
            self.cabecalho.setToolTip(
                "O item não tem Altura/Largura/Prof. preenchidas, por isso as "
                f"variáveis {', '.join(em_falta)} não têm valor e não permitem "
                "cálculos.\nEscreva as medidas à mão, em números, na Divisão "
                "independente (Comp / Larg / Esp, ex.: 2590 / 850 / 20) ou em "
                "cada peça. As peças abaixo da divisão usam esses valores "
                "(HM / LM / PM).\nEm alternativa, preencha as medidas do item "
                "no separador Items."
            )
        else:
            self.cabecalho.setToolTip("")
        self.cabecalho.definir(self._titulo_cabecalho(), campos)
        self.breadcrumb.set_items(self._build_breadcrumb_items())

    def _preencher_tabela(self, linhas: list[OrcamentoItemCusteioLinhaResumo]) -> None:
        """Fill the costing lines table, mapping known fields to columns."""
        self._esconder_x_ferragem()
        self._carregando_tabela = True
        try:
            self._custeio_by_row = {}
            self._estruturas_visuais_por_linha = self._mapear_estruturas_visuais(
                linhas
            )
            self._quantidades_por_linha = self._calcular_quantidades_das_linhas(linhas)
            self.table.setRowCount(len(linhas))

            for row_index, linha in enumerate(linhas):
                self._custeio_by_row[row_index] = linha
                self._preencher_linha(row_index, linha)
            self._aplicar_estado_compostas(linhas)
        finally:
            self._carregando_tabela = False

        # Seed sensible initial widths once (content-based); after that the
        # columns stay Interactive and keep the user's manual sizes on reload.
        if not self._larguras_iniciais_aplicadas and linhas:
            self.table.resizeColumnsToContents()
            self._larguras_iniciais_aplicadas = True

    def _mapear_estruturas_visuais(self, linhas) -> dict[int, list[tuple[str, object]]]:
        """Map every line to its own, or its composite children's, cube parts."""
        partes_por_linha: dict[int, list[tuple[str, object]]] = {}
        for linha in linhas:
            funcao_catalogo = getattr(self, "_funcoes_estruturais_por_peca", {}).get(
                linha.def_peca_id
            )
            funcao = resolver_funcao_estrutural(
                funcao_catalogo, linha.def_peca_codigo or linha.codigo
            )
            if tem_previsao_estrutural(funcao):
                partes_por_linha[linha.id] = [(funcao, linha.quantidade)]

        descendentes = descendentes_por_composta(linhas)
        for composta_id, filhos_ids in descendentes.items():
            partes = [
                parte
                for filho_id in filhos_ids
                for parte in partes_por_linha.get(filho_id, [])
            ]
            if partes:
                partes_por_linha[composta_id] = partes
        return partes_por_linha

    # --- Peças compostas colapsáveis (variante A) -------------------------
    # A peça composta nasce colapsada: mostra só um resumo e esconde as suas
    # peças/ferragens filhas. É 100% visual — o cálculo usa sempre todas as
    # linhas. Clicar na célula "Tipo linha" (a seta ▶/▼) expande/colapsa.

    def _aplicar_estado_compostas(
        self, linhas: list[OrcamentoItemCusteioLinhaResumo]
    ) -> None:
        """Adorn composite rows, mark auto hardware and hide collapsed children.

        Runs inside the ``_carregando_tabela`` guard (called from
        :meth:`_preencher_tabela`), so the cell edits here never trigger a save.
        """
        self._descendentes_composta = descendentes_por_composta(linhas)
        self._ferragens_associadas_por_peca = ferragens_associadas_por_peca(linhas)
        self._atualizar_botao_expandir_tudo()
        for row, linha in self._custeio_by_row.items():
            tipo = normalize_custeio_linha_type(linha.tipo_linha)
            if tipo == PECA_COMPOSTA:
                expandida = linha.id in self._compostas_expandidas
                self._definir_seta_composta(row, expandida)
                resumo = resumo_composta(
                    linhas, self._descendentes_composta.get(linha.id, [])
                )
                self._anexar_resumo_composta(row, resumo)
            elif linha.id in self._ferragens_associadas_por_peca:
                self._definir_seta_composta(
                    row,
                    linha.id in self._compostas_expandidas,
                    tipo_linha=linha.tipo_linha,
                )
            elif eh_ferragem_auto(linha):
                self._marcar_ferragem_auto(row)
        self._aplicar_visibilidade_compostas()

    def _aplicar_visibilidade_compostas(self) -> None:
        """Decidir a visibilidade de TODAS as linhas, não só das que se escondem.

        O "escondido" do Qt é uma propriedade do NÚMERO da linha, não do que lá
        está. Como aqui só se escondiam as descendentes e nunca se voltava a
        mostrar nada, uma marca antiga sobrevivia à tabela ser repovoada: ao
        inserir um separador acima de uma composta FECHADA, tudo descia uma
        linha e o cabeçalho da composta ia parar a um número que continuava
        marcado como escondido — a composta parecia apagada (os dados estavam
        lá; apagando o separador, reaparecia). Com a composta aberta não havia
        marcas antigas e por isso nunca falhava.
        """
        grupos_colapsaveis = {
            **self._descendentes_composta,
            **self._ferragens_associadas_por_peca,
        }
        esconder_ids = {
            linha_id
            for comp_id, descendentes in grupos_colapsaveis.items()
            if comp_id not in self._compostas_expandidas
            for linha_id in descendentes
        }

        for row in range(self.table.rowCount()):
            linha = self._custeio_by_row.get(row)
            self.table.setRowHidden(row, linha is not None and linha.id in esconder_ids)

    def _definir_seta_composta(
        self, row: int, expandida: bool, *, tipo_linha: str = PECA_COMPOSTA
    ) -> None:
        """Set the ▶/▼ toggle on a composite row's 'Tipo linha' cell."""
        try:
            col = self.TABLE_HEADERS.index("Tipo linha")
        except ValueError:
            return
        item = self.table.item(row, col)
        if item is None:
            return
        acao = "fechar" if expandida else "abrir"
        seta = "▼" if expandida else "▶"
        item.setText(f"{seta}  {get_custeio_linha_type_label(tipo_linha)}")
        fonte = QFont(item.font())
        fonte.setBold(True)
        fonte.setPointSizeF(max(fonte.pointSizeF(), 11.0))
        item.setFont(fonte)
        item.setToolTip(
            f"Clique para {acao} as ferragens ou componentes associados."
        )

    def _anexar_resumo_composta(self, row: int, resumo) -> None:
        """Append the '· N peças · N ferragens · € total' summary to the name."""
        try:
            col = self.TABLE_HEADERS.index("Def. Peça")
        except ValueError:
            return
        item = self.table.item(row, col)
        if item is None:
            return
        item.setText(f"{item.text()}    ·  {self._texto_resumo_composta(resumo)}")

    def _texto_resumo_composta(self, resumo) -> str:
        """'2 peças · 7 ferragens · 45,20 €' — counts + cost of the block."""
        pecas = f"{resumo.n_pecas} " + ("peça" if resumo.n_pecas == 1 else "peças")
        ferr = f"{resumo.n_ferragens} " + (
            "ferragem" if resumo.n_ferragens == 1 else "ferragens"
        )
        return f"{pecas} · {ferr} · {format_eur(resumo.custo_total)}"

    def _marcar_ferragem_auto(self, row: int) -> None:
        """Tag a rule-filled hardware line with an 'auto' marker on its name."""
        try:
            col = self.TABLE_HEADERS.index("Def. Peça")
        except ValueError:
            return
        item = self.table.item(row, col)
        if item is None:
            return
        item.setText(f"{item.text()}   ·auto")
        item.setToolTip(
            "Ferragem preenchida automaticamente por associação à peça."
        )

    def _on_cell_clicked_composta(self, row: int, col: int) -> None:
        """Toggle a composite when its 'Tipo linha' (arrow) cell is clicked."""
        linha = self._custeio_by_row.get(row)
        if linha is None:
            return
        if (
            normalize_custeio_linha_type(linha.tipo_linha) != PECA_COMPOSTA
            and linha.id not in self._ferragens_associadas_por_peca
        ):
            return
        try:
            col_tipo = self.TABLE_HEADERS.index("Tipo linha")
        except ValueError:
            return
        if col != col_tipo:
            return
        self._toggle_composta(linha.id)

    def _toggle_composta(self, comp_id: int) -> None:
        """Flip a composite's expanded state, refreshing arrow + visibility."""
        if comp_id in self._compostas_expandidas:
            self._compostas_expandidas.discard(comp_id)
        else:
            self._compostas_expandidas.add(comp_id)
        self._carregando_tabela = True
        try:
            for row, linha in self._custeio_by_row.items():
                if linha.id == comp_id:
                    self._definir_seta_composta(
                        row,
                        comp_id in self._compostas_expandidas,
                        tipo_linha=linha.tipo_linha,
                    )
            self._aplicar_visibilidade_compostas()
        finally:
            self._carregando_tabela = False
        self._atualizar_botao_expandir_tudo()

    # --- abrir/agrupar tudo de uma vez ---------------------------------------

    def _ids_colapsaveis(self) -> set[int]:
        """Os blocos que abrem e fecham: compostas e peças com ferragens auto."""
        return {
            *self._descendentes_composta.keys(),
            *self._ferragens_associadas_por_peca.keys(),
        }

    def _tudo_expandido(self) -> bool:
        """Há blocos e estão todos abertos? (sem blocos, não há nada a abrir)"""
        colapsaveis = self._ids_colapsaveis()
        return bool(colapsaveis) and colapsaveis <= self._compostas_expandidas

    def alternar_expandir_tudo(self) -> None:
        """Abrir todos os blocos — ou agrupá-los todos, se já estiverem abertos."""
        colapsaveis = self._ids_colapsaveis()
        if not colapsaveis:
            self.status_label.setText("Não há peças compostas para expandir.")
            return

        if self._tudo_expandido():
            self._compostas_expandidas -= colapsaveis
            aviso = f"{len(colapsaveis)} bloco(s) agrupado(s)."
        else:
            self._compostas_expandidas |= colapsaveis
            aviso = f"{len(colapsaveis)} bloco(s) expandido(s)."

        self._carregando_tabela = True
        try:
            for row, linha in self._custeio_by_row.items():
                if linha.id in colapsaveis:
                    self._definir_seta_composta(
                        row,
                        linha.id in self._compostas_expandidas,
                        tipo_linha=linha.tipo_linha,
                    )
            self._aplicar_visibilidade_compostas()
        finally:
            self._carregando_tabela = False

        self._atualizar_botao_expandir_tudo()
        self.status_label.setText(aviso)

    def _atualizar_botao_expandir_tudo(self) -> None:
        """O texto do botão diz o que o PRÓXIMO clique faz."""
        botao = getattr(self, "expandir_tudo_button", None)
        if botao is None:
            return

        agrupar = self._tudo_expandido()
        botao.setText(
            self._TEXTO_AGRUPAR_TUDO if agrupar else self._TEXTO_EXPANDIR_TUDO
        )
        botao.setToolTip(
            "Fechar todas as peças compostas, para ver o custeio de relance."
            if agrupar
            else "Abrir todas as peças compostas, para ver as peças e ferragens "
            "que as compõem."
        )
        botao.setEnabled(bool(self._ids_colapsaveis()))

    # --- ✕ rápido para eliminar ferragens (aparece ao passar o rato) ------

    def _instalar_botao_apagar_ferragem(self) -> None:
        """Create the floating ✕ pinned to the right of the hovered hardware row."""
        botao = QPushButton(self.table.viewport())
        # X desenhado, nao escrito: o caracter podia nao existir na fonte e
        # deixava so' o contorno vermelho a` vista.
        self._icone_x_normal = icone_x_eliminar(COR_X_NORMAL)
        self._icone_x_realce = icone_x_eliminar(COR_X_REALCE)
        botao.setIcon(self._icone_x_normal)
        botao.setIconSize(QSize(12, 12))
        botao.setCursor(Qt.CursorShape.PointingHandCursor)
        botao.setToolTip("Eliminar esta ferragem")
        botao.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        botao.setFixedSize(20, 20)
        # O "padding" e o "min-height" do estilo global esmagavam o conteudo e
        # faziam do botao uma elipse; aqui zeram-se os dois.
        botao.setStyleSheet(
            "QPushButton { border: 1px solid #B52C25; border-radius: 4px;"
            " background: #FBE5E3; padding: 0px; margin: 0px;"
            " min-width: 0px; min-height: 0px; }"
            "QPushButton:hover { background: #9A2B22; border-color: #7A231C; }"
        )
        botao.hide()
        botao.clicked.connect(self._eliminar_ferragem_hover)
        botao.installEventFilter(self)
        self._btn_x_ferragem = botao

        self.table.setMouseTracking(True)
        self.table.viewport().setMouseTracking(True)
        self.table.cellEntered.connect(self._on_cell_entered_ferragem)
        self.table.verticalScrollBar().valueChanged.connect(self._esconder_x_ferragem)
        self.table.horizontalScrollBar().valueChanged.connect(self._esconder_x_ferragem)
        self.table.viewport().installEventFilter(self)

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 (Qt override)
        """Hide the ✕ when the cursor leaves the table (but not for the ✕ itself)."""
        if obj is self.table.viewport() and event.type() == QEvent.Type.Leave:
            QTimer.singleShot(0, self._esconder_x_ferragem_se_fora)
        # Com o rato em cima o fundo fica vermelho cheio: o X passa a branco.
        if obj is getattr(self, "_btn_x_ferragem", None):
            if event.type() == QEvent.Type.Enter:
                obj.setIcon(self._icone_x_realce)
            elif event.type() == QEvent.Type.Leave:
                obj.setIcon(self._icone_x_normal)
        return super().eventFilter(obj, event)

    def _esconder_x_ferragem_se_fora(self) -> None:
        if not self._btn_x_ferragem.underMouse():
            self._esconder_x_ferragem()

    def _on_cell_entered_ferragem(self, row: int, _col: int) -> None:
        """Show the ✕ pinned to a visible hardware row; hide otherwise."""
        linha = self._custeio_by_row.get(row)
        if (
            linha is None
            or normalize_custeio_linha_type(linha.tipo_linha) != FERRAGEM
            or self.table.isRowHidden(row)
        ):
            self._esconder_x_ferragem()
            return
        self._x_ferragem_target_id = linha.id
        botao = self._btn_x_ferragem
        altura = self.table.rowHeight(row)
        pos_y = self.table.rowViewportPosition(row) + (altura - botao.height()) // 2
        # Fixa o ✕ ao fim da coluna "Def. Peça" (junto ao nome), não à borda
        # direita da tabela; fica mais perto e acessível.
        try:
            col_def = self.TABLE_HEADERS.index("Def. Peça")
        except ValueError:
            col_def = 0
        borda_dir = self.table.columnViewportPosition(col_def) + self.table.columnWidth(
            col_def
        )
        pos_x = borda_dir - botao.width() - 6
        limite = self.table.viewport().width() - botao.width()
        botao.move(max(0, min(pos_x, limite)), pos_y)
        botao.show()
        botao.raise_()

    def _esconder_x_ferragem(self) -> None:
        """Hide the floating ✕ and clear its target."""
        self._x_ferragem_target_id = None
        botao = getattr(self, "_btn_x_ferragem", None)
        if botao is not None:
            botao.hide()

    def _eliminar_ferragem_hover(self) -> None:
        """Delete the hardware line under the ✕ (confirming, showing its name)."""
        linha_id = self._x_ferragem_target_id
        if linha_id is None:
            return
        linha = next(
            (l for l in self._custeio_by_row.values() if l.id == linha_id), None
        )
        nome = ""
        if linha is not None:
            nome = linha.def_peca_codigo or linha.descricao_no_orcamento or ""
        self._esconder_x_ferragem()

        pergunta = "Eliminar definitivamente a ferragem"
        pergunta += f" {nome}?" if nome else "?"
        confirm = QMessageBox.question(
            self,
            "Eliminar ferragem",
            pergunta,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return
        try:
            with SessionLocal() as session:
                OrcamentoItemCusteioLinhaService(session).eliminar_linhas([linha_id])
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível eliminar a ferragem.")
            return
        self.carregar()
        self.status_label.setText("Ferragem eliminada.")

    def selecionar_linha_por_id(self, linha_id: int) -> bool:
        """Select and reveal one costing line referenced by an external audit."""
        # A linha alvo pode ser uma filha escondida de uma composta colapsada:
        # expande a composta que a contém para a tornar visível.
        grupos_colapsaveis = {
            **self._descendentes_composta,
            **self._ferragens_associadas_por_peca,
        }
        for comp_id, descendentes in grupos_colapsaveis.items():
            if linha_id in descendentes and comp_id not in self._compostas_expandidas:
                self._toggle_composta(comp_id)
                break

        for row, linha in self._custeio_by_row.items():
            if linha.id == linha_id:
                self.tabs.setCurrentIndex(0)
                self.table.selectRow(row)
                item = self.table.item(row, 0)
                if item is not None:
                    self.table.scrollToItem(item)
                self.status_label.setText(f"Linha {linha.codigo or linha.descricao} indicada pela Auditoria de Custeio.")
                return True
        return False

    def _aplicar_erros_entrada(self) -> None:
        """Highlight invalid persisted inputs after the table has been filled."""
        if not self._erros_entrada:
            return

        row_por_linha_id = {
            linha.id: row for row, linha in self._custeio_by_row.items()
        }
        coluna_por_nome = {
            header: indice for indice, header in enumerate(self.TABLE_HEADERS)
        }
        fundo_erro = QColor("#FDE2E1")
        texto_erro = QColor("#A11A1A")

        # Como nos avisos: pintar dispara o cellChanged, que regravava a linha.
        anterior = self._carregando_tabela
        self._carregando_tabela = True
        try:
            for erro in self._erros_entrada:
                row = row_por_linha_id.get(erro.linha_id)
                coluna = coluna_por_nome.get(erro.campo)
                if row is None or coluna is None:
                    continue
                item = self.table.item(row, coluna)
                if item is None:
                    continue
                item.setBackground(fundo_erro)
                item.setForeground(texto_erro)
                tooltip_atual = item.toolTip().strip()
                item.setToolTip(
                    f"{tooltip_atual}\n\n{erro.mensagem}"
                    if tooltip_atual
                    else erro.mensagem
                )
        finally:
            self._carregando_tabela = anterior

    def _aplicar_avisos_medidas(self, linha_id: int | None = None) -> None:
        """Paint amber the Comp/Larg/Esp cells whose variable has no value.

        Typical case: an item of loose pieces created without Altura/Largura/
        Prof, where the Divisão independente still says H/L/P. The cell keeps
        its text, but the user sees where the numbers must be written by hand
        and the tooltip says why. ``linha_id`` limits the repaint to one line
        (after an inline edit, which redraws only that row).
        """
        if not self._avisos_medidas:
            return

        row_por_linha_id = {
            linha.id: row for row, linha in self._custeio_by_row.items()
        }
        coluna_por_nome = {
            header: indice for indice, header in enumerate(self.TABLE_HEADERS)
        }
        fundo_aviso = QColor(tema.OCRE_SUAVE)
        texto_aviso = QColor(tema.OCRE_ESCURO)

        # Pintar uma célula também dispara o cellChanged do Qt: sem a bandeira,
        # cada aviso pintado voltava a gravar a linha como se fosse uma edição.
        anterior = self._carregando_tabela
        self._carregando_tabela = True
        try:
            for aviso in self._avisos_medidas:
                if linha_id is not None and aviso.linha_id != linha_id:
                    continue
                row = row_por_linha_id.get(aviso.linha_id)
                coluna = coluna_por_nome.get(aviso.campo)
                if row is None or coluna is None:
                    continue
                item = self.table.item(row, coluna)
                if item is None:
                    continue
                item.setBackground(fundo_aviso)
                item.setForeground(texto_aviso)
                tooltip_atual = item.toolTip().strip()
                item.setToolTip(
                    f"{tooltip_atual}\n\n{aviso.mensagem}"
                    if tooltip_atual
                    else aviso.mensagem
                )
        finally:
            self._carregando_tabela = anterior

    def _atualizar_avisos_da_linha(self, linha_id: int) -> None:
        """Re-read the measure warnings and repaint one line after an inline edit.

        The edit redraws only its row, which wipes the amber of the cells that
        still have no value (e.g. Larg = L after writing 2590 in Comp).
        """
        try:
            with SessionLocal() as session:
                self._avisos_medidas = OrcamentoItemCusteioLinhaService(
                    session
                ).medidas_sem_valor_do_item(self.item_id)
        except (SQLAlchemyError, ValueError):
            return  # só um realce: nunca falhar a edição por causa dele
        self._aplicar_avisos_medidas(linha_id)

    def _resumo_avisos_medidas(self) -> str:
        """Supervisor line when some measures cannot be computed (no value)."""
        total = len(self._avisos_medidas)
        if self._dimensoes_em_falta_do_item():
            return (
                f"Atenção: {total} medida(s) sem valor (a âmbar) — o item não tem "
                "medidas, por isso H/L/P não permitem cálculos. Edite manualmente "
                "as medidas da Divisão independente (ex.: 2590 / 850 / 20)."
            )
        return (
            f"Atenção: {total} medida(s) sem valor (a âmbar). Passe o rato por "
            "cima da célula para ver o que falta."
        )

    def _dimensoes_em_falta_do_item(self) -> list[str]:
        """Item variables without value: H/L/P whose Altura/Largura/Prof is empty.

        Zero counts as empty (a measure has to be greater than zero). Returns
        e.g. ["H", "L", "P"] for an item of loose pieces created without
        measures, and [] when the item has all three.
        """
        item = getattr(self, "item", None)
        if item is None:
            return []
        em_falta = []
        for variavel, valor in (
            ("H", item.altura),
            ("L", item.largura),
            ("P", item.profundidade),
        ):
            numero = normalizar_numero(valor)
            if numero is None or numero <= 0:
                em_falta.append(variavel)
        return em_falta

    def _item_sem_medidas_relevante(self) -> list[str]:
        """Missing H/L/P, but only where the variables matter (not Simplificado).

        In Custeio Simplificado the variables are suppressed on purpose (the
        pieces are always written in numbers), so an empty item is normal there
        and warning about it would only be noise.
        """
        if getattr(self.item, "modalidade_custeio", None) == MODALIDADE_CUSTEIO_SIMPLIFICADO:
            return []
        return self._dimensoes_em_falta_do_item()

    def _resumo_erros_entrada(self) -> str:
        """Compact validation summary for the page status area."""
        primeiros = "; ".join(erro.mensagem for erro in self._erros_entrada[:2])
        restantes = len(self._erros_entrada) - 2
        if restantes > 0:
            primeiros += f"; e mais {restantes} erro(s)"
        return f"Entradas inválidas: {primeiros}"

    def _calcular_quantidades_das_linhas(
        self, linhas: list[OrcamentoItemCusteioLinhaResumo]
    ) -> dict[int, ResultadoQuantidade]:
        """Map line id -> computed quantity (qt_total + chain) for the display."""
        return calcular_quantidades(
            [
                LinhaQuantidade(
                    id=linha.id,
                    tipo_linha=linha.tipo_linha,
                    qt_mod=linha.qt_mod,
                    qt_und=linha.qt_und,
                    linha_pai_id=linha.linha_pai_id,
                )
                for linha in linhas
            ]
        )

    def _preencher_linha(
        self, row_index: int, linha: OrcamentoItemCusteioLinhaResumo
    ) -> None:
        """Fill one table row from a line resumo (caller guards _carregando_tabela)."""
        if linha.tipo_linha == SEPARADOR:
            self._preencher_linha_separador(row_index, linha)
            self._estilizar_linha(row_index, linha)
            return

        valores = self._linha_para_valores(linha)
        for column_index, header in enumerate(self.TABLE_HEADERS):
            if header == "Mat. default" and self._montar_combo_material(
                row_index, column_index, linha
            ):
                continue
            if header == "Orlagem simp." and self._montar_combo_orlagem_simplificada(
                row_index, column_index, linha
            ):
                continue
            if header == "Módulo":
                self.table.setItem(
                    row_index, column_index, self._criar_item_modulo(linha)
                )
                continue
            if header in self.EXCLUSAO_COLUMNS:
                item = self._criar_item_exclusao(header, linha)
            else:
                # Formula tooltip on result columns; otherwise the full content
                # (helps narrow text columns).
                tooltip = self._tooltip_formula(header, linha)
                item = criar_item_tabela(valores.get(header, ""), tooltip=tooltip)
                if header == "Mat. default":
                    item.setToolTip(self._tooltip_mat_default(linha))
                if self._coluna_editavel(header, linha):
                    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
                else:
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row_index, column_index, item)

        self._estilizar_linha(row_index, linha)
        self._realcar_desp_placa_inteira(row_index, linha)
        self._realcar_supervisor(row_index, linha)

    def _realcar_supervisor(
        self, row_index: int, linha: OrcamentoItemCusteioLinhaResumo
    ) -> None:
        """Botão dinâmico "Resolver" nas linhas com erro grave (assistente).

        Só aparece quando a linha tem uma observação de produção CRÍTICA (que pode
        dar custo errado); as observações apenas informativas não mostram botão.
        """
        try:
            coluna = self.TABLE_HEADERS.index("Resolver")
        except ValueError:
            return
        # As linhas da tabela são reutilizadas por índice ao recarregar; sem isto
        # ficava um botão "fantasma" numa linha que já não é grave (ou passou a
        # ser outra linha) e clicá-lo não fazia nada. Limpar sempre antes.
        self.table.removeCellWidget(row_index, coluna)
        if not tem_erro_grave(linha.observacoes):
            return
        botao = QPushButton("\U0001F527 Resolver")
        botao.setToolTip(
            "Assistente de resolução: explica o erro e leva-te ao sítio onde corriges."
        )
        botao.setCursor(Qt.CursorShape.PointingHandCursor)
        linha_id = linha.id
        botao.clicked.connect(
            lambda _checked=False, lid=linha_id: self._abrir_supervisor(lid)
        )
        self.table.setCellWidget(row_index, coluna, botao)

    def _linha_por_id(
        self, linha_id: int
    ) -> OrcamentoItemCusteioLinhaResumo | None:
        return next(
            (l for l in self._custeio_by_row.values() if l.id == linha_id), None
        )

    def _abrir_supervisor(self, linha_id: int) -> None:
        """Abre o assistente de resolução para a linha (via botão "Resolver")."""
        linha = self._linha_por_id(linha_id)
        if linha is None:
            return
        diagnosticos = diagnosticar_observacoes(linha.observacoes)
        if not diagnosticos:
            return
        # Fase 3A: nos problemas de Material, oferecer "Resolver aqui" (inline) à
        # frente das restantes origens, quando a linha aceita material.
        if self._linha_aceita_material(linha):
            diagnosticos = [
                replace(d, origens=(origem_resolver_material(),) + d.origens)
                if d.categoria == "Material"
                else d
                for d in diagnosticos
            ]
        descricao = " — ".join(
            parte for parte in (linha.codigo, linha.descricao) if parte
        ) or "Linha de custeio"
        dialog = CusteioSupervisorDialog(
            descricao,
            diagnosticos,
            navegar=lambda chave, lid=linha_id: self._navegar_supervisor(lid, chave),
            parent=self,
        )
        dialog.exec()

    def _navegar_supervisor(self, linha_id: int, chave: str) -> None:
        """Navega para a origem do problema escolhida no assistente.

        Origens internas: focar a linha e (opcional) abrir as suas operações.
        Origens externas ("menu:<pagina>"): abrir o menu de topo correspondente
        (Fase 2), quando a app forneceu o callback de navegação.
        """
        pagina = pagina_de_chave(chave)
        if pagina is not None:
            if self._on_navegar_menu is not None:
                # Fase 3B: no salto para Matérias-Primas, indicar a Ref LE (para
                # destacar a matéria-prima exata) e ativar o "modo resolução"
                # (duplo-clique aplica a matéria-prima à linha e volta).
                alvo = None
                ao_escolher = None
                if pagina == PAGINA_MATERIAS_PRIMAS:
                    linha = self._linha_por_id(linha_id)
                    if linha is not None:
                        alvo = linha.ref_le or linha.mat_default
                        if self._linha_aceita_material(linha):
                            ao_escolher = (
                                lambda materia, lid=linha_id: self._aplicar_materia_resolucao(
                                    lid, materia
                                )
                            )
                elif pagina == PAGINA_MAQUINAS_TARIFAS:
                    # Destacar a máquina pela categoria (CNC/CORTE/ORLAGEM).
                    alvo = alvo_de_chave(chave)
                self._on_navegar_menu(pagina, alvo, ao_escolher)
            return
        if chave == ORIGEM_RESOLVER_MATERIAL:
            self.resolver_material_linha(linha_id)
            return
        self.selecionar_linha_por_id(linha_id)
        if chave == ORIGEM_OPERACOES:
            self.abrir_operacoes_da_linha()

    def _registar_resolucao(self, session, descricao: str) -> None:
        """Fase 3C: regista a resolução no histórico da versão (Histórico tab)."""
        if self.orcamento_versao_id is None:
            return
        OrcamentoHistoricoService(session).registar(
            self.orcamento_versao_id, "RESOLUÇÃO", descricao
        )
        session.commit()

    def _rotulo_linha(self, linha_id: int) -> str:
        linha = self._linha_por_id(linha_id)
        if linha is None:
            return "?"
        return linha.codigo or linha.descricao or "?"

    def _aplicar_materia_resolucao(self, linha_id: int, materia) -> None:
        """Fase 3B: aplica à linha a matéria-prima escolhida em Matérias-Primas.

        Chamado quando o utilizador faz duplo-clique numa matéria-prima (modo
        resolução); a app volta ao custeio a seguir (tratado pela MainWindow).
        """
        rotulo = self._rotulo_linha(linha_id)
        try:
            with SessionLocal() as session:
                service = OrcamentoItemCusteioLinhaService(session)
                service.aplicar_materia_prima_na_linha(linha_id, materia.id)
                self._recalcular_item_completo(service)
                self._registar_resolucao(
                    session,
                    f"Resolução (Material) na linha {rotulo}: aplicada a matéria-prima "
                    f"{materia.ref_le or materia.id} pelo assistente.",
                )
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível aplicar a matéria-prima à linha.")
            return
        self.carregar()
        self.selecionar_linha_por_id(linha_id)
        self.status_label.setText("Matéria-prima aplicada e item recalculado.")

    def resolver_material_linha(self, linha_id: int) -> None:
        """Fase 3A: corrigir o material/preço da linha e recalcular, sem sair.

        Reaproveita o diálogo de material da linha e o recálculo do item; ao
        gravar, o Custo MP passa a estar calculado e o preço do item atualiza.
        """
        linha = self._linha_por_id(linha_id)
        if linha is None or not self._linha_aceita_material(linha):
            return

        gravado = False

        def handle_save(dados) -> bool:
            nonlocal gravado
            try:
                with SessionLocal() as session:
                    service = OrcamentoItemCusteioLinhaService(session)
                    service.atualizar_material_local_linha(linha_id, dados)
                    self._recalcular_item_completo(service)
                    self._registar_resolucao(
                        session,
                        f"Resolução (Material) na linha "
                        f"{linha.codigo or linha.descricao or '?'}: material/preço "
                        "corrigido pelo assistente.",
                    )
            except ValueError as error:
                dialog.set_error(str(error))
                return False
            except SQLAlchemyError:
                dialog.set_error("Não foi possível atualizar o material da linha.")
                return False
            gravado = True
            return True

        dialog = CusteioLinhaMaterialDialog(linha, parent=self, on_save=handle_save)
        if dialog.exec() and gravado:
            self.carregar()
            self.selecionar_linha_por_id(linha_id)
            self.status_label.setText("Material corrigido e item recalculado.")

    def _realcar_desp_placa_inteira(
        self, row_index: int, linha: OrcamentoItemCusteioLinhaResumo
    ) -> None:
        """Highlight the "Desp %" cell of a line under a whole-board adjustment.

        When ``desperdicio_percentagem_original`` is set, the line's waste was
        raised to whole-board figures (Não-Stock): the cell gets a warm-ochre
        highlight and a tooltip showing the original→adjusted waste (phase 8W.2.1).
        """
        if linha.desperdicio_percentagem_original is None:
            return
        try:
            column_index = self.TABLE_HEADERS.index("Desp %")
        except ValueError:
            return
        item = self.table.item(row_index, column_index)
        if item is None:
            return

        item.setBackground(QColor(PLACA_INTEIRA_FUNDO))
        item.setForeground(QColor(PLACA_INTEIRA_TEXTO))
        item.setToolTip(
            "Placa inteira (Nao Stock): % desperdício ajustada de "
            f"{formatar_percentagem(linha.desperdicio_percentagem_original)} para "
            f"{formatar_percentagem(linha.desperdicio_percentagem)} para refletir "
            "a compra de placas inteiras."
        )

    def _estilizar_linha(
        self, row_index: int, linha: OrcamentoItemCusteioLinhaResumo
    ) -> None:
        """Apply the Lança Encanto per-type style to a row (phase 8V.4).

        Presentation only: background/foreground/font + uppercase display of the
        division header (read-only cells only, so the data is never changed).
        Selection still highlights on top (the system selection colour).
        """
        estilo = estilo_linha_custeio(
            linha.tipo_linha, eh_filho=linha.linha_pai_id is not None
        )
        zebra = cor_zebra(row_index)
        fonte_base = self.table.font()

        for column_index, header in enumerate(self.TABLE_HEADERS):
            item = self.table.item(row_index, column_index)
            if item is None:
                continue  # combo cells (Mat. default) keep their own background

            if estilo.fundo is not None:
                fundo = estilo.fundo
            elif estilo.realce_estrutural and header in COLUNAS_REALCE_COMPOSTA:
                fundo = BEGE_AREIA
            else:
                fundo = zebra
            item.setBackground(QColor(fundo))

            if estilo.texto is not None:
                item.setForeground(QColor(estilo.texto))

            if estilo.negrito or estilo.italico:
                fonte = QFont(fonte_base)
                fonte.setBold(estilo.negrito)
                fonte.setItalic(estilo.italico)
                item.setFont(fonte)

            # Uppercase only the read-only cells (never the editable label, so an
            # edit cannot persist an upper-cased value).
            if estilo.maiusculas and not self._coluna_editavel(header, linha):
                texto = item.text()
                if texto:
                    item.setText(texto.upper())

        if linha.tipo_linha == SEPARADOR:
            self.table.setRowHeight(row_index, self._ALTURA_SEPARADOR)

    def _preencher_linha_separador(
        self, row_index: int, linha: OrcamentoItemCusteioLinhaResumo
    ) -> None:
        """Render a separator row: a discrete, mostly-empty, non-editable line.

        No material dropdown, no exclusion checkboxes and no module thumbnail —
        only the type label and an optional free-text label ("Descrição livre",
        the single editable cell). The discreet styling comes in phase 8V.4.
        """
        for column_index, header in enumerate(self.TABLE_HEADERS):
            # Clear any cell widget left over from a previous (non-separator) fill.
            self.table.removeCellWidget(row_index, column_index)
            if header == "Tipo linha":
                texto = get_custeio_linha_type_label(linha.tipo_linha)
            elif header == "Descrição livre":
                texto = linha.descricao_livre or ""
            else:
                texto = ""
            item = criar_item_tabela(texto)
            if header == "Descrição livre":
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
            else:
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row_index, column_index, item)

    def _partes_estruturais_a_desenhar(
        self, linha: OrcamentoItemCusteioLinhaResumo
    ) -> list[tuple[str, object]]:
        """As partes do cubo a desenhar na coluna "Módulo" desta linha.

        O cubo mostra o lugar da peça no móvel — laterais, tetos, costas,
        fundos, prateleiras, divisórias, gavetas. Numa ferragem não diz nada:
        aparecia por o nome ter uma palavra conhecida (RODAS_PORTA_CORRER lia-se
        como "porta"). As ferragens continuam a contar para o desenho da peça
        composta onde entram; é só na linha delas que não se desenha nada.
        """
        if normalize_custeio_linha_type(getattr(linha, "tipo_linha", None)) == FERRAGEM:
            return []

        return getattr(self, "_estruturas_visuais_por_linha", {}).get(linha.id, [])

    def _ferragem_visual_da_linha(
        self, linha: OrcamentoItemCusteioLinhaResumo
    ) -> str | None:
        """Resolve only supported hardware icons, never structural cube parts."""
        if normalize_custeio_linha_type(getattr(linha, "tipo_linha", None)) != FERRAGEM:
            return None
        return resolver_ferragem_visual(
            getattr(linha, "chave_valueset", None),
            getattr(linha, "def_peca_codigo", None),
            getattr(linha, "codigo", None),
            getattr(linha, "descricao_no_orcamento", None),
            getattr(linha, "descricao", None),
        )

    def _criar_item_modulo(
        self, linha: OrcamentoItemCusteioLinhaResumo
    ) -> QTableWidgetItem:
        """Build the read-only "Módulo" cell: a thumbnail + zoom tooltip.

        Lines without a module image stay empty; if the image cannot be opened a
        discreet placeholder is shown (never raises).
        """
        item = criar_item_tabela("")
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)

        ferragem_visual = self._ferragem_visual_da_linha(linha)
        if ferragem_visual is not None:
            item.setIcon(QIcon(criar_miniatura_ferragem(ferragem_visual)))
            nome = FERRAGEM_VISUAL_LABELS[ferragem_visual]
            item.setToolTip(
                f"Representação ilustrativa da ferragem: {nome}. "
                "O símbolo serve apenas como auxiliar de memória e não altera "
                "quantidades, materiais ou custos."
            )
            return item

        partes_estruturais = self._partes_estruturais_a_desenhar(linha)
        if partes_estruturais and any(
            funcao != PUXADOR for funcao, _quantidade in partes_estruturais
        ):
            composta = len(partes_estruturais) > 1
            item.setIcon(
                QIcon(
                    criar_miniatura_estrutura_componentes(partes_estruturais)
                    if composta
                    else criar_miniatura_estrutura(*partes_estruturais[0])
                )
            )
            nomes = ", ".join(
                PECA_FUNCAO_LABELS.get(funcao, funcao.replace("_", " ").title())
                for funcao, _quantidade in partes_estruturais
            )
            item.setToolTip(
                "Representação estrutural ilustrativa"
                + (" da peça composta: " if composta else ": ")
                + f"{nomes}. "
                "O cubo tem sempre o mesmo volume; a quantidade só define "
                "quando são mostrados um ou dois elementos."
            )
            return item

        caminho = getattr(linha, "modulo_imagem_path", None)
        if not caminho:
            return item

        pixmap = QPixmap(caminho)
        if pixmap.isNull():
            item.setText("(sem img)")
            item.setToolTip(f"Imagem do módulo não encontrada:\n{caminho}")
            return item

        item.setIcon(
            QIcon(
                pixmap.scaled(
                    self._TAMANHO_MINIATURA_MODULO,
                    self._TAMANHO_MINIATURA_MODULO,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        )
        # Hover zoom: a bigger image rendered from the file path (file:// URL).
        item.setToolTip(tooltip_imagem_html(caminho))
        return item

    def _atualizar_linha_visivel(
        self, row_index: int, linha: OrcamentoItemCusteioLinhaResumo
    ) -> None:
        """Refresh a single row in place (no full reload) after an inline edit."""
        self._carregando_tabela = True
        try:
            self._custeio_by_row[row_index] = linha
            self._preencher_linha(row_index, linha)
        finally:
            self._carregando_tabela = False

    def _linha_calcula_total(self, linha: OrcamentoItemCusteioLinhaResumo) -> bool:
        """Return True when the line computes a total (not division/composite/separator)."""
        return linha.tipo_linha not in (
            DIVISAO_INDEPENDENTE,
            PECA_COMPOSTA,
            SEPARADOR,
        )

    # --- 'Mat. default' dropdown (item ValueSet options per line) -------------

    def _montar_combo_orlagem_simplificada(
        self, row_index: int, column_index: int, linha: OrcamentoItemCusteioLinhaResumo
    ) -> bool:
        if (
            self.item.modalidade_custeio != MODALIDADE_CUSTEIO_SIMPLIFICADO
            or linha.tipo_linha != PECA
        ):
            return False
        combo = ComboSemScroll()
        combo.addItem("PUR", ORLAGEM_SIMPLIFICADA_PUR)
        combo.addItem("LASER", ORLAGEM_SIMPLIFICADA_LASER)
        combo.setCurrentIndex(
            1 if linha.tipo_orlagem_simplificado == ORLAGEM_SIMPLIFICADA_LASER else 0
        )
        combo.setToolTip("Tarifa Simplificado de orlagem desta peça (PUR por defeito).")
        combo.currentIndexChanged.connect(
            lambda _i, linha_id=linha.id, c=combo: self._on_orlagem_simplificada_changed(linha_id, c)
        )
        self.table.setCellWidget(row_index, column_index, combo)
        return True

    def _on_orlagem_simplificada_changed(self, linha_id: int, combo: QComboBox) -> None:
        if self._carregando_tabela:
            return
        try:
            with SessionLocal() as session:
                OrcamentoItemCusteioLinhaService(session).definir_tipo_orlagem_simplificada_linha(
                    linha_id, combo.currentData()
                )
                OrcamentoItemService(session).recalcular_preco_item(self.item_id)
                session.commit()
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível alterar PUR/LASER.")
            return
        QTimer.singleShot(0, self.carregar)

    def _linha_aceita_dropdown_material(
        self, linha: OrcamentoItemCusteioLinhaResumo
    ) -> bool:
        """True for PECA/FERRAGEM lines (incl. components) that carry material."""
        if linha.tipo_linha not in (PECA, FERRAGEM):
            return False
        return not getattr(linha, "sem_material", False)

    def _montar_combo_material(
        self, row_index: int, column_index: int, linha: OrcamentoItemCusteioLinhaResumo
    ) -> bool:
        """Place a Mat. default dropdown on the cell when there are options.

        Returns True when a combobox was set (caller skips the text item); False
        leaves the cell as read-only text (with a tooltip explaining why).
        """
        self.table.removeCellWidget(row_index, column_index)
        if not self._linha_aceita_dropdown_material(linha):
            return False

        opcoes = opcoes_valueset_compativeis(
            linha.chave_valueset, self._valueset_opcoes, self._chave_tipos
        )
        if not opcoes:
            return False

        self.table.setCellWidget(
            row_index, column_index, self._criar_combo_material(linha, opcoes)
        )
        return True

    def _criar_combo_material(
        self, linha: OrcamentoItemCusteioLinhaResumo, opcoes: list
    ) -> QComboBox:
        """Build the per-line Mat. default combobox with the compatible options."""
        combo = ComboSemScroll()
        combo.setToolTip(self._tooltip_mat_default(linha))
        perfil = usa_selecao_comprimento(
            linha, getattr(self, "_modos_perfil", {}).get(linha.def_peca_id, "AUTO")
        )
        if perfil:
            opcoes = ordenar_perfis(opcoes, linha.comp_real)
        atual_id = self._opcao_atual_id(linha, opcoes)
        confirmar = perfil and not linha.material_editado_localmente and (
            linha.origem_material != "VALUESET_PERFIL_AUTO" or len(opcoes) != 1
        )
        if confirmar:
            combo.addItem(f"Confirmar perfil · atual: {linha.mat_default or '—'}", None)
        elif atual_id is None:
            # Current material is not one of the options: keep it visible (no-op).
            combo.addItem(f"(atual) {linha.mat_default or '—'}", None)
        for posicao, opcao in enumerate(opcoes):
            label = self._label_opcao_material(opcao)
            if perfil:
                comp = comprimento_positivo(opcao.comp_mp)
                alvo = comprimento_positivo(linha.comp_real)
                prefixo = "Recomendada · " if posicao == 0 and comp and alvo and comp >= alvo else ""
                label = f"{prefixo}{opcao.ref_materia_prima or '—'} · {label} · {descricao_comprimento(opcao.comp_mp, linha.comp_real)} · {opcao.unidade or 'unidade desconhecida'}"
            combo.addItem(label, opcao.id)
            combo.setItemData(combo.count() - 1, label, Qt.ItemDataRole.ToolTipRole)

        indice = combo.findData(atual_id) if atual_id is not None and not confirmar else 0
        if indice >= 0:
            combo.setCurrentIndex(indice)
        # Connect AFTER selecting, so the initial set does not fire the handler.
        combo.currentIndexChanged.connect(
            lambda _i, linha_id=linha.id, c=combo: self._on_material_combo_changed(
                linha_id, c
            )
        )
        return combo

    @staticmethod
    def _label_opcao_material(opcao) -> str:
        """Concise label: key, useful description and net price."""
        codigo = opcao.codigo_opcao or opcao.nome_opcao or "—"
        descricao = (
            opcao.descricao_no_orcamento
            or opcao.descricao_materia_prima
            or opcao.descricao
            or codigo
        )
        preco = format_eur(opcao.preco_liquido)
        return f"{opcao.chave} · {descricao} · Pliq {preco or '—'}"

    @staticmethod
    def _opcao_atual_id(linha: OrcamentoItemCusteioLinhaResumo, opcoes: list):
        """Return the option id matching the line's current material, or None."""
        atual = (linha.mat_default or "").strip()
        if not atual:
            return None

        chave = (linha.chave_valueset or "").strip().upper()
        for opcao in opcoes:
            codigo = (opcao.codigo_opcao or opcao.nome_opcao or "").strip()
            if (opcao.chave or "").strip().upper() == chave and codigo == atual:
                return opcao.id
        return None

    def _tooltip_mat_default(self, linha: OrcamentoItemCusteioLinhaResumo) -> str:
        """Tooltip for the Mat. default cell: the rule + the current option."""
        texto = (
            "Material da linha a partir do ValueSet do item.\n"
            "Placas (MATERIAL): troca entre quaisquer materiais; "
            "Ferragens/sistemas: só a mesma família (mesma chave).\n"
            f"Opção atual: {linha.mat_default or '—'}"
        )
        if usa_selecao_comprimento(linha, getattr(self, "_modos_perfil", {}).get(linha.def_peca_id, "AUTO")):
            texto += (
                f"\nComprimento necessário: {linha.comp_real or 'por definir'} mm.\n"
                + descricao_comprimento(linha.comp_mp, linha.comp_real)
                + "\nEscolha o menor perfil que cubra a medida. Os perfis curtos continuam disponíveis para decisão."
                + "\nPreço por unidade comercial (UND); a sobra não reduz o preço da barra."
            )
        return texto

    def _on_material_combo_changed(self, linha_id: int, combo: QComboBox) -> None:
        """Apply the chosen ValueSet option to the line and recompute the costs."""
        if self._carregando_tabela:
            return

        opcao_id = combo.currentData()
        if opcao_id is None:
            return  # "(atual)" placeholder -> no change

        try:
            with SessionLocal() as session:
                service = OrcamentoItemCusteioLinhaService(session)
                service.aplicar_opcao_valueset_na_linha(linha_id, opcao_id)
                # Reuse the full pipeline so every dependent column is consistent.
                self._recalcular_item_completo(service)
            mensagem = "Material aplicado do ValueSet do item (custos recalculados)."
        except (SQLAlchemyError, ValueError):
            mensagem = "Não foi possível aplicar o material selecionado."

        # Reload outside the combo signal (the reload rebuilds/destroys the combo).
        def _recarregar() -> None:
            self.carregar()
            self.status_label.setText(mensagem)

        QTimer.singleShot(0, _recarregar)

    def _criar_item_exclusao(
        self, header: str, linha: OrcamentoItemCusteioLinhaResumo
    ) -> QTableWidgetItem:
        """Build a checkbox cell for a cost-exclusion column."""
        item = QTableWidgetItem()
        item.setToolTip(self.EXCLUSAO_TOOLTIP)
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)

        if self._linha_calcula_total(linha):
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            excluido = bool(getattr(linha, self.EXCLUSAO_COLUMNS[header], False))
            item.setCheckState(
                Qt.CheckState.Checked if excluido else Qt.CheckState.Unchecked
            )
        else:
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsUserCheckable)

        return item

    def _tooltip_formula(
        self, header: str, linha: OrcamentoItemCusteioLinhaResumo
    ) -> str | None:
        """Return a 3-block per-cell tooltip with the line's real numbers, or None.

        Every calculated column is documented with: (1) a plain-language rule,
        (2) the generic formula, and (3) the substitution with the line's real
        values and the result. Machine €/hour is back-derived from the stored
        cost and time so the substitution stays exact without a DB lookup; when a
        value is missing the substitution is omitted but the rule/formula remain.
        """
        qt = linha.quantidade
        ml_orla_total = (linha.ml_orla_fina or Decimal("0")) + (
            linha.ml_orla_grossa or Decimal("0")
        )
        fator = fator_desperdicio(linha.desperdicio_percentagem)

        # Quantities: the chain (modules × piece × component) and the total.
        if header in ("QT mod", "QT und", "QT total"):
            return self._tooltip_quantidade(header, linha)

        # Measure expressions: rule + formula + substituted value.
        if header == "Comp":
            return self._tooltip_medida("Comprimento", linha.comp, linha.comp_real)
        if header == "Larg":
            return self._tooltip_medida("Largura", linha.larg, linha.larg_real)
        if header == "Esp":
            return self._tooltip_medida("Espessura", linha.esp, linha.esp_real)

        # Evaluated measures (real): the value and its origin.
        if header == "Comp real":
            return self._tooltip_medida_real(
                "Comprimento real", linha.comp, linha.comp_real
            )
        if header == "Larg real":
            return self._tooltip_medida_real("Largura real", linha.larg, linha.larg_real)
        if header == "Esp real":
            return self._tooltip_medida_real("Espessura real", linha.esp, linha.esp_real)

        if header == "Área m²" and linha.area_m2 is not None:
            return self._tooltip_3(
                "Área da peça: superfície de uma unidade, base do custo de MP e CNC.",
                "Área = Comp × Larg / 1.000.000 (mm² → m²)",
                f"= {format_quantity(linha.comp_real)} × "
                f"{format_quantity(linha.larg_real)} / 1.000.000 = "
                f"{format_quantity(linha.area_m2)} m²",
            )
        if header == "Perímetro ML" and linha.perimetro_ml is not None:
            return self._tooltip_3(
                "Perímetro da peça: contorno de uma unidade, base do custo de corte.",
                "Perímetro = 2 × (Comp + Larg) / 1000 (mm → m)",
                f"= 2 × ({format_quantity(linha.comp_real)} + "
                f"{format_quantity(linha.larg_real)}) / 1000 = "
                f"{format_quantity(linha.perimetro_ml)} ml",
            )

        if header == "Área acab. sup" and linha.area_acabamento_sup is not None:
            return self._tooltip_3(
                "Área de acabamento da face superior: só conta se a face tiver "
                "acabamento.",
                "Área acab. sup = Área × QT (se houver acabamento)",
                f"acabamento {linha.acabamento_face_sup or '—'}: "
                f"{format_quantity(linha.area_m2)} × {format_quantity(qt)} = "
                f"{format_quantity(linha.area_acabamento_sup)} m²",
            )
        if header == "Área acab. inf" and linha.area_acabamento_inf is not None:
            return self._tooltip_3(
                "Área de acabamento da face inferior: só conta se a face tiver "
                "acabamento.",
                "Área acab. inf = Área × QT (se houver acabamento)",
                f"acabamento {linha.acabamento_face_inf or '—'}: "
                f"{format_quantity(linha.area_m2)} × {format_quantity(qt)} = "
                f"{format_quantity(linha.area_acabamento_inf)} m²",
            )

        if header == "ML orla fina" and linha.ml_orla_fina is not None:
            return self._tooltip_3(
                "Metros de orla fina (0.4): lados orlados pelo código de orlas, "
                "multiplicados pela QT, mais a margem da orladora.",
                "ML orla fina = lados orlados × QT + margem",
                f"→ {format_quantity(linha.ml_orla_fina)} ml (QT {format_quantity(qt)})",
            )
        if header == "ML orla grossa" and linha.ml_orla_grossa is not None:
            return self._tooltip_3(
                "Metros de orla grossa (1.0): lados orlados pelo código de orlas, "
                "multiplicados pela QT, mais a margem da orladora.",
                "ML orla grossa = lados orlados × QT + margem",
                f"→ {format_quantity(linha.ml_orla_grossa)} ml (QT {format_quantity(qt)})",
            )

        if header == "Custo MP" and linha.custo_mp is not None:
            return self._tooltip_3(
                "Custo da matéria-prima (placa M2): área da peça pela quantidade, "
                "ao preço do material, acrescido do desperdício.",
                "Custo MP = Área × QT × preço × (1 + desp)",
                f"= {format_quantity(linha.area_m2)} m² × {format_quantity(qt)} × "
                f"{format_eur(linha.preco_liquido)} × {format_quantity(fator)} = "
                f"{format_eur(linha.custo_mp)}",
            )
        if header == "Custo ferragem" and linha.custo_ferragem is not None:
            if eh_unidade_ml(linha.unidade):
                return self._tooltip_3(
                    "Ferragem ao metro linear (SPP).",
                    "SPP ML total × preço × (1 + desp)",
                    f"= {format_quantity(linha.consumo_ml_total)} × "
                    f"{format_eur(linha.preco_liquido)} × "
                    f"{format_quantity(fator)} = "
                    f"{format_eur(linha.custo_ferragem)}",
                )
            return self._tooltip_3(
                "Ferragem à unidade.",
                "Qt total × preço × (1 + desp)",
                f"= {format_quantity(qt)} × {format_eur(linha.preco_liquido)} × "
                f"{format_quantity(fator)} = {format_eur(linha.custo_ferragem)}",
            )
        if header == "Custo orla fina" and linha.custo_orla_fina is not None:
            return self._tooltip_3(
                "Custo da orla fina: metros de orla ao preço por metro (convertido "
                "de m² pela largura da fita).",
                "Custo orla fina = ML orla fina × preço/ml",
                f"= {format_quantity(linha.ml_orla_fina)} ml → "
                f"{format_eur(linha.custo_orla_fina)}",
            )
        if header == "Custo orla grossa" and linha.custo_orla_grossa is not None:
            return self._tooltip_3(
                "Custo da orla grossa: metros de orla ao preço por metro "
                "(convertido de m² pela largura da fita).",
                "Custo orla grossa = ML orla grossa × preço/ml",
                f"= {format_quantity(linha.ml_orla_grossa)} ml → "
                f"{format_eur(linha.custo_orla_grossa)}",
            )
        if header == "Custo orlas" and linha.custo_orlas is not None:
            return self._tooltip_3(
                "Custo total de orlas: soma das orlas fina e grossa da peça.",
                "Custo orlas = orla fina + orla grossa",
                f"= {format_eur(linha.custo_orla_fina)} + "
                f"{format_eur(linha.custo_orla_grossa)} = "
                f"{format_eur(linha.custo_orlas)}",
            )
        if header == "Custo acabamento" and linha.custo_acabamento is not None:
            return self._tooltip_3(
                "Custo de acabamento: área acabada de cada face ao preço do "
                "acabamento, acrescido do desperdício.",
                "Custo acabamento = Σ faces (área acab. × preço × (1 + desp))",
                f"= sup {format_quantity(linha.area_acabamento_sup)} m² + "
                f"inf {format_quantity(linha.area_acabamento_inf)} m² → "
                f"{format_eur(linha.custo_acabamento)}",
            )
        if header == "Custo corte" and linha.custo_corte is not None:
            preco, setup = self._tarifas_ml_valores_tooltip(linha, ("CORTE",))
            formula = "Custo corte = perímetro × QT × tarifa €/ML"
            if setup is not None:
                formula += " + QT × setup €/peça"
            return self._tooltip_3(
                "Custo de corte: perímetro da peça cortado na seccionadora, "
                "cobrado ao metro linear, mais movimentação por peça.",
                formula,
                self._com_tarifa(
                    self._substituicao_custo_corte(linha, qt, preco, setup),
                    self._tarifa_ml_tooltip(linha, ("CORTE",)),
                ),
            )
        if header == "Custo orlagem" and linha.custo_orlagem is not None:
            preco_curto, preco_longo, limite, setup = self._tarifas_lado_valores_tooltip(
                linha
            )
            formula = "Custo orlagem = Σ(preço por lado orlado) × QT"
            if setup is not None:
                formula += " + QT × setup €/peça"
            return self._tooltip_3(
                "Custo de orlagem: cada lado orlado da peça é cobrado pelo escalão "
                "da sua medida real, mais movimentação por peça.",
                formula,
                self._com_tarifa(
                    self._substituicao_custo_orlagem_lados(
                        linha, qt, preco_curto, preco_longo, limite, setup
                    ),
                    self._tarifa_lado_tooltip(linha),
                ),
            )
        if header == "Custo CNC" and linha.custo_cnc is not None:
            if getattr(linha, "tipo_linha", None) == FERRAGEM or linha.area_m2 is None:
                return self._tooltip_cnc_tempo(linha, qt)
            escalao = self._descricao_escalao_cnc_tooltip(linha)
            substituicao_cnc = (
                f"= área {format_quantity(linha.area_m2)} m² × QT "
                f"{format_quantity(qt)} → {format_eur(linha.custo_cnc)}"
            )
            if escalao:
                substituicao_cnc = f"{escalao}\n{substituicao_cnc}"
            return self._tooltip_3(
                "Custo de CNC: maquinação cobrada pelo escalão de área da peça, "
                "multiplicada pela quantidade.",
                "Custo CNC = preço do escalão (por área) × QT",
                self._com_tarifa(
                    substituicao_cnc,
                    self._tarifa_cnc_tooltip(linha),
                ),
            )
        if header == "Custo mont./manual" and linha.custo_montagem_manual is not None:
            return self._tooltip_montagem_manual(linha, qt)
        if header == "Custo produção" and linha.custo_producao is not None:
            fator = self._fator_serie_aplicado(linha)
            custo_revestimento = getattr(linha, "custo_revestimento", None)
            parciais = (
                f"{format_eur(linha.custo_corte)} + "
                f"{format_eur(linha.custo_orlagem)} + "
                f"{format_eur(linha.custo_cnc)} + "
                + (
                    f"{format_eur(custo_revestimento)} + "
                    if custo_revestimento is not None
                    else ""
                )
                + f"{format_eur(linha.custo_montagem_manual)}"
            )
            if fator is not None:
                substituicao = (
                    f"= ({parciais}) × fator {format_quantity(fator)} = "
                    f"{format_eur(linha.custo_producao)}"
                )
            else:
                substituicao = f"= {parciais} = {format_eur(linha.custo_producao)}"
            return self._tooltip_3(
                "Custo de produção da peça: soma dos custos de corte, orlagem, CNC, "
                "revestimento e montagem/manual, multiplicada pelo fator série "
                "quando definido.",
                "Custo produção = (corte + orlagem + CNC + revestimento + "
                "mont./manual) × fator série",
                substituicao,
            )
        if header == "Tempo corte" and linha.tempo_corte is not None:
            return self._tooltip_3(
                self.TEMPO_INFORMATIVO,
                "Tempo corte = QT × tempo de corte por peça",
                f"= QT {format_quantity(qt)} → "
                f"{format_quantity(linha.tempo_corte)} min",
            )
        if header == "Tempo orlagem" and linha.tempo_orlagem is not None:
            return self._tooltip_3(
                self.TEMPO_INFORMATIVO,
                "Tempo orlagem = ML de orla × tempo por ML",
                f"= {format_quantity(ml_orla_total)} ml → "
                f"{format_quantity(linha.tempo_orlagem)} min",
            )
        if header == "Tempo CNC" and linha.tempo_cnc is not None:
            qt_calc = qt if qt is not None else Decimal("1")
            minutos_por_peca = linha.tempo_cnc / qt_calc if qt_calc else None
            setup = getattr(linha, "tempo_setup", None)
            nota_setup = (
                f"   (o setup {format_quantity(setup)} min aparece em Tempo setup)"
                if setup
                else ""
            )
            return self._tooltip_3(
                self.TEMPO_INFORMATIVO,
                "Tempo CNC = tempo por peça × QT",
                f"= {format_quantity(minutos_por_peca)} min/peça × QT "
                f"{format_quantity(qt_calc)} = {format_quantity(linha.tempo_cnc)} min"
                f"{nota_setup}",
            )
        if header == "Tempo montagem" and linha.tempo_montagem is not None:
            return self._tooltip_3(
                self.TEMPO_INFORMATIVO,
                "Tempo montagem = QT × tempo de montagem por peça "
                "(os mesmos minutos do Custo mont./manual)",
                f"= QT {format_quantity(qt)} → "
                f"{format_quantity(linha.tempo_montagem)} min",
            )
        if header == "Tempo manual" and linha.tempo_manual is not None:
            return self._tooltip_3(
                self.TEMPO_INFORMATIVO,
                "Tempo manual = QT × tempo manual por peça "
                "(os mesmos minutos do Custo mont./manual)",
                f"= QT {format_quantity(qt)} → "
                f"{format_quantity(linha.tempo_manual)} min",
            )
        if header == "Tempo setup" and linha.tempo_setup is not None:
            return self._tooltip_3(
                self.TEMPO_INFORMATIVO,
                "Tempo setup = soma dos setups das operações",
                f"= {format_quantity(linha.tempo_setup)} min",
            )
        if header == "Tipo produção" and linha.tipo_producao:
            return (
                f"Custos de produção desta linha calculados com tarifas "
                f"{linha.tipo_producao}.\n"
                "O tipo vem do padrão da versão ou da exceção do item (página de "
                "Items)."
            )
        if header == "Fator série" and self._linha_calcula_total(linha):
            return (
                "Fator manual que multiplica APENAS o custo de produção da linha.\n"
                "Vazio = 1,00. Ex.: 0,90 reduz o custo de produção em 10%."
            )
        if header == "Custo total" and linha.custo_total is not None:
            return self._tooltip_3(
                "Custo total da linha: soma de matéria-prima, ferragens, orlas, "
                "acabamento e produção, descontando os custos marcados em Excluir.",
                "Custo total = MP + ferragem + orlas + acabamento + produção "
                "(− excluídos)",
                f"= MP {format_eur(linha.custo_mp)} + "
                f"ferragem {format_eur(linha.custo_ferragem)} + "
                f"orlas {format_eur(linha.custo_orlas)} + "
                f"acab {format_eur(linha.custo_acabamento)} + "
                f"prod {format_eur(linha.custo_producao)} = "
                f"{format_eur(linha.custo_total)}",
            )

        return None

    def _tooltip_3(
        self, descricao: str, formula: str, substituicao: str | None
    ) -> str:
        """Join the three tooltip blocks (rule, formula, substitution)."""
        blocos = [descricao, formula]
        if substituicao:
            blocos.append(substituicao)
        return "\n".join(blocos)

    def _custo_hora_derivado(self, custo, tempo_min):
        """Back-derive a machine €/hour from a stored cost and time (or None)."""
        custo_v = custo if isinstance(custo, Decimal) else None
        tempo_v = tempo_min if isinstance(tempo_min, Decimal) else None
        if custo_v is None or not tempo_v:
            return None
        return custo_v * Decimal("60") / tempo_v

    def _fator_serie_aplicado(self, linha) -> Decimal | None:
        """Return the line's fator série when it actually affects the cost."""
        fator = linha.fator_serie if isinstance(linha.fator_serie, Decimal) else None
        if fator is None or fator <= 0:
            return None
        return fator

    def _usar_serie_linha(self, linha) -> bool:
        """Return True when the line's production costs used SERIE tariffs."""
        return normalize_tipo_producao(linha.tipo_producao) == TIPO_PRODUCAO_SERIE

    def _maquina_da_linha_por_tipo(self, linha, tipos: tuple):
        """Resolve a line machine by type from the cached active machines."""
        for codigo in (linha.maquina or "").split(";"):
            maquina = self._maquinas_por_codigo.get(codigo.strip())
            if maquina is not None and (maquina.tipo or "").upper() in tipos:
                return maquina
        return None

    def _tarifas_ml_valores_tooltip(self, linha, tipos: tuple):
        """Return the effective ML price and setup used by the production cost."""
        maquina = self._maquina_da_linha_por_tipo(linha, tipos)
        if maquina is None:
            return None, None
        usar_serie = self._usar_serie_linha(linha)
        preco, _ = escolher_tarifa(
            getattr(maquina, "preco_ml_std", None),
            getattr(maquina, "preco_ml_serie", None),
            usar_serie,
        )
        setup, _ = escolher_tarifa(
            getattr(maquina, "custo_setup_peca_std", None),
            getattr(maquina, "custo_setup_peca_serie", None),
            usar_serie,
        )
        return preco, setup

    def _tarifas_lado_valores_tooltip(self, linha):
        """Return ORLAGEM short/long side tariff, limit and setup for tooltip."""
        maquina = self._maquina_da_linha_por_tipo(linha, ("ORLAGEM",))
        if maquina is None:
            return None, None, Decimal("1500"), None
        usar_serie = self._usar_serie_linha(linha)
        preco_curto, _ = escolher_tarifa(
            getattr(maquina, "preco_lado_curto_std", None),
            getattr(maquina, "preco_lado_curto_serie", None),
            usar_serie,
        )
        preco_longo, _ = escolher_tarifa(
            getattr(maquina, "preco_lado_longo_std", None),
            getattr(maquina, "preco_lado_longo_serie", None),
            usar_serie,
        )
        setup, _ = escolher_tarifa(
            getattr(maquina, "custo_setup_peca_std", None),
            getattr(maquina, "custo_setup_peca_serie", None),
            usar_serie,
        )
        limite = normalizar_numero(getattr(maquina, "limite_lado_mm", None))
        return preco_curto, preco_longo, limite or Decimal("1500"), setup

    def _substituicao_custo_corte(self, linha, qt, preco, setup) -> str:
        """Build the substituted cut-cost breakdown."""
        perimetro = linha.perimetro_ml
        total = linha.custo_corte
        if perimetro is None or preco is None:
            return (
                f"= {format_quantity(perimetro)} ml × {format_quantity(qt)} → "
                f"{format_eur(total)}"
            )

        qt_calc = qt if qt is not None else Decimal("1")
        parcela_ml = perimetro * qt_calc * preco
        formula = (
            f"= (perímetro {format_quantity(perimetro)} ml × QT "
            f"{format_quantity(qt_calc)} × {format_quantity(preco)} €/ML)"
        )
        if setup is None:
            return f"{formula}\n= {format_eur(total)}"

        parcela_setup = qt_calc * setup
        formula += (
            f" + (QT {format_quantity(qt_calc)} × setup "
            f"{format_quantity(setup)} €/peça)"
        )
        return (
            f"{formula}\n"
            f"= {format_eur(parcela_ml)} + {format_eur(parcela_setup)}\n"
            f"= {format_eur(total)}"
        )

    def _substituicao_custo_orlagem_lados(
        self, linha, qt, preco_curto, preco_longo, limite, setup
    ) -> str:
        """Build the substituted edge-side production-cost breakdown."""
        total = linha.custo_orlagem
        if preco_curto is None or preco_longo is None:
            return f"= {format_eur(total)}"

        digitos = digitos_orla(getattr(linha, "codigo_orlas", None))
        if digitos is None or all(digito == 0 for digito in digitos):
            return f"= sem lados orlados → {format_eur(total)}"

        qt_calc = qt if qt is not None else Decimal("1")
        comp = normalizar_numero(getattr(linha, "comp_real", None))
        larg = normalizar_numero(getattr(linha, "larg_real", None))
        medidas = (comp, comp, larg, larg)
        curto = longo = 0
        for digito, medida in zip(digitos, medidas, strict=True):
            if digito not in (ORLA_FINA, ORLA_GROSSA):
                continue
            if medida is None:
                return f"= dados de medida em falta → {format_eur(total)}"
            if medida <= limite:
                curto += 1
            else:
                longo += 1

        if curto == 0 and longo == 0:
            return f"= sem lados orlados → {format_eur(total)}"

        parcela_curto = Decimal(curto) * preco_curto
        parcela_longo = Decimal(longo) * preco_longo
        custo_lados_unit = parcela_curto + parcela_longo
        partes = []
        if longo:
            partes.append(
                f"({longo} lados > {format_quantity(limite)}mm × "
                f"{self._format_euro_compacto(preco_longo)})"
            )
        if curto:
            partes.append(
                f"({curto} lados ≤ {format_quantity(limite)}mm × "
                f"{self._format_euro_compacto(preco_curto)})"
            )
        primeira_linha = (
            f"= {' + '.join(partes)} = {self._format_euro_compacto(custo_lados_unit)}"
        )

        setup_calc = setup or Decimal("0")
        total_setup = qt_calc * setup_calc
        segunda_linha = (
            f"= {self._format_euro_compacto(custo_lados_unit)} × QT "
            f"{format_quantity(qt_calc)}"
        )
        if setup is not None:
            segunda_linha += (
                f" + (QT {format_quantity(qt_calc)} × setup "
                f"{self._format_euro_compacto(setup_calc)})"
            )
        segunda_linha += f" = {self._format_euro_compacto(total)}"
        return (
            f"{primeira_linha}\n"
            f"{segunda_linha}"
        )

    def _escalao_cnc_da_linha(self, linha):
        """Return the CNC area tier selected for the line, or None."""
        maquina = self._maquina_da_linha_por_tipo(linha, ("CNC",))
        if maquina is None:
            return None
        return selecionar_escalao_area(
            self._escaloes_por_maquina.get(maquina.id, []), linha.area_m2
        )

    def _descricao_escalao_cnc_tooltip(self, linha) -> str | None:
        """Describe the CNC tier selected for a line."""
        escalao = self._escalao_cnc_da_linha(linha)
        if escalao is None:
            return None
        return (
            f"Nível {escalao.nivel} "
            f"({self._format_area_limite_cnc(getattr(escalao, 'area_max_m2', None))}) "
            f"— peça com {format_quantity(linha.area_m2)} m²"
        )

    def _format_area_limite_cnc(self, area_max_m2) -> str:
        """Format a CNC tier limit for the tooltip."""
        if area_max_m2 is None:
            return "sem limite"
        try:
            area = (
                area_max_m2
                if isinstance(area_max_m2, Decimal)
                else Decimal(str(area_max_m2))
            )
            area_txt = format(area.quantize(Decimal("0.01")), "f").replace(".", ",")
            return f"até {area_txt} m²"
        except (InvalidOperation, ValueError):
            return f"até {format_quantity(area_max_m2)} m²"

    def _descrever_tarifa(self, valor_std, valor_serie, usar_serie, unidade) -> str | None:
        """Build the "tarifa SERIE/STD ..." note for a tooltip (or None)."""
        valor, fallback = escolher_tarifa(valor_std, valor_serie, usar_serie)
        if valor is None:
            return None
        if usar_serie and fallback:
            return (
                f"tarifa STD {format_eur(valor)}{unidade} "
                "(SERIE não definida — fallback)"
            )
        tipo = TIPO_PRODUCAO_SERIE if usar_serie else TIPO_PRODUCAO_STD
        return f"tarifa {tipo} {format_eur(valor)}{unidade}"

    def _tarifa_ml_tooltip(self, linha, tipos: tuple) -> str | None:
        """Tariff note (€/ML) of the line's cut machine, or None."""
        maquina = self._maquina_da_linha_por_tipo(linha, tipos)
        if maquina is None:
            return None
        return self._descrever_tarifa(
            maquina.preco_ml_std,
            maquina.preco_ml_serie,
            self._usar_serie_linha(linha),
            "/ML",
        )

    def _tarifa_lado_tooltip(self, linha) -> str | None:
        """Tariff note (€/lado) of the line's edging machine, or None."""
        maquina = self._maquina_da_linha_por_tipo(linha, ("ORLAGEM",))
        if maquina is None:
            return None
        usar_serie = self._usar_serie_linha(linha)
        curto, fallback_curto = escolher_tarifa(
            maquina.preco_lado_curto_std,
            maquina.preco_lado_curto_serie,
            usar_serie,
        )
        longo, fallback_longo = escolher_tarifa(
            maquina.preco_lado_longo_std,
            maquina.preco_lado_longo_serie,
            usar_serie,
        )
        if curto is None or longo is None:
            return None
        limite = normalizar_numero(maquina.limite_lado_mm) or Decimal("1500")
        tipo = TIPO_PRODUCAO_SERIE if usar_serie else TIPO_PRODUCAO_STD
        texto = (
            f"tarifa {tipo} {self._format_euro_compacto(curto)}/lado "
            f"≤{format_quantity(limite)}mm · "
            f"{self._format_euro_compacto(longo)}/lado >{format_quantity(limite)}mm"
        )
        if usar_serie and (fallback_curto or fallback_longo):
            texto += " (SERIE não definida — fallback)"
        return texto

    def _tarifa_cnc_tooltip(self, linha) -> str | None:
        """Tariff note (€/peça do escalão) of the line's CNC machine, or None."""
        maquina = self._maquina_da_linha_por_tipo(linha, ("CNC",))
        if maquina is None:
            return None
        escalao = selecionar_escalao_area(
            self._escaloes_por_maquina.get(maquina.id, []), linha.area_m2
        )
        if escalao is None:
            return None
        return self._descrever_tarifa(
            escalao.preco_peca_std,
            escalao.preco_peca_serie,
            self._usar_serie_linha(linha),
            "/peça",
        )

    def _tarifa_cnc_hora_tooltip(self, linha) -> str | None:
        """Tariff note (€/h) of the line's CNC machine, or None."""
        maquina = self._maquina_da_linha_por_tipo(linha, ("CNC",))
        if maquina is None:
            return None
        return self._descrever_tarifa(
            getattr(maquina, "custo_hora", None),
            getattr(maquina, "custo_hora_serie", None),
            self._usar_serie_linha(linha),
            "/h",
        )

    def _tarifa_hora_tooltip(self, linha) -> str | None:
        """Tariff note (€/h) of the line's manual/assembly machine, or None."""
        maquina = None
        if linha.def_maquina_id is not None:
            maquina = self._maquinas_por_id.get(linha.def_maquina_id)
        if maquina is None:
            maquina = self._maquina_da_linha_por_tipo(linha, ("MONTAGEM", "MANUAL"))
        if maquina is None:
            return None
        return self._descrever_tarifa(
            maquina.custo_hora,
            maquina.custo_hora_serie,
            self._usar_serie_linha(linha),
            "/h",
        )

    def _com_tarifa(self, substituicao: str, tarifa: str | None) -> str:
        """Append the tariff note to a tooltip substitution block."""
        if not tarifa:
            return substituicao
        return f"{substituicao}\n{tarifa}"

    @staticmethod
    def _format_euro_compacto(valor) -> str:
        """Format currency without the UI space before the euro sign."""
        return format_eur(valor).replace(" €", "€")

    def _tooltip_cnc_tempo(
        self, linha: OrcamentoItemCusteioLinhaResumo, qt
    ) -> str:
        """3-block tooltip for hardware CNC cost by machine time."""
        custo = linha.custo_cnc
        tempo_variavel = linha.tempo_cnc
        setup = normalizar_numero(getattr(linha, "tempo_setup", None)) or Decimal("0")
        tempo_total = None
        if tempo_variavel is not None:
            tempo_total = tempo_variavel + setup
        elif setup:
            tempo_total = setup
        custo_hora = self._custo_hora_derivado(custo, tempo_total)

        if tempo_variavel is None:
            formula = "Custo CNC = (tempo / 60) × custo/hora da máquina"
            substituicao = (
                f"= tempo / 60 × custo/hora = {format_eur(custo)}"
            )
        elif setup:
            formula = "Custo CNC = (setup + tempo por peça × QT) / 60 × custo/hora"
            qt_calc = qt if qt is not None else Decimal("1")
            minutos_por_peca = tempo_variavel / qt_calc if qt_calc else None
            substituicao = (
                f"= ({format_quantity(setup)} setup + "
                f"{format_quantity(minutos_por_peca)} min/peça × QT "
                f"{format_quantity(qt_calc)}) / 60 × "
                f"{format_eur(custo_hora)}/h\n"
                f"= {format_quantity(tempo_total)} min / 60 × "
                f"{format_quantity(custo_hora)} = {format_eur(custo)}"
            )
        else:
            formula = "Custo CNC = (tempo / 60) × custo/hora da máquina"
            qt_calc = qt if qt is not None else Decimal("1")
            minutos_por_peca = tempo_variavel / qt_calc if qt_calc else None
            substituicao = (
                f"= {format_quantity(minutos_por_peca)} min/peça × QT "
                f"{format_quantity(qt_calc)} = {format_quantity(tempo_variavel)} min\n"
                f"= {format_quantity(tempo_variavel)} / 60 × "
                f"{format_eur(custo_hora)} = {format_eur(custo)}"
            )

        return self._tooltip_3(
            "Custo de CNC por tempo: minutos de maquinação da ferragem, ao custo/hora da máquina CNC.",
            formula,
            self._com_tarifa(
                substituicao,
                self._tarifa_cnc_hora_tooltip(linha),
            ),
        )

    def _tooltip_montagem_manual(
        self, linha: OrcamentoItemCusteioLinhaResumo, qt
    ) -> str:
        """3-block tooltip for the assembly/manual cost (piece or manual line)."""
        custo = linha.custo_montagem_manual
        if linha.tipo_linha == OPERACAO_MANUAL:
            minutos = linha.minutos_unitarios
            if minutos is None and linha.tempo_manual is not None and qt:
                minutos = linha.tempo_manual / qt
            custo_hora = self._custo_hora_derivado(custo, linha.tempo_manual)
            maquina = linha.maquina or "—"
            return self._tooltip_3(
                f"Trabalho avulso cobrado ao tempo na máquina {maquina}.",
                "Custo = minutos × QT / 60 × custo/hora",
                self._com_tarifa(
                    f"= {format_quantity(minutos)} × {format_quantity(qt)} / 60 × "
                    f"{format_eur(custo_hora)} = {format_eur(custo)}",
                    self._tarifa_hora_tooltip(linha),
                ),
            )

        tempo_total = (
            (linha.tempo_montagem or Decimal("0"))
            + (linha.tempo_manual or Decimal("0"))
            + (linha.tempo_setup or Decimal("0"))
        )
        custo_hora = self._custo_hora_derivado(custo, tempo_total)
        return self._tooltip_3(
            "Custo de montagem/trabalho manual: tempo das operações de montagem e "
            "manual da peça, ao custo/hora da máquina.",
            "Custo mont./manual = (tempo / 60) × custo/hora da máquina",
            self._com_tarifa(
                f"= {format_quantity(tempo_total)} min / 60 × "
                f"{format_eur(custo_hora)} = {format_eur(custo)}",
                self._tarifa_hora_tooltip(linha),
            ),
        )

    def _tooltip_quantidade(
        self, header: str, linha: OrcamentoItemCusteioLinhaResumo
    ) -> str:
        """3-block tooltip for the quantity columns (QT mod / QT und / QT total).

        Uses the resolved chain (modules × composite × component) so QT total is
        shown with the effective division quantity, e.g. "3 × 1 × 5 = 15".
        """
        resultado = self._quantidades_por_linha.get(linha.id)

        if linha.tipo_linha == DIVISAO_INDEPENDENTE:
            modulos = resultado.qt_total if resultado is not None else linha.qt_mod
            return self._tooltip_3(
                "Número de módulos do bloco: aplica-se a todas as linhas abaixo "
                "até à próxima divisão independente.",
                "qt_mod efetivo do bloco = nº de módulos da divisão",
                f"= {format_quantity(modulos)} módulos",
            )

        if resultado is None:  # defensive: chain not computed yet
            return self._tooltip_3(
                "Quantidades da linha.",
                "QT total = qt_mod efetivo × qt_und",
                f"= {format_quantity(linha.quantidade)}",
            )

        descricoes = {
            "QT mod": "Cadeia de quantidades: módulos × peça (× componente). "
            "Read-only nas peças; só editável na linha de divisão.",
            "QT und": "Quantidade por módulo/peça (editável). É aqui que se "
            "definem as quantidades (ex.: 5 dobradiças, 2 suportes).",
            "QT total": "Quantidade total da linha (entra nas áreas, custos e "
            "tempos).",
        }
        cadeia = " × ".join(format_quantity(fator) for fator in resultado.cadeia)
        return self._tooltip_3(
            descricoes.get(header, "Quantidades da linha."),
            "QT total = qt_mod efetivo × qt_und (× qt_und composta se componente)",
            f"= {cadeia} = {format_quantity(resultado.qt_total)}",
        )

    def _substituir_variaveis_medida(self, texto: str) -> str:
        """Replace the item variables (H/L/P...) in an expression with their mm values."""
        contexto = construir_contexto_item(
            self.item.altura, self.item.largura, self.item.profundidade
        )

        def _repl(match: "re.Match[str]") -> str:
            valor = contexto.get(match.group(0).upper())
            return format_quantity(valor) if valor is not None else match.group(0)

        return re.sub(r"[A-Za-z_]\w*", _repl, texto)

    def _tooltip_medida(self, label, raw, real) -> str | None:
        """3-block tooltip for a measure cell that holds an expression.

        Shows the (uppercased) expression, the substitution with the item's real
        variable values when present, and the evaluated result in mm
        (e.g. "L/5*2 → 2100/5*2 = 840 mm").
        """
        if real is None:
            return None

        texto = normalizar_variaveis_medida((raw or "").strip())
        tem_variavel = any(c.isalpha() for c in texto)
        tem_operador = any(c in "+-*/()" for c in texto)
        if not texto or not (tem_variavel or tem_operador):
            return None  # plain number: no formula tooltip needed

        meio = ""
        if tem_variavel:
            substituido = self._substituir_variaveis_medida(texto)
            if substituido != texto:
                meio = f" → {substituido}"

        return self._tooltip_3(
            f"{label} da peça: medida avaliada no contexto do item "
            "(H=altura, L=largura, P=profundidade).",
            f"{label} = expressão escrita pelo utilizador",
            f"= {texto}{meio} = {format_mm(real)}",
        )

    def _tooltip_medida_real(self, label, raw, real) -> str | None:
        """3-block tooltip for an evaluated measure (Comp/Larg/Esp real)."""
        if real is None:
            return None

        texto = normalizar_variaveis_medida((raw or "").strip())
        origem = (
            f"avaliado da expressão «{texto}»"
            if texto
            else "herdado (material / medida do item)"
        )
        return self._tooltip_3(
            f"{label}: medida em mm já avaliada, usada nos cálculos da linha.",
            f"{label} = {origem}",
            f"= {format_mm(real)}",
        )

    def _on_cell_changed_sinal(self, row: int, column: int) -> None:
        """Adiar o tratamento da célula editada para fora do sinal do Qt.

        O ``cellChanged`` dispara QUANDO o Qt está a escrever o valor dentro da
        célula (o editor a fazer commit, o Enter do fluxo rápido, o visto de
        uma exclusão). Gravar e redesenhar a linha ali mesmo substituía a
        célula que o Qt ainda tinha nas mãos: memória libertada em uso, e o
        Martelo fechava-se sem mensagem nenhuma. Apanhado pelo registo de
        crashes a 18-09-2026 (Enter numa medida do 260932_01) --
        ``_preencher_linha`` -> ``setItem`` dentro do ``commitData``.

        As mudanças feitas pelo próprio programa (tabela a carregar) continuam a
        ser ignoradas já aqui, enquanto a bandeira ainda diz a verdade.
        """
        if self._carregando_tabela:
            return
        QTimer.singleShot(0, lambda r=row, c=column: self._on_cell_changed(r, c))

    def _on_cell_changed(self, row: int, column: int) -> None:
        """Save an edited quantity/measure cell and recompute the line."""
        if self._carregando_tabela:
            return

        header = self.TABLE_HEADERS[column]
        linha = self._custeio_by_row.get(row)
        if linha is None:
            return

        if header in self.EXCLUSAO_COLUMNS:
            self._on_exclusao_changed(row, column, header, linha)
            return

        if not self._coluna_editavel(header, linha):
            return

        if header == "Fator série":
            self._on_fator_serie_changed(row, column, linha)
            return

        # On a normal piece/material line, Esp normally comes from the material:
        # confirm before accepting a manual edit.
        if header == "Esp" and linha.tipo_linha not in (
            DIVISAO_INDEPENDENTE,
            PECA_COMPOSTA,
        ):
            if not self._confirmar_edicao_espessura():
                self.carregar()  # discard the manual edit
                return

        item = self.table.item(row, column)
        novo_valor = item.text().strip() if item is not None else ""

        # Só o campo editado segue para o serviço; os outros ficam como estão
        # na base (e não como o ecrã os mostrava ao carregar: outro colega
        # pode tê-los mudado entretanto).
        valores = dict.fromkeys(("qt_mod", "qt_und", "comp", "larg", "esp"), NAO_MEXER)
        descricao = None
        descricao_livre = None
        if header == "Descrição livre":
            # On a division the text is its identity (descricao); on every other
            # line it is a free note kept in the dedicated descricao_livre field.
            if linha.tipo_linha == DIVISAO_INDEPENDENTE:
                descricao = novo_valor
            else:
                descricao_livre = novo_valor
        else:
            # Comp/Larg/Esp accept variable expressions: store them with the
            # variable letters uppercased (the evaluator is case-insensitive).
            if header in ("Comp", "Larg", "Esp"):
                novo_valor = normalizar_variaveis_medida(novo_valor)
            valores[self.EDITABLE_COLUMNS[header]] = novo_valor

        try:
            # «2.400» escrito à mão: não se adivinha se é 2400 ou 2,4. Só aqui
            # (o que o utilizador escreve); o configurador manda «366.667» a sério.
            if header != "Descrição livre" and milhar_ambiguo(novo_valor):
                raise ValueError(f"{header}: {mensagem_milhar_ambiguo(novo_valor)}")
            with SessionLocal() as session:
                service = OrcamentoItemCusteioLinhaService(session)
                # Fast inline edit: save only this line; the costs (full pipeline)
                # stay on the Atualizar button. Quantities DO propagate (a division
                # governs the block below; a composite parent's qt_und reaches its
                # components), so qt edits reload the whole table.
                resumo = service.atualizar_medidas_linha(
                    linha.id,
                    qt_mod=valores["qt_mod"],
                    qt_und=valores["qt_und"],
                    comp=valores["comp"],
                    larg=valores["larg"],
                    esp=valores["esp"],
                    descricao=descricao,
                    descricao_livre=descricao_livre,
                    propagar_item=False,
                )
        except ValueError as error:
            # Avoid a recursive cellChanged loop: restore only this row while
            # the table signal guard is active.
            self._atualizar_linha_visivel(row, linha)
            self._aplicar_avisos_medidas(linha.id)
            self.status_label.setText(str(error))
            return
        except SQLAlchemyError:
            self._atualizar_linha_visivel(row, linha)
            self.status_label.setText("Não foi possível atualizar a linha de custeio.")
            return

        if header in ("QT mod", "QT und"):
            # A quantity edit may change other lines (division block / composite
            # components): reload so every QT mod chain / QT total is consistent.
            self.carregar()
            if linha.tipo_linha == DIVISAO_INDEPENDENTE:
                self.status_label.setText("Quantidades do bloco atualizadas.")
            else:
                self.status_label.setText(
                    "Quantidades atualizadas. Use Atualizar para recalcular custos."
                )
            return

        if resumo is not None:
            self._atualizar_linha_visivel(row, resumo)
            self._atualizar_avisos_da_linha(resumo.id)
        if resumo is not None and any(
            aviso.linha_id == resumo.id for aviso in self._avisos_medidas
        ):
            self.status_label.setText(
                "Linha atualizada. Ainda há medidas sem valor nesta linha (a "
                "âmbar): escreva-as em números. Use Atualizar para recalcular custos."
            )
            return
        self.status_label.setText(
            "Linha atualizada (medidas). Use Atualizar para recalcular custos."
        )

    def _on_exclusao_changed(
        self, row: int, column: int, header: str, linha: OrcamentoItemCusteioLinhaResumo
    ) -> None:
        """Save a cost-exclusion checkbox change and recompute the total."""
        if not self._linha_calcula_total(linha):
            return

        item = self.table.item(row, column)
        excluir = item is not None and item.checkState() == Qt.CheckState.Checked

        try:
            with SessionLocal() as session:
                OrcamentoItemCusteioLinhaService(session).atualizar_exclusao_linha(
                    linha.id, self.EXCLUSAO_COLUMNS[header], excluir
                )
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível atualizar a exclusão de custo.")
            return

        self.carregar()
        self.status_label.setText("Custo total recalculado.")

    def _on_fator_serie_changed(
        self, row: int, column: int, linha: OrcamentoItemCusteioLinhaResumo
    ) -> None:
        """Save an edited fator série and recompute the line's production cost."""
        item = self.table.item(row, column)
        novo_valor = item.text().strip() if item is not None else ""

        try:
            with SessionLocal() as session:
                resumo = OrcamentoItemCusteioLinhaService(
                    session
                ).atualizar_fator_serie_linha(linha.id, novo_valor or None)
        except (SQLAlchemyError, ValueError):
            self.status_label.setText(
                "Fator série inválido (use um número maior que 0; vazio = 1,00)."
            )
            self.carregar()
            return

        if resumo is not None:
            self._atualizar_linha_visivel(row, resumo)
        self.status_label.setText("Fator série atualizado (custo de produção e total).")

    def _confirmar_edicao_espessura(self) -> bool:
        """Ask before letting the user override the material-derived Esp."""
        box = QMessageBox(self)
        box.setWindowTitle("Editar espessura")
        box.setText(
            "A espessura desta linha vem normalmente da matéria-prima. "
            "Deseja mesmo editar manualmente?"
        )
        sim = box.addButton("Sim, editar manualmente", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return box.clickedButton() is sim

    @classmethod
    def _recolher_excessos_material(cls, linhas):
        """Collect every active line whose calculated result exceeds its material."""
        excessos = []
        for linha in linhas:
            excesso = cls._limite_material_excedido(
                linha, linha.comp_real, linha.larg_real
            )
            if excesso is not None:
                tipo_limite, detalhes = excesso
                excessos.append((linha, tipo_limite, detalhes))
        return excessos

    @classmethod
    def _texto_excesso_material(cls, ocorrencia) -> str:
        """Format one offending piece/hardware line for the batch warning."""
        linha, _tipo_limite, detalhes = ocorrencia
        identificacao = (
            getattr(linha, "def_peca_codigo", None)
            or getattr(linha, "codigo", None)
            or getattr(linha, "descricao", None)
            or f"Linha {linha.id}"
        )
        tipo_linha = get_custeio_linha_type_label(linha.tipo_linha)
        material = cls._descricao_material_limite(linha)
        return "\n".join(
            [f"• {tipo_linha}: {identificacao}", f"  Material: {material}"]
            + [f"  {detalhe}" for detalhe in detalhes]
        )

    def _mostrar_excessos_material(self, excessos) -> bool:
        """Show all post-recalculation material-limit warnings in one dialog.

        Returns True when the user wants to review the source measures/formulas.
        The recalculated results remain stored in either choice; this is an
        informative production-feasibility warning, not a costing failure.
        """
        blocos = [self._texto_excesso_material(excesso) for excesso in excessos]
        limite_visivel = 8
        texto_visivel = "\n\n".join(blocos[:limite_visivel])
        if len(blocos) > limite_visivel:
            texto_visivel += (
                f"\n\n… e mais {len(blocos) - limite_visivel} linha(s). "
                "Use Mostrar detalhes para consultar todas."
            )

        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("Dimensões superiores à matéria-prima")
        box.setText(
            f"Foram encontradas {len(excessos)} linha(s) que excedem o formato "
            "da matéria-prima depois de calcular Comp real e Larg real."
        )
        box.setInformativeText(
            texto_visivel
            + "\n\nEstas peças/perfis não podem ser obtidos numa só placa ou perfil."
        )
        if len(blocos) > limite_visivel:
            box.setDetailedText("\n\n".join(blocos))

        manter = box.addButton(
            "Manter resultados", QMessageBox.ButtonRole.AcceptRole
        )
        manter.setToolTip(
            "Mantém os resultados calculados apesar dos limites dos materiais."
        )
        rever = box.addButton("Rever no Custeio", QMessageBox.ButtonRole.RejectRole)
        rever.setToolTip(
            "Fecha o aviso e seleciona a primeira linha para rever medidas ou fórmulas."
        )
        box.setDefaultButton(rever)
        box.setEscapeButton(rever)
        box.exec()
        return box.clickedButton() is rever

    @staticmethod
    def _descricao_material_limite(linha) -> str:
        """Return the most useful material identification for the warning."""
        for valor in (
            getattr(linha, "descricao_no_orcamento", None),
            getattr(linha, "descricao_materia_prima", None),
            getattr(linha, "ref_materia_prima", None),
            getattr(linha, "mat_default", None),
        ):
            texto = str(valor or "").strip()
            if texto:
                return texto
        return "material selecionado"

    @staticmethod
    def _limite_material_excedido(linha, comp_real, larg_real):
        """Describe actual dimensions beyond a PLACAS or ML material limit."""
        comp_peca = normalizar_numero(comp_real)
        larg_peca = normalizar_numero(larg_real)
        comp_material = normalizar_numero(getattr(linha, "comp_mp", None))
        larg_material = normalizar_numero(getattr(linha, "larg_mp", None))

        if eh_unidade_ml(getattr(linha, "unidade", None)):
            if (
                comp_peca is not None
                and comp_material is not None
                and comp_peca > comp_material
            ):
                return (
                    "ML",
                    [
                        f"Comprimento real: {format_mm(comp_peca)}",
                        f"Comprimento máximo do perfil (Comp MP): "
                        f"{format_mm(comp_material)}",
                    ],
                )
            return None

        familia = str(getattr(linha, "familia_materia_prima", None) or "")
        if familia.strip().upper() not in {"PLACA", "PLACAS"}:
            return None

        excedidas: list[str] = []
        if (
            comp_peca is not None
            and comp_material is not None
            and comp_peca > comp_material
        ):
            excedidas.append(
                f"Comprimento real: {format_mm(comp_peca)} > "
                f"Comp MP: {format_mm(comp_material)}"
            )
        if (
            larg_peca is not None
            and larg_material is not None
            and larg_peca > larg_material
        ):
            excedidas.append(
                f"Largura real: {format_mm(larg_peca)} > "
                f"Larg MP: {format_mm(larg_material)}"
            )
        if not excedidas:
            return None

        excedidas.insert(
            0,
            f"Peça: {format_mm(comp_peca)} × {format_mm(larg_peca)}",
        )
        excedidas.insert(
            1,
            f"Placa (Comp MP × Larg MP): {format_mm(comp_material)} × "
            f"{format_mm(larg_material)}",
        )
        return "PLACAS", excedidas

    def _selecionar_linha_excedida(self, ocorrencia) -> None:
        """Focus the first offending raw measure/formula after the table reload."""
        linha, _tipo_limite, detalhes = ocorrencia
        row = next(
            (
                atual_row
                for atual_row, atual in self._custeio_by_row.items()
                if atual.id == linha.id
            ),
            None,
        )
        if row is None:
            return

        excede_comp = any(
            detalhe.startswith("Comprimento real") for detalhe in detalhes
        )
        header = "Comp" if excede_comp else "Larg"
        column = self.TABLE_HEADERS.index(header)
        item = self.table.item(row, column)
        self.table.setCurrentCell(row, column)
        if item is not None:
            self.table.scrollToItem(item)

    def _get_linha_selecionada(self) -> OrcamentoItemCusteioLinhaResumo | None:
        """Return the cost line of the selected table row."""
        row = self.table.currentRow()
        if row < 0:
            return None

        return self._custeio_by_row.get(row)

    def _linhas_selecionadas(self) -> list[OrcamentoItemCusteioLinhaResumo]:
        """Return the cost lines of every selected table row."""
        rows = sorted(idx.row() for idx in self.table.selectionModel().selectedRows())
        linhas = [
            self._custeio_by_row[row] for row in rows if row in self._custeio_by_row
        ]
        if linhas:
            return linhas

        atual = self._get_linha_selecionada()
        return [atual] if atual is not None else []

    def repor_quantidade_da_regra_linhas(self) -> None:
        """Give the quantity rule back the control of the selected lines."""
        linhas = [
            linha
            for linha in self._linhas_selecionadas()
            if getattr(linha, "quantidade_editada_localmente", False)
        ]
        if not linhas:
            self.status_label.setText(
                "Nenhuma das linhas selecionadas tem a quantidade escrita à mão."
            )
            return

        try:
            with SessionLocal() as session:
                service = OrcamentoItemCusteioLinhaService(session)
                repostas = service.repor_quantidade_da_regra(
                    [linha.id for linha in linhas]
                )
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível repor a quantidade da regra.")
            return

        self.carregar()
        self.status_label.setText(
            f"{repostas} linha(s) voltaram a seguir a regra de quantidade. "
            "Carregue em «Atualizar» para a regra recalcular."
        )

    def _linha_aceita_material(self, linha: OrcamentoItemCusteioLinhaResumo) -> bool:
        """Return True when the line type can carry material (not division/composite)."""
        return linha.tipo_linha not in (DIVISAO_INDEPENDENTE, PECA_COMPOSTA, SEPARADOR)

    def inserir_separador_linha(self) -> None:
        """Insert a visual separation line below the selected line.

        Never splits a composite piece: if the selection is a composite header or
        a child, the separator goes AFTER the whole block (service rule).
        """
        linha = self._get_linha_selecionada()
        try:
            with SessionLocal() as session:
                OrcamentoItemCusteioLinhaService(session).inserir_separador(
                    self.item_id, linha.id if linha is not None else None
                )
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível inserir a linha de separação.")
            return

        self.carregar()
        if linha is not None and (
            linha.tipo_linha == PECA_COMPOSTA or linha.linha_pai_id is not None
        ):
            self.status_label.setText(
                "Linha de separação inserida após a peça composta "
                "(para não a partir)."
            )
        else:
            self.status_label.setText("Linha de separação inserida.")

    # --- Copy / cut / paste of cost lines (phase 8V.5) ------------------------

    def _instalar_atalhos_clipboard(self) -> None:
        """Bind Ctrl+C / Ctrl+X / Ctrl+V on the table (only when it has focus, so
        cell editors keep their own copy/paste)."""
        for sequencia, handler in (
            (QKeySequence.StandardKey.Copy, self.copiar_linhas),
            (QKeySequence.StandardKey.Cut, self.cortar_linhas),
            (QKeySequence.StandardKey.Paste, self.colar_linhas),
        ):
            atalho = QShortcut(sequencia, self.table)
            atalho.setContext(Qt.ShortcutContext.WidgetShortcut)
            atalho.activated.connect(handler)

    @classmethod
    def _clipboard_tem_conteudo(cls) -> bool:
        return cls._clipboard_custeio is not None and bool(
            cls._clipboard_custeio.linhas
        )

    def copiar_linhas(self) -> None:
        """Copy the selected lines (whole composite blocks) to the clipboard."""
        self._guardar_no_clipboard("COPIAR")

    def cortar_linhas(self) -> None:
        """Cut the selected lines: copied now, source removed on a successful paste."""
        self._guardar_no_clipboard("CORTAR")

    def _guardar_no_clipboard(self, modo: str) -> None:
        ids = self._ids_linhas_selecionadas()
        if not ids:
            self.status_label.setText("Selecione pelo menos uma linha.")
            return
        try:
            with SessionLocal() as session:
                clipboard = OrcamentoItemCusteioLinhaService(
                    session
                ).construir_clipboard(self.item_id, ids, modo)
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível copiar as linhas.")
            return

        # Store on the CLASS so it persists across pages (paste between items);
        # a new copy/cut replaces (and thus cancels) any pending cut.
        OrcamentoItemCusteioPage._clipboard_custeio = clipboard
        total = len(clipboard.linhas)
        verbo = "cortada(s)" if modo == "CORTAR" else "copiada(s)"
        self.status_label.setText(
            f"{total} linha(s) {verbo}. Use 'Colar abaixo' (Ctrl+V) para inserir."
        )

    def colar_linhas(self) -> None:
        """Paste the clipboard block below the selected line (never inside a
        composite), then run the full Atualizar pipeline on this item."""
        # Comp/Larg copied from an Excel piece list take priority: with the
        # cursor on one of those columns and a purely numeric block in the
        # system clipboard, Ctrl+V fills the measures instead of pasting lines.
        if self._colar_medidas_do_excel():
            return
        clipboard = OrcamentoItemCusteioPage._clipboard_custeio
        if clipboard is None or not clipboard.linhas:
            self.status_label.setText("Não há linhas para colar.")
            return

        linha = self._get_linha_selecionada()
        try:
            with SessionLocal() as session:
                service = OrcamentoItemCusteioLinhaService(session)
                resultado = service.colar_clipboard(
                    self.item_id,
                    clipboard,
                    linha.id if linha is not None else None,
                )
                self._recalcular_item_completo(service)
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível colar as linhas.")
            return

        # A successful CUT consumes its source lines, so the clipboard is cleared.
        if clipboard.modo == "CORTAR":
            OrcamentoItemCusteioPage._clipboard_custeio = None

        self.carregar()
        mensagem = f"Linhas coladas: {resultado.inseridas}."
        if resultado.cortadas:
            mensagem += f" Linhas cortadas: {resultado.cortadas}."
        self.status_label.setText(mensagem)

    def _colar_medidas_do_excel(self) -> bool:
        """Paste Comp/Larg columns copied from Excel onto the piece lines.

        Only triggers with the cursor on the Comp or Larg column and a purely
        numeric tab-separated block in the system clipboard (anything else —
        letters, symbols — falls back to the normal line paste and can never
        corrupt the measures). Values go DOWN the consecutive PIECE lines from
        the selected row (divisions/separators/composite headers are skipped);
        starting on Comp a second Excel column fills Larg. Esp is never touched
        (it keeps coming from the material). Returns True when handled.
        """
        row = self.table.currentRow()
        col = self.table.currentColumn()
        if row < 0 or col < 0 or col >= len(self.TABLE_HEADERS):
            return False
        header = self.TABLE_HEADERS[col]
        if header not in ("Comp", "Larg"):
            return False
        bloco = parse_bloco_medidas_excel(QGuiApplication.clipboard().text())
        if bloco is None:
            return False

        alvos = ("Comp", "Larg") if header == "Comp" else ("Larg",)
        destinos: list[tuple[OrcamentoItemCusteioLinhaResumo, tuple[str, ...]]] = []
        linha_tabela = row
        for celulas in bloco:
            while linha_tabela < self.table.rowCount():
                linha = self._custeio_by_row.get(linha_tabela)
                linha_tabela += 1
                if (
                    linha is not None
                    and linha.tipo_linha == PECA
                    and self._coluna_editavel(header, linha)
                ):
                    destinos.append((linha, celulas))
                    break
            else:
                break

        if not destinos:
            self.status_label.setText(
                "Sem linhas de peça a partir da célula selecionada para colar as medidas."
            )
            return True

        atualizadas = 0
        try:
            with SessionLocal() as session:
                service = OrcamentoItemCusteioLinhaService(session)
                for linha, celulas in destinos:
                    valores = {"comp": NAO_MEXER, "larg": NAO_MEXER}
                    for indice, campo in enumerate(alvos):
                        if indice < len(celulas) and celulas[indice]:
                            if milhar_ambiguo(celulas[indice]):
                                raise ValueError(
                                    mensagem_milhar_ambiguo(celulas[indice])
                                )
                            valores[campo.lower()] = celulas[indice]
                    service.atualizar_medidas_linha(
                        linha.id,
                        qt_mod=NAO_MEXER,
                        qt_und=NAO_MEXER,
                        comp=valores["comp"],
                        larg=valores["larg"],
                        esp=NAO_MEXER,
                        propagar_item=False,
                        commit=False,
                    )
                    atualizadas += 1
                session.commit()
        except (SQLAlchemyError, ValueError) as error:
            self.carregar()
            self.status_label.setText(
                f"Não foi possível colar as medidas do Excel: {error}"
            )
            return True

        self.carregar()
        em_falta = len(bloco) - atualizadas
        mensagem = (
            f"Medidas do Excel coladas em {atualizadas} peça(s). "
            "Use Atualizar para recalcular custos."
        )
        if em_falta > 0:
            mensagem += f" ({em_falta} linha(s) do Excel sem peça correspondente.)"
        self.status_label.setText(mensagem)
        return True

    def colar_medidas_excel_com_aviso(self) -> None:
        """Paste Excel measures or explain exactly what must be corrected."""
        if self._colar_medidas_do_excel():
            return

        row = self.table.currentRow()
        col = self.table.currentColumn()
        header = (
            self.TABLE_HEADERS[col]
            if row >= 0 and 0 <= col < len(self.TABLE_HEADERS)
            else ""
        )
        if header not in ("Comp", "Larg"):
            self.status_label.setText(
                "Para colar medidas do Excel, selecione primeiro a célula Comp "
                "ou Larg da primeira peça de destino."
            )
            return

        self.status_label.setText(
            "Os dados copiados não são um bloco de medidas válido. Copie apenas "
            "uma coluna numérica (Comp ou Larg) ou duas colunas numéricas "
            "contíguas (Comp e Larg), sem títulos nem texto."
        )

    def _menu_contexto_material(self, pos) -> None:
        """Show a right-click menu with the line material and delete actions."""
        item = self.table.itemAt(pos)
        if item is not None:
            selecionadas = {idx.row() for idx in self.table.selectionModel().selectedRows()}
            if item.row() not in selecionadas:
                self.table.selectRow(item.row())

        menu = QMenu(self)
        menu.addAction("Selecionar Matéria-Prima", self.selecionar_materia_prima_linha)
        menu.addAction("Editar Dados do Material", self.editar_dados_material_linha)
        menu.addAction("Limpar Dados do Material", self.limpar_dados_material_linha)
        menu.addSeparator()
        menu.addAction("Editar Dados do Acabamento", self.editar_dados_acabamento_linha)
        menu.addSeparator()
        menu.addAction("Inserir operação manual...", self.inserir_operacao_manual_linha)
        acao_operacoes = menu.addAction(
            "Ver operações da peça...", self.abrir_operacoes_da_linha
        )
        linha_sel = self._get_linha_selecionada()
        acao_operacoes.setEnabled(
            linha_sel is not None and linha_sel.tipo_linha in (PECA, FERRAGEM)
        )
        if linha_sel is not None and linha_sel.tipo_linha == OPERACAO_MANUAL:
            menu.addAction(
                "Editar operação manual...", self.editar_operacao_manual_linha
            )
        menu.addSeparator()
        acao_repor_qt = menu.addAction(
            "Repor quantidade da regra", self.repor_quantidade_da_regra_linhas
        )
        acao_repor_qt.setToolTip(
            "Devolve à regra o comando da quantidade desta linha. A quantidade "
            "só muda na próxima passagem do «Atualizar»."
        )
        acao_repor_qt.setEnabled(
            any(
                getattr(linha, "quantidade_editada_localmente", False)
                for linha in self._linhas_selecionadas()
            )
        )
        menu.addSeparator()
        menu.addAction("Inserir linha de separação", self.inserir_separador_linha)
        menu.addSeparator()
        menu.addAction("Copiar (Ctrl+C)", self.copiar_linhas)
        menu.addAction("Cortar (Ctrl+X)", self.cortar_linhas)
        acao_colar = menu.addAction("Colar abaixo (Ctrl+V)", self.colar_linhas)
        acao_colar.setEnabled(self._clipboard_tem_conteudo())
        menu.addSeparator()
        self._preencher_menu_exclusoes(menu.addMenu("Exclusões"))
        menu.addSeparator()
        menu.addAction("Eliminar linha(s)", self.eliminar_linhas_selecionadas)
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def _preencher_menu_exclusoes(self, submenu) -> None:
        """Add the bulk mark/unmark actions for each exclusion column."""
        for header, campo in self.EXCLUSAO_COLUMNS.items():
            submenu.addAction(
                f"Marcar todos {header}",
                lambda _checked=False, c=campo: self._aplicar_exclusao_em_lote(c, True),
            )
            submenu.addAction(
                f"Desmarcar todos {header}",
                lambda _checked=False, c=campo: self._aplicar_exclusao_em_lote(c, False),
            )
            submenu.addSeparator()

    def _aplicar_exclusao_em_lote(self, campo: str, valor: bool) -> None:
        """Set one exclusion flag on all active lines and recompute totals."""
        try:
            with SessionLocal() as session:
                OrcamentoItemCusteioLinhaService(session).atualizar_exclusao_em_lote(
                    self.item_id, campo, valor
                )
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível atualizar as exclusões de custo.")
            return

        self.carregar()
        acao = "marcadas" if valor else "desmarcadas"
        self.status_label.setText(f"Exclusões {acao} e custo total recalculado.")

    def eliminar_linhas_selecionadas(self) -> None:
        """Physically delete the selected cost lines after confirmation.

        Um bloco FECHADO vale pela linha que se vê: eliminá-la leva o conteúdo
        todo. ABERTO, elimina-se só o que está selecionado — que é o que o
        utilizador tem à frente. Sem isto, eliminar uma composta fechada
        deixava os filhos para trás como linhas soltas, e nem se via o que
        tinha acontecido.
        """
        linhas = sorted(idx.row() for idx in self.table.selectionModel().selectedRows())
        ids = [
            self._custeio_by_row[row].id
            for row in linhas
            if row in self._custeio_by_row
        ]
        if not ids:
            self.status_label.setText("Selecione pelo menos uma linha.")
            return

        arrastados = self._conteudo_de_blocos_fechados(ids)
        mensagem = self._mensagem_eliminar(len(ids), len(arrastados))

        confirm = QMessageBox.question(
            self,
            "Eliminar linhas",
            mensagem,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        try:
            with SessionLocal() as session:
                OrcamentoItemCusteioLinhaService(session).eliminar_linhas(
                    [*ids, *arrastados]
                )
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível eliminar as linhas de custeio.")
            return

        self.carregar()
        total = len(ids) + len(arrastados)
        self.status_label.setText(f"{total} linha(s) eliminada(s).")

    def _conteudo_de_blocos_fechados(self, ids: list[int]) -> list[int]:
        """Descendentes a eliminar junto — só dos blocos que estão FECHADOS."""
        grupos = {
            **self._descendentes_composta,
            **self._ferragens_associadas_por_peca,
        }
        escolhidos = set(ids)
        extra: list[int] = []
        for linha_id in ids:
            if linha_id in self._compostas_expandidas:
                continue  # aberto: leva só o que está selecionado
            for descendente in grupos.get(linha_id, ()):
                if descendente not in escolhidos:
                    escolhidos.add(descendente)
                    extra.append(descendente)
        return extra

    @staticmethod
    def _mensagem_eliminar(n_selecionadas: int, n_arrastadas: int) -> str:
        """Dizer ao utilizador o que vai MESMO desaparecer, não só o que marcou."""
        if not n_arrastadas:
            if n_selecionadas == 1:
                return "Deseja eliminar definitivamente esta linha de custeio?"
            return (
                f"Deseja eliminar definitivamente as {n_selecionadas} linhas de "
                "custeio selecionadas?"
            )

        total = n_selecionadas + n_arrastadas
        alvo = (
            "Esta linha está fechada e leva atrás o que tem dentro"
            if n_selecionadas == 1
            else f"As {n_selecionadas} linhas selecionadas levam atrás o que têm dentro"
        )
        return (
            f"{alvo}: mais {n_arrastadas} linha(s).\n\n"
            f"Deseja eliminar definitivamente as {total} linhas de custeio?\n\n"
            "Para eliminar só algumas, abra o bloco (seta ▶) e selecione-as."
        )

    def selecionar_materia_prima_linha(self) -> None:
        """Pick a raw material and copy its snapshot into the selected line."""
        linha = self._get_linha_selecionada()
        if linha is None:
            self.status_label.setText("Selecione uma linha.")
            return
        if not self._linha_aceita_material(linha):
            self.status_label.setText("Linhas de divisão não usam material.")
            return

        picker = MateriaPrimaPickerDialog(
            parent=self,
            initial_tipo=linha.tipo_materia_prima,
            initial_familia=linha.familia_materia_prima,
        )
        if not picker.exec() or picker.selected_materia is None:
            return

        try:
            with SessionLocal() as session:
                OrcamentoItemCusteioLinhaService(session).aplicar_materia_prima_na_linha(
                    linha.id, picker.selected_materia.id
                )
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível atualizar o material da linha.")
            return

        self.carregar()
        self.status_label.setText("Material da linha atualizado.")

    def editar_dados_material_linha(self) -> None:
        """Open the dialog to manually edit the selected line's material."""
        linha = self._get_linha_selecionada()
        if linha is None:
            self.status_label.setText("Selecione uma linha.")
            return
        if not self._linha_aceita_material(linha):
            self.status_label.setText("Linhas de divisão não usam material.")
            return

        saved = False

        def handle_save(dados) -> bool:
            nonlocal saved
            try:
                with SessionLocal() as session:
                    service = OrcamentoItemCusteioLinhaService(session)
                    service.atualizar_material_local_linha(linha.id, dados)
                    # Recalcular (como na seleção de material): sem isto, o aviso
                    # de orla ficava "preso" mesmo depois de preencher o preço.
                    self._recalcular_item_completo(service)
            except ValueError as error:
                dialog.set_error(str(error))
                return False
            except SQLAlchemyError:
                dialog.set_error("Não foi possível atualizar o material da linha.")
                return False

            saved = True
            return True

        dialog = CusteioLinhaMaterialDialog(linha, parent=self, on_save=handle_save)
        if dialog.exec() and saved:
            self.carregar()
            self.status_label.setText("Material da linha atualizado e item recalculado.")

    def limpar_dados_material_linha(self) -> None:
        """Clear the material fields of the selected line after confirmation."""
        linha = self._get_linha_selecionada()
        if linha is None:
            self.status_label.setText("Selecione uma linha.")
            return
        if not self._linha_aceita_material(linha):
            self.status_label.setText("Linhas de divisão não usam material.")
            return

        confirm = QMessageBox.question(
            self,
            "Confirmar",
            "Tem a certeza que pretende limpar os dados de material desta linha?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        try:
            with SessionLocal() as session:
                OrcamentoItemCusteioLinhaService(session).limpar_material_linha(linha.id)
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível atualizar o material da linha.")
            return

        self.carregar()
        self.status_label.setText("Material da linha limpo.")

    def editar_dados_acabamento_linha(self) -> None:
        """Open the dialog to edit the selected line's finishing data locally."""
        linha = self._get_linha_selecionada()
        if linha is None:
            self.status_label.setText("Selecione uma linha.")
            return
        if linha.tipo_linha != PECA:
            self.status_label.setText("Esta linha não suporta acabamento.")
            return

        saved = False

        def handle_save(dados) -> bool:
            nonlocal saved
            try:
                with SessionLocal() as session:
                    OrcamentoItemCusteioLinhaService(
                        session
                    ).atualizar_acabamento_local_linha(linha.id, dados)
            except ValueError as error:
                dialog.set_error(str(error))
                return False
            except SQLAlchemyError:
                dialog.set_error("Não foi possível atualizar o acabamento da linha.")
                return False

            saved = True
            return True

        dialog = CusteioLinhaAcabamentoDialog(linha, parent=self, on_save=handle_save)
        if dialog.exec() and saved:
            self.carregar()
            self.status_label.setText("Acabamento da linha atualizado.")

    def _maquinas_montagem_manual(self):
        """Active MANUAL/MONTAGEM/EMBALAMENTO/CNC machines for the manual dialog."""
        try:
            with SessionLocal() as session:
                maquinas = DefMaquinaService(session).listar_maquinas_ativas()
        except SQLAlchemyError:
            return []
        return [
            m
            for m in maquinas
            if (m.tipo or "").upper() in ("MANUAL", "MONTAGEM", "EMBALAMENTO", "CNC")
        ]

    def inserir_operacao_manual_linha(self) -> None:
        """Open the dialog to add a user-defined manual-operation line."""
        maquinas = self._maquinas_montagem_manual()
        if not maquinas:
            self.status_label.setText(
                "Crie uma máquina MANUAL, MONTAGEM, EMBALAMENTO ou CNC "
                "(Configurações → Máquinas)."
            )
            return

        saved = False
        linha_selecionada = self._get_linha_selecionada()
        apos_linha_id = linha_selecionada.id if linha_selecionada is not None else None

        def handle_save(dados) -> bool:
            nonlocal saved
            try:
                with SessionLocal() as session:
                    OrcamentoItemCusteioLinhaService(session).inserir_operacao_manual(
                        self.item_id,
                        descricao=dados.descricao,
                        def_maquina_id=dados.def_maquina_id,
                        tempo_minutos=dados.tempo_minutos,
                        quantidade=dados.quantidade,
                        apos_linha_id=apos_linha_id,
                    )
            except (SQLAlchemyError, ValueError):
                dialog.set_error("Não foi possível inserir a operação manual.")
                return False

            saved = True
            return True

        dialog = OperacaoManualDialog(
            maquinas,
            parent=self,
            on_save=handle_save,
            tipo_producao=tipo_producao_efetivo(
                self.item.tipo_producao, self._tipo_producao_default
            ),
        )
        if dialog.exec() and saved:
            self.carregar()
            self.status_label.setText("Operação manual inserida.")

    def editar_operacao_manual_linha(self) -> None:
        """Open the dialog to edit the selected manual-operation line."""
        linha = self._get_linha_selecionada()
        if linha is None or linha.tipo_linha != OPERACAO_MANUAL:
            self.status_label.setText("Selecione uma linha de operação manual.")
            return

        maquinas = self._maquinas_montagem_manual()
        saved = False

        def handle_save(dados) -> bool:
            nonlocal saved
            try:
                with SessionLocal() as session:
                    OrcamentoItemCusteioLinhaService(session).editar_operacao_manual(
                        linha.id,
                        descricao=dados.descricao,
                        def_maquina_id=dados.def_maquina_id,
                        tempo_minutos=dados.tempo_minutos,
                        quantidade=dados.quantidade,
                    )
            except (SQLAlchemyError, ValueError):
                dialog.set_error("Não foi possível atualizar a operação manual.")
                return False

            saved = True
            return True

        dialog = OperacaoManualDialog(
            maquinas,
            descricao=linha.descricao or "",
            def_maquina_id=linha.def_maquina_id,
            tempo_minutos=linha.tempo_manual,
            quantidade=linha.quantidade,
            parent=self,
            on_save=handle_save,
            tipo_producao=linha.tipo_producao,
        )
        if dialog.exec() and saved:
            self.carregar()
            self.status_label.setText("Operação manual atualizada.")

    def _texto_def_peca(self, linha: OrcamentoItemCusteioLinhaResumo) -> str:
        """A coluna "Def. Peça", com o trabalho quando é uma operação manual.

        Numa operação manual o código é sempre o mesmo — OPERACAO_MANUAL — e
        duas linhas com trabalhos completamente diferentes ficavam iguais na
        tabela. Passa a ler-se "OPERACAO_MANUAL (CNC 5 Eixos)". Nas peças
        normais nada muda: o código da peça já diz o que é.
        """
        codigo = linha.def_peca_codigo or (
            "" if linha.def_peca_id is None else str(linha.def_peca_id)
        )
        operacoes = self._operacoes_manuais.get(linha.id)
        if codigo and operacoes:
            return f"{codigo} ({operacoes})"
        return codigo

    def _linha_para_valores(
        self, linha: OrcamentoItemCusteioLinhaResumo
    ) -> dict[str, str]:
        """Map a costing line to the known columns; unknown columns stay empty."""
        eh_divisao = linha.tipo_linha == DIVISAO_INDEPENDENTE
        nivel = linha.nivel or 0
        if eh_divisao:
            # A division has no piece description: its identifying text lives in
            # ``descricao`` and is shown/edited through the "Descrição livre" cell.
            descricao_col = ""
            descricao_livre = linha.descricao or ""
        else:
            descricao_col = ("  - " + linha.descricao) if nivel else linha.descricao
            # Pieces/hardware/components keep their note in a dedicated field, so
            # it never collides with the piece "Descrição" (phase 8V.1).
            descricao_livre = linha.descricao_livre or ""
        return {
            "Ordem": "" if linha.ordem is None else str(linha.ordem),
            "Tipo linha": self._tipo_linha_label(linha),
            "Código": linha.codigo or "",
            "Descrição livre": descricao_livre,
            "Def. Peça": self._texto_def_peca(linha),
            "Descrição": descricao_col,
            "Linha pai": "" if linha.linha_pai_id is None else str(linha.linha_pai_id),
            "Nível": str(nivel),
            # The "Módulo" column shows a thumbnail (set in _criar_item_modulo),
            # not text.
            "Módulo": "",
            "QT mod": self._valor_qt_mod(linha),
            "QT und": self._valor_qt_und(linha),
            "QT total": format_quantity(linha.quantidade),
            "Comp": self._format_medida_var(linha.comp),
            "Larg": self._format_medida_var(linha.larg),
            "Esp": self._format_medida_var(linha.esp),
            # Uma casa decimal chega: "L/3" de 1840 da' 613,333333 e a coluna
            # ficava ilegivel. O valor guardado nao muda -- so' a leitura.
            "Comp real": format_medida_real(linha.comp_real),
            "Larg real": format_medida_real(linha.larg_real),
            "Esp real": format_medida_real(linha.esp_real),
            "Área m²": self._format_medida3(linha.area_m2),
            "Perímetro ML": self._format_medida3(linha.perimetro_ml),
            "Chave ValueSet": linha.chave_valueset or "",
            "Prioridade": (
                ""
                if linha.valueset_prioridade is None
                else str(linha.valueset_prioridade)
            ),
            "Mat. default": linha.mat_default or "",
            "Ref LE": linha.ref_le or "",
            "Descrição no orçamento": linha.descricao_no_orcamento or "",
            "Unidade": linha.unidade or "",
            "Preço líquido": format_eur(linha.preco_liquido),
            "Desp %": formatar_percentagem(linha.desperdicio_percentagem),
            "Tipo MP": linha.tipo_materia_prima or "",
            "Família": linha.familia_materia_prima or "",
            "Comp MP": format_quantity(linha.comp_mp),
            "Larg MP": format_quantity(linha.larg_mp),
            "Esp MP": format_quantity(linha.esp_mp),
            "SPP ML und": self._format_medida3(linha.consumo_ml_unitario),
            "SPP ML total": self._format_medida3(linha.consumo_ml_total),
            "Código orlas": linha.codigo_orlas or "",
            "Orla 0.4": linha.coresp_orla_0_4 or "",
            "Orla 1.0": linha.coresp_orla_1_0 or "",
            "ML orla fina": self._format_medida3(linha.ml_orla_fina),
            "ML orla grossa": self._format_medida3(linha.ml_orla_grossa),
            "Custo orla fina": format_eur(linha.custo_orla_fina),
            "Custo orla grossa": format_eur(linha.custo_orla_grossa),
            "Custo orlas": format_eur(linha.custo_orlas),
            "Acab. face sup": linha.acabamento_face_sup or "",
            "Acab. face inf": linha.acabamento_face_inf or "",
            "Área acab. sup": self._format_medida3(linha.area_acabamento_sup),
            "Área acab. inf": self._format_medida3(linha.area_acabamento_inf),
            "Custo MP": format_eur(linha.custo_mp),
            "Custo ferragem": format_eur(linha.custo_ferragem),
            "Custo acabamento": format_eur(linha.custo_acabamento),
            "Máquina": linha.maquina or "",
            "Operações": linha.operacoes or "",
            "Tipo produção": linha.tipo_producao or "",
            "Fator série": format_quantity(linha.fator_serie),
            "Tempo corte": format_quantity(linha.tempo_corte),
            "Tempo orlagem": format_quantity(linha.tempo_orlagem),
            "Tempo CNC": format_quantity(linha.tempo_cnc),
            "Tempo montagem": format_quantity(linha.tempo_montagem),
            "Tempo manual": format_quantity(linha.tempo_manual),
            "Tempo setup": format_quantity(linha.tempo_setup),
            "Custo corte": format_eur(linha.custo_corte),
            "Orlagem simp.": (
                linha.tipo_orlagem_simplificado
                if self.item.modalidade_custeio == MODALIDADE_CUSTEIO_SIMPLIFICADO
                else ""
            ),
            "Custo orlagem": format_eur(linha.custo_orlagem),
            "Custo CNC": format_eur(linha.custo_cnc),
            "Custo mont./manual": format_eur(linha.custo_montagem_manual),
            "Custo produção": format_eur(linha.custo_producao),
            "Observações produção": linha.observacoes or "",
            "Custo total": format_eur(linha.custo_total),
            "Margem %": formatar_percentagem(linha.margem_percentagem),
            "Preço total": format_eur(linha.preco_total),
            "Origem": linha.origem_tipo or "",
            "Editado localmente": self._format_bool(linha.editado_localmente),
            "Ativo": self._format_bool(linha.ativo),
        }

    def _tipo_linha_label(self, linha: OrcamentoItemCusteioLinhaResumo) -> str:
        """Return the display-only type label for one costing line."""
        if linha.tipo_linha != OPERACAO_MANUAL:
            return get_custeio_linha_type_label(linha.tipo_linha)

        tipo_maquina = ""
        if linha.def_maquina_id is not None:
            maquina = self._maquinas_por_id.get(linha.def_maquina_id)
            tipo_maquina = (getattr(maquina, "tipo", None) or "").strip().upper()

        labels = {
            "CNC": "Operação CNC",
            "MONTAGEM": "Operação Montagem",
            "EMBALAMENTO": "Operação Embalamento",
        }
        return labels.get(tipo_maquina, "Operação manual")

    def _handle_back(self) -> None:
        """Return to the items page through the optional callback."""
        if self.on_back is not None:
            self.on_back()

    def _build_title(self) -> str:
        """Return the page title for the active item."""
        return f"Custeio do Item: {self._format_item_label(self.item)}"

    def _titulo_cabecalho(self) -> str:
        """Nome legível do item para a barra (1.ª linha da descrição; senão o código/item)."""
        descricao = (self.item.descricao or "").strip()
        if descricao:
            return descricao.splitlines()[0].strip()
        return self._format_item_label(self.item)

    def _build_breadcrumb_items(self) -> list[BreadcrumbItem]:
        """Return breadcrumb items (clic\u00e1veis) for the active item costing page."""
        items: list[BreadcrumbItem] = []
        if self.orcamento_codigo:
            items.append(
                BreadcrumbItem(f"Or\u00e7amento {self.orcamento_codigo}", self._handle_back)
            )
        items.append(
            BreadcrumbItem(f"Item: {self._format_item_label(self.item)}", self._handle_back)
        )
        items.append(BreadcrumbItem("Custeio"))
        return items

    @staticmethod
    def _format_item_label(item: OrcamentoItemResumo) -> str:
        """Return a display label for one item."""
        if item.codigo:
            return f"{item.codigo} - {item.item}"

        return item.item

    def _format_medida_var(self, value) -> str:
        """Display a measure cell (Comp/Larg/Esp) with variables uppercased."""
        if value is None:
            return ""

        return normalizar_variaveis_medida(str(value))

    def _cadeia_quantidade(self, linha: OrcamentoItemCusteioLinhaResumo) -> str:
        """The quantity chain of a line, e.g. "3 x 3 x 1" (or "" when unknown)."""
        resultado = self._quantidades_por_linha.get(linha.id)
        if resultado is None:
            return ""

        return formatar_cadeia(resultado.cadeia)

    def _valor_qt_mod(self, linha: OrcamentoItemCusteioLinhaResumo) -> str:
        """QT mod cell text: the quantity chain (a plain number on manual lines).

        A division shows just its module count (the chain is a single factor) and
        is the only line where QT mod is editable; pieces/components show the full
        derived chain (read-only).
        """
        if linha.tipo_linha == OPERACAO_MANUAL:
            return format_quantity(linha.qt_mod)

        return self._cadeia_quantidade(linha)

    def _valor_qt_und(self, linha: OrcamentoItemCusteioLinhaResumo) -> str:
        """QT und cell text: empty on a division (it only multiplies the block)."""
        if linha.tipo_linha == DIVISAO_INDEPENDENTE:
            return ""

        return format_quantity(linha.qt_und)

    def _format_medida3(self, value) -> str:
        """Format an area/perimeter value with three decimals."""
        if value is None:
            return ""

        try:
            numero = Decimal(str(value)).quantize(Decimal("0.001"))
        except (InvalidOperation, ValueError):
            return ""

        return format(numero, "f").replace(".", ",")

    @staticmethod
    def _format_bool(value: bool) -> str:
        """Format a boolean for display."""
        return "Sim" if value else "N\u00e3o"
