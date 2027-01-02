"""Production process list and detail page."""

from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from PySide6.QtCore import QDate, QObject, Qt, QThread, QTime, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QDesktopServices, QPixmap
try:
    from PySide6.QtGui import QFileSystemModel
except ImportError:  # PySide6 6.10 exposes QFileSystemModel from QtWidgets.
    from PySide6.QtWidgets import QFileSystemModel
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QStyle,
    QTableView,
    QTextEdit,
    QStackedWidget,
    QTreeView,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from app.core import diario_bordo
from app.core.session import app_session
from app.db.session import SessionLocal
from app.domain.datas import normalizar_data
from app.domain import pesquisa_texto
from app.domain.assistente_obra import (
    MODO_OCORRENCIAS_TODAS,
    assunto_email,
    corpo_email_html,
)
from app.domain.ocorrencia_relatorio import subtitulo_relatorio, titulo_relatorio
from app.domain.producao_estados import ESTADOS_PRODUCAO, entra_em_producao
from app.models.producao import Producao
from app.services.assistente_producao_service import AssistenteProducaoService
from app.services.email_service import carregar_email_config, enviar_email
from app.services.relatorio_producao_service import (
    gerar_dossier_obra_pdf,
    gerar_ocorrencias_pdf,
)
from app.ui.dialogs.email_orcamento_dialog import EmailOrcamentoDialog
from app.ui.helpers import escritorio_producao
from app.ui.widgets.corretor_ortografico import ligar_corretor
from app.ui.dialogs.ia_martelo_dialog import IaMarteloDialog
from app.services.cutrite_service import (
    execute_cutrite_import,
    execute_cutrite_resumo_pdf,
    find_lista_material_workbook,
    prepare_cutrite_import,
    prepare_cutrite_resumo_pdf,
)
from app.services import verificacao_pre_cutrite_service as verificacao_cutrite
from app.services import lista_material_decisoes_service as decisoes_materiais
from app.services.lista_material_excel_com import (
    descrever_erro,
    reparar_formulas as reparar_formulas_lista_material,
)
from app.services.woodstore_service import query_woodstore
from app.services.warehouse_board_catalog import WoodstoreBoardCatalogProvider
from app.services.lista_material_imos_service import (
    MACRO_IMPORT_BASE_IMOS,
    TEMPLATE_FILENAME,
    TEMPLATE_FILENAME_COLAR,
    execute_automation_cutrite_macro,
    execute_import_base_imos_macro,
    execute_import_csv_imos_macro,
    execute_import_listas_ferragens_macro,
    execute_lista_material_imos,
    prepare_lista_material_imos,
)
from app.services import lista_corte_imos_base_service as lista_base_imos
from app.services.lista_material_assistente_service import (
    ListaMaterialAssistantService,
)
from app.services.analise_lista_material_service import (
    hardware_sheet_differs,
    hardware_sources,
    import_hardware_cost,
)
from app.services.system_setting_service import SystemSettingService
from app.services.imos_imagem_service import KEY_PASTA_BASE_IMORDER
from app.services.imos_sql import base_da_encomenda, load_imos_config
from app.services.permission_service import (
    PERMISSAO_ANALISE_LISTA_MATERIAL,
    is_admin,
    permissions_for_user,
)
from app.ui.dialogs.analise_lista_material_dialog import AnaliseListaMaterialDialog
from app.services.producao_service import (
    ROTULOS_CAMPOS_PESQUISA,
    ProducaoService,
    campos_encontrados,
    codigo_processo_com_cliente,
    ano_sugerido_para_obra,
    converter_orcamento,
    criar_nova_versao,
    criar_processo_externo,
    dados_encomenda_phc,
    PastaNaoApagadaError,
    eliminar_processo_completo,
    gerar_nome_enc_imos_ix,
    gerar_nome_plano_cut_rite,
    listar_processos_por_encomenda,
    preparar_nova_versao,
)
from app.services.producao_ocorrencias_service import contar_ocorrencias
from app.services.sinonimos_service import carregar_sinonimos
from app.services.producao_atalho_orcamento_service import criar_atalho_orcamento
from app.services.producao_pastas_service import (
    AVISO_PASTA_OBRA_EM_FALTA,
    arvore_pastas_processo,
    caminho_versao_de_processo,
    caminho_versao_de_processo_existente,
    caminho_versao_para_criar,
    criar_pasta_versao,
    garantir_pasta_servidor,
    pasta_de_outro_cliente,
    preview_conteudo_pasta,
)
from app.services.producao_preparacao_service import (
    obter_email_projeto_ativo,
    supervisionar_para_producao,
)
from app.services.projeto_cliente_service import preparar_envio, registar_envio
from app.ui import tema
from app.utils.formatters import format_numero_pt
from app.ui.dialogs.converter_orcamento_dialog import ConverterOrcamentoDialog
from app.ui.dialogs.cutrite_progress_dialog import CutRiteProgressDialog
from app.ui.dialogs.gerar_listas_imos_dialog import GerarListasImosDialog
from app.ui.dialogs.imos_encomenda_dialog import ImosEncomendaDialog
from app.ui.dialogs.lista_material_pdf_dialog import ListaMaterialPdfDialog
from app.ui.dialogs.nova_versao_processo_dialog import NovaVersaoProcessoDialog
from app.ui.dialogs.novo_processo_dialog import NovoProcessoDialog
from app.ui.dialogs.ocorrencias_obra_dialog import OcorrenciasObraDialog
from app.ui.dialogs.producao_impressao_dialog import ProducaoImpressaoDialog
from app.ui.dialogs.producao_preparacao_dialog import ProducaoPreparacaoDialog
from app.ui.dialogs.producao_supervisao_dialog import SupervisaoProducaoDialog
from app.ui.dialogs.pastas_processo_dialog import PastasProcessoDialog
from app.ui.icones import decorar_barra, icone, icone_ficheiro
from app.ui.helpers.abrir_ix_cad import AbridorIxCad
from app.ui.helpers.detalhe_obra_worker import (
    DetalheObraResolvido,
    DetalheObraWorker,
)
from app.ui.helpers.colunas_producao import (
    COLUNAS_PRODUCAO,
    LARGURAS_DEFAULT_PRODUCAO,
    carregar_config,
    desserializar_config,
    guardar_config,
)
from app.ui.helpers.modelo_producao import ProducaoFilterProxy, ProducaoTableModel
from app.ui.helpers.vistas_producao import (
    VistaProducao,
    carregar_vistas,
    guardar_vistas,
    remover_vista,
    substituir_vista,
)
from app.ui.widgets.barra_cabecalho import BarraCabecalho
from app.ui.widgets.barra_pesquisa import BotaoLimparFiltros, CampoPesquisa
from app.ui.widgets.estado_splitter import ligar_persistencia_splitter
from app.ui.widgets.combo_sem_scroll import ComboPesquisavel, ComboSemScroll


TIPOS_PASTA_PRODUCAO = (
    "Encomenda de Cliente",
    "Encomenda de Cliente Final",
)

#: Prefixo do aviso de pesquisa sem resultados (usado para o poder limpar).
AVISO_SEM_RESULTADOS = "Sem resultados para"

#: Prefixo da explicação «porque é que esta obra apareceu na pesquisa».
AVISO_ENCONTRADO_EM = "Pesquisa encontrada em:"

#: Nome da entrada que representa "sem vista" no combo de vistas.
VISTA_SEM_FILTROS = "Todas as obras"

#: Data sentinela dos campos ``QDateEdit`` — apresentada como vazia.
DATA_VAZIA = QDate(1752, 9, 14)

#: Largura da setinha do calendário, quando o estilo não a souber dizer.
_LARGURA_SETA_CALENDARIO = 24

#: Passo 4 da Lista Material_IMOS (abrir a Análise da Lista Material no fim
#: do fluxo). Suprimido por agora: a análise de custos vai ser repensada.
#: O passo continua a aparecer, mas só avisa e abre o Excel. Pôr a True para
#: voltar a perguntar se se abre a análise.
PASSO_4_ANALISE_LISTA_MATERIAL_ATIVO = False

#: Aviso mostrado no passo 4 enquanto a análise estiver suprimida.
AVISO_PASSO_4_SUPRIMIDO = (
    "A transformação inicial ficou concluída.\n\n"
    "O passo 4 — módulo Análise da Lista Material (validar materiais e "
    "consultar custos) — está suprimido por agora: a análise de custos vai "
    "ser melhorada antes de voltar a ficar disponível.\n\n"
    "Ao fechar esta mensagem abre-se o Excel para continuar o trabalho."
)


class CampoData(QDateEdit):
    """Campo de data que, estando vazio, começa em HOJE quando se vai escolher.

    O "vazio" destes campos é, para o Qt, a data mínima — 14 de setembro de
    1752. Quem carregava na setinha para pôr a Data Início caía no calendário
    nesse ano e tinha de andar dois séculos e meio para a frente até chegar ao
    mês em que estamos. Hoje é a data que se quer em quase todos os casos, e é
    dela que se anda para trás ou para a frente.

    Só reage a gestos que já são "vou escolher uma data": a setinha do
    calendário, o F4 e as setas do teclado. Clicar no meio do campo para ler ou
    para escrever à mão NÃO preenche nada — senão bastava passar por cima de um
    processo para lhe aparecer uma data que ninguém pôs, e ela ficava gravada
    ao Salvar.
    """

    def _comecar_em_hoje_se_vazio(self) -> bool:
        """Põe hoje quando está vazio; devolve se chegou a mexer."""
        if self.date() != DATA_VAZIA:
            return False
        self.setDate(QDate.currentDate())
        return True

    def _e_na_setinha(self, posicao) -> bool:
        largura_seta = self.style().pixelMetric(
            QStyle.PixelMetric.PM_ScrollBarExtent, None, self
        ) or _LARGURA_SETA_CALENDARIO
        return posicao.x() >= self.width() - max(largura_seta, 16)

    def mousePressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if self._e_na_setinha(event.position().toPoint()):
            self._comecar_em_hoje_se_vazio()
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if event.key() in (
            Qt.Key.Key_F4,
            Qt.Key.Key_Down,
            Qt.Key.Key_Up,
            Qt.Key.Key_PageDown,
            Qt.Key.Key_PageUp,
        ) and self._comecar_em_hoje_se_vazio():
            return  # a primeira tecla serve só para chegar a hoje
        super().keyPressEvent(event)

#: Coluna usada para "ordem de entrada" (mais recentes em cima).
COLUNA_ORDEM_ENTRADA = next(
    indice
    for indice, coluna in enumerate(COLUNAS_PRODUCAO)
    if coluna.key == "criada_em"
)


class _ImagemPreviewLabel(QLabel):
    """Clickable preview label that delegates double-clicks to the page."""

    def __init__(self, on_double_click, parent=None) -> None:
        super().__init__(parent)
        self._on_double_click = on_double_click

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self._on_double_click()
        super().mouseDoubleClickEvent(event)


class _CutRiteWorker(QObject):
    """Corre a automação CUT-RITE fora da thread da UI."""

    progresso = Signal(str)
    falhou = Signal(str)
    concluido = Signal(str)

    def __init__(self, *, processo_id, pasta_servidor, nome_plano, nome_enc_imos,
                 fonte_excel=None):
        super().__init__()
        self._processo_id = processo_id
        self._pasta_servidor = pasta_servidor
        self._nome_plano = nome_plano
        self._nome_enc_imos = nome_enc_imos
        self._fonte_excel = fonte_excel

    def run(self) -> None:
        import pythoncom  # pywin32: COM STA nesta thread (necessário para UIA/win32)

        pythoncom.CoInitialize()
        try:
            with SessionLocal() as session:
                context = prepare_cutrite_import(
                    session,
                    current_id=self._processo_id,
                    pasta_servidor=self._pasta_servidor,
                    nome_plano_cut_rite=self._nome_plano,
                    nome_enc_imos=self._nome_enc_imos,
                    source_workbook_path=self._fonte_excel,
                )
            resultado = execute_cutrite_import(
                context,
                progress_callback=self.progresso.emit,
            )
            destino = ""
            try:
                destino = str(resultado.cutrite_target_data_dir)
            except Exception:
                destino = ""
            self.concluido.emit(destino)
        except Exception as exc:
            self.falhou.emit(str(exc))
        finally:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass


class _CutRitePdfWorker(QObject):
    """Exporta o resumo do plano CUT-RITE para PDF, fora da thread da UI."""

    progresso = Signal(str)
    falhou = Signal(str)
    concluido = Signal(str)

    def __init__(self, *, processo_id, pasta_servidor, nome_plano):
        super().__init__()
        self._processo_id = processo_id
        self._pasta_servidor = pasta_servidor
        self._nome_plano = nome_plano

    def run(self) -> None:
        import pythoncom  # COM STA nesta thread (UIA/win32)

        pythoncom.CoInitialize()
        try:
            with SessionLocal() as session:
                context = prepare_cutrite_resumo_pdf(
                    session,
                    current_id=self._processo_id,
                    pasta_servidor=self._pasta_servidor,
                    nome_plano_cut_rite=self._nome_plano,
                )
            output = execute_cutrite_resumo_pdf(
                context, progress_callback=self.progresso.emit
            )
            self.concluido.emit(str(output))
        except Exception as exc:
            self.falhou.emit(str(exc))
        finally:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass


class ProducaoPage(QWidget):
    """Production process page with an editable V3 detail form."""

    TABLE_HEADERS = [coluna.titulo for coluna in COLUNAS_PRODUCAO]
    COLUMN_WIDTHS = LARGURAS_DEFAULT_PRODUCAO

    #: Pede ao worker (noutra thread) os dados da obra que vivem no servidor.
    detalhe_pedido = Signal(int, int)

    def __init__(self) -> None:
        super().__init__()
        # Listas Material Integradas abertas (janelas próprias), por Nome Enc do iMos.
        self._listas_integradas: dict = {}

        self._todos: list[Producao] = []
        self._selected_processo_id: int | None = None
        self._ia_dialog: IaMarteloDialog | None = None
        self._dirty = False
        self._a_preencher_form = False
        #: O que os campos tinham quando a obra foi carregada. "Há alterações"
        #: é comparar com isto — e não "houve um sinal de texto alterado", que
        #: disparava sem ninguém escrever (o sublinhado do corretor, por ex.).
        self._form_original: tuple = ()
        self._a_filtrar = False
        self._a_perguntar_gravar = False
        self._cliente_id: int | None = None
        self._imagem_path: str | None = None
        self._imagem_preview_pixmap_original: QPixmap | None = None
        self._colunas_visiveis = [
            coluna.key for coluna in COLUNAS_PRODUCAO if coluna.visivel_default
        ]
        self._larguras_colunas = dict(LARGURAS_DEFAULT_PRODUCAO)
        self._guardar_larguras_agendado = False
        self._cutrite_thread = None
        self._cutrite_worker = None
        self._cutrite_dialog = None
        self._aplicando_config_colunas = False
        self._vistas: list[VistaProducao] = []
        self._cache_detalhe: dict[int, DetalheObraResolvido] = {}
        self._pedido_detalhe = 0
        self._iniciar_thread_detalhe()

        self.cabecalho = BarraCabecalho(
            "Produção",
            ["Obras em produção do Martelo V3"],
        )

        self.convert_button = QPushButton("Converter Orçamento")
        self.convert_button.setToolTip("Converter um orçamento adjudicado numa obra de produção")
        self.convert_button.clicked.connect(self._converter_orcamento)

        self.novo_processo_button = QPushButton("Novo Processo")
        self.novo_processo_button.setToolTip(
            "Criar uma obra a partir de uma encomenda do PHC ou do Cliente Final (Streamlit)"
        )
        self.novo_processo_button.clicked.connect(self._novo_processo)

        self.nova_versao_button = QPushButton("Novo Modelo/Versão")
        self.nova_versao_button.setToolTip(
            "Criar um novo Modelo/Versão do processo selecionado"
        )
        self.nova_versao_button.clicked.connect(self._nova_versao)

        self.lista_material_button = QPushButton("Lista Material_IMOS")
        self.lista_material_button.setIcon(icone_ficheiro("icon_excel.ico"))
        # Desde 16-11-2026 o botão usa o modelo COLAR (coluna «Colar» a seguir à
        # CNC_2 e o menu de colagens). Desde 03-12-2026 (pedido do Paulo) as peças
        # vêm da base do iMos, o que era o ensaio das Funções.
        self.lista_material_button.setToolTip(
            "Gerar o Excel 'Lista Material_IMOS' na pasta da obra, com as peças lidas "
            "diretamente do iMos (não é preciso exportar o CSV) e a coluna Colar "
            "(colagens de peças: duplo clique na coluna Colar ou botão «Colar»). "
            f"Modelo: «{TEMPLATE_FILENAME_COLAR}». O Cut-Rite recebe a coluna Colar: "
            "tem de a ter na lista de peças."
        )
        self.lista_material_button.clicked.connect(self._lista_material_imos)

        # A análise da Lista Material é uma função opcional e independente do
        # envio; as ações específicas do CUT-RITE ficam concentradas no botão.
        self.analisar_lista_material_action = QAction(
            "Analisar/Completar Lista Material…", self
        )
        self.analisar_lista_material_action.setIcon(icone_ficheiro("icon_excel.ico"))
        self.analisar_lista_material_action.setToolTip(
            "Depois de Importar CSV IMOS e executar AUTOMATION no Excel, "
            "guardar/fechar o livro, validar materiais Woodstore e analisar custos de produção"
        )
        self.analisar_lista_material_action.triggered.connect(
            self._analisar_lista_material
        )

        # As listas de ferragens que se exportavam do iMos, geradas pelo
        # Martelo com os mesmos .rdl e diretamente para a pasta da obra.
        self.gerar_listas_imos_action = QAction("Gerar listas iMOS (ferragens)…", self)
        self.gerar_listas_imos_action.setIcon(icone_ficheiro("icon_imos_2025.ico"))
        self.gerar_listas_imos_action.setToolTip(
            "Gerar sem abrir o iMos as listas 2_List_Ferragens, 3_Resumo_Precos, "
            "4_Etiqueta_Palete e 5_Custo_Obra_Ferragens, a partir da última "
            "gravação do desenho, diretamente para a pasta da obra. Mostra se as "
            "que lá estão já saíram da última gravação."
        )
        self.gerar_listas_imos_action.triggered.connect(self._abrir_gerar_listas_imos)

        self.enviar_cutrite_action = QAction(
            icone_ficheiro("icon_cut_rite.ico"), "Enviar CUT-RITE", self
        )
        self.enviar_cutrite_action.setToolTip(
            "Criar o plano de corte no CUT-RITE a partir da Lista Material"
        )
        self.enviar_cutrite_action.triggered.connect(self._enviar_cutrite)

        self.exportar_pdf_cutrite_action = QAction(
            icone_ficheiro("icon_pdf_cut_rite.ico"), "Exportar PDF CUT-RITE", self
        )
        self.exportar_pdf_cutrite_action.setToolTip(
            "Exportar o plano de corte em PDF e gravar diretamente na pasta da obra"
        )
        self.exportar_pdf_cutrite_action.triggered.connect(self._exportar_resumo_pdf)

        self.cutrite_menu = QMenu(self)
        self.cutrite_menu.setToolTipsVisible(True)
        self.cutrite_menu.addAction(self.enviar_cutrite_action)
        self.cutrite_menu.addAction(self.exportar_pdf_cutrite_action)

        self.cutrite_button = QPushButton("CUT-RITE")
        self.cutrite_button.setIcon(icone_ficheiro("icon_cut_rite.ico"))
        self.cutrite_button.setToolTip(
            "Ações do CUT-RITE: criar o plano de corte ou exportar o plano em "
            "PDF para a pasta da obra"
        )
        self.cutrite_button.setMenu(self.cutrite_menu)

        # Botão "Funções" com as ações da pasta da obra, como no CUT-RITE.
        self.preparacao_action = QAction("Preparação", self)
        self.preparacao_action.setIcon(icone("preparacao_producao"))
        self.preparacao_action.setToolTip(
            "Validar o que já está feito na pasta da obra (PDFs, Caderno de "
            "Encargos, programas CNC) e executar os passos que faltam até a "
            "obra ficar pronta para produção"
        )
        self.preparacao_action.triggered.connect(self._abrir_preparacao)

        self.imprimir_action = QAction("Imprimir", self)
        self.imprimir_action.setIcon(icone("imprimir"))
        self.imprimir_action.setToolTip(
            "Ver os documentos da pasta da obra e imprimir os selecionados pela "
            "sua ordem de prioridade (a ordem fica guardada para si)"
        )
        self.imprimir_action.triggered.connect(self._abrir_impressao)

        self.exportar_documentacao_action = QAction("Exportar documentação…", self)
        self.exportar_documentacao_action.setIcon(icone("exportar_documentacao"))
        self.exportar_documentacao_action.setToolTip(
            "Abrir o centro de PDFs: selecionar documentos separados, criar "
            "pacote combinado e usar presets pessoais"
        )
        self.exportar_documentacao_action.triggered.connect(
            self._abrir_exportar_documentacao
        )

        self.notificar_cliente_action = QAction("Notificar Cliente", self)
        self.notificar_cliente_action.setIcon(icone("notificar_cliente"))
        self.notificar_cliente_action.setToolTip(
            "Preparar o email que diz ao cliente que a obra vai para produção "
            "(o mesmo que o Martelo propõe ao passar de Desenho para Produção). "
            "Aqui pode fazê-lo a qualquer momento; quem envia continua a ser você"
        )
        self.notificar_cliente_action.triggered.connect(self._notificar_cliente)

        # O mesmo passo que o Gravar dá quando a obra entra em Produção, mas à
        # mão: para repetir quando o Streamlit estava desligado, ou para uma
        # obra que já estava em Produção.
        self.enviar_aprovisionamento_action = QAction(
            "Enviar para o Aprovisionamento", self
        )
        self.enviar_aprovisionamento_action.setIcon(icone("nav_producao"))
        self.enviar_aprovisionamento_action.setToolTip(
            "Avançar este modelo/versão no Escritório do Streamlit, de Desenho "
            "para o Aprovisionamento (fica registado «via MARTELO»). O estado da "
            "obra no Martelo não muda. Ao gravar uma obra que passa a Produção, "
            "isto já acontece sozinho."
        )
        self.enviar_aprovisionamento_action.triggered.connect(
            self._enviar_para_aprovisionamento
        )

        self.criar_encomenda_imos_action = QAction("Criar Encomenda IMOS…", self)
        self.criar_encomenda_imos_action.setIcon(
            icone_ficheiro("icon_imos_2025.ico")
        )
        self.criar_encomenda_imos_action.setToolTip(
            "Criar no iMos a pasta do cliente (se faltar) e a encomenda desta "
            "obra. Mostra primeiro tudo o que vai ser criado; nada é gravado "
            "sem confirmação."
        )
        self.criar_encomenda_imos_action.triggered.connect(
            self._abrir_criar_encomenda_imos
        )

        # O mesmo que o «Abrir iX CAD» do iX Organizer: abre a obra com as
        # propriedades do iMos, não só o ficheiro .dwg. Também está no botão
        # dentro do campo «Nome Enc IMOS IX».
        self.abrir_ix_cad_action = QAction("Abrir no iX CAD", self)
        self.abrir_ix_cad_action.setIcon(icone_ficheiro("icon_imos_2025.ico"))
        self.abrir_ix_cad_action.setToolTip(
            "Abrir esta obra no iX CAD, como o «Abrir iX CAD» do Organizer. "
            "Confirma primeiro que a encomenda existe no iMos; se o iX CAD "
            "estiver fechado, o Martelo pergunta se o deve abrir."
        )
        self.abrir_ix_cad_action.triggered.connect(self._abrir_no_ix_cad)
        self._abridor_ix_cad: AbridorIxCad | None = None

        self.criar_placas_action = QAction("Consultar e criar placas…", self)
        self.criar_placas_action.setIcon(icone_ficheiro("icon_imos_2025.ico"))
        self.criar_placas_action.setToolTip(
            "Ver se uma placa já existe no PHC, no Woodstore, no iMos e nas "
            "Matérias-Primas. Se não existir, propõe o nome, prepara o pedido "
            "para as compras e o ficheiro para importar no Organizer. Não "
            "precisa de escolher uma obra."
        )
        self.criar_placas_action.triggered.connect(self._abrir_criar_placas)

        self.funcoes_menu = QMenu(self)
        self.funcoes_menu.setToolTipsVisible(True)
        self.funcoes_menu.addAction(self.abrir_ix_cad_action)
        self.funcoes_menu.addAction(self.gerar_listas_imos_action)
        self.funcoes_menu.addAction(self.analisar_lista_material_action)
        self.funcoes_menu.addSeparator()
        self.funcoes_menu.addAction(self.preparacao_action)
        self.funcoes_menu.addAction(self.imprimir_action)
        self.funcoes_menu.addAction(self.exportar_documentacao_action)
        self.funcoes_menu.addAction(self.notificar_cliente_action)
        self.funcoes_menu.addAction(self.enviar_aprovisionamento_action)
        self.funcoes_menu.addAction(self.criar_encomenda_imos_action)
        self.funcoes_menu.addSeparator()
        self.funcoes_menu.addAction(self.criar_placas_action)

        self.funcoes_button = QPushButton("Funções")
        self.funcoes_button.setToolTip(
            "Funções sobre a obra e a respetiva pasta: abrir a obra no iX CAD, "
            "gerar as listas de ferragens do iMos, analisar a Lista Material, "
            "preparar a produção, imprimir, avisar o cliente, enviar para o "
            "Aprovisionamento (Streamlit) e criar a encomenda no iMos. Também "
            "consulta e cria placas (sem precisar de obra)"
        )
        self.funcoes_button.setMenu(self.funcoes_menu)

        self.ocorrencias_button = QPushButton("Ocorrências")
        self.ocorrencias_button.setToolTip(
            "Diário da obra: o que o cliente reportou, o que se combinou, o que "
            "correu mal. Não altera os dados da obra."
        )
        self.ocorrencias_button.clicked.connect(self._abrir_ocorrencias)

        self.delete_button = QPushButton("Eliminar")
        self.delete_button.setToolTip("Eliminar obra: registo e/ou pasta no servidor")
        self.delete_button.clicked.connect(self._eliminar_processo)

        self.save_button = QPushButton("Salvar")
        self.save_button.setToolTip("Gravar as alterações da obra selecionada")
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self._save)

        self.refresh_button = QPushButton("Atualizar")
        self.refresh_button.setToolTip("Recarregar a lista de obras")
        self.refresh_button.clicked.connect(self.carregar_processos)

        self.ia_martelo_button = QPushButton("🔨 IA Martelo")
        self.ia_martelo_button.setToolTip(
            "Abrir o assistente IA Martelo: pesquisa e ponto de situação, "
            "relatórios PDF, texto para WhatsApp e emails ao cliente."
        )
        self.ia_martelo_button.clicked.connect(self._abrir_ia_martelo)

        # Botão direto para a Lista Material Integrada (o Paulo, 30-11-2026): ficou no lugar do
        # «Atualizar dados V2», que só servia para a fase de transição do V2 para o V3.
        self.lista_integrada_button = QPushButton("Lista Material Integrada")
        self.lista_integrada_button.setIcon(icone("lista_material_integrada"))
        self.lista_integrada_button.setToolTip(
            "Abrir a Lista Material Integrada da obra escolhida (a lista de peças lida do iMos e "
            "trabalhada no Martelo: peças, colagens, orlas, ferragens, por artigo, Cut-Rite, "
            "etiqueta de palete)."
        )
        self.lista_integrada_button.setStyleSheet(
            "QPushButton { border: 2px solid #2E7D4F; color: #1E5B39; "
            "font-weight: bold; }"
        )
        self.lista_integrada_button.clicked.connect(self._lista_material_integrada)

        actions_layout = QHBoxLayout()
        actions_layout.addWidget(self.convert_button)
        actions_layout.addWidget(self.novo_processo_button)
        actions_layout.addWidget(self.nova_versao_button)
        actions_layout.addWidget(self.lista_material_button)
        actions_layout.addWidget(self.cutrite_button)
        actions_layout.addWidget(self.funcoes_button)
        actions_layout.addWidget(self.ocorrencias_button)
        actions_layout.addWidget(self.delete_button)
        actions_layout.addWidget(self.save_button)
        actions_layout.addWidget(self.refresh_button)
        actions_layout.addWidget(self.lista_integrada_button)
        actions_layout.addWidget(self.ia_martelo_button)
        actions_layout.addStretch()
        # Os icones vem do TEXTO de cada botao (ver app/ui/icones.py): a
        # mesma acao fica com a mesma cara em todas as paginas.
        decorar_barra(actions_layout)

        self.campo_pesquisa = CampoPesquisa()
        self.campo_pesquisa.pesquisa_mudou.connect(self._render)

        # Pesquisa dedicada ao Nº Enc PHC. A pesquisa do lado não sabe se
        # «1320» é uma encomenda ou um pedaço de texto noutro campo qualquer,
        # e devolve tudo o que apanha; aqui procura-se só na coluna certa.
        self.enc_phc_input = QLineEdit()
        self.enc_phc_input.setPlaceholderText("Nº Enc PHC")
        self.enc_phc_input.setClearButtonEnabled(True)
        self.enc_phc_input.setFixedWidth(140)
        self.enc_phc_input.setToolTip(
            "Procurar SÓ pelo número da encomenda. Vai estreitando à medida "
            "que escreve (14 → 1449, 1463, 1494).\n"
            "Ignora os zeros à frente (0100 = 100) e distingue o underscore: "
            "«182» não encontra a obra «_182», que é do Streamlit."
        )
        self.enc_phc_input.textChanged.connect(self._render)

        self.limpar_filtros_button = BotaoLimparFiltros()
        self.limpar_filtros_button.clicked.connect(self._limpar_filtros)

        self.estado_combo = ComboSemScroll()
        self.cliente_combo = ComboPesquisavel()
        self.responsavel_combo = ComboSemScroll()
        self.cliente_combo.setToolTip(
            "Só mostra os clientes com obras do responsável escolhido. "
            + ComboPesquisavel.DICA
        )
        self.estado_combo.currentTextChanged.connect(self._render)
        # Campo onde se escreve: só filtra quando se escolhe um cliente.
        self.cliente_combo.currentIndexChanged.connect(self._render)
        self.responsavel_combo.currentTextChanged.connect(self._on_responsavel_mudou)

        self.vista_combo = ComboSemScroll()
        self.vista_combo.setMinimumWidth(150)
        self.vista_combo.setToolTip(
            "Vistas guardadas: combinações de pesquisa e filtros, suas e só suas"
        )
        self.vista_combo.currentIndexChanged.connect(self._aplicar_vista_escolhida)

        self.vista_button = QPushButton("★")
        self.vista_button.setToolTip("Guardar ou eliminar vistas")
        self.vista_button.setFixedWidth(30)
        self.vista_button.clicked.connect(self._abrir_menu_vistas)

        self.minhas_check = QCheckBox("👤 As minhas obras")
        self.minhas_check.setToolTip(
            "Selecionar diretamente o responsável correspondente ao utilizador atual."
        )
        self.minhas_check.toggled.connect(self._filtrar_minhas_obras)

        self.obras_ano_label = QLabel("")
        self.obras_ano_label.setObjectName("producaoObrasAno")
        self.obras_ano_label.setStyleSheet(
            f"QLabel#producaoObrasAno {{ background-color: {tema.BEGE_AREIA}; "
            f"color: {tema.CASTANHO_ESCURO}; border: 1px solid {tema.CASTANHO_MEDIO}; "
            "border-radius: 4px; padding: 4px 12px; font-weight: bold; }"
        )
        self.obras_ano_label.setToolTip(
            "Obras do ano atual. Com Responsável = Todos conta todas as obras do ano; "
            "com um responsável escolhido conta só as obras desse responsável no ano. "
            "O total de todos os anos está no rodapé da tabela."
        )

        filters_layout = QHBoxLayout()
        filters_layout.setSpacing(10)
        filters_layout.addWidget(QLabel("Vista"))
        filters_layout.addWidget(self.vista_combo)
        filters_layout.addWidget(self.vista_button)
        filters_layout.addWidget(self.campo_pesquisa)
        # Sem rótulo ao lado: o próprio campo já diz «Nº Enc PHC» lá dentro, e
        # esta barra tem de caber num portátil sem cortar os filtros da direita.
        filters_layout.addWidget(self.enc_phc_input)
        filters_layout.addWidget(QLabel("Estado"))
        filters_layout.addWidget(self.estado_combo)
        filters_layout.addWidget(QLabel("Cliente"))
        filters_layout.addWidget(self.cliente_combo)
        filters_layout.addWidget(QLabel("Responsável"))
        filters_layout.addWidget(self.responsavel_combo)
        filters_layout.addWidget(self.minhas_check)
        filters_layout.addWidget(self.limpar_filtros_button)
        filters_layout.addStretch()
        filters_layout.addWidget(self.obras_ano_label)

        self.status_label = QLabel("")
        self.status_label.setObjectName("producaoStatus")

        self.detail_panel = self._criar_painel_detalhe()

        self.modelo = ProducaoTableModel(self)
        self.proxy = ProducaoFilterProxy(self)
        self.proxy.setSourceModel(self.modelo)

        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(
            COLUNA_ORDEM_ENTRADA,
            Qt.SortOrder.DescendingOrder,
        )
        header = self.table.horizontalHeader()
        header.setSortIndicatorShown(True)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setSectionsMovable(False)
        header.setStretchLastSection(False)
        header.setStyleSheet(tema.ESTILO_CABECALHO_VISTAS_DADOS)
        header.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        header.customContextMenuRequested.connect(self._abrir_menu_colunas)
        header.setToolTip(
            "Clique com o botão direito para escolher as colunas visíveis. "
            "As larguras e as colunas escolhidas ficam guardadas por utilizador."
        )
        self._aplicar_larguras_colunas()
        header.sectionResized.connect(self._on_coluna_redimensionada)
        self._carregar_config_colunas()
        self.table.selectionModel().selectionChanged.connect(self._on_select_row)
        self.table.doubleClicked.connect(self._handle_table_double_click)

        self.footer_label = QLabel("")
        self.footer_label.setObjectName("producaoFooter")
        self.footer_label.setStyleSheet(
            f"color: {tema.CASTANHO_ESCURO}; font-weight: bold; padding: 4px;"
        )

        # Sem isto o mínimo natural da tabela rouba altura ao detalhe da obra.
        self.table.setMinimumHeight(120)

        table_panel = QWidget()
        table_layout = QVBoxLayout(table_panel)
        table_layout.setContentsMargins(0, 0, 0, 0)
        table_layout.setSpacing(6)
        table_layout.addWidget(self.table, stretch=1)
        table_layout.addWidget(self.footer_label)

        self.splitter = QSplitter(Qt.Orientation.Vertical)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.addWidget(self.detail_panel)
        self.splitter.addWidget(table_panel)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 1)
        # Chave nova: o layout mudou, as alturas guardadas do layout antigo
        # deixariam a tabela demasiado alta.
        if not ligar_persistencia_splitter(self.splitter, "producao_detalhe_amplo"):
            self.splitter.setSizes([660, 210])

        layout = QVBoxLayout()
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)
        layout.addWidget(self.cabecalho)
        layout.addLayout(actions_layout)
        layout.addLayout(filters_layout)
        layout.addWidget(self.status_label)
        layout.addWidget(self.splitter, stretch=1)

        self.setLayout(layout)
        self._carregar_vistas()
        self._carregar_sinonimos()
        self.carregar_processos()

    def _criar_painel_detalhe(self) -> QScrollArea:
        grupo = QGroupBox("Detalhe da obra")
        grupo.setStyleSheet(
            f"QGroupBox {{ color: {tema.CASTANHO_ESCURO}; font-weight: bold; }}"
        )

        self.processo_input = self._readonly_line()
        self.nome_plano_corte_input = self._readonly_line()
        self.nome_plano_corte_input.setToolTip(
            "Nome do plano CUT-RITE derivado do processo"
        )
        self.nome_enc_imos_ix_input = self._readonly_line()
        self.nome_enc_imos_ix_input.setToolTip(
            "Nome da encomenda IMOS iX derivado do processo. O botão à direita "
            "abre a obra no iX CAD."
        )
        self.nome_enc_imos_ix_input.addAction(
            self.abrir_ix_cad_action, QLineEdit.ActionPosition.TrailingPosition
        )
        self.ano_input = QLineEdit()
        self.num_enc_phc_input = QLineEdit()
        self.versao_obra_input = QLineEdit()
        self.versao_obra_input.setMaxLength(2)
        self.versao_plano_input = QLineEdit()
        self.versao_plano_input.setMaxLength(2)
        self.cliente_input = self._readonly_line()
        self.cliente_simplex_input = self._readonly_line()
        self.num_cliente_phc_input = self._readonly_line()
        self.num_orcamento_input = QLineEdit()
        self.versao_orc_input = QLineEdit()
        self.preco_total_input = QLineEdit()
        self.qt_artigos_input = QLineEdit()

        self.estado_form_combo = ComboSemScroll()
        self.estado_form_combo.addItems(ESTADOS_PRODUCAO)

        self.responsavel_form_combo = ComboSemScroll()
        self.responsavel_form_combo.setEditable(True)

        self.ref_cliente_input = QLineEdit()
        self.obra_input = QLineEdit()
        self.localizacao_input = QLineEdit()
        self.data_inicio_input = self._campo_data()
        self.data_entrega_input = self._campo_data()

        self.tipo_pasta_combo = ComboSemScroll()
        self.tipo_pasta_combo.addItems(TIPOS_PASTA_PRODUCAO)

        # Cada linha agrupa campos que se leem em conjunto (nomes do processo,
        # cliente, números da encomenda, orçamento, datas...). O número no fim
        # de cada campo é o peso da largura dentro da linha: com 2 e 1 o
        # primeiro campo fica com o dobro da largura do segundo.
        linhas_campos = [
            [
                ("Processo", self.processo_input, 2),
                (
                    "Nome Plano CUT-RITE",
                    self.nome_plano_corte_input,
                    2,
                    "icon_cut_rite.ico",
                ),
                (
                    "Nome Enc IMOS IX",
                    self.nome_enc_imos_ix_input,
                    2,
                    "icon_imos_2025.ico",
                ),
            ],
            [
                ("Cliente", self.cliente_input, 3),
                ("Cliente simplex", self.cliente_simplex_input, 3),
                ("Nº Cliente PHC", self.num_cliente_phc_input, 1),
            ],
            [
                ("Nº Enc PHC", self.num_enc_phc_input, 1),
                ("Modelo", self.versao_obra_input, 1),
                ("Versão", self.versao_plano_input, 1),
                ("Ano", self.ano_input, 1),
            ],
            [
                ("Nº Orçamento", self.num_orcamento_input, 1),
                ("V. Orç", self.versao_orc_input, 1),
                ("Qt artigos", self.qt_artigos_input, 1),
                ("Preço total", self.preco_total_input, 1),
            ],
            [
                ("Estado", self.estado_form_combo, 2),
                ("Responsável", self.responsavel_form_combo, 3),
            ],
            [
                ("Ref Cliente", self.ref_cliente_input, 1),
                ("Obra", self.obra_input, 1),
                ("Localização", self.localizacao_input, 1),
            ],
            [
                ("Data Início", self.data_inicio_input, 1),
                ("Data Entrega", self.data_entrega_input, 1),
                ("Tipo Pasta", self.tipo_pasta_combo, 1),
            ],
        ]
        dados_layout = QVBoxLayout()
        dados_layout.setContentsMargins(0, 0, 0, 0)
        dados_layout.setSpacing(4)
        campos = []
        primeiras_etiquetas = []
        for linha in linhas_campos:
            linha_layout = QHBoxLayout()
            linha_layout.setContentsMargins(0, 0, 0, 0)
            linha_layout.setSpacing(6)
            for indice, campo in enumerate(linha):
                label, widget, peso, *icone = campo
                label_widget = (
                    self._label_com_icone(label, icone[0])
                    if icone
                    else QLabel(label)
                )
                if indice == 0:
                    primeiras_etiquetas.append(label_widget)
                linha_layout.addWidget(label_widget)
                linha_layout.addWidget(widget, peso)
                campos.append(widget)
            # Peso igual em todas as linhas: os campos espalham-se pela altura
            # do painel em vez de ficarem colados ao topo, ao lado da imagem.
            dados_layout.addLayout(linha_layout, 1)

        # A primeira etiqueta de cada linha fica com a mesma largura para que
        # todos os primeiros campos comecem alinhados.
        largura_etiqueta = max(
            etiqueta.sizeHint().width() for etiqueta in primeiras_etiquetas
        )
        for etiqueta in primeiras_etiquetas:
            etiqueta.setMinimumWidth(largura_etiqueta)

        self._compactar_campos_detalhe(campos)

        dados_widget = QWidget()
        dados_widget.setLayout(dados_layout)
        dados_widget.setMinimumWidth(520)

        painel_imagem = self._criar_painel_imagem()

        # Divisor arrastável: cada utilizador ajusta campos vs imagem e a
        # posição fica guardada.
        self.splitter_detalhe = QSplitter(Qt.Orientation.Horizontal)
        self.splitter_detalhe.setChildrenCollapsible(False)
        self.splitter_detalhe.setHandleWidth(10)
        self.splitter_detalhe.addWidget(dados_widget)
        self.splitter_detalhe.addWidget(painel_imagem)
        self.splitter_detalhe.setStretchFactor(0, 1)
        self.splitter_detalhe.setStretchFactor(1, 1)
        self.splitter_detalhe.setToolTip(
            "Arraste para dar mais espaço aos campos ou à imagem — fica guardado"
        )
        if not ligar_persistencia_splitter(
            self.splitter_detalhe, "producao_detalhe_topo"
        ):
            self.splitter_detalhe.setSizes([900, 900])

        self.descricao_artigos_text = self._text_edit()
        self.materias_usados_text = self._text_edit()
        self.descricao_producao_text = self._text_edit()
        self.notas1_text = self._text_edit()
        self.notas2_text = self._text_edit()
        self.notas3_text = self._text_edit()

        textos_grid = QGridLayout()
        textos_grid.setContentsMargins(0, 0, 0, 0)
        textos_grid.setHorizontalSpacing(10)
        textos_grid.setVerticalSpacing(4)
        textos = [
            ("Descrição artigos", self.descricao_artigos_text),
            ("Matérias usados", self.materias_usados_text),
            ("Descrição produção", self.descricao_producao_text),
            ("Notas 1", self.notas1_text),
            ("Notas 2", self.notas2_text),
            ("Notas 3", self.notas3_text),
        ]
        # 2 linhas x 3 colunas: cada bloco ocupa uma linha de label e outra de campo.
        for index, (label, widget) in enumerate(textos):
            row = (index // 3) * 2
            col = index % 3
            textos_grid.addWidget(QLabel(label), row, col)
            textos_grid.addWidget(widget, row + 1, col)
        for col in range(3):
            textos_grid.setColumnStretch(col, 1)

        layout = QVBoxLayout(grupo)
        layout.setContentsMargins(10, 14, 10, 10)
        layout.setSpacing(10)
        layout.addWidget(self.splitter_detalhe)
        layout.addLayout(textos_grid)

        self._readonly_widgets = [
            self.processo_input,
            self.nome_plano_corte_input,
            self.nome_enc_imos_ix_input,
            self.cliente_input,
            self.cliente_simplex_input,
            self.num_cliente_phc_input,
        ]
        self._editable_widgets = [
            self.ano_input,
            self.num_enc_phc_input,
            self.versao_obra_input,
            self.versao_plano_input,
            self.num_orcamento_input,
            self.versao_orc_input,
            self.preco_total_input,
            self.qt_artigos_input,
            self.estado_form_combo,
            self.responsavel_form_combo,
            self.ref_cliente_input,
            self.obra_input,
            self.localizacao_input,
            self.data_inicio_input,
            self.data_entrega_input,
            self.tipo_pasta_combo,
            self.descricao_artigos_text,
            self.materias_usados_text,
            self.descricao_producao_text,
            self.notas1_text,
            self.notas2_text,
            self.notas3_text,
        ]
        self._aplicar_tooltips_editaveis()
        self._ligar_sinais_edicao()
        self._preparar_link_pasta_orcamento()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(grupo)
        scroll.setMinimumHeight(240)
        return scroll

    def _compactar_campos_detalhe(self, campos: list[QWidget]) -> None:
        """Keep the detail fields short so the whole form stays visible.

        A altura é fixa e a largura fica entregue aos pesos de cada linha
        (``QSizePolicy.Ignored``), senão a largura natural dos campos mandava
        mais do que os pesos e as linhas ficavam todas iguais.
        """
        for campo in campos:
            campo.setFixedHeight(22)
            campo.setSizePolicy(
                QSizePolicy.Policy.Ignored,
                QSizePolicy.Policy.Fixed,
            )
            campo.setMinimumWidth(50)

    @staticmethod
    def _definir_data(campo: QDateEdit, valor: object) -> None:
        """Show one stored date; anything invalid leaves the field empty."""
        texto = normalizar_data(valor)
        data = QDate.fromString(texto, "dd-MM-yyyy") if texto else QDate()
        campo.setDate(data if data.isValid() else DATA_VAZIA)

    @staticmethod
    def _texto_data(campo: QDateEdit) -> str | None:
        """Return the field's date as ``dd-mm-aaaa``, or None when empty."""
        data = campo.date()
        if not data.isValid() or data == DATA_VAZIA:
            return None
        return data.toString("dd-MM-yyyy")

    def _formatar_preco_total(self) -> None:
        """Normalise the price as the user leaves the field."""
        texto = self.preco_total_input.text().strip()
        if not texto:
            self.preco_total_input.setStyleSheet("")
            return

        try:
            valor = self._decimal_or_none(texto)
        except ValueError:
            self.preco_total_input.setStyleSheet(f"color: {tema.TEXTO_ERRO};")
            self.status_label.setText(
                "Preço total inválido — use números, por exemplo 17300,00."
            )
            return

        self.preco_total_input.setStyleSheet("")
        if valor is not None:
            self.preco_total_input.setText(format_numero_pt(valor))

    def _campo_data(self) -> QDateEdit:
        """Date field with calendar popup; empty is the minimum date."""
        campo = CampoData()
        campo.setDisplayFormat("dd-MM-yyyy")
        campo.setCalendarPopup(True)
        campo.setMinimumDate(DATA_VAZIA)
        campo.setSpecialValueText(" ")  # data mínima é apresentada como vazio
        campo.setDate(DATA_VAZIA)
        campo.setToolTip(
            "Escolha no calendário ou escreva dd-mm-aaaa. "
            "Estando vazio, carregar na setinha começa em HOJE. "
            "Para limpar, recue até a data ficar vazia."
        )
        return campo

    def _readonly_line(self) -> QLineEdit:
        line = QLineEdit()
        line.setReadOnly(True)
        line.setStyleSheet(
            f"background-color: {tema.BEGE_AREIA}; color: {tema.CASTANHO_ESCURO};"
        )
        return line

    def _text_edit(self) -> QTextEdit:
        text_edit = QTextEdit()
        text_edit.setAcceptRichText(False)
        text_edit.setMinimumHeight(66)
        ligar_corretor(text_edit)
        return text_edit

    def _criar_painel_imagem(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.imagem_preview = _ImagemPreviewLabel(self._abrir_imagem_pdf)
        self.imagem_preview.setText("Sem imagem")
        self.imagem_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.imagem_preview.setMinimumSize(460, 300)
        self.imagem_preview.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        self.imagem_preview.setStyleSheet(
            f"QLabel {{ border: 1px solid {tema.CINZA_CASTANHO}; "
            f"background-color: {tema.BEGE_AREIA}; color: {tema.CASTANHO_ESCURO}; }}"
        )
        self.imagem_preview.setToolTip("Imagem do IMOS (automatica)")

        self.fs_model = QFileSystemModel()
        self.arvore_pasta = QTreeView()
        self.arvore_pasta.setModel(self.fs_model)
        self.arvore_pasta.setMinimumSize(460, 300)
        self.arvore_pasta.setHeaderHidden(True)
        self.arvore_pasta.setStyleSheet(
            f"QTreeView {{ background-color: {tema.BEGE_CLARO};"
            f" color: {tema.CASTANHO_ESCURO}; border: 1px solid {tema.CINZA_CASTANHO}; }}"
            f"QTreeView::item {{ color: {tema.CASTANHO_ESCURO}; padding: 2px; }}"
            + tema.ESTILO_REALCE_VISTAS_DADOS
        )
        self.arvore_pasta.setToolTip(
            "Conteudo da pasta da obra - duplo-clique abre o ficheiro/pasta"
        )
        self.arvore_pasta.doubleClicked.connect(self._abrir_item_arvore)
        for coluna in (1, 2, 3):
            self.arvore_pasta.setColumnHidden(coluna, True)

        self.imagem_stack = QStackedWidget()
        self.imagem_stack.addWidget(self.imagem_preview)
        self.imagem_stack.addWidget(self.arvore_pasta)

        layout.addWidget(self.imagem_stack, stretch=1)
        layout.addWidget(self._criar_campo_pasta_obra())
        return panel

    def _criar_campo_pasta_obra(self) -> QWidget:
        """Read-only, selectable folder path with copy/open shortcuts."""
        painel = QWidget()
        layout = QVBoxLayout(painel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        titulo = QLabel("Pasta da obra")
        titulo.setStyleSheet(f"color: {tema.CASTANHO_MEDIO}; font-size: 11px;")

        self.pasta_obra_input = QLineEdit()
        self.pasta_obra_input.setReadOnly(True)
        self.pasta_obra_input.setCursorPosition(0)
        self.pasta_obra_input.setStyleSheet(
            f"background-color: {tema.BEGE_AREIA}; color: {tema.CASTANHO_ESCURO};"
        )
        self.pasta_obra_input.setToolTip(
            "Caminho da pasta deste Modelo/Versão — pode selecionar e copiar (Ctrl+C)"
        )

        self.abrir_pasta_campo_button = QPushButton("Abrir")
        self.abrir_pasta_campo_button.setIcon(icone("pasta_abrir"))
        self.abrir_pasta_campo_button.setToolTip(
            "Abrir esta pasta no explorador (o caminho pode ser copiado do campo)"
        )
        self.abrir_pasta_campo_button.clicked.connect(self._abrir_pasta_versao_selecionada)

        linha = QHBoxLayout()
        linha.setContentsMargins(0, 0, 0, 0)
        linha.setSpacing(4)
        linha.addWidget(self.pasta_obra_input, stretch=1)
        linha.addWidget(self.abrir_pasta_campo_button)

        layout.addWidget(titulo)
        layout.addLayout(linha)
        return painel

    def _preparar_link_pasta_orcamento(self) -> None:
        """Add an inline 'open budget folder' action to Nº Orçamento / V. Orç.

        A ação só fica visível quando os dois campos estão preenchidos e a
        pasta do orçamento existe mesmo no servidor.
        """
        self._pasta_orcamento: Path | None = None
        icone_pasta = icone("pasta_abrir")

        self._acoes_pasta_orcamento = []
        for campo in (self.num_orcamento_input, self.versao_orc_input):
            acao = QAction(icone_pasta, "Abrir pasta do orçamento", campo)
            acao.setVisible(False)
            acao.triggered.connect(self._abrir_pasta_orcamento)
            campo.addAction(acao, QLineEdit.ActionPosition.TrailingPosition)
            self._acoes_pasta_orcamento.append(acao)
            campo.editingFinished.connect(self._reavaliar_pasta_orcamento)

    def _definir_link_pasta_orcamento(self, pasta) -> None:
        """Show or hide the inline shortcut to the budget folder."""
        if not hasattr(self, "_acoes_pasta_orcamento"):
            return

        self._pasta_orcamento = pasta
        dica = (
            f"Abrir a pasta do orçamento:\n{pasta}"
            if pasta is not None
            else "Preencha Nº Orçamento e V. Orç para abrir a pasta do orçamento"
        )
        for acao in self._acoes_pasta_orcamento:
            acao.setVisible(pasta is not None)
            acao.setToolTip(dica)

    def _abrir_pasta_orcamento(self) -> None:
        pasta = getattr(self, "_pasta_orcamento", None)
        if pasta is None:
            self.status_label.setText("Pasta do orçamento não encontrada.")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(pasta)))
        self.status_label.setText(f"Aberta a pasta do orçamento: {pasta}")

    def _reavaliar_pasta_orcamento(self) -> None:
        """Re-read the server after the user edits Nº Orçamento / V. Orç."""
        if self._a_preencher_form or self._selected_processo_id is None:
            return
        self._invalidar_cache_detalhe(self._selected_processo_id)
        self._pedir_detalhe_obra(self._processo_visivel_por_id(self._selected_processo_id))

    def _label_com_icone(self, texto: str, nome_icone: str) -> QWidget:
        label_widget = QWidget()
        layout = QHBoxLayout(label_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        icon_label = QLabel()
        icon_label.setPixmap(icone_ficheiro(nome_icone).pixmap(16, 16))
        text_label = QLabel(texto)

        layout.addWidget(icon_label)
        layout.addWidget(text_label)
        layout.addStretch()
        return label_widget

    def _ligar_sinais_edicao(self) -> None:
        for line_edit in (
            self.ano_input,
            self.num_enc_phc_input,
            self.versao_obra_input,
            self.versao_plano_input,
            self.ref_cliente_input,
        ):
            line_edit.textChanged.connect(self._on_campo_derivado_editado)
        for line_edit in (
            self.num_cliente_phc_input,
            self.num_orcamento_input,
            self.versao_orc_input,
            self.preco_total_input,
            self.qt_artigos_input,
            self.ref_cliente_input,
            self.obra_input,
            self.localizacao_input,
        ):
            if line_edit is self.ref_cliente_input:
                continue
            line_edit.textChanged.connect(self._on_user_edit)
        for campo_data in (self.data_inicio_input, self.data_entrega_input):
            campo_data.dateChanged.connect(self._on_user_edit)
        self.preco_total_input.editingFinished.connect(self._formatar_preco_total)
        for combo in (
            self.estado_form_combo,
            self.responsavel_form_combo,
            self.tipo_pasta_combo,
        ):
            combo.currentTextChanged.connect(self._on_user_edit)
        for text_edit in (
            self.descricao_artigos_text,
            self.materias_usados_text,
            self.descricao_producao_text,
            self.notas1_text,
            self.notas2_text,
            self.notas3_text,
        ):
            text_edit.textChanged.connect(self._on_user_edit)

    def _aplicar_tooltips_editaveis(self) -> None:
        self.ano_input.setToolTip("Ano do processo")
        self.num_enc_phc_input.setToolTip("Número da encomenda PHC")
        self.versao_obra_input.setToolTip("Modelo")
        self.versao_plano_input.setToolTip("Versão")
        self.cliente_input.setToolTip("Cliente original do processo (fixo)")
        self.cliente_simplex_input.setToolTip(
            "Nome simplex original usado nos nomes derivados (fixo)"
        )
        self.num_cliente_phc_input.setToolTip("Número do cliente original no PHC")
        self.num_orcamento_input.setToolTip("Número do orçamento de origem")
        self.versao_orc_input.setToolTip("Versão do orçamento de origem")
        self.preco_total_input.setToolTip("Preço total da obra")
        self.qt_artigos_input.setToolTip("Quantidade de artigos")
        self.estado_form_combo.setToolTip("Estado da obra em produção")
        self.responsavel_form_combo.setToolTip("Responsável pela obra")
        self.ref_cliente_input.setToolTip("Referência do cliente")
        self.obra_input.setToolTip("Nome ou descrição curta da obra")
        self.localizacao_input.setToolTip("Localização da obra")
        self.data_inicio_input.setToolTip(
            "Data de início no formato dd-mm-aaaa; use o calendário para escolher"
        )
        self.data_entrega_input.setToolTip(
            "Data de entrega no formato dd-mm-aaaa; use o calendário para escolher"
        )
        self.tipo_pasta_combo.setToolTip("Pasta de destino no servidor")
        self.descricao_artigos_text.setToolTip("Descrição dos artigos da obra")
        self.materias_usados_text.setToolTip("Matérias usadas na obra")
        self.descricao_producao_text.setToolTip("Descrição da produção")
        self.notas1_text.setToolTip("Notas adicionais da obra")
        self.notas2_text.setToolTip("Notas adicionais da obra")
        self.notas3_text.setToolTip("Notas adicionais da obra")

    def carregar_processos(self, selecionar_id: int | None = None) -> None:
        """Load production processes into the table."""
        self.status_label.clear()

        try:
            with SessionLocal() as session:
                processos = ProducaoService(session).listar_processos()
        except SQLAlchemyError:
            self.modelo.definir_processos([])
            self.status_label.setText("Nao foi possivel carregar a producao.")
            return

        self._todos = list(processos)
        self._invalidar_cache_detalhe()
        self.modelo.definir_processos(self._todos)
        self.modelo.definir_tempos(self._ler_tempos_ativos(self._todos))
        if selecionar_id is not None:
            self._selected_processo_id = selecionar_id
        self._atualizar_filtros()
        self._render()

        if not self._todos:
            self.status_label.setText("Sem processos de produção para mostrar.")

    @staticmethod
    def _e_admin() -> bool:
        return is_admin(app_session.current_user)

    def _ler_tempos_ativos(self, processos) -> dict:
        """Tempo no iMos/Excel por obra — só lido da base para o administrador."""
        if not self._e_admin():
            return {}
        from app.services.producao_tempo_atividade_service import (
            ProducaoTempoAtividadeService,
        )

        try:
            with SessionLocal() as session:
                return ProducaoTempoAtividadeService(session).tempos_por_obra(processos)
        except Exception:  # noqa: BLE001 - as colunas de tempo são acessórias
            return {}

    def _render(self, *_args) -> None:
        """Re-apply the search and filters on the proxy model."""
        selected_id = self._selected_processo_id
        previous = self.minhas_check.blockSignals(True)
        self.minhas_check.setChecked(bool(self._meu_responsavel()) and self.responsavel_combo.currentText() == self._meu_responsavel())
        self.minhas_check.blockSignals(previous)
        self._a_filtrar = True
        try:
            self.proxy.definir_filtros(
                texto=self.campo_pesquisa.texto(),
                estado=self._combo_valor(self.estado_combo),
                cliente=self._combo_valor(self.cliente_combo),
                responsavel=self._combo_valor(self.responsavel_combo),
                so_atrasadas=False,
                enc_phc=self.enc_phc_input.text(),
            )
        finally:
            self._a_filtrar = False
        self.footer_label.setText(
            f"{self.proxy.rowCount()} de {self.modelo.rowCount()}"
        )
        self._sugerir_pesquisa_proxima()
        self._atualizar_contador_obras_ano()
        self._restaurar_selecao_apos_render(selected_id)

    def _atualizar_contador_obras_ano(self) -> None:
        """Count this year's works, narrowed by the Responsável filter."""
        ano_atual = str(QDate.currentDate().year())
        responsavel = self._combo_valor(self.responsavel_combo)

        total = 0
        for processo in self._todos:
            if str(getattr(processo, "ano", "") or "").strip() != ano_atual:
                continue
            if responsavel is not None:
                valor = str(getattr(processo, "responsavel", "") or "").strip()
                if valor.lower() != responsavel.strip().lower():
                    continue
            total += 1

        if responsavel is None:
            self.obras_ano_label.setText(f"Obras {ano_atual}: {total}")
        else:
            self.obras_ano_label.setText(f"Obras {ano_atual} · {responsavel}: {total}")

    def _limpar_filtros(self, manter_vista: bool = False) -> None:
        """Clear search and reset all filters to 'Todos'."""
        widgets = [
            self.campo_pesquisa,
            self.enc_phc_input,
            self.estado_combo,
            self.cliente_combo,
            self.responsavel_combo,
            self.minhas_check,
        ]
        if not manter_vista:
            widgets.append(self.vista_combo)

        estados_sinais = [(widget, widget.blockSignals(True)) for widget in widgets]
        self.campo_pesquisa.limpar()
        self.enc_phc_input.clear()
        for combo in (self.estado_combo, self.cliente_combo, self.responsavel_combo):
            if combo.count():
                combo.setCurrentIndex(0)
        self.minhas_check.setChecked(False)
        if not manter_vista and self.vista_combo.count():
            self.vista_combo.setCurrentIndex(0)
        for widget, estado_anterior in estados_sinais:
            widget.blockSignals(estado_anterior)
        self._atualizar_filtro_clientes()
        self._render()

    def _atualizar_filtros(self) -> None:
        """Populate filter combos from the loaded list, preserving selection."""
        self._popular_combo(
            self.estado_combo,
            self._combinar_valores(list(ESTADOS_PRODUCAO), self._valores_distintos("estado")),
        )
        responsaveis = self._valores_distintos("responsavel")
        self._popular_combo(self.responsavel_combo, responsaveis)
        self._popular_responsaveis_form(responsaveis)
        self._atualizar_filtro_clientes()

    def _meu_responsavel(self):
        user = app_session.current_user
        nome = str(getattr(user, 'nome', '') or '').strip()
        username = str(getattr(user, 'username', '') or '').strip()
        candidates = [nome, username, nome.split()[0] if nome else '']
        for candidate in candidates:
            matches = [self.responsavel_combo.itemText(i) for i in range(self.responsavel_combo.count())
                       if candidate and self.responsavel_combo.itemText(i).casefold() == candidate.casefold()]
            if len(matches) == 1:
                return matches[0]
        return ''

    def _filtrar_minhas_obras(self, checked):
        name = self._meu_responsavel() if checked else 'Todos'
        if not name:
            self.minhas_check.blockSignals(True)
            self.minhas_check.setChecked(False)
            self.minhas_check.blockSignals(False)
            self.status_label.setText('Não foi encontrado um responsável correspondente ao utilizador atual.')
            return
        self.responsavel_combo.setCurrentText(name)

    def _on_responsavel_mudou(self, *_args) -> None:
        """Narrow the client list to the chosen Responsável, then re-render."""
        self._atualizar_filtro_clientes()
        self._render()

    def _atualizar_filtro_clientes(self) -> None:
        """List only the clients that have works for the chosen Responsável."""
        responsavel = self._combo_valor(self.responsavel_combo)
        if responsavel is None:
            clientes = self._valores_distintos("nome_cliente")
        else:
            alvo = responsavel.strip().lower()
            clientes = sorted(
                {
                    str(processo.nome_cliente).strip()
                    for processo in self._todos
                    if processo.nome_cliente
                    and str(processo.nome_cliente).strip()
                    and str(getattr(processo, "responsavel", "") or "").strip().lower()
                    == alvo
                },
                key=str.lower,
            )

        self._popular_combo(self.cliente_combo, clientes)

    def _popular_combo(self, combo: QComboBox, valores: list[str]) -> None:
        atual = combo.currentText() or "Todos"
        estado_anterior = combo.blockSignals(True)
        combo.clear()
        combo.addItem("Todos")
        for valor in valores:
            combo.addItem(valor)

        indice = combo.findText(atual)
        combo.setCurrentIndex(indice if indice >= 0 else 0)
        combo.blockSignals(estado_anterior)

    def _popular_responsaveis_form(self, valores: list[str]) -> None:
        atual = self.responsavel_form_combo.currentText()
        estado_anterior = self.responsavel_form_combo.blockSignals(True)
        self.responsavel_form_combo.clear()
        self.responsavel_form_combo.addItem("")
        for valor in valores:
            self.responsavel_form_combo.addItem(valor)
        self.responsavel_form_combo.setCurrentText(atual)
        self.responsavel_form_combo.blockSignals(estado_anterior)

    def _valores_distintos(self, atributo: str) -> list[str]:
        valores = {
            str(valor).strip()
            for valor in (
                getattr(processo, atributo, None) for processo in self._todos
            )
            if valor is not None and str(valor).strip()
        }
        return sorted(valores, key=str.lower)

    @staticmethod
    def _combinar_valores(primeiros: list[str], restantes: list[str]) -> list[str]:
        valores: list[str] = []
        vistos: set[str] = set()
        for valor in [*primeiros, *restantes]:
            chave = valor.strip().lower()
            if not chave or chave in vistos:
                continue
            valores.append(valor)
            vistos.add(chave)
        return valores

    @staticmethod
    def _combo_valor(combo: QComboBox) -> str | None:
        valor = combo.currentText().strip()
        if not valor or valor == "Todos":
            return None
        return valor

    def _colunas_user_id(self) -> object:
        current_user = app_session.current_user
        return getattr(current_user, "id", None) or "default"

    def _carregar_config_colunas(self) -> None:
        try:
            with SessionLocal() as session:
                visiveis, larguras = carregar_config(session, self._colunas_user_id())
        except SQLAlchemyError:
            visiveis, larguras = desserializar_config(None)

        self._colunas_visiveis = visiveis
        self._larguras_colunas = {**LARGURAS_DEFAULT_PRODUCAO, **larguras}
        self._aplicar_config_colunas()

    def _aplicar_config_colunas(self) -> None:
        visiveis = set(self._colunas_visiveis)
        self._aplicando_config_colunas = True
        try:
            admin = self._e_admin()
            for column_index, coluna in enumerate(COLUNAS_PRODUCAO):
                self.table.setColumnHidden(
                    column_index,
                    coluna.key not in visiveis or (coluna.so_admin and not admin),
                )
                largura = self._larguras_colunas.get(
                    coluna.key,
                    LARGURAS_DEFAULT_PRODUCAO.get(coluna.key, 100),
                )
                self.table.setColumnWidth(column_index, largura)
        finally:
            self._aplicando_config_colunas = False
        self._vistas: list[VistaProducao] = []

    def _abrir_menu_colunas(self, posicao) -> None:
        """Right-click menu on the table header to toggle visible columns."""
        header = self.table.horizontalHeader()
        menu = QMenu(self)
        menu.setToolTipsVisible(True)

        titulo = menu.addAction("Colunas visíveis")
        titulo.setEnabled(False)
        menu.addSeparator()

        visiveis = set(self._colunas_visiveis)
        admin = self._e_admin()
        for coluna in COLUNAS_PRODUCAO:
            if coluna.so_admin and not admin:
                continue
            acao = menu.addAction(coluna.titulo)
            acao.setCheckable(True)
            acao.setChecked(coluna.key in visiveis)
            acao.setToolTip(f"Mostrar/esconder a coluna «{coluna.titulo}»")
            acao.toggled.connect(
                lambda marcado, key=coluna.key: self._alternar_coluna(key, marcado)
            )

        menu.addSeparator()
        acao_entrada = menu.addAction("Repor ordem de entrada")
        acao_entrada.setToolTip(
            "Voltar a ordenar pelas obras mais recentes no topo (ordem de entrada)"
        )
        acao_entrada.triggered.connect(self._repor_ordem_entrada)

        acao_todas = menu.addAction("Mostrar todas")
        acao_todas.setToolTip("Mostrar todas as colunas disponíveis")
        acao_todas.triggered.connect(self._mostrar_todas_colunas)

        acao_repor = menu.addAction("Repor colunas por defeito")
        acao_repor.setToolTip("Voltar às colunas e larguras iniciais")
        acao_repor.triggered.connect(self._repor_colunas_default)

        menu.exec(header.mapToGlobal(posicao))

    def _alternar_coluna(self, key: str, marcado: bool) -> None:
        visiveis = set(self._colunas_visiveis)
        if marcado:
            visiveis.add(key)
        elif key in visiveis:
            if len(visiveis) == 1:
                self.status_label.setText("Tem de ficar pelo menos uma coluna visível.")
                return
            visiveis.discard(key)

        self._colunas_visiveis = [
            coluna.key for coluna in COLUNAS_PRODUCAO if coluna.key in visiveis
        ]
        self._aplicar_config_colunas()
        self._guardar_config_colunas()

    # ---- IA Martelo (menu dedicado com mascote) --------------------------
    def _abrir_ia_martelo(self) -> None:
        """Abre o menu do martelo animado (pesquisa + ações sobre uma obra)."""
        if self._ia_dialog is None:
            self._ia_dialog = IaMarteloDialog(
                self,
                obter_processos=lambda: self._todos,
                obter_user_id=self._colunas_user_id_int,
                on_abrir_obra=self._abrir_obra_por_id,
                on_resultado_obra=self._ia_resposta_obra,
            )
        self._ia_dialog.show()
        self._ia_dialog.raise_()
        self._ia_dialog.activateWindow()

    def _abrir_obra_por_id(self, processo_id: int) -> None:
        """Seleciona a obra na Produção (a partir de um resultado do martelo)."""
        self._selecionar_processo_id(processo_id)

    def _ia_resposta_obra(self, resultado) -> None:
        """Ação sobre uma obra: texto (copia), PDF (gera+abre) ou email (Outlook)."""
        if not resultado.texto:
            self.status_label.setText(resultado.aviso or "Não encontrei a obra.")
            return

        if resultado.obra_id is not None:
            self._selecionar_processo_id(resultado.obra_id)

        if resultado.modo in ("ocorrencias", MODO_OCORRENCIAS_TODAS):
            self._gerar_pdf_ocorrencias(resultado)
            return
        if resultado.modo == "pdf" and resultado.dossier is not None:
            self._gerar_pdf_obra(resultado.dossier, resultado.aviso)
            return
        if resultado.modo == "email" and resultado.dossier is not None:
            self._email_obra(resultado)
            return

        QApplication.clipboard().setText(resultado.texto)
        caixa = QMessageBox(self)
        caixa.setIcon(QMessageBox.Icon.Information)
        caixa.setWindowTitle("IA Martelo — obra (texto para WhatsApp)")
        caixa.setText(resultado.texto)
        if resultado.aviso:
            # O aviso das outras versões fica fora do texto copiado: no WhatsApp
            # só deve ir o resumo da obra.
            caixa.setInformativeText(resultado.aviso)
        # Selecionável, para copiar/colar no WhatsApp (já vai copiado também).
        caixa.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
            | Qt.TextInteractionFlag.TextSelectableByKeyboard
        )
        caixa.exec()
        self.status_label.setText(
            resultado.aviso
            or "Resumo da obra copiado para a área de transferência."
        )

    def _gerar_pdf_ocorrencias(self, resultado) -> None:
        """Gera e abre o PDF das ocorrências (de uma obra ou de todas)."""
        uma_obra = resultado.modo == "ocorrencias"
        dossier = resultado.dossier
        if uma_obra and dossier is not None:
            base = dossier.enc or dossier.codigo or "obra"
            pasta = self._pasta_destino_pdf(dossier)
        else:
            base = f"todas_{resultado.ano_ocorrencias}" if resultado.ano_ocorrencias else "todas"
            pasta = Path.home() / "Downloads"

        nome = re.sub(r"[^0-9A-Za-z._-]+", "_", f"ocorrencias_{base}") + ".pdf"
        gerado_em = QDate.currentDate().toString("dd-MM-yyyy")
        try:
            caminho = gerar_ocorrencias_pdf(
                resultado.ocorrencias,
                caminho=pasta / nome,
                titulo=titulo_relatorio(resultado.ocorrencias, uma_obra=uma_obra),
                subtitulo=subtitulo_relatorio(
                    resultado.ocorrencias,
                    ano=resultado.ano_ocorrencias,
                    gerado_em=gerado_em,
                ),
            )
        except (RuntimeError, OSError) as erro:
            QMessageBox.warning(self, "Relatório de ocorrências", str(erro))
            return

        QDesktopServices.openUrl(QUrl.fromLocalFile(str(caminho)))
        self.status_label.setText(f"Relatório de ocorrências gerado: {caminho}")

    def _criar_pdf_obra(self, dossier) -> Path | None:
        """Gera o PDF do ponto de situação (pasta da obra, senão Downloads)."""
        base = dossier.enc or dossier.codigo or "obra"
        nome = re.sub(r"[^0-9A-Za-z._-]+", "_", f"ponto_situacao_{base}") + ".pdf"
        destino = self._pasta_destino_pdf(dossier) / nome
        try:
            return gerar_dossier_obra_pdf(
                dossier,
                caminho=destino,
                gerado_em=QDate.currentDate().toString("dd-MM-yyyy"),
            )
        except (RuntimeError, OSError) as erro:
            QMessageBox.warning(self, "Relatório da obra", str(erro))
            return None

    def _gerar_pdf_obra(self, dossier, aviso: str = "") -> None:
        """Gera automaticamente o PDF e abre-o."""
        caminho = self._criar_pdf_obra(dossier)
        if caminho is None:
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(caminho)))
        self.status_label.setText(
            f"{aviso} Relatório PDF da obra gerado: {caminho}".strip()
            if aviso
            else f"Relatório PDF da obra gerado: {caminho}"
        )

    def _email_obra(self, resultado) -> None:
        """Prepara o email ao cliente (o utilizador valida e o Outlook envia).

        O corpo já vem composto pelo serviço (LLM guiado pelas «Instruções» do
        perfil, ou determinístico), calculado na thread de fundo.
        """
        dossier = resultado.dossier
        caminho_pdf = self._criar_pdf_obra(dossier)
        anexos = [str(caminho_pdf)] if caminho_pdf is not None else []

        try:
            with SessionLocal() as session:
                config = carregar_email_config(session)
        except SQLAlchemyError as erro:
            QMessageBox.warning(
                self, "Email", f"Não foi possível carregar a configuração de email:\n{erro}"
            )
            return

        user = app_session.current_user
        remetente_email = getattr(user, "email", None)
        remetente_nome = (
            getattr(user, "nome", None) or getattr(user, "username", None)
        )

        corpo = resultado.corpo_email or corpo_email_html(dossier)
        dialog = EmailOrcamentoDialog(
            self,
            destinatario=dossier.email_cliente or "",
            cc=str(remetente_email or ""),
            assunto=assunto_email(dossier),
            corpo=corpo,
            anexos=anexos,
            pasta_inicial=dossier.pasta or "",
            tamanho_max_mb=config.tamanho_max_mb,
        )
        dialog.setWindowTitle("Enviar Ponto de Situação por Email")
        if not dialog.exec():
            return
        if not dialog.destinatario():
            QMessageBox.warning(self, "Email", "Indique o destinatário antes de enviar.")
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
            )
        except Exception as erro:  # noqa: BLE001 - falha do Outlook reportada
            QMessageBox.critical(self, "Email", f"Falha ao enviar o email:\n{erro}")
            return

        self.status_label.setText(f"Email enviado para {dialog.destinatario()}.")

    @staticmethod
    def _pasta_destino_pdf(dossier) -> Path:
        """Pasta da obra (servidor) se acessível; senão, Downloads."""
        if dossier.pasta:
            try:
                pasta = Path(dossier.pasta)
                if pasta.is_dir():
                    return pasta
            except OSError:
                pass
        return Path.home() / "Downloads"

    # ---- motor de pesquisa ------------------------------------------------
    def _carregar_sinonimos(self) -> None:
        """Load this user's synonyms from the AI profile into the proxy."""
        try:
            with SessionLocal() as session:
                sinonimos = carregar_sinonimos(session, self._colunas_user_id_int())
        except SQLAlchemyError:
            sinonimos = {}
        self.proxy.definir_sinonimos(sinonimos)

    def _colunas_user_id_int(self) -> int | None:
        valor = getattr(app_session.current_user, "id", None)
        return int(valor) if valor else None

    def _sugerir_pesquisa_proxima(self) -> None:
        """Quando não há resultados, propor a palavra parecida que existe."""
        texto = self.campo_pesquisa.texto().strip()
        if self.proxy.rowCount() or not texto:
            # Limpar o aviso da pesquisa anterior, senão fica preso no ecrã.
            if self.status_label.text().startswith(AVISO_SEM_RESULTADOS):
                self.status_label.clear()
            return

        sugestao = pesquisa_texto.sugerir_pesquisa(texto, self.modelo.vocabulario())
        if sugestao:
            self.status_label.setText(
                f"{AVISO_SEM_RESULTADOS} «{texto}». Quis dizer «{sugestao}»?"
            )
        else:
            self.status_label.setText(f"{AVISO_SEM_RESULTADOS} «{texto}».")

    # ---- vistas guardadas -------------------------------------------------
    def _carregar_vistas(self) -> None:
        """Load this user's saved views into the combo."""
        try:
            with SessionLocal() as session:
                self._vistas = carregar_vistas(session, self._colunas_user_id())
        except SQLAlchemyError:
            self._vistas = []
        self._popular_combo_vistas()

    def _popular_combo_vistas(self, selecionar: str = "") -> None:
        estado_anterior = self.vista_combo.blockSignals(True)
        self.vista_combo.clear()
        self.vista_combo.addItem(VISTA_SEM_FILTROS)
        for vista in self._vistas:
            self.vista_combo.addItem(vista.nome)
        indice = self.vista_combo.findText(selecionar) if selecionar else 0
        self.vista_combo.setCurrentIndex(max(indice, 0))
        self.vista_combo.blockSignals(estado_anterior)

    def _vista_atual(self) -> VistaProducao | None:
        nome = self.vista_combo.currentText()
        if nome == VISTA_SEM_FILTROS:
            return None
        return next((v for v in self._vistas if v.nome == nome), None)

    def _aplicar_vista_escolhida(self, *_args) -> None:
        vista = self._vista_atual()
        if vista is None:
            self._limpar_filtros(manter_vista=True)
            return

        widgets = (
            self.campo_pesquisa,
            self.enc_phc_input,
            self.estado_combo,
            self.cliente_combo,
            self.responsavel_combo,
            self.minhas_check,
        )
        estados_sinais = [(w, w.blockSignals(True)) for w in widgets]
        self.campo_pesquisa.definir_texto(vista.texto)
        self.enc_phc_input.setText(vista.enc_phc)
        self.responsavel_combo.setCurrentText(vista.responsavel)
        self._atualizar_filtro_clientes()
        self.estado_combo.setCurrentText(vista.estado)
        self.cliente_combo.setCurrentText(vista.cliente)
        self.minhas_check.setChecked(False)
        for widget, estado_anterior in estados_sinais:
            widget.blockSignals(estado_anterior)

        self.status_label.setText(f"Vista «{vista.nome}» aplicada.")
        self._render()

    def _vista_dos_filtros_atuais(self, nome: str) -> VistaProducao:
        return VistaProducao(
            nome=nome,
            texto=self.campo_pesquisa.texto(),
            estado=self.estado_combo.currentText() or "Todos",
            cliente=self.cliente_combo.currentText() or "Todos",
            responsavel=self.responsavel_combo.currentText() or "Todos",
            so_atrasadas=False,
            enc_phc=self.enc_phc_input.text().strip(),
        )

    def _abrir_menu_vistas(self) -> None:
        menu = QMenu(self)
        menu.setToolTipsVisible(True)

        acao_guardar = menu.addAction("Guardar filtros atuais como vista…")
        acao_guardar.setToolTip("Cria uma vista nova com a combinação de filtros atual")
        acao_guardar.triggered.connect(self._guardar_vista_atual)

        vista = self._vista_atual()
        acao_eliminar = menu.addAction(
            f"Eliminar a vista «{vista.nome}»" if vista else "Eliminar vista"
        )
        acao_eliminar.setEnabled(vista is not None)
        acao_eliminar.triggered.connect(self._eliminar_vista_atual)

        menu.exec(self.vista_button.mapToGlobal(self.vista_button.rect().bottomLeft()))

    def _guardar_vista_atual(self) -> None:
        sugestao = self.vista_combo.currentText()
        if sugestao == VISTA_SEM_FILTROS:
            sugestao = ""

        nome, confirmou = QInputDialog.getText(
            self,
            "Guardar vista",
            "Nome da vista:",
            text=sugestao,
        )
        if not confirmou:
            return

        nome = nome.strip()
        if not nome:
            self.status_label.setText("A vista precisa de um nome.")
            return
        if nome == VISTA_SEM_FILTROS:
            self.status_label.setText(f"«{VISTA_SEM_FILTROS}» é um nome reservado.")
            return

        self._vistas = substituir_vista(
            self._vistas,
            self._vista_dos_filtros_atuais(nome),
        )
        if self._gravar_vistas():
            self._popular_combo_vistas(selecionar=nome)
            self.status_label.setText(f"Vista «{nome}» guardada.")

    def _eliminar_vista_atual(self) -> None:
        vista = self._vista_atual()
        if vista is None:
            return

        resposta = QMessageBox.question(
            self,
            "Eliminar vista",
            f"Eliminar a vista «{vista.nome}»?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resposta != QMessageBox.StandardButton.Yes:
            return

        self._vistas = remover_vista(self._vistas, vista.nome)
        if self._gravar_vistas():
            self._popular_combo_vistas()
            self.status_label.setText(f"Vista «{vista.nome}» eliminada.")

    def _gravar_vistas(self) -> bool:
        try:
            with SessionLocal() as session:
                guardar_vistas(session, self._colunas_user_id(), self._vistas)
        except SQLAlchemyError:
            self.status_label.setText("Não foi possível guardar as vistas.")
            return False
        return True

    def _repor_ordem_entrada(self) -> None:
        """Sort by entry order again: newest works on top."""
        self.table.sortByColumn(COLUNA_ORDEM_ENTRADA, Qt.SortOrder.DescendingOrder)
        self.status_label.setText("Ordenado por ordem de entrada (mais recentes em cima).")

    def _mostrar_todas_colunas(self) -> None:
        self._colunas_visiveis = [coluna.key for coluna in COLUNAS_PRODUCAO]
        self._aplicar_config_colunas()
        self._guardar_config_colunas()

    def _repor_colunas_default(self) -> None:
        self._colunas_visiveis = [
            coluna.key for coluna in COLUNAS_PRODUCAO if coluna.visivel_default
        ]
        self._larguras_colunas = dict(LARGURAS_DEFAULT_PRODUCAO)
        self._aplicar_config_colunas()
        self._guardar_config_colunas()

    def _on_coluna_redimensionada(
        self,
        logical_index: int,
        _old_size: int,
        new_size: int,
    ) -> None:
        if self._aplicando_config_colunas:
            return
        if logical_index < 0 or logical_index >= len(COLUNAS_PRODUCAO):
            return

        self._larguras_colunas[COLUNAS_PRODUCAO[logical_index].key] = int(new_size)
        if self._guardar_larguras_agendado:
            return

        self._guardar_larguras_agendado = True
        QTimer.singleShot(800, self._guardar_config_colunas_debounced)

    def _guardar_config_colunas_debounced(self) -> None:
        self._guardar_larguras_agendado = False
        self._guardar_config_colunas()

    def _guardar_config_colunas(self) -> None:
        for column_index, coluna in enumerate(COLUNAS_PRODUCAO):
            self._larguras_colunas[coluna.key] = self.table.columnWidth(column_index)

        try:
            with SessionLocal() as session:
                guardar_config(
                    session,
                    self._colunas_user_id(),
                    self._colunas_visiveis,
                    self._larguras_colunas,
                )
        except SQLAlchemyError:
            self.status_label.setText("Nao foi possivel guardar as colunas.")

    def _processo_na_linha_visivel(self, row: int) -> Producao | None:
        """Return the process shown on one *visible* (proxy) row."""
        if row < 0 or row >= self.proxy.rowCount():
            return None
        indice = self.proxy.index(row, 0)
        return indice.data(ProducaoTableModel.ROLE_PROCESSO)

    def _restaurar_selecao_apos_render(self, selected_id: int | None) -> None:
        if selected_id is not None and self._selecionar_processo_id(selected_id):
            if not self._dirty:
                processo = self._processo_visivel_por_id(selected_id)
                if processo is not None:
                    self._fill_form(processo)
            return

        if self._dirty:
            # A obra em edição saiu da lista com o filtro: não deixar outra
            # linha realçada, senão parecia que era essa a obra do formulário.
            self._limpar_selecao_tabela()
            return

        primeiro = self._processo_na_linha_visivel(0)
        if primeiro is not None:
            self._selecionar_processo_id(primeiro.id)
            self._fill_form(primeiro)
        else:
            self._clear_form()

    def _on_select_row(self, *_args) -> None:
        processo = self._processo_na_linha_visivel(self.table.currentIndex().row())
        if processo is None:
            return

        if self._selected_processo_id == processo.id:
            return

        if self._a_filtrar or self._a_perguntar_gravar:
            # Pesquisar/filtrar mexe na seleção da tabela sozinho: isso não é
            # o utilizador a escolher outra obra, e não se pergunta nada.
            return

        if self.tem_alteracoes_por_gravar():
            self._a_perguntar_gravar = True
            try:
                resposta = self._perguntar_gravar()
            finally:
                self._a_perguntar_gravar = False
            if resposta == "cancelar":
                self._voltar_a_obra_do_formulario()
                return
            if resposta == "gravar":
                # Gravar recarrega a lista, que abre logo a obra clicada.
                if not self._gravar_obra(selecionar_id=processo.id):
                    self._voltar_a_obra_do_formulario()
                return
        self._set_dirty(False)

        self._fill_form(processo)

    def _handle_table_double_click(self, index) -> None:
        column = index.column() if index is not None and index.isValid() else -1
        if column < 0 or column >= len(COLUNAS_PRODUCAO):
            return
        if COLUNAS_PRODUCAO[column].key != "processo":
            return

        processo = index.data(ProducaoTableModel.ROLE_PROCESSO)
        if processo is None:
            return

        self.table.selectRow(index.row())
        self._abrir_pastas_processo(processo)

    def _abrir_preparacao(self) -> None:
        """Open the preparation panel for the selected obra."""
        processo = self._processo_selecionado()
        if processo is None:
            self.status_label.setText("Selecione uma obra para preparar a produção.")
            return

        try:
            with SessionLocal() as session:
                processo_db = session.get(Producao, processo.id)
                if processo_db is None:
                    raise ValueError("Processo de produção não encontrado.")
                caminho = caminho_versao_de_processo_existente(
                    session, processo_db
                ) or caminho_versao_de_processo(session, processo_db)
        except (SQLAlchemyError, OSError, ValueError) as error:
            QMessageBox.warning(self, "Preparação de Produção", str(error))
            return

        diario_bordo.registar_acao("Abriu a Preparação de Produção")
        dialog = ProducaoPreparacaoDialog(
            codigo_processo=self._format_value(processo.codigo_processo),
            pasta_obra=str(caminho),
            nome_enc_imos=self.nome_enc_imos_ix_input.text().strip(),
            nome_plano_cut_rite=self.nome_plano_corte_input.text().strip(),
            user_id=self._colunas_user_id_int(),
            parent=self,
        )
        dialog.exec()

    def _abrir_criar_encomenda_imos(self) -> None:
        """Open the iMos order dialog for the selected obra."""
        processo = self._processo_selecionado()
        if processo is None:
            self.status_label.setText(
                "Selecione uma obra para criar a encomenda no iMos."
            )
            return

        dialog = ImosEncomendaDialog(processo_id=processo.id, parent=self)
        dialog.exec()
        if not dialog.criada:
            return
        self.status_label.setText(
            f"Encomenda criada no iMos para {processo.codigo_processo}."
        )
        encomenda = dialog.encomenda_criada
        if dialog.abrir_a_seguir and encomenda is not None:
            self._abrir_encomenda_nova_no_ix_cad(encomenda.nome, encomenda.dir_id)

    def _abrir_encomenda_nova_no_ix_cad(self, nome: str, dir_id: int) -> None:
        """Depois de «Criar Encomenda IMOS»: prepara, abre e grava a obra no iX CAD."""
        try:
            with SessionLocal() as session:
                cfg = load_imos_config(session)
                pasta_imorder = SystemSettingService(session).obter_valor(
                    KEY_PASTA_BASE_IMORDER, ""
                )
        except SQLAlchemyError as error:
            QMessageBox.warning(self, "Abrir no iX CAD", str(error))
            return

        self._abridor().abrir_obra_nova(
            nome=nome,
            dir_id=dir_id,
            cfg=cfg,
            pasta_imorder_martelo=pasta_imorder,
        )

    def _abridor(self) -> AbridorIxCad:
        """Um só abridor por página: um segundo pedido vê o que está a decorrer."""
        if self._abridor_ix_cad is None:
            self._abridor_ix_cad = AbridorIxCad(self, self.status_label.setText)
        return self._abridor_ix_cad

    def _abrir_no_ix_cad(self) -> None:
        """Funções > Abrir no iX CAD: a obra selecionada, como no Organizer."""
        processo = self._processo_selecionado()
        if processo is None:
            self.status_label.setText("Selecione uma obra para a abrir no iX CAD.")
            return

        try:
            with SessionLocal() as session:
                processo_db = session.get(Producao, processo.id)
                if processo_db is None:
                    raise ValueError("Processo de produção não encontrado.")
                dir_id = processo_db.imos_dir_id
                cfg = load_imos_config(session)
                pasta_imorder = SystemSettingService(session).obter_valor(
                    KEY_PASTA_BASE_IMORDER, ""
                )
        except (SQLAlchemyError, ValueError) as error:
            QMessageBox.warning(self, "Abrir no iX CAD", str(error))
            return

        self._abridor().abrir(
            nome=self.nome_enc_imos_ix_input.text().strip(),
            dir_id=dir_id,
            cfg=cfg,
            pasta_imorder_martelo=pasta_imorder,
        )

    def _abrir_impressao(self) -> None:
        """Open the print manager for the selected obra folder."""
        processo = self._processo_selecionado()
        if processo is None:
            self.status_label.setText("Selecione uma obra para imprimir documentos.")
            return

        try:
            with SessionLocal() as session:
                processo_db = session.get(Producao, processo.id)
                if processo_db is None:
                    raise ValueError("Processo de produção não encontrado.")
                caminho = caminho_versao_de_processo_existente(
                    session, processo_db
                ) or caminho_versao_de_processo(session, processo_db)
        except (SQLAlchemyError, OSError, ValueError) as error:
            QMessageBox.warning(self, "Imprimir Documentos", str(error))
            return

        diario_bordo.registar_acao("Abriu o Imprimir Documentos")
        dialog = ProducaoImpressaoDialog(
            codigo_processo=self._format_value(processo.codigo_processo),
            pasta_obra=str(caminho),
            nome_enc_imos=self.nome_enc_imos_ix_input.text().strip(),
            nome_plano_cut_rite=self.nome_plano_corte_input.text().strip(),
            user_id=self._colunas_user_id_int(),
            parent=self,
        )
        dialog.exec()

    def _abrir_ocorrencias(self) -> None:
        """Open the diary of the selected obra."""
        processo = self._processo_selecionado()
        if processo is None:
            self.status_label.setText("Selecione uma obra para ver as ocorrências.")
            return

        dialog = OcorrenciasObraDialog(
            producao_id=processo.id,
            codigo_processo=self._format_value(processo.codigo_processo),
            parent=self,
        )
        dialog.exec()
        self._atualizar_botao_ocorrencias(processo)

    def _atualizar_botao_ocorrencias(self, processo: Producao | None) -> None:
        """Show on the button how many diary lines this obra already has."""
        if not hasattr(self, "ocorrencias_button"):
            return

        total = 0
        if processo is not None:
            try:
                with SessionLocal() as session:
                    total = contar_ocorrencias(session, processo.id)
            except SQLAlchemyError:
                total = 0

        self.ocorrencias_button.setText(
            f"Ocorrências ({total})" if total else "Ocorrências"
        )

    def _abrir_pastas_processo(self, processo: Producao) -> None:
        try:
            with SessionLocal() as session:
                root_path, arvore = arvore_pastas_processo(
                    session,
                    ano=processo.ano,
                    num_enc_phc=processo.num_enc_phc,
                    tipo_pasta=processo.tipo_pasta,
                )
        except SQLAlchemyError:
            self.status_label.setText("Nao foi possivel carregar as pastas do processo.")
            return

        dialog = PastasProcessoDialog(
            codigo_processo=self._format_value(processo.codigo_processo),
            root_path=root_path,
            arvore=arvore,
            parent=self,
        )
        dialog.exec()

    def _abrir_pasta_versao_selecionada(self) -> None:
        processo = self._processo_selecionado()
        if processo is None:
            self.status_label.setText("Selecione um processo para abrir a pasta.")
            return

        try:
            with SessionLocal() as session:
                processo_db = session.get(Producao, processo.id)
                if processo_db is None:
                    raise ValueError("Processo de producao nao encontrado.")
                caminho = caminho_versao_de_processo_existente(session, processo_db)
        except (SQLAlchemyError, OSError, ValueError) as error:
            QMessageBox.warning(self, "Abrir pasta", str(error))
            return

        if caminho is None:
            # Antes ficava-se por aqui, com um aviso e mais nada: quem precisava
            # da pasta tinha de ir criá-la à mão no servidor, com o risco de lhe
            # dar um nome que o Martelo depois não reconhecia. Agora oferece-se
            # criá-la, com o nome certo, no sítio certo.
            self.status_label.setText("Pasta ainda não criada.")
            caminho = self._criar_pasta_da_obra_a_pedido(processo.id)
            if caminho is None:
                return

        # A pasta encontrada no servidor pode ter outro nome (pastas antigas):
        # mostrar no campo o caminho que foi mesmo aberto.
        if self.pasta_obra_input.text().strip() != str(caminho):
            self.pasta_obra_input.setText(str(caminho))
            self.pasta_obra_input.setCursorPosition(0)
            self.pasta_obra_input.setToolTip(str(caminho))

        QDesktopServices.openUrl(QUrl.fromLocalFile(str(caminho)))

    def _criar_pasta_da_obra_a_pedido(self, processo_id: int):
        """Oferecer criar a pasta desta obra; devolve o caminho, ou None.

        Chamado quando se tenta abrir uma pasta que ainda não existe. O nome e
        o sítio são calculados pelas mesmas regras do «Novo Processo», por isso
        a pasta nasce onde o Martelo a vai voltar a encontrar.
        """
        criado = self._perguntar_criar_pasta_obra(processo_id, "Abrir pasta")
        if not criado:
            return None
        self.carregar_processos(selecionar_id=processo_id)
        self.status_label.setText(f"Pasta criada: {criado}")
        return Path(criado)

    def _pasta_servidor_da_obra(self, processo: Producao) -> str:
        """Pasta gravada na obra; se faltar, grava a que já existe no servidor.

        Os botões que trabalham na pasta (Lista Material, CUT-RITE, resumo
        PDF, análise, documentação) liam só o caminho gravado, e uma obra com
        a pasta à vista no ecrã era recusada. Ver ``garantir_pasta_servidor``.
        Devolve "" quando não há pasta nenhuma.
        """
        guardada = str(getattr(processo, "pasta_servidor", "") or "").strip()
        if guardada:
            return guardada
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            with SessionLocal() as session:
                processo_db = session.get(Producao, processo.id)
                if processo_db is None:
                    return ""
                caminho = garantir_pasta_servidor(session, processo_db)
        except (SQLAlchemyError, OSError, ValueError) as error:
            diario_bordo.registar_aviso(
                "Não foi possível ligar a pasta da obra", str(error)
            )
            return ""
        finally:
            QApplication.restoreOverrideCursor()
        if caminho:
            # A obra em memória também fica a saber: os passos seguintes
            # (análise da lista, CUT-RITE) voltam a ler o caminho daqui.
            processo.pasta_servidor = caminho
            diario_bordo.registar_acao("Ligou a pasta que já existia à obra", caminho)
        return caminho

    def _lista_material_imos(self, *_sinal, modelo: str = TEMPLATE_FILENAME_COLAR) -> None:
        """Criar a Lista Material da obra (Excel), com as peças lidas da base do iMos.

        O Excel fica na pasta principal da obra. Se a base do iMos não der a lista,
        oferece-se o caminho antigo (CSV do iMos), para ninguém ficar parado.
        ``modelo`` = o ficheiro .xltm; desde 16-11-2026 o modelo COLAR.
        ``*_sinal`` apanha o ``checked`` que o ``clicked`` do botão manda.
        """
        processo = self._processo_selecionado()
        if processo is None:
            self.status_label.setText("Selecione um processo para gerar a Lista Material.")
            return

        nome_enc = self.nome_enc_imos_ix_input.text().strip()
        if not nome_enc:
            QMessageBox.warning(self, "Lista Material IMOS", "Nome Enc IMOS IX em falta.")
            return

        # Obra sem caminho gravado mas com a pasta no servidor: fica ligada já,
        # para a análise que se oferece no fim também a encontrar.
        if not self._pasta_servidor_da_obra(processo):
            QMessageBox.warning(self, "Lista Material IMOS", AVISO_PASTA_OBRA_EM_FALTA)
            return

        values = self._valores_definicoes_lista_material(nome_enc)

        try:
            with SessionLocal() as session:
                context = prepare_lista_material_imos(
                    session,
                    processo_id=processo.id,
                    nome_enc_imos=nome_enc,
                    values=values,
                    template_filename=modelo,
                )
        except ValueError as error:
            if str(error).startswith("Modelo Excel nao encontrado"):
                QMessageBox.critical(self, "Lista Material IMOS", str(error))
            else:
                QMessageBox.warning(self, "Lista Material IMOS", str(error))
            return

        substituir = False
        if context.output_path.exists():
            escolha = self._escolher_o_que_fazer_a_lista(
                processo.codigo_processo, context.output_path
            )
            if escolha == "abrir":
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(context.output_path)))
                return
            if escolha != "substituir":
                self.status_label.setText("Lista Material — nada foi alterado.")
                return
            substituir = True

        # A lista que existe só sai da frente depois de a nova estar lida e aceite.
        continuar, lista_base = self._ler_lista_base_imos(processo, nome_enc)
        if not continuar:
            return

        assistant_config = self._juntar_config_assistente(values)
        if assistant_config is None:
            return
        # Recriar o contexto para transportar a configuração escolhida para o Excel.
        with SessionLocal() as session:
            context = prepare_lista_material_imos(
                session,
                processo_id=processo.id,
                nome_enc_imos=nome_enc,
                values=values,
                template_filename=modelo,
            )

        # A lista antiga sai da frente ANTES de se escrever a nova, e só é
        # descartada quando a nova estiver mesmo feita. Se a geração falhar a
        # meio (o Excel é conduzido por fora, e isso falha), quem estava a
        # substituir ficava sem a lista antiga e sem a nova.
        guardada = None
        if substituir:
            try:
                guardada = self._por_a_lista_de_lado(context.output_path)
            except OSError as error:
                QMessageBox.critical(
                    self,
                    "Lista Material IMOS",
                    "Não foi possível pôr a lista atual de lado para a "
                    f"substituir:\n{context.output_path}\n\n"
                    "Se o ficheiro estiver aberto no Excel, feche-o e tente "
                    f"outra vez.\n\nDetalhe: {error}",
                )
                return

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        self.status_label.setText("A gerar a Lista Material (Excel)...")
        QApplication.processEvents()
        try:
            output_path = execute_lista_material_imos(context)
        except Exception as error:  # Excel COM / PowerShell
            reposta = self._repor_lista_guardada(guardada, context.output_path)
            QMessageBox.critical(
                self,
                "Lista Material IMOS",
                "Não foi possível criar o Excel 'Lista Material_IMOS'.\n\n"
                + ("A lista que existia foi reposta como estava.\n\n" if reposta else "")
                + f"Detalhe: {error}",
            )
            return
        finally:
            QApplication.restoreOverrideCursor()

        try:
            with SessionLocal() as session:
                ListaMaterialAssistantService(session).create_work_snapshot(
                    production_id=processo.id,
                    workbook_path=output_path,
                    config=assistant_config,
                )
        except SQLAlchemyError as error:
            # O ficheiro já foi criado corretamente; a falha do histórico é
            # comunicada sem esconder nem apagar o resultado.
            QMessageBox.warning(
                self,
                "Assistente Lista Material",
                "O Excel foi criado, mas não foi possível registar o snapshot "
                f"da configuração.\n\nDetalhe: {error}",
            )

        com_colar = " (modelo de sempre, sem a coluna Colar)" if modelo == TEMPLATE_FILENAME else ""
        if guardada is not None:
            self.status_label.setText(
                f"Lista Material substituída{com_colar}. A anterior ficou em «{guardada.name}»."
            )
        else:
            self.status_label.setText(f"Lista Material criada{com_colar}.")
        if lista_base is None:
            self._oferecer_fluxo_inicial_lista_material(processo, output_path)
        else:
            self._importar_lista_base_imos(processo, output_path, *lista_base)

    def _juntar_config_assistente(self, values: dict):
        """Junta aos ``values`` do Excel as preferências do assistente; devolve-as.

        Devolve None (e avisa) quando não se conseguem ler.
        """
        user_id = int(getattr(app_session.current_user, "id", 0) or 0)
        try:
            with SessionLocal() as session:
                assistant_service = ListaMaterialAssistantService(
                    session,
                    board_catalog=WoodstoreBoardCatalogProvider(
                        lambda: query_woodstore(session)
                    ),
                )
                # O assistente já não abre aqui: ao criar o Excel o Martelo
                # ainda não sabe se a obra tem portas, CNC_FRESAR ou remates,
                # e as perguntas não serviam de nada. Usam-se em silêncio as
                # preferências guardadas para o utilizador/cliente; a
                # configuração passa a ser feita onde tem efeito, na Análise.
                assistant_config = assistant_service.resolve_config(
                    user_id=user_id,
                    client=values["NOME_CLIENTE_SIMPLEX"] or values["NOME_CLIENTE"],
                    production_description=values["DESCRICAO_PRODUCAO"],
                )
        except SQLAlchemyError as error:
            QMessageBox.critical(
                self,
                "Assistente Lista Material",
                "Não foi possível carregar as preferências do assistente. "
                "Confirme que a migração 20260821_91 foi aplicada.\n\n"
                f"Detalhe: {error}",
            )
            return None

        values.update(
            {
                "ASSISTENTE_PUXADOR": assistant_config.handle,
                "ASSISTENTE_PUXADOR_EXCECOES": "; ".join(
                    f"{key}={value}"
                    for key, value in assistant_config.handle_exceptions.items()
                ),
                "ASSISTENTE_LACAGEM_FORMAL": (
                    "Ativa" if assistant_config.formal_lacquering else "Desativada"
                ),
                "ASSISTENTE_MODULOS": ", ".join(
                    name for name, enabled in assistant_config.modules.items() if enabled
                ),
                "ASSISTENTE_BOARD_AVAILABLE": assistant_config.board_catalog_available,
                "ASSISTENTE_BOARD_MESSAGE": assistant_config.board_catalog_message,
            }
        )
        return assistant_config

    def _valores_definicoes_lista_material(self, nome_enc: str) -> dict:
        """Os dados da obra que vão para a folha DEFENICOES do Excel."""
        return {
            "RESPONSAVEL": self.responsavel_form_combo.currentText().strip(),
            "REF_CLIENTE": self.ref_cliente_input.text().strip(),
            "OBRA": self.obra_input.text().strip(),
            "NOME_ENC_IMOS_IX": nome_enc,
            "NUM_CLIENTE_PHC": self.num_cliente_phc_input.text().strip(),
            "NOME_CLIENTE": self.cliente_input.text().strip(),
            "NOME_CLIENTE_SIMPLEX": self.cliente_simplex_input.text().strip(),
            "LOCALIZACAO": self.localizacao_input.text().strip(),
            "DESCRICAO_PRODUCAO": self.descricao_producao_text.toPlainText().strip(),
            "DESCRICAO_ARTIGOS": self.descricao_artigos_text.toPlainText().strip(),
            "MATERIAIS": self.materias_usados_text.toPlainText().strip(),
            "QTD": self.qt_artigos_input.text().strip(),
            "PLANO_CORTE": self.nome_plano_corte_input.text().strip(),
            "DATA_CONCLUSAO": self._texto_data(self.data_entrega_input) or "",
            "DATA_INICIO": self._texto_data(self.data_inicio_input) or "",
            "ENC_PHC": self.num_enc_phc_input.text().strip(),
        }

    # ---- Lista Material Integrada (28-11-2026) -------------------------------

    def _lista_material_integrada(self) -> None:
        """Botão «Lista Material Integrada»: a lista sem Excel (doc 39)."""
        from app.ui.dialogs.lista_material_integrada_dialog import (  # noqa: PLC0415
            ListaMaterialIntegradaDialog,
        )

        titulo = "Lista Material Integrada"
        processo = self._processo_selecionado()
        if processo is None:
            self.status_label.setText("Selecione uma obra para a Lista Material Integrada.")
            return
        nome_enc = self.nome_enc_imos_ix_input.text().strip()
        if not nome_enc:
            QMessageBox.warning(self, titulo, "Nome Enc IMOS IX em falta.")
            return
        aberta = self._listas_integradas.get(nome_enc)
        if aberta is not None:
            # Já está aberta numa janela própria: traz essa para a frente.
            aberta.showNormal() if aberta.isMinimized() else aberta.show()
            aberta.raise_()
            aberta.activateWindow()
            self.status_label.setText(f"A Lista Material Integrada de {nome_enc} já estava aberta.")
            return
        pasta_obra = self._pasta_servidor_da_obra(processo)
        if not pasta_obra:
            QMessageBox.warning(self, titulo, AVISO_PASTA_OBRA_EM_FALTA)
            return
        try:
            with SessionLocal() as session:
                cfg = base_da_encomenda(
                    load_imos_config(session), nome_enc,
                    dir_id=getattr(processo, "imos_dir_id", None),
                )
                pasta_imorder = SystemSettingService(session).obter_valor(
                    KEY_PASTA_BASE_IMORDER, ""
                )
        except Exception as error:  # base do Martelo
            QMessageBox.critical(self, titulo, f"Não foi possível ler a configuração.\n\n{error}")
            return
        from app.services import lista_material_integrada_service as lmi  # noqa: PLC0415

        cabecalho = {
            "cliente": processo.nome_cliente_simplex or processo.nome_cliente or "",
            "ref_cliente": processo.ref_cliente or "",
            "enc_phc": processo.num_enc_phc or "",
            "processo": lmi.processo_cutrite(
                processo.num_enc_phc, processo.versao_obra, processo.versao_plano,
                processo.ano,
            ),
            # Para o Custo da obra: o orçamento e o tempo medido (pela obra da Produção) e
            # o consumo de placas (pelo Nome Plano CUT-RITE).
            "producao_id": processo.id,
            "plano_cutrite": self.nome_plano_corte_input.text().strip(),
            # Arquivado = produzida e entregue: a lista revê tempos e preços para fechar.
            "estado": processo.estado or "",
        }
        # Janela independente (o Paulo, 05-12-2026): sem pai, com o seu botão na barra de
        # tarefas, para trabalhar no Martelo com a lista aberta ao lado.
        janela = ListaMaterialIntegradaDialog(
            obra=nome_enc, pasta_obra=Path(pasta_obra), cfg_imos=cfg,
            pasta_imorder=pasta_imorder or "", cabecalho=cabecalho, parent=None,
            # O envio para o Cut-Rite usa SEMPRE a obra desta lista (o Paulo, 15-12-2026): a
            # janela é independente e na Produção pode entretanto estar escolhida outra obra.
            enviar_cutrite=lambda caminho, c=self._contexto_cutrite_da_lista(
                processo, pasta_obra, nome_enc): self._enviar_cutrite(
                    fonte_excel=caminho, contexto=c),
        )
        if not janela.iniciar():
            self.status_label.setText("Lista Material Integrada: não foi aberta.")
            janela.deleteLater()
            return
        self._abrir_lista_integrada(nome_enc, janela)

    def _contexto_cutrite_da_lista(self, processo, pasta_obra, nome_enc: str) -> dict:
        """A obra de uma Lista Material Integrada, guardada quando a janela abre: é com estes
        dados (e não com a obra escolhida na Produção nesse momento) que se envia ao Cut-Rite."""
        return {
            "processo_id": processo.id,
            "pasta_servidor": str(pasta_obra),
            "nome_enc": nome_enc,
            "nome_plano": gerar_nome_plano_cut_rite(
                processo.ano, processo.num_enc_phc, processo.versao_obra, processo.versao_plano,
                nome_cliente_simplex=processo.nome_cliente_simplex,
                nome_cliente=processo.nome_cliente, ref_cliente=processo.ref_cliente,
            ) or self.nome_plano_corte_input.text().strip(),
        }

    def _abrir_lista_integrada(self, nome_enc: str, janela) -> None:
        janela.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self._listas_integradas[nome_enc] = janela
        janela.finished.connect(lambda _r, n=nome_enc: self._listas_integradas.pop(n, None))
        janela.destroyed.connect(lambda _o=None, n=nome_enc: self._listas_integradas.pop(n, None))
        janela.show()
        self.status_label.setText(f"Lista Material Integrada aberta numa janela própria: {nome_enc}. "
                                  "Pode continuar a usar o Martelo.")

    def fechar_listas_integradas(self) -> bool:
        """Ao sair do Martelo: fecha as listas abertas (cada uma pergunta se grava).
        False = o utilizador cancelou numa delas."""
        for janela in list(self._listas_integradas.values()):
            if not janela.close():
                return False
        return True

    # ---- Lista Material_IMOS: peças lidas da base do iMos --------------------

    def _ler_lista_base_imos(self, processo: Producao, nome_enc: str):
        """Lê as peças da obra na base do iMos e pergunta se se cria o Excel.

        Devolve ``(continuar, (ficheiros, linhas))``. Com ``(True, None)`` a base não
        deu a lista e o utilizador escolheu o caminho antigo (CSV do iMos).
        """
        titulo = "Lista Material IMOS"
        pasta_obra = self._pasta_servidor_da_obra(processo)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        self.status_label.setText(f"A ler a obra {nome_enc} na base do iMos...")
        QApplication.processEvents()
        problema = ""
        ficheiros = None
        linhas: list = []
        try:
            with SessionLocal() as session:
                cfg = base_da_encomenda(
                    load_imos_config(session), nome_enc,
                    dir_id=getattr(processo, "imos_dir_id", None),
                )
                pasta_imorder = SystemSettingService(session).obter_valor(
                    KEY_PASTA_BASE_IMORDER, ""
                )
            dados = lista_base_imos.ler_obra(cfg, nome_enc)
            # O contorno das peças com forma vem do XML que o iMos grava na encomenda.
            dados = lista_base_imos.juntar_formas_pxm(
                dados, Path(pasta_imorder) if pasta_imorder else None
            )
            linhas = lista_base_imos.montar_lista(dados)
            if linhas:
                ficheiros = lista_base_imos.gravar_lista_base(
                    Path(pasta_obra),
                    dados,
                    linhas,
                    csv_imos=lista_base_imos.procurar_csv_imos(nome_enc),
                )
            else:
                problema = (
                    f"A obra «{nome_enc}» não tem peças para cortar na base do iMos.\n\n"
                    "Confirme que o desenho foi gravado no iMos."
                )
        except ValueError as error:
            problema = str(error)
        except Exception as error:  # SQL do iMos, rede, pasta da obra
            problema = f"Não foi possível ler a obra na base do iMos.\n\nDetalhe: {error}"
        finally:
            QApplication.restoreOverrideCursor()

        if problema:
            self.status_label.setText("Lista Material: o iMos não deu as peças da obra.")
            antigo = QMessageBox.question(
                self,
                titulo,
                f"{problema}\n\n"
                "Quer criar o Excel na mesma, pelo método antigo (importar depois o CSV "
                "exportado pelo iMos)?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if antigo != QMessageBox.StandardButton.Yes:
                self.status_label.setText("Lista Material — nada foi alterado.")
                return False, None
            return True, None

        criar = QMessageBox.question(
            self,
            "Lista Material IMOS — passo 1 de 4",
            f"{ficheiros.resumo}\n\n"
            "Criar agora o Excel da Lista Material com estas peças?\n\n"
            f"Fica na pasta da obra:\n{pasta_obra}\n\n"
            "O Excel fica visível para responder às perguntas da macro.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if criar != QMessageBox.StandardButton.Yes:
            self.status_label.setText("Lista Material — o Excel não foi criado.")
            return False, None
        return True, (ficheiros, linhas)

    def _importar_lista_base_imos(
        self, processo: Producao, workbook_path: Path, ficheiros, linhas
    ) -> None:
        """Passos 1 e 2 da Lista Material: importar as peças do iMos e AUTOMATION."""
        titulo = "Lista Material IMOS"
        self.status_label.setText("A importar as peças do iMos para o Excel...")
        QApplication.processEvents()
        try:
            execute_import_base_imos_macro(workbook_path, ficheiros.csv)
        except Exception as error:  # Excel COM / macro VBA
            self.status_label.setText("A importação das peças do iMos não foi concluída.")
            QMessageBox.warning(
                self, titulo,
                "O Excel foi criado, mas não foi possível importar as peças.\n\n"
                f"Se o erro disser que a macro {MACRO_IMPORT_BASE_IMOS} não existe, "
                "o modelo do Excel ainda não a tem.\n\n"
                f"Detalhe: {error}",
            )
            return

        self._avisar_pecas_forma_sem_cam(titulo, linhas)
        preencher = QMessageBox.question(
            self,
            "Peças do iMos importadas — passo 2 de 4",
            "A LISTA_ORDENADA foi preenchida.\n\nPretende executar agora "
            "a transformação AUTOMATION para preencher a LISTAGEM_CUT_RITE "
            "(a mesma macro do botão AUTOMATION)?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if preencher != QMessageBox.StandardButton.Yes:
            self.status_label.setText("Peças do iMos importadas; AUTOMATION pendente.")
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(workbook_path)))
            return
        self._automation_e_passos_finais(processo, workbook_path)

    def _avisar_pecas_forma_sem_cam(self, titulo: str, linhas) -> None:
        """Peças não retangulares (ISPEC <> 0) que a CNC não vai recortar: avisar antes do AUTOMATION."""
        avisos = lista_base_imos.pecas_forma_sem_cam(linhas)
        if not avisos:
            return
        mostrar = avisos[:25]
        if len(avisos) > len(mostrar):
            mostrar.append(f"... e mais {len(avisos) - len(mostrar)} peça(s).")
        perfis = " / ".join(lista_base_imos.PERFIS_RECORTE)
        QMessageBox.warning(
            self,
            titulo,
            f"Atenção: {len(avisos)} peça(s) NÃO retangular(es) que a CNC não vai "
            "recortar.\n\n"
            "Estas peças têm uma forma especial: os lados retos corta-os a serra, os "
            "outros dá-lhes a fresa da CNC. Para isso precisam de programa CAM e, nas "
            f"arestas que não são lados retos, de um perfil de recorte ({perfis}) com a "
            "sequência «Orla depois de CNC». Sem isso eram cortadas retangulares.\n"
            "(Um lado reto mais curto do que a peça também aparece: confirme-o à vista.)"
            "\n\n"
            + "\n".join(f"- {a}" for a in mostrar)
            + "\n\nCorrija no iMos, gere o CAM e volte a fazer a lista, ou confirme "
            "estas peças antes de enviar para o Cut-Rite.",
        )
        self.status_label.setText(
            f"Aviso: {len(avisos)} peça(s) não retangular(es) que a CNC não vai recortar."
        )

    # ---- Lista Material: já existe, o que fazer? ---------------------------

    def _escolher_o_que_fazer_a_lista(self, codigo_processo: str, caminho) -> str:
        """Abrir a que existe, ou fazer uma nova por cima? Devolve a escolha.

        Antes só perguntava "pretende abrir?" — quem quisesse refazer a lista
        tinha de ir apagar o ficheiro à mão no servidor.
        """
        dialogo = QMessageBox(self)
        dialogo.setWindowTitle("Lista Material IMOS")
        dialogo.setIcon(QMessageBox.Icon.Question)
        dialogo.setText(
            f"A Lista Material da obra {codigo_processo} já existe:\n{caminho}\n\n"
            "O que pretende fazer?"
        )
        abrir_button = dialogo.addButton(
            "Abrir a lista existente", QMessageBox.ButtonRole.AcceptRole
        )
        nova_button = dialogo.addButton(
            "Criar nova (substitui a atual)", QMessageBox.ButtonRole.DestructiveRole
        )
        cancelar_button = dialogo.addButton(
            "Cancelar", QMessageBox.ButtonRole.RejectRole
        )
        dialogo.setDefaultButton(abrir_button)
        dialogo.exec()

        escolhido = dialogo.clickedButton()
        if escolhido is abrir_button:
            return "abrir"
        if escolhido is not nova_button:
            return "cancelar"

        # A lista pode levar horas de trabalho à mão por cima do que o Martelo
        # gera. Substituí-la é uma decisão, não um clique distraído.
        confirmar = QMessageBox.question(
            self,
            "Criar nova Lista Material",
            "A lista que existe vai ser substituída por uma nova, gerada de "
            "raiz a partir dos dados da obra.\n\n"
            "TUDO o que tenha sido escrito ou corrigido à mão dentro dela "
            "deixa de estar na lista de trabalho.\n\n"
            "A anterior não é apagada: fica na mesma pasta, com a data e a "
            "hora no nome, para se poder ir lá buscar o que for preciso.\n\n"
            "Continuar?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirmar != QMessageBox.StandardButton.Yes:
            return "cancelar"

        return "substituir"

    @staticmethod
    def _por_a_lista_de_lado(caminho):
        """Renomear a lista atual com data e hora; devolve o novo caminho.

        O carimbo vai ao segundo, e duas substituições dentro do mesmo segundo
        dariam o mesmo nome — no Windows, mudar o nome para um ficheiro que já
        existe rebenta. Nesse caso junta-se um número, para nunca escrever por
        cima de uma lista guardada antes.
        """
        carimbo = datetime.now().strftime("%Y%m%d_%H%M%S")
        base = f"{caminho.stem}_substituida_{carimbo}"
        destino = caminho.with_name(f"{base}{caminho.suffix}")
        repetido = 2
        while destino.exists():
            destino = caminho.with_name(f"{base}_{repetido}{caminho.suffix}")
            repetido += 1

        caminho.rename(destino)
        return destino

    @staticmethod
    def _repor_lista_guardada(guardada, caminho) -> bool:
        """Voltar a pôr a lista antiga no lugar; True quando conseguiu."""
        if guardada is None or not guardada.exists():
            return False
        try:
            if caminho.exists():
                caminho.unlink()
            guardada.rename(caminho)
        except OSError:
            return False
        return True

    def _oferecer_fluxo_inicial_lista_material(
        self,
        processo: Producao,
        workbook_path: Path,
    ) -> None:
        importar = QMessageBox.question(
            self,
            "Lista Material criada — passo 1 de 4",
            f"Ficheiro criado:\n{workbook_path}\n\n"
            "Pretende importar agora o CSV do IMOS?\n\n"
            "Será executada a macro existente Import_CSV_Imos_1. O Excel "
            "fica visível para responder às perguntas da macro.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if importar != QMessageBox.StandardButton.Yes:
            QMessageBox.information(
                self,
                "Lista Material IMOS",
                "O Excel foi criado. Pode continuar mais tarde através dos "
                "botões do livro ou de Funções > Analisar/Completar Lista Material.",
            )
            return

        self.status_label.setText("A importar o CSV IMOS através do Excel...")
        QApplication.processEvents()
        try:
            execute_import_csv_imos_macro(workbook_path)
        except Exception as error:  # Excel COM / macro VBA
            self.status_label.setText("A importação CSV IMOS não foi concluída.")
            QMessageBox.warning(
                self,
                "Importar CSV IMOS",
                f"Não foi possível concluir a importação.\n\nDetalhe: {error}",
            )
            return

        preencher = QMessageBox.question(
            self,
            "CSV IMOS importado — passo 2 de 4",
            "A LISTA_ORDENADA foi preenchida.\n\nPretende executar agora "
            "a transformação AUTOMATION para preencher a LISTAGEM_CUT_RITE?\n\n"
            "Será usada a mesma macro que está por trás do botão AUTOMATION.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if preencher != QMessageBox.StandardButton.Yes:
            self.status_label.setText("CSV IMOS importado; AUTOMATION pendente.")
            return
        self._automation_e_passos_finais(processo, workbook_path)

    def _automation_e_passos_finais(self, processo: Producao, workbook_path: Path) -> None:
        """Passo 2 (AUTOMATION) e, se correr bem, os passos 3 e 4."""
        self.status_label.setText("A preencher a LISTAGEM_CUT_RITE...")
        QApplication.processEvents()
        try:
            execute_automation_cutrite_macro(workbook_path)
        except Exception as error:  # Excel COM / macro VBA
            self.status_label.setText("A transformação AUTOMATION não foi concluída.")
            QMessageBox.warning(
                self,
                "Preencher LISTAGEM_CUT_RITE",
                f"Não foi possível concluir a transformação.\n\nDetalhe: {error}",
            )
            return

        self._passos_3_e_4_lista_material(processo, workbook_path)

    def _passos_3_e_4_lista_material(
        self,
        processo: Producao,
        workbook_path: Path,
    ) -> None:
        """Passo 3 (listas de ferragens) e passo 4 (análise) da Lista Material."""
        importar_listas = QMessageBox.question(
            self,
            "Listas de ferragens IMOS — passo 3 de 4",
            "A LISTAGEM_CUT_RITE foi preenchida. Pretende trazer agora para "
            "este Excel as listas de ferragens?\n\n"
            "Abre-se primeiro a janela «Gerar listas iMOS»: mostra se as listas "
            "da pasta da obra saíram da última gravação do desenho e gera-as no "
            "Martelo, sem abrir o iMos (2_List_Ferragens, 3_Resumo_Precos, "
            "4_Etiqueta_Palete e 5_Custo_Obra_Ferragens). Se já as gerou no "
            "iMos, basta fechar a janela. Ao fechar, a macro importa as que "
            "existirem e pede confirmação antes de substituir separadores.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if importar_listas == QMessageBox.StandardButton.Yes:
            self._gerar_listas_imos(processo, depois_importa=True)
            if self._importar_listas_ferragens(workbook_path):
                self.status_label.setText(
                    "Listas de ferragens processadas; falta o passo 4."
                )
        else:
            self.status_label.setText(
                "Importação das listas de ferragens ignorada; falta o passo 4."
            )

        if PASSO_4_ANALISE_LISTA_MATERIAL_ATIVO:
            analisar = QMessageBox.question(
                self,
                "LISTAGEM_CUT_RITE preenchida — passo 4 de 4",
                "A transformação inicial ficou concluída. Pretende abrir agora o "
                "módulo Análise da Lista Material para validar materiais e consultar custos?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
        else:
            QMessageBox.information(
                self,
                "LISTAGEM_CUT_RITE preenchida — passo 4 de 4",
                AVISO_PASSO_4_SUPRIMIDO,
            )
            analisar = QMessageBox.StandardButton.No
        if analisar == QMessageBox.StandardButton.Yes:
            self._rever_lista_material_assistente(processo, explicit=True)
        else:
            self.status_label.setText(
                "LISTAGEM_CUT_RITE preenchida; a abrir o Excel para continuar o trabalho."
            )
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(workbook_path))):
                QMessageBox.warning(
                    self,
                    "Abrir Lista Material",
                    f"Não foi possível abrir o Excel:\n{workbook_path}",
                )

    def _abrir_criar_placas(self) -> None:
        from app.ui.dialogs.criar_placas_dialog import CriarPlacasDialog  # noqa: PLC0415

        CriarPlacasDialog(parent=self).exec()

    def _abrir_exportar_documentacao(self) -> None:
        processo = self._processo_selecionado()
        if processo is None:
            self.status_label.setText("Selecione um processo para exportar documentação.")
            return
        pasta_servidor = self._pasta_servidor_da_obra(processo)
        if not pasta_servidor:
            QMessageBox.warning(self, "Exportar documentação", AVISO_PASTA_OBRA_EM_FALTA)
            return
        folder = Path(pasta_servidor)
        try:
            workbook = find_lista_material_workbook(
                folder,
                nome_enc_imos=self.nome_enc_imos_ix_input.text().strip(),
            )
        except ValueError as error:
            QMessageBox.warning(self, "Exportar documentação", str(error))
            return
        user_id = int(getattr(app_session.current_user, "id", 0) or 0)
        client = self.cliente_simplex_input.text().strip() or self.cliente_input.text().strip()
        try:
            with SessionLocal() as session:
                dialog = ListaMaterialPdfDialog(
                    session,
                    workbook_path=workbook,
                    production_id=processo.id,
                    user_id=user_id,
                    client=client,
                    obra_nome=str(getattr(processo, "codigo_processo", "") or ""),
                    parent=self,
                )
                dialog.exec()
        except SQLAlchemyError as error:
            QMessageBox.critical(
                self,
                "Exportar documentação",
                "Não foi possível carregar os presets PDF. Confirme que a "
                f"base de dados está atualizada até à migração 20260824_94.\n\n"
                f"Detalhe: {error}",
            )

    def _rever_lista_material_assistente(
        self, processo: Producao, *, explicit: bool,
    ) -> tuple[bool, int]:
        try:
            with SessionLocal() as session:
                if not permissions_for_user(session, app_session.current_user).get(PERMISSAO_ANALISE_LISTA_MATERIAL):
                    self.status_label.setText('Análise da Lista Material não atribuída a este utilizador. O envio para Cut-Rite continua disponível.')
                    return False, 0
                workbook = find_lista_material_workbook(
                    Path(self._pasta_servidor_da_obra(processo)),
                    nome_enc_imos=self.nome_enc_imos_ix_input.text().strip(),
                )
                folder = SystemSettingService(session).obter_valor('pasta_dados_cut_rite', '') or r'I:\Cutrite\V12-Data\Data'
                dialog = AnaliseListaMaterialDialog(session, workbook_path=workbook,
                    plan_name=self.nome_plano_corte_input.text().strip(), cutrite_folder=folder,
                    user=app_session.current_user,
                    materiais_usados=self.materias_usados_text.toPlainText(),
                    obra_info={
                        'processo': str(getattr(processo, 'codigo_processo', '') or ''),
                        'cliente': self.cliente_input.text().strip(),
                        'responsavel': self.responsavel_form_combo.currentText().strip(),
                        'enc_phc': self.num_enc_phc_input.text().strip(),
                        'producao_id': processo.id,
                        'estado': str(getattr(processo, 'estado', '') or ''),
                        'cliente_simplex': self.cliente_simplex_input.text().strip(),
                        'descricao_producao': self.descricao_producao_text.toPlainText().strip(),
                    },
                    parent=self)
                dialog.exec()
                return True, dialog.applied
        except Exception as error:
            QMessageBox.warning(self, 'Análise da Lista Material', str(error))
            return False, 0

    # ---- Listas de ferragens do iMos --------------------------------------

    def _abrir_gerar_listas_imos(self) -> None:
        """Funções > Gerar listas iMOS: gerar e/ou importar para a Lista Material."""
        processo = self._processo_selecionado()
        if processo is None:
            self.status_label.setText(
                "Selecione uma obra para gerar as listas de ferragens do iMos."
            )
            return
        aberta = self._gerar_listas_imos(processo)
        if aberta is None:
            return
        dialog, workbook_path = aberta
        if dialog.importou:
            self.status_label.setText("Listas de ferragens importadas para a Lista Material.")
            return
        geradas = dialog.listas_geradas
        if not geradas:
            return
        if workbook_path is None:
            self.status_label.setText(
                f"{geradas} lista(s) gerada(s) na pasta da obra. Ainda não há "
                "Lista Material para as receber: crie-a em «Lista Material_IMOS»."
            )
            return

        # Gerou e fechou sem carregar em «Importar»: pergunta-se na mesma.
        resposta = QMessageBox.question(
            self,
            "Importar listas de ferragens",
            f"{geradas} lista(s) gerada(s) na pasta da obra.\n\n"
            f"Pretende importá-las agora para a Lista Material?\n{workbook_path.name}\n\n"
            "A macro do Excel pede confirmação antes de substituir separadores. "
            "Feche primeiro a Lista Material se a tiver aberta.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if resposta != QMessageBox.StandardButton.Yes:
            self.status_label.setText(
                f"{geradas} lista(s) gerada(s) na pasta da obra. Pode importá-las "
                "mais tarde em Funções > Gerar listas iMOS ou pelo botão do Excel."
            )
            return
        if self._importar_listas_ferragens(workbook_path):
            self.status_label.setText("Listas de ferragens importadas para a Lista Material.")

    def _gerar_listas_imos(
        self, processo: Producao, *, depois_importa: bool = False
    ) -> tuple[GerarListasImosDialog, Path | None] | None:
        """Abre a janela das listas do iMos; devolve (janela, Lista Material).

        Fora do passo 3 a janela recebe a Lista Material da obra, para o botão
        «Importar para a Lista Material» — que serve também para as listas
        geradas no iMos, sem gerar nada no Martelo.
        """
        nome_enc = self.nome_enc_imos_ix_input.text().strip()
        if not nome_enc:
            QMessageBox.warning(
                self,
                "Gerar listas iMOS",
                "Nome Enc IMOS IX em falta: é por ele que o Martelo encontra a "
                "encomenda no iMos.",
            )
            return None
        pasta = self._pasta_servidor_da_obra(processo)
        if not pasta:
            QMessageBox.warning(self, "Gerar listas iMOS", AVISO_PASTA_OBRA_EM_FALTA)
            return None

        workbook_path: Path | None = None
        importar = None
        indisponivel = ""
        if not depois_importa:
            try:
                workbook_path = find_lista_material_workbook(Path(pasta), nome_enc_imos=nome_enc)
            except ValueError as erro:
                indisponivel = (
                    "Ainda não há Lista Material nesta obra para receber as listas: "
                    "crie-a em «Lista Material_IMOS»."
                    if "nenhum" in str(erro)
                    else str(erro)
                )
            else:
                livro = workbook_path

                def importar() -> bool:
                    return self._importar_listas_ferragens(livro)

        dialog = GerarListasImosDialog(
            codigo_processo=str(getattr(processo, "codigo_processo", "") or ""),
            nome_enc=nome_enc,
            pasta_obra=pasta,
            dir_id=getattr(processo, "imos_dir_id", None),
            depois_importa=depois_importa,
            importar=importar,
            importar_indisponivel=indisponivel,
            parent=self,
        )
        dialog.exec()
        if dialog.listas_geradas:
            diario_bordo.registar_acao(
                "Gerou listas de ferragens do iMos no Martelo",
                f"{nome_enc}: {dialog.listas_geradas} lista(s) em {pasta}",
            )
        if dialog.importou:
            diario_bordo.registar_acao(
                "Importou as listas de ferragens para a Lista Material",
                str(workbook_path),
            )
        return dialog, workbook_path

    def _importar_listas_ferragens(self, workbook_path: Path) -> bool:
        """A macro do Excel traz as listas da pasta da obra; depois o custo."""
        self.status_label.setText(
            "A importar as listas de ferragens para o Excel..."
        )
        QApplication.processEvents()
        try:
            execute_import_listas_ferragens_macro(workbook_path)
        except Exception as error:  # Excel COM / macro VBA
            self.status_label.setText(
                "A importação das listas de ferragens não foi concluída."
            )
            QMessageBox.warning(
                self,
                "Importar listas de ferragens IMOS",
                "Não foi possível concluir a importação das listas. "
                "Pode continuar sem usar o Assistente ou repetir mais tarde "
                "através do botão do Excel.\n\n"
                f"Detalhe: {descrever_erro(error)}",
            )
            return False
        # As listas já estão no Excel: o que falhar daqui para a frente é só o
        # custo, e diz-se assim (obra 1637, 30-09-2026: o aviso dava a entender
        # que as listas não tinham entrado).
        self._importar_custo_ferragens(workbook_path)
        return True

    def _importar_custo_ferragens(self, workbook_path: Path) -> None:
        """Traz o 5_Custo_Obra_Ferragens para a Lista Material.

        Pode haver o da pasta da obra (gerado pelo Martelo) e um do iMos em
        C:\\IMOS_Output_Batches: vale o mais recente. Se a Lista Material já
        tiver o separador e ele for diferente, pergunta antes de o substituir
        (é o caso de quem corrige o desenho e volta a gerar as listas).
        """
        nome = self.nome_enc_imos_ix_input.text().strip()
        versao = nome or workbook_path.stem.removeprefix("Lista_Material_")
        sources = hardware_sources(workbook_path, versao)
        if not sources:
            return
        source = sources[0]
        try:
            substituir = False
            if hardware_sheet_differs(workbook_path, source):
                data = datetime.fromtimestamp(source.stat().st_mtime).strftime("%d-%m-%Y %H:%M")
                resposta = QMessageBox.question(
                    self,
                    "Custos de ferragens IMOS",
                    "O separador 5_Custo_Obra_Ferragens da Lista Material é "
                    f"diferente da lista mais recente ({source.name}, de {data}).\n\n"
                    "Substituir o separador pela lista mais recente? Antes de "
                    "mudar, o Martelo guarda uma cópia do Excel.",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.Yes,
                )
                if resposta != QMessageBox.StandardButton.Yes:
                    return
                substituir = True
            import_hardware_cost(workbook_path, source, substituir=substituir)
        except Exception as error:  # também os erros do Excel por COM
            self.status_label.setText(
                "Listas de ferragens importadas; o custo das ferragens ficou por importar."
            )
            QMessageBox.warning(
                self,
                "Custos de ferragens IMOS",
                "As listas de ferragens entraram no Excel. Só o custo das ferragens "
                "(separador 5_Custo_Obra_Ferragens) não foi importado; o ficheiro "
                f"{source.name} continua na pasta.\n\n"
                "Pode importá-lo mais tarde em Análise da Lista Material, separador "
                "«Custo de produção (parcial)», botão «Importar custo de ferragens…».\n\n"
                f"Detalhe: {descrever_erro(error)}",
            )

    def _analisar_lista_material(self) -> None:
        processo = self._processo_selecionado()
        if processo is None:
            self.status_label.setText(
                "Selecione um processo para analisar a Lista Material."
            )
            return
        if not self._pasta_servidor_da_obra(processo):
            QMessageBox.warning(
                self,
                "Analisar/Completar Lista Material",
                AVISO_PASTA_OBRA_EM_FALTA,
            )
            return
        completed, applied = self._rever_lista_material_assistente(
            processo, explicit=True
        )
        if not completed:
            return
        if applied:
            self.status_label.setText(
                f"Lista Material analisada: {applied} alterações aplicadas."
            )
        else:
            self.status_label.setText(
                "Análise da Lista Material fechada. O envio para Cut-Rite continua disponível."
            )

    def _enviar_cutrite(self, fonte_excel: Path | None = None,
                        contexto: dict | None = None) -> bool:
        """Enviar CUT-RITE. ``fonte_excel``: o Excel da Lista Material Integrada (senão, o
        Lista_Material_* da pasta da obra). ``contexto``: a obra da Lista Material Integrada
        que pediu o envio (processo, pasta, Nome Enc e Nome Plano); sem ele, vale a obra
        escolhida na Produção. Devolve False quando o envio nem chega a começar."""
        if isinstance(fonte_excel, bool):  # vindo do sinal triggered(bool)
            fonte_excel = None
        if self._cutrite_thread is not None:
            QMessageBox.information(
                self, "Enviar CUT-RITE",
                "Já está um envio para o CUT-RITE a decorrer. Espere que acabe e tente de novo.")
            return False
        if contexto is not None:
            processo_id = contexto["processo_id"]
            nome_plano = str(contexto.get("nome_plano") or "").strip()
            nome_enc = str(contexto.get("nome_enc") or "").strip()
            pasta_servidor = str(contexto.get("pasta_servidor") or "")
        else:
            processo = self._processo_selecionado()
            if processo is None:
                self.status_label.setText("Selecione um processo para enviar ao CUT-RITE.")
                return False
            processo_id = processo.id
            nome_plano = self.nome_plano_corte_input.text().strip()
            nome_enc = self.nome_enc_imos_ix_input.text().strip()
            pasta_servidor = self._pasta_servidor_da_obra(processo)
        if not nome_plano:
            QMessageBox.warning(self, "Enviar CUT-RITE", "Nome Plano CUT-RITE em falta.")
            return False

        if not pasta_servidor:
            QMessageBox.warning(self, "Enviar CUT-RITE", AVISO_PASTA_OBRA_EM_FALTA)
            return False

        if fonte_excel is None and not self._verificar_antes_do_cutrite(pasta_servidor, nome_enc):
            return False

        diario_bordo.registar_acao("Enviar CUT-RITE", f"{nome_plano} ({nome_enc})")
        self._cutrite_dialog = CutRiteProgressDialog(self)
        self._cutrite_dialog.add_step("A iniciar o envio para o CUT-RITE.")
        self._cutrite_dialog.show()
        self.cutrite_button.setEnabled(False)

        # A lista (Lista Material Integrada) que pediu este envio: é avisada se ele falhar.
        self._cutrite_lista = nome_enc if contexto is not None else None
        self._cutrite_thread = QThread(self)
        self._cutrite_worker = _CutRiteWorker(
            processo_id=processo_id,
            pasta_servidor=pasta_servidor,
            nome_plano=nome_plano,
            nome_enc_imos=nome_enc,
            fonte_excel=fonte_excel,
        )
        self._cutrite_worker.moveToThread(self._cutrite_thread)
        self._cutrite_thread.started.connect(self._cutrite_worker.run)
        self._cutrite_worker.progresso.connect(self._cutrite_dialog.add_step)
        self._cutrite_worker.falhou.connect(self._cutrite_falhou)
        self._cutrite_worker.concluido.connect(self._cutrite_concluido)
        self._cutrite_worker.falhou.connect(self._cutrite_thread.quit)
        self._cutrite_worker.concluido.connect(self._cutrite_thread.quit)
        self._cutrite_thread.finished.connect(self._cutrite_worker.deleteLater)
        self._cutrite_thread.finished.connect(self._cutrite_thread.deleteLater)
        self._cutrite_thread.finished.connect(self._finalizar_cutrite)
        self._cutrite_thread.start()
        return True

    def _verificar_antes_do_cutrite(self, pasta_servidor: str, nome_enc: str) -> bool:
        """Avisar do que o Cut-Rite não vai cortar ou vai receber estragado.

        Nunca bloqueia: o utilizador decide. Devolve True para continuar.
        """
        try:
            workbook = find_lista_material_workbook(
                Path(pasta_servidor), nome_enc_imos=nome_enc
            )
        except ValueError:
            # O próprio envio explica o que falta; não repetir aqui.
            return True

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        self.status_label.setText("A verificar a Lista Material antes do CUT-RITE…")
        QApplication.processEvents()
        try:
            try:
                linhas = verificacao_cutrite.ler_linhas(workbook)
            except Exception:
                # Ficheiro bloqueado ou fora do formato: o envio tem o seu
                # próprio caminho (a macro do livro) e mensagens de erro.
                return True
            codigos, aviso = None, ""
            decididos = {
                material: decisoes_materiais.descricao(decisao)
                for material, decisao in decisoes_materiais.ler(workbook).items()
            }
            try:
                with SessionLocal() as session:
                    codigos = {
                        str(r.get("Codigo") or "").strip()
                        for r in query_woodstore(session)
                    }
            except Exception as error:
                aviso = (
                    "Não foi possível ler o Woodstore; os materiais não foram "
                    f"verificados. ({error})"
                )
            resultado = verificacao_cutrite.verificar(
                linhas, codigos, woodstore_aviso=aviso, decisoes=decididos
            )
        finally:
            QApplication.restoreOverrideCursor()

        if resultado.tudo_certo:
            self.status_label.setText(
                verificacao_cutrite.resumo_decididos(resultado)
                or "Verificação feita: todos os materiais existem no Woodstore."
            )
            return True
        if (
            not resultado.materiais_em_falta
            and not resultado.colunas_com_erro
            and not resultado.colar_problemas
        ):
            self.status_label.setText(resultado.woodstore_aviso)
            return True

        while True:
            dialogo = QMessageBox(self)
            dialogo.setWindowTitle("Enviar CUT-RITE — verificação")
            dialogo.setIcon(QMessageBox.Icon.Warning)
            dialogo.setText(verificacao_cutrite.texto_do_aviso(resultado))
            reparar_button = None
            if resultado.colunas_com_erro:
                reparar_button = dialogo.addButton(
                    "Reparar e enviar", QMessageBox.ButtonRole.AcceptRole
                )
                reparar_button.setToolTip(
                    "Abrir a Lista Material com as macros, recalcular e gravar; "
                    "depois continuar o envio."
                )
            enviar_button = dialogo.addButton(
                "Enviar assim", QMessageBox.ButtonRole.DestructiveRole
            )
            enviar_button.setToolTip(
                "Enviar a lista como está. As peças sem material no Woodstore "
                "não são cortadas neste plano."
            )
            cancelar_button = dialogo.addButton(
                "Cancelar", QMessageBox.ButtonRole.RejectRole
            )
            cancelar_button.setToolTip("Não enviar; corrigir primeiro a Lista Material.")
            dialogo.setDefaultButton(reparar_button or cancelar_button)
            dialogo.exec()
            escolhido = dialogo.clickedButton()
            if escolhido is enviar_button:
                return True
            if escolhido is not reparar_button or reparar_button is None:
                self.status_label.setText("Envio para o CUT-RITE cancelado.")
                return False

            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            self.status_label.setText("A recalcular a Lista Material com as macros…")
            QApplication.processEvents()
            try:
                reparar_formulas_lista_material(workbook)
                linhas = verificacao_cutrite.ler_linhas(workbook)
            except Exception as error:
                QApplication.restoreOverrideCursor()
                QMessageBox.warning(
                    self,
                    "Enviar CUT-RITE",
                    f"Não foi possível reparar a Lista Material.\n\nDetalhe: {error}",
                )
                return False
            QApplication.restoreOverrideCursor()
            resultado = verificacao_cutrite.verificar(
                linhas, codigos, woodstore_aviso=aviso, decisoes=decididos
            )
            if not resultado.colunas_com_erro:
                self.status_label.setText("Lista Material recalculada e gravada.")
                if not resultado.materiais_em_falta:
                    return True
                # Já reparada; falta só decidir sobre os materiais.
                continue
            QMessageBox.warning(
                self,
                "Enviar CUT-RITE",
                "Depois de recalcular, estas colunas continuam com erro. "
                "Abra a Lista Material no Excel, confirme que as macros estão "
                "ativas e veja a fórmula dessas colunas.",
            )
            # Reparar outra vez não adianta: só resta enviar assim ou cancelar.
            return self._confirmar_envio_com_erros(resultado)

    def _confirmar_envio_com_erros(self, resultado) -> bool:
        resposta = QMessageBox.question(
            self,
            "Enviar CUT-RITE — verificação",
            verificacao_cutrite.texto_do_aviso(resultado, pode_reparar=False)
            + "\n\nEnviar mesmo assim?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resposta == QMessageBox.StandardButton.Yes:
            return True
        self.status_label.setText("Envio para o CUT-RITE cancelado.")
        return False

    def _cutrite_concluido(self, destino: str) -> None:
        if self._cutrite_dialog is not None:
            self._cutrite_dialog.finish(success=True)
        self.status_label.setText("Plano CUT-RITE criado.")
        mensagem = "Plano CUT-RITE criado e gravado."
        if destino:
            mensagem += f"\n\nFicheiros em:\n{destino}"
        QMessageBox.information(self, "Enviar CUT-RITE", mensagem)

    def _cutrite_falhou(self, erro: str) -> None:
        lista = self._listas_integradas.get(getattr(self, "_cutrite_lista", None))
        if lista is not None:      # a lista não pode ficar dada como enviada
            lista.envio_cutrite_falhou()
        if self._cutrite_dialog is not None:
            self._cutrite_dialog.add_step(f"ERRO: {erro}")
            self._cutrite_dialog.finish(success=False)
        self.status_label.setText("Falha ao enviar para o CUT-RITE.")
        QMessageBox.critical(
            self,
            "Enviar CUT-RITE",
            f"Não foi possível concluir o envio para o CUT-RITE.\n\n{erro}",
        )

    def _finalizar_cutrite(self) -> None:
        self.cutrite_button.setEnabled(True)
        self._cutrite_thread = None
        self._cutrite_worker = None

    def _exportar_resumo_pdf(self) -> None:
        processo = self._processo_selecionado()
        if processo is None:
            self.status_label.setText("Selecione um processo para exportar o resumo.")
            return

        nome_plano = self.nome_plano_corte_input.text().strip()
        if not nome_plano:
            QMessageBox.warning(self, "Exportar PDF CUT-RITE", "Nome Plano CUT-RITE em falta.")
            return

        pasta_servidor = self._pasta_servidor_da_obra(processo)
        if not pasta_servidor:
            QMessageBox.warning(self, "Exportar PDF CUT-RITE", AVISO_PASTA_OBRA_EM_FALTA)
            return

        diario_bordo.registar_acao("Exportar PDF CUT-RITE", nome_plano)
        self._cutrite_dialog = CutRiteProgressDialog(self)
        self._cutrite_dialog.setWindowTitle("Exportar PDF CUT-RITE")
        self._cutrite_dialog.add_step("A iniciar a exportacao do resumo em PDF.")
        self._cutrite_dialog.show()
        self.cutrite_button.setEnabled(False)

        self._cutrite_thread = QThread(self)
        self._cutrite_worker = _CutRitePdfWorker(
            processo_id=processo.id,
            pasta_servidor=pasta_servidor,
            nome_plano=nome_plano,
        )
        self._cutrite_worker.moveToThread(self._cutrite_thread)
        self._cutrite_thread.started.connect(self._cutrite_worker.run)
        self._cutrite_worker.progresso.connect(self._cutrite_dialog.add_step)
        self._cutrite_worker.falhou.connect(self._resumo_pdf_falhou)
        self._cutrite_worker.concluido.connect(self._resumo_pdf_concluido)
        self._cutrite_worker.falhou.connect(self._cutrite_thread.quit)
        self._cutrite_worker.concluido.connect(self._cutrite_thread.quit)
        self._cutrite_thread.finished.connect(self._cutrite_worker.deleteLater)
        self._cutrite_thread.finished.connect(self._cutrite_thread.deleteLater)
        self._cutrite_thread.finished.connect(self._finalizar_resumo_pdf)
        self._cutrite_thread.start()

    def _resumo_pdf_concluido(self, caminho: str) -> None:
        if self._cutrite_dialog is not None:
            self._cutrite_dialog.finish(success=True)
        self.status_label.setText("Resumo PDF exportado.")
        mensagem = "Resumo do plano exportado para PDF."
        if caminho:
            mensagem += f"\n\nFicheiro:\n{caminho}"
        QMessageBox.information(self, "Exportar PDF CUT-RITE", mensagem)

    def _resumo_pdf_falhou(self, erro: str) -> None:
        if self._cutrite_dialog is not None:
            self._cutrite_dialog.add_step(f"ERRO: {erro}")
            self._cutrite_dialog.finish(success=False)
        self.status_label.setText("Falha ao exportar o resumo PDF.")
        QMessageBox.critical(
            self,
            "Exportar PDF CUT-RITE",
            f"Nao foi possivel exportar o resumo em PDF.\n\n{erro}",
        )

    def _finalizar_resumo_pdf(self) -> None:
        self.cutrite_button.setEnabled(True)
        self._cutrite_thread = None
        self._cutrite_worker = None

    def _eliminar_processo(self) -> None:
        processo = self._processo_selecionado()
        if processo is None:
            self.status_label.setText("Selecione um processo para eliminar.")
            return

        if not self._resolver_alteracoes_pendentes():
            return

        escolha = self._escolher_modo_eliminacao(processo)
        if escolha is None:
            return
        apagar_registo, apagar_pasta = escolha

        caminho_texto = ""
        if apagar_pasta:
            try:
                with SessionLocal() as session:
                    processo_db = session.get(Producao, processo.id)
                    if processo_db is None:
                        raise ValueError("Processo de producao nao encontrado.")
                    caminho = caminho_versao_de_processo(session, processo_db)
                    caminho_texto = str(caminho)
                    preview = preview_conteudo_pasta(caminho)
            except (SQLAlchemyError, OSError, ValueError) as error:
                QMessageBox.warning(self, "Eliminar obra", str(error))
                return

            aviso_extra = ""
            if not apagar_registo:
                aviso_extra = (
                    "\n\nNota: o registo fica a apontar para uma pasta inexistente."
                )
            resposta = QMessageBox.question(
                self,
                "Confirmar eliminação da pasta",
                (
                    "A pasta abaixo será removida de forma permanente.\n\n"
                    f"{caminho_texto}\n\n"
                    "Conteúdo encontrado:\n"
                    f"{preview}"
                    f"{aviso_extra}"
                ),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if resposta != QMessageBox.StandardButton.Yes:
                return

        ocorrencias = 0
        if apagar_registo:
            try:
                with SessionLocal() as session:
                    ocorrencias = contar_ocorrencias(session, processo.id)
            except SQLAlchemyError as error:
                QMessageBox.warning(self, "Eliminar obra", str(error))
                return

        resposta = QMessageBox.question(
            self,
            "Confirmação final",
            self._mensagem_confirmacao_eliminacao(
                processo,
                apagar_registo=apagar_registo,
                apagar_pasta=apagar_pasta,
                caminho_pasta=caminho_texto,
                ocorrencias=ocorrencias,
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resposta != QMessageBox.StandardButton.Yes:
            return

        try:
            with SessionLocal() as session:
                eliminar_processo_completo(
                    session,
                    processo_id=processo.id,
                    apagar_registo=apagar_registo,
                    apagar_pasta=apagar_pasta,
                )
        except PastaNaoApagadaError as error:
            # O registo já saiu da base; só a pasta ficou.
            QMessageBox.warning(self, "Eliminar obra", str(error))
            self.carregar_processos(selecionar_id=None)
            self.status_label.setText("Registo eliminado. A pasta NÃO foi apagada.")
            return
        except (PermissionError, OSError, ValueError) as error:
            if apagar_pasta:
                QMessageBox.warning(
                    self,
                    "Eliminar obra",
                    f"Pasta não apagada; registo mantido.\n\n{error}",
                )
            else:
                QMessageBox.warning(self, "Eliminar obra", str(error))
            return
        except SQLAlchemyError as error:
            QMessageBox.warning(
                self,
                "Eliminar obra",
                f"Não foi possível eliminar o registo na BD.\n\n{error}",
            )
            return

        selecionar_id = None if apagar_registo else processo.id
        self.carregar_processos(selecionar_id=selecionar_id)
        self.status_label.setText(
            self._mensagem_sucesso_eliminacao(
                apagar_registo=apagar_registo,
                apagar_pasta=apagar_pasta,
            )
        )

    def _escolher_modo_eliminacao(
        self,
        processo: Producao,
    ) -> tuple[bool, bool] | None:
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("Eliminar obra")
        box.setText(
            f"Escolha o que eliminar para {self._format_value(processo.codigo_processo)}."
        )
        box.setInformativeText("Esta ação pode remover dados de forma permanente.")
        only_db_button = box.addButton(
            "Só registo (BD)",
            QMessageBox.ButtonRole.DestructiveRole,
        )
        only_folder_button = box.addButton(
            "Só pasta (servidor)",
            QMessageBox.ButtonRole.DestructiveRole,
        )
        both_button = box.addButton(
            "Pasta + registo",
            QMessageBox.ButtonRole.DestructiveRole,
        )
        cancel_button = box.addButton(
            "Cancelar",
            QMessageBox.ButtonRole.RejectRole,
        )
        box.setDefaultButton(cancel_button)
        box.setEscapeButton(cancel_button)
        box.exec()

        clicked = box.clickedButton()
        if clicked == only_db_button:
            return True, False
        if clicked == only_folder_button:
            return False, True
        if clicked == both_button:
            return True, True
        return None

    def _mensagem_confirmacao_eliminacao(
        self,
        processo: Producao,
        *,
        apagar_registo: bool,
        apagar_pasta: bool,
        caminho_pasta: str,
        ocorrencias: int = 0,
    ) -> str:
        codigo = self._format_value(processo.codigo_processo)
        # As ocorrências (tickets) vão com o registo: dizer quantas se perdem.
        aviso_tickets = ""
        if apagar_registo and ocorrencias > 0:
            aviso_tickets = (
                f"\n\nATENÇÃO: esta obra tem {ocorrencias} ocorrência(s) (tickets) "
                "registada(s). São apagadas com o registo e não se recuperam."
            )
        if apagar_registo and apagar_pasta:
            return (
                f"Eliminar permanentemente a pasta e o registo da obra {codigo}?\n\n"
                f"Pasta:\n{caminho_pasta}"
                f"{aviso_tickets}"
            )
        if apagar_pasta:
            return (
                f"Eliminar permanentemente só a pasta da obra {codigo}?\n\n"
                f"Pasta:\n{caminho_pasta}\n\n"
                "O registo na BD será mantido."
            )
        return (
            f"Eliminar só o registo na BD da obra {codigo}?\n\n"
            "A pasta no servidor será mantida."
            f"{aviso_tickets}"
        )

    @staticmethod
    def _mensagem_sucesso_eliminacao(
        *,
        apagar_registo: bool,
        apagar_pasta: bool,
    ) -> str:
        if apagar_registo and apagar_pasta:
            return "Pasta e registo eliminados."
        if apagar_pasta:
            return "Pasta eliminada. O registo foi mantido."
        return "Registo eliminado. A pasta foi mantida."

    def _nova_versao(self) -> None:
        processo = self._processo_selecionado()
        if processo is None:
            self.status_label.setText("Selecione um processo para criar nova versão.")
            return

        if not self._resolver_alteracoes_pendentes():
            return

        self._executar_nova_versao(processo_id=processo.id)

    def _executar_nova_versao(self, *, processo_id: int) -> None:
        try:
            with SessionLocal() as session:
                preparado = preparar_nova_versao(session, processo_id=processo_id)
        except ValueError as error:
            QMessageBox.warning(self, "Novo Modelo/Versão", str(error))
            return
        except SQLAlchemyError:
            self.status_label.setText("Não foi possível preparar a nova versão.")
            return

        aviso_pastas = preparado.get("aviso_pastas")
        if aviso_pastas:
            # Sem ler as pastas, o diálogo dizia "sem pastas existentes" e só
            # no fim, ao criar, é que aparecia o erro do Windows.
            QMessageBox.warning(self, "Novo Modelo/Versão", aviso_pastas)
            self.status_label.setText(
                "Sem acesso às pastas do servidor — o Modelo/Versão não foi criado."
            )
            return

        sug_cutrite = preparado["sug_cutrite"]
        sug_obra = preparado["sug_obra"]
        dialog = NovaVersaoProcessoDialog(
            versao_obra_sug_cutrite=sug_cutrite[0],
            versao_plano_sug_cutrite=sug_cutrite[1],
            versao_obra_sug_obra=sug_obra[0],
            versao_plano_sug_obra=sug_obra[1],
            existing_keys=preparado.get("blocked_keys", preparado["existing_keys"]),
            streamlit_keys=preparado.get("streamlit_keys", set()),
            folder_keys=preparado.get("folder_keys", set()),
            folder_root=preparado["folder_root"],
            folder_tree=preparado["folder_tree"],
            parent=self,
        )
        if not dialog.exec():
            return

        versao_obra, versao_plano = dialog.values()
        current_user_id = (
            app_session.current_user.id
            if app_session.current_user is not None
            else None
        )

        try:
            with SessionLocal() as session:
                novo = criar_nova_versao(
                    session,
                    processo_id=processo_id,
                    versao_obra=versao_obra,
                    versao_plano=versao_plano,
                    criar_pasta=True,
                    current_user_id=current_user_id,
                )
                novo_id = novo.id
                codigo = novo.codigo_processo
                pasta_ja_existia = bool(getattr(novo, "pasta_ja_existia", False))
                ja_no_streamlit = bool(getattr(novo, "ja_no_streamlit", False))
        except ValueError as error:
            QMessageBox.warning(self, "Novo Modelo/Versão", str(error))
            return
        except OSError as error:
            QMessageBox.warning(self, "Novo Modelo/Versão", str(error))
            return
        except SQLAlchemyError:
            self.status_label.setText("Não foi possível criar a nova versão.")
            return

        self.carregar_processos(selecionar_id=novo_id)
        if pasta_ja_existia:
            pasta_txt = "a pasta já existia no servidor e foi usada tal como está"
        else:
            pasta_txt = "pasta criada no servidor"
        origem_txt = " Já existia no Streamlit: ficou ligada à mesma obra." if ja_no_streamlit else ""
        self.status_label.setText(f"Versão {codigo} criada ({pasta_txt}).{origem_txt}")

    def _processo_selecionado(self) -> Producao | None:
        """A obra que está no formulário (sem nenhuma, a da linha atual).

        Durante a mudança de linha a tabela já aponta para a obra clicada,
        mas a que se grava é a que está no formulário.
        """
        if self._selected_processo_id is not None:
            processo = self._processo_visivel_por_id(self._selected_processo_id)
            if processo is None:
                processo = next(
                    (p for p in self._todos if p.id == self._selected_processo_id),
                    None,
                )
            if processo is not None:
                return processo
        return self._processo_na_linha_visivel(self.table.currentIndex().row())

    def _fill_form(self, proc: Producao) -> None:
        """Fill detail widgets from one production process without marking dirty."""
        self._a_preencher_form = True
        estados = self._bloquear_sinais_form()
        try:
            self._cliente_id = proc.cliente_id
            self.ano_input.setText(self._format_value(proc.ano))
            self.num_enc_phc_input.setText(self._format_value(proc.num_enc_phc))
            self.versao_obra_input.setText(self._format_value(proc.versao_obra))
            self.versao_plano_input.setText(self._format_value(proc.versao_plano))
            self.cliente_input.setText(self._format_value(proc.nome_cliente))
            self.cliente_simplex_input.setText(
                self._format_value(proc.nome_cliente_simplex)
            )
            self.num_cliente_phc_input.setText(self._format_value(proc.num_cliente_phc))
            self.num_orcamento_input.setText(self._format_value(proc.num_orcamento))
            self.versao_orc_input.setText(self._format_value(proc.versao_orc))
            self.preco_total_input.setText(format_numero_pt(proc.preco_total))
            self.qt_artigos_input.setText(self._format_value(proc.qt_artigos))

            self._set_combo_text(self.estado_form_combo, proc.estado)
            self._set_combo_text(self.responsavel_form_combo, proc.responsavel)
            self.ref_cliente_input.setText(self._format_value(proc.ref_cliente))
            self.obra_input.setText(self._format_value(proc.obra))
            self.localizacao_input.setText(self._format_value(proc.localizacao))
            self._definir_data(self.data_inicio_input, proc.data_inicio)
            self._definir_data(self.data_entrega_input, proc.data_entrega)
            self._set_combo_text(self.tipo_pasta_combo, proc.tipo_pasta)
            self.descricao_artigos_text.setPlainText(
                self._format_value(proc.descricao_artigos)
            )
            self.materias_usados_text.setPlainText(
                self._format_value(proc.materias_usados)
            )
            self.descricao_producao_text.setPlainText(
                self._format_value(proc.descricao_producao)
            )
            self.notas1_text.setPlainText(self._format_value(proc.notas1))
            self.notas2_text.setPlainText(self._format_value(proc.notas2))
            self.notas3_text.setPlainText(self._format_value(proc.notas3))
            self._selected_processo_id = proc.id
            # Diário: a partir daqui, as linhas ficam com a obra em que se mexeu.
            diario_bordo.definir_obra(proc.codigo_processo)
            self._atualizar_campos_derivados()
            self._pedir_detalhe_obra(proc)
            self._atualizar_botao_ocorrencias(proc)
        finally:
            self._restaurar_sinais_form(estados)
            self._a_preencher_form = False
        self._form_original = self._estado_form()
        self._set_dirty(False)
        self._mostrar_onde_encontrou(proc)

    def _mostrar_onde_encontrou(self, proc: Producao) -> None:
        """Dizer na linha de estado em que campos a pesquisa apanhou a obra."""
        termos = self.proxy.termos() if self.campo_pesquisa.texto().strip() else []
        campos = campos_encontrados(proc, termos)
        if not campos:
            if self.status_label.text().startswith(AVISO_ENCONTRADO_EM):
                self.status_label.clear()
            return

        self.status_label.setText(
            f"{AVISO_ENCONTRADO_EM} "
            + ", ".join(ROTULOS_CAMPOS_PESQUISA[campo] for campo in campos)
            + "."
        )

    def _clear_form(self) -> None:
        estados = self._bloquear_sinais_form()
        try:
            for line in self._readonly_widgets:
                line.clear()
            for widget in self._editable_widgets:
                if isinstance(widget, QLineEdit):
                    widget.clear()
                elif isinstance(widget, QTextEdit):
                    widget.clear()
                elif isinstance(widget, QDateEdit):
                    widget.setDate(DATA_VAZIA)
                elif isinstance(widget, QComboBox):
                    widget.setCurrentIndex(-1)
            self._cliente_id = None
            self._imagem_path = None
            self._selected_processo_id = None
            self._mostrar_detalhe_vazio()
            self._atualizar_botao_ocorrencias(None)
        finally:
            self._restaurar_sinais_form(estados)
        self._form_original = self._estado_form()
        self._set_dirty(False)

    def _collect_form(self) -> dict:
        """Collect editable fields from the detail form."""
        return {
            "codigo_processo": self.processo_input.text().strip(),
            "ano": self.ano_input.text().strip(),
            "num_enc_phc": self.num_enc_phc_input.text().strip(),
            "versao_obra": self.versao_obra_input.text().strip(),
            "versao_plano": self.versao_plano_input.text().strip(),
            "cliente_id": self._cliente_id,
            "nome_cliente": self._none_if_empty(self.cliente_input.text()),
            "nome_cliente_simplex": self._none_if_empty(
                self.cliente_simplex_input.text()
            ),
            "num_cliente_phc": self._none_if_empty(self.num_cliente_phc_input.text()),
            "num_orcamento": self._none_if_empty(self.num_orcamento_input.text()),
            "versao_orc": self._none_if_empty(self.versao_orc_input.text()),
            "preco_total": self._decimal_or_none(self.preco_total_input.text()),
            "qt_artigos": self._int_or_none(self.qt_artigos_input.text()),
            "estado": self.estado_form_combo.currentText().strip(),
            "responsavel": self._none_if_empty(
                self.responsavel_form_combo.currentText()
            ),
            "ref_cliente": self._none_if_empty(self.ref_cliente_input.text()),
            "obra": self._none_if_empty(self.obra_input.text()),
            "localizacao": self._none_if_empty(self.localizacao_input.text()),
            "data_inicio": self._texto_data(self.data_inicio_input),
            "data_entrega": self._texto_data(self.data_entrega_input),
            "tipo_pasta": self.tipo_pasta_combo.currentText().strip(),
            "descricao_artigos": self._none_if_empty(
                self.descricao_artigos_text.toPlainText()
            ),
            "materias_usados": self._none_if_empty(
                self.materias_usados_text.toPlainText()
            ),
            "descricao_producao": self._none_if_empty(
                self.descricao_producao_text.toPlainText()
            ),
            "notas1": self._none_if_empty(self.notas1_text.toPlainText()),
            "notas2": self._none_if_empty(self.notas2_text.toPlainText()),
            "notas3": self._none_if_empty(self.notas3_text.toPlainText()),
        }

    def _validar_obrigatorios_para_gravar(self, data: dict) -> bool:
        obrigatorios = (
            ("ano", "Ano"),
            ("num_enc_phc", "Nº Enc PHC"),
            ("versao_obra", "Modelo"),
            ("versao_plano", "Versão"),
        )
        for campo, label in obrigatorios:
            if not str(data.get(campo) or "").strip():
                QMessageBox.warning(self, "Guardar produção", f"Preencha {label}.")
                return False

        if not data.get("data_inicio"):
            QMessageBox.warning(
                self,
                "Guardar produção",
                "Preencha a Data Início no formato dd-mm-aaaa.",
            )
            return False
        if not data.get("data_entrega"):
            QMessageBox.warning(
                self,
                "Guardar produção",
                "Preencha a Data Entrega no formato dd-mm-aaaa.",
            )
            return False
        return True

    def _supervisionar_mudanca_para_producao(self, estado_novo: str) -> bool:
        """Confirmar a preparação da obra antes de ela passar a Produção.

        É um **alerta**, não uma proibição: o supervisor mostra o que ainda
        falta (só as validações que este utilizador escolheu na Preparação) e
        quem decide é o utilizador. Devolve False quando a gravação deve parar.
        Só corre quando a obra *entra* em produção — voltar a gravar uma obra
        que já lá está não incomoda ninguém.
        """
        processo = self._processo_selecionado()
        if processo is None or not entra_em_producao(processo.estado, estado_novo):
            return True

        estado_anterior = self._format_value(processo.estado) or "-"
        pasta = self._pasta_da_obra_para_supervisao(processo)

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            with SessionLocal() as session:
                supervisao = supervisionar_para_producao(
                    session,
                    codigo_processo=self._format_value(processo.codigo_processo),
                    pasta_obra=pasta,
                    nome_enc_imos=self.nome_enc_imos_ix_input.text().strip(),
                    nome_plano_cut_rite=self.nome_plano_corte_input.text().strip(),
                    user_id=self._colunas_user_id_int(),
                )
        finally:
            QApplication.restoreOverrideCursor()

        if supervisao.pronta:
            # Tudo OK: não vale a pena interromper quem fez o trabalho todo.
            self.status_label.setText(
                "Supervisor: tudo validado — a obra entra em Produção."
            )
            return True

        dialogo = SupervisaoProducaoDialog(
            codigo_processo=self._format_value(processo.codigo_processo),
            pasta_obra=pasta,
            nome_enc_imos=self.nome_enc_imos_ix_input.text().strip(),
            nome_plano_cut_rite=self.nome_plano_corte_input.text().strip(),
            user_id=self._colunas_user_id_int(),
            estado_anterior=estado_anterior,
            parent=self,
        )
        dialogo.mostrar(supervisao)
        dialogo.exec()
        if dialogo.continuar:
            self.status_label.setText(
                "Supervisor: obra passada a Produção com pendências por resolver."
            )
            diario_bordo.registar_aviso(
                "Supervisor de Produção",
                f"obra passada a Produção com {len(supervisao.pendencias)} pendência(s): "
                + ", ".join(p.label for p in supervisao.pendencias),
            )
            return True

        self._set_combo_text(self.estado_form_combo, processo.estado)
        self.status_label.setText(
            f"Mudança para Produção cancelada — a obra fica em {estado_anterior}."
        )
        return False

    def _pasta_da_obra_para_supervisao(self, processo: Producao) -> str:
        """Pasta real da obra no servidor (ou a calculada, se ainda não existir)."""
        try:
            with SessionLocal() as session:
                processo_db = session.get(Producao, processo.id)
                if processo_db is None:
                    raise ValueError("Processo de produção não encontrado.")
                caminho = caminho_versao_de_processo_existente(
                    session, processo_db
                ) or caminho_versao_de_processo(session, processo_db)
        except (SQLAlchemyError, OSError, ValueError):
            # Sem caminho calculado, vale o que está gravado na obra: o
            # supervisor avisa se nem isso der.
            return self._format_value(getattr(processo, "pasta_servidor", ""))
        return str(caminho)

    def _notificar_cliente(self) -> None:
        """Avisar o cliente por email, a pedido — sem esperar pela mudança de estado.

        A mesma preparação que o Martelo propõe ao passar de Desenho para
        Produção, mas quando o utilizador quiser: para reenviar, para uma obra
        que já lá estava, ou para quem não tem a opção automática ligada.
        """
        processo = self._processo_selecionado()
        if processo is None:
            self.status_label.setText("Selecione uma obra para notificar o cliente.")
            return

        self._avisar_cliente_do_projeto(processo.id, automatico=False)

    def _avisar_cliente_do_projeto(
        self, processo_id: int, *, automatico: bool = True
    ) -> None:
        """Preparar o email que diz ao cliente que a obra entrou em produção.

        O Martelo prepara tudo; quem envia é o utilizador — e só quando o envio
        corre bem é que fica o registo na coluna "Projeto Cliente".

        ``automatico`` distingue as duas entradas: a mudança de estado só corre
        para quem ligou a opção nas Preferências da Preparação e cala-se se
        estiver desligada; o "Notificar Cliente" do menu Funções foi pedido a
        clicar, por isso corre sempre — calar-se aí seria o botão não fazer nada.
        """
        user_id = self._colunas_user_id_int()
        try:
            with SessionLocal() as session:
                if automatico and not obter_email_projeto_ativo(session, user_id):
                    return
                envio = preparar_envio(
                    session,
                    processo_id,
                    utilizador=self._nome_do_utilizador(),
                )
                config = carregar_email_config(session)
        except (SQLAlchemyError, OSError, ValueError) as erro:
            QMessageBox.warning(
                self,
                "Projeto para o cliente",
                f"Não foi possível preparar o email para o cliente.\n\n{erro}",
            )
            return

        diario_bordo.registar_acao("Preparou o email do projeto para o cliente")
        if envio.avisos:
            QMessageBox.information(
                self,
                "Projeto para o cliente",
                "Antes de enviar, confirme:\n\n"
                + "\n".join(f"• {aviso}" for aviso in envio.avisos),
            )

        dialogo = EmailOrcamentoDialog(
            self,
            destinatario=envio.destino,
            cc=envio.cc,
            assunto=envio.assunto,
            corpo=envio.corpo_html,
            anexos=list(envio.anexos),
            pasta_inicial=envio.pasta_obra,
            tamanho_max_mb=config.tamanho_max_mb,
        )
        dialogo.setWindowTitle("Projeto para o cliente — rever antes de enviar")
        if not dialogo.exec():
            self.status_label.setText("Email do projeto não foi enviado.")
            return

        destino = dialogo.destinatario()
        if not destino:
            QMessageBox.warning(
                self,
                "Projeto para o cliente",
                "Falta o destinatário — o email não foi enviado.",
            )
            return

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            enviar_email(
                destino,
                dialogo.assunto(),
                dialogo.corpo_html(),
                dialogo.anexos(),
                config=config,
                cc=dialogo.cc(),
            )
        except Exception as erro:  # noqa: BLE001 - email falha por muitas razões
            QApplication.restoreOverrideCursor()
            diario_bordo.registar_erro("Projeto para o cliente", str(erro))
            QMessageBox.critical(
                self,
                "Projeto para o cliente",
                f"Não foi possível enviar o email.\n\n{erro}",
            )
            return
        QApplication.restoreOverrideCursor()

        try:
            with SessionLocal() as session:
                registar_envio(
                    session, processo_id, destino=destino, user_id=user_id
                )
        except (SQLAlchemyError, ValueError) as erro:
            # O email saiu: o registo falhado não pode parecer um envio falhado.
            QMessageBox.warning(
                self,
                "Projeto para o cliente",
                f"O email foi enviado, mas não consegui registá-lo na obra.\n\n{erro}",
            )
            return

        diario_bordo.registar_acao("Enviou o projeto ao cliente", destino)
        self.status_label.setText(f"Projeto enviado ao cliente ({destino}).")
        self.carregar_processos(selecionar_id=processo_id)

    def _nome_do_utilizador(self) -> str:
        utilizador = app_session.current_user
        if utilizador is None:
            return ""
        return getattr(utilizador, "nome", "") or getattr(utilizador, "username", "")

    def _save(self) -> None:
        """Persist the selected production process edits."""
        self._gravar_obra()

    def _gravar_obra(self, *, selecionar_id: int | None = None) -> bool:
        """Gravar a obra do formulário. Devolve True se ficou gravada.

        ``selecionar_id`` é a obra a abrir a seguir (ao mudar de linha, a que
        se clicou); por omissão continua a mesma.
        """
        if self._selected_processo_id is None:
            self.status_label.setText("Selecione uma obra de produção.")
            return False

        try:
            data = self._collect_form()
        except ValueError as error:
            QMessageBox.warning(self, "Guardar produção", str(error))
            return False
        if not self._validar_obrigatorios_para_gravar(data):
            return False
        if data["estado"] not in ESTADOS_PRODUCAO:
            self.status_label.setText("Estado de produção inválido.")
            return False
        if data["tipo_pasta"] not in TIPOS_PASTA_PRODUCAO:
            self.status_label.setText("Tipo de pasta inválido.")
            return False
        if not self._supervisionar_mudanca_para_producao(data["estado"]):
            return False
        # Guardado ANTES de gravar: depois de gravar, a obra já está em
        # Produção e deixaria de se saber que foi agora que ela lá entrou.
        processo_atual = self._processo_selecionado()
        entrou_em_producao = processo_atual is not None and entra_em_producao(
            processo_atual.estado, data["estado"]
        )
        # O Escritório do Streamlit lê-se ANTES de gravar (os avisos «sem plano
        # de corte…» pedem um clique), mas só se escreve DEPOIS: o Martelo
        # grava sempre, haja ou não Streamlit.
        envio_escritorio = (
            escritorio_producao.preparar_no_gravar(self, data)
            if entrou_em_producao
            else None
        )

        updated_by_id = (
            app_session.current_user.id
            if app_session.current_user is not None
            else None
        )
        proc_id = self._selected_processo_id

        try:
            with SessionLocal() as session:
                ProducaoService(session).atualizar_processo(
                    proc_id,
                    data,
                    updated_by_id=updated_by_id,
                )
        except ValueError as error:
            QMessageBox.warning(self, "Guardar produção", str(error))
            return False
        except SQLAlchemyError:
            self.status_label.setText("Não foi possível guardar a produção.")
            return False

        self._set_dirty(False)
        # Registar ANTES de recarregar: recarregar pode abrir outra obra (a que
        # se clicou) e o diário ficava com o nome dessa em vez da gravada.
        diario_bordo.registar_acao("Gravou a obra", f"estado={data['estado']}")
        self.carregar_processos(
            selecionar_id=proc_id if selecionar_id is None else selecionar_id
        )
        self.status_label.setText("Produção guardada.")
        mensagem_escritorio = ""
        if envio_escritorio is not None:
            mensagem_escritorio = escritorio_producao.concluir_no_gravar(
                self, envio_escritorio, pasta=self._pasta_gravada(proc_id)
            )
            if mensagem_escritorio:
                self.status_label.setText(f"Produção guardada. {mensagem_escritorio}")
        if entrou_em_producao:
            self._avisar_cliente_do_projeto(proc_id)
            # O email deixa a sua própria frase na linha de estado; a do
            # Escritório não se pode perder por baixo dela.
            atual = self.status_label.text()
            if mensagem_escritorio and mensagem_escritorio not in atual:
                self.status_label.setText(f"{atual}  |  {mensagem_escritorio}")
        return True

    def _pasta_gravada(self, processo_id: int) -> str:
        """Pasta da obra no servidor, como está gravada (vai no registo do Escritório)."""
        try:
            with SessionLocal() as session:
                processo = session.get(Producao, processo_id)
                return str(getattr(processo, "pasta_servidor", "") or "")
        except SQLAlchemyError:
            return ""

    def _enviar_para_aprovisionamento(self) -> None:
        """Funções › Enviar para o Aprovisionamento: só o passo do Streamlit."""
        if self._processo_selecionado() is None:
            self.status_label.setText(
                "Selecione uma obra para a enviar para o Aprovisionamento."
            )
            return
        if not self._resolver_alteracoes_pendentes():
            return
        processo = self._processo_selecionado()
        if processo is None:
            return

        titulo = escritorio_producao.TITULO
        if not escritorio_producao.escrita_ligada():
            QMessageBox.information(
                self,
                titulo,
                "O envio para o Aprovisionamento está desligado neste Martelo.\n\n"
                "O administrador liga-o em Configurações › Caminhos do Sistema › "
                "streamlit_escrita_ativa (ON).",
            )
            return

        avaliacao, erro = escritorio_producao.avaliar_obra(
            {
                "ano": processo.ano,
                "num_enc_phc": processo.num_enc_phc,
                "versao_obra": processo.versao_obra,
                "versao_plano": processo.versao_plano,
            }
        )
        if avaliacao is None:
            self.status_label.setText(f"Escritório: {erro}")
            QMessageBox.warning(
                self, titulo, f"Não consegui ler o Escritório do Streamlit.\n\n{erro}"
            )
            return
        if not avaliacao.pronto:
            self.status_label.setText(f"Escritório: {avaliacao.mensagem}")
            QMessageBox.information(self, titulo, avaliacao.mensagem)
            return

        if avaliacao.avisos:
            confirmado = escritorio_producao.confirmar_avisos(
                self, avaliacao, botao_nao="Cancelar"
            )
        else:
            confirmado = (
                QMessageBox.question(
                    self,
                    titulo,
                    f"Enviar o {avaliacao.chave.descricao} da obra "
                    f"{processo.codigo_processo} para o Aprovisionamento?\n\n"
                    "No Streamlit fica registado que foi enviado pelo Martelo, "
                    f"por {avaliacao.utilizador}.",
                )
                == QMessageBox.StandardButton.Yes
            )
        if not confirmado:
            self.status_label.setText("Envio para o Aprovisionamento cancelado.")
            return

        self.status_label.setText(
            escritorio_producao.executar_envio(
                self, avaliacao, pasta=str(processo.pasta_servidor or "")
            )
        )

    def avisar_clientes_obras(self, processo_ids) -> None:
        """Obras que o aviso do Escritório passou a Produção: o mesmo email ao
        cliente que o Gravar propõe (só para quem tem a opção ligada)."""
        for processo_id in processo_ids or ():
            self._avisar_cliente_do_projeto(int(processo_id))

    def _converter_orcamento(self) -> None:
        """Open the conversion dialog and create the selected production process."""
        if not self._resolver_alteracoes_pendentes():
            return

        dialog = ConverterOrcamentoDialog(self)
        if not dialog.exec():
            return
        if dialog.selected_orcamento_id is None or dialog.selected_versao_id is None:
            return

        current_user = app_session.current_user
        created_by_id = current_user.id if current_user is not None else None
        partes_nome = (current_user.nome or "").split() if current_user is not None else []
        responsavel = partes_nome[0] if partes_nome else None

        ano_obra = self._perguntar_ano_da_obra(dialog)
        if ano_obra is None:
            return

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            with SessionLocal() as session:
                # Data Início, Data Entrega e Descrição artigos vêm do PHC,
                # exatamente como no «Novo Processo». Se o PHC não responder,
                # a obra é criada na mesma com esses campos vazios. Se a
                # encomenda desse ano for de outro cliente, pára aqui.
                dados_encomenda = dados_encomenda_phc(
                    session,
                    ano=ano_obra,
                    num_enc_phc=dialog.selected_num_enc_phc,
                    num_cliente_phc=dialog.selected_num_cliente_phc,
                )
                processo = converter_orcamento(
                    session,
                    orcamento_id=dialog.selected_orcamento_id,
                    versao_id=dialog.selected_versao_id,
                    created_by_id=created_by_id,
                    num_enc_phc=dialog.selected_num_enc_phc,
                    responsavel=responsavel,
                    dados_encomenda=dados_encomenda,
                    ano=ano_obra,
                )
                processo_id = processo.id
                codigo_processo = processo.codigo_processo
                resumo = self._resumo_obra_criada(processo)
        except ValueError as error:
            QMessageBox.warning(self, "Converter Orçamento", str(error))
            return
        except SQLAlchemyError:
            self.status_label.setText("Não foi possível converter o orçamento.")
            return
        finally:
            QApplication.restoreOverrideCursor()

        # Os filtros que estavam ativos escondiam a obra acabada de criar: o
        # utilizador convertia e ficava a olhar para a lista sem a ver lá.
        self._limpar_filtros()
        self.carregar_processos(selecionar_id=processo_id)
        self.status_label.setText(f"Processo {codigo_processo} criado.")

        pasta = self._perguntar_criar_pasta_obra(processo_id, "Converter Orçamento")
        if pasta:
            # Criada agora ou já existente: em ambos os casos fica na obra.
            resumo += f"\n\nPasta da obra no servidor:\n{pasta}"
        QMessageBox.information(self, "Converter Orçamento", resumo)

    def _perguntar_ano_da_obra(self, dialog) -> str | None:
        """Ano da obra: o da encomenda no PHC, à vista e editável. None = cancelou.

        O ano NÃO é o do orçamento: o 261287 é de 2026 e a encomenda dele é a
        nº 1 de 2027. Com o ano do orçamento, a obra nasceu como 26.0001 e foi
        buscar os dados e a pasta da encomenda nº 1 de 2026, de outro cliente.
        """
        numero = dialog.selected_num_enc_phc or ""
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            with SessionLocal() as session:
                ano, do_phc = ano_sugerido_para_obra(
                    session,
                    num_enc_phc=numero,
                    num_cliente_phc=dialog.selected_num_cliente_phc,
                )
        except SQLAlchemyError:
            ano, do_phc = str(datetime.now().year), False
        finally:
            QApplication.restoreOverrideCursor()

        origem = (
            f"No PHC, a encomenda {numero} deste cliente é de {ano}."
            if do_phc
            else f"Não consegui confirmar no PHC o ano da encomenda {numero}; "
            "proponho o ano atual. Confirme antes de continuar."
        )
        escolhido, ok = QInputDialog.getInt(
            self,
            "Converter Orçamento",
            f"{origem}\n\nAno da encomenda (é o ano da obra e da pasta no servidor):",
            int(ano),
            2000,
            2100,
        )
        return str(escolhido) if ok else None

    @staticmethod
    def _resumo_obra_criada(processo: Producao) -> str:
        """Ficha da obra acabada de criar, para a mensagem de confirmação."""
        linhas = [
            f"Obra criada: {processo.codigo_processo}",
            "",
            f"Cliente: {processo.nome_cliente or '—'}",
            f"Nº Enc PHC: {processo.num_enc_phc or '—'}",
            f"Orçamento: {processo.num_orcamento or '—'}"
            f" (versão {processo.versao_orc or '—'})",
            f"Ref. Cliente: {processo.ref_cliente or '—'}",
            f"Estado: {processo.estado or '—'}",
            f"Responsável: {processo.responsavel or '—'}",
            f"Data Início: {processo.data_inicio or '—'}",
            f"Data Entrega: {processo.data_entrega or '—'}",
        ]
        descricao = str(processo.descricao_artigos or "").strip()
        if descricao:
            linhas.extend(["", "Descrição artigos:", descricao])
        return "\n".join(linhas)

    def _perguntar_criar_pasta_obra(self, processo_id: int, titulo: str) -> str:
        """Perguntar se quer criar já a pasta da obra; devolve o caminho dela.

        O «Novo Processo» cria a pasta sozinho. Aqui pergunta-se primeiro,
        porque a conversão pode ser feita muito antes de a obra arrancar — mas
        o resultado é o mesmo: a obra fica com a pasta no servidor.

        Se a pasta já existir, não se pergunta nada: fica gravada na obra e o
        caminho é devolvido na mesma. Devolve "" quando não fica pasta nenhuma.
        """
        ligada = ""
        # Procurar as pastas no servidor pode demorar com a rede lenta.
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            with SessionLocal() as session:
                processo = session.get(Producao, processo_id)
                if processo is None:
                    return ""
                existente = caminho_versao_de_processo_existente(session, processo)
                destino = existente or caminho_versao_para_criar(
                    session,
                    ano=processo.ano,
                    tipo_pasta=processo.tipo_pasta,
                    num_enc_phc=processo.num_enc_phc,
                    versao_obra=processo.versao_obra,
                    versao_plano=processo.versao_plano,
                    nome_simplex=processo.nome_cliente_simplex,
                    nome_cliente=processo.nome_cliente,
                    ref_cliente=processo.ref_cliente,
                )
                # Nunca usar calado a pasta de outro cliente: o número da
                # encomenda repete-se todos os anos (0001_PCTS, 02-01-2027).
                alheia = pasta_de_outro_cliente(destino, processo)
                if alheia and not self._aceitar_pasta_de_outro_cliente(
                    titulo, destino, alheia, processo
                ):
                    return ""
                if existente is not None:
                    # Pasta criada antes da conversão (à mão ou por outra
                    # ferramenta). Antes saía-se daqui calado e a obra ficava
                    # sem caminho gravado: a Lista Material e o CUT-RITE
                    # recusavam-se com a pasta à vista (obra 26.1538).
                    if not str(processo.pasta_servidor or "").strip():
                        processo.pasta_servidor = str(existente)
                        session.commit()
                    criar_atalho_orcamento(session, processo, existente)
                    ligada = str(existente)
        except (SQLAlchemyError, OSError, ValueError) as error:
            QMessageBox.warning(
                self, titulo, f"Não foi possível preparar a pasta da obra:\n\n{error}"
            )
            return ""
        finally:
            QApplication.restoreOverrideCursor()

        if ligada:
            self._invalidar_cache_detalhe()
            return ligada

        resposta = QMessageBox.question(
            self,
            titulo,
            "Quer criar agora a pasta desta obra no servidor?\n\n"
            f"{destino}",
        )
        if resposta != QMessageBox.StandardButton.Yes:
            return ""

        return self._criar_pasta_da_obra(processo_id, destino, titulo)

    def _aceitar_pasta_de_outro_cliente(
        self, titulo: str, destino, alheia: str, processo: Producao
    ) -> bool:
        """Avisar que a pasta parece ser de outro cliente. Só segue com um «Sim»."""
        QApplication.restoreOverrideCursor()
        try:
            resposta = QMessageBox.warning(
                self,
                titulo,
                f"A pasta «{alheia}» já existe no servidor e parece ser de OUTRO "
                f"cliente, não de «{processo.nome_cliente or '—'}»:\n\n{destino}\n\n"
                f"O mais provável é o Ano da obra ({processo.ano}) estar errado: "
                "o número da encomenda repete-se todos os anos.\n\n"
                "Usar esta pasta mesmo assim? (Na dúvida, responda Não: a obra "
                "fica sem pasta e nada é criado no servidor.)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
        finally:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        return resposta == QMessageBox.StandardButton.Yes

    def _criar_pasta_da_obra(self, processo_id: int, destino, titulo: str) -> str:
        """Criar a pasta no servidor e guardá-la na obra. '' quando falha."""
        try:
            with SessionLocal() as session:
                processo = session.get(Producao, processo_id)
                if processo is None:
                    return ""
                criar_pasta_versao(destino)
                processo.pasta_servidor = str(destino)
                session.commit()
                # O caminho de volta ao orçamento, na pasta principal da obra.
                criar_atalho_orcamento(session, processo, destino)
        except OSError as error:
            # A mensagem já vem explicada (conta recusada, sem permissão...).
            QMessageBox.warning(self, titulo, str(error))
            return ""
        except SQLAlchemyError as error:
            QMessageBox.warning(
                self, titulo, f"Não foi possível criar a pasta:\n\n{error}"
            )
            return ""

        self._invalidar_cache_detalhe()
        return str(destino)

    def _novo_processo(self) -> None:
        if not self._resolver_alteracoes_pendentes():
            return

        dialog = NovoProcessoDialog(self)
        if not dialog.exec():
            return
        dados = dialog.result_data()
        if not dados:
            return

        try:
            with SessionLocal() as session:
                existentes = listar_processos_por_encomenda(
                    session,
                    ano=dados.get("ano"),
                    num_enc_phc=dados.get("num_enc_phc"),
                )
                existentes_info = [
                    {
                        "id": p.id,
                        "codigo": p.codigo_processo,
                        "estado": p.estado,
                        "versao_obra": p.versao_obra,
                        "versao_plano": p.versao_plano,
                        "data_inicio": p.data_inicio,
                        "data_entrega": p.data_entrega,
                    }
                    for p in existentes
                ]
        except SQLAlchemyError as error:
            # Sem esta lista não dá para saber se a encomenda já tem obra;
            # criar às cegas podia duplicar o processo.
            QMessageBox.warning(
                self,
                "Novo Processo",
                "Não foi possível verificar se esta encomenda já tem obra.\n\n"
                f"{error}\n\nO processo não foi criado; tente novamente.",
            )
            return

        if existentes_info:
            self._tratar_encomenda_existente(dados, existentes_info)
            return

        current_user = app_session.current_user
        created_by_id = current_user.id if current_user is not None else None
        partes_nome = (current_user.nome or "").split() if current_user is not None else []
        responsavel = partes_nome[0] if partes_nome else None
        try:
            with SessionLocal() as session:
                processo = criar_processo_externo(
                    session,
                    dados=dados,
                    responsavel=responsavel,
                    created_by_id=created_by_id,
                )
                processo_id = processo.id
                codigo_processo = processo.codigo_processo
                pasta_servidor = processo.pasta_servidor or ""
        except ValueError as error:
            QMessageBox.warning(self, "Novo Processo", str(error))
            return
        except OSError as error:
            QMessageBox.warning(
                self,
                "Novo Processo",
                f"Processo não criado (falha ao criar a pasta no servidor):\n\n{error}",
            )
            return
        except SQLAlchemyError as error:
            self.status_label.setText("Não foi possível criar o processo.")
            QMessageBox.warning(
                self,
                "Novo Processo",
                f"Não foi possível criar o processo:\n\n{error}",
            )
            return

        self.carregar_processos(selecionar_id=processo_id)
        mensagem = f"Processo {codigo_processo} criado."
        if pasta_servidor:
            mensagem += f"\n\nPasta criada no servidor:\n{pasta_servidor}"
        QMessageBox.information(self, "Novo Processo", mensagem)
        self.status_label.setText(f"Processo {codigo_processo} criado.")

    def _tratar_encomenda_existente(self, dados: dict, existentes: list[dict]) -> None:
        linhas = "\n".join(
            f"  • {e['codigo']} — {e['estado'] or 'sem estado'}"
            f" (Início {e['data_inicio'] or '—'}, Entrega {e['data_entrega'] or '—'})"
            for e in existentes
        )
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("Encomenda já existe")
        box.setText(
            f"Já existe obra para esta encomenda "
            f"(Ano {dados.get('ano')}, Nº Enc {dados.get('num_enc_phc')})."
        )
        box.setInformativeText(
            f"{linhas}\n\nQuer criar uma novo Modelo/Versão "
            "a partir da existente?"
        )
        nova_versao_btn = box.addButton("Novo Modelo/Versão", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is not nova_versao_btn:
            return

        base = max(
            existentes,
            key=lambda e: (str(e["versao_obra"] or ""), str(e["versao_plano"] or "")),
        )
        self._executar_nova_versao(processo_id=base["id"])

    def _on_user_edit(self, *_args) -> None:
        if self._a_preencher_form or self._selected_processo_id is None:
            return
        # Escrever e apagar o que se escreveu volta a "sem alterações".
        self._set_dirty(self.tem_alteracoes_por_gravar())

    def _estado_form(self) -> tuple:
        """Os valores dos campos editáveis, para comparar com os carregados."""
        valores: list[object] = []
        for widget in self._editable_widgets:
            if widget is self.preco_total_input:
                try:
                    valores.append(self._decimal_or_none(widget.text()))
                except ValueError:
                    valores.append(widget.text().strip())
            elif isinstance(widget, QLineEdit):
                valores.append(widget.text().strip())
            elif isinstance(widget, QTextEdit):
                valores.append(widget.toPlainText().rstrip())
            elif isinstance(widget, QDateEdit):
                valores.append(widget.date().toString("yyyy-MM-dd"))
            elif isinstance(widget, QComboBox):
                valores.append(widget.currentText().strip())
        return tuple(valores)

    def tem_alteracoes_por_gravar(self) -> bool:
        return (
            self._selected_processo_id is not None
            and self._estado_form() != self._form_original
        )

    def _perguntar_gravar(self) -> str:
        """Devolve "gravar", "descartar" ou "cancelar"."""
        processo = self._processo_selecionado()
        codigo = getattr(processo, "codigo_processo", "") or "selecionada"
        caixa = QMessageBox(self)
        caixa.setIcon(QMessageBox.Icon.Question)
        caixa.setWindowTitle("Alterações por gravar")
        caixa.setText(f"A obra {codigo} tem alterações por gravar.")
        caixa.setInformativeText("Quer gravar as alterações?")
        sim = caixa.addButton("Sim", QMessageBox.ButtonRole.YesRole)
        sim.setToolTip("Gravar as alterações e continuar")
        nao = caixa.addButton("Não", QMessageBox.ButtonRole.NoRole)
        nao.setToolTip("Continuar sem gravar — as alterações perdem-se")
        cancelar = caixa.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Ficar nesta obra, com as alterações")
        caixa.setDefaultButton(sim)
        caixa.setEscapeButton(cancelar)
        caixa.exec()
        clicado = caixa.clickedButton()
        if clicado is sim:
            return "gravar"
        if clicado is nao:
            return "descartar"
        return "cancelar"

    def _resolver_alteracoes_pendentes(self) -> bool:
        """Perguntar se grava antes de outra ação. True = pode seguir."""
        if not self.tem_alteracoes_por_gravar():
            self._set_dirty(False)
            return True
        resposta = self._perguntar_gravar()
        if resposta == "cancelar":
            return False
        if resposta == "gravar":
            return self._gravar_obra()
        processo = self._processo_selecionado()
        self._set_dirty(False)
        if processo is not None:
            self._fill_form(processo)  # repor o que estava gravado
        return True

    def pode_sair(self) -> bool:
        """A janela principal pergunta isto antes de mudar de menu."""
        return self._resolver_alteracoes_pendentes()

    def _limpar_selecao_tabela(self) -> None:
        selecao = self.table.selectionModel()
        estado_sinais = selecao.blockSignals(True)
        self.table.clearSelection()
        selecao.blockSignals(estado_sinais)

    def _voltar_a_obra_do_formulario(self) -> None:
        if self._selected_processo_id is None:
            return
        if not self._selecionar_processo_id(self._selected_processo_id):
            self._limpar_selecao_tabela()

    def _on_campo_derivado_editado(self, *_args) -> None:
        self._atualizar_campos_derivados()
        self._on_user_edit()

    def _atualizar_campos_derivados(self) -> None:
        ano = self.ano_input.text()
        num_enc_phc = self.num_enc_phc_input.text()
        versao_obra = self.versao_obra_input.text()
        versao_plano = self.versao_plano_input.text()
        nome_cliente = self.cliente_input.text()
        nome_simplex = self.cliente_simplex_input.text()
        ref_cliente = self.ref_cliente_input.text()

        self.processo_input.setText(
            codigo_processo_com_cliente(
                ano,
                num_enc_phc,
                versao_obra,
                versao_plano,
                nome_simplex=nome_simplex,
                nome_cliente=nome_cliente,
                ref_cliente=ref_cliente,
            )
        )
        self.nome_plano_corte_input.setText(
            gerar_nome_plano_cut_rite(
                ano,
                num_enc_phc,
                versao_obra,
                versao_plano,
                nome_cliente_simplex=nome_simplex,
                nome_cliente=nome_cliente,
                ref_cliente=ref_cliente,
            )
        )
        self.nome_enc_imos_ix_input.setText(
            gerar_nome_enc_imos_ix(
                ano,
                num_enc_phc,
                versao_obra,
                nome_cliente_simplex=nome_simplex,
                nome_cliente=nome_cliente,
                ref_cliente=ref_cliente,
            )
        )

    # ---- detalhe resolvido em background ---------------------------------
    def _iniciar_thread_detalhe(self) -> None:
        """Start the worker thread that reads the file server."""
        self._detalhe_thread = QThread(self)
        self._detalhe_worker = DetalheObraWorker()
        self._detalhe_worker.moveToThread(self._detalhe_thread)
        self.detalhe_pedido.connect(self._detalhe_worker.resolver)
        self._detalhe_worker.resolvido.connect(self._on_detalhe_resolvido)
        self._detalhe_thread.start()

        aplicacao = QApplication.instance()
        if aplicacao is not None:
            aplicacao.aboutToQuit.connect(self._parar_thread_detalhe)

    def _pedir_detalhe_obra(self, proc: Producao | None) -> None:
        """Ask the worker thread for everything that lives on the server."""
        if proc is None:
            self._mostrar_detalhe_vazio()
            return

        cacheado = self._cache_detalhe.get(proc.id)
        if cacheado is not None:
            self._aplicar_detalhe(cacheado)
            return

        self._pedido_detalhe += 1
        # Marca este como o pedido válido: o worker descarta os anteriores.
        self._detalhe_worker.ultimo_pedido = self._pedido_detalhe
        self._mostrar_detalhe_a_carregar()
        self.detalhe_pedido.emit(self._pedido_detalhe, proc.id)

    def _mostrar_detalhe_a_carregar(self) -> None:
        self._imagem_path = None
        self._imagem_preview_pixmap_original = None
        self.imagem_preview.setPixmap(QPixmap())
        self.imagem_preview.setText("A carregar do servidor…")
        self.imagem_stack.setCurrentWidget(self.imagem_preview)
        self.pasta_obra_input.setText("")
        self.pasta_obra_input.setToolTip("A carregar do servidor…")
        self._definir_link_pasta_orcamento(None)

    def _mostrar_detalhe_vazio(self) -> None:
        self._imagem_path = None
        self._imagem_preview_pixmap_original = None
        self.imagem_preview.setPixmap(QPixmap())
        self.imagem_preview.setText("Sem imagem")
        self.imagem_preview.setToolTip("")
        self.imagem_stack.setCurrentWidget(self.imagem_preview)
        self.pasta_obra_input.clear()
        self.pasta_obra_input.setToolTip("Sem obra selecionada")
        self._definir_link_pasta_orcamento(None)

    def _on_detalhe_resolvido(self, resultado) -> None:
        """Apply a worker result, ignoring answers to older selections."""
        if resultado.processo_id != self._selected_processo_id:
            return
        self._cache_detalhe[resultado.processo_id] = resultado
        self._aplicar_detalhe(resultado)

    def _aplicar_detalhe(self, resultado) -> None:
        self.pasta_obra_input.setText(resultado.pasta_obra)
        self.pasta_obra_input.setCursorPosition(0)
        self.pasta_obra_input.setToolTip(
            resultado.pasta_obra or "Pasta ainda não definida para esta obra"
        )

        self._definir_link_pasta_orcamento(
            Path(resultado.pasta_orcamento) if resultado.pasta_orcamento else None
        )

        self._imagem_path = resultado.imagem_path or None
        if resultado.tem_imagem:
            self._imagem_preview_pixmap_original = QPixmap.fromImage(resultado.imagem)
            self.imagem_preview.setToolTip(resultado.imagem_path)
            self.imagem_stack.setCurrentWidget(self.imagem_preview)
            self._ajustar_imagem_preview()
            return

        self._imagem_preview_pixmap_original = None
        self.imagem_preview.setPixmap(QPixmap())

        pasta_arvore = ""
        if resultado.pasta_servidor_existe:
            pasta_arvore = resultado.pasta_servidor
        elif getattr(resultado, "pasta_obra_existe", False):
            # Obras antigas não têm pasta_servidor gravada: usar a que foi
            # mesmo encontrada no servidor.
            pasta_arvore = resultado.pasta_obra

        if not resultado.imagem_path and pasta_arvore:
            pasta = pasta_arvore
            self.fs_model.setRootPath(pasta)
            self.arvore_pasta.setRootIndex(self.fs_model.index(pasta))
            self.arvore_pasta.setToolTip(pasta)
            self.imagem_stack.setCurrentWidget(self.arvore_pasta)
            return

        self.imagem_preview.setText(resultado.imagem_aviso or "Sem imagem")
        self.imagem_preview.setToolTip(resultado.imagem_path or resultado.pasta_servidor)
        self.imagem_stack.setCurrentWidget(self.imagem_preview)

    def _invalidar_cache_detalhe(self, processo_id: int | None = None) -> None:
        """Drop cached server data so the next selection reads it again."""
        if processo_id is None:
            self._cache_detalhe.clear()
        else:
            self._cache_detalhe.pop(processo_id, None)

    def _parar_thread_detalhe(self) -> None:
        thread = getattr(self, "_detalhe_thread", None)
        if thread is None or not thread.isRunning():
            return
        thread.quit()
        thread.wait(3000)

    def _abrir_item_arvore(self, index) -> None:
        caminho = self.fs_model.filePath(index)
        if caminho:
            QDesktopServices.openUrl(QUrl.fromLocalFile(caminho))

    def _atualizar_preview_imagem(self) -> None:
        """Redraw the preview from the pixmap the worker already produced."""
        if not hasattr(self, "imagem_preview"):
            return
        if self._imagem_preview_pixmap_original is None:
            self.imagem_preview.setPixmap(QPixmap())
            if not self.imagem_preview.text():
                self.imagem_preview.setText("Sem imagem")
            return
        self._ajustar_imagem_preview()

    def _ajustar_imagem_preview(self) -> None:
        if not hasattr(self, "imagem_preview"):
            return
        original = self._imagem_preview_pixmap_original
        if original is None or original.isNull():
            return

        tamanho = self.imagem_preview.size()
        scaled = original.scaled(
            max(tamanho.width() - 4, 1),
            max(tamanho.height() - 4, 1),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.imagem_preview.setText("")
        self.imagem_preview.setPixmap(scaled)

    def _abrir_imagem_pdf(self) -> None:
        if not self._imagem_path:
            return
        path = Path(self._imagem_path)
        if not path.is_file():
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def _set_dirty(self, dirty: bool) -> None:
        self._dirty = dirty
        self.save_button.setEnabled(dirty and self._selected_processo_id is not None)

    def _indice_visivel_do_processo(self, proc_id: int):
        """Proxy index of one process id, or None when it is filtered out."""
        linha_origem = self.modelo.linha_do_processo(proc_id)
        if linha_origem < 0:
            return None
        indice = self.proxy.mapFromSource(self.modelo.index(linha_origem, 0))
        return indice if indice.isValid() else None

    def _selecionar_processo_id(self, proc_id: int) -> bool:
        indice = self._indice_visivel_do_processo(proc_id)
        if indice is None:
            return False

        selecao = self.table.selectionModel()
        estado_sinais = selecao.blockSignals(True)
        self.table.selectRow(indice.row())
        self.table.setCurrentIndex(indice)
        selecao.blockSignals(estado_sinais)
        return True

    def _processo_visivel_por_id(self, proc_id: int) -> Producao | None:
        indice = self._indice_visivel_do_processo(proc_id)
        if indice is None:
            return None
        return indice.data(ProducaoTableModel.ROLE_PROCESSO)

    def _bloquear_sinais_form(self) -> list[tuple[QWidget, bool]]:
        widgets = [*self._readonly_widgets, *self._editable_widgets]
        return [(widget, widget.blockSignals(True)) for widget in widgets]

    @staticmethod
    def _restaurar_sinais_form(estados: list[tuple[QWidget, bool]]) -> None:
        for widget, estado_anterior in estados:
            widget.blockSignals(estado_anterior)

    @staticmethod
    def _set_combo_text(combo: QComboBox, value: object) -> None:
        text = "" if value is None else str(value).strip()
        index = combo.findText(text)
        if index >= 0:
            combo.setCurrentIndex(index)
        elif combo.isEditable():
            combo.setCurrentText(text)
        else:
            combo.setCurrentIndex(-1)

    @staticmethod
    def _none_if_empty(value: object) -> str | None:
        text = "" if value is None else str(value).strip()
        return text or None

    @staticmethod
    def _decimal_or_none(value: object) -> Decimal | None:
        text = "" if value is None else str(value).strip()
        if not text:
            return None
        text = text.replace(" ", "").replace(" ", "").replace("€", "")
        if "," in text:
            # Formato pt: o ponto é separador de milhares.
            text = text.replace(".", "").replace(",", ".")
        try:
            return Decimal(text)
        except InvalidOperation as exc:
            raise ValueError("Preço total inválido.") from exc

    @staticmethod
    def _int_or_none(value: object) -> int | None:
        text = "" if value is None else str(value).strip()
        if not text:
            return None
        try:
            return int(text)
        except ValueError as exc:
            raise ValueError("Qt artigos inválida.") from exc

    @staticmethod
    def _format_value(value: object) -> str:
        return "" if value is None else str(value)

    @staticmethod
    def _format_date(value: object) -> str:
        if value is None:
            return ""
        try:
            return value.strftime("%d-%m-%Y")
        except AttributeError:
            return ""

    def _aplicar_larguras_colunas(self) -> None:
        for column_index, coluna in enumerate(COLUNAS_PRODUCAO):
            largura = self.COLUMN_WIDTHS.get(coluna.key)
            if largura is not None:
                self.table.setColumnWidth(column_index, largura)

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        self._ajustar_imagem_preview()
