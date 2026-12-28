"""Budget (version) reports page (phase 8W.1).

Three read-only tabs for the whole version:
- "Relatório de Orçamento": customer + budget identification + the items table
  with the subtotal / IVA / grand total footer;
- "Resumo de Consumos": the boards/edge-banding/hardware/machines tables built
  from the 8W.0 aggregation (consumption ALWAYS counts, even with "Excluir");
- "Dashboards": four matplotlib bar charts of the same aggregation (phase 8W.3a).

No exports (8W.4) nor pie chart (8W.3b) here yet.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from app.core import diario_bordo
from app.core.session import app_session
from app.db.session import SessionLocal
from app.domain.clientes_emails import emails_envio_orcamentos
from app.domain.export_paths import subpasta_versao
from app.domain.custeio_linha_types import get_custeio_linha_type_label
from app.domain.relatorio_totais import (
    IVA_PADRAO_PCT,
    TotaisRelatorio,
    calcular_totais_relatorio,
)
from app.services.email_service import (
    carregar_email_config,
    construir_assunto_email,
    construir_corpo_email,
    enviar_email,
    escrever_relatorio_email,
    get_email_log_path,
)
from app.services.email_resposta_service import (
    desenhos_do_cliente,
    procurar_emails_do_cliente,
)
from app.services.custeio_auditoria_service import (
    CRITICO,
    CusteioAuditoriaService,
    resumir_saude_versao,
)
from app.services.configurador_service import ConfiguradorService
from app.services.orcamento_export_service import OrcamentoExportService
from app.services.orcamento_historico_service import OrcamentoHistoricoService
from app.services.orcamento_item_service import OrcamentoItemService
from app.services.orcamento_pdf_export import REPORTLAB_DISPONIVEL
from app.services.orcamento_service import OrcamentoService
from app.services.plano_corte_service import PlanoCorteService
from app.services.relatorio_consumos_service import RelatorioConsumosService
from app.services.relatorio_operacoes_service import RelatorioOperacoesService
from app.services.relatorio_simplificado_service import RelatorioSimplificadoService
from app.ui import tema
from app.ui.icones import icone
from app.ui.dialogs.email_orcamento_dialog import EmailOrcamentoDialog
from app.ui.widgets.descricao_delegate import DescricaoItemDelegate
from app.ui.widgets.larguras_colunas import ligar_persistencia_larguras
from app.ui.widgets.relatorio_dashboards import DashboardsWidget
from app.ui.widgets.table_item import criar_item_tabela
from app.utils.formatters import (
    format_eur,
    format_mm,
    format_quantity,
    format_quantity_2,
    format_version,
)

# IVA_PADRAO_PCT, TotaisRelatorio and calcular_totais_relatorio moved to
# app.domain.relatorio_totais (phase 8W.4.1) and re-imported above so they stay
# importable from this page (existing tests / callers keep working).

# Prominent note: the consumptions are the WHOLE-budget totals (item quantities
# already included) — for purchasing/warehouse.
_NOTA_CONSUMOS_TOPO = (
    "Os consumos são o TOTAL do orçamento (já multiplicados pela quantidade de "
    "cada item) — para aprovisionamento."
)

# The consumption tables include ALL consumed material (even items with Excluir
# active), so the warehouse/purchasing figures are complete.
_NOTA_CONSUMOS = (
    _NOTA_CONSUMOS_TOPO
    + " Incluem TODO o material consumido (m², ml, qt), mesmo quando o item tem "
    "'Excluir MP/Orla/Ferragem/Acabamento/Produção' ativo. As exclusões só "
    "afetam o custo/total do orçamento."
)


def explicar_erro_de_ficheiro(erro: Exception) -> str:
    """Traduzir os erros de gravação para uma frase que se possa agir.

    Quando o ficheiro de destino está aberto no Excel, o Windows recusa a
    gravação e o Python devolve "[Errno 13] Permission denied" com o caminho
    todo à frente. Isso chegava assim ao ecrã — e ainda por cima como "ERRO
    inesperado", porque o ``PermissionError`` nem sequer estava a ser apanhado.
    Quem está a orçamentar não tem de saber o que é um Errno 13: tem de saber
    que o ficheiro está aberto e que basta fechá-lo.
    """
    if isinstance(erro, PermissionError):
        nome = Path(getattr(erro, "filename", "") or "").name
        alvo = f"«{nome}»" if nome else "o ficheiro"
        return (
            f"O Windows não deixou gravar {alvo}.\n\n"
            "Quase sempre é porque o ficheiro está ABERTO — no Excel, seu ou de "
            "um colega. Feche-o e tente outra vez.\n\n"
            "Se ninguém o tiver aberto, então falta-lhe permissão para gravar "
            "nessa pasta do servidor.\n\n"
            f"Detalhe técnico: {erro}"
        )

    if isinstance(erro, FileNotFoundError):
        return (
            "Não foi encontrado um ficheiro ou uma pasta necessária.\n\n"
            "Verifique se tem ligação ao servidor (SERVER_LE) e se a pasta do "
            f"orçamento existe.\n\nDetalhe técnico: {erro}"
        )

    if isinstance(erro, OSError):
        return (
            "Não foi possível chegar ao ficheiro no servidor.\n\n"
            "Verifique a ligação de rede ao SERVER_LE e tente outra vez.\n\n"
            f"Detalhe técnico: {erro}"
        )

    return str(erro)


class OrcamentoRelatoriosPage(QWidget):
    """Reports page for one budget version (all its items)."""

    ITEMS_HEADERS = [
        "Item", "Código", "Descrição", "Altura", "Largura", "Profundidade",
        "Unidade", "Qt", "Preço Unitário", "Preço Total",
    ]
    PLACAS_HEADERS = [
        "Ref", "Descrição", "P.Liq", "Und", "Desp %", "Comp", "Larg", "Esp",
        "Qt.Pla", "Área", "m² Usad", "m² Peças", "C.MP Tot", "C.Placa Usad",
        "Custo no Orç.", "Não Stock",
    ]
    ORLAS_HEADERS = ["Ref Orla", "Descr. Mat.", "Esp", "Larg", "ML Tot", "Custo Tot"]
    FERRAGENS_HEADERS = [
        "Ref", "Descrição", "P.Liq", "Und", "Desp %", "Qt", "ML Sup",
        "Custo Und", "Custo Tot",
    ]
    MAQUINAS_HEADERS = [
        "Operação", "Custo Total", "ML Corte", "ML Orlado", "Nº Peças",
    ]

    OPERACOES_DETALHE_HEADERS = [
        "Operação efetiva", "Máquina", "Qt", "Setup (min)", "Tempo CNC (min)",
        "Outros tempos (min)", "Custo produção",
    ]
    OPERACOES_LINHAS_HEADERS = [
        "Item", "Tipo linha", "Peça/Ferragem", "Ordem", "Operação",
        "Tipo operação", "Máquina", "Origem", "Ação", "Regra",
        "Qt total versão", "Qt base", "Setup cfg. (min)", "Tempo/un. (min)",
        "Unidade tempo", "Tempo atribuído (min)", "Custo atribuído", "Diagnóstico",
    ]

    # Initial column widths suited to the content (phase 8W.2-UX, Part D);
    # "Descrição" is wide enough to show the full text. Columns stay resizable
    # (Interactive), so the user can still adjust them.
    ITEMS_LARGURAS = {
        "Item": 50, "Código": 90, "Descrição": 420, "Altura": 75,
        "Largura": 75, "Profundidade": 95, "Unidade": 65, "Qt": 50,
        "Preço Unitário": 100, "Preço Total": 100,
    }
    PLACAS_LARGURAS = {
        "Ref": 80, "Descrição": 240, "P.Liq": 70, "Und": 45, "Desp %": 60,
        "Comp": 60, "Larg": 60, "Esp": 50, "Qt.Pla": 60, "Área": 75,
        "m² Usad": 75, "m² Peças": 75, "C.MP Tot": 80, "C.Placa Usad": 95,
        "Custo no Orç.": 95, "Não Stock": 75,
    }
    ORLAS_LARGURAS = {
        "Ref Orla": 110, "Descr. Mat.": 240, "Esp": 60, "Larg": 60,
        "ML Tot": 80, "Custo Tot": 90,
    }
    FERRAGENS_LARGURAS = {
        "Ref": 90, "Descrição": 240, "P.Liq": 70, "Und": 45, "Desp %": 60,
        "Qt": 60, "ML Sup": 70, "Custo Und": 80, "Custo Tot": 90,
    }
    MAQUINAS_LARGURAS = {
        "Operação": 200, "Custo Total": 100, "ML Corte": 90, "ML Orlado": 90,
        "Nº Peças": 80,
    }
    OPERACOES_DETALHE_LARGURAS = {
        "Operação efetiva": 220, "Máquina": 180, "Qt": 70,
        "Setup (min)": 90, "Tempo CNC (min)": 110,
        "Outros tempos (min)": 125, "Custo produção": 110,
    }

    SIMPLIFICADO_HEADERS = [
        "Item", "Código", "Nº peças", "Escalão", "Peças ≤19 mm", "Peças >19 mm",
        "Custo corte", "Custo orlagem", "Urgência", "Custo urgência",
        "Sem Excel", "Custo sem Excel", "Total simplificado",
    ]
    SIMPLIFICADO_LARGURAS = {
        "Item": 220, "Código": 90, "Nº peças": 70, "Escalão": 70,
        "Peças ≤19 mm": 95, "Peças >19 mm": 95, "Custo corte": 90,
        "Custo orlagem": 95, "Urgência": 70, "Custo urgência": 100,
        "Sem Excel": 75, "Custo sem Excel": 105, "Total simplificado": 115,
    }
    SIMPLIFICADO_TOOLTIPS = {
        "Nº peças": "Quantidade total de linhas PEÇA ativas do item (determina o escalão).",
        "Escalão": "Escalão de tarifas aplicado pela quantidade total de peças (≥25 inclui exatamente 25).",
        "Peças ≤19 mm": "Peças com espessura até 19 mm — pagam as tarifas do escalão (corte + PUR/LASER por lados orlados).",
        "Peças >19 mm": "Peças com espessura acima de 19 mm — pagam a tarifa própria (corte por peça + orlagem por lado orlado).",
        "Custo corte": "Soma do custo de corte simplificado das peças do item (por unidade de item).",
        "Custo orlagem": "Soma do custo de orlagem simplificada das peças do item (por unidade de item).",
        "Custo urgência": "Valor de urgência do escalão, cobrado UMA vez por item (não multiplica pelas peças).",
        "Custo sem Excel": "Custo adicional por peça quando a lista não veio em Excel (tarifa × nº peças).",
        "Total simplificado": "Corte + orlagem + urgência + sem Excel (por unidade de item).",
    }

    # 3-block formula tooltips (descrição / fórmula / valores) on the calculated
    # columns; the example values illustrate that item quantities are included.
    PLACAS_TOOLTIPS = {
        "Qt.Pla": (
            "Placas inteiras necessárias (para aprovisionamento).\n"
            "Fórmula: ceil( m² peças × (1 + Desp%) ÷ Área da placa ).\n"
            "Ex.: 6,00 × 1,15 ÷ 5,985 = 1,15 → 2 placas."
        ),
        "Área": (
            "Área de uma placa inteira.\n"
            "Fórmula: (Comp ÷ 1000) × (Larg ÷ 1000).\n"
            "Ex.: 2750 × 1830 mm = 5,0325 m²."
        ),
        "m² Usad": (
            "m² consumidos com desperdício — TOTAL do orçamento.\n"
            "Fórmula: m² peças × (1 + Desp%).\n"
            "Ex.: 6,00 × 1,15 = 6,90 m²."
        ),
        "m² Peças": (
            "Área das peças, JÁ multiplicada pela quantidade de cada item.\n"
            "Fórmula: Σ área × Qt × quantidade do item.\n"
            "Ex.: 1 m² × 3 × 2 items = 6,00 m²."
        ),
        "C.MP Tot": (
            "Custo MP teórico (com % desperdício) — TOTAL do orçamento.\n"
            "Fórmula: Σ custo MP da linha × quantidade do item.\n"
            "Ex.: 20,00 € × 2 items = 40,00 €."
        ),
        "C.Placa Usad": (
            "Custo das placas inteiras a comprar.\n"
            "Fórmula: Qt.Pla × Área da placa × P.Liq.\n"
            "Ex.: 2 × 5,0325 × 5,79 = 58,28 €."
        ),
        "Custo no Orç.": (
            "Custo que ESTA placa leva ao orçamento.\n"
            "Não-Stock ativo → C.Placa Usad; caso contrário → C.MP Tot.\n"
            "O agravamento é a diferença (C.Placa Usad − C.MP Tot)."
        ),
        "Não Stock": (
            "Marque para comprar placas inteiras desta placa (obra à medida).\n"
            "O orçamento passa a usar o custo de placa inteira (mais caro).\n"
            "Grave com o botão 'Gravar Não-Stock' para persistir."
        ),
    }
    ORLAS_TOOLTIPS = {
        "ML Tot": (
            "Metros lineares de orla — TOTAL do orçamento.\n"
            "Fórmula: Σ ML por peça × quantidade do item.\n"
            "Ex.: 2 ml × 3 items = 6,00 ml."
        ),
        "Custo Tot": (
            "Custo da orla — TOTAL do orçamento.\n"
            "Fórmula: Σ custo de orla da linha × quantidade do item."
        ),
    }
    FERRAGENS_TOOLTIPS = {
        "Qt": (
            "Quantidade de ferragens — TOTAL do orçamento.\n"
            "Fórmula: Σ quantidade por unidade × quantidade do item.\n"
            "Ex.: 4 un × 3 items = 12 un."
        ),
        "Custo Tot": (
            "Custo das ferragens — TOTAL do orçamento.\n"
            "Fórmula: Σ custo de ferragem da linha × quantidade do item."
        ),
    }
    MAQUINAS_TOOLTIPS = {
        "Custo Total": (
            "Custo por centro (corte/orlagem/CNC/montagem) — TOTAL do orçamento.\n"
            "Fórmula: Σ custo do centro na linha × quantidade do item."
        ),
        "ML Corte": (
            "Metros lineares de corte (linhas com corte).\n"
            "Fórmula: Σ perímetro × Qt × quantidade do item."
        ),
        "ML Orlado": (
            "Metros lineares orlados (linhas com orlagem).\n"
            "Fórmula: Σ (ML orla fina + grossa) × quantidade do item."
        ),
    }

    def __init__(
        self,
        orcamento_versao_id: int,
        orcamento=None,
        on_open_custeio_auditoria: Callable[[object | None], None] | None = None,
    ) -> None:
        super().__init__()

        self.orcamento_versao_id = orcamento_versao_id
        self.orcamento = orcamento
        self.on_open_custeio_auditoria = on_open_custeio_auditoria
        self._iva_pct = IVA_PADRAO_PCT
        # Não-Stock editing state (phase 8W.2). Toggling a checkbox persists and
        # recalculates immediately (8W.2-UX, Part A) — there is no save button.
        self._placas_por_linha: dict = {}
        self._carregando_placas = False
        #: Impede dois recálculos ao mesmo tempo na mesma versão.
        self._a_recalcular = False

        self.status_label = QLabel("")
        self.status_label.setObjectName("orcamentoRelatoriosStatus")

        self.dashboards = DashboardsWidget()

        self.tabs = QTabWidget()
        self.tabs.addTab(self._criar_tab_relatorio(), "Relatório de Orçamento")
        self.tabs.addTab(self._criar_tab_consumos(), "Resumo de Consumos")
        self.operacoes_tab = self._criar_tab_operacoes()
        self.tabs.addTab(self.operacoes_tab, "Operações")
        self.tabs.addTab(self._criar_tab_simplificado(), "Custeio Simplificado")
        self.tabs.addTab(self._criar_tab_dashboards(), "Dashboards")

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)
        # Linha de acompanhamento sempre visível no topo, como nos outros menus.
        layout.addWidget(self.status_label)
        layout.addWidget(self.tabs, stretch=1)
        self.setLayout(layout)

    def showEvent(self, event) -> None:  # noqa: N802 (Qt override)
        """Auto-refresh whenever the Reports tab becomes visible (phase 8W.1.1)."""
        super().showEvent(event)
        self.carregar()

    # ----- Layout: tab 1 (budget report) -----

    def _criar_tab_dashboards(self) -> QWidget:
        """Os gráficos, com o botão que os grava em PDF na pasta da versão."""
        self.exportar_dashboard_button = QPushButton("Exportar Dashboard em PDF")
        self.exportar_dashboard_button.setToolTip(
            "Grava estes gráficos em PDF na pasta desta versão — um gráfico "
            "por página, A4 deitado."
        )
        self.exportar_dashboard_button.clicked.connect(self._exportar_dashboard_pdf)

        barra = QHBoxLayout()
        barra.addStretch()
        barra.addWidget(self.exportar_dashboard_button)

        tab = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(barra)
        layout.addWidget(self.dashboards, stretch=1)
        tab.setLayout(layout)
        return tab

    def _criar_tab_relatorio(self) -> QWidget:
        cliente_box = QFormLayout()
        self._cliente_labels: dict[str, QLabel] = {}
        for chave, etiqueta in (
            ("nome", "Nome"),
            ("morada", "Morada"),
            ("email", "Email"),
            ("telefone", "Telefone"),
            ("num_cliente", "Nº Cliente"),
        ):
            label = QLabel("")
            self._cliente_labels[chave] = label
            cliente_box.addRow(etiqueta, label)

        orc_box = QFormLayout()
        self._orc_labels: dict[str, QLabel] = {}
        for chave, etiqueta in (
            ("num_orcamento", "Nº Orçamento"),
            ("versao", "Versão"),
            ("data", "Data"),
            ("obra", "Obra"),
            ("ref_cliente", "Ref. Cliente"),
        ):
            label = QLabel("")
            self._orc_labels[chave] = label
            orc_box.addRow(etiqueta, label)

        cabecalho = QHBoxLayout()
        cabecalho.addWidget(self._caixa_titulo("Dados do Cliente", cliente_box), 1)
        cabecalho.addWidget(
            self._caixa_titulo("Identificação do Orçamento", orc_box), 1
        )

        self.items_table = self._criar_tabela(
            self.ITEMS_HEADERS, larguras=self.ITEMS_LARGURAS
        )
        # A descrição de um item traz várias linhas — materiais, acabamentos, o
        # que não está incluído. Mostrada numa linha só, ficava cortada com "…"
        # e a única forma de a ler era passar o rato por cima. Aqui a célula
        # quebra o texto e a altura da linha acompanha o conteúdo, para se
        # conferir a descrição de relance, sem a caçar com o rato.
        self.items_table.setWordWrap(True)
        self.items_table.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        # Mesmo formato do PDF e do separador Items: título a negrito, os
        # materiais em itálico e as linhas "* " (o que NÃO está incluído) a
        # verde — que é justamente a que mais importa conferir.
        self.items_table.setItemDelegateForColumn(
            self.ITEMS_HEADERS.index("Descrição"),
            DescricaoItemDelegate(self.items_table),
        )
        # Ao arrastar a coluna, as alturas têm de ser recalculadas: o texto
        # passa a quebrar noutro sítio.
        self.items_table.horizontalHeader().sectionResized.connect(
            lambda *_: self.items_table.resizeRowsToContents()
        )
        ligar_persistencia_larguras(self.items_table, "rel_items")

        self.total_label = QLabel("")
        self.total_label.setObjectName("orcamentoRelatoriosTotais")
        self.total_label.setStyleSheet(
            f"QLabel#orcamentoRelatoriosTotais {{ font-weight: bold; "
            f"color: {tema.CASTANHO_ESCURO}; padding: 4px; }}"
        )
        self.total_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        # Update banner: right below the customer data, before the items table.
        self.banner_relatorio = self._criar_banner()

        # Top bar with the export actions (PDF: 8W.4.1; Excel: 8W.4.2).
        # "Abrir Pasta" fica primeiro: é onde todos os restantes botões gravam.
        self.abrir_pasta_button = QPushButton("Abrir Pasta")
        self.abrir_pasta_button.setIcon(icone("pasta_abrir"))
        self.abrir_pasta_button.setToolTip(
            "Abre no explorador a pasta desta versão do orçamento — a mesma "
            "onde os botões de exportação gravam os ficheiros."
        )
        self.abrir_pasta_button.clicked.connect(self._abrir_pasta_orcamento)
        self.exportar_pdf_button = QPushButton("Exportar PDF")
        self.exportar_pdf_button.clicked.connect(self._exportar_pdf)
        self.exportar_excel_button = QPushButton("Exportar Excel")
        self.exportar_excel_button.clicked.connect(self._exportar_excel)
        self.exportar_resumo_button = QPushButton("Exportar Resumo de Custos")
        self.exportar_resumo_button.clicked.connect(self._exportar_resumo_custos)
        self.exportar_phc_button = QPushButton("Exportar PHC")
        self.exportar_phc_button.setToolTip(
            "Gerar o Excel no formato para importar no PHC."
        )
        self.exportar_phc_button.clicked.connect(self._exportar_phc)
        self.exportar_plano_corte_button = QPushButton("Exportar Plano de Corte PDF")
        self.exportar_plano_corte_button.setToolTip(
            "Gera o plano de corte das placas em PDF (otimizado) na pasta da obra."
        )
        self.exportar_plano_corte_button.clicked.connect(self._exportar_plano_corte)
        self.exportar_desenhos_3d_button = QPushButton("Exportar Desenhos 3D")
        self.exportar_desenhos_3d_button.setToolTip(
            "Gera um PDF só com os desenhos 3D dos itens feitos no «Configurar 3D»: "
            "uma página por item, com as portas fechadas e abertas, sem preços.\n"
            "Fica na pasta desta versão, para juntar ao orçamento do cliente. "
            "Os itens sem desenho 3D ficam de fora."
        )
        self.exportar_desenhos_3d_button.clicked.connect(self._exportar_desenhos_3d)
        self._captura_3d = None
        self._faltas_3d_do_tudo = None  # lembretes contados no «Exportar TUDO»
        self.enviar_email_button = QPushButton("Enviar Orçamento por Email")
        self.enviar_email_button.setToolTip(
            "Gera/anexa o PDF do orçamento e abre o email para confirmação antes de enviar.\n"
            "Junta também os desenhos do cliente: os PDF e imagens da pasta do orçamento "
            "cujo nome começa pela «Ref. Cliente». Vêem-se na lista de anexos e podem ser tirados."
        )
        self.enviar_email_button.clicked.connect(self._enviar_email)
        self.exportar_tudo_button = QPushButton("Exportar TUDO")
        self.exportar_tudo_button.setToolTip(
            "Faz de uma vez o que os botões seguintes fazem um a um: PDF, "
            "Excel, Resumo de Custos, Excel PHC, Plano de Corte, Dashboard e, "
            "no fim, o PDF dos Desenhos 3D (só se houver itens do «Configurar 3D»).\n"
            "Grava tudo na pasta desta versão e diz no fim o que ficou feito. "
            "Nos Desenhos 3D não pergunta «Falta alguma coisa?»: gera o PDF e diz "
            "na linha de estado quantos lembretes há por ver."
        )
        self.exportar_tudo_button.setStyleSheet(
            f"QPushButton {{ background-color: {tema.CASTANHO_ESCURO};"
            " color: #FFFFFF; font-weight: bold; padding: 5px 14px;"
            " border-radius: 4px; }"
            f"QPushButton:hover {{ background-color: {tema.CASTANHO_MEDIO}; }}"
            f"QPushButton:disabled {{ background-color: {tema.CINZA_CASTANHO};"
            f" color: {tema.CINZA_ESCURO}; }}"
        )
        self.exportar_tudo_button.clicked.connect(self._exportar_tudo)
        barra = QHBoxLayout()
        barra.addStretch()
        barra.addWidget(self.abrir_pasta_button)
        barra.addWidget(self.exportar_tudo_button)
        barra.addWidget(self.exportar_pdf_button)
        barra.addWidget(self.exportar_excel_button)
        barra.addWidget(self.exportar_resumo_button)
        barra.addWidget(self.exportar_phc_button)
        barra.addWidget(self.exportar_plano_corte_button)
        barra.addWidget(self.exportar_desenhos_3d_button)
        barra.addWidget(self.enviar_email_button)

        tab = QWidget()
        layout = QVBoxLayout()
        layout.addLayout(barra)
        layout.addLayout(cabecalho)
        layout.addWidget(self.banner_relatorio)
        layout.addWidget(self._titulo_seccao("Items do Orçamento"))
        layout.addWidget(self.items_table, stretch=1)
        layout.addWidget(self.total_label)
        tab.setLayout(layout)
        return tab

    # ----- Layout: tab 2 (consumption summary) -----

    def _criar_tab_consumos(self) -> QWidget:
        # Only "Atualizar" remains: the Não-Stock checkbox now saves and
        # recalculates on its own (8W.2-UX, Part A).
        self.atualizar_button = QPushButton("Atualizar")
        self.atualizar_button.setToolTip(
            "Recalcula o custeio completo de todos os items e volta a carregar "
            "os relatórios. Só é preciso quando o banner avisa que o custeio "
            "mexeu — abrir os relatórios e exportar já não recalculam nada."
        )
        self.atualizar_button.clicked.connect(self.recalcular_e_carregar)

        topo = QHBoxLayout()
        topo.addWidget(self.atualizar_button)
        topo.addStretch()

        # Update banner: right below the Atualizar button, before the boards table.
        self.banner_consumos = self._criar_banner()

        # Prominent note: the consumptions are the WHOLE-budget totals.
        self.nota_consumos = QLabel("ℹ " + _NOTA_CONSUMOS_TOPO)
        self.nota_consumos.setWordWrap(True)
        self.nota_consumos.setToolTip(_NOTA_CONSUMOS)
        self.nota_consumos.setStyleSheet(
            f"color: {tema.CASTANHO_ESCURO}; font-weight: bold; padding: 2px;"
        )

        self.placas_table = self._criar_tabela(
            self.PLACAS_HEADERS,
            tooltips=self.PLACAS_TOOLTIPS,
            larguras=self.PLACAS_LARGURAS,
        )
        self.placas_table.itemChanged.connect(self._on_placa_item_changed)
        ligar_persistencia_larguras(self.placas_table, "rel_placas")

        # Total Não-Stock surcharge versus the %-waste cost.
        self.agravamento_label = QLabel("")
        self.agravamento_label.setStyleSheet(
            f"color: {tema.CASTANHO_ESCURO}; font-weight: bold; padding: 2px;"
        )

        self.orlas_table = self._criar_tabela(
            self.ORLAS_HEADERS,
            tooltips=self.ORLAS_TOOLTIPS,
            larguras=self.ORLAS_LARGURAS,
        )
        ligar_persistencia_larguras(self.orlas_table, "rel_orlas")
        self.ferragens_table = self._criar_tabela(
            self.FERRAGENS_HEADERS,
            tooltips=self.FERRAGENS_TOOLTIPS,
            larguras=self.FERRAGENS_LARGURAS,
        )
        ligar_persistencia_larguras(self.ferragens_table, "rel_ferragens")
        self.maquinas_table = self._criar_tabela(
            self.MAQUINAS_HEADERS,
            tooltips=self.MAQUINAS_TOOLTIPS,
            larguras=self.MAQUINAS_LARGURAS,
        )
        ligar_persistencia_larguras(self.maquinas_table, "rel_maquinas")
        self.operacoes_detalhe_table = self._criar_tabela(
            self.OPERACOES_DETALHE_HEADERS,
            larguras=self.OPERACOES_DETALHE_LARGURAS,
        )
        ligar_persistencia_larguras(
            self.operacoes_detalhe_table, "rel_operacoes_detalhe"
        )

        # Compact, scrollable content: each table is fitted to its row count
        # (Part C), so the sections sit close together with no empty gaps and
        # the whole block scrolls if it grows tall.
        conteudo = QWidget()
        conteudo_layout = QVBoxLayout()
        conteudo_layout.setContentsMargins(0, 0, 0, 0)
        conteudo_layout.setSpacing(2)
        conteudo_layout.addWidget(self._titulo_seccao("Resumo de Placas"))
        conteudo_layout.addWidget(self.placas_table)
        conteudo_layout.addWidget(self.agravamento_label)
        conteudo_layout.addWidget(self._titulo_seccao("Resumo de Orlas"))
        conteudo_layout.addWidget(self.orlas_table)
        conteudo_layout.addWidget(self._titulo_seccao("Resumo de Ferragens"))
        conteudo_layout.addWidget(self.ferragens_table)
        conteudo_layout.addWidget(self._titulo_seccao("Resumo de Máquinas / MO"))
        conteudo_layout.addWidget(self.maquinas_table)
        conteudo_layout.addWidget(
            self._titulo_seccao("Operações efetivas por máquina")
        )
        conteudo_layout.addWidget(self.operacoes_detalhe_table)
        conteudo_layout.addStretch()
        conteudo.setLayout(conteudo_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(conteudo)

        tab = QWidget()
        layout = QVBoxLayout()
        layout.addLayout(topo)
        layout.addWidget(self.banner_consumos)
        layout.addWidget(self.nota_consumos)
        layout.addWidget(scroll, stretch=1)
        tab.setLayout(layout)
        return tab

    def _criar_tab_operacoes(self) -> QWidget:
        nota = QLabel(
            "Cada operação efetiva aparece numa linha. Os valores já incluem a "
            "quantidade dos items desta versão. Quando várias operações pertencem "
            "ao mesmo centro na mesma peça, o custo/tempo consolidado é atribuído "
            "apenas à primeira para não duplicar os totais."
        )
        nota.setWordWrap(True)
        nota.setStyleSheet(
            f"color: {tema.CASTANHO_ESCURO}; font-weight: bold; padding: 4px;"
        )
        self.operacoes_linhas_resumo = QLabel("")
        self.operacoes_linhas_resumo.setStyleSheet("font-weight: bold; padding: 4px;")
        self.operacoes_linhas_table = self._criar_tabela(
            self.OPERACOES_LINHAS_HEADERS
        )
        ligar_persistencia_larguras(
            self.operacoes_linhas_table, "rel_operacoes_linhas"
        )
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.addWidget(nota)
        layout.addWidget(self.operacoes_linhas_resumo)
        layout.addWidget(self.operacoes_linhas_table, stretch=1)
        return tab

    def _criar_tab_simplificado(self) -> QWidget:
        """Summary of how each Simplificado item reached its value."""
        nota = QLabel(
            "Resumo do método Simplificado por item: quantidade de peças, escalão "
            "aplicado, divisão ≤19/>19 mm, urgência e custo de inserção manual "
            "(sem Excel). Os valores são por unidade de item — o orçamento "
            "multiplica pela quantidade do item."
        )
        nota.setWordWrap(True)
        nota.setStyleSheet(
            f"color: {tema.CASTANHO_ESCURO}; font-weight: bold; padding: 4px;"
        )
        self.simplificado_resumo = QLabel("")
        self.simplificado_resumo.setStyleSheet("font-weight: bold; padding: 4px;")
        self.simplificado_table = self._criar_tabela(
            self.SIMPLIFICADO_HEADERS,
            tooltips=self.SIMPLIFICADO_TOOLTIPS,
            larguras=self.SIMPLIFICADO_LARGURAS,
        )
        ligar_persistencia_larguras(self.simplificado_table, "rel_simplificado")
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.addWidget(nota)
        layout.addWidget(self.simplificado_resumo)
        layout.addWidget(self.simplificado_table, stretch=1)
        return tab

    # ----- Widgets helpers -----

    _ESTILO_BANNER = (
        f"QLabel {{ background-color: {tema.BEGE_AREIA}; "
        f"color: {tema.CASTANHO_ESCURO}; border: 1px solid {tema.CINZA_CASTANHO}; "
        f"border-radius: 4px; padding: 4px 8px; font-weight: bold; }}"
    )
    #: Mesmo banner, em vermelho, quando o custeio mexeu desde o último
    #: recálculo — os números em baixo são os do recálculo anterior.
    _ESTILO_BANNER_AVISO = (
        f"QLabel {{ background-color: {tema.VERMELHO_SUAVE}; "
        f"color: {tema.VERMELHO_ESCURO}; border: 1px solid {tema.VERMELHO_ESCURO}; "
        f"border-radius: 4px; padding: 4px 8px; font-weight: bold; }}"
    )

    def _criar_banner(self) -> QLabel:
        """A discreet Lança Encanto banner for the 'updated at HH:MM:SS' message."""
        banner = QLabel("")
        banner.setWordWrap(True)
        banner.setStyleSheet(self._ESTILO_BANNER)
        return banner

    def _titulo_seccao(self, texto: str) -> QLabel:
        label = QLabel(texto)
        label.setStyleSheet(
            f"font-weight: bold; color: {tema.CASTANHO_ESCURO}; padding-top: 6px;"
        )
        return label

    def _caixa_titulo(self, titulo: str, form: QFormLayout) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._titulo_seccao(titulo))
        layout.addLayout(form)
        widget.setLayout(layout)
        return widget

    def _criar_tabela(self, headers, tooltips=None, larguras=None) -> QTableWidget:
        tabela = QTableWidget(0, len(headers))
        tabela.setHorizontalHeaderLabels(headers)
        tabela.verticalHeader().setVisible(False)
        tabela.setAlternatingRowColors(True)
        tabela.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tabela.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        header = tabela.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(False)
        # Discreet Lança Encanto header style.
        header.setStyleSheet(tema.ESTILO_CABECALHO_VISTAS_DADOS)
        if tooltips:
            for indice, nome in enumerate(headers):
                item = tabela.horizontalHeaderItem(indice)
                if item is not None and nome in tooltips:
                    item.setToolTip(tooltips[nome])
        # Initial column widths suited to the content (Part D); still Interactive.
        if larguras:
            for indice, nome in enumerate(headers):
                if nome in larguras:
                    tabela.setColumnWidth(indice, larguras[nome])
        return tabela

    def _ajustar_altura_tabela(self, tabela, max_linhas=12) -> None:
        """Fit a table's height to its row count (Part C).

        The table shrinks to the header + its rows (no empty gaps); beyond
        ``max_linhas`` it is capped and a vertical scrollbar appears.
        """
        linhas = tabela.rowCount()
        altura_linha = tabela.verticalHeader().defaultSectionSize()
        cabecalho = tabela.horizontalHeader().sizeHint().height()
        # Reserve room for a possible horizontal scrollbar so the last row of a
        # wide table is never clipped.
        scrollbar = tabela.horizontalScrollBar().sizeHint().height()
        visiveis = min(max(linhas, 1), max_linhas)
        altura = (
            cabecalho
            + visiveis * altura_linha
            + scrollbar
            + 2 * tabela.frameWidth()
            + 2
        )
        tabela.setMinimumHeight(altura)
        tabela.setMaximumHeight(altura)

    # ----- Data -----

    def recalcular_e_carregar(self) -> bool:
        """Corre a pipeline completa do custeio e depois recarrega os relatórios.

        É o que o botão "Atualizar" faz, e o que o visto do Não-Stock precisa de
        fazer (o custo de placa inteira só entra nas linhas depois da pipeline).
        Devolve ``False`` quando o recálculo falhou.
        """
        # O ``processEvents`` abaixo (que é o que faz aparecer a mensagem antes
        # dos ~25 s de cálculo) deixa passar um segundo clique no "Atualizar";
        # sem esta guarda, duas pipelines corriam ao mesmo tempo na mesma versão.
        if self._a_recalcular:
            return False
        self._a_recalcular = True
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        self.status_label.setText("A recalcular o custeio de todos os items…")
        QApplication.processEvents()
        try:
            with SessionLocal() as session:
                RelatorioConsumosService(session).recalcular_versao(
                    self.orcamento_versao_id
                )
        except (SQLAlchemyError, ValueError):
            self.status_label.setText("Não foi possível recalcular o custeio.")
            return False
        finally:
            self._a_recalcular = False
            QApplication.restoreOverrideCursor()

        self.carregar()
        return True

    def carregar(self) -> None:
        """Load the report data from the costing ALREADY stored on the lines.

        Deliberately does NOT recompute anything. Quem atualiza os custos é o
        botão "Atualizar Custos" do orçamento (e o "Atualizar" desta página);
        recalcular aqui — e outra vez em cada exportação — custava ~27 s e
        ~27 000 consultas de cada vez, sobre números que não tinham mudado.

        Para nunca sair um relatório com números velhos, verifica a impressão
        digital do custeio e avisa, em cima da tabela, quando ele mexeu desde o
        último recálculo.
        """
        try:
            with SessionLocal() as session:
                relatorio = RelatorioConsumosService(session)
                desatualizado = relatorio.custeio_desatualizado(
                    self.orcamento_versao_id
                )

                orcamento_service = OrcamentoService(session)
                orcamento = orcamento_service.get_orcamento_by_versao_id(
                    self.orcamento_versao_id
                )
                cliente = orcamento_service.get_cliente_da_versao(
                    self.orcamento_versao_id
                )
                item_service = OrcamentoItemService(session)
                items = item_service.list_items_com_suplementos_by_versao(
                    self.orcamento_versao_id
                )
                resumo = relatorio.resumo_da_versao(self.orcamento_versao_id)
                operacoes_linhas = RelatorioOperacoesService(
                    session
                ).listar_da_versao(self.orcamento_versao_id)
                resumos_simplificado = RelatorioSimplificadoService(
                    session
                ).listar_da_versao(self.orcamento_versao_id)
        except SQLAlchemyError:
            self.status_label.setText("Não foi possível carregar os relatórios.")
            return

        if orcamento is not None:
            self.orcamento = orcamento

        self._preencher_cliente(cliente)
        self._preencher_identificacao()
        self._preencher_items(items)
        self._preencher_consumos(resumo)
        self._preencher_operacoes_linhas(operacoes_linhas)
        self._preencher_simplificado(resumos_simplificado)
        self.dashboards.atualizar(resumo)

        hora = datetime.now().strftime("%H:%M:%S")
        mensagem = f"Relatórios atualizados às {hora}"
        if desatualizado:
            mensagem = (
                f"{mensagem} — ATENÇÃO: o custeio mexeu desde o último "
                "recálculo. Carregue em «Atualizar» antes de exportar."
            )
        self.banner_relatorio.setText(mensagem)
        self.banner_consumos.setText(mensagem)
        self._marcar_banners_desatualizados(desatualizado)
        self.status_label.setText(
            "Custeio por recalcular: os números em baixo são os do último "
            "recálculo." if desatualizado else ""
        )

    def _marcar_banners_desatualizados(self, desatualizado: bool) -> None:
        """Pinta os banners de aviso quando o custeio já não está atual."""
        for banner in (self.banner_relatorio, self.banner_consumos):
            banner.setStyleSheet(
                self._ESTILO_BANNER_AVISO if desatualizado else self._ESTILO_BANNER
            )

    def _abrir_pasta_orcamento(self) -> None:
        """Abre no explorador a pasta desta versão do orçamento.

        Usa a MESMA pasta onde as exportações gravam. Se ainda não existir (o
        orçamento nunca foi exportado), pergunta antes de a criar — assim o
        botão nunca cria pastas às escondidas no servidor.
        """
        diario_bordo.registar_acao("Abrir pasta do orçamento")
        try:
            with SessionLocal() as session:
                pasta = OrcamentoExportService(session).resolver_pasta_versao(
                    self.orcamento_versao_id, criar=False
                )
        except (ValueError, SQLAlchemyError, OSError) as erro:
            QMessageBox.critical(
                self,
                "Abrir Pasta",
                "Não foi possível localizar a pasta do orçamento:\n"
                f"{explicar_erro_de_ficheiro(erro)}",
            )
            return

        if pasta is None:
            QMessageBox.information(
                self,
                "Abrir Pasta",
                "Ainda não há pasta para este orçamento.\n\n"
                "Confirme a «Pasta base dos Orçamentos» em Configurações → "
                "Caminhos do sistema e se o orçamento já tem cliente associado.",
            )
            return

        if not pasta.exists():
            resposta = QMessageBox.question(
                self,
                "Abrir Pasta",
                f"A pasta ainda não existe:\n{pasta}\n\n"
                "É criada quando exportar o PDF/Excel. Quer criá-la agora?",
            )
            if resposta != QMessageBox.StandardButton.Yes:
                return
            try:
                pasta.mkdir(parents=True, exist_ok=True)
            except OSError as erro:
                QMessageBox.critical(
                    self,
                    "Abrir Pasta",
                    "Não foi possível criar a pasta:\n"
                    f"{explicar_erro_de_ficheiro(erro)}",
                )
                return

        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(pasta))):
            QMessageBox.warning(
                self,
                "Abrir Pasta",
                f"O Windows não conseguiu abrir a pasta:\n{pasta}",
            )

    def _exportar_pdf(self) -> None:
        """Export the budget PDF to the version folder (phase 8W.4.1)."""
        diario_bordo.registar_acao("Exportar PDF do orçamento")
        if not REPORTLAB_DISPONIVEL:
            QMessageBox.warning(
                self,
                "Exportar PDF",
                "A biblioteca 'reportlab' não está instalada.\n"
                "Instale-a (pip install reportlab) para exportar o PDF.",
            )
            return

        if not self._confirmar_supervisor("gerar o PDF"):
            return

        try:
            with SessionLocal() as session:
                caminho = OrcamentoExportService(session).exportar_pdf_orcamento(
                    self.orcamento_versao_id
                )
        except (ValueError, SQLAlchemyError, RuntimeError, OSError) as erro:
            QMessageBox.critical(
                self,
                "Exportar PDF",
                f"Não foi possível exportar o PDF:\n{explicar_erro_de_ficheiro(erro)}",
            )
            return

        QMessageBox.information(
            self, "Exportar PDF", f"PDF criado em:\n{caminho}"
        )

    def _exportar_excel(self) -> None:
        """Export the budget Excel to the version folder (phase 8W.4.2)."""
        diario_bordo.registar_acao("Exportar Excel do orçamento")
        if not self._confirmar_supervisor("gerar o Excel"):
            return
        try:
            with SessionLocal() as session:
                caminho = OrcamentoExportService(session).exportar_excel_orcamento(
                    self.orcamento_versao_id
                )
        except (ValueError, SQLAlchemyError, OSError) as erro:
            QMessageBox.critical(
                self,
                "Exportar Excel",
                f"Não foi possível exportar o Excel:\n{explicar_erro_de_ficheiro(erro)}",
            )
            return

        QMessageBox.information(
            self, "Exportar Excel", f"Excel criado em:\n{caminho}"
        )

    def _exportar_phc(self) -> None:
        """Exporta o Excel no formato PHC para a pasta da versão (C2b)."""
        diario_bordo.registar_acao("Exportar Excel PHC")
        if not self._confirmar_supervisor("exportar para o PHC"):
            return
        try:
            with SessionLocal() as session:
                caminho = OrcamentoExportService(session).exportar_excel_phc(
                    self.orcamento_versao_id
                )
        except (ValueError, SQLAlchemyError, OSError) as erro:
            QMessageBox.critical(
                self,
                "Exportar PHC",
                f"Não foi possível exportar o Excel PHC:\n{explicar_erro_de_ficheiro(erro)}",
            )
            return

        QMessageBox.information(
            self, "Exportar PHC", f"Excel PHC criado em:\n{caminho}"
        )

    def _exportar_plano_corte(self) -> None:
        """Gera o PDF do plano de corte (otimizado) na pasta da versão (C3.4)."""
        diario_bordo.registar_acao("Exportar plano de corte")
        if not REPORTLAB_DISPONIVEL:
            QMessageBox.warning(
                self,
                "Plano de Corte",
                "A biblioteca 'reportlab' não está instalada.\n"
                "Instale-a (pip install reportlab) para gerar o plano de corte.",
            )
            return

        # Verificar se há peças de placa ANTES (evita gerar um PDF vazio).
        try:
            with SessionLocal() as session:
                grupos = PlanoCorteService(session).dados_plano_corte(
                    self.orcamento_versao_id
                )
        except SQLAlchemyError as erro:
            QMessageBox.critical(
                self,
                "Plano de Corte",
                f"Não foi possível preparar o plano de corte:\n{explicar_erro_de_ficheiro(erro)}",
            )
            return

        if not grupos:
            QMessageBox.information(
                self,
                "Plano de Corte",
                "Este orçamento não tem peças de placa para gerar o plano de corte.",
            )
            return

        if not self._confirmar_supervisor("gerar o plano de corte"):
            return

        # A otimização pode demorar: cursor de espera durante a geração.
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            with SessionLocal() as session:
                caminho = OrcamentoExportService(session).exportar_plano_corte(
                    self.orcamento_versao_id
                )
        except (ValueError, SQLAlchemyError, RuntimeError, OSError) as erro:
            QMessageBox.critical(
                self,
                "Plano de Corte",
                f"Não foi possível gerar o plano de corte:\n{explicar_erro_de_ficheiro(erro)}",
            )
            return
        finally:
            QApplication.restoreOverrideCursor()

        QMessageBox.information(
            self, "Plano de Corte", f"Plano de corte criado em:\n{caminho}"
        )

    def _exportar_desenhos_3d(self) -> None:
        """PDF com as imagens 3D (portas fechadas e abertas) dos itens do configurador."""
        diario_bordo.registar_acao("Exportar desenhos 3D")
        self._gerar_desenhos_3d(de_tudo=False)

    def _gerar_desenhos_3d(self, *, de_tudo: bool) -> None:
        """``de_tudo``: chamado pelo «Exportar TUDO» — sem perguntas nem caixas pelo caminho.

        O que não der (sem itens 3D, falta de biblioteca) fica dito na linha de estado, e
        os lembretes «Falta alguma coisa?» não param o PDF: contam-se na linha de estado.
        """
        if self._captura_3d is not None:
            return  # já está a gerar
        self._faltas_3d_do_tudo = None
        if not REPORTLAB_DISPONIVEL:
            if de_tudo:
                self.status_label.setText(
                    "Exportar tudo: Desenhos 3D não gerados (falta a biblioteca 'reportlab')."
                )
                return
            QMessageBox.warning(
                self,
                "Desenhos 3D",
                "A biblioteca 'reportlab' não está instalada.\n"
                "Instale-a (pip install reportlab) para gerar o PDF dos desenhos 3D.",
            )
            return
        try:
            with SessionLocal() as session:
                itens = [
                    (item.id, item.codigo or item.item or f"Item {item.id}")
                    for item in OrcamentoItemService(session).list_items_by_versao(
                        self.orcamento_versao_id
                    )
                ]
            com_desenho = ConfiguradorService(SessionLocal.kw["bind"]).itens_com_desenho(
                [item_id for item_id, _nome in itens]
            )
        except SQLAlchemyError as erro:
            if de_tudo:
                self.status_label.setText(
                    "Exportar tudo: Desenhos 3D não gerados (não foi possível ler os itens)."
                )
                return
            QMessageBox.critical(
                self,
                "Desenhos 3D",
                f"Não foi possível ler os itens do orçamento:\n{explicar_erro_de_ficheiro(erro)}",
            )
            return
        itens = [item for item in itens if item[0] in com_desenho]
        if not itens and de_tudo:
            self.status_label.setText(
                "Exportar tudo: sem itens feitos no «Configurar 3D» — "
                "o PDF dos Desenhos 3D não foi gerado."
            )
            return
        if not itens:
            QMessageBox.information(
                self,
                "Desenhos 3D",
                "Este orçamento não tem itens feitos no «Configurar 3D»: "
                "não há desenhos 3D para exportar.",
            )
            return

        # O navegador interno só é carregado quando se pede este PDF.
        from app.ui.dialogs.desenhos_3d_captura import Captura3D  # noqa: PLC0415

        self.exportar_desenhos_3d_button.setEnabled(False)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        self._captura_3d = Captura3D(
            self.orcamento_versao_id,
            itens,
            self,
            confirmar=self._anotar_faltas_3d if de_tudo else self._confirmar_faltas_3d,
        )
        self._captura_3d.progresso.connect(self.status_label.setText)
        self._captura_3d.terminou.connect(self._desenhos_3d_prontos)
        self._captura_3d.falhou.connect(self._desenhos_3d_falharam)
        self._captura_3d.cancelou.connect(self._desenhos_3d_cancelados)
        self._captura_3d.comecar()

    def _anotar_faltas_3d(self, faltas: list[str]) -> bool:
        """No «Exportar TUDO» não se pergunta: o PDF sai e os lembretes ficam contados."""
        self._faltas_3d_do_tudo = len(faltas)
        return True

    def _confirmar_faltas_3d(self, faltas: list[str]) -> bool:
        """Lembretes «Falta alguma coisa?» dos desenhos gravados: avisa, não bloqueia."""
        QApplication.restoreOverrideCursor()
        try:
            dialog = QMessageBox(self)
            dialog.setWindowTitle("Desenhos 3D — falta alguma coisa?")
            dialog.setIcon(QMessageBox.Icon.Question)
            dialog.setText(
                "Os desenhos gravados têm lembretes por ver:\n\n"
                + "\n".join(f"• {falta}" for falta in faltas[:15])
                + (f"\n… e mais {len(faltas) - 15}." if len(faltas) > 15 else "")
            )
            continuar = dialog.addButton(
                "Continuar mesmo assim", QMessageBox.ButtonRole.AcceptRole
            )
            continuar.setToolTip("Gera o PDF com os desenhos como estão")
            voltar = dialog.addButton("Voltar", QMessageBox.ButtonRole.RejectRole)
            voltar.setToolTip("Não gera o PDF: reveja os desenhos no «Configurar 3D»")
            dialog.setDefaultButton(voltar)
            dialog.exec()
            return dialog.clickedButton() is continuar
        finally:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)

    def _desenhos_3d_cancelados(self) -> None:
        self._fim_captura_3d()
        self.status_label.setText("Desenhos 3D: PDF não gerado (voltou para rever os desenhos).")

    def _fim_captura_3d(self) -> None:
        QApplication.restoreOverrideCursor()
        self.exportar_desenhos_3d_button.setEnabled(True)
        if self._captura_3d is not None:
            self._captura_3d.deleteLater()
            self._captura_3d = None

    def _desenhos_3d_falharam(self, motivo: str) -> None:
        self._fim_captura_3d()
        self.status_label.setText("Desenhos 3D: não foi possível gerar o PDF.")
        QMessageBox.warning(
            self, "Desenhos 3D", f"Não foi possível tirar as imagens 3D:\n{motivo}"
        )

    def _desenhos_3d_prontos(self, imagens: dict) -> None:
        self._fim_captura_3d()
        try:
            with SessionLocal() as session:
                caminho = OrcamentoExportService(session).exportar_desenhos_3d(
                    self.orcamento_versao_id, imagens
                )
        except (ValueError, SQLAlchemyError, RuntimeError, OSError) as erro:
            self.status_label.setText("Desenhos 3D: não foi possível gerar o PDF.")
            QMessageBox.critical(
                self,
                "Desenhos 3D",
                f"Não foi possível gerar o PDF dos desenhos 3D:\n{explicar_erro_de_ficheiro(erro)}",
            )
            return
        faltas = self._faltas_3d_do_tudo
        self.status_label.setText(
            f"Desenhos 3D: PDF criado com {len(imagens)} item(ns)."
            + (
                f" Atenção: {faltas} lembrete(s) «Falta alguma coisa?» por ver no «Configurar 3D»."
                if faltas
                else ""
            )
        )
        QMessageBox.information(
            self, "Desenhos 3D", f"PDF dos desenhos 3D criado em:\n{caminho}"
        )

    def _avisar_custeio_desatualizado(self, acao: str) -> bool:
        """Guarda leve para as exportações que não passam pelo supervisor.

        Só aparece quando o custeio mexeu desde o último recálculo; devolve
        ``False`` quando o utilizador desiste de exportar.
        """
        try:
            with SessionLocal() as session:
                desatualizado = RelatorioConsumosService(
                    session
                ).custeio_desatualizado(self.orcamento_versao_id)
        except SQLAlchemyError:
            return True

        if not desatualizado:
            return True

        resposta = QMessageBox.question(
            self,
            "Custeio por recalcular",
            "O custeio mexeu desde o último recálculo completo.\n\n"
            f"Se {acao} agora, o ficheiro sai com os números do recálculo "
            "anterior.\n\nAtualizar os custos primeiro?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Yes,
        )
        if resposta == QMessageBox.StandardButton.Cancel:
            return False
        if resposta == QMessageBox.StandardButton.Yes:
            return self.recalcular_e_carregar()
        return True

    def _exportar_resumo_custos(self) -> None:
        """Exporta o Resumo de Custos (modelo) para a pasta da versao."""
        diario_bordo.registar_acao("Exportar resumo de custos")
        if not self._avisar_custeio_desatualizado("exportar o Resumo de Custos"):
            return
        try:
            with SessionLocal() as session:
                caminho = OrcamentoExportService(session).exportar_resumo_custos(
                    self.orcamento_versao_id
                )
        except (ValueError, SQLAlchemyError, OSError) as erro:
            QMessageBox.critical(
                self,
                "Resumo de Custos",
                f"Não foi possível exportar o Resumo de Custos:\n{explicar_erro_de_ficheiro(erro)}",
            )
            return

        QMessageBox.information(
            self, "Resumo de Custos", f"Resumo de Custos criado em:\n{caminho}"
        )

    def _exportar_dashboard_pdf(self) -> None:
        """Grava os gráficos do dashboard em PDF, na pasta da versão."""
        diario_bordo.registar_acao("Exportar dashboard em PDF")
        if not self._avisar_custeio_desatualizado("exportar o Dashboard"):
            return
        try:
            with SessionLocal() as session:
                caminho = OrcamentoExportService(session).exportar_dashboard_pdf(
                    self.orcamento_versao_id
                )
        except (ValueError, SQLAlchemyError, RuntimeError, OSError) as erro:
            QMessageBox.critical(
                self,
                "Dashboard",
                "Não foi possível exportar o Dashboard:\n"
                f"{explicar_erro_de_ficheiro(erro)}",
            )
            return

        QMessageBox.information(self, "Dashboard", f"Dashboard criado em:\n{caminho}")

    #: O que o botão "Exportar TUDO" faz, pela ordem por que aparece na barra.
    #: Cada entrada é (nome para o utilizador, método do serviço).
    EXPORTACOES_TODAS = (
        ("PDF do orçamento", "exportar_pdf_orcamento"),
        ("Excel do orçamento", "exportar_excel_orcamento"),
        ("Resumo de Custos", "exportar_resumo_custos"),
        ("Excel para o PHC", "exportar_excel_phc"),
        ("Plano de Corte", "exportar_plano_corte"),
        ("Dashboard", "exportar_dashboard_pdf"),
    )

    def _exportar_tudo(self) -> None:
        """Corre as seis exportações de uma vez e resume o que ficou feito.

        Uma que falhe não pára as outras: mais vale ficar com cinco ficheiros e
        saber qual é que faltou do que não ficar com nenhum.

        No fim segue o PDF dos «Desenhos 3D» (precisa do navegador interno, por isso
        corre depois do resumo e avisa quando acaba); sem itens 3D diz na linha de estado.
        """
        diario_bordo.registar_acao("Exportar tudo")
        if not self._avisar_custeio_desatualizado("exportar tudo"):
            return

        feitos: list[str] = []
        falhados: list[str] = []
        pasta = None
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            with SessionLocal() as session:
                servico = OrcamentoExportService(session)
                for nome, metodo in self.EXPORTACOES_TODAS:
                    try:
                        caminho = getattr(servico, metodo)(self.orcamento_versao_id)
                    except Exception as erro:  # noqa: BLE001 - continuar a lista
                        falhados.append(f"{nome}: {explicar_erro_de_ficheiro(erro)}")
                        continue
                    feitos.append(f"{nome}  →  {Path(caminho).name}")
                    pasta = Path(caminho).parent
        finally:
            QApplication.restoreOverrideCursor()

        linhas = []
        if feitos:
            linhas.append(f"Ficaram gravados {len(feitos)} ficheiros:")
            linhas.extend(f"  • {texto}" for texto in feitos)
        if pasta is not None:
            linhas.extend(["", f"Na pasta: {pasta}"])
        if falhados:
            linhas.extend(["", "Estes não deram:"])
            linhas.extend(f"  • {texto}" for texto in falhados)

        texto = "\n".join(linhas) or "Não havia nada para exportar."
        texto += (
            "\n\nA seguir: PDF dos Desenhos 3D, se o orçamento tiver itens do "
            "«Configurar 3D» (o resultado aparece na linha de estado)."
        )
        if falhados:
            QMessageBox.warning(self, "Exportar tudo", texto)
        else:
            QMessageBox.information(self, "Exportar tudo", texto)
        self._gerar_desenhos_3d(de_tudo=True)

    def _enviar_email(self) -> None:
        """Send the budget PDF by email and register the send in history."""
        diario_bordo.registar_acao("Enviar orçamento por email")
        if not self._confirmar_supervisor("preparar o email"):
            return
        orcamento = None
        cliente = None
        pdf_path = None
        anexos: list[str] = []
        pdf_filename = ""
        pasta_inicial = str(Path.home())

        try:
            with SessionLocal() as session:
                export = OrcamentoExportService(session)
                orcamento = export.orcamento_service.get_orcamento_by_versao_id(
                    self.orcamento_versao_id
                )
                cliente = export.orcamento_service.get_cliente_da_versao(
                    self.orcamento_versao_id
                )
                config = carregar_email_config(session)

                if orcamento is None or cliente is None:
                    QMessageBox.warning(
                        self,
                        "Email",
                        "Orçamento ou cliente não encontrado para esta versão.",
                    )
                    return

                try:
                    pdf_path = export.exportar_pdf_orcamento(self.orcamento_versao_id)
                except (ValueError, SQLAlchemyError, RuntimeError, OSError) as erro_pdf:
                    pasta = export.resolver_pasta_versao(
                        self.orcamento_versao_id, criar=False
                    )
                    if pasta is not None:
                        pasta_inicial = str(pasta)
                    QMessageBox.warning(
                        self,
                        "Email",
                        "Não foi possível gerar/anexar o PDF automaticamente.\n"
                        "Pode continuar e adicionar anexos manualmente.\n\n"
                        f"Detalhe: {explicar_erro_de_ficheiro(erro_pdf)}",
                    )
                else:
                    anexos = [str(pdf_path)]
                    pdf_filename = pdf_path.name
                    pasta_inicial = str(pdf_path.parent)
                # Os desenhos que o cliente mandou (nome começado pela «Ref. Cliente»)
                # vão também: ficam à vista na lista de anexos, onde se podem tirar.
                desenhos_cliente = desenhos_do_cliente(
                    orcamento.ref_cliente,
                    export.resolver_pasta_versao(self.orcamento_versao_id, criar=False),
                    export.pasta_orcamento_atual(self.orcamento_versao_id),
                    excluir=anexos,
                )
                anexos.extend(str(caminho) for caminho in desenhos_cliente)
                if desenhos_cliente:
                    self.status_label.setText(
                        f"Email: {len(desenhos_cliente)} desenho(s) do cliente juntos aos anexos "
                        f"(ficheiros começados por «{orcamento.ref_cliente.strip()}»)."
                    )
        except (ValueError, SQLAlchemyError, RuntimeError, OSError) as erro:
            QMessageBox.critical(
                self,
                "Email",
                f"Não foi possível preparar o email:\n{explicar_erro_de_ficheiro(erro)}",
            )
            return

        current_user = app_session.current_user
        remetente_email = getattr(current_user, "email", None)
        remetente_nome = (
            getattr(current_user, "nome", None)
            or getattr(current_user, "username", None)
        )
        total = getattr(orcamento, "preco_total", None) or Decimal("0")

        # O pedido do cliente costuma ficar guardado (.msg) na pasta da versão;
        # responder-lhe só é possível pelo Outlook.
        emails_do_cliente: list[str] = []
        if (config.metodo or "outlook").lower() == "outlook":
            pasta_versao = Path(pasta_inicial)
            emails_do_cliente = [
                str(caminho)
                for caminho in procurar_emails_do_cliente(
                    pasta_versao, pasta_versao.parent
                )
            ]

        dialog = EmailOrcamentoDialog(
            self,
            destinatario=emails_envio_orcamentos(cliente),
            cc=str(remetente_email or ""),
            assunto=construir_assunto_email(orcamento),
            corpo=construir_corpo_email(
                orcamento,
                cliente,
                total,
                pdf_filename=pdf_filename,
            ),
            anexos=anexos,
            pasta_inicial=pasta_inicial,
            tamanho_max_mb=config.tamanho_max_mb,
            emails_do_cliente=emails_do_cliente,
        )
        if not dialog.exec():
            return

        if not dialog.destinatario():
            QMessageBox.warning(
                self,
                "Email",
                "Indique o destinatário antes de enviar.",
            )
            return

        try:
            from app.services.orcamento_retrato_service import disponivel
            with SessionLocal() as session:
                tem_arquivo = disponivel(session)
            if not tem_arquivo and QMessageBox.question(
                self, "Arquivo de envio",
                "Falta a migração 20261213_124. O envio ficará sem cópia recuperável do custeio. Enviar mesmo assim?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            ) != QMessageBox.StandardButton.Yes:
                return
        except (ValueError, SQLAlchemyError) as erro:
            QMessageBox.warning(self, "Arquivo de envio", f"Email não enviado. Verifique o arquivo do orçamento.\n{erro}")
            return

        try:
            enviar_email(
                dialog.destinatario(),
                dialog.assunto(),
                dialog.corpo_html(),
                dialog.anexos(),
                config=config,
                remetente_email=remetente_email,
                remetente_nome=remetente_nome,
                cc=dialog.cc(),
                responder_a=dialog.responder_a(),
            )
        except Exception as erro:
            QMessageBox.critical(
                self,
                "Email",
                f"Falha ao enviar o email:\n{erro}\n\nLog: {get_email_log_path()}",
            )
            return

        # Best-effort: grava um relatório HTML do email na pasta do orçamento.
        pasta_relatorio = (
            pdf_path.parent if pdf_path is not None else Path(pasta_inicial)
        )
        nome_base = (
            f"Email_Enviado_{orcamento.num_orcamento}_"
            f"{subpasta_versao(orcamento.numero_versao)}"
        )
        relatorio = escrever_relatorio_email(
            pasta_relatorio,
            nome_base,
            remetente=f"{remetente_nome or ''} <{remetente_email or ''}>".strip(),
            destino=dialog.destinatario(),
            cc=dialog.cc(),
            assunto=dialog.assunto(),
            corpo_html=dialog.corpo_html(),
            anexos=dialog.anexos(),
        )

        estado_novo: str | None = None
        try:
            with SessionLocal() as session:
                OrcamentoHistoricoService(session).registar(
                    self.orcamento_versao_id,
                    "email",
                    f"Orçamento enviado para {dialog.destinatario()}",
                )
                session.commit()
                # O orçamento seguiu para o cliente: o estado tem de o dizer,
                # sem obrigar ninguém a ir ao Editar Orçamento mudá-lo à mão.
                # Só sobe de "por enviar" — um Adjudicado não recua.
                estado_novo = OrcamentoService(session).marcar_como_enviado(
                    self.orcamento_versao_id
                )
        except (SQLAlchemyError, ValueError) as erro:
            QMessageBox.warning(
                self,
                "Email",
                "Email enviado. Verifique o estado, o histórico e o arquivo antes de continuar. Não repita o envio.\n"
                f"{erro}",
            )
            return

        msg = "Email enviado com sucesso."
        if estado_novo:
            msg += f"\n\nO orçamento passou ao estado '{estado_novo}'."
        if relatorio is not None:
            msg += f"\n\nRegisto gravado em:\n{relatorio}"
        QMessageBox.information(self, "Email", msg)

    def _confirmar_supervisor(self, acao: str, _ja_recalculou: bool = False) -> bool:
        """Always show version health before customer-facing PDF/email output.

        A auditoria é de leitura e continua a correr sempre. O que mudou é que
        as exportações já não recalculam o custeio: por isso este diálogo é
        também o sítio onde o supervisor diz que o custeio mexeu desde o último
        recálculo, e oferece o recálculo antes de deixar sair o ficheiro.
        """
        try:
            with SessionLocal() as session:
                resultado = CusteioAuditoriaService(session).executar_versao(
                    self.orcamento_versao_id
                )
                desatualizado = RelatorioConsumosService(
                    session
                ).custeio_desatualizado(self.orcamento_versao_id)
        except SQLAlchemyError:
            resposta = QMessageBox.warning(
                self,
                "Supervisor — saúde indisponível",
                "Não foi possível avaliar a saúde do orçamento neste momento.\n\n"
                f"Pretende {acao} sem a validação do supervisor?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            return resposta == QMessageBox.StandardButton.Yes

        saude = resumir_saude_versao(resultado)
        abaixo_limite = saude.saude_pct < 75
        if abaixo_limite:
            titulo = "Supervisor — saúde crítica"
            introducao = (
                f"A saúde do orçamento é {saude.saude_pct}%, abaixo do limite "
                "recomendado de 75%."
            )
        elif saude.saude_pct < 100:
            titulo = "Supervisor — orçamento com avisos"
            introducao = (
                f"A saúde do orçamento é {saude.saude_pct}%. Existem ocorrências "
                "que devem ser analisadas antes do envio ao cliente."
            )
        else:
            titulo = "Supervisor — orçamento verificado"
            introducao = "A saúde do orçamento é 100%. Não foram detetadas ocorrências."

        ocorrencias = sorted(
            resultado.itens,
            key=lambda item: (
                0 if item.severidade == CRITICO else 1,
                item.item,
                item.linha,
            ),
        )
        detalhes = "\n".join(
            f"• [{item.severidade}] {item.item} / {item.linha}: {item.problema}"
            for item in ocorrencias[:8]
        )
        if len(ocorrencias) > 8:
            detalhes += f"\n• … e mais {len(ocorrencias) - 8} ocorrência(s)."

        mensagem = (
            f"{introducao}\n\n"
            f"Críticas: {saude.criticos}  |  Avisos: {saude.avisos}  |  "
            f"Ocorrências: {saude.ocorrencias}"
        )
        if desatualizado:
            mensagem += (
                "\n\nATENÇÃO: o custeio mexeu desde o último recálculo completo."
                f"\nSe {acao} agora, o ficheiro sai com os números do recálculo "
                "anterior."
            )
        if detalhes:
            mensagem += f"\n\nPrincipais ocorrências:\n{detalhes}"
        mensagem += (
            "\n\nPode rever e corrigir o orçamento, ou assumir conscientemente "
            f"as ocorrências e {acao}."
        )

        dialog = QMessageBox(self)
        dialog.setWindowTitle(
            "Supervisor — custeio por recalcular" if desatualizado else titulo
        )
        dialog.setIcon(
            QMessageBox.Icon.Critical
            if abaixo_limite
            else QMessageBox.Icon.Warning
            if saude.saude_pct < 100 or desatualizado
            else QMessageBox.Icon.Information
        )
        dialog.setText(mensagem)
        recalcular_button = (
            dialog.addButton(
                "Atualizar custos agora", QMessageBox.ButtonRole.ActionRole
            )
            if desatualizado and not _ja_recalculou
            else None
        )
        continuar_button = dialog.addButton(
            "Assumir e continuar"
            if saude.saude_pct < 100
            else "Confirmar e continuar",
            QMessageBox.ButtonRole.AcceptRole,
        )
        operacoes_button = dialog.addButton(
            "Abrir Operações", QMessageBox.ButtonRole.ActionRole
        )
        auditoria_button = dialog.addButton(
            "Abrir Auditoria do Custeio", QMessageBox.ButtonRole.ActionRole
        )
        rever_button = dialog.addButton(
            "Rever orçamento", QMessageBox.ButtonRole.RejectRole
        )
        dialog.setDefaultButton(
            recalcular_button if recalcular_button is not None else rever_button
        )
        dialog.exec()
        escolhido = dialog.clickedButton()
        if recalcular_button is not None and escolhido is recalcular_button:
            # Recalcula e volta a mostrar o supervisor, agora com a saúde do
            # custeio novo. Só uma vez: depois do recálculo já não está velho.
            if not self.recalcular_e_carregar():
                return False
            return self._confirmar_supervisor(acao, _ja_recalculou=True)
        if escolhido is operacoes_button:
            self.tabs.setCurrentWidget(self.operacoes_tab)
            return False
        if escolhido is auditoria_button:
            if self.on_open_custeio_auditoria is not None:
                self.on_open_custeio_auditoria(ocorrencias[0] if ocorrencias else None)
            return False
        return escolhido is continuar_button

    def _preencher_cliente(self, cliente) -> None:
        nome = self.orcamento.cliente_nome if self.orcamento is not None else ""
        valores = {
            "nome": (cliente.nome if cliente is not None else nome) or "",
            "morada": (cliente.morada if cliente is not None else "") or "",
            "email": (cliente.email if cliente is not None else "") or "",
            "telefone": (cliente.telefone if cliente is not None else "") or "",
            "num_cliente": (cliente.num_cliente if cliente is not None else "") or "",
        }
        for chave, valor in valores.items():
            self._cliente_labels[chave].setText(valor)

    def _preencher_identificacao(self) -> None:
        orc = self.orcamento
        valores = {
            "num_orcamento": (orc.num_orcamento if orc else "") or "",
            "versao": format_version(orc.numero_versao) if orc else "",
            "data": self._format_data(orc.created_at) if orc else "",
            "obra": (orc.obra if orc else "") or "",
            "ref_cliente": (orc.ref_cliente if orc else "") or "",
        }
        for chave, valor in valores.items():
            self._orc_labels[chave].setText(valor)

    def _preencher_items(self, items) -> None:
        self.items_table.setRowCount(0)
        for item in items:
            row = self.items_table.rowCount()
            self.items_table.insertRow(row)
            valores = [
                str(item.ordem),
                item.codigo or "",
                item.descricao or item.item or "",
                format_mm(item.altura),
                format_mm(item.largura),
                format_mm(item.profundidade),
                item.unidade or "",
                format_quantity(item.quantidade),
                format_eur(item.preco_unitario),
                format_eur(item.preco_total),
            ]
            for col, texto in enumerate(valores):
                celula = criar_item_tabela(texto)
                # Com linhas altas (descrições de várias linhas), o resto da
                # linha tem de encostar em cima, senão os preços ficavam a
                # meio da altura, longe do item a que pertencem.
                celula.setTextAlignment(
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
                )
                self.items_table.setItem(row, col, celula)

        totais = calcular_totais_relatorio(items, self._iva_pct)
        self.total_label.setText(
            f"Total Qt: {format_quantity(totais.total_qt)}    |    "
            f"Subtotal: {format_eur(totais.subtotal)}    |    "
            f"IVA ({format_quantity(totais.iva_pct)}%): {format_eur(totais.iva)}"
            f"    |    Total Geral: {format_eur(totais.total_geral)}"
        )

    def _preencher_consumos(self, resumo) -> None:
        self._preencher_placas(resumo.placas)
        self._preencher_orlas(resumo.orlas)
        self._preencher_ferragens(resumo.ferragens)
        self._preencher_maquinas(resumo.maquinas)
        self._preencher_operacoes_detalhe(getattr(resumo, "operacoes", []))
        # Compact heights fitted to each table's row count (Part C).
        self._ajustar_altura_tabela(self.placas_table, max_linhas=12)
        self._ajustar_altura_tabela(self.orlas_table, max_linhas=8)
        self._ajustar_altura_tabela(self.ferragens_table, max_linhas=12)
        self._ajustar_altura_tabela(self.maquinas_table, max_linhas=6)
        self._ajustar_altura_tabela(self.operacoes_detalhe_table, max_linhas=10)

    def _preencher_placas(self, placas) -> None:
        self._carregando_placas = True
        try:
            self.placas_table.setRowCount(0)
            self._placas_por_linha = {}
            agravamento_total = Decimal("0")
            coluna_nao_stock = self.PLACAS_HEADERS.index("Não Stock")
            for placa in placas:
                row = self.placas_table.rowCount()
                self.placas_table.insertRow(row)
                self._placas_por_linha[row] = placa
                agravamento_total += placa.agravamento
                valores = {
                    "Ref": placa.ref_le or "",
                    "Descrição": placa.descricao_no_orcamento or "",
                    "P.Liq": format_eur(placa.pliq),
                    "Und": placa.unidade or "",
                    "Desp %": self._fmt_pct(placa.desp),
                    "Comp": self._fmt_mm(placa.comp_mp),
                    "Larg": self._fmt_mm(placa.larg_mp),
                    "Esp": self._fmt_mm(placa.esp_mp),
                    "Qt.Pla": str(placa.qt_placas),
                    "Área": self._fmt_m2(placa.area_placa),
                    "m² Usad": self._fmt_m2(placa.m2_consumidos),
                    "m² Peças": self._fmt_m2(placa.m2_total_pecas),
                    "C.MP Tot": format_eur(placa.custo_mp_total),
                    "C.Placa Usad": format_eur(placa.custo_placa_inteira),
                    "Custo no Orç.": format_eur(placa.custo_no_orcamento),
                }
                for col, header in enumerate(self.PLACAS_HEADERS):
                    if col == coluna_nao_stock:
                        item = QTableWidgetItem()
                        flags = (
                            item.flags()
                            | Qt.ItemFlag.ItemIsUserCheckable
                        ) & ~Qt.ItemFlag.ItemIsEditable
                        item.setFlags(flags)
                        item.setCheckState(
                            Qt.CheckState.Checked
                            if placa.nao_stock
                            else Qt.CheckState.Unchecked
                        )
                        item.setToolTip(self._tooltip_nao_stock(placa))
                        self.placas_table.setItem(row, col, item)
                    else:
                        self.placas_table.setItem(
                            row, col, criar_item_tabela(valores.get(header, ""))
                        )
        finally:
            self._carregando_placas = False

        self.agravamento_label.setText(
            f"Agravamento total por Não-Stock: {format_eur(agravamento_total)}"
            if placas
            else ""
        )

    def _tooltip_nao_stock(self, placa) -> str:
        """Explain the Não-Stock feature and show THIS board's surcharge.

        The surcharge is the whole-board cost minus the theoretical %-waste cost
        (Part B), shown whether or not the board is currently marked.
        """
        agravamento = placa.custo_placa_inteira - placa.custo_mp_total
        return (
            "Não Stock: placa comprada de propósito para a obra. Quando ativo, o "
            "orçamento usa o custo de placa inteira em vez do % desperdício.\n"
            f"Agravamento desta placa: +{format_eur(agravamento)} "
            f"({format_eur(placa.custo_placa_inteira)} − "
            f"{format_eur(placa.custo_mp_total)})."
        )

    def _on_placa_item_changed(self, item) -> None:
        """Toggle a board's Não-Stock state: persist and recalculate at once.

        The checkbox does everything on its own (8W.2-UX, Part A) — there is no
        save button: it saves the state, re-runs the costing and refreshes both
        the consumption tables and the "Relatório de Orçamento" tab.
        """
        if self._carregando_placas:
            return
        if item.column() != self.PLACAS_HEADERS.index("Não Stock"):
            return
        placa = self._placas_por_linha.get(item.row())
        if placa is None:
            return

        marcado = item.checkState() == Qt.CheckState.Checked
        try:
            with SessionLocal() as session:
                RelatorioConsumosService(session).guardar_nao_stock(
                    self.orcamento_versao_id,
                    [(placa.ref_le, placa.descricao_no_orcamento, placa.esp_mp, marcado)],
                )
        except SQLAlchemyError:
            self.status_label.setText("Não foi possível gravar o Não-Stock.")
            return

        # O custo de placa inteira só entra nas linhas depois da pipeline, por
        # isso este visto é dos poucos sítios da página que TEM de recalcular.
        # Fora do sinal: o recarregar volta a encher esta tabela e destruía o
        # próprio visto que o Qt ainda está a marcar (fecho sem mensagem, como
        # o do Enter no custeio a 18-09-2026).
        QTimer.singleShot(0, self.recalcular_e_carregar)

    def _preencher_orlas(self, orlas) -> None:
        self.orlas_table.setRowCount(0)
        for orla in orlas:
            row = self.orlas_table.rowCount()
            self.orlas_table.insertRow(row)
            valores = [
                orla.ref_orla or "",
                orla.descricao or "",
                self._fmt_mm(orla.espessura),
                self._fmt_mm(orla.largura),
                self._fmt_ml(orla.ml_total),
                format_eur(orla.custo_total),
            ]
            for col, texto in enumerate(valores):
                self.orlas_table.setItem(row, col, criar_item_tabela(texto))

    def _preencher_ferragens(self, ferragens) -> None:
        self.ferragens_table.setRowCount(0)
        for ferragem in ferragens:
            row = self.ferragens_table.rowCount()
            self.ferragens_table.insertRow(row)
            custo_und = (
                ferragem.custo_total / ferragem.qt_total
                if ferragem.qt_total
                else Decimal("0")
            )
            valores = [
                ferragem.ref_le or "",
                ferragem.descricao_no_orcamento or "",
                format_eur(ferragem.pliq),
                ferragem.unidade or "",
                self._fmt_pct(ferragem.desp),
                self._fmt_qt(ferragem.qt_total),
                self._fmt_ml(ferragem.ml),
                format_eur(custo_und),
                format_eur(ferragem.custo_total),
            ]
            for col, texto in enumerate(valores):
                self.ferragens_table.setItem(row, col, criar_item_tabela(texto))

    def _preencher_maquinas(self, maquinas) -> None:
        self.maquinas_table.setRowCount(0)
        for maquina in maquinas:
            row = self.maquinas_table.rowCount()
            self.maquinas_table.insertRow(row)
            valores = [
                maquina.centro,
                format_eur(maquina.custo_total),
                self._fmt_ml(maquina.ml_corte) if maquina.ml_corte else "",
                self._fmt_ml(maquina.ml_orlado) if maquina.ml_orlado else "",
                self._fmt_qt(maquina.num_pecas) if maquina.num_pecas else "",
            ]
            for col, texto in enumerate(valores):
                self.maquinas_table.setItem(row, col, criar_item_tabela(texto))

    def _preencher_operacoes_detalhe(self, operacoes) -> None:
        self.operacoes_detalhe_table.setRowCount(0)
        for operacao in operacoes:
            row = self.operacoes_detalhe_table.rowCount()
            self.operacoes_detalhe_table.insertRow(row)
            outros_tempos = (
                operacao.tempo_corte
                + operacao.tempo_orlagem
                + operacao.tempo_montagem_manual
            )
            valores = [
                operacao.operacoes,
                operacao.maquina,
                self._fmt_qt(operacao.qt_total),
                self._fmt_qt(operacao.tempo_setup),
                self._fmt_qt(operacao.tempo_cnc),
                self._fmt_qt(outros_tempos),
                format_eur(operacao.custo_total),
            ]
            for col, texto in enumerate(valores):
                self.operacoes_detalhe_table.setItem(
                    row, col, criar_item_tabela(texto)
                )

    def _preencher_simplificado(self, resumos) -> None:
        self.simplificado_table.setRowCount(0)
        if not resumos:
            self.simplificado_resumo.setText(
                "Esta versão não tem itens em custeio Simplificado."
            )
            return
        total_pecas = Decimal("0")
        total_custo = Decimal("0")
        for resumo in resumos:
            row = self.simplificado_table.rowCount()
            self.simplificado_table.insertRow(row)
            total_pecas += resumo.total_pecas
            total_custo += resumo.total_simplificado
            valores = (
                resumo.item_nome,
                resumo.codigo or "",
                format_quantity(resumo.total_pecas),
                resumo.escalao,
                format_quantity(resumo.pecas_finas),
                format_quantity(resumo.pecas_grossas),
                format_eur(resumo.custo_corte),
                format_eur(resumo.custo_orlagem),
                "Sim" if resumo.urgente else "Não",
                format_eur(resumo.custo_urgencia) if resumo.urgente else "—",
                "Sim" if resumo.sem_excel else "Não",
                format_eur(resumo.custo_sem_excel) if resumo.sem_excel else "—",
                format_eur(resumo.total_simplificado),
            )
            for col, texto in enumerate(valores):
                item = criar_item_tabela(texto)
                item.setToolTip(texto)
                if resumo.pecas_grossas and self.SIMPLIFICADO_HEADERS[col] == "Peças >19 mm":
                    item.setBackground(QColor(tema.OCRE_SUAVE))
                self.simplificado_table.setItem(row, col, item)
        self.simplificado_resumo.setText(
            f"Itens Simplificado: {len(resumos)}  |  Peças: {format_quantity(total_pecas)}  |  "
            f"Custo simplificado (por unidade de item): {format_eur(total_custo)}"
        )

    def _preencher_operacoes_linhas(self, linhas) -> None:
        self.operacoes_linhas_table.setRowCount(0)
        sem_operacoes = 0
        maquinas: set[str] = set()
        custo_total = Decimal("0")
        for linha in linhas:
            row = self.operacoes_linhas_table.rowCount()
            self.operacoes_linhas_table.insertRow(row)
            if linha.operacao == "(sem operações)":
                sem_operacoes += 1
            if linha.maquina and linha.maquina != "—":
                maquinas.add(linha.maquina)
            if linha.custo_atribuido is not None:
                custo_total += linha.custo_atribuido
            valores = (
                linha.item,
                get_custeio_linha_type_label(linha.tipo_linha),
                linha.linha,
                str(linha.operacao_ordem or ""),
                linha.operacao,
                linha.tipo_operacao,
                linha.maquina,
                linha.origem,
                linha.acao,
                linha.regra,
                format_quantity(linha.quantidade_total),
                format_quantity(linha.quantidade_base),
                format_quantity(linha.setup_configurado_min),
                format_quantity(linha.tempo_unidade_min),
                linha.unidade_tempo,
                format_quantity(linha.tempo_atribuido_min),
                format_eur(linha.custo_atribuido),
                linha.diagnostico,
            )
            for col, texto in enumerate(valores):
                item = criar_item_tabela(texto)
                item.setToolTip(texto)
                if linha.operacao == "(sem operações)":
                    item.setBackground(QColor("#F8D7DA"))
                elif linha.origem == "Edição local":
                    item.setBackground(QColor("#FFF3CD"))
                self.operacoes_linhas_table.setItem(row, col, item)
        self.operacoes_linhas_resumo.setText(
            f"Linhas do relatório: {len(linhas)}  |  Sem operações: {sem_operacoes}  |  "
            f"Máquinas: {len(maquinas)}  |  Custo de produção atribuído: "
            f"{format_eur(custo_total)}"
        )

    # ----- Formatting helpers -----

    # As tabelas do resumo de consumos mostram tudo com NO MÁXIMO duas casas
    # decimais (format_quantity_2): os m², os ml, os mm, as quantidades e as
    # percentagens saíam do cálculo com dez e doze casas e ninguém lia as
    # colunas. O valor guardado e o que entra nas contas não mudam.

    @staticmethod
    def _fmt_m2(valor) -> str:
        texto = format_quantity_2(valor)
        return f"{texto} m²" if texto else ""

    @staticmethod
    def _fmt_ml(valor) -> str:
        texto = format_quantity_2(valor)
        return f"{texto} ml" if texto else ""

    @staticmethod
    def _fmt_pct(valor) -> str:
        texto = format_quantity_2(valor)
        return f"{texto} %" if texto else ""

    @staticmethod
    def _fmt_mm(valor) -> str:
        texto = format_quantity_2(valor)
        return f"{texto} mm" if texto else ""

    @staticmethod
    def _fmt_qt(valor) -> str:
        return format_quantity_2(valor)

    @staticmethod
    def _format_data(value: datetime | None) -> str:
        if value is None:
            return ""
        return value.strftime("%Y-%m-%d")
