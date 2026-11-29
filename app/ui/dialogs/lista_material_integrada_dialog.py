"""Produção › Funções › «Lista Material Integrada (ensaio)…» (F0, 2.ª parte, 28-11-2026).

A lista de peças da obra lida da base do iMos e trabalhada dentro do Martelo, sem Excel.
Nesta fase de ensaio grava num ficheiro na subpasta ``Lista_Material_Integrada`` da obra
(não mexe na Lista Material Excel nem na base de dados do Martelo). Regras e decisões:
``docs/39_lista_material_integrada_estudo.md``; lógica: ``lista_material_integrada_service``.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import QBrush, QColor, QDesktopServices, QFont, QGuiApplication, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton, QSplitter, QTableWidget,
    QTableWidgetItem, QTabWidget, QTextEdit, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
    QStyledItemDelegate, QWidget,
)

from app.services import lista_corte_imos_base_service as base_imos
from app.services import lista_material_integrada_service as lmi
from app.ui.helpers.tabela_copiavel import copiar_selecao
from app.ui.widgets.colagem_desenho import (
    ColagemDesenho, ContornoPeca, exportar_pdf_colagens, instrucao,
)
from app.ui.widgets.combo_sem_scroll import ComboSemScroll, SpinDuploSemScroll
from app.services import lista_material_integrada_export as exportar
from app.ui.icones import decorar_botoes, icone
from app.ui.widgets.lista_material_extras import (
    ExportarDialog, FerragemExtraDialog, LinhaFases, PreferenciasDialog,
    PreVisualizacaoArtigoDialog, dica_imagem, icone_simbolo, menu_de_cores, pixmap_textura,
)
from app.ui.widgets.tabela_lista_material import (
    FiltroColunaDialog, OrdemPecasDialog, PesquisarSubstituirDialog, TabelaPecas,
)

COR_EDITADA = QColor("#FFF2B3")    # mudada por quem faz a lista
COR_DO_IMOS = QColor("#CDEFEA")    # atualizada sozinha na última leitura do iMos
COR_NOVA = QColor("#DFF5D8")       # linha que entrou na última leitura
COR_SAIU = QColor("#9AA0A6")       # texto das linhas que saíram ou foram apagadas
COR_AVISO = QColor("#C0392B")
COR_CALCULADA = QColor("#ECEFF1")  # colunas calculadas (não se escreve nelas)
COR_ESPESSURA = QColor("#F8C471")  # material com espessura diferente da Esp do iMos
CORES_GRAVIDADE = {"erro": "#C0392B", "aviso": "#B9770E", "info": "#2471A3"}
# Cores de preenchimento à escolha (botão direito › Cor de preenchimento).
CORES_PREENCHIMENTO: tuple[tuple[str, str], ...] = (
    ("Amarelo", "#FFE066"), ("Verde", "#B8E994"), ("Azul", "#A9CCE3"),
    ("Laranja", "#F8C471"), ("Vermelho", "#F5B7B1"), ("Lilás", "#D7BDE2"),
    ("Cinzento", "#D5D8DC"),
)
MAX_DESFAZER = 50


class TipoLacagemDelegate(QStyledItemDelegate):
    """A coluna Tipo_Lacagem das Peças escolhe-se numa lista (pode escrever outro)."""

    def createEditor(self, parent, _opcao, _indice):  # noqa: N802
        combo = ComboSemScroll(parent)
        combo.setEditable(True)
        combo.addItems(list(lmi.TIPOS_LACAGEM))
        combo.setToolTip("Tipo de lacagem desta peça (ou escreva outro).")
        return combo

    def setEditorData(self, editor, indice):  # noqa: N802
        editor.setCurrentText(str(indice.data() or ""))

    def setModelData(self, editor, modelo, indice):  # noqa: N802
        modelo.setData(indice, editor.currentText().strip())


class FusaoDialog(QDialog):
    """O que mudou no iMos desde a última importação e a escolha dos conflitos."""

    def __init__(self, resultado: lmi.ResultadoFusao, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Atualizar do iMos sem perder o trabalho")
        self.resize(900, 520)
        self.resultado = resultado
        self.combos: dict[tuple[int, str], QComboBox] = {}
        layout = QVBoxLayout(self)
        r = resultado
        resumo = QLabel(
            f"<b>O desenho mudou no iMos.</b> O trabalho feito na lista fica.<br>"
            f"• {len(r.atualizadas)} célula(s) que só o iMos mudou: atualizam sozinhas "
            f"(ficam a verde-água).<br>"
            f"• {r.mantidas} célula(s) editada(s) na lista que o iMos não mexeu: ficam.<br>"
            f"• {len(r.novas)} linha(s) nova(s) (a verde) · {len(r.saidas)} linha(s) que "
            f"saíram do iMos (ficam riscadas, para confirmar).<br>"
            f"• <b>{len(r.conflitos)} conflito(s)</b>: a lista e o iMos mudaram a mesma "
            f"célula. Escolha qual fica."
        )
        resumo.setWordWrap(True)
        layout.addWidget(resumo)
        tabela = QTableWidget(len(r.conflitos), 6)
        tabela.setHorizontalHeaderLabels(
            ["ID", "Descrição", "Coluna", "Na lista (o meu)", "No iMos", "Fica"]
        )
        tabela.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for i, c in enumerate(r.conflitos):
            for j, texto in enumerate(
                [str(c.id_linha), c.descricao, c.coluna or "(linha inteira)", c.meu, c.imos]
            ):
                tabela.setItem(i, j, QTableWidgetItem(texto))
            combo = ComboSemScroll()
            combo.addItem("o meu", "meu")
            combo.addItem("o do iMos" if c.coluna else "apagar a linha", "imos")
            combo.setToolTip("O valor que fica nesta célula depois de atualizar.")
            tabela.setCellWidget(i, 5, combo)
            self.combos[(c.id_linha, c.coluna)] = combo
        tabela.setVisible(bool(r.conflitos))
        layout.addWidget(tabela, 1)
        botoes_todos = QHBoxLayout()
        todos_meu = QPushButton("Todos: o meu")
        todos_meu.setToolTip("Escolher «o meu» em todos os conflitos.")
        todos_imos = QPushButton("Todos: o do iMos")
        todos_imos.setToolTip("Escolher o valor do iMos em todos os conflitos.")
        todos_meu.clicked.connect(lambda: self._todos(0))
        todos_imos.clicked.connect(lambda: self._todos(1))
        for b in (todos_meu, todos_imos):
            b.setVisible(bool(r.conflitos))
            botoes_todos.addWidget(b)
        botoes_todos.addStretch(1)
        layout.addLayout(botoes_todos)
        caixa = QDialogButtonBox()
        aplicar = caixa.addButton("Aplicar", QDialogButtonBox.ButtonRole.AcceptRole)
        aplicar.setToolTip("Atualizar a lista com o iMos, com as escolhas feitas.")
        cancelar = caixa.addButton("Agora não", QDialogButtonBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Fica tudo como estava; pode atualizar mais tarde.")
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)
        layout.addWidget(caixa)
        self.status_label = QLabel("Escolha os conflitos e carregue em Aplicar.")
        layout.addWidget(self.status_label)

    def _todos(self, indice: int) -> None:
        for combo in self.combos.values():
            combo.setCurrentIndex(indice)

    def escolhas(self) -> dict[tuple[int, str], str]:
        return {k: c.currentData() for k, c in self.combos.items()}


class ListaMaterialIntegradaDialog(QDialog):
    """A lista de trabalho de uma obra: peças, colagens, avisos e histórico."""

    def __init__(
        self, *, obra: str, pasta_obra: Path, cfg_imos, pasta_imorder: str = "",
        cabecalho: dict | None = None, parent=None, enviar_cutrite=None,
    ) -> None:
        super().__init__(parent)
        self.obra = obra
        self.pasta_obra = Path(pasta_obra)
        self.cfg_imos = cfg_imos
        self.pasta_imorder = Path(pasta_imorder) if pasta_imorder else None
        self.cabecalho_obra = dict(cabecalho or {})
        self.caminho = lmi.ficheiro_da_lista(self.pasta_obra, obra)
        self.lista: dict | None = None
        self.so_ver = False
        self.alterada = False
        self._a_encher = False
        self.ordem: list[str] = list(lmi.ORDEM_PADRAO)
        self._filtros: dict[str, set[str]] = {}
        self._desfazer: list[str] = []
        self._refazer: list[str] = []
        self._imagens: dict[str, list[Path]] | None = None
        self._contornos: dict | None = None
        self._aprovados: set[tuple[str, str]] = set()
        self._refs_orla: dict[tuple[str, str], list[str]] = {}
        self._conjuntos: list[lmi.Conjunto] = []
        self.prefs: dict = dict(lmi.PREFERENCIAS_PADRAO)
        self._materiais: dict[str, dict] = {}
        self._placas: dict[str, dict] = {}
        self._aviso_woodstore = ""
        self._revisao: list[lmi.Aviso] = []
        self._enviar_cutrite = enviar_cutrite
        self._ferragens_lidas: list[dict] | None = None
        self._mp_materiais: dict[str, dict] = {}
        self._mp_refs: dict[str, dict] = {}
        self.setWindowTitle(f"Lista Material Integrada (ensaio) — {obra}")
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.resize(1500, 860)
        self._montar()

    # ---- montagem ---------------------------------------------------------

    def _montar(self) -> None:
        layout = QVBoxLayout(self)
        self.cabecalho = QLabel()
        self.cabecalho.setWordWrap(True)
        layout.addWidget(self.cabecalho)
        self.fases = LinhaFases()
        self.fases.fase_escolhida.connect(self._fase_escolhida)
        layout.addWidget(self.fases)
        linha_fase = QHBoxLayout()
        self.fase_texto = QLabel()
        linha_fase.addWidget(self.fase_texto)
        self.fase_botoes = {}
        for estado, texto, dica in (
            ("feita", "✓ Marcar feita", "Dar esta fase por feita."),
            ("curso", "● Em curso", "Começar a trabalhar nesta fase."),
            ("saltada", "⤼ Saltar", "Saltar esta fase (pede o motivo)."),
            ("por", "↺ Repor", "Voltar a pôr esta fase por fazer."),
        ):
            botao = QPushButton(texto)
            botao.setToolTip(dica)
            botao.clicked.connect(lambda _x=False, e=estado: self._marcar_fase(e))
            self.fase_botoes[estado] = botao
            linha_fase.addWidget(botao)
        dica_fases = QLabel("Pode saltar fases; quando uma fase precisa de outra, o Martelo só avisa.")
        dica_fases.setStyleSheet("color:#7F8C8D")
        linha_fase.addWidget(dica_fases)
        linha_fase.addStretch(1)
        layout.addLayout(linha_fase)

        barra = QHBoxLayout()
        self.atualizar_btn = QPushButton("Atualizar do iMos")
        self.atualizar_btn.setToolTip(
            "Ler outra vez a obra na base do iMos e juntar à lista SEM perder o que já foi "
            "editado: o que só o iMos mudou atualiza; o que só a lista mudou fica; quando os "
            "dois mudaram a mesma célula, escolhe qual fica."
        )
        self.gravar_btn = QPushButton("Gravar")
        self.gravar_btn.setToolTip(f"Gravar a lista em «{self.caminho}».")
        self.pdf_btn = QPushButton("PDF das colagens")
        self.pdf_btn.setToolTip(
            "PDF A4 ao alto para a fábrica: os conjuntos a colar, cada um com a tabela das "
            "peças (ID, descrição, medidas, CNC…) e o desenho à escala de como se colam."
        )
        self.exportar_btn = QPushButton("Exportar…")
        self.exportar_btn.setToolTip(
            "Escolher o que exportar: PDFs (peças, por artigo em A3, colagens, orlas, placas, "
            "lacagens) e o Excel no formato atual. A escolha fica memorizada para si."
        )
        self.cutrite_btn = QPushButton("Enviar Cut-Rite")
        self.cutrite_btn.setToolTip(
            "Gravar o Excel desta lista (LISTAGEM_CUT_RITE pela ordem do Cut-Rite) e enviá-lo para "
            "o CUT-RITE, como o botão CUT-RITE › Enviar da Produção. Usa o Nome Plano CUT-RITE "
            "da obra. O Revisor avisa antes se houver erros."
        )
        self.preferencias_btn = QPushButton("Preferências…")
        self.preferencias_btn.setToolTip(
            "As suas preferências para as listas: colunas à vista, ordem das peças, margens, "
            "regras do Revisor."
        )
        self.revisor_btn = QPushButton("● Revisor")
        self.revisor_btn.setToolTip(
            "O Revisor verifica a lista sempre que muda (medidas, material, espessura, orlas, "
            "CAM, notas por preencher, colagens…). Clique para ver os avisos."
        )
        self.pasta_btn = QPushButton("Abrir pasta")
        self.pasta_btn.setToolTip("Abrir a pasta onde a lista de ensaio é gravada.")
        self.ordenar_btn = QPushButton("Ordenar peças")
        self.ordenar_btn.setToolTip(
            "Pôr as linhas pela ordem da lista de descrições (como a LISTA_ORDENADA do "
            "Excel) e, dentro de cada descrição, a maior medida primeiro."
        )
        self.ordem_btn = QPushButton("Ordem das peças…")
        self.ordem_btn.setToolTip(
            "Ver e mudar a lista que dá a ordem das peças (era a folha DEFENICOES do "
            "Excel): acrescentar, remover, subir e descer descrições."
        )
        self.filtros_btn = QPushButton("Limpar filtros")
        self.filtros_btn.setToolTip("Tirar os filtros das colunas e a pesquisa.")
        self.pesquisa = QLineEdit()
        self.pesquisa.setPlaceholderText("Pesquisar nas peças…")
        self.pesquisa.setToolTip("Mostra só as linhas com este texto em qualquer coluna.")
        self.ver_apagadas = QCheckBox("Mostrar apagadas")
        self.ver_apagadas.setToolTip("Mostrar também as linhas apagadas (riscadas).")
        for w in (self.atualizar_btn, self.gravar_btn, self.ordenar_btn, self.ordem_btn,
                  self.exportar_btn, self.cutrite_btn, self.preferencias_btn, self.pasta_btn):
            barra.addWidget(w)
        barra.addWidget(self.revisor_btn)
        decorar_botoes(self.atualizar_btn, self.gravar_btn, self.exportar_btn, self.pasta_btn,
                       self.filtros_btn)
        self.preferencias_btn.setIcon(icone("nav_configuracoes"))
        barra.addStretch(1)
        barra.addWidget(self.pesquisa, 1)
        barra.addWidget(self.filtros_btn)
        barra.addWidget(self.ver_apagadas)
        layout.addLayout(barra)

        self.separadores = QTabWidget()
        layout.addWidget(self.separadores, 1)
        self._montar_pecas()
        self._montar_revisor()
        self._montar_colagens()
        self._montar_orlas()
        self._montar_placas()
        self._montar_lacagens()
        self._montar_por_artigo()
        self._montar_ferragens()
        self._montar_avisos()
        self.historico = QTextEdit()
        self.historico.setReadOnly(True)
        self.separadores.addTab(self.historico, "Histórico")

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        self._ligar_larguras()

        self.atualizar_btn.clicked.connect(self._atualizar_do_imos)
        self.gravar_btn.clicked.connect(self._gravar)
        self.pdf_btn.clicked.connect(self._pdf_colagens)
        self.pasta_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.caminho.parent)))
        )
        self.pesquisa.textChanged.connect(self._filtrar)
        self.ver_apagadas.toggled.connect(lambda _x: self._encher_pecas())
        self.ordenar_btn.clicked.connect(self._ordenar)
        self.ordem_btn.clicked.connect(self._editar_ordem)
        self.filtros_btn.clicked.connect(self._limpar_filtros)
        self.exportar_btn.clicked.connect(lambda: self._exportar())
        self.cutrite_btn.clicked.connect(self._enviar_para_cutrite)
        self.preferencias_btn.clicked.connect(self._preferencias)
        self.revisor_btn.clicked.connect(
            lambda: self.separadores.setCurrentWidget(self.pagina_revisor))

    def _montar_pecas(self) -> None:
        pagina = QWidget()
        v = QVBoxLayout(pagina)
        legenda = QLabel(
            "<span style='background:#FFF2B3'>&nbsp;editada na lista&nbsp;</span> "
            "<span style='background:#CDEFEA'>&nbsp;atualizada do iMos&nbsp;</span> "
            "<span style='background:#DFF5D8'>&nbsp;linha nova&nbsp;</span> "
            "<span style='background:#ECEFF1'>&nbsp;calculada&nbsp;</span> "
            "<span style='color:#9AA0A6'><s>&nbsp;saiu do iMos / apagada&nbsp;</s></span> "
            "<span style='color:#C0392B'>&nbsp;texto vermelho = aviso (passe o rato)</span> · "
            "Clique no título de uma coluna para a filtrar. Ctrl+C / Ctrl+V / Ctrl+X, "
            "Ctrl+D (preencher para baixo), Ctrl+R (para a direita), Ctrl+Z / Ctrl+Y, "
            "Ctrl+H (substituir), Delete (limpar). Nas medidas pode escrever contas: "
            "20+20, (1000-20)/2."
        )
        legenda.setWordWrap(True)
        v.addWidget(legenda)
        self.tabela = TabelaPecas(0, len(lmi.COLUNAS))
        self.tabela.setHorizontalHeaderLabels([self._titulo(c) for c in lmi.COLUNAS])
        self.tabela.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.tabela.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
            | QAbstractItemView.EditTrigger.AnyKeyPressed
        )
        self.tabela.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabela.customContextMenuRequested.connect(self._menu_pecas)
        self.tabela.itemChanged.connect(self._celula_mudou)
        self.tabela.itemSelectionChanged.connect(self._soma_selecao)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.horizontalHeader().setSectionsClickable(True)
        self.tabela.horizontalHeader().sectionClicked.connect(self._filtro_coluna)
        self.tabela.horizontalHeader().setToolTip(
            "Clique no título para filtrar a coluna (como o filtro do Excel)."
        )
        self.tabela.setToolTip(
            "Clique e arraste (ou Shift/Ctrl+clique) para selecionar células; Ctrl+C copia "
            "para o Excel. Duplo clique ou começar a escrever edita. Botão direito: colar, "
            "preencher, inserir linhas, cor, repor o valor do iMos, apagar ou recuperar."
        )
        self.tabela.acoes = {
            "copiar": lambda: copiar_selecao(self.tabela),
            "colar": self._colar,
            "cortar": self._cortar,
            "limpar": self._limpar_celulas,
            "preencher_baixo": lambda: self._preencher("baixo"),
            "preencher_direita": lambda: self._preencher("direita"),
            "desfazer": self._desfazer_ultima,
            "refazer": self._refazer_ultima,
            "pesquisar": self._pesquisar_substituir,
        }
        self.tabela.setItemDelegateForColumn(lmi.COLUNAS.index("Tipo_Lacagem"),
                                             TipoLacagemDelegate(self.tabela))
        v.addWidget(self.tabela, 1)
        self.separadores.addTab(pagina, "Peças")

    @staticmethod
    def _titulo(coluna: str) -> str:
        return lmi.TITULOS.get(coluna, coluna)

    def _montar_orlas(self) -> None:
        pagina = QSplitter(Qt.Orientation.Vertical)
        cima = QWidget()
        vc = QVBoxLayout(cima)
        self.titulo_encomenda = QLabel()
        self.titulo_encomenda.setWordWrap(True)
        vc.addWidget(self.titulo_encomenda)
        self.tabela_encomenda = QTableWidget(0, 7)
        self.tabela_encomenda.setHorizontalHeaderLabels(
            ["Orla", "Larg x Esp", "ML a encomendar", "Ref PHC", "Stock / enc.", "Obs.",
             "Materiais"]
        )
        self.tabela_encomenda.horizontalHeader().setSectionResizeMode(
            6, QHeaderView.ResizeMode.Stretch
        )
        self.tabela_encomenda.setToolTip(
            "A encomenda de orlas: uma linha por orla e largura de fita, a somar todos os "
            "materiais. Stock / enc. e Obs. escrevem-se aqui (duplo clique) e ficam gravados; a "
            "Ref PHC escolhe-se quando o Streamlit tem mais do que uma."
        )
        self.tabela_encomenda.itemChanged.connect(self._encomenda_mudou)
        self.tabela_encomenda.addAction(self._acao_copiar(self.tabela_encomenda))
        vc.addWidget(self.tabela_encomenda, 1)
        pagina.addWidget(cima)
        baixo = QWidget()
        vb = QVBoxLayout(baixo)
        self.titulo_resumo_orlas = QLabel()
        self.titulo_resumo_orlas.setWordWrap(True)
        vb.addWidget(self.titulo_resumo_orlas)
        self.tabela_resumo_orlas = QTableWidget(0, 9)
        self.tabela_resumo_orlas.setHorizontalHeaderLabels(
            ["Material", "Orla", "Lados", "Larg x Esp", "ML", "ML final", "Ref PHC (Streamlit)",
             "Cor", "Linhas (ID)"]
        )
        self.tabela_resumo_orlas.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_resumo_orlas.horizontalHeader().setSectionResizeMode(
            8, QHeaderView.ResizeMode.Stretch
        )
        self.tabela_resumo_orlas.setToolTip(
            "Resumo por material (era o ResumoOrlas do Excel): ML × Qt, mais a margem, "
            "arredondado ao metro; largura da fita pela espessura da peça. Ctrl+C copia."
        )
        self.tabela_resumo_orlas.addAction(self._acao_copiar(self.tabela_resumo_orlas))
        vb.addWidget(self.tabela_resumo_orlas, 1)
        pagina.addWidget(baixo)
        self.pagina_orlas = pagina
        self.separadores.addTab(pagina, "Orlas")

    def _montar_placas(self) -> None:
        pagina = QWidget()
        v = QVBoxLayout(pagina)
        self.titulo_placas = QLabel()
        self.titulo_placas.setWordWrap(True)
        v.addWidget(self.titulo_placas)
        self.tabela_placas = QTableWidget(0, 14)
        self.tabela_placas.setHorizontalHeaderLabels(
            ["Imagem", "Material", "Código Woodstore", "Validação", "Comprimento", "Largura",
             "Esp", "Linhas", "Peças", "m² peças", "m² c/ desperdício", "Nº placas (estim.)",
             "Disponível", "Imagem de"]
        )
        self.tabela_placas.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_placas.verticalHeader().setDefaultSectionSize(50)
        self.tabela_placas.setIconSize(QSize(90, 44))
        self.tabela_placas.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabela_placas.customContextMenuRequested.connect(self._menu_placas)
        self.tabela_placas.setToolTip(
            "Placas da lista. Passe o rato pela imagem para a ver em grande. Botão direito: "
            "escolher outra imagem ou abrir a página do material no site do fabricante. "
            "Validação = o nome do material existe igual no Woodstore? Ctrl+C copia."
        )
        self.tabela_placas.addAction(self._acao_copiar(self.tabela_placas))
        v.addWidget(self.tabela_placas, 1)
        self.separadores.addTab(pagina, "Placas")

    def _montar_lacagens(self) -> None:
        pagina = QWidget()
        v = QVBoxLayout(pagina)
        grupo = QGroupBox("Para o fornecedor da lacagem (vai no cabeçalho do PDF)")
        grelha = QHBoxLayout(grupo)
        colunas = [QFormLayout(), QFormLayout()]
        self.campos_lacagem: dict[str, QLineEdit] = {}
        for i, (chave, nome) in enumerate(lmi.CAMPOS_LACAGEM):
            campo = QLineEdit()
            campo.setToolTip(f"{nome}: fica gravado na lista e sai no PDF da lacagem.")
            campo.editingFinished.connect(lambda c=chave: self._campo_lacagem_mudou(c))
            self.campos_lacagem[chave] = campo
            colunas[i % 2].addRow(nome + ":", campo)
        for coluna in colunas:
            grelha.addLayout(coluna, 1)
        v.addWidget(grupo)
        linha = QHBoxLayout()
        self.titulo_lacagens = QLabel()
        self.titulo_lacagens.setWordWrap(True)
        linha.addWidget(self.titulo_lacagens, 1)
        pdf = QPushButton("PDF para o fornecedor")
        pdf.setToolTip("Gravar o PDF da lacagem (cópia para o fornecedor e para o cliente), com o "
                       "cabeçalho de cima e as peças que têm Tipo_Lacagem.")
        pdf.clicked.connect(lambda: self._exportar(["pdf_lacagens"]))
        linha.addWidget(pdf)
        v.addLayout(linha)
        self.tabela_lacagens = QTableWidget(0, 9)
        self.tabela_lacagens.setHorizontalHeaderLabels(
            ["ID", "Descrição", "Material", "Comp", "Larg", "Qt", "Orlas", "Notas",
             "Tipo_Lacagem"]
        )
        self.tabela_lacagens.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_lacagens.horizontalHeader().setSectionResizeMode(
            7, QHeaderView.ResizeMode.Stretch
        )
        self.tabela_lacagens.setToolTip(
            "Peças com orla LACAR ou lacagem nas Notas. Escolha o Tipo_Lacagem (fica na "
            "coluna Tipo_Lacagem das Peças); só as que têm tipo vão no PDF do fornecedor."
        )
        v.addWidget(self.tabela_lacagens, 1)
        self.separadores.addTab(pagina, "Lacagens")

    def _campo_lacagem_mudou(self, chave: str) -> None:
        if self.lista is None or self.so_ver:
            return
        texto = self.campos_lacagem[chave].text().strip()
        dados = self.lista.setdefault("lacagem", {})
        if dados.get(chave, "") != texto:
            dados[chave] = texto
            self._marcar_alterada()

    def _montar_por_artigo(self) -> None:
        pagina = QWidget()
        v = QVBoxLayout(pagina)
        linha = QHBoxLayout()
        self.titulo_artigos = QLabel()
        linha.addWidget(self.titulo_artigos, 1)
        self.ocultar_gaveteiro = QCheckBox("Ocultar peças do gaveteiro")
        self.ocultar_gaveteiro.setToolTip(
            "Esconder as peças do gaveteiro (laterais, fundos e traseiras de gaveta) nesta "
            "listagem e no PDF/Excel por artigo. A lista das descrições muda-se nas Preferências."
        )
        self.ocultar_gaveteiro.toggled.connect(self._mudar_ocultar_gaveteiro)
        linha.addWidget(self.ocultar_gaveteiro)
        previa = QPushButton("Pré-visualizar e quebras…")
        previa.setToolTip(
            "Ver as páginas do PDF A3 antes de exportar e escolher onde começa cada página "
            "(entre artigos): automático quando muda o artigo principal, ou à mão."
        )
        previa.clicked.connect(self._previsualizar_artigo)
        linha.addWidget(previa)
        pdf = QPushButton("PDF A3 por artigo")
        pdf.setToolTip("Gravar já o PDF A3 horizontal da listagem por artigo (cores por artigo e "
                       "as quebras de página escolhidas).")
        pdf.clicked.connect(lambda: self._exportar(["pdf_artigo"]))
        linha.addWidget(pdf)
        v.addLayout(linha)
        self.tabela_artigos = QTableWidget(0, len(exportar.POR_ARTIGO))
        self.tabela_artigos.setHorizontalHeaderLabels([t for _, t in exportar.POR_ARTIGO])
        self.tabela_artigos.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_artigos.verticalHeader().setVisible(False)
        self.tabela_artigos.setToolTip(
            "As peças por artigo, com as colunas da LISTAGEM_por_Artigo do Excel; o ID e o Artigo "
            "têm a cor do artigo. Duplo clique abre a peça nas Peças. Ctrl+C copia."
        )
        self.tabela_artigos.addAction(self._acao_copiar(self.tabela_artigos))
        self.tabela_artigos.cellDoubleClicked.connect(self._ir_peca_do_artigo)
        v.addWidget(self.tabela_artigos, 1)
        self.separadores.addTab(pagina, "Por artigo")

    def _montar_ferragens(self) -> None:
        pagina = QSplitter(Qt.Orientation.Horizontal)
        esquerda = QWidget()
        v = QVBoxLayout(esquerda)
        linha = QHBoxLayout()
        self.titulo_ferragens = QLabel()
        self.titulo_ferragens.setWordWrap(True)
        linha.addWidget(self.titulo_ferragens, 1)
        self.ver_fora = QCheckBox("Mostrar «fora da lista» (cavilhas…)")
        self.ver_fora.setToolTip("Mostrar também as ferragens que o iMos marca para não listar "
                                 "(custam, mas não vão para o armazém).")
        self.ver_fora.toggled.connect(lambda _x: self._encher_ferragens())
        linha.addWidget(self.ver_fora)
        extra = QPushButton("Acrescentar extra…")
        extra.setToolTip("Acrescentar uma ferragem que não está desenhada no iMos (transformador, "
                         "sensor, cabo…). Procura nas Matérias-Primas pela Ref PHC.")
        extra.clicked.connect(self._acrescentar_extra)
        linha.addWidget(extra)
        pdf = QPushButton("PDF do armazém")
        pdf.setToolTip("Gravar o PDF das ferragens para o armazém, com as três listas de hoje "
                       "(Ferragens, Perfis/SPP, Comprados) e as extra, com Receb e Envia.")
        pdf.clicked.connect(lambda: self._exportar(["pdf_ferragens"]))
        linha.addWidget(pdf)
        v.addLayout(linha)
        self.arvore_ferragens = QTreeWidget()
        self.arvore_ferragens.setColumnCount(10)
        self.arvore_ferragens.setHeaderLabels(
            ["Descrição", "Ref PHC", "Ref Fornecedor", "Qt", "UN", "Artigos", "Cortes / medidas",
             "Obs.", "Receb", "Envia"]
        )
        self.arvore_ferragens.setIconSize(QSize(32, 32))
        self.arvore_ferragens.setToolTip(
            "As ferragens da obra lidas da base do iMos, por tipo. Receb/Envia marcam-se aqui; "
            "Obs. com duplo clique. A vermelho: sem Ref PHC ou Ref suspeita."
        )
        self.arvore_ferragens.itemChanged.connect(self._ferragem_mudou)
        self.arvore_ferragens.currentItemChanged.connect(self._mostrar_ferragem)
        v.addWidget(self.arvore_ferragens, 1)
        pagina.addWidget(esquerda)
        direita = QWidget()
        vd = QVBoxLayout(direita)
        self.imagem_ferragem = QLabel("Escolha uma ferragem.")
        self.imagem_ferragem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.imagem_ferragem.setMinimumSize(240, 200)
        self.imagem_ferragem.setStyleSheet("background:#FFFFFF; border:1px solid #D5D8DC;")
        vd.addWidget(self.imagem_ferragem)
        self.detalhe_ferragem = QLabel()
        self.detalhe_ferragem.setWordWrap(True)
        self.detalhe_ferragem.setAlignment(Qt.AlignmentFlag.AlignTop)
        vd.addWidget(self.detalhe_ferragem, 1)
        pagina.addWidget(direita)
        pagina.setSizes([1200, 320])
        self.pagina_ferragens = pagina
        self.separadores.addTab(pagina, "Ferragens")

    def _imagem_ferragem(self, g: dict) -> str:
        caminho = self._mp_refs.get(g.get("ref_phc", ""), {}).get("imagem", "")
        if caminho and Path(caminho).is_file():
            return caminho
        if g.get("imagem"):
            pasta = Path(r"I:\Library\Info\BITMAPS")
            if (pasta / g["imagem"]).is_file():
                return str(pasta / g["imagem"])
        return ""

    def _encher_ferragens(self) -> None:
        if self.lista is None:
            return
        from PySide6.QtGui import QIcon  # noqa: PLC0415

        ferragens = lmi.ferragens_da_lista(self.lista, self.ver_fora.isChecked())
        self._a_encher = True
        self.arvore_ferragens.clear()
        for tipo in (lmi.TIPO_FERRAGEM, lmi.TIPO_SPP, lmi.TIPO_COMPRADO, lmi.TIPO_EXTRA):
            grupo = [g for g in ferragens if g["tipo"] == tipo]
            if not grupo:
                continue
            pai = QTreeWidgetItem([f"{lmi.NOMES_TIPO[tipo]} ({len(grupo)})"])
            fonte = pai.font(0)
            fonte.setBold(True)
            pai.setFont(0, fonte)
            pai.setFlags(pai.flags() & ~Qt.ItemFlag.ItemIsEditable)
            for g in grupo:
                qt = f"{g['qt']:.2f}" if g["un"] == "ml" else f"{g['qt']:g}"
                cortes = (f"{len(g['cortes'])} cortes ({min(g['cortes'])}…{max(g['cortes'])})"
                          if g["cortes"] else g.get("medidas", ""))
                filho = QTreeWidgetItem([g["descricao"], g["ref_phc"] or "—", g["ref_fornecedor"],
                                         qt, g["un"], ", ".join(g["artigos"]), cortes,
                                         g.get("obs", ""), "", ""])
                filho.setData(0, Qt.ItemDataRole.UserRole, g)
                filho.setFlags((filho.flags() | Qt.ItemFlag.ItemIsUserCheckable
                                | Qt.ItemFlag.ItemIsEditable) if not self.so_ver else filho.flags())
                for col, chave in ((8, "receb"), (9, "envia")):
                    filho.setCheckState(col, Qt.CheckState.Checked if g.get(chave)
                                        else Qt.CheckState.Unchecked)
                if g["avisos"]:
                    for col in (0, 1):
                        filho.setForeground(col, QBrush(COR_AVISO))
                    filho.setToolTip(1, "; ".join(g["avisos"]))
                if g.get("fora_da_lista"):
                    for col in range(8):
                        filho.setForeground(col, QBrush(COR_SAIU))
                    filho.setToolTip(0, "Fora da lista: o iMos não a manda para o armazém.")
                if tipo == lmi.TIPO_EXTRA:
                    for col in range(8):
                        filho.setBackground(col, QBrush(COR_NOVA))
                caminho = self._imagem_ferragem(g)
                if caminho:
                    filho.setIcon(0, QIcon(caminho))
                    filho.setToolTip(0, dica_imagem(Path(caminho), g["descricao"]))
                pai.addChild(filho)
            self.arvore_ferragens.addTopLevelItem(pai)
            pai.setExpanded(True)
        self._a_encher = False
        for col in range(8):
            self.arvore_ferragens.resizeColumnToContents(col)
        self.arvore_ferragens.setColumnWidth(0, min(self.arvore_ferragens.columnWidth(0), 380))
        self.arvore_ferragens.setColumnWidth(5, min(self.arvore_ferragens.columnWidth(5), 260))
        self._aplicar_larguras("ferragens")
        sem_ref = sum(1 for g in ferragens if g["avisos"])
        origem = "" if self.lista.get("ferragens_imos") else \
            " <i>(Ainda não lidas do iMos: carregue em «Atualizar do iMos».)</i>"
        self.titulo_ferragens.setText(
            f"<b>{len(ferragens)} linhas de ferragens</b> · {sem_ref} com Ref PHC em falta ou "
            f"suspeita.{origem}"
        )
        self.separadores.setTabText(self.separadores.indexOf(self.pagina_ferragens),
                                    f"Ferragens ({len(ferragens)})")

    def _ferragem_mudou(self, item: QTreeWidgetItem, coluna: int) -> None:
        if self._a_encher or self.lista is None or self.so_ver:
            return
        g = item.data(0, Qt.ItemDataRole.UserRole)
        if not g:
            return
        marcas = self.lista.setdefault("ferragens_marcas", {}).setdefault(g["chave"], {})
        if coluna in (8, 9):
            marcas["receb" if coluna == 8 else "envia"] = item.checkState(coluna) == Qt.CheckState.Checked
        elif coluna == 7:
            marcas["obs"] = item.text(7).strip()
        else:
            return
        self._marcar_alterada()

    def _mostrar_ferragem(self, item, _anterior=None) -> None:
        g = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        if not g:
            return
        caminho = self._imagem_ferragem(g)
        if caminho:
            self.imagem_ferragem.setPixmap(QPixmap(caminho).scaled(
                240, 200, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
        else:
            self.imagem_ferragem.setPixmap(QPixmap())
            self.imagem_ferragem.setText("Sem imagem (nem no iMos nem nas Matérias-Primas).")
        partes = [f"<b>{g['descricao']}</b>", f"Ref PHC: {g['ref_phc'] or '—'} · Ref fornecedor: "
                  f"{g['ref_fornecedor'] or '—'} · {g['fornecedor'] or ''}",
                  f"Quantidade: {g['qt']:g} {g['un']}"]
        if g["cortes"]:
            partes.append("Cortes (mm): " + ", ".join(str(c) for c in sorted(g["cortes"])))
        if g["jogos"]:
            partes.append("Jogos de uniões: " + ", ".join(g["jogos"]))
        if g["artigos"]:
            partes.append("Artigos: " + ", ".join(g["artigos"]))
        if g["avisos"]:
            partes.append("<span style='color:#C0392B'>⚠ " + "; ".join(g["avisos"]) + "</span>")
        self.detalhe_ferragem.setText("<br>".join(partes))

    def _acrescentar_extra(self) -> None:
        if self.lista is None or self.so_ver:
            return
        janela = FerragemExtraDialog(self)
        if janela.exec() != QDialog.DialogCode.Accepted:
            return
        dados = janela.dados()
        if dados["ref_phc"] and not dados["descricao"]:
            try:
                from app.db.session import SessionLocal  # noqa: PLC0415

                with SessionLocal() as session:
                    _m, refs = lmi.materias_primas_info(session, [], [dados["ref_phc"]])
                info = refs.get(dados["ref_phc"])
                if info:
                    dados["descricao"] = info["descricao"]
                    dados["un"] = info["unidade"] or dados["un"]
                    self._mp_refs[dados["ref_phc"]] = info
            except Exception:
                pass
        if not dados["descricao"]:
            QMessageBox.warning(self, "Ferragem extra", "Escreva a descrição (ou uma Ref PHC que "
                                "exista nas Matérias-Primas).")
            return
        lmi.acrescentar_extra(self.lista, **dados)
        self._marcar_alterada()
        self._encher_ferragens()

    def _montar_revisor(self) -> None:
        self.pagina_revisor = QWidget()
        v = QVBoxLayout(self.pagina_revisor)
        self.titulo_revisor = QLabel()
        self.titulo_revisor.setWordWrap(True)
        v.addWidget(self.titulo_revisor)
        self.tabela_revisor = QTableWidget(0, 5)
        self.tabela_revisor.setHorizontalHeaderLabels(
            ["Gravidade", "Regra", "ID", "Coluna", "O que se passa"]
        )
        self.tabela_revisor.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_revisor.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela_revisor.horizontalHeader().setSectionResizeMode(
            4, QHeaderView.ResizeMode.Stretch
        )
        self.tabela_revisor.setToolTip(
            "Duplo clique: ir à célula nas Peças. As regras ligam-se e desligam-se nas "
            "Preferências › Revisor."
        )
        self.tabela_revisor.cellDoubleClicked.connect(self._ir_aviso_revisor)
        self.tabela_revisor.addAction(self._acao_copiar(self.tabela_revisor))
        v.addWidget(self.tabela_revisor, 1)
        self.separadores.addTab(self.pagina_revisor, "Revisor")

    def _acao_copiar(self, tabela: QTableWidget):
        from PySide6.QtGui import QAction  # noqa: PLC0415

        acao = QAction("Copiar", tabela)
        acao.setShortcut("Ctrl+C")
        acao.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        acao.triggered.connect(lambda: copiar_selecao(tabela))
        return acao

    def _montar_colagens(self) -> None:
        pagina = QSplitter(Qt.Orientation.Horizontal)
        esquerda = QWidget()
        ve = QVBoxLayout(esquerda)
        ve.addWidget(QLabel("Conjuntos (coluna Colar)"))
        self.lista_conjuntos = QListWidget()
        self.lista_conjuntos.setToolTip(
            "Os conjuntos vêm da coluna Colar das peças: as linhas com o mesmo código "
            "colam-se juntas."
        )
        self.lista_conjuntos.currentRowChanged.connect(self._mostrar_conjunto)
        ve.addWidget(self.lista_conjuntos, 1)
        pagina.addWidget(esquerda)

        direita = QWidget()
        vd = QVBoxLayout(direita)
        self.desenho = ColagemDesenho()
        self.desenho.peca_escolhida.connect(self._escolher_peca_colagem)
        self.desenho.peca_movida.connect(self._peca_arrastada)
        vd.addWidget(self.desenho, 1)
        controlos = QGroupBox("Posição da peça escolhida")
        f = QFormLayout(controlos)
        self.combo_base = ComboSemScroll()
        self.combo_base.setToolTip(
            "A peça base: fica por baixo e recebe as outras por cima (por defeito a maior)."
        )
        self.combo_peca = ComboSemScroll()
        self.combo_peca.setToolTip("A peça que está a posicionar (ou clique nela no desenho).")
        self.combo_encosto = ComboSemScroll()
        for codigo in lmi.ENCOSTOS:
            self.combo_encosto.addItem(lmi.ENCOSTO_TEXTO[codigo], codigo)
        self.combo_encosto.setToolTip(
            "A que lado da peça base encosta: a um dos comprimentos (C1/C2) ou a uma das "
            "larguras (L1/L2). O PDF diz isto ao operador."
        )
        self.spin_desvio = SpinDuploSemScroll()
        self.spin_desvio.setRange(-5000, 5000)
        self.spin_desvio.setDecimals(0)
        self.spin_desvio.setSuffix(" mm")
        self.spin_desvio.setToolTip(
            "Distância ao canto, ao longo do lado onde encosta (ou arraste a peça no desenho)."
        )
        self.check_rodar = QCheckBox("Rodar 90°")
        self.check_rodar.setToolTip("Trocar o comprimento e a largura da peça no desenho.")
        self.sugerir_btn = QPushButton("Sugerir posição")
        self.sugerir_btn.setToolTip(
            "Encostar a peça ao lado da base que tem a mesma medida, a partir do canto."
        )
        f.addRow("Peça base:", self.combo_base)
        f.addRow("Peça:", self.combo_peca)
        f.addRow("Encosta:", self.combo_encosto)
        f.addRow("Desvio:", self.spin_desvio)
        linha = QHBoxLayout()
        linha.addWidget(self.check_rodar)
        linha.addWidget(self.sugerir_btn)
        linha.addStretch(1)
        f.addRow(linha)
        vd.addWidget(controlos)
        self.texto_conjunto = QLabel()
        self.texto_conjunto.setWordWrap(True)
        vd.addWidget(self.texto_conjunto)
        linha_pdf = QHBoxLayout()
        linha_pdf.addWidget(self.pdf_btn)
        linha_pdf.addStretch(1)
        vd.addLayout(linha_pdf)
        pagina.addWidget(direita)
        pagina.setSizes([320, 1100])
        self.pagina_colagens = pagina
        self.combo_base.currentIndexChanged.connect(self._mudar_base)
        self.combo_peca.currentIndexChanged.connect(self._mostrar_controlos)
        self.combo_encosto.currentIndexChanged.connect(self._controlos_mudaram)
        self.spin_desvio.valueChanged.connect(self._controlos_mudaram)
        self.check_rodar.toggled.connect(self._controlos_mudaram)
        self.sugerir_btn.clicked.connect(self._sugerir)
        self.separadores.addTab(pagina, "Colagens")

    def _montar_avisos(self) -> None:
        pagina = QSplitter(Qt.Orientation.Horizontal)
        esquerda = QWidget()
        ve = QVBoxLayout(esquerda)
        self.titulo_cam = QLabel()
        self.titulo_cam.setWordWrap(True)
        ve.addWidget(self.titulo_cam)
        self.tabela_cam = QTableWidget(0, 5)
        self.tabela_cam.setHorizontalHeaderLabels(
            ["Peça", "Medidas", "Artigo", "Forma", "O que corrigir no iMos"]
        )
        self.tabela_cam.horizontalHeader().setSectionResizeMode(
            4, QHeaderView.ResizeMode.Stretch
        )
        self.tabela_cam.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_cam.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela_cam.setToolTip("Clique numa peça para ver o desenho dela à direita.")
        self.tabela_cam.currentCellChanged.connect(lambda r, *_: self._mostrar_peca_cam(r))
        ve.addWidget(self.tabela_cam, 2)
        self.titulo_orlas = QLabel()
        self.titulo_orlas.setWordWrap(True)
        ve.addWidget(self.titulo_orlas)
        self.tabela_orlas = QTableWidget(0, 7)
        self.tabela_orlas.setHorizontalHeaderLabels(
            ["ID", "Descrição", "Material", "Lado", "Orla", "Origem"]
        )
        self.tabela_orlas.horizontalHeader().setSectionResizeMode(
            6, QHeaderView.ResizeMode.Stretch
        )
        self.tabela_orlas.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_orlas.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela_orlas.setToolTip("Duplo clique: ir à linha nas Peças para corrigir a orla.")
        self.tabela_orlas.cellDoubleClicked.connect(lambda r, _c: self._ir_para_linha_orla(r))
        ve.addWidget(self.tabela_orlas, 2)
        botoes = QHBoxLayout()
        ir = QPushButton("Ir à linha")
        ir.setToolTip("Abrir as Peças na linha deste aviso, para escolher a orla certa.")
        ir.clicked.connect(lambda: self._ir_para_linha_orla(self.tabela_orlas.currentRow()))
        aceitar = QPushButton("Esta combinação está certa")
        aceitar.setToolTip(
            "Caso particular: este material leva mesmo esta orla. Deixa de avisar nesta lista."
        )
        aceitar.clicked.connect(self._aceitar_orla)
        botoes.addWidget(ir)
        botoes.addWidget(aceitar)
        botoes.addStretch(1)
        ve.addLayout(botoes)
        pagina.addWidget(esquerda)

        direita = QWidget()
        vd = QVBoxLayout(direita)
        vd.addWidget(QLabel("Desenho da peça"))
        self.imagem_peca = QLabel()
        self.imagem_peca.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.imagem_peca.setMinimumSize(320, 240)
        self.imagem_peca.setStyleSheet("background:#FFFFFF; border:1px solid #D5D8DC;")
        self.imagem_peca.setToolTip("Imagem que o iMos grava da peça (PxmReport).")
        vd.addWidget(self.imagem_peca, 1)
        self.contorno = ContornoPeca()
        self.contorno.setToolTip(
            "Contorno lido do XML do iMos: as arestas a vermelho são as que não têm perfil "
            "de recorte ou não estão com «Orla depois de CNC»."
        )
        vd.addWidget(self.contorno, 1)
        pagina.addWidget(direita)
        pagina.setSizes([900, 500])
        self.indice_avisos = self.separadores.addTab(pagina, "Avisos")

    # ---- abrir / importar ---------------------------------------------------

    def iniciar(self) -> bool:
        """Abre a lista (ou cria-a na 1.ª vez) e lê o iMos. False = não abriu."""
        outro = lmi.quem_esta_a_editar(self.caminho)
        if outro:
            resposta = QMessageBox.question(
                self, "Lista em uso",
                f"A lista desta obra está aberta para editar por {outro.get('quem')} "
                f"(PC {outro.get('pc')}, desde {outro.get('desde')}).\n\n"
                "Para não se perderem alterações, só uma pessoa edita de cada vez.\n\n"
                "Sim = abrir só para ver.   Não = cancelar.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if resposta != QMessageBox.StandardButton.Yes:
                return False
            self.so_ver = True
        try:
            self.lista = lmi.ler_lista(self.caminho)
        except (OSError, ValueError) as erro:
            QMessageBox.critical(self, "Lista Material Integrada",
                                 f"Não foi possível ler a lista gravada:\n{erro}")
            return False
        if not self.so_ver:
            lmi.trancar(self.caminho)
        self._carregar_streamlit()
        self._carregar_ordem()
        leitura = self._ler_imos()
        if self.lista is None:
            if leitura is None:
                return False
            linhas_imos, gravacao, avisos = leitura
            if not linhas_imos:
                QMessageBox.warning(self, "Lista Material Integrada",
                                    f"A obra «{self.obra}» não tem peças na base do iMos.")
                return False
            self.lista = lmi.nova_lista(self.obra, linhas_imos, gravacao, ordem=self.ordem,
                                        cabecalho=self.cabecalho_obra)
            self.lista["avisos_cam"] = avisos
            if not self.so_ver:
                lmi.gravar_lista(self.caminho, self.lista)
            self.status_label.setText(
                f"1.ª importação: {len(linhas_imos)} linhas lidas do iMos e gravadas."
            )
        elif leitura is not None:
            if self.cabecalho_obra:
                self.lista["cabecalho"] = dict(self.cabecalho_obra)
            self._juntar_leitura(*leitura, perguntar=False)
        else:
            self.status_label.setText(
                "Não foi possível ler o iMos: a lista abriu como estava gravada."
            )
        self._guardar_ferragens_lidas()
        self._carregar_materiais()
        self._encher_tudo()
        if self.so_ver:
            self._modo_so_ver()
        return True

    def _carregar_streamlit(self) -> None:
        """Pares placa + orla aprovados no Streamlit (só leitura). Sem ligação: ignora."""
        try:
            from app.db.session import SessionLocal  # noqa: PLC0415
            from app.services.phc_sql import assert_select_only, run_select  # noqa: PLC0415
            from app.services.streamlit_sql_service import (  # noqa: PLC0415
                build_connection_string, load_streamlit_config,
            )

            with SessionLocal() as session:
                ligacao = build_connection_string(load_streamlit_config(session))
            sql = (
                "SELECT familia_placa, codigo_orla_ctt, referencia_phc_orla "
                "FROM dbo.Orlas_CompatibilidadesPlacaOrla WHERE ativo = 1"
            )
            assert_select_only(sql)
            for linha in run_select(ligacao, sql):
                par = (str(linha["familia_placa"] or ""), str(linha["codigo_orla_ctt"] or ""))
                self._aprovados.add(par)
                ref = str(linha["referencia_phc_orla"] or "").strip()
                if ref and ref not in self._refs_orla.setdefault(par, []):
                    self._refs_orla[par].append(ref)
        except Exception:  # sem Streamlit: os avisos usam só a cor pelo nome
            self._aprovados = set()

    def _carregar_ordem(self) -> None:
        """As preferências de quem está a trabalhar (sem ligação: as de origem)."""
        try:
            from app.db.session import SessionLocal  # noqa: PLC0415

            with SessionLocal() as session:
                self.prefs = lmi.ler_preferencias(session)
        except Exception:
            self.prefs = dict(lmi.PREFERENCIAS_PADRAO)
            self.prefs["ordem_pecas"] = list(lmi.ORDEM_PADRAO)
        self.ordem = list(self.prefs.get("ordem_pecas") or lmi.ORDEM_PADRAO)
        self._aplicar_colunas_ocultas()

    def _guardar_ferragens_lidas(self) -> None:
        if self.lista is not None and self._ferragens_lidas is not None \
                and self.lista.get("ferragens_imos") != self._ferragens_lidas:
            self.lista["ferragens_imos"] = self._ferragens_lidas
            if not self.so_ver:
                self.alterada = True

    # ---- larguras das colunas (memorizadas por utilizador) --------------------------

    def _tabelas_com_larguras(self) -> dict:
        return {
            "pecas": self.tabela, "revisor": self.tabela_revisor,
            "orlas_encomenda": self.tabela_encomenda, "orlas_resumo": self.tabela_resumo_orlas,
            "placas": self.tabela_placas, "lacagens": self.tabela_lacagens,
            "artigos": self.tabela_artigos, "ferragens": self.arvore_ferragens,
            "avisos_cam": self.tabela_cam, "avisos_orlas": self.tabela_orlas,
        }

    @staticmethod
    def _cabecalho_de(widget):
        return widget.header() if isinstance(widget, QTreeWidget) else widget.horizontalHeader()

    @staticmethod
    def _chave_coluna(widget, c: int) -> str:
        if isinstance(widget, QTreeWidget):
            texto = widget.headerItem().text(c)
        else:
            item = widget.horizontalHeaderItem(c)
            texto = item.text() if item else str(c)
        return texto.replace(" ▼", "").strip() or str(c)

    def _ligar_larguras(self) -> None:
        """Todas as colunas se arrastam; a largura que o utilizador der fica memorizada."""
        from PySide6.QtCore import QTimer  # noqa: PLC0415

        self._a_aplicar_larguras = False
        self._timer_larguras = QTimer(self)
        self._timer_larguras.setSingleShot(True)
        self._timer_larguras.setInterval(1500)
        self._timer_larguras.timeout.connect(self._gravar_prefs_silencioso)
        for nome, widget in self._tabelas_com_larguras().items():
            cabecalho = self._cabecalho_de(widget)
            for c in range(cabecalho.count()):
                cabecalho.setSectionResizeMode(c, QHeaderView.ResizeMode.Interactive)
            cabecalho.setStretchLastSection(True)
            cabecalho.setToolTip((cabecalho.toolTip() + " " if cabecalho.toolTip() else "")
                                 + "Arraste a divisória entre títulos para mudar a largura "
                                 "(fica memorizada para si).")
            cabecalho.sectionResized.connect(
                lambda c, _antes, nova, n=nome, w=widget: self._largura_mudou(n, w, c, nova))

    def _largura_mudou(self, nome: str, widget, c: int, nova: int) -> None:
        if getattr(self, "_a_aplicar_larguras", True) or self._a_encher or nova <= 0:
            return
        # Só conta o que o utilizador arrasta com o rato (não as larguras automáticas).
        if not (QApplication.mouseButtons() & Qt.MouseButton.LeftButton)                 and not getattr(self, "_registar_sempre", False):
            return
        if c == self._cabecalho_de(widget).count() - 1:
            return  # a última estica sozinha
        larguras = self.prefs.setdefault("larguras", {}).setdefault(nome, {})
        larguras[self._chave_coluna(widget, c)] = int(nova)
        self._timer_larguras.start()

    def _aplicar_larguras(self, nome: str) -> None:
        """Põe as larguras guardadas por cima das automáticas."""
        guardadas = (self.prefs.get("larguras") or {}).get(nome) or {}
        widget = self._tabelas_com_larguras().get(nome)
        if not guardadas or widget is None:
            return
        self._a_aplicar_larguras = True
        try:
            cabecalho = self._cabecalho_de(widget)
            for c in range(cabecalho.count()):
                largura = guardadas.get(self._chave_coluna(widget, c))
                if largura:
                    widget.setColumnWidth(c, int(largura))
        finally:
            self._a_aplicar_larguras = False

    def _gravar_prefs_silencioso(self) -> None:
        try:
            from app.db.session import SessionLocal  # noqa: PLC0415

            with SessionLocal() as session:
                lmi.gravar_preferencias(session, self.prefs)
        except Exception:  # sem base: ficam só nesta sessão
            pass

    def _aplicar_colunas_ocultas(self) -> None:
        ocultas = set(self.prefs.get("colunas_ocultas", lmi.OCULTAS_PADRAO))
        for c, coluna in enumerate(lmi.COLUNAS):
            self.tabela.setColumnHidden(c, coluna in ocultas)

    def _carregar_materiais(self) -> None:
        """Imagem/tracejado/veio dos materiais (iMos) e a placa de cada um (Woodstore)."""
        if self.lista is None:
            return
        nomes = sorted({l["v"].get("Material", "") for l in self.lista["linhas"]} - {""})
        if self.cfg_imos is not None:
            try:
                self._materiais = lmi.materiais_imos(self.cfg_imos, nomes)
            except Exception:
                self._materiais = {}
        try:
            from app.db.session import SessionLocal  # noqa: PLC0415
            from app.services.woodstore_service import query_woodstore  # noqa: PLC0415

            with SessionLocal() as session:
                catalogo = query_woodstore(session)
            self._aviso_woodstore = ""
        except Exception as erro:
            catalogo = []
            self._aviso_woodstore = str(erro)
        try:
            from app.db.session import SessionLocal  # noqa: PLC0415

            refs = [g.get("ref_phc", "") for g in self.lista.get("ferragens_imos", [])]
            refs += [g.get("ref_phc", "") for g in self.lista.get("ferragens_extra", [])]
            with SessionLocal() as session:
                self._mp_materiais, self._mp_refs = lmi.materias_primas_info(session, nomes, refs)
        except Exception:
            self._mp_materiais, self._mp_refs = {}, {}
        self._placas = {}
        for nome in nomes:
            placa = lmi.placa_do_woodstore(nome, catalogo)
            if placa:
                self._placas[nome] = placa
            info = self._materiais.setdefault(nome, {})
            if placa:
                info["placa"] = (placa["comp"], placa["larg"])
                info["woodstore"] = placa["estado"]
                info["codigo_woodstore"] = placa["codigo"]
            elif catalogo:
                info["woodstore"] = "nao"

    def _ler_imos(self):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        self.status_label.setText(f"A ler a obra {self.obra} na base do iMos…")
        QApplication.processEvents()
        try:
            dados = base_imos.ler_obra(self.cfg_imos, self.obra)
            dados = base_imos.juntar_formas_pxm(dados, self.pasta_imorder)
            linhas = base_imos.montar_lista(dados)
        except Exception as erro:  # SQL do iMos, rede
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, "Lista Material Integrada",
                                f"Não foi possível ler a obra na base do iMos.\n\n{erro}")
            return None
        QApplication.restoreOverrideCursor()
        gravacao = dados.ultima_gravacao.strftime("%Y-%m-%d %H:%M") if dados.ultima_gravacao else ""
        try:
            mapa = {str(i): l.valor("Artigo") for l in linhas for i in getattr(l, "ids_peca", [])}
            purch, spp = lmi.ler_ferragens_imos(self.cfg_imos, self.obra)
            self._ferragens_lidas = lmi.agrupar_ferragens(purch, spp, mapa)
        except Exception:  # sem ferragens: o resto da lista abre na mesma
            self._ferragens_lidas = None
        return lmi.linhas_do_imos(linhas), gravacao, lmi.avisos_cam(linhas, dados.formas)

    def _juntar_leitura(self, linhas_imos, gravacao, avisos, *, perguntar: bool) -> None:
        assert self.lista is not None
        resultado = lmi.fundir(self.lista, linhas_imos, gravacao)
        self.lista["avisos_cam"] = avisos
        if resultado.sem_mudancas:
            self.lista["gravacao_imos"] = gravacao or self.lista.get("gravacao_imos", "")
            self.status_label.setText(
                "O iMos não tem mudanças nas peças desde a última importação."
            )
            return
        if self.so_ver:
            self.status_label.setText(
                f"O iMos mudou ({len(resultado.atualizadas)} célula(s), "
                f"{len(resultado.novas)} nova(s), {len(resultado.saidas)} saída(s)); só quem "
                "está a editar pode atualizar."
            )
            return
        janela = FusaoDialog(resultado, self)
        if janela.exec() != QDialog.DialogCode.Accepted:
            self.status_label.setText(
                "O iMos tem mudanças que ainda não entraram na lista (Atualizar do iMos)."
            )
            return
        self._guardar_desfazer()
        self.lista = lmi.aplicar_escolhas(resultado, janela.escolhas())
        lmi.arrumar_novas(self.lista, self.ordem)
        lmi.gravar_lista(self.caminho, self.lista, copia_anterior=True)
        self.alterada = False
        self.status_label.setText(
            f"Lista atualizada do iMos e gravada: {len(resultado.atualizadas)} célula(s), "
            f"{len(resultado.novas)} linha(s) nova(s), {len(resultado.saidas)} saída(s), "
            f"{len(resultado.conflitos)} conflito(s). A versão anterior ficou em _ARQUIVO."
        )

    def _atualizar_do_imos(self) -> None:
        if self.alterada:
            self._gravar()
        leitura = self._ler_imos()
        if leitura is None:
            return
        self._juntar_leitura(*leitura, perguntar=True)
        self._guardar_ferragens_lidas()
        self._encher_tudo()

    def _modo_so_ver(self) -> None:
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for w in (self.atualizar_btn, self.gravar_btn, self.combo_base, self.combo_encosto,
                  self.spin_desvio, self.check_rodar, self.sugerir_btn, self.ordenar_btn,
                  self.cutrite_btn, *self.fase_botoes.values()):
            w.setEnabled(False)
        self.status_label.setText(
            "Aberta só para ver: outra pessoa está a editar esta lista."
        )

    # ---- encher --------------------------------------------------------------

    def _encher_tudo(self) -> None:
        self._encher_fases()
        self._encher_cabecalho()
        self._encher_pecas()
        self._encher_colagens()
        self._encher_resumos()
        self._encher_avisos()
        self._encher_revisor()
        self._encher_historico()

    def _encher_resumos(self) -> None:
        self._encher_ferragens()
        self._encher_resumo_orlas()
        self._encher_placas()
        self._encher_lacagens()
        self._encher_por_artigo()

    def _encher_cabecalho(self) -> None:
        l = self.lista or {}
        n = len([x for x in l.get("linhas", []) if not x.get("apagada")])
        self.cabecalho.setText(
            f"<b>{self.obra}</b> · {n} linhas · gravação do iMos: "
            f"{l.get('gravacao_imos') or '?'} · importada: {l.get('importada_em', '?')} · "
            f"gravada: {l.get('gravada_em', '—')} por {l.get('gravada_por', '—')}"
            + (" · <span style='color:#C0392B'><b>SÓ PARA VER</b></span>" if self.so_ver else "")
            + "<br><span style='color:#7F8C8D'>ENSAIO: a Lista Material Excel da obra não é "
            "tocada.</span>"
        )

    def _avisos_por_celula(self) -> dict[tuple[int, str], str]:
        assert self.lista is not None
        avisos: dict[tuple[int, str], str] = {}
        for a in lmi.avisos_orlas(self.lista, self._aprovados):
            avisos[(a["id"], a["coluna"])] = (
                f"A orla {a['orla']} não parece da cor do material {a['material']}. "
                + ("Foi editada na lista." if a["editada"] else "Veio assim do iMos (não editada).")
            )
        cam = {a["chave"]: a for a in self.lista.get("avisos_cam", [])}
        for linha in self.lista["linhas"]:
            aviso = cam.get(linha["chave"])
            if aviso:
                avisos[(linha["id"], "Notas")] = "CAM: " + "; ".join(aviso["falhas"])
        return avisos

    def _encher_pecas(self) -> None:
        if self.lista is None:
            return
        self._a_encher = True
        avisos = self._avisos_por_celula()
        mostrar_apagadas = self.ver_apagadas.isChecked()
        linhas = [l for l in self.lista["linhas"] if mostrar_apagadas or not l.get("apagada")]
        cores = self.lista.get("cores", {})
        posicao = (self.tabela.currentRow(), self.tabela.currentColumn())
        rolagem = self.tabela.verticalScrollBar().value()
        self.tabela.setRowCount(len(linhas))
        riscado = QFont()
        riscado.setStrikeOut(True)
        for r, linha in enumerate(linhas):
            editadas = set(lmi.linhas_editadas(linha))
            saiu = linha.get("apagada") or linha.get("estado") == lmi.ESTADO_SAIU
            for c, coluna in enumerate(lmi.COLUNAS):
                item = QTableWidgetItem(lmi.valor(self.lista, linha, coluna))
                item.setData(Qt.ItemDataRole.UserRole, linha["id"])
                if coluna in lmi.SO_LEITURA or saiu or self.so_ver:
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if coluna in lmi.CALCULADAS:
                    item.setBackground(QBrush(COR_CALCULADA))
                    item.setToolTip(
                        "Calculada (como a fórmula do Excel): não se escreve aqui. "
                        + ("Vem da obra no Martelo." if coluna in
                           ("Cliente", "Ref_Cliente", "Processo") else
                           "Vem do Material." if coluna == "Esp.Mat" else
                           "Vem da Esp." if coluna == "Esp.Final" else
                           "É sempre a mesma (Cut-Rite).")
                    )
                elif coluna in ("ID", "ISPEC", "NCNO"):
                    item.setToolTip({
                        "ID": "Número da linha (o código Colar aponta para ele).",
                        "ISPEC": "Forma da peça no iMos (0 = retangular).",
                        "NCNO": "Nº das peças no iMos (código de barras): liga a linha ao "
                                "iMos para atualizar sem perder o trabalho.",
                    }[coluna])
                if coluna == "Material" and not saiu:
                    texto_esp = lmi.aviso_espessura(linha["v"])
                    if texto_esp:
                        item.setBackground(QBrush(COR_ESPESSURA))
                        item.setToolTip(texto_esp)
                cor = cores.get(f"{linha['id']}|{coluna}")
                if cor:
                    item.setBackground(QBrush(QColor(cor)))
                if linha.get("estado") == lmi.ESTADO_NOVA:
                    item.setBackground(QBrush(COR_NOVA))
                if coluna in linha.get("do_imos", []):
                    item.setBackground(QBrush(COR_DO_IMOS))
                if coluna in editadas:
                    item.setBackground(QBrush(COR_EDITADA))
                    item.setToolTip(f"Editada. No iMos: «{linha['base'].get(coluna, '')}».")
                aviso = avisos.get((linha["id"], coluna))
                if aviso and not saiu:
                    item.setForeground(QBrush(COR_AVISO))
                    item.setToolTip(aviso)
                if saiu:
                    item.setForeground(QBrush(COR_SAIU))
                    item.setFont(riscado)
                    item.setToolTip(
                        "Apagada na lista." if linha.get("apagada")
                        else "Esta peça já não está no iMos. Apague-a ou recupere-a (botão direito)."
                    )
                self.tabela.setItem(r, c, item)
        if not getattr(self, "_larguras_feitas", False):
            self.tabela.resizeColumnsToContents()
            for c, coluna in enumerate(lmi.COLUNAS):
                if coluna in ("Descricao", "Material", "Artigo", "Notas"):
                    self.tabela.setColumnWidth(c, min(self.tabela.columnWidth(c), 260))
            self._larguras_feitas = True
        self._a_encher = False
        self._aplicar_larguras("pecas")
        self._filtrar(self.pesquisa.text())
        if 0 <= posicao[0] < self.tabela.rowCount() and posicao[1] >= 0:
            self.tabela.setCurrentCell(*posicao)
        self.tabela.verticalScrollBar().setValue(rolagem)

    def _encher_colagens(self) -> None:
        if self.lista is None:
            return
        atual = self.lista_conjuntos.currentRow()
        self._conjuntos = lmi.conjuntos_colagem(self.lista)
        self.lista_conjuntos.blockSignals(True)
        self.lista_conjuntos.clear()
        for conjunto in self._conjuntos:
            n = conjunto.n_conjuntos
            texto = f"{conjunto.codigo}   ({n:.0f}×)" if abs(n - round(n)) < 0.01 else conjunto.codigo
            item = QListWidgetItem(("⚠ " if conjunto.avisos else "") + texto)
            item.setToolTip("\n".join(conjunto.avisos) or "Sem avisos.")
            self.lista_conjuntos.addItem(item)
        self.lista_conjuntos.blockSignals(False)
        self.separadores.setTabText(self.separadores.indexOf(self.pagina_colagens), f"Colagens ({len(self._conjuntos)})")
        if self._conjuntos:
            self.lista_conjuntos.setCurrentRow(min(max(atual, 0), len(self._conjuntos) - 1))
            self._mostrar_conjunto(self.lista_conjuntos.currentRow())
        else:
            self.desenho.mostrar(None)
            self.texto_conjunto.setText(
                "Ainda não há colagens. Escreva o código na coluna Colar das peças "
                "(ex.: 14+14_O4L, 20+21x2_OC2): as linhas com o mesmo código formam um conjunto."
            )

    def _encher_avisos(self) -> None:
        if self.lista is None:
            return
        cam = self.lista.get("avisos_cam", [])
        self.titulo_cam.setText(
            f"<b>CAM: {len(cam)} peça(s) com forma que a CNC não vai recortar.</b> "
            "Corrija no iMos (CAM / perfil de recorte / «Orla depois de CNC»), grave e carregue "
            "em «Atualizar do iMos»." if cam else "<b>CAM:</b> sem peças com forma por corrigir."
        )
        self.tabela_cam.setRowCount(len(cam))
        for r, a in enumerate(cam):
            for c, texto in enumerate(
                [a["descricao"], a["medidas"], a["artigo"], a["forma"], "; ".join(a["falhas"])]
            ):
                item = QTableWidgetItem(texto)
                item.setToolTip(texto)
                self.tabela_cam.setItem(r, c, item)
        self.tabela_cam.resizeColumnsToContents()
        self._aplicar_larguras("avisos_cam")
        orlas = lmi.avisos_orlas(self.lista, self._aprovados)
        # Um aviso por par material + orla (com as linhas onde aparece), para não encher.
        pares: dict[tuple[str, str], dict] = {}
        for a in orlas:
            grupo = pares.setdefault((a["material"], a["orla"]), {
                "material": a["material"], "orla": a["orla"], "ids": [], "lados": 0,
                "editadas": 0, "primeiro": a,
            })
            if a["id"] not in grupo["ids"]:
                grupo["ids"].append(a["id"])
            grupo["lados"] += 1
            grupo["editadas"] += 1 if a["editada"] else 0
        self.titulo_orlas.setText(
            f"<b>Orlas: {len(pares)} combinação(ões) material + orla que não parecem da mesma "
            f"cor ({len(orlas)} lado(s) de peça).</b> Muitas vêm do iMos sem ninguém as ter "
            "mudado. Corrija na linha; se for mesmo assim, carregue em «Esta combinação está "
            "certa»."
            + ("" if self._aprovados else " (Sem ligação ao Streamlit: só pela cor do nome.)")
            if orlas else "<b>Orlas:</b> todas parecem da cor do material."
        )
        self.tabela_orlas.setHorizontalHeaderLabels(
            ["Linhas (ID)", "Lados", "Material", "Orla", "Cores", "Origem",
             "Orlas da mesma cor (Streamlit e obra)"]
        )
        self.tabela_orlas.setRowCount(len(pares))
        nomes = {l["v"].get("Material", "") for l in self.lista["linhas"]}
        sinonimos = lmi.sinonimos_de_codigos(nomes | {m for m, _ in self._aprovados})
        usadas = {l["v"].get(c, "") for l in lmi.linhas_ativas(self.lista)
                  for c in lmi.COLUNAS_ORLA} - {""}
        for r, grupo in enumerate(pares.values()):
            primeiro = grupo["primeiro"]
            candidatas = sorted(o for (m, o) in self._aprovados if m == grupo["material"])
            mp = self._mp_materiais.get(grupo["material"], {})
            candidatas = [o for o in (mp.get("orla_04"), mp.get("orla_10")) if o] + candidatas
            sugestoes = lmi.orlas_sugeridas(grupo["material"], candidatas + sorted(usadas),
                                            sinonimos)
            valores = [
                ", ".join(str(i) for i in grupo["ids"]), str(grupo["lados"]), grupo["material"],
                grupo["orla"],
                f"material {'/'.join(primeiro['cor_material']) or '?'} · orla "
                f"{'/'.join(primeiro['cor_orla']) or '?'}",
                "veio do iMos" if not grupo["editadas"] else f"{grupo['editadas']} editada(s)",
                ", ".join(
                    s + (" (Ref " + ", ".join(self._refs_orla[(grupo["material"], s)]) + ")"
                         if (grupo["material"], s) in self._refs_orla else "")
                    for s in sugestoes
                ) or "— nenhuma da mesma cor no Streamlit nem nesta obra",
            ]
            for c, texto in enumerate(valores):
                item = QTableWidgetItem(texto)
                item.setToolTip(texto)
                item.setData(Qt.ItemDataRole.UserRole, grupo["primeiro"])
                self.tabela_orlas.setItem(r, c, item)
        self.tabela_orlas.resizeColumnsToContents()
        self.tabela_orlas.setColumnWidth(0, min(self.tabela_orlas.columnWidth(0), 220))
        self._aplicar_larguras("avisos_orlas")
        total = len(cam) + len(pares)
        self.separadores.setTabText(self.indice_avisos, f"Avisos ({total})" if total else "Avisos")

    def _encher_historico(self) -> None:
        if self.lista is None:
            return
        self.historico.setPlainText("\n".join(
            f"{h['quando']} · {h['quem']} · {h['o_que']}"
            for h in reversed(self.lista.get("historico", []))
        ))

    # ---- peças: edição ---------------------------------------------------------

    def _linha(self, ident: int) -> dict | None:
        assert self.lista is not None
        return next((l for l in self.lista["linhas"] if l["id"] == ident), None)

    def _celula_mudou(self, item: QTableWidgetItem) -> None:
        if self._a_encher or self.lista is None:
            return
        linha = self._linha(item.data(Qt.ItemDataRole.UserRole))
        coluna = lmi.COLUNAS[item.column()]
        if linha is None or not self._editavel(linha, coluna):
            return
        texto = item.text().strip()
        if coluna in lmi.COLUNAS_NUMERO:
            texto = lmi.avaliar(texto)
        if linha["v"].get(coluna, "") == texto:
            if item.text() != texto:
                self._a_encher = True
                item.setText(texto)
                self._a_encher = False
            return
        self._guardar_desfazer()
        linha["v"][coluna] = texto
        self._depois_de_mudar({coluna})

    def _depois_de_mudar(self, colunas: set[str] | None = None) -> None:
        """Volta a mostrar o que depende das colunas mudadas (None = tudo)."""
        self._marcar_alterada()
        self._encher_pecas()
        if colunas is None or colunas & {"Colar", "Comp.", "Larg.", "Esp", "Qt."}:
            self._encher_colagens()
        self._encher_resumos()
        if colunas is None or colunas & (set(lmi.COLUNAS_ORLA) | {"Material", "Notas"}):
            self._encher_avisos()
        self._encher_revisor()

    def _marcar_alterada(self) -> None:
        self.alterada = True
        self.status_label.setText("Há alterações por gravar.")

    def _editavel(self, linha: dict, coluna: str) -> bool:
        return not (
            self.so_ver or coluna in lmi.SO_LEITURA or linha.get("apagada")
            or linha.get("estado") == lmi.ESTADO_SAIU
        )

    def _definir(self, linha: dict, coluna: str, texto: str) -> bool:
        """Escreve numa célula (com as contas resolvidas). False = não se pode."""
        if not self._editavel(linha, coluna):
            return False
        texto = str(texto or "").strip()
        if coluna in lmi.COLUNAS_NUMERO:
            texto = lmi.avaliar(texto)
        linha["v"][coluna] = texto
        return True

    # ---- desfazer / refazer ----------------------------------------------------

    def _foto(self) -> str:
        assert self.lista is not None
        return json.dumps({k: self.lista.get(k) for k in
                           ("linhas", "cores", "orlas_aceites", "colagens")})

    def _guardar_desfazer(self) -> None:
        if self.lista is None:
            return
        self._desfazer.append(self._foto())
        del self._desfazer[:-MAX_DESFAZER]
        self._refazer.clear()

    def _repor_foto(self, foto: str) -> None:
        assert self.lista is not None
        self.lista.update(json.loads(foto))
        self._depois_de_mudar()

    def _desfazer_ultima(self) -> None:
        if not self._desfazer or self.lista is None or self.so_ver:
            self.status_label.setText("Nada para desfazer.")
            return
        self._refazer.append(self._foto())
        self._repor_foto(self._desfazer.pop())
        self.status_label.setText(
            f"Desfeito (Ctrl+Y refaz). Ainda pode desfazer {len(self._desfazer)} vez(es)."
        )

    def _refazer_ultima(self) -> None:
        if not self._refazer or self.lista is None:
            self.status_label.setText("Nada para refazer.")
            return
        self._desfazer.append(self._foto())
        self._repor_foto(self._refazer.pop())
        self.status_label.setText("Refeito.")

    # ---- seleção, colar, preencher, limpar -----------------------------------

    def _linhas_visiveis(self) -> list[int]:
        return [r for r in range(self.tabela.rowCount()) if not self.tabela.isRowHidden(r)]

    def _selecao(self) -> tuple[list[int], list[int]]:
        """As linhas (à vista) e colunas da seleção, de cima para baixo / esq. para dir."""
        indices = self.tabela.selectedIndexes()
        linhas = sorted({i.row() for i in indices if not self.tabela.isRowHidden(i.row())})
        colunas = sorted({i.column() for i in indices})
        return linhas, colunas

    def _linha_da_grelha(self, r: int) -> dict | None:
        item = self.tabela.item(r, 0)
        return self._linha(item.data(Qt.ItemDataRole.UserRole)) if item else None

    def _colar(self) -> None:
        if self.lista is None or self.so_ver:
            return
        texto = QGuiApplication.clipboard().text()
        if not texto:
            return
        blocos = [l.split("\t") for l in texto.rstrip("\r\n").replace("\r\n", "\n").split("\n")]
        linhas_sel, colunas_sel = self._selecao()
        if not linhas_sel:
            linhas_sel, colunas_sel = [self.tabela.currentRow()], [self.tabela.currentColumn()]
        if linhas_sel[0] < 0 or colunas_sel[0] < 0:
            return
        visiveis = self._linhas_visiveis()
        destinos: list[tuple[int, int, str]] = []
        if len(blocos) == 1 and len(blocos[0]) == 1:
            # Um valor só: vai para todas as células selecionadas (como no Excel).
            destinos = [(r, c, blocos[0][0]) for r in linhas_sel for c in colunas_sel]
        else:
            inicio = visiveis.index(linhas_sel[0]) if linhas_sel[0] in visiveis else 0
            for i, valores in enumerate(blocos):
                if inicio + i >= len(visiveis):
                    break
                for j, valor in enumerate(valores):
                    c = colunas_sel[0] + j
                    if c < len(lmi.COLUNAS):
                        destinos.append((visiveis[inicio + i], c, valor))
        self._escrever_destinos(destinos, "colado")

    def _escrever_destinos(self, destinos, verbo: str) -> None:
        self._guardar_desfazer()
        feitas, recusadas, mudadas = 0, 0, set()
        for r, c, valor in destinos:
            linha = self._linha_da_grelha(r)
            coluna = lmi.COLUNAS[c]
            if linha is not None and self._definir(linha, coluna, valor):
                feitas += 1
                mudadas.add(coluna)
            else:
                recusadas += 1
        if not feitas:
            self._desfazer.pop()
            self.status_label.setText(
                "Nada mudou: as células escolhidas não se podem editar (calculadas, ID, "
                "NCNO, ISPEC ou linhas riscadas)."
            )
            return
        self._depois_de_mudar(mudadas)
        self.status_label.setText(
            f"{feitas} célula(s) {verbo}(s)"
            + (f"; {recusadas} ficaram (não se podem editar)" if recusadas else "")
            + ". Ctrl+Z desfaz."
        )

    def _cortar(self) -> None:
        if self.so_ver:
            return
        copiar_selecao(self.tabela)
        self._limpar_celulas(verbo="cortada")

    def _limpar_celulas(self, verbo: str = "limpa") -> None:
        if self.lista is None or self.so_ver:
            return
        linhas_sel, colunas_sel = self._selecao()
        destinos = [(i.row(), i.column(), "") for i in self.tabela.selectedIndexes()
                    if not self.tabela.isRowHidden(i.row())]
        if destinos:
            self._escrever_destinos(destinos, verbo)

    def _preencher(self, direcao: str) -> None:
        """Preencher como o Excel: baixo/cima = o 1.º/último valor de cada coluna da
        seleção; direita/esquerda = o 1.º/último de cada linha."""
        if self.lista is None or self.so_ver:
            return
        linhas_sel, colunas_sel = self._selecao()
        if not linhas_sel or not colunas_sel:
            return
        destinos = []
        if direcao in ("baixo", "cima"):
            if len(linhas_sel) < 2:
                return
            origem = linhas_sel[0] if direcao == "baixo" else linhas_sel[-1]
            for c in colunas_sel:
                valor = self.tabela.item(origem, c).text() if self.tabela.item(origem, c) else ""
                destinos += [(r, c, valor) for r in linhas_sel if r != origem]
        else:
            if len(colunas_sel) < 2:
                return
            origem = colunas_sel[0] if direcao == "direita" else colunas_sel[-1]
            for r in linhas_sel:
                valor = self.tabela.item(r, origem).text() if self.tabela.item(r, origem) else ""
                destinos += [(r, c, valor) for c in colunas_sel if c != origem]
        self._escrever_destinos(destinos, "preenchida")

    def _pesquisar_substituir(self) -> None:
        if self.lista is None or self.so_ver:
            return
        editaveis = [c for c in lmi.COLUNAS if c not in lmi.SO_LEITURA]
        atual = lmi.COLUNAS[self.tabela.currentColumn()] if self.tabela.currentColumn() >= 0 else ""
        janela = PesquisarSubstituirDialog([self._titulo(c) for c in editaveis],
                                           self._titulo(atual), self)
        if janela.exec() != QDialog.DialogCode.Accepted:
            return
        procurar = janela.pesquisar.text()
        if not procurar:
            return
        novo = janela.substituir.text()
        titulo = janela.coluna.currentData()
        colunas = [c for c in editaveis if not titulo or self._titulo(c) == titulo]
        if janela.so_selecao.isChecked():
            celulas = {(i.row(), lmi.COLUNAS[i.column()]) for i in self.tabela.selectedIndexes()}
        else:
            celulas = None
        destinos = []
        for r in self._linhas_visiveis():
            for coluna in colunas:
                if celulas is not None and (r, coluna) not in celulas:
                    continue
                item = self.tabela.item(r, lmi.COLUNAS.index(coluna))
                texto = item.text() if item else ""
                if janela.celula_inteira.isChecked():
                    if texto == procurar:
                        destinos.append((r, lmi.COLUNAS.index(coluna), novo))
                elif procurar.casefold() in texto.casefold():
                    import re  # noqa: PLC0415

                    destinos.append((r, lmi.COLUNAS.index(coluna),
                                     re.sub(re.escape(procurar), novo.replace("\\", "\\\\"),
                                            texto, flags=re.I)))
        if not destinos:
            self.status_label.setText(f"«{procurar}» não foi encontrado nas células editáveis.")
            return
        self._escrever_destinos(destinos, "substituída")

    def _pintar(self, cor: str | None) -> None:
        if self.lista is None or self.so_ver:
            return
        self._guardar_desfazer()
        cores = self.lista.setdefault("cores", {})
        for i in self.tabela.selectedIndexes():
            linha = self._linha_da_grelha(i.row())
            if linha is None:
                continue
            chave = f"{linha['id']}|{lmi.COLUNAS[i.column()]}"
            if cor:
                cores[chave] = cor
            else:
                cores.pop(chave, None)
        self._marcar_alterada()
        self._encher_pecas()

    # ---- filtros por coluna ------------------------------------------------------

    def _filtro_coluna(self, c: int) -> None:
        if self.lista is None:
            return
        coluna = lmi.COLUNAS[c]
        valores = sorted(
            {self.tabela.item(r, c).text() for r in range(self.tabela.rowCount())
             if self.tabela.item(r, c)},
            key=lambda t: (lmi._chave_natural(t)),
        )
        janela = FiltroColunaDialog(self._titulo(coluna), valores, self._filtros.get(coluna),
                                    self)
        if janela.exec() != QDialog.DialogCode.Accepted:
            return
        escolhidos = janela.escolhidos()
        if escolhidos is None:
            self._filtros.pop(coluna, None)
        else:
            self._filtros[coluna] = escolhidos
        self._titulos_com_filtro()
        self._filtrar(self.pesquisa.text())

    def _titulos_com_filtro(self) -> None:
        for c, coluna in enumerate(lmi.COLUNAS):
            texto = self._titulo(coluna) + (" ▼" if coluna in self._filtros else "")
            self.tabela.horizontalHeaderItem(c).setText(texto)

    def _limpar_filtros(self) -> None:
        self._filtros.clear()
        self._titulos_com_filtro()
        self.pesquisa.clear()
        self._filtrar("")

    # ---- ordem das peças ---------------------------------------------------------

    def _ordenar(self) -> None:
        if self.lista is None or self.so_ver:
            return
        tem_colar = any(str(l["v"].get("Colar", "")).strip() for l in self.lista["linhas"])
        renumerar = False
        if not tem_colar:
            resposta = QMessageBox.question(
                self, "Ordenar peças",
                "Ordenar as peças pela lista de descrições.\n\nRenumerar também os IDs "
                "(1, 2, 3… pela nova ordem, como no Excel)?\nAinda não há códigos Colar, "
                "por isso pode renumerar sem estragar nada.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                | QMessageBox.StandardButton.Cancel,
            )
            if resposta == QMessageBox.StandardButton.Cancel:
                return
            renumerar = resposta == QMessageBox.StandardButton.Yes
        self._guardar_desfazer()
        renumerou = lmi.ordenar_lista(self.lista, self.ordem, renumerar=renumerar)
        self.lista.setdefault("historico", []).append({
            "quando": lmi._agora(), "quem": lmi.utilizador_atual(),
            "o_que": "Peças ordenadas pela lista de descrições"
                     + (" e IDs renumerados" if renumerou else ""),
        })
        self._depois_de_mudar()
        self._encher_historico()
        self.status_label.setText(
            "Peças ordenadas" + (" e IDs renumerados." if renumerou else
                                 " (os IDs ficaram: há códigos Colar que apontam para eles)."
                                 if tem_colar else ".")
            + " Ctrl+Z desfaz."
        )

    def _editar_ordem(self) -> None:
        descricoes = [l["v"].get("Descricao", "") for l in (self.lista or {}).get("linhas", [])]
        janela = OrdemPecasDialog(self.ordem, list(lmi.ORDEM_PADRAO), descricoes, self)
        if janela.exec() != QDialog.DialogCode.Accepted:
            return
        nova = janela.ordem()
        try:
            from app.db.session import SessionLocal  # noqa: PLC0415

            with SessionLocal() as session:
                lmi.gravar_ordem(session, nova)
        except Exception as erro:  # base do Martelo / permissões
            QMessageBox.warning(self, "Ordem das peças",
                                f"Não foi possível gravar a lista no Martelo:\n{erro}")
            return
        self.ordem = nova
        self.prefs["ordem_pecas"] = nova
        if self.lista is not None and not self.so_ver and QMessageBox.question(
            self, "Ordem das peças",
            "Lista gravada. Ordenar já as peças desta obra pela lista nova?",
        ) == QMessageBox.StandardButton.Yes:
            self._ordenar()
        else:
            self.status_label.setText("Lista da ordem das peças gravada.")

    def _gravar_prefs(self) -> bool:
        try:
            from app.db.session import SessionLocal  # noqa: PLC0415

            with SessionLocal() as session:
                lmi.gravar_preferencias(session, self.prefs)
        except Exception as erro:  # base do Martelo
            QMessageBox.warning(self, "Preferências",
                                f"Não foi possível gravar as preferências:\n{erro}")
            return False
        return True

    def _preferencias(self) -> None:
        janela = PreferenciasDialog(self.prefs, self._editar_ordem, self)
        if janela.exec() != QDialog.DialogCode.Accepted:
            return
        novas = janela.resultado()
        novas["ordem_pecas"] = self.ordem
        self.prefs = novas
        if self._gravar_prefs():
            self.status_label.setText("Preferências gravadas (só para si).")
        self._aplicar_colunas_ocultas()
        self._encher_resumos()
        self._encher_revisor()

    def _exportar(self, escolhidos: list[str] | None = None) -> None:
        if self.lista is None:
            return
        pasta = self.caminho.parent
        if escolhidos is None:
            janela = ExportarDialog(self.prefs.get("exportar", []), pasta, self)
            if janela.exec() != QDialog.DialogCode.Accepted:
                return
            escolhidos = janela.escolhidos()
            abrir = janela.abrir.isChecked()
            self.prefs["exportar"] = escolhidos
            self._gravar_prefs()
        else:
            abrir = True
        if not escolhidos:
            return
        margem = float(self.prefs.get("margem_orlas", 8)) / 100
        desperdicio = float(self.prefs.get("desperdicio_placas", 20)) / 100
        base = pasta / f"LMI_{self.obra}"
        tarefas = {
            "pdf_pecas": lambda: exportar.pdf_pecas(Path(f"{base}_PECAS.pdf"), self.lista,
                                                    self.prefs.get("colunas_ocultas", [])),
            "pdf_artigo": lambda: exportar.pdf_por_artigo(
                Path(f"{base}_POR_ARTIGO.pdf"), self.lista, self._ocultas_artigo(),
                self.lista.get("quebras_artigo", [])),
            "pdf_ferragens": lambda: exportar.pdf_ferragens(
                Path(f"{base}_FERRAGENS.pdf"), lmi.ferragens_da_lista(self.lista), self.lista,
                {g["ref_phc"]: self._imagem_ferragem(g)
                 for g in lmi.ferragens_da_lista(self.lista) if g["ref_phc"]}),
            "pdf_colagens": lambda: exportar_pdf_colagens(Path(f"{base}_COLAGENS.pdf"), self.obra,
                                                          self._conjuntos)
            if self._conjuntos else None,
            "pdf_orlas": lambda: exportar.pdf_orlas(Path(f"{base}_ORLAS.pdf"), self.lista,
                                                    self._refs_orla, margem),
            "pdf_placas": lambda: exportar.pdf_placas(Path(f"{base}_PLACAS.pdf"), self.lista,
                                                      self._placas, desperdicio),
            "pdf_lacagens": lambda: exportar.pdf_lacagem(Path(f"{base}_LACAGEM.pdf"), self.lista)
            if lmi.pecas_para_lacar(self.lista) else None,
            "excel": lambda: exportar.excel(pasta / f"Lista_Material_{self.obra}_INTEGRADA.xlsx",
                                            self.lista, margem=margem, desperdicio=desperdicio,
                                            placas=self._placas,
                                            ferragens=lmi.ferragens_da_lista(self.lista),
                                            ocultar=self._ocultas_artigo(),
                                            quebras=self.lista.get("quebras_artigo", []),
                                            refs=self._refs_orla),
        }
        feitos, falhas, vazios = [], [], []
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            for codigo in escolhidos:
                try:
                    caminho = tarefas[codigo]()
                    if caminho:
                        feitos.append(Path(caminho).name)
                    else:
                        vazios.append("colagens: não há" if codigo == "pdf_colagens"
                                      else "lacagem: nenhuma peça com Tipo_Lacagem")
                except Exception as erro:  # ficheiro aberto, rede
                    falhas.append(f"{codigo}: {erro}")
        finally:
            QApplication.restoreOverrideCursor()
        if "exportar" not in self.lista.get("fases", {}) and feitos and not self.so_ver:
            lmi.marcar_fase(self.lista, "exportar", "feita")
            self._marcar_alterada()
            self._encher_fases()
        self.status_label.setText(
            f"Exportado para {pasta}: {', '.join(feitos) or 'nada'}."
            + (f" Nada para exportar em: {'; '.join(vazios)}." if vazios else "")
            + (f" Falhou: {'; '.join(falhas)}" if falhas else "")
        )
        if falhas:
            QMessageBox.warning(self, "Exportar", "Alguns ficheiros não foram criados:\n\n"
                                + "\n".join(falhas))
        if abrir and feitos:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(pasta)))

    def _enviar_para_cutrite(self) -> None:
        if self.lista is None:
            return
        if self._enviar_cutrite is None:
            QMessageBox.information(self, "Enviar Cut-Rite",
                                    "Abra a lista a partir da Produção para enviar ao Cut-Rite.")
            return
        erros = [a for a in self._revisao if a.gravidade == "erro"]
        if erros and QMessageBox.question(
            self, "Enviar Cut-Rite",
            f"O Revisor tem {len(erros)} erro(s), ex.:\n• "
            + "\n• ".join(a.texto for a in erros[:5])
            + "\n\nEnviar na mesma?",
        ) != QMessageBox.StandardButton.Yes:
            return
        if self.alterada and not self.so_ver:
            self._gravar()
        destino = self.caminho.parent / f"Lista_Material_{self.obra}_INTEGRADA.xlsx"
        try:
            exportar.excel(destino, self.lista,
                           margem=float(self.prefs.get("margem_orlas", 8)) / 100,
                           desperdicio=float(self.prefs.get("desperdicio_placas", 20)) / 100,
                           placas=self._placas, ferragens=lmi.ferragens_da_lista(self.lista),
                           refs=self._refs_orla)
        except Exception as erro:
            QMessageBox.warning(self, "Enviar Cut-Rite", f"Não foi possível gravar o Excel:\n{erro}")
            return
        if not self.so_ver:
            lmi.marcar_fase(self.lista, "cutrite", "curso")
            self._marcar_alterada()
            self._encher_fases()
        self.status_label.setText(f"Excel gravado ({destino.name}) e enviado para o CUT-RITE…")
        self._enviar_cutrite(destino)

    def _ids_selecionados(self) -> list[int]:
        ids = []
        for item in self.tabela.selectedItems():
            ident = item.data(Qt.ItemDataRole.UserRole)
            if ident not in ids:
                ids.append(ident)
        return ids

    def _menu_pecas(self, posicao) -> None:
        if self.lista is None:
            return
        menu = QMenu(self)
        menu.setToolTipsVisible(True)
        copiar = menu.addAction(icone_simbolo("⧉"), "Copiar\tCtrl+C")
        copiar_linha = menu.addAction(icone_simbolo("☰"), "Copiar as linhas inteiras (com títulos)")
        if self.so_ver:
            escolha = menu.exec(self.tabela.viewport().mapToGlobal(posicao))
            if escolha == copiar:
                copiar_selecao(self.tabela)
            elif escolha == copiar_linha:
                self._copiar_linhas()
            return
        colar = menu.addAction(icone_simbolo("📋"), "Colar\tCtrl+V")
        cortar = menu.addAction(icone_simbolo("✂"), "Cortar\tCtrl+X")
        limpar = menu.addAction(icone("acao_limpar"), "Limpar conteúdo\tDelete")
        menu.addSeparator()
        sub_preencher = menu.addMenu(icone_simbolo("⇣"), "Preencher")
        p_baixo = sub_preencher.addAction(icone_simbolo("↓"), "Para baixo\tCtrl+D")
        p_cima = sub_preencher.addAction(icone_simbolo("↑"), "Para cima")
        p_direita = sub_preencher.addAction(icone_simbolo("→"), "Para a direita\tCtrl+R")
        p_esquerda = sub_preencher.addAction(icone_simbolo("←"), "Para a esquerda")
        colar_linhas = menu.addAction(icone_simbolo("⧈"), "Colar as linhas escolhidas…")
        colar_linhas.setToolTip("Escrever o código Colar nas linhas escolhidas (peças a colar "
                                "umas às outras), com as orlas e a CNC antes/depois.")
        sub_inserir = menu.addMenu(icone("acao_adicionar"), "Inserir linha")
        i_vazia_cima = sub_inserir.addAction(icone_simbolo("⤒"), "Vazia, acima")
        i_vazia_baixo = sub_inserir.addAction(icone_simbolo("⤓"), "Vazia, abaixo")
        i_copia = sub_inserir.addAction(icone_simbolo("⧉"), "Cópia desta linha, abaixo")
        menu.addSeparator()
        menu_de_cores(menu, CORES_PREENCHIMENTO, self._pintar)
        acoes_cor: dict = {}
        menu.addSeparator()
        filtrar = menu.addAction(icone_simbolo("▼"), "Filtrar por este valor")
        tirar_filtros = menu.addAction(icone_simbolo("⊘"), "Limpar filtros")
        substituir = menu.addAction(icone_simbolo("⇄"), "Pesquisar e substituir…\tCtrl+H")
        menu.addSeparator()
        repor = menu.addAction(icone("atualizar"), "Repor o valor do iMos nas células escolhidas")
        apagar = menu.addAction(icone("orcamento_eliminar"), "Apagar linha(s) (fica riscada)")
        recuperar = menu.addAction(icone_simbolo("↶"), "Recuperar linha(s)")
        aceitar = menu.addAction(icone_simbolo("✔", "#2E7D4F"),
                                 "Esta orla está certa para este material")
        menu.addSeparator()
        desfazer = menu.addAction(icone_simbolo("↺"), f"Desfazer\tCtrl+Z ({len(self._desfazer)})")
        desfazer.setEnabled(bool(self._desfazer))
        escolha = menu.exec(self.tabela.viewport().mapToGlobal(posicao))
        if escolha is None:
            return
        simples = {
            copiar: lambda: copiar_selecao(self.tabela), copiar_linha: self._copiar_linhas,
            colar: self._colar, cortar: self._cortar, limpar: self._limpar_celulas,
            p_baixo: lambda: self._preencher("baixo"), p_cima: lambda: self._preencher("cima"),
            p_direita: lambda: self._preencher("direita"),
            p_esquerda: lambda: self._preencher("esquerda"),
            substituir: self._pesquisar_substituir, desfazer: self._desfazer_ultima,
            tirar_filtros: self._limpar_filtros, colar_linhas: self._assistente_colar,
        }
        if escolha in simples:
            simples[escolha]()
            return
        if escolha in acoes_cor:
            self._pintar(acoes_cor[escolha])
            return
        itens = self.tabela.selectedItems()
        if escolha == filtrar:
            item = self.tabela.currentItem()
            if item is not None:
                self._filtros[lmi.COLUNAS[item.column()]] = {item.text()}
                self._titulos_com_filtro()
                self._filtrar(self.pesquisa.text())
            return
        self._guardar_desfazer()
        if escolha == repor:
            for item in itens:
                linha = self._linha(item.data(Qt.ItemDataRole.UserRole))
                coluna = lmi.COLUNAS[item.column()]
                if linha and coluna in linha["base"]:
                    linha["v"][coluna] = linha["base"][coluna]
        elif escolha in (i_vazia_cima, i_vazia_baixo, i_copia):
            atual = self.tabela.currentItem() or (itens[0] if itens else None)
            origem = self._linha(atual.data(Qt.ItemDataRole.UserRole)) if atual else None
            novo_id = max((l["id"] for l in self.lista["linhas"]), default=0) + 1
            if escolha == i_copia and origem:
                v = dict(origem["v"])
            else:
                v = {c: "" for c in lmi.COLUNAS if c not in lmi.CALCULADAS}
            v["ID"], v["NCNO"] = str(novo_id), ""
            if origem:
                indice = self.lista["linhas"].index(origem) + (0 if escolha == i_vazia_cima else 1)
            else:
                indice = len(self.lista["linhas"])
            self.lista["linhas"].insert(indice, {
                "id": novo_id, "chave": f"manual:{novo_id}", "v": v, "base": {},
                "estado": lmi.ESTADO_MANUAL, "apagada": False, "do_imos": [],
            })
        elif escolha in (apagar, recuperar):
            for ident in self._ids_selecionados():
                linha = self._linha(ident)
                if linha:
                    linha["apagada"] = escolha == apagar
                    if escolha == recuperar and linha.get("estado") == lmi.ESTADO_SAIU:
                        linha["estado"] = ""
        elif escolha == aceitar and itens:
            for item in itens:
                coluna = lmi.COLUNAS[item.column()]
                linha = self._linha(item.data(Qt.ItemDataRole.UserRole))
                if linha and coluna in lmi.COLUNAS_ORLA and linha["v"].get(coluna):
                    par = [linha["v"].get("Material", ""), linha["v"][coluna]]
                    if par not in self.lista["orlas_aceites"]:
                        self.lista["orlas_aceites"].append(par)
        self._depois_de_mudar()

    def _assistente_colar(self) -> None:
        """Como o menu Colar do Excel (frmColar): escreve o código nas linhas escolhidas."""
        if self.lista is None or self.so_ver:
            return
        ids = [i for i in self._ids_selecionados() if self._linha(i)]
        if not ids:
            return
        from app.domain import codigo_colar  # noqa: PLC0415
        from app.ui.widgets.lista_material_extras import ColarDialog  # noqa: PLC0415

        linhas = [self._linha(i) for i in ids]
        janela = ColarDialog(linhas, self)
        if janela.exec() != QDialog.DialogCode.Accepted:
            return
        codigo = janela.codigo()
        texto = codigo_colar.montar(codigo)
        try:
            codigo_colar.ler(texto)
        except ValueError as erro:
            QMessageBox.warning(self, "Colar", f"O código «{texto}» não está certo: {erro}.")
            return
        self._guardar_desfazer()
        for linha in linhas:
            linha["v"]["Colar"] = texto
            if janela.orla_depois():
                notas = re.sub(r"\s*Orla depois de colar:\s*\S+", "", linha["v"].get("Notas", ""))
                linha["v"]["Notas"] = (notas + f" Orla depois de colar: {janela.orla_depois()}").strip()
        self._depois_de_mudar({"Colar", "Notas"})
        self.separadores.setCurrentWidget(self.pagina_colagens)
        self.status_label.setText(f"Código Colar «{texto}» escrito em {len(linhas)} linha(s). "
                                  "Ctrl+Z desfaz.")

    def _copiar_linhas(self) -> None:
        linhas = sorted({i.row() for i in self.tabela.selectedIndexes()
                         if not self.tabela.isRowHidden(i.row())})
        if not linhas:
            return
        texto = ["\t".join(self._titulo(c) for c in lmi.COLUNAS)]
        for r in linhas:
            texto.append("\t".join(
                (self.tabela.item(r, c).text() if self.tabela.item(r, c) else "")
                for c in range(len(lmi.COLUNAS))
            ))
        QGuiApplication.clipboard().setText("\r\n".join(texto))
        self.status_label.setText(f"{len(linhas)} linha(s) copiada(s), com os títulos.")

    def _filtrar(self, texto: str) -> None:
        texto = (texto or "").strip().casefold()
        colunas_filtro = [(lmi.COLUNAS.index(c), v) for c, v in self._filtros.items()]
        escondidas = 0
        for r in range(self.tabela.rowCount()):
            def celula(c: int) -> str:
                item = self.tabela.item(r, c)
                return item.text() if item else ""

            mostrar = (not texto or any(
                texto in celula(c).casefold() for c in range(self.tabela.columnCount())
            )) and all(celula(c) in valores for c, valores in colunas_filtro)
            self.tabela.setRowHidden(r, not mostrar)
            escondidas += 0 if mostrar else 1
        if escondidas and (texto or self._filtros):
            self.status_label.setText(
                f"Filtro: {self.tabela.rowCount() - escondidas} de {self.tabela.rowCount()} "
                "linhas à vista («Limpar filtros» mostra todas)."
            )

    def _soma_selecao(self) -> None:
        valores = []
        indices = self.tabela.selectedIndexes()
        for indice in indices:
            item = self.tabela.item(indice.row(), indice.column())
            try:
                valores.append(float(item.text().replace(",", ".")))
            except (AttributeError, ValueError):
                pass
        if len(indices) > 1:
            texto = f"Seleção: {len(indices)} células"
            if valores:
                texto += (f" · {len(valores)} números · soma {sum(valores):g} · "
                          f"média {sum(valores) / len(valores):.1f}")
            self.status_label.setText(texto + " · Ctrl+C copia.")

    # ---- separadores de resumo ---------------------------------------------------

    @staticmethod
    def _num(valor: float, casas: int = 1) -> str:
        texto = f"{valor:,.{casas}f}"
        return texto.replace(",", " ").replace(".", ",").replace(" ", ".")

    def _encher_tabela(self, tabela: QTableWidget, linhas: list[list[str]],
                       numeros: set[int]) -> None:
        tabela.setRowCount(len(linhas))
        for r, valores in enumerate(linhas):
            for c, texto in enumerate(valores):
                item = QTableWidgetItem(texto)
                item.setToolTip(texto)
                if c in numeros:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                tabela.setItem(r, c, item)
        tabela.resizeColumnsToContents()

    def _encher_resumo_orlas(self) -> None:
        if self.lista is None:
            return
        margem = float(self.prefs.get("margem_orlas", 8)) / 100
        resumo = lmi.resumo_orlas(self.lista, margem=margem)
        nomes = {l["v"].get("Material", "") for l in self.lista["linhas"]}
        sinonimos = lmi.sinonimos_de_codigos(nomes | {m for m, _ in self._aprovados})
        sem_ref = 0
        linhas = []
        for g in resumo:
            refs = self._refs_orla.get((g["material_lista"], g["orla"]), [])
            sem_ref += 0 if refs else 1
            combina = lmi.orla_combina(g["material_lista"], g["orla"], sinonimos)
            linhas.append([
                g["material"], g["orla"], str(g["lados"]), g["larg_x_esp"], self._num(g["ml"]),
                str(g["ml_final"]), ", ".join(refs) or "— sem ligação no Streamlit",
                {True: "✔ mesma cor", False: "⚠ outra cor", None: "—"}[combina],
                ", ".join(str(i) for i in g["ids"]),
            ])
        self._encher_tabela(self.tabela_resumo_orlas, linhas, {2, 4, 5})
        self.tabela_resumo_orlas.setColumnWidth(8, 300)
        self._aplicar_larguras("orlas_resumo")
        self.titulo_resumo_orlas.setText(
            f"<b>Resumo por material: {len(resumo)} pares material + orla.</b> ML × Qt + "
            f"{margem:.0%} (Preferências), arredondado ao metro; ESQ/DIR no Comp, CIMA/BAIXO na "
            "Larg; fita pela espessura da peça (até 12 mm → 15, 16 → 19, 19 → 22, 22 → 25…). Só "
            "conta PVC/FOL/ABS/LASER. Peça com outra espessura: o material aparece com ela."
            + ("" if self._aprovados else " <i>(Sem ligação ao Streamlit.)</i>")
        )
        encomenda = lmi.encomenda_orlas(resumo, self._refs_orla,
                                        self.lista.get("orlas_encomenda", {}))
        self._a_encher = True
        self.tabela_encomenda.setRowCount(len(encomenda))
        for r, e in enumerate(encomenda):
            valores = [e["orla"], e["larg_x_esp"], str(e["ml_final"]), "", e["stock"], e["obs"],
                       ", ".join(e["materiais"])]
            for c, texto in enumerate(valores):
                item = QTableWidgetItem(texto)
                item.setData(Qt.ItemDataRole.UserRole, e["chave"])
                if c not in (4, 5) or self.so_ver:
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                else:
                    item.setToolTip("Duplo clique para escrever (fica gravado na lista).")
                if c == 2:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.tabela_encomenda.setItem(r, c, item)
            if len(e["refs"]) > 1 and not self.so_ver:
                combo = ComboSemScroll()
                combo.addItem("— escolher —", "")
                for ref in e["refs"]:
                    combo.addItem(ref, ref)
                combo.setCurrentIndex(max(combo.findData(e["ref"]), 0))
                combo.setToolTip("O Streamlit tem várias Ref PHC para esta orla: escolha a que se encomenda.")
                combo.currentIndexChanged.connect(
                    lambda _i, chave=e["chave"], cb=combo: self._escolher_ref_orla(chave, cb.currentData()))
                self.tabela_encomenda.setCellWidget(r, 3, combo)
            else:
                self.tabela_encomenda.removeCellWidget(r, 3)
                item = self.tabela_encomenda.item(r, 3)
                item.setText(e["ref"] or "— sem Ref PHC")
        self._a_encher = False
        self.tabela_encomenda.resizeColumnsToContents()
        self.tabela_encomenda.setColumnWidth(3, max(self.tabela_encomenda.columnWidth(3), 150))
        self._aplicar_larguras("orlas_encomenda")
        total = sum(e["ml_final"] for e in encomenda)
        self.titulo_encomenda.setText(
            f"<b>Encomenda de orlas: {len(encomenda)} orlas · {total} ML.</b> Por orla e largura de "
            f"fita, a somar os materiais. {len(resumo) - sem_ref} de {len(resumo)} pares têm Ref PHC "
            "no Streamlit. O botão Exportar tira o PDF/Excel para encomendar."
        )
        self.separadores.setTabText(self.separadores.indexOf(self.pagina_orlas),
                                    f"Orlas ({len(encomenda)})")

    def _encomenda_mudou(self, item: QTableWidgetItem) -> None:
        if self._a_encher or self.lista is None or item.column() not in (4, 5):
            return
        chave = item.data(Qt.ItemDataRole.UserRole)
        dados = self.lista.setdefault("orlas_encomenda", {}).setdefault(chave, {})
        dados["stock" if item.column() == 4 else "obs"] = item.text().strip()
        self._marcar_alterada()

    def _escolher_ref_orla(self, chave: str, ref: str) -> None:
        if self.lista is None:
            return
        self.lista.setdefault("orlas_encomenda", {}).setdefault(chave, {})["ref"] = ref or ""
        self._marcar_alterada()

    def _imagem_material(self, material: str) -> tuple[Path | None, str]:
        """A imagem do material: a escolhida na lista, a das Matérias-Primas, a do iMos."""
        escolhida = (self.lista or {}).get("imagens_material", {}).get(material)
        if escolhida:
            caminho = self.caminho.parent / escolhida
            if caminho.is_file():
                return caminho, "escolhida na lista"
        mp = self._mp_materiais.get(material, {}).get("imagem")
        if mp and Path(mp).is_file():
            return Path(mp), "Matérias-Primas"
        indice = getattr(self, "_indice_texturas", None)
        if indice is None:
            indice = self._indice_texturas = lmi.indice_texturas()
        caminho = lmi.textura_do_render(self._materiais.get(material, {}).get("render", ""), indice)
        return (caminho, "iMos") if caminho else (None, "")

    def _encher_placas(self) -> None:
        if self.lista is None:
            return
        from PySide6.QtGui import QIcon  # noqa: PLC0415

        desperdicio = float(self.prefs.get("desperdicio_placas", 20)) / 100
        resumo = lmi.resumo_placas(self.lista, desperdicio)
        self.tabela_placas.setRowCount(len(resumo))
        total = 0
        for r, g in enumerate(resumo):
            placa = self._placas.get(g["material"])
            n = lmi.placas_estimadas(g["m2_desperdicio"], placa)
            total += n or 0
            imagem = QTableWidgetItem()
            caminho, origem = self._imagem_material(g["material"])
            textura = pixmap_textura(caminho)
            if textura is not None:
                imagem.setIcon(QIcon(textura))
                imagem.setToolTip(dica_imagem(caminho, g["material"]))
            else:
                imagem.setText("sem imagem")
                imagem.setToolTip("Sem imagem no iMos nem nas Matérias-Primas. Botão direito › "
                                  "Escolher imagem… ou Ver no site do fabricante.")
            imagem.setData(Qt.ItemDataRole.UserRole, g["material"])
            self.tabela_placas.setItem(r, 0, imagem)
            if placa:
                validacao = {"igual": "✔ igual no Woodstore",
                             "parecido": "⚠ não está igual (parecido)"}.get(placa["estado"], "")
            else:
                validacao = ("? sem ligação ao Woodstore" if self._aviso_woodstore
                             else "✖ não existe no Woodstore")
            valores = [
                g["material"], placa["codigo"] if placa else "—", validacao,
                f"{placa['comp']:.0f}" if placa else "—", f"{placa['larg']:.0f}" if placa else "—",
                g["esp"], str(g["linhas"]), self._num(g["pecas"], 0), self._num(g["m2"], 2),
                self._num(g["m2_desperdicio"], 2), str(n) if n else "—",
                self._num(placa["disponivel"], 0) if placa else "—", origem or "—",
            ]
            for c, texto in enumerate(valores, start=1):
                item = QTableWidgetItem(texto)
                item.setToolTip(texto)
                item.setData(Qt.ItemDataRole.UserRole, g["material"])
                if c in (4, 5, 6, 7, 8, 9, 10, 11, 12):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if c == 3:
                    cor = {"✔": "#2E7D4F", "⚠": "#B9770E", "✖": "#C0392B"}.get(texto[:1], "#7F8C8D")
                    item.setForeground(QBrush(QColor(cor)))
                    if placa and placa["estado"] == "parecido":
                        item.setToolTip(f"O material da lista não existe com este nome no "
                                        f"Woodstore; o mais parecido é {placa['codigo']}. Corrija o "
                                        "nome no iMos (senão o Cut-Rite não corta).")
                if c == 12 and placa and placa["disponivel"] < 0:
                    item.setForeground(QBrush(QColor("#C0392B")))
                    item.setToolTip("Disponível negativo: há mais reservado do que em stock.")
                self.tabela_placas.setItem(r, c, item)
        self.tabela_placas.resizeColumnsToContents()
        self.tabela_placas.setColumnWidth(0, 100)
        self._aplicar_larguras("placas")
        self.titulo_placas.setText(
            f"<b>{len(resumo)} materiais · {total or '—'} placas estimadas</b> (m² com "
            f"{desperdicio:.0%} de desperdício ÷ área da placa do Woodstore). O consumo real "
            "vem do plano do Cut-Rite."
            + (f" <span style='color:#C0392B'>Woodstore: {self._aviso_woodstore}</span>"
               if self._aviso_woodstore else "")
        )
        self.separadores.setTabText(self.separadores.indexOf(
            self.tabela_placas.parentWidget()), f"Placas ({len(resumo)})")

    def _menu_placas(self, posicao) -> None:
        item = self.tabela_placas.itemAt(posicao)
        if item is None or self.lista is None:
            return
        material = item.data(Qt.ItemDataRole.UserRole)
        menu = QMenu(self)
        escolher = menu.addAction(icone_simbolo("🖼"), "Escolher imagem…")
        site = menu.addAction(icone_simbolo("🌐"), "Ver no site do fabricante")
        repor = menu.addAction(icone("atualizar"), "Voltar à imagem do iMos / Matérias-Primas")
        copiar = menu.addAction(icone_simbolo("⧉"), "Copiar")
        escolher.setEnabled(not self.so_ver)
        repor.setEnabled(not self.so_ver and material in self.lista.get("imagens_material", {}))
        escolha = menu.exec(self.tabela_placas.viewport().mapToGlobal(posicao))
        if escolha == copiar:
            copiar_selecao(self.tabela_placas)
        elif escolha == site:
            fabricante = (self._materiais.get(material, {}).get("fabricante")
                          or self._mp_materiais.get(material, {}).get("fabricante", ""))
            link = self._mp_materiais.get(material, {}).get("link") or \
                lmi.pagina_fabricante(material, fabricante)
            QDesktopServices.openUrl(QUrl(link))
            self.status_label.setText(f"Aberto no navegador: {link}. Guarde a imagem e use "
                                      "«Escolher imagem…».")
        elif escolha == escolher:
            ficheiro, _ = QFileDialog.getOpenFileName(
                self, f"Imagem de {material}", "", "Imagens (*.jpg *.jpeg *.png *.bmp)")
            if not ficheiro:
                return
            import shutil  # noqa: PLC0415

            pasta = self.caminho.parent / "_IMAGENS"
            pasta.mkdir(parents=True, exist_ok=True)
            nome = re.sub(r"[^A-Za-z0-9_.-]+", "_", material) + Path(ficheiro).suffix.lower()
            destino = pasta / nome
            if destino.exists():
                exportar.guardar_antigo(destino)
            shutil.copyfile(ficheiro, destino)
            self.lista.setdefault("imagens_material", {})[material] = f"_IMAGENS/{nome}"
            self._marcar_alterada()
            self._encher_placas()
        elif escolha == repor:
            self.lista["imagens_material"].pop(material, None)
            self._marcar_alterada()
            self._encher_placas()

    def _encher_lacagens(self) -> None:
        if self.lista is None:
            return
        candidatas = lmi.candidatas_lacagem(self.lista)
        self.tabela_lacagens.setRowCount(len(candidatas))
        for r, linha in enumerate(candidatas):
            v = linha["v"]
            orlas = " / ".join(v.get(c, "") for c in lmi.COLUNAS_ORLA if v.get(c, ""))
            valores = [str(linha["id"]), v.get("Descricao", ""), v.get("Material", ""),
                       v.get("Comp.", ""), v.get("Larg.", ""), v.get("Qt.", ""), orlas,
                       v.get("Notas", "")]
            for c, texto in enumerate(valores):
                item = QTableWidgetItem(texto)
                item.setToolTip(texto)
                self.tabela_lacagens.setItem(r, c, item)
            combo = ComboSemScroll()
            for tipo in lmi.TIPOS_LACAGEM:
                combo.addItem(tipo or "—", tipo)
            atual = v.get("Tipo_Lacagem", "")
            if combo.findData(atual) < 0:
                combo.addItem(atual, atual)
            combo.setCurrentIndex(combo.findData(atual))
            combo.setEnabled(not self.so_ver)
            combo.setToolTip("O tipo de lacagem desta peça (fica na coluna Tipo_Lacagem).")
            combo.currentIndexChanged.connect(
                lambda _i, ident=linha["id"], cb=combo: self._mudar_lacagem(ident, cb.currentData())
            )
            self.tabela_lacagens.setCellWidget(r, 8, combo)
        self.tabela_lacagens.resizeColumnsToContents()
        self.tabela_lacagens.setColumnWidth(8, 150)
        self._aplicar_larguras("lacagens")
        com_tipo = sum(1 for l in candidatas if l["v"].get("Tipo_Lacagem"))
        dados = self.lista.get("lacagem", {})
        for chave, campo in self.campos_lacagem.items():
            if not campo.hasFocus():
                campo.setText(dados.get(chave, ""))
            campo.setReadOnly(self.so_ver)
        self.titulo_lacagens.setText(
            f"<b>{len(candidatas)} peça(s) com orla LACAR ou lacagem nas Notas</b> · "
            f"{com_tipo} com Tipo_Lacagem (estas vão no PDF do fornecedor)."
        )
        self.separadores.setTabText(self.separadores.indexOf(
            self.tabela_lacagens.parentWidget()), f"Lacagens ({len(candidatas)})")

    def _mudar_lacagem(self, ident: int, tipo: str) -> None:
        linha = self._linha(ident)
        if linha is None or self.so_ver or linha["v"].get("Tipo_Lacagem", "") == (tipo or ""):
            return
        self._guardar_desfazer()
        linha["v"]["Tipo_Lacagem"] = tipo or ""
        self._marcar_alterada()
        self._encher_pecas()
        self.status_label.setText(f"Tipo_Lacagem da linha {ident}: {tipo or '—'}.")

    def _encher_por_artigo(self) -> None:
        if self.lista is None:
            return
        self.ocultar_gaveteiro.blockSignals(True)
        self.ocultar_gaveteiro.setChecked(bool(self.prefs.get("ocultar_gaveteiro")))
        self.ocultar_gaveteiro.blockSignals(False)
        pares = exportar.linhas_por_artigo(self.lista, self._ocultas_artigo())
        artigos = list(dict.fromkeys(a for a, _ in pares))
        quebras = set(self.lista.get("quebras_artigo", []))
        self.tabela_artigos.setRowCount(len(pares))
        for r, (artigo, linha) in enumerate(pares):
            fundo = QBrush(QColor(exportar.cor_do_artigo(artigos, artigo)))
            quebra = artigo in quebras and (r == 0 or pares[r - 1][0] != artigo)
            for c, (coluna, _t) in enumerate(exportar.POR_ARTIGO):
                item = QTableWidgetItem(exportar.valor_celula(self.lista, linha, coluna))
                if c < exportar.COLUNAS_COM_COR_ARTIGO:
                    item.setBackground(fundo)
                item.setData(Qt.ItemDataRole.UserRole, linha["id"])
                if quebra:
                    fonte = item.font()
                    fonte.setOverline(True)
                    item.setFont(fonte)
                    item.setToolTip("Página nova começa aqui (Pré-visualizar e quebras…).")
                self.tabela_artigos.setItem(r, c, item)
        self.tabela_artigos.resizeColumnsToContents()
        for c, (coluna, _t) in enumerate(exportar.POR_ARTIGO):
            if coluna in ("Material", "Notas", "Artigo", "Descricao"):
                self.tabela_artigos.setColumnWidth(c, min(self.tabela_artigos.columnWidth(c), 240))
        self._aplicar_larguras("artigos")
        self.titulo_artigos.setText(
            f"<b>{len(artigos)} artigos · {len(pares)} linhas</b> · {len(quebras)} quebra(s) de "
            "página. Colunas da LISTAGEM_por_Artigo do Excel, uma cor por artigo; o PDF sai em A3 "
            "horizontal."
        )
        self.separadores.setTabText(self.separadores.indexOf(
            self.tabela_artigos.parentWidget()), f"Por artigo ({len(artigos)})")

    def _ocultas_artigo(self) -> list[str] | None:
        if not self.prefs.get("ocultar_gaveteiro"):
            return None
        return list(self.prefs.get("descricoes_gaveteiro") or lmi.PREFERENCIAS_PADRAO["descricoes_gaveteiro"])

    def _mudar_ocultar_gaveteiro(self, marcado: bool) -> None:
        self.prefs["ocultar_gaveteiro"] = bool(marcado)
        self._gravar_prefs()
        self._encher_por_artigo()

    def _previsualizar_artigo(self) -> None:
        if self.lista is None:
            return
        janela = PreVisualizacaoArtigoDialog(self.lista, self._ocultas_artigo(),
                                             list(self.lista.get("quebras_artigo", [])), self)
        if janela.exec() != QDialog.DialogCode.Accepted or self.so_ver:
            return
        self.lista["quebras_artigo"] = janela.quebras()
        self._marcar_alterada()
        self._encher_por_artigo()

    def _encher_revisor(self) -> None:
        if self.lista is None:
            return
        self._revisao = lmi.rever(
            self.lista, aprovados=self._aprovados, materiais=self._materiais,
            desligadas=self.prefs.get("regras_desligadas", []),
        )
        self.tabela_revisor.setRowCount(len(self._revisao))
        simbolo = {"erro": "✖ erro", "aviso": "⚠ aviso", "info": "ℹ info"}
        for r, a in enumerate(self._revisao):
            valores = [simbolo[a.gravidade], a.nome, str(a.id_linha or ""),
                       lmi.TITULOS.get(a.coluna, a.coluna), a.texto]
            for c, texto in enumerate(valores):
                item = QTableWidgetItem(texto)
                item.setToolTip(lmi.REGRAS.get(a.regra, ("", ""))[1] if c == 1 else texto)
                if c == 0:
                    item.setForeground(QBrush(QColor(CORES_GRAVIDADE[a.gravidade])))
                self.tabela_revisor.setItem(r, c, item)
        self.tabela_revisor.resizeColumnsToContents()
        self._aplicar_larguras("revisor")
        contagem = {g: sum(1 for a in self._revisao if a.gravidade == g)
                    for g in ("erro", "aviso", "info")}
        if contagem["erro"]:
            cor, texto = CORES_GRAVIDADE["erro"], f"● Revisor: {contagem['erro']} erro(s)"
        elif contagem["aviso"]:
            cor, texto = CORES_GRAVIDADE["aviso"], f"● Revisor: {contagem['aviso']} aviso(s)"
        else:
            cor, texto = "#2E7D4F", "● Revisor: tudo certo"
        self.revisor_btn.setText(texto)
        self.revisor_btn.setStyleSheet(f"QPushButton {{ color: {cor}; font-weight: bold; }}")
        self.titulo_revisor.setText(
            f"<b>{contagem['erro']} erro(s), {contagem['aviso']} aviso(s), {contagem['info']} "
            "informação(ões).</b> O Revisor volta a verificar sozinho a cada alteração. Os "
            "erros impedem o Cut-Rite de cortar bem; os avisos merecem uma vista de olhos."
        )
        self.separadores.setTabText(self.separadores.indexOf(self.pagina_revisor),
                                    f"Revisor ({contagem['erro'] + contagem['aviso']})")

    def _ir_aviso_revisor(self, r: int, _c: int) -> None:
        if 0 <= r < len(self._revisao):
            a = self._revisao[r]
            if a.id_linha is not None:
                self._ir_para_id(a.id_linha, a.coluna if a.coluna in lmi.COLUNAS else "Descricao")

    # ---- fases --------------------------------------------------------------------

    def _encher_fases(self) -> None:
        if self.lista is None:
            return
        estados = {codigo: lmi.estado_fase(self.lista, codigo) for codigo, _ in lmi.FASES}
        self.fases.mostrar(estados)
        self._fase_escolhida(self.fases.ativa, mudar_separador=False)

    def _fase_escolhida(self, fase: str, mudar_separador: bool = True) -> None:
        if self.lista is None:
            return
        nome = dict(lmi.FASES).get(fase, fase)
        estado = lmi.estado_fase(self.lista, fase)["estado"]
        self.fase_texto.setText(f"<b>{nome}</b> — {lmi.ESTADOS_FASE.get(estado, estado)}")
        if not mudar_separador:
            return
        separador = {
            "importar": None, "verificar": self.pagina_revisor, "preparar": None,
            "colagens": self.pagina_colagens,
            "lacagens": self.tabela_lacagens.parentWidget(),
            "orlas": self.tabela_resumo_orlas.parentWidget(),
            "artigo": self.tabela_artigos.parentWidget(),
        }.get(fase)
        self.separadores.setCurrentWidget(separador or self.separadores.widget(0))

    def _marcar_fase(self, estado: str) -> None:
        if self.lista is None or self.so_ver:
            return
        fase = self.fases.ativa
        motivo = ""
        if estado == "saltada":
            from PySide6.QtWidgets import QInputDialog  # noqa: PLC0415

            motivo, ok = QInputDialog.getItem(
                self, "Saltar fase", "Motivo:",
                ["Obra sem lacagem", "Obra sem colagens", "Feito fora do Martelo",
                 "Não se aplica a esta obra"], 0, True,
            )
            if not ok:
                return
        requisitos = {"cutrite": "preparar", "exportar": "cutrite"}
        req = requisitos.get(fase)
        if estado == "feita" and req and lmi.estado_fase(self.lista, req)["estado"] not in (
                "feita", "saltada"):
            self.status_label.setText(
                f"Aviso: «{dict(lmi.FASES)[req]}» ainda não está feita. Pode seguir na mesma."
            )
        if estado == "feita" and fase == "verificar" and any(
                a.gravidade == "erro" for a in self._revisao):
            self.status_label.setText(
                "Aviso: o Revisor ainda tem erros. A fase ficou marcada na mesma."
            )
        lmi.marcar_fase(self.lista, fase, estado, motivo)
        self._marcar_alterada()
        self._encher_fases()
        self._encher_historico()

    def _ir_peca_do_artigo(self, r: int, _c: int) -> None:
        item = self.tabela_artigos.item(r, 0)
        if item is not None:
            self._ir_para_id(item.data(Qt.ItemDataRole.UserRole), "Descricao")

    def _ir_para_id(self, ident: int, coluna: str) -> None:
        self.separadores.setCurrentIndex(0)
        self._limpar_filtros()
        c = lmi.COLUNAS.index(coluna)
        for r in range(self.tabela.rowCount()):
            item = self.tabela.item(r, 0)
            if item and item.data(Qt.ItemDataRole.UserRole) == ident:
                self.tabela.setCurrentCell(r, c)
                self.tabela.scrollToItem(self.tabela.item(r, c))
                return

    # ---- colagens ---------------------------------------------------------------

    def _conjunto_atual(self) -> lmi.Conjunto | None:
        r = self.lista_conjuntos.currentRow()
        return self._conjuntos[r] if 0 <= r < len(self._conjuntos) else None

    def _mostrar_conjunto(self, _r: int) -> None:
        conjunto = self._conjunto_atual()
        if conjunto is None:
            return
        for combo in (self.combo_base, self.combo_peca):
            combo.blockSignals(True)
            combo.clear()
        for p in conjunto.pecas:
            texto = f"ID {p.id_linha} — {p.descricao} ({p.comp:g} x {p.larg:g})"
            self.combo_base.addItem(texto, p.id_linha)
            if not p.base:
                self.combo_peca.addItem(texto, p.id_linha)
        self.combo_base.setCurrentIndex(self.combo_base.findData(conjunto.base.id_linha))
        for combo in (self.combo_base, self.combo_peca):
            combo.blockSignals(False)
        selecionada = self.combo_peca.currentData()
        self.desenho.mostrar(conjunto, selecionada)
        self._mostrar_controlos()

    def _texto_do_conjunto(self, conjunto: lmi.Conjunto) -> None:
        frases = [instrucao(conjunto, p) for p in conjunto.pecas if not p.base]
        if conjunto.iguais:
            frases.insert(0, "Peças iguais: colam uma por cima da outra, alinhadas.")
        frases += ["<b>" + passo + "</b>" for passo in lmi.passos_colagem(conjunto)]
        frases += [f"<span style='color:#C0392B'>⚠ {a}</span>" for a in conjunto.avisos]
        self.texto_conjunto.setText("<br>".join(frases))

    def _peca_colagem(self) -> lmi.PecaColagem | None:
        conjunto = self._conjunto_atual()
        ident = self.combo_peca.currentData()
        if conjunto is None or ident is None:
            return None
        return next((p for p in conjunto.pecas if p.id_linha == ident), None)

    def _mostrar_controlos(self) -> None:
        peca = self._peca_colagem()
        conjunto = self._conjunto_atual()
        ativo = peca is not None and not self.so_ver
        for w in (self.combo_encosto, self.spin_desvio, self.check_rodar, self.sugerir_btn):
            w.setEnabled(ativo)
            w.blockSignals(True)
        if peca is not None:
            self.combo_encosto.setCurrentIndex(self.combo_encosto.findData(peca.encosto))
            self.spin_desvio.setValue(peca.desvio)
            self.check_rodar.setChecked(peca.rodar)
            self.desenho.mostrar(conjunto, peca.id_linha)
        for w in (self.combo_encosto, self.spin_desvio, self.check_rodar, self.sugerir_btn):
            w.blockSignals(False)
        if conjunto is not None:
            self._texto_do_conjunto(conjunto)

    def _guardar_conjunto(self, conjunto: lmi.Conjunto) -> None:
        assert self.lista is not None
        lmi.guardar_posicao(self.lista, conjunto)
        self._marcar_alterada()
        self._texto_do_conjunto(conjunto)
        self.desenho.update()

    def _controlos_mudaram(self, *_args) -> None:
        peca = self._peca_colagem()
        conjunto = self._conjunto_atual()
        if peca is None or conjunto is None:
            return
        peca.encosto = self.combo_encosto.currentData()
        peca.desvio = self.spin_desvio.value()
        peca.rodar = self.check_rodar.isChecked()
        lmi.posicionar(conjunto.base, peca)
        self._guardar_conjunto(conjunto)

    def _sugerir(self) -> None:
        peca = self._peca_colagem()
        conjunto = self._conjunto_atual()
        if peca is None or conjunto is None:
            return
        peca.encosto, peca.rodar = lmi.encosto_sugerido(conjunto.base, peca)
        peca.desvio = 0.0
        lmi.posicionar(conjunto.base, peca)
        self._guardar_conjunto(conjunto)
        self._mostrar_controlos()

    def _mudar_base(self, _i: int) -> None:
        conjunto = self._conjunto_atual()
        ident = self.combo_base.currentData()
        if conjunto is None or ident is None or ident == conjunto.base.id_linha:
            return
        assert self.lista is not None
        self.lista.setdefault("colagens", {})[conjunto.codigo] = {"base": ident, "pos": {}}
        self._marcar_alterada()
        self._encher_colagens()

    def _escolher_peca_colagem(self, ident: int) -> None:
        indice = self.combo_peca.findData(ident)
        if indice >= 0:
            self.combo_peca.setCurrentIndex(indice)

    def _peca_arrastada(self, _ident: int, _desvio: float) -> None:
        conjunto = self._conjunto_atual()
        if conjunto is not None and not self.so_ver:
            self._guardar_conjunto(conjunto)
            self._mostrar_controlos()

    def _pdf_colagens(self) -> None:
        if not self._conjuntos:
            QMessageBox.information(self, "PDF das colagens", "Ainda não há colagens nesta lista.")
            return
        sugestao = self.caminho.parent / f"COLAGENS_{self.obra}.pdf"
        destino, _ = QFileDialog.getSaveFileName(self, "PDF das colagens", str(sugestao),
                                                 "PDF (*.pdf)")
        if not destino:
            return
        try:
            exportar_pdf_colagens(Path(destino), self.obra, self._conjuntos)
        except OSError as erro:
            QMessageBox.warning(self, "PDF das colagens",
                                f"Não foi possível gravar o PDF (está aberto?):\n{erro}")
            return
        self.status_label.setText(f"PDF das colagens gravado: {destino}")
        QDesktopServices.openUrl(QUrl.fromLocalFile(destino))

    # ---- avisos -----------------------------------------------------------------

    def _mostrar_peca_cam(self, r: int) -> None:
        cam = (self.lista or {}).get("avisos_cam", [])
        if not 0 <= r < len(cam):
            return
        aviso = cam[r]
        if self._imagens is None:
            self._imagens = lmi.indice_imagens_pecas(self.pasta_imorder, self.obra)
        imagem = None
        for ncno in aviso.get("ncnos", []):
            if self._imagens.get(ncno):
                imagem = self._imagens[ncno][0]
                break
        if imagem is not None:
            pixmap = QPixmap(str(imagem))
            self.imagem_peca.setPixmap(pixmap.scaled(
                self.imagem_peca.size(), Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ))
            self.imagem_peca.setToolTip(str(imagem))
        else:
            self.imagem_peca.setPixmap(QPixmap())
            self.imagem_peca.setText(
                "O iMos não tem imagem desta peça\n(só grava imagens das peças com CAM)."
            )
        percurso, mal = aviso.get("percurso"), aviso.get("arestas_mal")
        texto = f"{aviso['descricao']} {aviso['medidas']}"
        if not percurso and aviso.get("ncnos"):
            # O XML pode ser de uma gravação anterior: procura-se a peça pelo NCNO.
            if self._contornos is None:
                todos = {n for a in (self.lista or {}).get("avisos_cam", []) for n in a["ncnos"]}
                self._contornos = lmi.contornos_por_ncno(self.pasta_imorder, self.obra, todos)
            for ncno in aviso["ncnos"]:
                if ncno in self._contornos:
                    percurso, mal = self._contornos[ncno]
                    texto += " (contorno do último XML do iMos, pode ser de uma gravação anterior)"
                    break
        self.contorno.mostrar(percurso, mal, texto)

    def _aviso_orla(self, r: int) -> dict | None:
        item = self.tabela_orlas.item(r, 0) if r >= 0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _ir_para_linha_orla(self, r: int) -> None:
        aviso = self._aviso_orla(r)
        if aviso is not None:
            self._ir_para_id(aviso["id"], aviso["coluna"])

    def _aceitar_orla(self) -> None:
        aviso = self._aviso_orla(self.tabela_orlas.currentRow())
        if aviso is None or self.lista is None or self.so_ver:
            return
        par = [aviso["material"], aviso["orla"]]
        if par not in self.lista["orlas_aceites"]:
            self.lista["orlas_aceites"].append(par)
        self._marcar_alterada()
        self._encher_pecas()
        self._encher_avisos()

    # ---- gravar / fechar ------------------------------------------------------

    def _gravar(self) -> None:
        if self.lista is None or self.so_ver:
            return
        try:
            lmi.gravar_lista(self.caminho, self.lista)
        except OSError as erro:
            QMessageBox.warning(self, "Gravar", f"Não foi possível gravar a lista:\n{erro}")
            return
        self.alterada = False
        self._encher_cabecalho()
        self.status_label.setText(f"Lista gravada em {self.caminho}.")

    def _pode_fechar(self) -> bool:
        """Pergunta se grava e abre o trinco. Só pergunta uma vez (Esc e o X)."""
        if getattr(self, "_fechar_confirmado", False):
            return True
        if self.alterada and not self.so_ver:
            resposta = QMessageBox.question(
                self, "Lista Material Integrada", "Quer gravar as alterações?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                | QMessageBox.StandardButton.Cancel,
            )
            if resposta == QMessageBox.StandardButton.Cancel:
                return False
            if resposta == QMessageBox.StandardButton.Yes:
                self._gravar()
        if getattr(self, "_timer_larguras", None) is not None and self._timer_larguras.isActive():
            self._timer_larguras.stop()
            self._gravar_prefs_silencioso()
        if not self.so_ver and self.lista is not None:
            lmi.destrancar(self.caminho)
        self._fechar_confirmado = True
        return True

    def keyPressEvent(self, evento) -> None:  # noqa: N802
        """O Esc não fecha a lista (o Paulo, 29-11): fecha-se no X, com «Quer gravar?»."""
        if evento.key() == Qt.Key.Key_Escape:
            evento.accept()
            return
        super().keyPressEvent(evento)

    def reject(self) -> None:
        if self._pode_fechar():
            super().reject()

    def closeEvent(self, evento) -> None:  # noqa: N802
        if not self._pode_fechar():
            evento.ignore()
            return
        super().closeEvent(evento)
