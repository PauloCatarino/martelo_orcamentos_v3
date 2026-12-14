"""Main application window for Martelo Orcamentos V3."""

from __future__ import annotations

from PySide6.QtCore import QObject, QSize, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QStyle,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from app.core import diario_bordo
from app.db.session import SessionLocal
from app.models import User
from app.repositories.orcamento_repository import OrcamentoResumo
from app.services.orcamento_service import OrcamentoService
from app.services.permission_service import (
    DEFAULT_USER_PERMISSIONS,
    PERMISSAO_ASSISTENTE_ORCAMENTOS,
    PERMISSOES_EDITAVEIS,
    is_admin,
    permissions_for_user,
)
from app.ui import tema
from app.ui.icones import decorar_botoes, icone_menu
from app.ui.helpers.verificacao_clientes_phc import VerificadorClientesPHC
from app.ui.helpers.verificacao_estados_phc import VerificadorEstadosPHC
from app.ui.helpers.verificacao_listas_arquivadas import VerificadorListasArquivadas
from app.ui.helpers.verificacao_escritorio_streamlit import (
    VerificadorEscritorioStreamlit,
)
from app.ui.helpers.assistente_orcamentos import AssistenteOrcamentos
from app.ui.helpers.aviso_atualizacao import AvisoAtualizacao
from app.ui.helpers.novidades_versao import NovidadesAposAtualizar
from app.ui.helpers.registo_horas_avisos import AvisosRegistoHoras
from app.ui.helpers.traducoes_imos import AvisoTraducoesImos
from app.ui.orcamento_tempo_tracker import OrcamentoTempoTracker
from app.ui.tempo_programas_tracker import TempoProgramasTracker
from app.ui.pages import (
    AjudaPage,
    BibliotecaModulosPage,
    ArquivoV2Page,
    CatalogoAuditoriaPage,
    CaminhosSistemaPage,
    IaPerfilPage,
    ClientesPage,
    CusteioAuditoriaPage,
    ConfiguracoesPage,
    CusteioSimplificadoTarifasPage,
    DefPecasPage,
    DefValuesetChavesPage,
    DefValuesetModelosPage,
    EncomendasPage,
    InicioPage,
    ImosIxPage,
    ImosLigacaoPage,
    MargensPadraoPage,
    MateriasPrimasPage,
    OperacoesMaquinasPage,
    OrcamentoDetailPage,
    OcorrenciasPage,
    OrcamentosPage,
    PesquisaIAPage,
    PontoSituacaoPage,
    ProducaoPage,
    RegrasQuantidadePage,
    RegistoHorasPage,
    UserManagementPage,
)


#: Ambiente "normal", em que o titulo nao precisa de dizer nada.
AMBIENTE_NORMAL = "production"


def _ambiente_e_base() -> str:
    """Descreve o ambiente e a base, ou "" quando e' a de producao.

    A beta e a de desenvolvimento tem os mesmos dados e o mesmo aspeto -- so'
    muda a base de dados. Sem isto escrito na janela nao ha' maneira de saber
    em qual se esta' a trabalhar, e passar uma tarde a mexer na base errada e'
    fácil demais.
    """
    from app.config.settings import settings

    ambiente = (settings.APP_ENV or "").strip()
    if not ambiente or ambiente.lower() == AMBIENTE_NORMAL:
        return ""
    return f"{ambiente.upper()} · {settings.DB_NAME}"


def _titulo_da_janela() -> str:
    sufixo = _ambiente_e_base()
    return f"Martelo Orçamentos V3 — {sufixo}" if sufixo else "Martelo Orçamentos V3"


def parar_relogios(janela: QObject) -> int:
    """Parar todos os relógios da janela (avisos diários, assistente…).

    Na «mudança de utilizador» a janela de quem sai fecha-se mas não é
    destruída. Sem isto, os relógios dela continuavam a dar horas: com a
    ligação já fechada davam erro (visto a 19-10-2026 no Assistente dos
    Orçamentos) e, depois de outra pessoa entrar, corriam com a ligação dela
    mas com os dados de quem saiu. Devolve quantos estavam a contar.
    """
    parados = 0
    for relogio in janela.findChildren(QTimer):
        if relogio.isActive():
            relogio.stop()
            parados += 1
    return parados


class MainWindow(QMainWindow):
    """Application shell window."""

    # Mapeia o nome da página ao botão da sidebar a destacar.
    _NAV_POR_PAGINA = {
        "inicio": "inicio",
        "ajuda": "ajuda",
        "orcamentos": "orcamentos",
        "orcamentos_dashboard": "orcamentos",
        "custeio_auditoria": "orcamentos",
        "arquivo_v2": "orcamentos",
        "orcamento_detail": "orcamentos",
        "materias_primas": "materias_primas",
        "clientes": "clientes",
        "producao": "producao",
        "encomendas_phc": "producao",
        "ponto_situacao": "producao",
        "ocorrencias": "producao",
        "imos_ix": "imos_ix",
        "registo_horas": "registo_horas",
    }

    _PAGE_PERMISSION = {
        "ajuda": "menu.ajuda",
        "orcamentos": "menu.orcamentos",
        "orcamentos_dashboard": "menu.orcamentos",
        "custeio_auditoria": "menu.orcamentos",
        "arquivo_v2": "menu.orcamentos",
        "orcamento_detail": "menu.orcamentos",
        "materias_primas": "menu.materias_primas",
        "pesquisa_ia": "menu.pesquisa_ia",
        "clientes": "menu.clientes",
        "producao": "menu.producao",
        "encomendas_phc": "menu.encomendas_phc",
        "ponto_situacao": "menu.ponto_situacao",
        # As ocorrências vivem dentro da Produção: quem vê obras vê os tickets.
        "ocorrencias": "menu.producao",
        "imos_ix": "menu.imos_ix",
        "registo_horas": "menu.registo_horas",
        "configuracoes": "menu.configuracoes",
        "pecas": "menu.configuracoes",
        "caminhos_sistema": "menu.configuracoes",
        "ia_perfil": "menu.configuracoes",
        "imos_ligacao": "menu.configuracoes",
        "operacoes_maquinas": "menu.configuracoes",
        "valueset_chaves": "menu.configuracoes",
        "valueset_modelos": "menu.configuracoes",
        "margens_padrao": "menu.configuracoes",
        "regras_quantidade": "menu.configuracoes",
        "biblioteca_modulos": "menu.configuracoes",
        "catalogo_auditoria": "menu.configuracoes",
        "custeio_simplificado_tarifas": "menu.configuracoes",
        "user_management": "menu.configuracoes",
    }

    #: Um ícone por menu da barra lateral. Pedido do Paulo (10-10-2026): com o
    #: logótipo do iX no IMOS IX viu que os menus se encontram mais depressa.
    #: SVG no estilo dos botões (bege e castanho, legíveis também na linha
    #: selecionada); o IMOS IX leva o logótipo do iX.
    _ICONES_NAV = {
        "inicio": "nav_inicio.svg",
        "ajuda": "ajuda.svg",
        "orcamentos": "nav_orcamentos.svg",
        "orcamentos_dashboard": "nav_dashboard.svg",
        "custeio_auditoria": "nav_auditoria.svg",
        "arquivo_v2": "nav_arquivo.svg",
        "materias_primas": "nav_materias_primas.svg",
        "pesquisa_ia": "nav_pesquisa_ia.svg",
        "clientes": "nav_clientes.svg",
        "producao": "nav_producao.svg",
        "encomendas_phc": "nav_encomendas.svg",
        "ponto_situacao": "nav_ponto_situacao.svg",
        "ocorrencias": "nav_ocorrencias.svg",
        "imos_ix": "imos_ix.png",
        "registo_horas": "nav_registo_horas.svg",
        "configuracoes": "nav_configuracoes.svg",
    }

    logout_requested = Signal()

    def __init__(self, authenticated_user: User | None = None) -> None:
        super().__init__()

        self.authenticated_user = authenticated_user
        self._permissions = self._load_permissions()

        self.setWindowTitle(_titulo_da_janela())
        self.resize(1100, 720)

        central_widget = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        header_layout = QHBoxLayout()

        # Toggle to hide/show the left navigation menu (phase 8V.2): purely
        # visual; the page stack (and the current selection) is untouched.
        self.toggle_sidebar_button = QPushButton()
        self.toggle_sidebar_button.setObjectName("toggleSidebarButton")
        self.toggle_sidebar_button.setFixedSize(36, 32)
        self.toggle_sidebar_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowLeft)
        )
        self.toggle_sidebar_button.setAccessibleName("Ocultar menu principal")
        self.toggle_sidebar_button.setToolTip("Ocultar menu")
        self.toggle_sidebar_button.clicked.connect(self.toggle_sidebar)

        title = QLabel("Martelo Or\u00e7amentos V3")
        title.setObjectName("mainTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        # Etiqueta bem vis\u00edvel quando n\u00e3o se est\u00e1 na base de produ\u00e7\u00e3o: \u00e9 o que
        # evita passar a tarde a mexer na beta a pensar que \u00e9 o V3 do dia a dia.
        self.ambiente_label = QLabel(_ambiente_e_base())
        self.ambiente_label.setObjectName("ambienteLabel")
        self.ambiente_label.setVisible(bool(self.ambiente_label.text()))
        self.ambiente_label.setToolTip(
            "Base de dados a que este Martelo est\u00e1 ligado."
        )
        self.ambiente_label.setStyleSheet(
            "QLabel#ambienteLabel {"
            f" background: {tema.CASTANHO_ESCURO}; color: white;"
            " border-radius: 4px; padding: 3px 10px; font-weight: bold; }"
        )

        # O nome de quem está a trabalhar é também o sítio onde se mexe na
        # própria conta — como na maioria das aplicações. Assim não é preciso
        # um botão à parte sempre à vista para uma coisa que se faz uma vez, e
        # continua ao alcance de toda a gente (as Configurações só o
        # administrador as vê).
        self.user_button = QPushButton(f"{self._format_user_info()}  ▾")
        self.user_button.setObjectName("authenticatedUserInfo")
        self.user_button.setFlat(True)
        self.user_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.user_button.setToolTip("A sua conta — mudar a palavra-passe.")
        # Sem moldura, para continuar a ler-se como o rótulo que era; o ▾ e a
        # mão do rato é que dizem que ali se carrega.
        self.user_button.setStyleSheet(
            "QPushButton#authenticatedUserInfo {"
            " border: none; background: transparent; padding: 2px 6px; }"
            "QPushButton#authenticatedUserInfo:hover { text-decoration: underline; }"
        )
        self.user_button.clicked.connect(self._abrir_menu_conta)

        self.reportar_button = QPushButton("Reportar problema")
        self.reportar_button.setObjectName("reportarProblemaButton")
        self.reportar_button.setToolTip(
            "Enviar o que estava a fazer e o registo das últimas ações, para "
            "ser mais fácil perceber o que correu mal"
        )
        self.reportar_button.clicked.connect(self.abrir_reportar_problema)

        logout_button = QPushButton("Sair")
        logout_button.setObjectName("logoutButton")
        logout_button.clicked.connect(self.request_logout)

        header_layout.addWidget(self.toggle_sidebar_button)
        header_layout.addWidget(title)
        header_layout.addWidget(self.ambiente_label)
        header_layout.addStretch(1)
        # Sem stretch: fica do tamanho do nome, encostado aos outros botões,
        # como o rótulo alinhado à direita que era antes.
        header_layout.addWidget(self.user_button)
        header_layout.addWidget(self.reportar_button)
        from PySide6.QtWidgets import QApplication
        self.tema_button = QPushButton()
        self.tema_button.setToolTip("Alternar entre o tema claro e o escuro neste computador.")
        def escolher_tema(_checked=False):
            app = QApplication.instance()
            escuro = not app.property("marteloEscuro")
            tema.aplicar_aparencia(app, escuro, guardar=True)
            atualizar_tema()
        def atualizar_tema():
            escuro = QApplication.instance().property("marteloEscuro")
            self.tema_button.setText("Tema claro" if escuro else "Tema escuro")
            self.nav_tree.setStyleSheet(tema.estilo_navegacao(escuro))
        self.tema_button.clicked.connect(escolher_tema)
        header_layout.addWidget(self.tema_button)
        header_layout.addWidget(logout_button)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(16)

        self.sidebar = QFrame()
        self.sidebar.setFrameShape(QFrame.Shape.StyledPanel)
        self.sidebar.setFixedWidth(180)
        self._sidebar_visivel = True
        sidebar = self.sidebar

        sidebar_layout = QVBoxLayout()
        sidebar_layout.setContentsMargins(10, 10, 10, 10)
        sidebar_layout.setSpacing(8)

        self.nav_tree = QTreeWidget()
        self.nav_tree.setObjectName("navTree")
        self.nav_tree.setHeaderHidden(True)
        self.nav_tree.setIndentation(14)
        atualizar_tema()
        self.nav_tree.itemClicked.connect(self._on_nav_item_clicked)

        self._nav_items: dict[str, QTreeWidgetItem] = {}

        def _criar_item(texto: str, page_name: str, parent=None) -> QTreeWidgetItem:
            item = QTreeWidgetItem([texto])
            item.setData(0, Qt.ItemDataRole.UserRole, page_name)
            if parent is None:
                self.nav_tree.addTopLevelItem(item)
            else:
                parent.addChild(item)
            self._nav_items[page_name] = item
            return item

        _criar_item("In\u00edcio", "inicio")
        _criar_item("Ajuda", "ajuda")
        item_orcamentos = _criar_item("Or\u00e7amentos", "orcamentos")
        _criar_item("Dashboard", "orcamentos_dashboard", parent=item_orcamentos)
        _criar_item("Auditoria de Custeio", "custeio_auditoria", parent=item_orcamentos)
        _criar_item("Arquivo V2", "arquivo_v2", parent=item_orcamentos)
        _criar_item("Mat\u00e9rias-Primas", "materias_primas", parent=item_orcamentos)
        _criar_item("Pesquisa IA", "pesquisa_ia", parent=item_orcamentos)
        _criar_item("Clientes", "clientes")
        item_producao = _criar_item("Produção", "producao")
        _criar_item("Encomendas PHC", "encomendas_phc", parent=item_producao)
        _criar_item("Ponto Situa\u00e7\u00e3o", "ponto_situacao", parent=item_producao)
        _criar_item("Ocorr\u00eancias", "ocorrencias", parent=item_producao)
        item_imos = _criar_item("IMOS IX", "imos_ix")
        item_imos.setToolTip(0, "Ferramentas do iX CAD neste PC (tradu\u00e7\u00f5es do iX)")
        _criar_item("Registo de Horas", "registo_horas")
        _criar_item("Configura\u00e7\u00f5es", "configuracoes")
        self._aplicar_icones_navegacao()
        item_orcamentos.setExpanded(True)
        item_producao.setExpanded(True)
        self._apply_navigation_permissions()

        sidebar_layout.addWidget(self.nav_tree, stretch=1)
        sidebar.setLayout(sidebar_layout)

        self.pages = QStackedWidget()
        self._page_indexes: dict[str, int] = {}
        self._pages_by_name: dict[str, QWidget] = {}
        # Scroll area de cada página: páginas muito largas (ex.: items do
        # orçamento) ganham scrollbar em vez de forçarem a janela maximizada a
        # crescer para fora do ecrã.
        self._page_containers: dict[str, QScrollArea] = {}
        self.orcamentos_page = OrcamentosPage(
            on_open_orcamento=self.open_orcamento_detail,
        )
        self.ajuda_page = AjudaPage()
        self.inicio_page = InicioPage(
            on_open_orcamentos=lambda: self.show_page("orcamentos"),
            on_open_producao=lambda: self.show_page("producao"),
            on_open_auditoria=self._open_catalogo_auditoria,
            on_open_orcamento=self.open_orcamento_detail,
        )
        self.orcamentos_dashboard_page = InicioPage(
            on_open_orcamentos=lambda: self.show_page("orcamentos"),
            on_open_auditoria=self._open_catalogo_auditoria,
            on_open_orcamento=self.open_orcamento_detail,
            titulo="Dashboard de Orçamentos",
            incluir_producao=False,
        )
        self.custeio_auditoria_page = CusteioAuditoriaPage(
            on_open_orcamento=self._open_custeio_auditoria_item,
            on_navegar_menu=self.navegar_para_resolver,
        )
        self.arquivo_v2_page = ArquivoV2Page()
        self.def_pecas_page = DefPecasPage(
            on_back=lambda: self.show_page("configuracoes")
        )
        self.materias_primas_page = MateriasPrimasPage()
        self.pesquisa_ia_page = PesquisaIAPage()
        self.caminhos_sistema_page = CaminhosSistemaPage(
            on_back=lambda: self.show_page("configuracoes")
        )
        self.ia_perfil_page = IaPerfilPage(
            on_back=lambda: self.show_page("configuracoes")
        )
        self.imos_ligacao_page = ImosLigacaoPage(
            on_back=lambda: self.show_page("configuracoes")
        )
        self.operacoes_maquinas_page = OperacoesMaquinasPage(
            on_back=lambda: self.show_page("configuracoes")
        )
        self.valueset_chaves_page = DefValuesetChavesPage(
            on_back=lambda: self.show_page("configuracoes")
        )
        self.valueset_modelos_page = DefValuesetModelosPage(
            on_back=lambda: self.show_page("configuracoes")
        )
        self.margens_padrao_page = MargensPadraoPage(
            on_back=lambda: self.show_page("configuracoes")
        )
        self.regras_quantidade_page = RegrasQuantidadePage(
            on_back=lambda: self.show_page("configuracoes")
        )
        self.biblioteca_modulos_page = BibliotecaModulosPage(
            on_back=lambda: self.show_page("configuracoes")
        )
        self.catalogo_auditoria_page = CatalogoAuditoriaPage(
            on_open_configuracao=self._open_catalogo_auditoria_item,
            on_back=lambda: self.show_page("configuracoes"),
        )
        self.custeio_simplificado_tarifas_page = CusteioSimplificadoTarifasPage(
            on_back=lambda: self.show_page("configuracoes")
        )
        self.clientes_page = ClientesPage()
        self.producao_page = ProducaoPage()
        self.encomendas_page = EncomendasPage()
        self.ponto_situacao_page = PontoSituacaoPage()
        self.ocorrencias_page = OcorrenciasPage()
        # Só se cria para quem tem o menu: sem ele, nem se lê a base.
        self.registo_horas_page = (
            RegistoHorasPage(
                user_id=self.authenticated_user.id if self.authenticated_user else None,
                nome=self.authenticated_user.nome if self.authenticated_user else "",
                email=self.authenticated_user.email if self.authenticated_user else "",
                admin=is_admin(self.authenticated_user),
            )
            if self._permissions.get("menu.registo_horas", False)
            else None
        )
        # Também só para quem tem o menu: mexe em ficheiros do iX deste PC.
        self.imos_ix_page = (
            ImosIxPage(
                user_id=self.authenticated_user.id if self.authenticated_user else None,
                admin=is_admin(self.authenticated_user),
            )
            if self._permissions.get("menu.imos_ix", False)
            else None
        )
        self.user_management_page = (
            UserManagementPage(on_back=lambda: self.show_page("configuracoes"))
            if is_admin(authenticated_user)
            else None
        )
        self.configuracoes_page = ConfiguracoesPage(
            on_open_def_pecas=lambda: self.show_page("pecas"),
            on_open_materias_primas=lambda: self.show_page("materias_primas"),
            on_open_caminhos_sistema=lambda: self.show_page("caminhos_sistema"),
            on_open_ia_perfil=self._open_ia_perfil,
            on_open_imos_ligacao=lambda: self.show_page("imos_ligacao"),
            on_open_operacoes_maquinas=lambda: self.show_page("operacoes_maquinas"),
            on_open_valueset_chaves=lambda: self.show_page("valueset_chaves"),
            on_open_valueset_modelos=lambda: self.show_page("valueset_modelos"),
            on_open_margens_padrao=self._open_margens_padrao,
            on_open_regras_quantidade=self._open_regras_quantidade,
            on_open_biblioteca_modulos=self._open_biblioteca_modulos,
            on_open_catalogo_auditoria=self._open_catalogo_auditoria,
            on_open_custeio_simplificado_tarifas=lambda: self.show_page("custeio_simplificado_tarifas"),
            on_open_user_management=(
                self._open_user_management if self.user_management_page is not None else None
            ),
        )
        self._add_page("inicio", self.inicio_page)
        self._add_page("ajuda", self.ajuda_page)
        self._add_page("orcamentos", self.orcamentos_page)
        self._add_page("orcamentos_dashboard", self.orcamentos_dashboard_page)
        self._add_page("custeio_auditoria", self.custeio_auditoria_page)
        self._add_page("arquivo_v2", self.arquivo_v2_page)
        self._add_page("pecas", self.def_pecas_page)
        self._add_page("materias_primas", self.materias_primas_page)
        self._add_page("pesquisa_ia", self.pesquisa_ia_page)
        self._add_page("caminhos_sistema", self.caminhos_sistema_page)
        self._add_page("ia_perfil", self.ia_perfil_page)
        self._add_page("imos_ligacao", self.imos_ligacao_page)
        self._add_page("operacoes_maquinas", self.operacoes_maquinas_page)
        self._add_page("valueset_chaves", self.valueset_chaves_page)
        self._add_page("valueset_modelos", self.valueset_modelos_page)
        self._add_page("margens_padrao", self.margens_padrao_page)
        self._add_page("regras_quantidade", self.regras_quantidade_page)
        self._add_page("biblioteca_modulos", self.biblioteca_modulos_page)
        self._add_page("catalogo_auditoria", self.catalogo_auditoria_page)
        self._add_page("custeio_simplificado_tarifas", self.custeio_simplificado_tarifas_page)
        self._add_page("clientes", self.clientes_page)
        self._add_page("producao", self.producao_page)
        self._add_page("encomendas_phc", self.encomendas_page)
        self._add_page("ponto_situacao", self.ponto_situacao_page)
        self._add_page("ocorrencias", self.ocorrencias_page)
        if self.imos_ix_page is not None:
            self._add_page("imos_ix", self.imos_ix_page)
        if self.registo_horas_page is not None:
            self._add_page("registo_horas", self.registo_horas_page)
        self._add_page("configuracoes", self.configuracoes_page)
        if self.user_management_page is not None:
            self._add_page("user_management", self.user_management_page)

        content_layout.addWidget(sidebar)
        content_layout.addWidget(self.pages, stretch=1)

        main_layout.addLayout(header_layout)
        main_layout.addWidget(self._criar_banner_retorno())
        main_layout.addLayout(content_layout, stretch=1)

        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)
        self._tempo_orcamento_tracker = OrcamentoTempoTracker(
            self,
            user_id=(
                self.authenticated_user.id
                if self.authenticated_user is not None
                else None
            ),
        )
        self._tempo_orcamento_tracker.tempoAtualizado.connect(
            self._atualizar_tempo_orcamento_visivel
        )
        # Tempo ativo no iMos e na Lista Material, por obra (só o admin o vê,
        # na Produção). Mede com o Martelo aberto, mesmo minimizado.
        self._tempo_programas_tracker = TempoProgramasTracker(
            self,
            user_id=(
                self.authenticated_user.id
                if self.authenticated_user is not None
                else None
            ),
        )
        # Aviso diário (dias úteis, a partir das 09h00) quando o PHC tem
        # clientes novos ou editados. Só para quem tem o menu Clientes.
        self._verificador_clientes_phc = VerificadorClientesPHC(
            self,
            user_id=(
                self.authenticated_user.id
                if self.authenticated_user is not None
                else None
            ),
            ativo=self._permissions.get("menu.clientes", False),
        )
        self._verificador_clientes_phc.clientes_atualizados.connect(
            self.clientes_page.carregar_phc
        )
        # Aviso diário com as obras que o PHC/Streamlit já finalizou ou
        # arquivou. Cada pessoa vê as suas: o estado é marcado por outros na
        # empresa e, sem isto, só chegava cá pelo botão do Ponto Situação.
        self._verificador_estados_phc = VerificadorEstadosPHC(
            self,
            user_id=(
                self.authenticated_user.id
                if self.authenticated_user is not None
                else None
            ),
            responsavel=self._primeiro_nome_do_utilizador(),
            ativo=self._permissions.get("menu.producao", False),
        )
        self._verificador_estados_phc.estados_atualizados.connect(
            self.producao_page.carregar_processos
        )
        # Aviso diário (9h00) das obras da pessoa já arquivadas (produzidas e
        # entregues) com a Lista Material Integrada por fechar: é altura de rever
        # tempos e preços e comparar com o orçamento.
        self._verificador_listas_arquivadas = VerificadorListasArquivadas(
            self,
            user_id=(
                self.authenticated_user.id
                if self.authenticated_user is not None
                else None
            ),
            responsavel=self._primeiro_nome_do_utilizador(),
            ativo=self._permissions.get("menu.producao", False),
        )
        # Aviso (de cinco em cinco minutos) quando o Escritório do Streamlit
        # tira do Desenho uma obra que no Martelo ainda está em Desenho:
        # propõe Produção, e o email ao cliente como no Gravar.
        self._verificador_escritorio = VerificadorEscritorioStreamlit(
            self,
            user_id=(
                self.authenticated_user.id
                if self.authenticated_user is not None
                else None
            ),
            responsavel=self._primeiro_nome_do_utilizador(),
            ativo=self._permissions.get("menu.producao", False),
        )
        self._verificador_escritorio.estados_atualizados.connect(
            self.producao_page.carregar_processos
        )
        self._verificador_escritorio.obras_em_producao.connect(
            self.producao_page.avisar_clientes_obras
        )
        # Resumo diário (dias úteis, 8h30) dos orçamentos parados da pessoa.
        # Só com o acesso «Assistente dos Orçamentos», que o admin dá.
        self._assistente_orcamentos = AssistenteOrcamentos(
            self,
            user_id=(
                self.authenticated_user.id
                if self.authenticated_user is not None
                else None
            ),
            nome=(
                self.authenticated_user.nome
                if self.authenticated_user is not None
                else ""
            ),
            username=(
                self.authenticated_user.username
                if self.authenticated_user is not None
                else ""
            ),
            ativo=self._permissions.get(PERMISSAO_ASSISTENTE_ORCAMENTOS, False)
            and self._permissions.get("menu.orcamentos", False),
            pagina_orcamentos=self.orcamentos_page,
            mostrar_pagina=self.show_page,
        )
        if self._assistente_orcamentos.ativo:
            self.orcamentos_page.ativar_assistente(self._assistente_orcamentos.abrir)
        # Aviso da manhã (dias úteis, a partir das 9h30, uma vez por dia neste
        # PC): há uma versão nova do Martelo no servidor? Só no Martelo
        # instalado; nunca instala sem a pessoa carregar no botão.
        self._aviso_atualizacao = AvisoAtualizacao(
            self,
            pode_fechar=self.pode_fechar_tudo,
            trabalho_aberto=self._trabalho_aberto,
        )
        # Novidades (19-11-2026): no 1.º arranque de uma versão nova, «O Martelo
        # foi atualizado — ver as novidades». Só no Martelo instalado.
        self._novidades_versao = NovidadesAposAtualizar(self)
        # Registo de Horas: lembrete dos dias por registar e envio do mês à
        # contabilidade (dia 2, 9h20). O administrador vê as folhas de todos
        # mas não regista horas: não recebe estes avisos.
        self._avisos_registo_horas = AvisosRegistoHoras(
            self,
            user_id=(
                self.authenticated_user.id
                if self.authenticated_user is not None
                else None
            ),
            nome=(
                self.authenticated_user.nome
                if self.authenticated_user is not None
                else ""
            ),
            email=(
                self.authenticated_user.email
                if self.authenticated_user is not None
                else ""
            ),
            ativo=self.registo_horas_page is not None
            and not is_admin(self.authenticated_user),
            abrir_dia=self._abrir_registo_horas,
        )
        # IMOS IX: uma vez por dia, se este PC tiver traduções do iX por
        # aplicar (Excel com linhas novas ou iX reinstalado). Só pergunta.
        self._aviso_traducoes_imos = AvisoTraducoesImos(
            self,
            ativo=self.imos_ix_page is not None,
            user_id=(
                self.authenticated_user.id
                if self.authenticated_user is not None
                else None
            ),
            abrir_menu=lambda: self.show_page("imos_ix"),
        )
        self.show_page("inicio")

    def _abrir_registo_horas(self, dia, editar: bool = False) -> None:
        """Os avisos do Registo de Horas levam a pessoa ao dia em causa."""
        if self.registo_horas_page is None:
            return
        self.show_page("registo_horas")
        self.registo_horas_page.mostrar_dia(dia, editar=editar)

    def _primeiro_nome_do_utilizador(self) -> str:
        """O nome por que as obras estão assinadas na coluna Responsável."""
        if self.authenticated_user is None or not self.authenticated_user.nome:
            return ""
        return self.authenticated_user.nome.split()[0]

    def _format_user_info(self) -> str:
        """Return display text for the authenticated user."""
        if self.authenticated_user is None:
            return "Utilizador: n/a"

        return (
            f"{self.authenticated_user.nome}\n"
            f"@{self.authenticated_user.username} | {self.authenticated_user.role}"
        )

    def _load_permissions(self) -> dict[str, bool]:
        """Load the authenticated account's menu visibility rules."""
        if is_admin(self.authenticated_user):
            return {key: True for key in PERMISSOES_EDITAVEIS}
        try:
            with SessionLocal() as session:
                return permissions_for_user(session, self.authenticated_user)
        except Exception:
            # Keeps the app usable during a first migration while still denying
            # technical configuration to normal users.
            return dict(DEFAULT_USER_PERMISSIONS)

    def _aplicar_icones_navegacao(self) -> None:
        """Põe em cada menu da barra lateral o seu ícone (``_ICONES_NAV``)."""
        self.nav_tree.setIconSize(QSize(18, 18))
        for pagina, ficheiro in self._ICONES_NAV.items():
            item = self._nav_items.get(pagina)
            if item is not None:
                item.setIcon(0, icone_menu(ficheiro))

    def _apply_navigation_permissions(self) -> None:
        """Hide menu entries that the current account cannot access."""
        nav_permissions = {
            "ajuda": "menu.ajuda",
            "orcamentos": "menu.orcamentos",
            "materias_primas": "menu.materias_primas",
            "pesquisa_ia": "menu.pesquisa_ia",
            "clientes": "menu.clientes",
            "producao": "menu.producao",
            "encomendas_phc": "menu.encomendas_phc",
            "ponto_situacao": "menu.ponto_situacao",
            "ocorrencias": "menu.producao",
            "imos_ix": "menu.imos_ix",
            "registo_horas": "menu.registo_horas",
            "configuracoes": "menu.configuracoes",
        }
        for page_name, permission_key in nav_permissions.items():
            item = self._nav_items.get(page_name)
            if item is not None:
                item.setHidden(not self._permissions.get(permission_key, False))

    def abrir_reportar_problema(self) -> None:
        """Open the problem report with the diary already packed."""
        from app.ui.dialogs.reportar_problema_dialog import ReportarProblemaDialog

        ReportarProblemaDialog(self).exec()

    def _abrir_menu_conta(self) -> None:
        """Menu da própria conta, ao clicar no nome lá em cima."""
        from PySide6.QtWidgets import QMenu

        menu = QMenu(self)
        menu.addAction(
            "Mudar a minha palavra-passe…", self.abrir_mudar_password
        )
        menu.exec(self.user_button.mapToGlobal(self.user_button.rect().bottomLeft()))

    def abrir_mudar_password(self) -> None:
        """Cada pessoa muda a sua palavra-passe, sem passar pelo administrador."""
        from PySide6.QtWidgets import QInputDialog, QLineEdit, QMessageBox

        from app.services.user_admin_service import mudar_a_minha_password

        nova, aceite = QInputDialog.getText(
            self,
            "Mudar a minha palavra-passe",
            "Nova palavra-passe (mínimo 6 caracteres):",
            QLineEdit.EchoMode.Password,
        )
        if not aceite:
            return

        repetida, aceite = QInputDialog.getText(
            self,
            "Mudar a minha palavra-passe",
            "Repita a nova palavra-passe:",
            QLineEdit.EchoMode.Password,
        )
        if not aceite:
            return
        if nova != repetida:
            QMessageBox.warning(
                self, "Palavra-passe", "As palavras-passe não coincidem."
            )
            return

        try:
            with SessionLocal() as session:
                mudar_a_minha_password(session, nova)
        except Exception as exc:  # noqa: BLE001 - a mensagem já vem escrita
            QMessageBox.warning(self, "Palavra-passe", str(exc))
            return

        # Se o login está memorizado neste PC, passa a ser com a nova — senão,
        # amanhã o Martelo tentava entrar sozinho com a antiga.
        from app.core import login_memorizado

        username = getattr(self.authenticated_user, "username", "") or ""
        if login_memorizado.e_de(username):
            login_memorizado.gravar(username, nova)

        QMessageBox.information(
            self,
            "Palavra-passe",
            "Palavra-passe alterada. É esta que vai usar da próxima vez que entrar.",
        )

    def request_logout(self) -> None:
        """Emit a logout request."""
        self.logout_requested.emit()

    def toggle_sidebar(self) -> None:
        """Hide/show the left navigation menu (phase 8V.2).

        Purely visual: the page stack and the current page stay as they are, so
        navigation state is preserved when the menu is shown again. A tracked
        flag (not isVisible) drives the toggle so it works regardless of whether
        the window is currently shown.
        """
        self._sidebar_visivel = not self._sidebar_visivel
        self.sidebar.setVisible(self._sidebar_visivel)
        self.toggle_sidebar_button.setIcon(
            self.style().standardIcon(
                QStyle.StandardPixmap.SP_ArrowLeft
                if self._sidebar_visivel
                else QStyle.StandardPixmap.SP_ArrowRight
            )
        )
        self.toggle_sidebar_button.setAccessibleName(
            "Ocultar menu principal"
            if self._sidebar_visivel
            else "Mostrar menu principal"
        )
        self.toggle_sidebar_button.setToolTip(
            "Ocultar menu" if self._sidebar_visivel else "Mostrar menu"
        )

    def _open_ia_perfil(self) -> None:
        """Open the signed-in user's AI profile with fresh data."""
        self.ia_perfil_page.carregar()
        self.show_page("ia_perfil")

    def _open_margens_padrao(self) -> None:
        """Open the default margins page with fresh data."""
        self.margens_padrao_page.carregar()
        self.show_page("margens_padrao")

    def _open_regras_quantidade(self) -> None:
        """Open the quantity rules page with fresh data."""
        self.regras_quantidade_page.carregar()
        self.show_page("regras_quantidade")

    def _open_biblioteca_modulos(self) -> None:
        """Open the module library page with fresh data."""
        self.biblioteca_modulos_page.carregar()
        self.show_page("biblioteca_modulos")

    def _open_catalogo_auditoria(self) -> None:
        """Open the read-only catalog audit with fresh results."""
        self.catalogo_auditoria_page.carregar()
        self.show_page("catalogo_auditoria")

    def _open_user_management(self) -> None:
        """Open and refresh administrator-only account management."""
        if self.user_management_page is None:
            return
        self.user_management_page.carregar()
        self.show_page("user_management")

    def _open_catalogo_auditoria_item(self, item) -> None:
        """Navigate from an audit finding to its responsible configuration."""
        tipo = item.navegacao_tipo
        alvo_id = item.navegacao_id
        if tipo == "PECA":
            self.show_page("pecas")
            self.def_pecas_page.abrir_peca_por_id(alvo_id)
        elif tipo == "OPERACAO":
            self.show_page("operacoes_maquinas")
            self.operacoes_maquinas_page.abrir_operacao_por_id(alvo_id)
        elif tipo == "REGRA":
            self.show_page("regras_quantidade")
            self.regras_quantidade_page.selecionar_regra_por_id(alvo_id)
        elif tipo == "VALUESET_MODELO":
            self.show_page("valueset_modelos")
            self.valueset_modelos_page.abrir_modelo_por_id(alvo_id)
        elif tipo == "MODULO":
            self.show_page("biblioteca_modulos")
            self.biblioteca_modulos_page.selecionar_modulo_por_id(alvo_id)

    def _embrulhar_pagina(self, page: QWidget) -> QScrollArea:
        """Wrap one page in a scroll area so its minimum size never forces the
        (maximized) window to grow beyond the screen; oversized content gets a
        scrollbar instead of ending up unreachable off-screen."""
        container = QScrollArea()
        container.setWidgetResizable(True)
        container.setFrameShape(QFrame.Shape.NoFrame)
        container.setWidget(page)
        return container

    def _add_page(self, name: str, page: QWidget) -> None:
        """Add a page to the central workspace."""
        # Os ícones dos botões saem do TEXTO de cada um (ver app/ui/icones.py).
        # Fazer-se aqui, uma vez por página, é o que garante que a mesma ação
        # tem a mesma cara em todo o programa — pô-los à mão em quase 400
        # botões dava resultados diferentes conforme quem os fizesse, e os
        # botões que nascessem depois ficavam de fora.
        decorar_botoes(*page.findChildren(QPushButton))
        container = self._embrulhar_pagina(page)
        self._pages_by_name[name] = page
        self._page_containers[name] = container
        self._page_indexes[name] = self.pages.addWidget(container)

    # Texto do banner de retorno, por página de origem.
    _ROTULO_RETORNO = {
        "orcamento_detail": "A resolver um problema do custeio — podes voltar quando terminares.",
        "custeio_auditoria": "A resolver um problema da Auditoria de Custeio — podes voltar quando terminares.",
    }

    def _criar_banner_retorno(self) -> QWidget:
        """Barra de "voltar" mostrada quando o assistente envia para outro menu.

        Sem isto, ao saltar para Matérias-Primas/Máquinas o utilizador ficava
        sem forma de regressar ao custeio onde estava.
        """
        self._retorno_resolver: str | None = None
        self._retorno_banner = QFrame()
        self._retorno_banner.setStyleSheet(
            f"QFrame {{ background: {tema.OCRE_SUAVE};"
            f" border: 1px solid {tema.CASTANHO_MEDIO}; border-radius: 6px; }}"
        )
        lay = QHBoxLayout(self._retorno_banner)
        lay.setContentsMargins(12, 6, 12, 6)
        self._retorno_label = QLabel("")
        self._retorno_label.setStyleSheet(
            f"color: {tema.OCRE_ESCURO}; font-weight: bold; background: transparent; border: none;"
        )
        voltar = QPushButton("← Voltar")
        voltar.setToolTip("Voltar ao ecrã onde estavas antes de vir resolver o problema.")
        voltar.clicked.connect(self._voltar_resolver)
        lay.addWidget(self._retorno_label, stretch=1)
        lay.addWidget(voltar)
        self._retorno_banner.setVisible(False)
        return self._retorno_banner

    def _pagina_atual_nome(self) -> str | None:
        indice = self.pages.currentIndex()
        for nome, idx in self._page_indexes.items():
            if idx == indice:
                return nome
        return None

    def navegar_para_resolver(
        self, pagina_destino: str, alvo: str | None = None, ao_escolher=None
    ) -> None:
        """Vai para um menu de resolução guardando de onde veio (para poder voltar).

        ``alvo`` (Fase 3B) destaca o campo/linha exato no destino (ex.: a Ref LE
        na página Matérias-Primas). ``ao_escolher`` (Fase 3B) ativa o "modo
        resolução": duplo-clique numa matéria-prima aplica-a à linha e volta.
        """
        origem = self._pagina_atual_nome()
        if origem is not None and origem != pagina_destino:
            self._retorno_resolver = origem
            self._retorno_label.setText(
                self._ROTULO_RETORNO.get(
                    origem, "A resolver um problema do orçamento — podes voltar quando terminares."
                )
            )
            self._retorno_banner.setVisible(True)
        self.show_page(pagina_destino)
        if pagina_destino == "materias_primas" and hasattr(self, "materias_primas_page"):
            # Destacar a matéria-prima exata (3B).
            if alvo:
                self.materias_primas_page.focar_materia_prima(alvo)
            # Modo resolução: duplo-clique aplica à linha e volta ao custeio.
            if ao_escolher is not None:
                def _resolver(materia) -> None:
                    ao_escolher(materia)
                    self._voltar_resolver()
                self.materias_primas_page.entrar_modo_resolucao(_resolver)
            else:
                self.materias_primas_page.sair_modo_resolucao()
        elif (
            pagina_destino == "operacoes_maquinas"
            and alvo
            and hasattr(self, "operacoes_maquinas_page")
        ):
            # Destacar a máquina relevante pela categoria do erro (3B).
            self.operacoes_maquinas_page.focar_maquina(alvo)

    def _voltar_resolver(self) -> None:
        destino = self._retorno_resolver
        self._retorno_resolver = None
        self._retorno_banner.setVisible(False)
        if hasattr(self, "materias_primas_page"):
            self.materias_primas_page.sair_modo_resolucao()
        if destino is not None:
            self.show_page(destino)

    def _esconder_banner_retorno(self) -> None:
        """Esconde o banner quando o utilizador navega manualmente para outro lado."""
        self._retorno_resolver = None
        if getattr(self, "_retorno_banner", None) is not None:
            self._retorno_banner.setVisible(False)
        if hasattr(self, "materias_primas_page"):
            self.materias_primas_page.sair_modo_resolucao()

    def show_page(self, name: str) -> None:
        """Show one central workspace page."""
        permission_key = self._PAGE_PERMISSION.get(name)
        if permission_key is not None and not self._permissions.get(permission_key, False):
            return
        atual = self._pagina_atual()
        pagina_nova = self._pages_by_name.get(name)
        pode_sair = getattr(atual, "pode_sair", None)
        if atual is not pagina_nova and callable(pode_sair) and not pode_sair():
            # Alterações por gravar e o utilizador escolheu Cancelar.
            self._destacar_nav(self._nome_da_pagina(atual))
            return
        if name == "inicio" and hasattr(self, "inicio_page"):
            self.inicio_page.carregar()
        elif name == "orcamentos_dashboard" and hasattr(self, "orcamentos_dashboard_page"):
            self.orcamentos_dashboard_page.carregar()
        elif name == "custeio_auditoria" and hasattr(self, "custeio_auditoria_page"):
            self.custeio_auditoria_page.carregar()
        elif name == "arquivo_v2" and hasattr(self, "arquivo_v2_page"):
            self.arquivo_v2_page.carregar()
        elif name == "registo_horas" and getattr(self, "registo_horas_page", None) is not None:
            self.registo_horas_page.carregar()
        elif name == "imos_ix" and getattr(self, "imos_ix_page", None) is not None:
            self.imos_ix_page.carregar()
        if name not in self._page_indexes:
            return
        page_index = self._page_indexes[name]
        self.pages.setCurrentIndex(page_index)
        self._sincronizar_tempo_orcamento(name)
        self._destacar_nav(name)
        # Diário: saber em que menu a pessoa estava explica metade dos erros.
        diario_bordo.definir_menu(name)
        diario_bordo.registar_acao("Abriu o menu", name)

    def _sincronizar_tempo_orcamento(self, pagina: str) -> None:
        """Count time only while a concrete budget detail is the current page."""
        tracker = getattr(self, "_tempo_orcamento_tracker", None)
        if tracker is None:
            return
        versao_id = None
        if pagina == "orcamento_detail":
            detalhe = self._pages_by_name.get("orcamento_detail")
            if isinstance(detalhe, OrcamentoDetailPage):
                versao_id = detalhe.orcamento.orcamento_versao_id
        tracker.definir_orcamento(versao_id)

    def _atualizar_tempo_orcamento_visivel(
        self, orcamento_versao_id: int, total_segundos: int
    ) -> None:
        detalhe = self._pages_by_name.get("orcamento_detail")
        if isinstance(detalhe, OrcamentoDetailPage):
            detalhe.atualizar_tempo_ativo(
                orcamento_versao_id, total_segundos
            )

    def _nome_da_pagina(self, pagina) -> str:
        for nome, widget in self._pages_by_name.items():
            if widget is pagina:
                return nome
        return ""

    def _pagina_atual(self) -> QWidget | None:
        """A página que está à frente.

        Cada página vive dentro de uma ``QScrollArea`` (ver ``_embrulhar_pagina``):
        perguntar o ``pode_sair`` ao ``currentWidget()`` era perguntá-lo à caixa
        de deslocamento, que não o tem — e o «Quer gravar?» ao mudar de menu ou
        ao fechar o Martelo nunca aparecia (de 17-09 a 01-10-2026).
        """
        atual = self.pages.currentWidget()
        if isinstance(atual, QScrollArea):
            return atual.widget()
        return atual

    def pode_fechar_tudo(self) -> bool:
        """Antes de instalar uma versão nova: cada menu com alterações pergunta.

        Não só o que está à frente — quem carrega em «Atualizar agora…» está na
        Ajuda, e uma obra por gravar na Produção perdia-se sem aviso.
        """
        for pagina in list(self._pages_by_name.values()):
            pode_sair = getattr(pagina, "pode_sair", None)
            if callable(pode_sair) and not pode_sair():
                return False
        return True

    def _trabalho_aberto(self) -> str:
        """Para o aviso de versão nova: «no orçamento 260954_01», se for o caso."""
        pagina = self._pagina_atual()
        if isinstance(pagina, OrcamentoDetailPage):
            return f"no orçamento {pagina.orcamento.codigo_versao}"
        return ""

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        pode_sair = getattr(self._pagina_atual(), "pode_sair", None)
        if callable(pode_sair) and not pode_sair():
            event.ignore()
            return
        # As Listas Material Integradas abrem em janelas próprias: fecham com o Martelo.
        fechar_listas = getattr(getattr(self, "producao_page", None), "fechar_listas_integradas", None)
        if callable(fechar_listas) and not fechar_listas():
            event.ignore()
            return
        # As janelas «Configurar 3D» também são independentes (só existem se foram abertas).
        import sys  # noqa: PLC0415

        passos = sys.modules.get("app.ui.dialogs.orcamento_passos_dialog")
        if passos is not None and not passos.fechar_janelas_passos():
            event.ignore()
            return
        for nome in ("_tempo_orcamento_tracker", "_tempo_programas_tracker"):
            tracker = getattr(self, nome, None)
            if tracker is not None:
                tracker.encerrar()
        parar_relogios(self)
        super().closeEvent(event)

    def _destacar_nav(self, name: str) -> None:
        """Realça o botão da sidebar correspondente à página atual."""
        item = self._nav_items.get(name)
        if item is None:
            grupo = self._NAV_POR_PAGINA.get(name, "configuracoes")
            item = self._nav_items.get(grupo)
        if item is not None:
            self.nav_tree.setCurrentItem(item)

    def _on_nav_item_clicked(self, item: QTreeWidgetItem, _column: int = 0) -> None:
        page_name = item.data(0, Qt.ItemDataRole.UserRole)
        if page_name:
            # Navegação manual pela sidebar cancela o "voltar" pendente.
            self._esconder_banner_retorno()
            self.show_page(page_name)

    def open_orcamento_detail(self, orcamento: OrcamentoResumo) -> None:
        """Open the detail page for a selected budget."""
        detail_page = OrcamentoDetailPage(
            orcamento,
            on_back=lambda: self.show_page("orcamentos"),
            on_open_custeio_auditoria=self._open_custeio_auditoria_contexto,
            on_navegar_menu=self.navegar_para_resolver,
        )
        self._replace_page("orcamento_detail", detail_page)
        self.show_page("orcamento_detail")

    def _open_custeio_auditoria_contexto(self, ocorrencia=None) -> None:
        """Open the global costing audit focused on the supervisor finding."""
        self.show_page("custeio_auditoria")
        self.custeio_auditoria_page.focar_ocorrencia(ocorrencia)

    def _open_custeio_auditoria_item(self, ocorrencia) -> None:
        """Open the budget version referenced by a financial audit finding."""
        try:
            with SessionLocal() as session:
                orcamentos = OrcamentoService(session).list_orcamentos()
        except SQLAlchemyError:
            return
        orcamento = next(
            (item for item in orcamentos
             if item.orcamento_versao_id == ocorrencia.orcamento_versao_id),
            None,
        )
        if orcamento is not None:
            self.open_orcamento_detail(orcamento)
            detail = self._pages_by_name.get("orcamento_detail")
            if isinstance(detail, OrcamentoDetailPage):
                detail.abrir_item_custeio_por_id(
                    ocorrencia.orcamento_item_id,
                    getattr(ocorrencia, "linha_id", None),
                )

    def _replace_page(self, name: str, page: QWidget) -> None:
        """Replace a named page in the central workspace."""
        old_container = self._page_containers.get(name)
        if old_container is not None:
            self.pages.removeWidget(old_container)
            old_container.deleteLater()

        container = self._embrulhar_pagina(page)
        self._pages_by_name[name] = page
        self._page_containers[name] = container
        self.pages.addWidget(container)
        self._rebuild_page_indexes()

    def _rebuild_page_indexes(self) -> None:
        """Rebuild page indexes after adding or removing widgets."""
        self._page_indexes = {
            name: self.pages.indexOf(container)
            for name, container in self._page_containers.items()
        }

    def _create_text_page(self, text: str) -> QWidget:
        """Create a simple placeholder page."""
        page = QFrame()
        page.setFrameShape(QFrame.Shape.StyledPanel)

        layout = QVBoxLayout()
        label = QLabel(text)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(label)
        page.setLayout(layout)

        return page
