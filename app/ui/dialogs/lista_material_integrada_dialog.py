"""Produção › botão «Lista Material Integrada» (F0, 2.ª parte, 28-11-2026).

A lista de peças da obra lida da base do iMos e trabalhada dentro do Martelo, sem Excel.
Nesta fase de ensaio grava num ficheiro na subpasta ``Lista_Material_Integrada`` da obra
(não mexe na Lista Material Excel nem na base de dados do Martelo). Regras e decisões:
``docs/39_lista_material_integrada_estudo.md``; lógica: ``lista_material_integrada_service``.
"""

from __future__ import annotations

import json
import re
from html import escape
from pathlib import Path

from PySide6.QtCore import (
    QEvent, QItemSelectionModel, QRect, QSize, QStringListModel, Qt, QTimer, QUrl,
)
from PySide6.QtGui import (
    QBrush, QColor, QDesktopServices, QFont, QGuiApplication, QKeyEvent, QPen, QPixmap,
)
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QCompleter, QDialog, QDialogButtonBox,
    QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton, QSplitter, QTableWidget,
    QTableWidgetItem, QTabWidget, QTextEdit, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
    QStyle, QStyledItemDelegate, QToolButton, QWidget,
)

from app.core import diario_bordo
from app.services import lista_corte_imos_base_service as base_imos
from app.services import lista_material_integrada_service as lmi
from app.ui.helpers.tabela_copiavel import copiar_selecao
from app.ui.widgets.colagem_desenho import (
    ColagemDesenho, ContornoPeca, exportar_pdf_colagens, instrucao,
)
from app.ui.widgets.combo_sem_scroll import ComboSemScroll, SpinDuploSemScroll
from app.services import lista_material_integrada_export as exportar
from app.ui.icones import decorar_botoes, forcar_icone_windows, icone, icone_ficheiro
from app.ui.widgets.lista_material_extras import (
    ExportarDialog, FerragemExtraDialog, LinhaFases, PreferenciasDialog,
    dica_imagem, icone_simbolo, menu_de_cores, pixmap_textura,
)
from app.ui.widgets.lista_material_ferramentas import (
    AgruparGaveteiroDialog, EscolherPlacaWoodstoreDialog, PreVisualizacaoArtigoDialog,
    RasgosDialog, SutadosDialog, guardar_imagem_da_area_de_transferencia,
)
from app.ui import tema
from app.ui.widgets.painel_desenho_peca import PainelDesenhoPeca
from app.ui.widgets.lista_material_ferragens import (
    CHAVE_PASTA_IMAGENS, PASTA_IMAGENS_PADRAO, CatalogoFerragensDialog, FerragemArtigosDialog,
    ListasFerragensDialog,
)
from app.ui.widgets.tabela_lista_material import (
    FiltroColunaDialog, OrdemPecasDialog, PesquisarSubstituirDialog, TabelaPecas,
    ArvoreRealcada, TabelaRealcada,
)
from app.ui.widgets.lista_material_custo import SeparadorCustoObra

DICA_CRIAR_PLACA = ("Ver se este material existe no PHC, no Woodstore, no iMos e nas "
                    "Matérias-Primas e, se faltar, preparar a criação.")

COR_EDITADA = QColor("#FFF2B3")    # mudada por quem faz a lista
COR_DO_IMOS = QColor("#CDEFEA")    # atualizada sozinha na última leitura do iMos
COR_NOVA = QColor("#DFF5D8")       # linha que entrou na última leitura
COR_SAIU = QColor("#9AA0A6")       # texto das linhas que saíram ou foram apagadas
COR_AVISO = QColor("#C0392B")
COR_CALCULADA = QColor("#ECEFF1")  # colunas calculadas (não se escreve nelas)
COR_ESPESSURA = QColor("#F8C471")  # material com espessura diferente da Esp do iMos
COR_COLAGEM = QColor("#FAD7A0")    # orla para pôr depois de colar (espessura final)
COR_CONJUNTO = QColor("#F3EEE7")   # fundo alternado dos conjuntos de ferragens (jogos)
CORES_GRAVIDADE = {"erro": "#C0392B", "aviso": "#B9770E", "info": "#2471A3"}
# Cores de preenchimento à escolha (botão direito › Cor de preenchimento).
CORES_PREENCHIMENTO: tuple[tuple[str, str], ...] = (
    ("Amarelo", "#FFE066"), ("Verde", "#B8E994"), ("Azul", "#A9CCE3"),
    ("Laranja", "#F8C471"), ("Vermelho", "#F5B7B1"), ("Lilás", "#D7BDE2"),
    ("Cinzento", "#D5D8DC"),
)
MAX_DESFAZER = 50


PAPEL_FORMULA = Qt.ItemDataRole.UserRole + 20   # a conta escrita na célula (o «f»)
PAPEL_TEXTURA = Qt.ItemDataRole.UserRole + 21   # a imagem da placa, para encher a célula


class FormulaDelegate(QStyledItemDelegate):
    """Células das Peças: um «f» pequeno no canto de cima das que têm conta (como no
    protótipo); ao editar aparece a conta, não o resultado. No Artigo, no máximo 30
    caracteres (o Cut-Rite dá erro com mais)."""

    def paint(self, pintor, opcao, indice) -> None:  # noqa: D102
        super().paint(pintor, opcao, indice)
        if indice.data(PAPEL_FORMULA):
            pintor.save()
            fonte = QFont(opcao.font)
            fonte.setItalic(True)
            fonte.setBold(True)
            fonte.setPointSizeF(max(fonte.pointSizeF() * 0.9, 8))
            pintor.setFont(fonte)
            pintor.setPen(QColor("#2471A3"))
            caixa = opcao.rect.adjusted(0, 0, -3, 0)
            pintor.drawText(caixa, int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop), "f")
            pintor.restore()

    #: Quem dá as sugestões das Notas: ``f(indice, texto) -> list[str]`` (posto pela janela).
    sugestoes_notas = None

    def createEditor(self, parent, opcao, indice):  # noqa: N802
        editor = super().createEditor(parent, opcao, indice)
        if isinstance(editor, QLineEdit) and indice.column() == lmi.COLUNAS.index("Artigo"):
            editor.setMaxLength(lmi.MAX_ARTIGO_CUTRITE)
            editor.setToolTip(f"No máximo {lmi.MAX_ARTIGO_CUTRITE} caracteres (o Cut-Rite dá erro "
                              "com mais).")
        if (isinstance(editor, QLineEdit) and self.sugestoes_notas is not None
                and indice.column() == lmi.COLUNAS.index("Notas")):
            editor._sugestoes = SugestoesNotas(
                editor, lambda texto, i=indice: self.sugestoes_notas(i, texto))
        return editor

    def setEditorData(self, editor, indice):  # noqa: N802
        formula = indice.data(PAPEL_FORMULA)
        if formula and isinstance(editor, QLineEdit):
            editor.setText("=" + str(formula))
            return
        super().setEditorData(editor, indice)


class SugestoesNotas(QCompleter):
    """Ao escrever nas Notas das Peças, a lista do que já foi escrito nesta obra (o Paulo,
    20-12-2026). Seta para baixo + Enter/Tab aceita e continua a escrever (pode alterar o
    texto); sem escolher nada, Enter e Tab fazem o mesmo de sempre (gravam a célula)."""

    def __init__(self, editor: QLineEdit, procurar) -> None:
        super().__init__(editor)
        self.editor = editor
        self.procurar = procurar
        self.modelo = QStringListModel(self)
        self.setModel(self.modelo)
        self.setCompletionMode(QCompleter.CompletionMode.UnfilteredPopupCompletion)
        self.setMaxVisibleItems(10)
        self.setWidget(editor)       # não setCompleter: o QLineEdit não escolhe sozinho
        self.popup().setToolTip("Notas já escritas nesta obra (primeiro as de peças do mesmo "
                                "tipo). Seta para baixo + Enter ou Tab: usar; Esc: fechar.")
        self.popup().installEventFilter(self)
        self.activated[str].connect(self._usar)
        editor.textEdited.connect(self._mostrar)
        editor.setToolTip("Ao escrever aparecem as notas já escritas nesta obra (seta para "
                          "baixo + Enter ou Tab para usar uma e depois alterar).")

    def _mostrar(self, texto: str) -> None:
        sugestoes = self.procurar(texto) if texto.strip() else []
        self.modelo.setStringList(sugestoes)
        if not sugestoes:
            self.popup().hide()
            return
        caixa = self.editor.rect()
        caixa.setWidth(max(caixa.width(), 380))
        self.complete(caixa)
        self.popup().setCurrentIndex(self.modelo.index(-1, 0))   # nada escolhido à partida

    def _usar(self, texto: str) -> None:
        self.editor.setText(texto)
        self.editor.setFocus()
        self.editor.end(False)

    def eventFilter(self, objeto, evento):  # noqa: N802
        if (objeto is self.popup() and evento.type() == QEvent.Type.KeyPress
                and evento.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Tab,
                                     Qt.Key.Key_Backtab)):
            escolhida = self.popup().currentIndex()
            self.popup().hide()
            if escolhida.isValid():
                self._usar(str(escolhida.data()))
            else:
                # Sem sugestão escolhida: a tecla vai para a célula (grava, ou passa à seguinte).
                QApplication.sendEvent(self.editor, QKeyEvent(
                    QEvent.Type.KeyPress, evento.key(), evento.modifiers()))
            return True
        return super().eventFilter(objeto, evento)


class TipoLacagemDelegate(QStyledItemDelegate):
    """A coluna Tipo_Lacagem das Peças escolhe-se numa lista (pode escrever outro). As opções
    são as do utilizador (Preferências › Lacagem)."""

    def __init__(self, parent=None, opcoes=None) -> None:
        super().__init__(parent)
        self.opcoes = opcoes or (lambda: lmi.tipos_lacagem())

    def createEditor(self, parent, _opcao, _indice):  # noqa: N802
        combo = ComboSemScroll(parent)
        combo.setEditable(True)
        combo.addItems(list(self.opcoes()))
        combo.setToolTip("Tipo de lacagem desta peça (ou escreva outro).")
        return combo

    def setEditorData(self, editor, indice):  # noqa: N802
        editor.setCurrentText(str(indice.data() or ""))

    def setModelData(self, editor, modelo, indice):  # noqa: N802
        modelo.setData(indice, editor.currentText().strip())


class _TexturaDelegate(QStyledItemDelegate):
    """Placas: a textura enche a célula toda da coluna Imagem, com qualquer largura."""

    def paint(self, pintor, opcao, indice) -> None:  # noqa: D102
        textura = indice.data(PAPEL_TEXTURA)
        if textura is None:
            super().paint(pintor, opcao, indice)
            return
        caixa = opcao.rect.adjusted(2, 2, -2, -2)
        tamanho = textura.size().scaled(caixa.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding)
        # A parte do meio da imagem que tem a forma da célula (sem a esticar).
        escala = textura.width() / max(tamanho.width(), 1)
        largura, altura = int(caixa.width() * escala), int(caixa.height() * escala)
        pintor.save()
        pintor.setRenderHint(pintor.RenderHint.SmoothPixmapTransform)
        pintor.drawPixmap(caixa, textura, QRect((textura.width() - largura) // 2,
                                                (textura.height() - altura) // 2, largura, altura))
        if opcao.state & QStyle.StateFlag.State_Selected:
            pintor.setPen(QPen(QColor(tema.CASTANHO_ESCURO), 3))
            pintor.drawRect(caixa)
        pintor.restore()


class _FerragemDelegate(FormulaDelegate):
    """Ferragens: só as colunas que se podem mudar abrem para escrever (na vista por artigo
    nada se edita). As contas mostram o «f», como nas Peças."""

    def __init__(self, dialogo) -> None:
        super().__init__(dialogo)
        self.dialogo = dialogo

    def paint(self, pintor, opcao, indice) -> None:  # noqa: D102
        # O estilo das linhas da grelha (QSS ::item) faz o Qt ignorar a cor da célula.
        fundo = indice.data(Qt.ItemDataRole.BackgroundRole)
        if fundo is not None and fundo.style() != Qt.BrushStyle.NoBrush:
            pintor.fillRect(opcao.rect, fundo)
        super().paint(pintor, opcao, indice)

    def createEditor(self, parent, opcao, indice):  # noqa: N802
        if not self.dialogo._celula_ferragem_editavel(indice):
            return None
        return QStyledItemDelegate.createEditor(self, parent, opcao, indice)


class ArvoreFerragens(ArvoreRealcada):
    """A árvore das ferragens: Tab / Shift+Tab ao escrever passa à célula editável seguinte
    (da esquerda para a direita e de cima para baixo, como o Excel); duplo clique no Artigo de
    uma ferragem que entra em vários artigos abre a lista deles (escrever: F2 ou começar a
    escrever)."""

    def __init__(self, dialogo) -> None:
        super().__init__(dialogo)
        self.dialogo = dialogo

    def edit(self, indice, gatilho=None, evento=None):  # noqa: D102
        if gatilho is None:
            return super().edit(indice)
        if gatilho == QAbstractItemView.EditTrigger.DoubleClicked \
                and self.dialogo._duplo_clique_abre_lista(indice):
            return False
        return super().edit(indice, gatilho, evento)

    def _celulas(self):
        for i in range(self.topLevelItemCount()):
            pai = self.topLevelItem(i)
            if pai.isHidden():
                continue
            for k in range(pai.childCount()):
                filho = pai.child(k)
                if filho.data(0, Qt.ItemDataRole.UserRole):
                    yield filho

    def proxima_celula(self, item, coluna: int, passo: int):
        cabecalho = self.header()
        visuais = [cabecalho.logicalIndex(v) for v in range(cabecalho.count())
                   if not self.isColumnHidden(cabecalho.logicalIndex(v))]
        itens = list(self._celulas())
        if item not in itens or coluna not in visuais:
            return None
        posicoes = [(it, c) for it in itens for c in visuais
                    if self.dialogo._celula_ferragem_editavel(self.indexFromItem(it, c))]
        if passo < 0:
            posicoes.reverse()
        atual = itens.index(item) * len(visuais) + visuais.index(coluna)
        for it, c in posicoes:
            posicao = itens.index(it) * len(visuais) + visuais.index(c)
            if (posicao > atual) if passo > 0 else (posicao < atual):
                return it, c
        return None

    def closeEditor(self, editor, dica):  # noqa: N802
        from PySide6.QtWidgets import QAbstractItemDelegate  # noqa: PLC0415

        seguinte = QAbstractItemDelegate.EndEditHint.EditNextItem
        anterior = QAbstractItemDelegate.EndEditHint.EditPreviousItem
        if dica in (seguinte, anterior):
            item, coluna = self.currentItem(), self.currentColumn()
            super().closeEditor(editor, QAbstractItemDelegate.EndEditHint.NoHint)
            alvo = self.proxima_celula(item, coluna, 1 if dica == seguinte else -1) if item else None
            if alvo is not None:
                self.setCurrentItem(alvo[0], alvo[1])
                self.editItem(alvo[0], alvo[1])
            return
        super().closeEditor(editor, dica)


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


class FasesCutriteDialog(QDialog):
    """As fases a dar por feitas quando a lista vai para o Cut-Rite."""

    def __init__(self, fases: list[tuple[str, str, bool, bool]], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Enviada para o Cut-Rite")
        v = QVBoxLayout(self)
        texto = QLabel(
            "A obra foi para corte: está preparada. Marque as fases a dar por feitas.<br>"
            "<i>O Custo da obra e «Fechar a lista» ficam para quando a obra for produzida e "
            "entregue (arquivada).</i>")
        texto.setWordWrap(True)
        v.addWidget(texto)
        self.caixas: dict[str, QCheckBox] = {}
        for codigo, nome, marcada, feita in fases:
            caixa = QCheckBox(nome + (" (já feita)" if feita else ""))
            caixa.setChecked(marcada)
            caixa.setEnabled(not feita)
            caixa.setToolTip("Já está feita." if feita else f"Dar a fase «{nome}» por feita.")
            self.caixas[codigo] = caixa
            v.addWidget(caixa)
        self._feitas = {codigo for codigo, _n, _m, feita in fases if feita}
        botoes = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                  | QDialogButtonBox.StandardButton.Cancel)
        botoes.button(QDialogButtonBox.StandardButton.Ok).setText("Marcar como feitas")
        botoes.button(QDialogButtonBox.StandardButton.Ok).setToolTip(
            "Dar as fases marcadas por feitas (fica no Histórico).")
        botoes.button(QDialogButtonBox.StandardButton.Cancel).setText("Agora não")
        botoes.button(QDialogButtonBox.StandardButton.Cancel).setToolTip(
            "Não mudar as fases. «Enviar Cut-Rite» fica em curso.")
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        v.addWidget(botoes)

    def escolhidas(self) -> list[str]:
        return [c for c, caixa in self.caixas.items() if caixa.isChecked() and c not in self._feitas]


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
        self._bom_zero: dict | None = None    # artigos com «Quantity in BOM» = 0 e a resposta
        self._mp_materiais: dict[str, dict] = {}
        self._mp_refs: dict[str, dict] = {}
        self._phc: dict[str, dict] = {}
        self._encomenda: list[dict] = []
        self._avisos_maquinas: list[str] = []
        self._sutados: list[dict] = []              # peças com orla em corte em ângulo
        self._sutados_ignorados: list[dict] = []    # respostas antes de haver lista
        self._parou_para_cad = False                # «Vou alterar no CAD» na última leitura
        self._catalogo_woodstore: list[dict] = []
        self._precos_placas: dict[str, tuple] = {}
        self.setWindowTitle(f"Lista Material Integrada — {obra}")
        # Janela normal, independente do Martelo: minimizar, maximizar e barra de tarefas.
        # Com o menu de sistema e o ícone do Martelo, senão o Windows mostra um ícone genérico
        # na barra de tarefas (o Paulo, 15-12-2026).
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.WindowTitleHint
                            | Qt.WindowType.WindowSystemMenuHint
                            | Qt.WindowType.WindowMinMaxButtonsHint
                            | Qt.WindowType.WindowCloseButtonHint)
        self.setWindowIcon(icone_ficheiro("icon_le.ico"))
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
        self.pasta_btn.setToolTip("Abrir a pasta da obra, onde ficam os PDF e o Excel exportados.")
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
        self.ferramentas_btn = QPushButton("Ferramentas")
        self.ferramentas_btn.setToolTip(
            "Corretor de rasgos de gaveta (Rasgo = Esp do fundo + folga) e Agrupar duplicados do "
            "gaveteiro (como as macros do Excel). As regras mudam-se nas Preferências."
        )
        menu_ferramentas = QMenu(self.ferramentas_btn)
        menu_ferramentas.setToolTipsVisible(True)
        acao = menu_ferramentas.addAction(icone_simbolo("⇳"), "Corretor de rasgos de gaveta…",
                                          lambda: self._corrigir_rasgos())
        acao.setToolTip("Nas notas das peças da gaveta, «Rasgo __mm» passa a Esp do fundo + folga.")
        acao = menu_ferramentas.addAction(icone_simbolo("⧉"), "Agrupar duplicados (gaveteiro)…",
                                          lambda: self._agrupar_gaveteiro())
        acao.setToolTip("Peças iguais do gaveteiro passam a uma linha com a soma das Qt.")
        self.ferramentas_btn.setMenu(menu_ferramentas)
        self.filtros_btn = QPushButton("Limpar filtros")
        self.filtros_btn.setToolTip("Tirar os filtros das colunas e a pesquisa.")
        self.pesquisa = QLineEdit()
        self.pesquisa.setPlaceholderText("Pesquisar nas peças…")
        self.pesquisa.setToolTip("Mostra só as linhas com este texto em qualquer coluna. "
                                 "O X à direita limpa a pesquisa.")
        self.pesquisa.setClearButtonEnabled(True)
        for w in (self.atualizar_btn, self.gravar_btn, self.ordenar_btn,
                  self.ferramentas_btn, self.exportar_btn, self.cutrite_btn,
                  self.preferencias_btn, self.pasta_btn):
            barra.addWidget(w)
        barra.addWidget(self.revisor_btn)
        decorar_botoes(self.atualizar_btn, self.gravar_btn, self.exportar_btn, self.pasta_btn,
                       self.filtros_btn)
        self.preferencias_btn.setIcon(icone("nav_configuracoes"))
        barra.addStretch(1)
        barra.addWidget(self.pesquisa, 1)
        barra.addWidget(self.filtros_btn)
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
        self._montar_palete()
        self._montar_avisos()
        # Custo da obra (o Paulo, 01-12-2026): placas pelo Cut-Rite, orlas, ferragens, lacagens,
        # horas do Streamlit e do desenho, margens só desta obra e mini painel.
        self.pagina_custo = SeparadorCustoObra(self)
        self.separadores.addTab(self.pagina_custo, "Custo da obra")
        self._separador_antes = self.separadores.currentIndex()
        self.separadores.currentChanged.connect(self._saiu_do_custo)
        self.separadores.currentChanged.connect(self._custo_a_vista)
        self.historico = QTextEdit()
        self.historico.setReadOnly(True)
        self.separadores.addTab(self.historico, "Histórico")

        rodape = QHBoxLayout()
        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        rodape.addWidget(self.status_label, 1)
        # Contagem / soma / média das células escolhidas (como a barra de estado do Excel).
        self.barra_selecao = QLabel("")
        self.barra_selecao.setTextFormat(Qt.TextFormat.RichText)
        self.barra_selecao.setToolTip("As células escolhidas na tabela à vista: quantas, a soma e a "
                                      "média dos números (como a barra de baixo do Excel).")
        rodape.addWidget(self.barra_selecao)
        layout.addLayout(rodape)
        self._ligar_larguras()
        self._ligar_menus_titulos()
        self._ligar_menus_copiar()
        self._ligar_estatisticas()

        self.atualizar_btn.clicked.connect(self._atualizar_do_imos)
        self.gravar_btn.clicked.connect(self._gravar)
        self.pdf_btn.clicked.connect(self._pdf_colagens)
        self.pasta_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.pasta_obra)))
        )
        self.pesquisa.textChanged.connect(self._filtrar)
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
        # A legenda das cores: cada cor é um botão que filtra as linhas com essa cor (o Paulo,
        # 30-11-2026). Várias ligadas = linhas com uma OU outra; junta-se à pesquisa.
        cores = QHBoxLayout()
        cores.setSpacing(4)
        self._filtro_cores: set[str] = set()
        self.botoes_cor: dict[str, QToolButton] = {}
        for chave, texto, estilo, dica in (
            ("editada", "editada na lista", "background:#FFF2B3;",
             "Mostrar só as linhas que alguém mudou na lista (amarelo)."),
            ("do_imos", "atualizada do iMos", "background:#CDEFEA;",
             "Mostrar só as linhas que mudaram sozinhas na última leitura do iMos (azul)."),
            ("nova", "linha nova", "background:#DFF5D8;",
             "Mostrar só as linhas que entraram na última leitura do iMos (verde)."),
            ("saiu", "saiu do iMos", "color:#9AA0A6; text-decoration:line-through;",
             "Mostrar só as linhas que saíram do iMos (riscadas). Para as tirar: botão "
             "direito › Eliminar linha(s)."),
            ("aviso", "texto vermelho = aviso", "color:#C0392B;",
             "Mostrar só as linhas com avisos (texto vermelho; passe o rato na célula)."),
        ):
            botao = QToolButton()
            botao.setText(texto)
            botao.setCheckable(True)
            botao.setToolTip(dica + " Clique outra vez para tirar o filtro.")
            botao.setStyleSheet(
                f"QToolButton{{{estilo} border:1px solid #D5CCC2; border-radius:3px; "
                "padding:1px 6px;} QToolButton:checked{border:2px solid #6D4C41; "
                "font-weight:bold;}")
            botao.toggled.connect(lambda ligado, c=chave: self._filtrar_cor(c, ligado))
            self.botoes_cor[chave] = botao
            cores.addWidget(botao)
        calculada = QLabel("<span style='background:#ECEFF1'>&nbsp;calculada&nbsp;</span>")
        calculada.setToolTip("Colunas calculadas (todas as linhas as têm: não filtra).")
        cores.addWidget(calculada)
        cores.addWidget(QLabel("<i>clique numa cor para filtrar</i>"))
        cores.addStretch(1)
        self.desenho_btn = QToolButton()
        self.desenho_btn.setText("Desenho da peça")
        self.desenho_btn.setCheckable(True)
        self.desenho_btn.setToolTip(
            "Mostrar ou ocultar, ao lado da tabela, o desenho da peça da linha escolhida: a "
            "imagem da CNC com as mecanizações e o contorno no iMos. A escolha e a largura "
            "ficam memorizadas para si."
        )
        self.desenho_btn.setStyleSheet(
            "QToolButton{border:1px solid #D5CCC2; border-radius:3px; padding:1px 6px;} "
            "QToolButton:checked{border:2px solid #6D4C41; font-weight:bold;}")
        self.desenho_btn.toggled.connect(self._ver_desenho)
        cores.addWidget(self.desenho_btn)
        v.addLayout(cores)
        legenda = QLabel(
            "Clique no título de uma coluna para a filtrar. Ctrl+C / Ctrl+V / Ctrl+X, "
            "Ctrl+D (preencher para baixo), Ctrl+R (para a direita), Ctrl+Z / Ctrl+Y, "
            "Ctrl+H (substituir), Delete (limpar). Nas medidas pode escrever contas: "
            "20+20, (1000-20)/2 — a célula fica com um <i>f</i> e a conta aparece ao passar o "
            "rato (listas e Cut-Rite levam só o valor). Botão direito no título: mostrar/ocultar "
            "colunas."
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
            "preencher, inserir linhas, cor, repor o valor do iMos, eliminar linhas."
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
        delegado = FormulaDelegate(self.tabela)
        delegado.sugestoes_notas = self._sugestoes_notas
        self.tabela.setItemDelegate(delegado)
        self.tabela.setItemDelegateForColumn(
            lmi.COLUNAS.index("Tipo_Lacagem"),
            TipoLacagemDelegate(self.tabela, lambda: lmi.tipos_lacagem(self.prefs)))
        # O desenho da linha escolhida, colado à tabela (o Paulo, 04-12-2026). Espera um
        # instante: com a seta para baixo carregada não se lê a imagem de cada linha.
        self.painel_desenho = PainelDesenhoPeca(
            lambda: (lmi.indice_imagens_pecas(self.pasta_imorder, self.obra),
                     lmi.contornos_por_ncno(self.pasta_imorder, self.obra)))
        self.painel_desenho.ocultar.connect(lambda: self.desenho_btn.setChecked(False))
        self.painel_desenho.hide()
        self._timer_desenho = QTimer(self)
        self._timer_desenho.setSingleShot(True)
        self._timer_desenho.setInterval(120)
        self._timer_desenho.timeout.connect(self._mostrar_desenho)
        self.tabela.currentCellChanged.connect(
            lambda r, _c, antes, _ca: r != antes and self._timer_desenho.start())
        self.divisor_pecas = QSplitter(Qt.Orientation.Horizontal)
        self.divisor_pecas.addWidget(self.tabela)
        self.divisor_pecas.addWidget(self.painel_desenho)
        self.divisor_pecas.setStretchFactor(0, 1)
        self.divisor_pecas.setStretchFactor(1, 0)
        self.divisor_pecas.setChildrenCollapsible(False)
        self.divisor_pecas.splitterMoved.connect(self._largura_desenho)
        v.addWidget(self.divisor_pecas, 1)
        self.separadores.addTab(pagina, "Peças")

    def _ver_desenho(self, ver: bool) -> None:
        self.painel_desenho.setVisible(ver)
        if ver:
            largura = int(self.prefs.get("desenho_largura") or 520)
            total = self.divisor_pecas.width()
            self.divisor_pecas.setSizes([max(total - largura, 300), largura])
            self._timer_desenho.start()
        if self.prefs.get("desenho_visivel") != ver:
            self.prefs["desenho_visivel"] = ver
            self._timer_larguras.start()

    def _largura_desenho(self, *_args) -> None:
        self.prefs["desenho_largura"] = self.divisor_pecas.sizes()[1]
        self._timer_larguras.start()

    def _mostrar_desenho(self) -> None:
        item = self.tabela.item(self.tabela.currentRow(), 0)
        if self.lista is None or item is None or not self.painel_desenho.isVisible():
            return
        linha = self._linha(item.data(Qt.ItemDataRole.UserRole))
        if linha is None:
            return
        v = linha["v"]
        medidas = " x ".join(str(v.get(c) or "—") for c in ("Comp.", "Larg.", "Esp"))
        self.painel_desenho.mostrar(
            f"<b>{escape(str(v.get('Descricao') or ''))}</b> · {escape(medidas)}<br>"
            f"{escape(str(v.get('Artigo') or ''))}",
            [n.strip() for n in str(v.get("NCNO") or "").split(",") if n.strip()])

    @staticmethod
    def _titulo(coluna: str) -> str:
        return lmi.TITULOS.get(coluna, coluna)

    def _montar_orlas(self) -> None:
        pagina = QSplitter(Qt.Orientation.Vertical)
        cima = QWidget()
        vc = QVBoxLayout(cima)
        linha_titulo = QHBoxLayout()
        self.titulo_encomenda = QLabel()
        self.titulo_encomenda.setWordWrap(True)
        linha_titulo.addWidget(self.titulo_encomenda, 1)
        self.ver_orlas_removidas = QCheckBox("mostrar removidas")
        self.ver_orlas_removidas.setToolTip("Mostrar (riscadas) as linhas tiradas da encomenda, "
                                            "para as recuperar (botão direito).")
        self.ver_orlas_removidas.toggled.connect(lambda _x: self._encher_resumo_orlas())
        linha_titulo.addWidget(self.ver_orlas_removidas)
        # Como no separador Ferragens: o PDF sem ir ao «Exportar…» (o Paulo, 15-12-2026).
        self.btn_pdf_orlas = QPushButton("PDF das orlas")
        self.btn_pdf_orlas.setToolTip(
            "Gravar o PDF da encomenda de orlas na pasta da obra (LMI_<obra>_ORLAS.pdf) e "
            "abri-lo. Sai sempre com as mesmas colunas: Materiais, Orla, Larg x Esp, Ref PHC, "
            "ML, Stock / enc. e Notas.")
        self.btn_pdf_orlas.clicked.connect(lambda: self._exportar(["pdf_orlas"]))
        linha_titulo.addWidget(self.btn_pdf_orlas)
        vc.addLayout(linha_titulo)
        self._fonte_destaque = QFont()
        self._fonte_destaque.setBold(True)
        self._fonte_destaque.setPointSize(self._fonte_destaque.pointSize() + 3)
        self.tabela_encomenda = TabelaRealcada(0, len(self.COLUNAS_ENCOMENDA))
        self.tabela_encomenda.setHorizontalHeaderLabels([t for _c, t in self.COLUNAS_ENCOMENDA])
        self.tabela_encomenda.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tabela_encomenda.setToolTip(
            "A encomenda de orlas: uma linha por orla e largura de fita, a somar os materiais. "
            "Duplo clique muda qualquer valor (fica a amarelo, com o calculado na dica); botão "
            "direito: inserir, remover, repor, escolher outra Ref PHC. A Ref escolhida fica "
            "lembrada para as próximas listas. Preço só para dentro."
        )
        self.tabela_encomenda.itemChanged.connect(self._encomenda_mudou)
        self.tabela_encomenda.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabela_encomenda.customContextMenuRequested.connect(self._menu_encomenda)
        self.tabela_encomenda.addAction(self._acao_copiar(self.tabela_encomenda))
        vc.addWidget(self.tabela_encomenda, 1)
        pagina.addWidget(cima)
        baixo = QWidget()
        vb = QVBoxLayout(baixo)
        self.titulo_resumo_orlas = QLabel()
        self.titulo_resumo_orlas.setWordWrap(True)
        vb.addWidget(self.titulo_resumo_orlas)
        self.tabela_resumo_orlas = TabelaRealcada(0, 10)
        self.tabela_resumo_orlas.setHorizontalHeaderLabels(
            ["Material", "Orla", "Origem", "Lados", "Larg x Esp", "ML", "ML final",
             "Ref PHC (Streamlit)", "Cor", "Linhas (ID)"]
        )
        self.tabela_resumo_orlas.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_resumo_orlas.horizontalHeader().setSectionResizeMode(
            9, QHeaderView.ResizeMode.Stretch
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

    COLUNAS_ENCOMENDA = (
        ("orla", "Orla"), ("larg_x_esp", "Larg x Esp"), ("ml_final", "ML a encomendar"),
        ("origem", "Origem"), ("ref", "Ref PHC"), ("descricao_phc", "Descrição da orla (PHC)"),
        ("preco", "Preço €/ml (interno)"), ("stock", "Stock / enc."), ("obs", "Notas"),
        ("materiais", "Materiais"),
    )
    EDITAVEIS_ENCOMENDA = {"orla", "larg_x_esp", "ml_final", "ref", "stock", "obs"}

    def _montar_placas(self) -> None:
        pagina = QWidget()
        v = QVBoxLayout(pagina)
        self.titulo_placas = QLabel()
        self.titulo_placas.setWordWrap(True)
        v.addWidget(self.titulo_placas)
        self.tabela_placas = TabelaRealcada(0, 15)
        self.tabela_placas.setHorizontalHeaderLabels(
            ["Imagem", "Material", "Código Woodstore", "Validação", "Comprimento", "Largura",
             "Esp", "Linhas", "Peças", "m² peças", "m² c/ desperdício", "Nº placas (estim.)",
             "Disponível", "Imagem de", "Preço €/m² (interno)"]
        )
        self.tabela_placas.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_placas.verticalHeader().setDefaultSectionSize(50)
        self.tabela_placas.setIconSize(QSize(90, 44))
        self.tabela_placas.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabela_placas.customContextMenuRequested.connect(self._menu_placas)
        self.tabela_placas.setToolTip(
            "Placas da lista. Passe o rato pela imagem para a ver em grande. Botão direito: "
            "escolher outra imagem ou abrir a página do material no site do fabricante. Ctrl+V na "
            "coluna Imagem cola a textura copiada (ex.: do site). "
            "Validação = o nome do material existe igual no Woodstore? Ctrl+C copia."
        )
        self.tabela_placas.addAction(self._acao_copiar(self.tabela_placas))
        self.tabela_placas.setItemDelegateForColumn(0, _TexturaDelegate(self.tabela_placas))
        self.tabela_placas.addAction(self._acao_colar_placas())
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
        self.tabela_lacagens = TabelaRealcada(0, 9)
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

    def _montar_palete(self) -> None:
        """Etiqueta de palete (era a folha 5_ETIQUETA_PALETE do Excel): textos editáveis, a
        imagem da obra (a do iMos ou outra) e o PDF para pôr nas paletes."""
        from app.ui.widgets.combo_sem_scroll import SpinSemScroll  # noqa: PLC0415

        pagina = QWidget()
        h = QHBoxLayout(pagina)
        esquerda = QVBoxLayout()
        grupo = QGroupBox("Etiqueta para as paletes (fica gravada na lista)")
        formulario = QFormLayout(grupo)
        self.campos_palete: dict[str, QLineEdit] = {}
        for chave, nome in lmi.CAMPOS_PALETE:
            campo = QLineEdit()
            campo.setToolTip(f"{nome}: sai na etiqueta (PDF).")
            campo.editingFinished.connect(lambda c=chave: self._campo_palete_mudou(c))
            self.campos_palete[chave] = campo
            formulario.addRow(nome + ":", campo)
        self.copias_palete = SpinSemScroll()
        self.copias_palete.setRange(1, 50)
        self.copias_palete.setToolTip("Quantas etiquetas iguais (uma página por palete).")
        formulario.addRow("Cópias:", self.copias_palete)
        esquerda.addWidget(grupo)
        botoes = QHBoxLayout()
        for texto, dica, funcao in (
            ("Escolher imagem…", "Escolher outra imagem para a etiqueta.", self._escolher_imagem_palete),
            ("Colar imagem", "Colar a imagem copiada (ex.: um print do iMos).", self._colar_imagem_palete),
            ("Imagem do iMos", "Voltar à imagem da obra no iMos (<obra>.PNG da pasta da obra).",
             self._repor_imagem_palete),
            ("PDF da etiqueta", "Gravar o PDF da etiqueta na pasta da lista e abri-lo.",
             lambda: self._exportar(["pdf_palete"])),
        ):
            b = QPushButton(texto)
            b.setToolTip(dica)
            b.clicked.connect(funcao)
            botoes.addWidget(b)
        esquerda.addLayout(botoes)
        esquerda.addStretch(1)
        h.addLayout(esquerda, 1)
        self.imagem_palete = QLabel("Sem imagem da obra.")
        self.imagem_palete.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.imagem_palete.setMinimumSize(520, 380)
        self.imagem_palete.setStyleSheet("background:#FFFFFF; border:1px solid #D5D8DC;")
        self.imagem_palete.setToolTip("A imagem que sai na etiqueta.")
        h.addWidget(self.imagem_palete, 2)
        self.pagina_palete = pagina
        self.separadores.addTab(pagina, "Etiqueta palete")

    def _imagem_palete(self) -> Path | None:
        """A imagem da etiqueta: a escolhida na lista, ou a da obra no iMos (como o .rdl:
        <pasta imorder>\\<obra>\\<obra>.PNG)."""
        propria = ((self.lista or {}).get("palete") or {}).get("imagem")
        if propria:
            caminho = self.caminho.parent / propria
            if caminho.is_file():
                return caminho
        raiz = self.pasta_imorder or base_imos.PASTA_IMORDER_DEFEITO
        if raiz is not None:
            pasta = Path(raiz) / self.obra
            for nome in (f"{self.obra}.PNG", f"{self.obra}.png", f"{self.obra}.jpg"):
                try:
                    if (pasta / nome).is_file():
                        return pasta / nome
                except OSError:
                    return None
        return None

    def _encher_palete(self) -> None:
        if self.lista is None:
            return
        dados = lmi.dados_palete(self.lista)
        for chave, campo in self.campos_palete.items():
            if not campo.hasFocus():
                campo.setText(str(dados.get(chave, "") or ""))
            campo.setReadOnly(self.so_ver)
        caminho = self._imagem_palete()
        pixmap = QPixmap(str(caminho)) if caminho else QPixmap()
        if pixmap.isNull():
            self.imagem_palete.setPixmap(QPixmap())
            self.imagem_palete.setText("Sem imagem da obra (o iMos grava <obra>.PNG na pasta da "
                                       "obra). Pode escolher ou colar outra.")
        else:
            self.imagem_palete.setPixmap(pixmap.scaled(
                520, 380, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))

    def _campo_palete_mudou(self, chave: str) -> None:
        if self.lista is None or self.so_ver:
            return
        texto = self.campos_palete[chave].text().strip()
        if texto != str(lmi.dados_palete(self.lista).get(chave, "") or ""):
            self.lista.setdefault("palete", {})[chave] = texto
            self._marcar_alterada()

    def _escolher_imagem_palete(self) -> None:
        if self.lista is None or self.so_ver:
            return
        ficheiro, _ = QFileDialog.getOpenFileName(self, "Imagem da etiqueta de palete", "",
                                                  "Imagens (*.jpg *.jpeg *.png *.bmp)")
        if not ficheiro:
            return
        try:
            relativo = self._copiar_imagem_para_lista(ficheiro, f"palete_{self.obra}")
        except OSError as erro:
            QMessageBox.warning(self, "Imagem", f"Não foi possível copiar a imagem:\n{erro}")
            return
        self.lista.setdefault("palete", {})["imagem"] = relativo
        self._marcar_alterada()
        self._encher_palete()

    def _colar_imagem_palete(self) -> None:
        if self.lista is None or self.so_ver:
            return
        try:
            destino = guardar_imagem_da_area_de_transferencia(self.caminho.parent / "_IMAGENS",
                                                              f"palete_{self.obra}")
        except OSError as erro:
            QMessageBox.warning(self, "Colar imagem", f"Não foi possível gravar a imagem:\n{erro}")
            return
        if destino is None:
            self.status_label.setText("Não há imagem copiada.")
            return
        self.lista.setdefault("palete", {})["imagem"] = f"_IMAGENS/{destino.name}"
        self._marcar_alterada()
        self._encher_palete()

    def _repor_imagem_palete(self) -> None:
        if self.lista is None or self.so_ver:
            return
        if (self.lista.get("palete") or {}).pop("imagem", None) is not None:
            self._marcar_alterada()
        self._encher_palete()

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
        self.tabela_artigos = TabelaRealcada(0, len(exportar.POR_ARTIGO))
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

    # ---- ferragens (como o protótipo: imagem, Ref, descrição, quantidade, preço, detalhe) ----

    COLUNAS_FERRAGEM = (
        ("imagem", "Imagem"), ("ref_phc", "Ref PHC"), ("descricao", "Descrição"), ("cor", "Cor"),
        ("qt", "Qt"), ("un", "UN"), ("fornecedor", "Fornecedor"),
        ("ref_fornecedor", "Ref Fornecedor"), ("artigo", "Artigo"),
        ("cortes", "Cortes / medidas"), ("obs", "Notas"),
        ("preco", "Preço un. (interno)"), ("total", "Total (interno)"),
        ("origem_preco", "Origem do preço"),
    )
    EDITAVEIS_FERRAGEM = {"ref_phc", "descricao", "cor", "qt", "un", "fornecedor",
                          "ref_fornecedor", "artigo", "cortes", "obs", "preco"}
    # Coluna do ecrã -> campo gravado na lista (os cortes escritos à mão ficam à parte).
    CAMPO_FERRAGEM = {"cortes": "cortes_texto"}

    def _montar_ferragens(self) -> None:
        from PySide6.QtWidgets import QButtonGroup, QRadioButton  # noqa: PLC0415

        pagina = QSplitter(Qt.Orientation.Horizontal)
        esquerda = QWidget()
        v = QVBoxLayout(esquerda)
        linha = QHBoxLayout()
        linha.addWidget(QLabel("Ver por:"))
        self.ver_ferragens = QButtonGroup(self)
        for codigo, texto, dica in (
            ("tipo", "Tipo", "Agrupadas como as listas de hoje: ferragens, perfis, comprados, extra."),
            ("artigo", "Artigo", "Cada artigo com as suas ferragens e a quantidade nesse artigo."),
            ("fornecedor", "Fornecedor", "Agrupadas pelo fornecedor (para encomendar)."),
            ("jogo", "Jogo de uniões", "Agrupadas pelo jogo de uniões do iMos."),
        ):
            botao = QRadioButton(texto)
            botao.setToolTip(dica)
            botao.setProperty("codigo", codigo)
            botao.setChecked(codigo == "tipo")
            self.ver_ferragens.addButton(botao)
            linha.addWidget(botao)
        self.ver_ferragens.buttonToggled.connect(
            lambda _b, marcado: marcado and self._encher_ferragens())
        self.ver_fora = QCheckBox("mostrar «fora da lista»")
        self.ver_fora.setToolTip("Mostrar também as ferragens que o iMos marca para não listar "
                                 "(cavilhas…: custam, mas não vão para o armazém).")
        self.ver_fora.toggled.connect(lambda _x: self._encher_ferragens())
        self.ver_removidas = QCheckBox("mostrar removidas")
        self.ver_removidas.setToolTip("Mostrar (riscadas) as linhas tiradas da lista, para as "
                                      "recuperar (botão direito).")
        self.ver_removidas.toggled.connect(lambda _x: self._encher_ferragens())
        linha.addWidget(self.ver_fora)
        linha.addWidget(self.ver_removidas)
        # Setas para mudar a ordem das linhas escolhidas (o Paulo, 10-12-2026).
        from PySide6.QtWidgets import QToolButton  # noqa: PLC0415

        self.btn_ferragem_subir = QToolButton()
        self.btn_ferragem_descer = QToolButton()
        for botao, simbolo, sentido, palavra in (
            (self.btn_ferragem_subir, "▲", -1, "cima"),
            (self.btn_ferragem_descer, "▼", 1, "baixo"),
        ):
            botao.setIcon(icone_simbolo(simbolo))
            botao.setIconSize(QSize(18, 18))
            botao.setAutoRaise(False)
            botao.setToolTip(
                f"Mover a(s) linha(s) escolhida(s) uma posição para {palavra}, dentro do grupo "
                "(Ferragens, Perfis, Comprados, Extra). Escolha uma ou várias linhas (Ctrl ou "
                "Shift). Só em «Ver por: Tipo». A ordem fica gravada na lista e sai igual no "
                "PDF e no Excel. Ctrl+Z desfaz; botão direito › «Voltar à ordem automática».")
            botao.clicked.connect(lambda _x=False, s=sentido: self._mover_ferragens(s))
            linha.addWidget(botao)
        # Juntar vários cortes de um perfil num corte só (o Paulo, 15-12-2026).
        self.btn_agrupar_cortes = QToolButton()
        self.btn_agrupar_cortes.setIcon(icone_simbolo("⊞"))
        self.btn_agrupar_cortes.setIconSize(QSize(18, 18))
        self.btn_agrupar_cortes.setText("Agrupar cortes")
        self.btn_agrupar_cortes.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        # Texto a preto (o Paulo, 15-12-2026): com a cor do tema lia-se mal.
        self.btn_agrupar_cortes.setStyleSheet(
            "QToolButton { color: #000000; } QToolButton:disabled { color: #8A8A8A; }")
        self.btn_agrupar_cortes.setToolTip(
            "Juntar num corte só os cortes escolhidos de um perfil (ex.: o puxador gola «J» de "
            "uma cozinha, que se corta numa calha com a soma dos módulos). Em «Perfis e calhas», "
            "escolha duas ou mais linhas de corte do mesmo perfil (Ctrl ou Shift) e carregue aqui. "
            "O comprimento total é a soma de Comp × Qt e sai numa linha só no PDF, com a conta "
            "por baixo. Duplo clique num corte (ou no total) muda o comprimento; botão direito › "
            "Desagrupar desfaz. Ctrl+Z desfaz.")
        self.btn_agrupar_cortes.clicked.connect(lambda _x=False: self._agrupar_cortes())
        linha.addWidget(self.btn_agrupar_cortes)
        linha.addStretch(1)
        acrescentar = QPushButton("+ Acrescentar")
        acrescentar.setToolTip("Acrescentar uma ferragem que não está desenhada no iMos: linha livre "
                               "(escreve tudo e põe a imagem), do catálogo (Matérias-Primas / PHC), "
                               "das suas listas («enviar 2 réguas extra», «tampas autocolantes»…) ou "
                               "da lista geral, que é de todos.")
        menu = QMenu(acrescentar)
        menu.addAction(icone("acao_adicionar"), "Linha livre", lambda: self._ferragem_livre())
        menu.addAction(icone_simbolo("🔎"), "Do catálogo (Matérias-Primas / PHC)…",
                       self._ferragem_do_catalogo)
        menu.addAction(icone_simbolo("☰"), "Das minhas listas…", self._ferragens_das_listas)
        menu.addAction(icone("nav_materias_primas"), "Da lista geral (de todos)…",
                       lambda: self._abrir_lista_geral())
        acrescentar.setMenu(menu)
        linha.addWidget(acrescentar)
        por_artigo = QPushButton("Ferragens por artigo…")
        por_artigo.setToolTip("Todas as ferragens com o artigo onde entram e a quantidade em cada "
                              "um, com PDF para a produção.")
        por_artigo.clicked.connect(lambda: self._ver_artigos_ferragem(None))
        linha.addWidget(por_artigo)
        pdf = QPushButton("PDF do armazém")
        pdf.setToolTip("Gravar o PDF das ferragens para o armazém (sem preços), com as listas de "
                       "hoje (Ferragens, Perfis/SPP, Comprados) e as extra; Enc e Env em branco"
                       "para marcar no papel.")
        pdf.clicked.connect(lambda: self._exportar(["pdf_ferragens"]))
        linha.addWidget(pdf)
        v.addLayout(linha)
        self.titulo_ferragens = QLabel()
        self.titulo_ferragens.setWordWrap(True)
        v.addWidget(self.titulo_ferragens)
        self.arvore_ferragens = ArvoreFerragens(self)
        self.arvore_ferragens.setColumnCount(len(self.COLUNAS_FERRAGEM))
        self.arvore_ferragens.setHeaderLabels([t for _c, t in self.COLUNAS_FERRAGEM])
        self.arvore_ferragens.setIconSize(QSize(44, 44))
        self.arvore_ferragens.setAlternatingRowColors(True)
        self.arvore_ferragens.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        # Células, e não linhas inteiras, para pintar só algumas (o Paulo, 04-12-2026).
        self.arvore_ferragens.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectItems)
        self.arvore_ferragens.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked
                                              | QAbstractItemView.EditTrigger.EditKeyPressed
                                              | QAbstractItemView.EditTrigger.AnyKeyPressed)
        # Linhas da grelha, como uma tabela (a cor da linha escolhida vem do tema).
        self.arvore_ferragens.setStyleSheet(
            "QTreeView::item{border-right:1px solid #E3DDD6; border-bottom:1px solid #E3DDD6;"
            "padding:2px 4px;}")
        self.arvore_ferragens.setItemDelegate(_FerragemDelegate(self))
        self.arvore_ferragens.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.arvore_ferragens.customContextMenuRequested.connect(self._menu_ferragens)
        self.arvore_ferragens.setToolTip(
            "As ferragens da obra (do iMos e as acrescentadas). Duplo clique numa célula para a "
            "mudar (fica a amarelo; botão direito › Repor volta ao iMos); duplo clique no Artigo "
            "mostra todos os artigos onde entra. Na Qt pode escrever contas (20+20): a célula fica "
            "com um f. Botão direito › Cor de preenchimento pinta as células escolhidas. Preços só "
            "para dentro (custo da obra).")
        self.arvore_ferragens.itemChanged.connect(self._ferragem_mudou)
        self.arvore_ferragens.currentItemChanged.connect(self._mostrar_ferragem)
        self.arvore_ferragens.itemDoubleClicked.connect(self._duplo_clique_ferragem)
        self.arvore_ferragens.addAction(self._acao_copiar_arvore())
        self.arvore_ferragens.addAction(self._acao_colar_arvore())
        v.addWidget(self.arvore_ferragens, 1)
        pagina.addWidget(esquerda)
        direita = QWidget()
        vd = QVBoxLayout(direita)
        self.imagem_ferragem = QLabel("Escolha uma ferragem.")
        self.imagem_ferragem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.imagem_ferragem.setMinimumSize(260, 220)
        self.imagem_ferragem.setStyleSheet("background:#FFFFFF; border:1px solid #D5D8DC;")
        vd.addWidget(self.imagem_ferragem)
        self.detalhe_ferragem = QLabel()
        self.detalhe_ferragem.setWordWrap(True)
        self.detalhe_ferragem.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.detalhe_ferragem.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        vd.addWidget(self.detalhe_ferragem, 1)
        self.btn_artigos_ferragem = QPushButton("Em que artigos entra…")
        self.btn_artigos_ferragem.setToolTip("A lista completa dos artigos desta ferragem, com a "
                                             "quantidade em cada um e o PDF para imprimir.")
        self.btn_artigos_ferragem.clicked.connect(
            lambda: self._ver_artigos_ferragem(self._ferragem_atual()))
        vd.addWidget(self.btn_artigos_ferragem)
        pagina.addWidget(direita)
        pagina.setSizes([1250, 330])
        self.pagina_ferragens = pagina
        self.separadores.addTab(pagina, "Ferragens")

    def _acao_copiar_arvore(self):
        from PySide6.QtGui import QAction  # noqa: PLC0415

        acao = QAction("Copiar", self.arvore_ferragens)
        acao.setShortcut("Ctrl+C")
        acao.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        acao.triggered.connect(self._copiar_celulas_ferragens)
        return acao

    def _acao_colar_arvore(self):
        from PySide6.QtGui import QAction  # noqa: PLC0415

        acao = QAction("Colar", self.arvore_ferragens)
        acao.setShortcut("Ctrl+V")
        acao.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        acao.triggered.connect(self._colar_na_arvore)
        return acao

    def _colar_na_arvore(self) -> None:
        """Ctrl+V: na coluna Imagem cola a imagem copiada (ex.: recortada da Internet);
        nas outras colunas, o texto copiado."""
        item = self.arvore_ferragens.currentItem()
        coluna = self.arvore_ferragens.currentColumn()
        g = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        if not g or self.so_ver:
            return
        if self.COLUNAS_FERRAGEM[coluna][0] == "imagem":
            self._colar_imagem_ferragem(g)
        elif self._celula_ferragem_editavel(self.arvore_ferragens.indexFromItem(item, coluna)):
            self._colar_ferragem(item, coluna)

    def _celula_ferragem_editavel(self, indice) -> bool:
        if not indice.isValid() or self.so_ver or self._modo_ferragens() == "artigo":
            return False
        g = indice.siblingAtColumn(0).data(Qt.ItemDataRole.UserRole)
        coluna = indice.column()
        campo = self.COLUNAS_FERRAGEM[coluna][0] if 0 <= coluna < len(self.COLUNAS_FERRAGEM) else ""
        return bool(g) and campo in self.EDITAVEIS_FERRAGEM

    def _duplo_clique_abre_lista(self, indice) -> bool:
        """Duplo clique no Artigo de uma ferragem que entra em vários artigos abre a lista
        deles (para escrever outro artigo: F2 ou começar a escrever)."""
        g = indice.siblingAtColumn(0).data(Qt.ItemDataRole.UserRole)
        campo = self.COLUNAS_FERRAGEM[indice.column()][0] if indice.column() < len(
            self.COLUNAS_FERRAGEM) else ""
        if campo == "imagem":
            return True
        return bool(g) and campo == "artigo" and len(g.get("artigos_qt") or {}) > 1

    def _campo_ferragem(self, coluna: int) -> str:
        campo = self.COLUNAS_FERRAGEM[coluna][0] if 0 <= coluna < len(self.COLUNAS_FERRAGEM) else ""
        return self.CAMPO_FERRAGEM.get(campo, campo)

    def _modo_ferragens(self) -> str:
        botao = self.ver_ferragens.checkedButton()
        return botao.property("codigo") if botao else "tipo"

    def _imagem_ferragem(self, g: dict) -> str:
        propria = g.get("imagem_lista")
        if propria and (self.caminho.parent / propria).is_file():
            return str(self.caminho.parent / propria)
        caminho = self._mp_refs.get(g.get("ref_phc", ""), {}).get("imagem", "")
        if caminho and Path(caminho).is_file():
            return caminho
        pasta = Path(r"I:\Library\Info\BITMAPS")
        nomes = [g.get("imagem", "")]
        # Como a lista .rdl: sem imagem na união, tenta «<ref do fornecedor>.png» (inteira,
        # ex.: «Porta Aro Aluminio Plus4_Vidro.png»; depois só o 1.º pedaço).
        ref_forn = str(g.get("ref_fornecedor") or "").strip()
        partes = ref_forn.split()
        if ref_forn:
            nomes.append(ref_forn + ".png")
        if partes:
            nomes.append(partes[0] + ".png")
        # Linha trocada por equivalente: sem imagem própria, fica a da linha que estava.
        antiga = str((g.get("trocada_de") or {}).get("ref_fornecedor") or "").strip()
        if antiga:
            nomes += [antiga + ".png", antiga.split()[0] + ".png"]
        for nome in nomes:
            if nome and (pasta / nome).is_file():
                return str(pasta / nome)
        # Por fim, a imagem da própria linha que estava (também nas trocas feitas antes de a
        # imagem passar a ser copiada).
        chave_antiga = (g.get("trocada_de") or {}).get("chave")
        if chave_antiga and self.lista is not None:
            for antiga_g in self.lista.get("ferragens_imos", []) + self.lista.get("ferragens_extra", []):
                if antiga_g.get("chave") == chave_antiga and not antiga_g.get("trocada_de"):
                    marca = (self.lista.get("ferragens_marcas") or {}).get(chave_antiga, {})
                    return self._imagem_ferragem(dict(antiga_g, **{
                        k: v for k, v in marca.items() if k == "imagem_lista"}))
        return ""

    @staticmethod
    def _texto_qt_ferragem(g: dict) -> str:
        """O que se fez à Qt: «=468+256 · iMos: 468» ("" = está como veio do iMos)."""
        conta = (g.get("contas") or {}).get("qt")
        partes = [f"={conta}"] if conta else []
        if not lmi.e_extra(g) and (conta or "qt" in g.get("editadas", [])):
            partes.append(f"iMos: {lmi._f(g['original'].get('qt')):g}")
        return "  ·  ".join(partes)

    def _valores_ferragem(self, g: dict, qt_artigo: float | None = None) -> dict:
        qt = g["qt"] if qt_artigo is None else qt_artigo
        preco, origem = lmi.preco_ferragem(g, self._mp_refs, getattr(self, "_phc", {}))
        n_artigos = len(g.get("artigos_qt") or g.get("artigos") or [])
        artigo = g.get("artigo_principal", "")
        if qt_artigo is None and n_artigos > 1:
            artigo += f"  (+{n_artigos - 1})"
        if str(g.get("cortes_texto") or "").strip():
            cortes = str(g["cortes_texto"]).strip()
        elif g.get("cortes"):
            medidas_cortes = [lmi._f(c["comp"]) for c in lmi.cortes_da_ferragem(g)] or g["cortes"]
            n_cortes = sum(c["qt"] for c in lmi.cortes_da_ferragem(g)) or len(g["cortes"])
            cortes = (f"{n_cortes} cortes ({min(medidas_cortes):g}…{max(medidas_cortes):g})")
            if g.get("medidas"):
                cortes += f" · {g['medidas']}"
        else:
            cortes = g.get("medidas", "")
        return {
            "imagem": "", "ref_phc": g.get("ref_phc", ""), "descricao": g.get("descricao", ""),
            "cor": g.get("cor", ""), "qt": f"{qt:.2f}" if g.get("un") == "ml" else f"{qt:g}",
            "qt_imos": self._texto_qt_ferragem(g) if qt_artigo is None else "",
            "un": g.get("un", ""), "fornecedor": g.get("fornecedor", ""),
            "ref_fornecedor": g.get("ref_fornecedor", ""), "artigo": artigo, "cortes": cortes,
            "obs": g.get("obs", ""), "preco": lmi.texto_euros(preco),
            "total": lmi.texto_euros(preco * qt, 2), "origem_preco": origem,
            "_preco": preco, "_origem": origem,
        }

    def _encher_ferragens(self) -> None:
        if self.lista is None:
            return
        from PySide6.QtGui import QIcon  # noqa: PLC0415

        ferragens = lmi.ferragens_da_lista(self.lista, self.ver_fora.isChecked(),
                                           self.ver_removidas.isChecked())
        modo = self._modo_ferragens()
        chave_atual = (self._ferragem_atual() or {}).get("chave")
        grupos: dict[str, list[tuple[dict, float | None]]] = {}
        if modo == "tipo":
            for tipo in (lmi.TIPO_FERRAGEM, lmi.TIPO_SPP, lmi.TIPO_COMPRADO, lmi.TIPO_EXTRA):
                membros = [(g, None) for g in ferragens if g["tipo"] == tipo]
                if membros:
                    grupos[lmi.NOMES_TIPO[tipo]] = membros
        elif modo == "artigo":
            for artigo, g, qt in lmi.ferragens_por_artigo(ferragens):
                grupos.setdefault(artigo, []).append((g, qt))
        else:
            for g in ferragens:
                nome = (g.get("fornecedor") if modo == "fornecedor" else
                        (g.get("jogos") or [""])[0]) or "(sem " + ("fornecedor" if modo ==
                                                               "fornecedor" else "jogo") + ")"
                grupos.setdefault(nome, []).append((g, None))
            grupos = dict(sorted(grupos.items(), key=lambda par: par[0].casefold()))
        self._a_encher = True
        # Por tipo, o fundo alternado é o dos conjuntos (senão as duas riscas misturam-se).
        self.arvore_ferragens.setAlternatingRowColors(modo != "tipo")
        self.arvore_ferragens.clear()
        riscado = QFont()
        riscado.setStrikeOut(True)
        total_euros, sem_preco = 0.0, 0
        indice = {c: i for i, (c, _t) in enumerate(self.COLUNAS_FERRAGEM)}
        escolher = None
        for nome, membros in grupos.items():
            pai = QTreeWidgetItem([f"{nome}  ({len(membros)})"])
            fonte = pai.font(0)
            fonte.setBold(True)
            pai.setFont(0, fonte)
            pai.setFirstColumnSpanned(True)
            pai.setFlags(pai.flags() & ~Qt.ItemFlag.ItemIsEditable)
            for g, qt_artigo in membros:
                valores = self._valores_ferragem(g, qt_artigo)
                if qt_artigo is None and not g.get("removida") and not g.get("fora_da_lista"):
                    total_euros += valores["_preco"] * g["qt"]
                    sem_preco += 0 if valores["_preco"] else 1
                filho = QTreeWidgetItem()
                self._preencher_item_ferragem(filho, g, qt_artigo, modo)
                pai.addChild(filho)
                if modo == "tipo" and g["tipo"] == lmi.TIPO_SPP and not g.get("cortes_texto"):
                    self._cortes_por_artigo_na_arvore(filho, g, indice)
                if g.get("chave") == chave_atual and escolher is None:
                    escolher = filho
            self.arvore_ferragens.addTopLevelItem(pai)
            pai.setExpanded(True)
        self._a_encher = False
        # As larguras automáticas nunca se memorizam como se fossem do utilizador (acontecia
        # ao mudar o comprimento de um corte com duplo clique: o botão do rato ainda contava
        # como carregado e a coluna Imagem ficava estreita para sempre).
        antes = getattr(self, "_a_aplicar_larguras", False)
        self._a_aplicar_larguras = True
        try:
            for col in range(len(self.COLUNAS_FERRAGEM)):
                self.arvore_ferragens.resizeColumnToContents(col)
            self.arvore_ferragens.setColumnWidth(
                indice["descricao"],
                min(self.arvore_ferragens.columnWidth(indice["descricao"]), 420))
            self.arvore_ferragens.setColumnWidth(indice["imagem"], self.LARGURA_MINIMA_IMAGEM)
            self.arvore_ferragens.setColumnWidth(
                indice["ref_phc"], max(self.arvore_ferragens.columnWidth(indice["ref_phc"]), 90))
        finally:
            self._a_aplicar_larguras = antes
        self._aplicar_larguras("ferragens")
        self._garantir_largura_imagem(indice["imagem"])
        if getattr(self, "separadores", None) is not None \
                and self.separadores.currentWidget() is self.pagina_ferragens:
            self._filtrar_ferragens(self.pesquisa.text())  # a pesquisa continua aplicada
        if escolher is not None:
            self.arvore_ferragens.setCurrentItem(escolher)
        ativas = [g for g in ferragens if not g.get("removida")]
        sem_ref = sum(1 for g in ativas
                      if any(not a.startswith("troca:") for a in g.get("avisos") or []))
        trocadas = sum(1 for g in ativas if g.get("trocada_de"))
        origem = "" if self.lista.get("ferragens_imos") else \
            " <i>(Ainda não lidas do iMos: carregue em «Atualizar do iMos».)</i>"
        self.titulo_ferragens.setText(
            f"<b>{len(ativas)} linhas de ferragens</b> · {sem_ref} com Ref PHC em falta ou suspeita "
            + (f"· {trocadas} trocada(s) por equivalente " if trocadas else "") +
            f"· custo estimado {self._num(total_euros, 2)} € ({sem_preco} sem preço; interno, não "
            f"sai nas listas).{origem}"
        )
        self.separadores.setTabText(self.separadores.indexOf(self.pagina_ferragens),
                                    f"Ferragens ({len(ativas)})")

    def _preencher_item_ferragem(self, filho: QTreeWidgetItem, g: dict,
                                 qt_artigo: float | None, modo: str) -> None:
        """Os textos, cores e dicas de uma linha de ferragens (também depois de mudar uma
        célula, sem refazer a árvore: assim o Tab continua para a célula seguinte)."""
        from PySide6.QtGui import QIcon  # noqa: PLC0415

        indice = {c: i for i, (c, _t) in enumerate(self.COLUNAS_FERRAGEM)}
        valores = self._valores_ferragem(g, qt_artigo)
        for c, (campo, _t) in enumerate(self.COLUNAS_FERRAGEM):
            filho.setText(c, str(valores[campo]))
            filho.setBackground(c, QBrush())
            filho.setForeground(c, QBrush())
            filho.setToolTip(c, "")
            filho.setFont(c, QFont())
            filho.setData(c, PAPEL_FORMULA, None)
        filho.setData(0, Qt.ItemDataRole.UserRole, g)
        filho.setData(1, Qt.ItemDataRole.UserRole, modo)
        if modo == "tipo" and g.get("conjunto_n") is not None:
            # Conjuntos (jogos de uniões do iMos) com fundo alternado: a dobradiça e o calço,
            # o tic-tac, a TANDEMBOX… ficam juntos e vê-se onde começa cada um.
            if g["conjunto_n"] % 2:
                for c in range(len(self.COLUNAS_FERRAGEM)):
                    filho.setBackground(c, QBrush(COR_CONJUNTO))
            if g.get("conjunto"):
                filho.setToolTip(indice["descricao"], f"Conjunto: {g['conjunto']} "
                                                      "(jogo de uniões do iMos)")
        if not self.so_ver and modo != "artigo":
            filho.setFlags(filho.flags() | Qt.ItemFlag.ItemIsEditable)
        for c in ("qt", "preco", "total"):
            filho.setTextAlignment(indice[c], Qt.AlignmentFlag.AlignRight
                                   | Qt.AlignmentFlag.AlignVCenter)
        fonte_qt = QFont()
        fonte_qt.setBold(True)
        filho.setFont(indice["qt"], fonte_qt)
        for campo in g.get("editadas", []):
            coluna = {"cortes_texto": "cortes"}.get(campo, campo)
            if coluna in indice:
                filho.setBackground(indice[coluna], QBrush(COR_EDITADA))
                no_imos = g["original"].get(campo, "")
                no_imos = f"{no_imos:g}" if isinstance(no_imos, float) else no_imos
                filho.setToolTip(indice[coluna], f"Mudado na lista. No iMos: «{no_imos}».")
        for campo, conta in (g.get("contas") or {}).items():
            # Na vista por artigo a Qt é só a desse artigo: a conta não é a dela.
            if campo in indice and qt_artigo is None:
                c = indice[campo]
                filho.setData(c, PAPEL_FORMULA, conta)
                filho.setToolTip(c, f"Conta: ={conta}\n{filho.toolTip(c)}".strip())
        if valores["_origem"]:
            filho.setToolTip(indice["preco"], f"Preço de: {valores['_origem']}. Só para "
                                              "dentro: não sai nos PDF nem no Excel.")
            if valores["_origem"].startswith("iMos"):
                filho.setForeground(indice["origem_preco"], QBrush(QColor("#B9770E")))
        if lmi.e_extra(g):
            for c in (indice["ref_phc"], indice["descricao"]):
                filho.setBackground(c, QBrush(COR_NOVA))
            filho.setToolTip(indice["descricao"], lmi.texto_troca(g)
                             or "Acrescentada à mão (não está desenhada no iMos).")
        for campo, cor in (g.get("cores_celulas") or {}).items():
            if campo in indice:  # a cor escolhida à mão vê-se sempre
                filho.setBackground(indice[campo], QBrush(QColor(cor)))
        if g.get("avisos"):
            filho.setForeground(indice["ref_phc"], QBrush(COR_AVISO))
            filho.setToolTip(indice["ref_phc"], "; ".join(g["avisos"]))
        if g.get("fora_da_lista") or g.get("removida"):
            riscado = QFont()
            riscado.setStrikeOut(True)
            for c in range(len(self.COLUNAS_FERRAGEM)):
                filho.setForeground(c, QBrush(COR_SAIU))
                if g.get("removida"):
                    filho.setFont(c, riscado)
            filho.setToolTip(indice["descricao"],
                             ("Trocada por outra equivalente (a linha nova está logo abaixo). "
                              "Para voltar a esta: botão direito na nova › Desfazer a troca."
                              if g.get("trocada_por") else
                              "Removida da lista (botão direito › Recuperar).")
                             if g.get("removida") else
                             "Fora da lista: o iMos não a manda para o armazém.")
        if len(g.get("artigos_qt") or {}) > 1:
            filho.setToolTip(indice["artigo"], "Duplo clique: todos os artigos onde entra. "
                                               "Para escrever outro: F2.")
        else:
            filho.setToolTip(indice["artigo"], "Duplo clique para escrever o artigo.")
        caminho = self._imagem_ferragem(g)
        filho.setIcon(indice["imagem"], QIcon(caminho) if caminho else QIcon())
        filho.setToolTip(indice["imagem"], dica_imagem(Path(caminho), g["descricao"]) if caminho
                         else "Sem imagem: duplo clique para escolher, ou copie uma imagem e "
                              "carregue em Ctrl+V nesta célula.")

    # Nas linhas de corte por baixo de um perfil: a chave do perfil e o id do corte.
    PAPEL_CORTE_PERFIL = Qt.ItemDataRole.UserRole + 1
    PAPEL_CORTE_ID = Qt.ItemDataRole.UserRole + 2

    #: A coluna Imagem das ferragens nunca fica mais estreita do que isto (recuo da árvore +
    #: imagem de 44 px): o Paulo, 15-12-2026.
    LARGURA_MINIMA_IMAGEM = 70

    def _garantir_largura_imagem(self, coluna: int) -> None:
        """Se a coluna Imagem ficou estreita (largura memorizada pequena), volta ao mínimo e
        esquece essa largura, para a imagem da ferragem se ver sempre."""
        if self.arvore_ferragens.isColumnHidden(coluna) \
                or self.arvore_ferragens.columnWidth(coluna) >= self.LARGURA_MINIMA_IMAGEM:
            return
        guardadas = (self.prefs.get("larguras") or {}).get("ferragens") or {}
        guardadas.pop(self._chave_coluna(self.arvore_ferragens, coluna), None)
        antes = getattr(self, "_a_aplicar_larguras", False)
        self._a_aplicar_larguras = True
        try:
            self.arvore_ferragens.setColumnWidth(coluna, self.LARGURA_MINIMA_IMAGEM)
        finally:
            self._a_aplicar_larguras = antes

    def _cortes_por_artigo_na_arvore(self, filho: QTreeWidgetItem, g: dict, indice: dict) -> None:
        """Por baixo de cada perfil (SPP): os cortes por artigo e medida (Comp x Larg x Esp).
        Na fábrica cada perfil corta-se à parte e marca-se com o artigo (o Paulo, 30-11). Os
        cortes agrupados (15-12-2026) mostram o total e, por baixo, os cortes que o formam."""
        cinza = QBrush(QColor("#5D6D7E"))
        negrito = QFont()
        negrito.setBold(True)

        def linha_de(corte: dict, pai: QTreeWidgetItem) -> QTreeWidgetItem:
            agrupado = "grupo" in corte
            neto = QTreeWidgetItem([""] * len(self.COLUNAS_FERRAGEM))
            neto.setText(indice["descricao"],
                         f"⊞ Agrupado ({len(corte['membros'])} cortes num só)" if agrupado
                         else f"↳ {corte['artigo'] or '(sem artigo)'}")
            neto.setText(indice["qt"], str(corte["qt"]))
            neto.setText(indice["un"], "UN")
            neto.setText(indice["artigo"], corte["artigo"])
            neto.setText(indice["cortes"], lmi.texto_medida(corte) + " mm"
                         + (f"   = {corte['conta']}" if agrupado else ""))
            neto.setTextAlignment(indice["qt"], Qt.AlignmentFlag.AlignRight
                                  | Qt.AlignmentFlag.AlignVCenter)
            neto.setData(0, self.PAPEL_CORTE_PERFIL, g.get("chave"))
            neto.setData(0, self.PAPEL_CORTE_ID, corte["id"])
            neto.setFlags(neto.flags() & ~Qt.ItemFlag.ItemIsEditable)
            for c in range(len(self.COLUNAS_FERRAGEM)):
                neto.setForeground(c, cinza)
                if agrupado:
                    neto.setFont(c, negrito)
            dica = ("Corte agrupado: comprimento total = soma de Comp × Qt dos cortes por baixo. "
                    "Duplo clique muda o total; botão direito › Desagrupar." if agrupado else
                    "Comp x Larg x Esp do corte. Duplo clique muda o comprimento.")
            if corte["editado"]:
                neto.setBackground(indice["cortes"], QBrush(COR_EDITADA))
                dica += (f" Mudado na lista; {'a soma dá' if agrupado else 'no iMos'}: "
                         f"{lmi._f(corte['comp_imos']):g} mm.")
            neto.setToolTip(indice["cortes"], dica)
            pai.addChild(neto)
            return neto

        for corte in lmi.cortes_da_ferragem(g):
            neto = linha_de(corte, filho)
            for membro in corte.get("membros", []):
                linha_de(membro, neto)
            neto.setExpanded(True)
        filho.setExpanded(True)

    def _cortes_escolhidos(self) -> tuple[str, list[str]]:
        """(chave do perfil, ids dos cortes escolhidos). Um corte agrupado conta pelos cortes
        que o formam. Cortes de perfis diferentes: ("", [])."""
        perfis, ids = [], []
        for item in self.arvore_ferragens.selectedItems():
            perfil = item.data(0, self.PAPEL_CORTE_PERFIL)
            ident = item.data(0, self.PAPEL_CORTE_ID)
            if not perfil or not ident:
                continue
            perfis.append(perfil)
            if str(ident).startswith("grupo:"):
                ids += [item.child(k).data(0, self.PAPEL_CORTE_ID) for k in range(item.childCount())]
            else:
                ids.append(ident)
        if len(set(perfis)) != 1:
            return "", []
        return perfis[0], list(dict.fromkeys(ids))

    def _agrupar_cortes(self) -> None:
        if self.lista is None or self.so_ver:
            return
        if self._modo_ferragens() != "tipo":
            self.status_label.setText("Para agrupar cortes, escolha «Ver por: Tipo».")
            return
        perfil, ids = self._cortes_escolhidos()
        if len(ids) < 2:
            self.status_label.setText(
                "Agrupar cortes: em «Perfis e calhas», escolha duas ou mais linhas de corte (as "
                "que começam por ↳) do MESMO perfil, com Ctrl ou Shift, e carregue outra vez.")
            return
        self._guardar_desfazer()
        if not lmi.agrupar_cortes(self.lista, perfil, ids):
            self._desfazer.pop()
            return
        self._marcar_alterada()
        self._encher_ferragens()
        self.status_label.setText(
            f"{len(ids)} cortes juntos num só: no PDF sai uma linha com o comprimento total e a "
            "conta por baixo. Duplo clique no total para o ajustar. Ctrl+Z desfaz.")

    def _desagrupar_cortes(self, perfil: str, ids: list[str]) -> None:
        if self.lista is None or self.so_ver or not perfil:
            return
        self._guardar_desfazer()
        if not lmi.desagrupar_cortes(self.lista, perfil, ids):
            self._desfazer.pop()
            return
        self._marcar_alterada()
        self._encher_ferragens()
        self.status_label.setText("Cortes outra vez separados (um por linha). Ctrl+Z desfaz.")

    def _mudar_comp_corte(self, item: QTreeWidgetItem, repor: bool = False) -> None:
        """Escrever outro comprimento num corte, ou no total de um corte agrupado."""
        from PySide6.QtWidgets import QInputDialog  # noqa: PLC0415

        if self.lista is None or self.so_ver or item is None:
            return
        perfil = item.data(0, self.PAPEL_CORTE_PERFIL)
        ident = item.data(0, self.PAPEL_CORTE_ID)
        if not perfil or not ident:
            return
        valor = ""
        if not repor:
            indice = {c: i for i, (c, _t) in enumerate(self.COLUNAS_FERRAGEM)}
            atual = item.text(indice["cortes"]).split(" x ")[0].split(" mm")[0].strip()
            agrupado = str(ident).startswith("grupo:")
            valor, ok = QInputDialog.getText(
                self, "Comprimento do corte",
                ("Comprimento TOTAL do corte agrupado (mm):" if agrupado
                 else "Comprimento a cortar (mm):")
                + "\nPode escrever uma conta (ex.: 1310+5). Vazio volta ao "
                + ("valor da soma." if agrupado else "valor do iMos."), text=atual)
            if not ok:
                return
            if valor.strip() and lmi._f(lmi.avaliar(valor)) <= 0:
                self.status_label.setText("Comprimento não percebido: escreva um número em mm.")
                return
        self._guardar_desfazer()
        lmi.mudar_comp_corte(self.lista, perfil, ident, valor)
        self._marcar_alterada()
        self._encher_ferragens()
        self.status_label.setText("Comprimento do corte mudado (a amarelo; os metros do perfil "
                                  "acompanham). Ctrl+Z desfaz." if str(valor).strip() else
                                  "Comprimento do corte reposto.")

    def _menu_cortes(self, item: QTreeWidgetItem, posicao) -> None:
        """Botão direito numa linha de corte de um perfil."""
        ident = str(item.data(0, self.PAPEL_CORTE_ID) or "")
        perfil = item.data(0, self.PAPEL_CORTE_PERFIL)
        if item not in self.arvore_ferragens.selectedItems():
            self.arvore_ferragens.setCurrentItem(item)
        _p, ids = self._cortes_escolhidos()
        pai = item.parent()
        num_grupo = ident.startswith("grupo:") or bool(
            pai is not None and str(pai.data(0, self.PAPEL_CORTE_ID) or "").startswith("grupo:"))
        livres = not self.so_ver and self._modo_ferragens() == "tipo"
        menu = QMenu(self)
        menu.setToolTipsVisible(True)
        mudar = menu.addAction(icone_simbolo("✎"), "Mudar o comprimento…")
        mudar.setEnabled(livres)
        repor = menu.addAction(icone("atualizar"), "Repor o comprimento (iMos / soma)")
        repor.setEnabled(livres)
        menu.addSeparator()
        agrupar = menu.addAction(icone_simbolo("⊞"), f"Agrupar os cortes escolhidos ({len(ids)})")
        agrupar.setEnabled(livres and len(ids) >= 2)
        agrupar.setToolTip("Junta os cortes escolhidos num corte só (soma de Comp × Qt).")
        desagrupar = menu.addAction(icone_simbolo("⊟"), "Desagrupar")
        desagrupar.setEnabled(livres and num_grupo)
        menu.addSeparator()
        copiar = menu.addAction(icone_simbolo("⧉"), "Copiar\tCtrl+C")
        escolha = menu.exec(self.arvore_ferragens.viewport().mapToGlobal(posicao))
        if escolha == mudar:
            self._mudar_comp_corte(item)
        elif escolha == repor:
            self._mudar_comp_corte(item, repor=True)
        elif escolha == agrupar:
            self._agrupar_cortes()
        elif escolha == desagrupar:
            self._desagrupar_cortes(perfil, [ident] if ident.startswith("grupo:")
                                    else [str(pai.data(0, self.PAPEL_CORTE_ID))])
        elif escolha == copiar:
            self._copiar_celulas_ferragens()

    def _ferragem_atual(self) -> dict | None:
        item = self.arvore_ferragens.currentItem()
        return item.data(0, Qt.ItemDataRole.UserRole) if item else None

    def _ferragens_escolhidas(self) -> list[dict]:
        vistas, resultado = set(), []
        for item in self.arvore_ferragens.selectedItems():
            g = item.data(0, Qt.ItemDataRole.UserRole)
            if g and g["chave"] not in vistas:
                vistas.add(g["chave"])
                resultado.append(g)
        return resultado

    def _ferragem_mudou(self, item: QTreeWidgetItem, coluna: int) -> None:
        if self._a_encher or self.lista is None or self.so_ver:
            return
        g = item.data(0, Qt.ItemDataRole.UserRole)
        campo = self.COLUNAS_FERRAGEM[coluna][0] if 0 <= coluna < len(self.COLUNAS_FERRAGEM) else ""
        if not g or campo not in self.EDITAVEIS_FERRAGEM:
            return
        texto = item.text(coluna).strip()
        atual = self._valores_ferragem(g)[campo]
        conta = (g.get("contas") or {}).get(campo)
        if conta and texto == f"={conta}":  # abriu a célula e saiu sem mudar a conta
            self._a_encher = True
            item.setText(coluna, atual)
            self._a_encher = False
            return
        if texto == atual and not conta:
            return
        self._guardar_desfazer()
        if campo in ("preco", "total"):
            texto = texto.replace("€", "").strip()
        lmi.mudar_ferragem(self.lista, g["chave"], self._campo_ferragem(coluna), texto)
        self._marcar_alterada()
        nova = next((x for x in lmi.ferragens_da_lista(self.lista, True, True)
                     if x["chave"] == g["chave"]), None)
        if nova is not None:
            self._a_encher = True
            try:
                self._preencher_item_ferragem(item, nova, None, self._modo_ferragens())
            finally:
                self._a_encher = False
            self._mostrar_ferragem(item)

    def _duplo_clique_ferragem(self, item: QTreeWidgetItem, coluna: int) -> None:
        if item is not None and item.data(0, self.PAPEL_CORTE_ID):
            if self._modo_ferragens() == "tipo":
                self._mudar_comp_corte(item)   # linha de corte de um perfil
            return
        g = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        if not g:
            return
        campo = self.COLUNAS_FERRAGEM[coluna][0]
        if campo == "imagem" and not self.so_ver:
            self._imagem_da_ferragem(g)
        elif campo == "artigo" and len(g.get("artigos_qt") or {}) > 1:
            self._ver_artigos_ferragem(g)

    def _mostrar_ferragem(self, item, _anterior=None) -> None:
        g = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        self.btn_artigos_ferragem.setEnabled(bool(g))
        if not g:
            return
        caminho = self._imagem_ferragem(g)
        if caminho:
            self.imagem_ferragem.setPixmap(QPixmap(caminho).scaled(
                260, 220, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
        else:
            self.imagem_ferragem.setPixmap(QPixmap())
            self.imagem_ferragem.setText("Sem imagem (nem no iMos nem nas Matérias-Primas).\n"
                                         "Botão direito › Escolher imagem…")
        valores = self._valores_ferragem(g)
        cor_origem = "#B9770E" if valores["_origem"].startswith("iMos") else "#2E7D4F"
        preco = (f"{valores['preco']} <span style='color:{cor_origem}'>({valores['_origem']})</span>"
                 if valores["_preco"] else "— sem preço")
        linhas = [
            ("Tipo", lmi.NOMES_TIPO.get(g["tipo"], g["tipo"])), ("Ref PHC", g.get("ref_phc") or "—"),
            ("Ref fornecedor", g.get("ref_fornecedor") or "—"),
            ("Fornecedor", g.get("fornecedor") or "—"), ("Cor", g.get("cor") or "—"),
            ("Jogo de uniões", ", ".join(g.get("jogos", [])) or "—"),
            ("Quantidade", f"{valores['qt']} {g.get('un', '')}"
             + (f" <span style='color:#2471A3'>({valores['qt_imos']})</span>"
                if valores["qt_imos"] else "")),
            ("Preço un.", preco + " · <i>interno</i>"),
            ("Total", valores["total"] if valores["_preco"] else "—"),
            ("Notas", g.get("obs") or "—"),
        ]
        if g.get("cortes"):
            linhas.append(("Cortes (mm)", ", ".join(str(c) for c in sorted(g["cortes"]))))
        if g.get("trocada_de"):
            linhas.append(("Troca", lmi.texto_troca(g)))
        html = [f"<b>{g['descricao']}</b><table cellspacing='2'>"]
        html += [f"<tr><td style='color:#7F8C8D'>{a}</td><td>{b}</td></tr>" for a, b in linhas]
        html.append("</table>")
        if g.get("avisos"):
            html.append("<span style='color:#C0392B'>⚠ " + "; ".join(g["avisos"]) + "</span>")
        contagem = sorted((g.get("artigos_qt") or {}).items(), key=lambda par: -par[1])
        if contagem:
            html.append(f"<br><b>Em que artigos entra</b> ({len(contagem)}):<table>")
            html += [f"<tr><td>{a}</td><td align='right'>{q:g}</td></tr>" for a, q in contagem[:12]]
            html.append("</table>" + ("…" if len(contagem) > 12 else ""))
        self.detalhe_ferragem.setText("".join(html))

    def _ver_artigos_ferragem(self, g: dict | None) -> None:
        if self.lista is None:
            return
        if g is None:
            ferragens = [x for x in lmi.ferragens_da_lista(self.lista) if not x.get("removida")]
            titulo, sufixo = "Ferragens por artigo", "FERRAGENS_POR_ARTIGO"
        else:
            ferragens = [g]
            titulo = f"{g.get('ref_phc') or ''} {g.get('descricao', '')} — por artigo".strip()
            sufixo = "FERRAGEM_" + re.sub(r"[^A-Za-z0-9]+", "_", g.get("ref_phc") or "SEM_REF")
        linhas = lmi.ferragens_por_artigo(ferragens)
        pasta = self.pasta_obra

        def gerar(linhas_pdf):
            return exportar.pdf_ferragens_por_artigo(pasta / f"LMI_{self.obra}_{sufixo}.pdf",
                                                     linhas_pdf, self.lista, titulo)

        FerragemArtigosDialog(titulo, linhas, gerar, self).exec()

    def _pintar_ferragens(self, cor: str | None) -> None:
        """Cor de preenchimento das células escolhidas (None = sem cor), como nas Peças."""
        if self.lista is None or self.so_ver:
            return
        celulas = []
        for indice in self.arvore_ferragens.selectedIndexes():
            item = self.arvore_ferragens.itemFromIndex(indice)
            g = item.data(0, Qt.ItemDataRole.UserRole) if item else None
            if g:
                celulas.append((item, g["chave"], self.COLUNAS_FERRAGEM[indice.column()][0]))
        if not celulas:
            return
        self._guardar_desfazer()
        for _item, chave, campo in celulas:
            lmi.pintar_ferragem(self.lista, chave, campo, cor)
        self._marcar_alterada()
        novas = {g["chave"]: g for g in lmi.ferragens_da_lista(self.lista, True, True)}
        self._a_encher = True  # só estas linhas, para a seleção não se perder
        try:
            for item, chave in {id(i): (i, c) for i, c, _campo in celulas}.values():
                self._preencher_item_ferragem(item, novas[chave], None, self._modo_ferragens())
        finally:
            self._a_encher = False
        self.status_label.setText(f"{len(celulas)} célula(s) das ferragens "
                                  + ("pintada(s)." if cor else "sem cor.") + " Ctrl+Z desfaz.")

    def _copiar_celulas_ferragens(self) -> None:
        """Ctrl+C: as células escolhidas (para colar aqui ou no Excel), sem títulos. As linhas
        delas ficam também prontas para «Inserir a(s) linha(s) copiada(s) abaixo»."""
        arvore = self.arvore_ferragens
        escolhidas = {(id(arvore.itemFromIndex(i)), i.column()) for i in arvore.selectedIndexes()
                      if not arvore.isColumnHidden(i.column())}
        if not escolhidas:
            return
        itens = sorted(arvore.selectedItems(), key=lambda i: arvore.visualItemRect(i).y())
        colunas = sorted({c for _i, c in escolhidas}, key=arvore.header().visualIndex)
        self._copiar_ferragens()
        QGuiApplication.clipboard().setText("\r\n".join(
            "\t".join(i.text(c) if (id(i), c) in escolhidas else "" for c in colunas)
            for i in itens))
        self.status_label.setText(f"{len(escolhidas)} célula(s) copiada(s).")

    def _copiar_ferragens(self) -> None:
        import copy  # noqa: PLC0415

        itens = [i for i in self.arvore_ferragens.selectedItems()
                 if i.data(0, Qt.ItemDataRole.UserRole)]
        if not itens:
            return
        colunas = range(1, len(self.COLUNAS_FERRAGEM))  # sem a coluna da imagem
        texto = ["\t".join(self.COLUNAS_FERRAGEM[c][1] for c in colunas)]
        texto += ["\t".join(i.text(c) for c in colunas) for i in itens]
        QGuiApplication.clipboard().setText("\r\n".join(texto))
        self._ferragens_copiadas = [copy.deepcopy(i.data(0, Qt.ItemDataRole.UserRole)) for i in itens]
        self.status_label.setText(f"{len(itens)} linha(s) de ferragens copiada(s). Botão direito › "
                                  "«Inserir a(s) linha(s) copiada(s)» para as repetir.")

    def _nova_extra_de(self, g: dict, junto_de: str = "", lado: str = "abaixo") -> dict:
        nova = lmi.acrescentar_extra(self.lista, g.get("ref_phc", ""), g.get("descricao", ""),
                                     g.get("qt") or 1, g.get("un", "UN"), obs=g.get("obs", ""),
                                     imagem=g.get("imagem", ""), fornecedor=g.get("fornecedor", ""),
                                     junto_de=junto_de, lado=lado)
        nova.update({k: g.get(k, "") for k in ("cor", "ref_fornecedor", "imagem_lista",
                                               "medidas", "cortes_texto", "preco")})
        if g.get("artigo_principal"):
            nova["artigo"] = g["artigo_principal"]
        return nova

    def _inserir_ferragens_copiadas(self, abaixo_de: dict | None = None) -> None:
        copiadas = getattr(self, "_ferragens_copiadas", []) or []
        if self.lista is None or self.so_ver or not copiadas:
            return
        self._guardar_desfazer()
        # Em cadeia (cada uma abaixo da anterior), para ficarem pela ordem em que se copiaram.
        chaves: list[str] = []
        anterior = (abaixo_de or {}).get("chave", "")
        for g in copiadas:
            anterior = self._nova_extra_de(g, anterior)["chave"]
            chaves.append(anterior)
        self._marcar_alterada()
        self._depois_de_acrescentar(chaves)

    def _eliminar_ferragens(self, ferragens: list[dict]) -> None:
        if self.lista is None or self.so_ver or not ferragens:
            return
        self._guardar_desfazer()
        # Uma linha que veio de uma troca não se elimina sozinha (a original está riscada e a
        # ferragem deixava de ir para o armazém): desfaz-se a troca.
        n = sum(1 for g in ferragens
                if (lmi.desfazer_troca(self.lista, g["chave"]) if g.get("trocada_de")
                    else lmi.eliminar_extra(self.lista, g["chave"])))
        self._marcar_alterada()
        self._encher_ferragens()
        self.status_label.setText(f"{n} linha(s) acrescentada(s) eliminada(s). Ctrl+Z desfaz.")

    def _colar_imagem_ferragem(self, g: dict | None) -> None:
        """Cola a imagem copiada (ex.: recortada da Internet) na ferragem: grava um .png na
        pasta _IMAGENS da lista e fica ligada a esta linha."""
        if not g or self.so_ver or self.lista is None:
            return
        nome = "ferragem_" + (g.get("ref_phc") or g["chave"])
        try:
            destino = guardar_imagem_da_area_de_transferencia(self.caminho.parent / "_IMAGENS", nome)
        except OSError as erro:
            QMessageBox.warning(self, "Colar imagem", f"Não foi possível gravar a imagem:\n{erro}")
            return
        if destino is None:
            self.status_label.setText("Não há imagem copiada: copie a imagem (botão direito › Copiar "
                                      "imagem, no browser) e volte a colar.")
            return
        self._escrever_ferragem(g, "imagem_lista", f"_IMAGENS/{destino.name}")
        self.status_label.setText(f"Imagem colada em «{g.get('descricao', '')}» ({destino.name}).")

    def _pasta_imagens_ferragens(self) -> Path | None:
        """A pasta das imagens das listas de ferragens (Definições do Martelo)."""
        try:
            from app.db.session import SessionLocal  # noqa: PLC0415
            from app.services.system_setting_service import SystemSettingService  # noqa: PLC0415

            with SessionLocal() as session:
                valor = SystemSettingService(session).obter_valor(CHAVE_PASTA_IMAGENS, "") or ""
        except Exception:  # sem base (testes) ou sem rede
            valor = ""
        return Path(valor or PASTA_IMAGENS_PADRAO)

    @staticmethod
    def _utilizador_pasta() -> str:
        try:
            from app.core.session import app_session  # noqa: PLC0415

            nome = getattr(app_session.current_user, "username", None)
            if nome:
                return str(nome)
        except Exception:  # pragma: no cover - fora da app
            pass
        return lmi.utilizador_atual()

    def _menu_ferragens(self, posicao) -> None:
        if self.lista is None:
            return
        item = self.arvore_ferragens.itemAt(posicao)
        coluna = self.arvore_ferragens.columnAt(posicao.x())
        if item is not None and item.data(0, self.PAPEL_CORTE_ID):
            self._menu_cortes(item, posicao)
            return
        g = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        escolhidas = self._ferragens_escolhidas() or ([g] if g else [])
        menu = QMenu(self)
        menu.setToolTipsVisible(True)
        acoes = {}

        def acao(icon, texto, funcao, ativa=True, dica=""):
            a = menu.addAction(icon, texto)
            a.setEnabled(bool(ativa))
            if dica:
                a.setToolTip(dica)
            acoes[a] = funcao
            return a

        campo = self.COLUNAS_FERRAGEM[coluna][0] if 0 <= coluna < len(self.COLUNAS_FERRAGEM) else ""
        campo_lista = self._campo_ferragem(coluna)
        editar = bool(g) and not self.so_ver and self._modo_ferragens() != "artigo"
        livres = not self.so_ver
        copiadas = getattr(self, "_ferragens_copiadas", []) or []
        acao(icone_simbolo("⧉"), "Copiar\tCtrl+C", self._copiar_celulas_ferragens, item is not None,
             "Copia só as células escolhidas.")
        acao(icone_simbolo("☰"), "Copiar linha(s) inteira(s)", self._copiar_ferragens,
             bool(escolhidas),
             "Copia as linhas escolhidas com os títulos (para colar no Excel) e guarda-as para "
             "«Inserir a(s) linha(s) copiada(s) abaixo».")
        acao(icone_simbolo("📋"), "Colar nesta célula\tCtrl+V",
             lambda: self._colar_ferragem(item, coluna), editar and campo in self.EDITAVEIS_FERRAGEM)
        acao(icone("acao_limpar"), "Limpar esta célula",
             lambda: self._escrever_ferragem(g, campo_lista, ""),
             editar and campo in self.EDITAVEIS_FERRAGEM - {"descricao"})
        menu.addSeparator()
        if editar:
            menu_de_cores(menu, CORES_PREENCHIMENTO, self._pintar_ferragens)
            menu.addSeparator()
        acao(icone_simbolo("⤒"), "Inserir linha vazia acima",
             lambda: self._ferragem_livre(g, "acima"), livres and bool(g),
             "Uma linha nova para escrever à mão, logo acima desta (no mesmo grupo).")
        acao(icone_simbolo("⤓"), "Inserir linha vazia abaixo",
             lambda: self._ferragem_livre(g, "abaixo"), livres,
             "Uma linha nova para escrever à mão (descrição, Ref, Qt, imagem…), logo abaixo "
             "desta; sem linha escolhida vai para o grupo Extra.")
        acao(icone_simbolo("⧉"), f"Inserir a(s) linha(s) copiada(s) abaixo ({len(copiadas)})",
             lambda: self._inserir_ferragens_copiadas(g), livres and bool(copiadas),
             "Acrescenta, logo abaixo desta linha, uma cópia das linhas copiadas (Copiar linha(s) "
             "inteira(s)). Ficam como linhas acrescentadas (a verde).")
        acao(icone_simbolo("🔎"), "Inserir do catálogo (Matérias-Primas / PHC)…",
             lambda: self._ferragem_do_catalogo(g), livres,
             "As ferragens escolhidas ficam logo abaixo desta linha (sem linha, no grupo Extra).")
        acao(icone_simbolo("☰"), "Inserir das minhas listas…",
             lambda: self._ferragens_das_listas(g), livres,
             "As linhas marcadas ficam logo abaixo desta linha (sem linha, no grupo Extra).")
        acao(icone("nav_materias_primas"), "Inserir da lista geral (de todos)…",
             lambda: self._abrir_lista_geral(junto=g), True,
             "A lista de ferragens de todos: importar para as suas listas ou pôr logo na obra, "
             "abaixo desta linha.")
        acao(icone_simbolo("⇄"), "Trocar por equivalente…", lambda: self._trocar_ferragem(g),
             livres and bool(g) and not (g or {}).get("removida"),
             "Procura no PHC e nas Matérias-Primas o mesmo artigo noutra cor ou medida. A "
             "linha antiga fica riscada (vê-se em «mostrar removidas») e a nova entra no "
             "lugar dela, com a mesma quantidade, artigo e cortes.")
        acao(icone_simbolo("↶"), "Desfazer a troca (volta a linha original)",
             lambda: self._desfazer_troca_ferragem(g),
             livres and bool((g or {}).get("trocada_de")),
             "Tira esta linha e recupera a que estava antes da troca.")
        acao(icone_simbolo("⧈"), "Duplicar linha", lambda: self._duplicar_ferragem(g),
             livres and bool(g))
        acao(icone_simbolo("★"), "Guardar as escolhidas nas minhas listas…",
             lambda: self._guardar_nas_listas(escolhidas), bool(escolhidas))
        menu.addSeparator()
        acao(icone_simbolo("🖼"), "Escolher imagem…", lambda: self._imagem_da_ferragem(g),
             livres and bool(g), "Abre a sua pasta de imagens (pode ir às dos colegas).")
        acao(icone_simbolo("📋"), "Colar imagem (copiada da Internet…)",
             lambda: self._colar_imagem_ferragem(g), livres and bool(g),
             "Cola a imagem copiada; fica gravada na pasta da lista (_IMAGENS).")
        acao(icone("atualizar"), "Voltar à imagem do iMos / Matérias-Primas",
             lambda: self._escrever_ferragem(g, "imagem_lista", None),
             livres and bool(g) and bool((g or {}).get("imagem_lista")))
        acao(icone_simbolo("▤"), "Em que artigos entra…", lambda: self._ver_artigos_ferragem(g),
             bool(g))
        menu.addSeparator()
        extras = [x for x in escolhidas if lmi.e_extra(x)]
        acao(icone("orcamento_eliminar"), "Eliminar linha(s) acrescentada(s)",
             lambda: self._eliminar_ferragens(extras), livres and bool(extras),
             "Tira de vez as linhas acrescentadas à mão (Ctrl+Z desfaz). As do iMos riscam-se.")
        acao(icone("orcamento_eliminar"), "Remover linha(s) (fica riscada)",
             lambda: self._remover_ferragens(escolhidas, True), livres and bool(escolhidas))
        acao(icone_simbolo("↶"), "Recuperar linha(s)",
             lambda: self._remover_ferragens(escolhidas, False),
             livres and any(x.get("removida") for x in escolhidas))
        acao(icone("atualizar"), "Repor os valores do iMos", lambda: self._repor_ferragens(escolhidas),
             livres and any(x.get("editadas") for x in escolhidas))
        menu.addSeparator()
        por_tipo = self._modo_ferragens() == "tipo"
        acao(icone_simbolo("▲"), "Mover para cima", lambda: self._mover_ferragens(-1),
             livres and por_tipo and bool(escolhidas))
        acao(icone_simbolo("▼"), "Mover para baixo", lambda: self._mover_ferragens(1),
             livres and por_tipo and bool(escolhidas))
        acao(icone("atualizar"), "Voltar à ordem automática",
             self._ordem_automatica_ferragens, livres and bool(self.lista.get("ferragens_ordem")),
             "Esquece a ordem mudada com as setas e volta aos conjuntos de jogos de uniões.")
        menu.addSeparator()
        acao(icone_simbolo("↺"), f"Desfazer\tCtrl+Z ({len(self._desfazer)})", self._desfazer_ultima,
             bool(self._desfazer) and livres)
        escolha = menu.exec(self.arvore_ferragens.viewport().mapToGlobal(posicao))
        if escolha in acoes:
            acoes[escolha]()

    def _escrever_ferragem(self, g: dict | None, campo: str, valor) -> None:
        if self.lista is None or self.so_ver or not g:
            return
        self._guardar_desfazer()
        if valor is None:  # tirar um campo próprio da lista (ex.: a imagem escolhida)
            for extra in self.lista.get("ferragens_extra", []):
                if extra["chave"] == g["chave"]:
                    extra.pop(campo, None)
            (self.lista.get("ferragens_marcas") or {}).get(g["chave"], {}).pop(campo, None)
        else:
            lmi.mudar_ferragem(self.lista, g["chave"], campo, valor)
        self._marcar_alterada()
        self._encher_ferragens()

    def _colar_ferragem(self, item, coluna: int) -> None:
        g = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        texto = QGuiApplication.clipboard().text().strip().split("\n")[0].split("\t")[0].strip()
        if g and texto:
            self._escrever_ferragem(g, self._campo_ferragem(coluna), texto)

    def _ferragem_livre(self, junto: dict | None = None, lado: str = "abaixo") -> None:
        if self.lista is None or self.so_ver:
            return
        self._guardar_desfazer()
        nova = lmi.acrescentar_extra(self.lista, "", "Linha nova (escreva a descrição)", 1,
                                     junto_de=(junto or {}).get("chave", ""), lado=lado)
        self._marcar_alterada()
        self._depois_de_acrescentar([nova["chave"]])

    def _depois_de_acrescentar(self, chaves: list[str]) -> None:
        self.ver_ferragens.buttons()[0].setChecked(True)
        self._encher_ferragens()
        indice = {c: i for i, (c, _t) in enumerate(self.COLUNAS_FERRAGEM)}
        for i in range(self.arvore_ferragens.topLevelItemCount()):
            pai = self.arvore_ferragens.topLevelItem(i)
            for k in range(pai.childCount()):
                filho = pai.child(k)
                if (filho.data(0, Qt.ItemDataRole.UserRole) or {}).get("chave") == chaves[-1]:
                    self.arvore_ferragens.setCurrentItem(filho, indice["descricao"])
                    self.arvore_ferragens.scrollToItem(filho)
        self.separadores.setCurrentWidget(self.pagina_ferragens)
        self.status_label.setText(f"{len(chaves)} ferragem(ns) acrescentada(s) (a verde). Duplo "
                                  "clique para mudar; botão direito › Escolher imagem…")

    def _procurar_catalogo(self, termo: str) -> list[dict]:
        from app.db.session import SessionLocal  # noqa: PLC0415

        with SessionLocal() as session:
            return lmi.procurar_catalogo(session, termo)

    @staticmethod
    def _chave_junto(junto) -> str:
        """A chave da linha escolhida (as novas ficam logo abaixo dela), ou vazio."""
        return str(junto.get("chave") or "") if isinstance(junto, dict) else ""

    def _ferragem_do_catalogo(self, junto: dict | None = None) -> None:
        if self.lista is None or self.so_ver:
            return
        junto_de = self._chave_junto(junto)
        janela = CatalogoFerragensDialog(self._procurar_catalogo, self)
        if janela.exec() != QDialog.DialogCode.Accepted or not janela.escolhidos():
            return
        self._guardar_desfazer()
        chaves = []
        for r in janela.escolhidos():
            nova = lmi.acrescentar_extra(self.lista, r["ref_phc"], r["descricao"],
                                         janela.quantidade(), r.get("un") or "UN",
                                         junto_de=junto_de)
            chaves.append(nova["chave"])
            junto_de = nova["chave"] if junto_de else ""   # as seguintes, por baixo desta
            ref = (r["ref_phc"] or "").upper()
            if r.get("preco") and ref:
                if r["origem"] == "PHC":
                    self._phc.setdefault(ref, {"Descricao": r["descricao"],
                                               "Preco_Custo": r["preco"], "Unidade": r.get("un")})
                else:
                    self._mp_refs.setdefault(r["ref_phc"], {"descricao": r["descricao"],
                                                            "preco": r["preco"], "imagem": ""})
        self._marcar_alterada()
        self._depois_de_acrescentar(chaves)

    # ---- trocar por equivalente (o Paulo, 19-12-2026) ----
    def _procurar_equivalentes(self, termo: str) -> list[dict]:
        """Como o catálogo, mas com mais resultados: quem ordena é a semelhança."""
        from app.db.session import SessionLocal  # noqa: PLC0415

        with SessionLocal() as session:
            return lmi.procurar_catalogo(session, termo, limite=200)

    def _ficheiro_equivalencias(self) -> Path | None:
        pasta = self._pasta_imagens_ferragens()
        return lmi.ficheiro_equivalencias(pasta) if pasta is not None else None

    def _trocar_ferragem(self, g: dict | None) -> None:
        """Troca a linha por um artigo equivalente do PHC / Matérias-Primas: a antiga fica
        riscada e a nova entra no lugar dela."""
        if self.lista is None or self.so_ver or not g or g.get("removida"):
            return
        from app.ui.widgets.lista_material_ferragens import EquivalentesDialog  # noqa: PLC0415

        ficheiro = self._ficheiro_equivalencias()
        usadas = lmi.equivalentes_usadas(lmi.ler_equivalencias(ficheiro), g) if ficheiro else {}
        janela = EquivalentesDialog(g, self._procurar_equivalentes, usadas, self)
        if janela.exec() != QDialog.DialogCode.Accepted or not janela.escolhidos():
            return
        r = janela.escolhidos()[0]
        self._guardar_desfazer()
        nova = lmi.trocar_ferragem(self.lista, g, r, janela.quantidade())
        ref = (r.get("ref_phc") or "").upper()
        if r.get("preco") and ref:
            if r.get("origem") == "PHC":
                self._phc.setdefault(ref, {"Descricao": r["descricao"],
                                           "Preco_Custo": r["preco"], "Unidade": r.get("un")})
            else:
                self._mp_refs.setdefault(r["ref_phc"], {"descricao": r["descricao"],
                                                        "preco": r["preco"], "imagem": ""})
        # para todos os colegas; False = o ficheiro existe mas não se leu, ou não se gravou
        sem_registo = ficheiro is not None and lmi.registar_equivalencia(ficheiro, g, r) is False
        self._marcar_alterada()
        self._depois_de_acrescentar([nova["chave"]])
        self.status_label.setText(
            f"Trocada: {g.get('ref_phc') or 'sem Ref'} «{g.get('descricao', '')}» → "
            f"{nova['ref_phc'] or 'sem Ref'} «{nova['descricao']}». A antiga ficou riscada "
            "(«mostrar removidas»). Ctrl+Z desfaz."
            + (f" ATENÇÃO: não foi possível ler {ficheiro.name}; nada foi gravado nas "
               "equivalências dos colegas (a troca nesta obra ficou feita). Tente outra vez."
               if sem_registo else ""))

    def _desfazer_troca_ferragem(self, g: dict | None) -> None:
        if self.lista is None or self.so_ver or not (g or {}).get("trocada_de"):
            return
        self._guardar_desfazer()
        antiga = lmi.desfazer_troca(self.lista, g["chave"])
        self._marcar_alterada()
        self._encher_ferragens()
        if antiga:
            self._escolher_ferragens([antiga])
        self.status_label.setText("Troca desfeita: voltou a linha original. Ctrl+Z repõe a troca.")

    def _copiar_imagem_para_lista(self, ficheiro: str, nome: str) -> str:
        import shutil  # noqa: PLC0415

        pasta = self.caminho.parent / "_IMAGENS"
        pasta.mkdir(parents=True, exist_ok=True)
        destino = pasta / (re.sub(r"[^A-Za-z0-9_.-]+", "_", nome) + Path(ficheiro).suffix.lower())
        if destino.exists():
            exportar.guardar_antigo(destino)
        shutil.copyfile(ficheiro, destino)
        return f"_IMAGENS/{destino.name}"

    def _ferragens_das_listas(self, junto: dict | None = None) -> None:
        """``junto``: a linha escolhida; as novas ficam logo abaixo dela, pela ordem da lista
        (o Paulo, 10-12-2026). Sem linha escolhida vão para o grupo Extra."""
        if self.lista is None or self.so_ver:
            return
        self._junto_listas = self._chave_junto(junto)
        janela = ListasFerragensDialog(self.prefs.get("listas_ferragens") or {}, self,
                                       **self._opcoes_listas())
        if janela.exec() != QDialog.DialogCode.Accepted:
            return
        self.prefs["listas_ferragens"] = janela.listas
        self.prefs["listas_ferragens_colunas"] = janela.estado_colunas
        self._gravar_prefs()
        marcadas = janela.marcadas()
        if not marcadas:
            self.status_label.setText("As suas listas de ferragens foram gravadas.")
            return
        self._por_linhas_na_obra(marcadas)

    def _por_linhas_na_obra(self, marcadas: list[dict]) -> None:
        """Põe na obra linhas das minhas listas ou da lista geral, logo abaixo da linha
        escolhida (``self._junto_listas``) ou, sem ela, no grupo Extra."""
        if self.lista is None or self.so_ver or not marcadas:
            return
        junto_de = getattr(self, "_junto_listas", "")
        self._guardar_desfazer()
        chaves = []
        for m in marcadas:
            # Só passam as colunas que a lista de ferragens da obra tem (o Paulo, 01-12-2026).
            nova = lmi.extra_da_minha_lista(self.lista, m, junto_de)
            junto_de = nova["chave"] if junto_de else ""   # as seguintes, por baixo desta
            imagem = m.get("imagem", "")
            if imagem and Path(imagem).is_file():
                try:
                    nova["imagem_lista"] = self._copiar_imagem_para_lista(imagem, f"ferragem_{nova['chave']}")
                except OSError:
                    pass
            chaves.append(nova["chave"])
        self._junto_listas = junto_de
        self._marcar_alterada()
        self._depois_de_acrescentar(chaves)

    # ---- lista geral de ferragens, de todos (o Paulo, 15-12-2026) ----
    def _abrir_lista_geral(self, minhas=None, junto: dict | None = None) -> None:
        """Abre a lista geral. ``minhas``: a janela «As minhas listas» que a pediu (as linhas
        importadas vão para ela); sem ela, vão para as minhas listas gravadas."""
        from app.ui.widgets.lista_material_ferragens import ListaGeralDialog  # noqa: PLC0415

        pasta = self._pasta_imagens_ferragens()
        if pasta is None:
            QMessageBox.information(self, "Lista geral", "Falta a pasta das imagens das listas "
                                    "nas Definições do Martelo: é lá que a lista geral fica.")
            return
        if minhas is None:
            self._junto_listas = self._chave_junto(junto)
        opcoes = self._opcoes_listas()
        opcoes["listas_colegas"] = lambda: self._listas_de_todos(
            minhas.listas if minhas is not None else None)
        pai = minhas if minhas is not None else self
        try:
            janela = ListaGeralDialog(
                lmi.ficheiro_lista_geral(pasta), pai,
                importar=(lambda linhas: minhas.receber_linhas(linhas, "da lista geral"))
                if minhas is not None else
                (lambda linhas: self._importar_para_as_minhas(linhas, janela)),
                por_na_obra=None if self.lista is None or self.so_ver else self._por_linhas_na_obra,
                **opcoes)
        except (OSError, ValueError) as erro:
            QMessageBox.warning(self, "Lista geral",
                                f"Não foi possível abrir a lista geral:\n{erro}")
            return
        janela.exec()
        self.prefs["listas_ferragens_colunas"] = janela.estado_colunas
        if minhas is not None:
            minhas.estado_colunas = janela.estado_colunas
        else:
            self._gravar_prefs_silencioso()

    def _importar_para_as_minhas(self, linhas: list[dict], pai) -> str | None:
        """Da lista geral diretamente para as minhas listas (pergunta a pasta) e grava-as."""
        from app.ui.widgets.lista_material_ferragens import escolher_lista_destino  # noqa: PLC0415

        listas = self.prefs.get("listas_ferragens") or {}
        destino = escolher_lista_destino(pai, listas, len(linhas), "", "da lista geral")
        if destino is None:
            return None
        listas.setdefault(destino, [])
        listas[destino] += [dict(l) for l in linhas]
        self.prefs["listas_ferragens"] = listas
        return destino if self._gravar_prefs() else None

    def _listas_de_todos(self, minhas: dict | None = None) -> dict:
        """As listas dos colegas e as minhas, para encher a lista geral a partir delas."""
        todas = dict(self._listas_dos_colegas())
        minhas = minhas if minhas is not None else (self.prefs.get("listas_ferragens") or {})
        minhas = {n: l for n, l in minhas.items() if l}
        if minhas:
            todas = {"(as minhas listas)": minhas, **todas}
        return todas

    def _guardar_nas_listas(self, ferragens: list[dict]) -> None:
        linhas = [lmi.linha_minha_lista({
            "descricao": g.get("descricao", ""), "ref_phc": g.get("ref_phc", ""),
            "qt": float(g.get("qt") or 1), "un": g.get("un", "UN"), "obs": g.get("obs", ""),
            "cor": g.get("cor", ""), "fornecedor": g.get("fornecedor", ""),
            "ref_fornecedor": g.get("ref_fornecedor", ""), "preco": g.get("preco", ""),
            "imagem": self._imagem_ferragem(g), "origem": f"Obra {self.obra}",
        }) for g in ferragens]
        self._junto_listas = ""
        janela = ListasFerragensDialog(self.prefs.get("listas_ferragens") or {}, self,
                                       novas_linhas=linhas, **self._opcoes_listas())
        if janela.exec() == QDialog.DialogCode.Accepted:
            self.prefs["listas_ferragens"] = janela.listas
            self.prefs["listas_ferragens_colunas"] = janela.estado_colunas
            self._gravar_prefs()
            self.status_label.setText("Gravado nas suas listas de ferragens.")

    def _opcoes_listas(self) -> dict:
        return {"pasta_imagens": self._pasta_imagens_ferragens(),
                "utilizador": self._utilizador_pasta(),
                "estado_colunas": self.prefs.get("listas_ferragens_colunas") or {},
                "procurar": self._procurar_catalogo,
                "listas_colegas": self._listas_dos_colegas,
                "lista_geral": self._abrir_lista_geral}

    @staticmethod
    def _listas_dos_colegas() -> dict:
        from app.db.session import SessionLocal  # noqa: PLC0415

        with SessionLocal() as session:
            return lmi.listas_ferragens_dos_colegas(session)

    def _duplicar_ferragem(self, g: dict | None) -> None:
        if self.lista is None or self.so_ver or not g:
            return
        self._guardar_desfazer()
        nova = self._nova_extra_de(g, g.get("chave", ""))
        self._marcar_alterada()
        self._depois_de_acrescentar([nova["chave"]])

    def _imagem_da_ferragem(self, g: dict | None) -> None:
        if not g or self.so_ver:
            return
        inicio = ""
        pasta = self._pasta_imagens_ferragens()
        if pasta is not None:
            from app.ui.widgets.lista_material_ferragens import _nome_pasta  # noqa: PLC0415

            proprias = pasta / _nome_pasta(self._utilizador_pasta())
            inicio = str(proprias if proprias.is_dir() else pasta) if pasta.is_dir() else ""
        ficheiro, _ = QFileDialog.getOpenFileName(
            self, f"Imagem de {g.get('descricao', '')} (a sua pasta; pode ir às dos colegas)",
            inicio, "Imagens (*.jpg *.jpeg *.png *.bmp)")
        if not ficheiro:
            return
        try:
            relativo = self._copiar_imagem_para_lista(
                ficheiro, "ferragem_" + (g.get("ref_phc") or g["chave"]))
        except OSError as erro:
            QMessageBox.warning(self, "Imagem", f"Não foi possível copiar a imagem:\n{erro}")
            return
        self._escrever_ferragem(g, "imagem_lista", relativo)

    def _remover_ferragens(self, ferragens: list[dict], remover: bool) -> None:
        if self.lista is None or self.so_ver or not ferragens:
            return
        self._guardar_desfazer()
        for g in ferragens:
            lmi.remover_ferragem(self.lista, g["chave"], remover)
        self._marcar_alterada()
        self._encher_ferragens()
        self.status_label.setText(
            f"{len(ferragens)} linha(s) " + ("removida(s) (ficam riscadas em «mostrar removidas»)."
                                             if remover else "recuperada(s).") + " Ctrl+Z desfaz.")

    def _mover_ferragens(self, sentido: int) -> None:
        """As setas: sobe ou desce as linhas escolhidas uma posição (o Paulo, 10-12-2026)."""
        if self.lista is None or self.so_ver:
            return
        if self._modo_ferragens() != "tipo":
            self.status_label.setText("Para mudar a ordem das linhas, escolha «Ver por: Tipo».")
            return
        escolhidas = self._ferragens_escolhidas()
        if not escolhidas:
            self.status_label.setText("Escolha primeiro uma ou mais linhas de ferragens.")
            return
        chaves = [g["chave"] for g in escolhidas]
        self._guardar_desfazer()
        if not lmi.mover_ferragens(self.lista, chaves, sentido, self.ver_fora.isChecked(),
                                   self.ver_removidas.isChecked()):
            self._desfazer.pop()
            self.status_label.setText("A(s) linha(s) já está(ão) no "
                                      + ("topo" if sentido < 0 else "fim") + " do grupo.")
            return
        self._marcar_alterada()
        self._encher_ferragens()
        self._escolher_ferragens(chaves)
        self.status_label.setText(
            f"{len(chaves)} linha(s) movida(s) para " + ("cima" if sentido < 0 else "baixo")
            + ". A ordem sai igual no PDF e no Excel. Ctrl+Z desfaz.")

    def _escolher_ferragens(self, chaves: list[str]) -> None:
        """Volta a escolher (a linha inteira) as ferragens com estas chaves."""
        alvo = set(chaves)
        self.arvore_ferragens.clearSelection()
        primeiro = None
        for t in range(self.arvore_ferragens.topLevelItemCount()):
            pai = self.arvore_ferragens.topLevelItem(t)
            for k in range(pai.childCount()):
                filho = pai.child(k)
                g = filho.data(0, Qt.ItemDataRole.UserRole)
                if g and g.get("chave") in alvo:
                    primeiro = primeiro or filho
                    for c in range(self.arvore_ferragens.columnCount()):
                        idx = self.arvore_ferragens.indexFromItem(filho, c)
                        self.arvore_ferragens.selectionModel().select(
                            idx, QItemSelectionModel.SelectionFlag.Select)
        if primeiro is not None:
            self.arvore_ferragens.selectionModel().setCurrentIndex(
                self.arvore_ferragens.indexFromItem(primeiro, 0),
                QItemSelectionModel.SelectionFlag.NoUpdate)
            self.arvore_ferragens.scrollToItem(primeiro)

    def _ordem_automatica_ferragens(self) -> None:
        if self.lista is None or self.so_ver:
            return
        self._guardar_desfazer()
        if not lmi.repor_ordem_ferragens(self.lista):
            self._desfazer.pop()
            return
        self._marcar_alterada()
        self._encher_ferragens()
        self.status_label.setText("Ferragens outra vez pela ordem automática. Ctrl+Z desfaz.")

    def _repor_ferragens(self, ferragens: list[dict]) -> None:
        if self.lista is None or self.so_ver:
            return
        self._guardar_desfazer()
        for g in ferragens:
            lmi.repor_ferragem(self.lista, g["chave"])
        self._marcar_alterada()
        self._encher_ferragens()

    def _montar_revisor(self) -> None:
        self.pagina_revisor = QWidget()
        v = QVBoxLayout(self.pagina_revisor)
        self.titulo_revisor = QLabel()
        self.titulo_revisor.setWordWrap(True)
        v.addWidget(self.titulo_revisor)
        self.tabela_revisor = TabelaRealcada(0, 5)
        self.tabela_revisor.setHorizontalHeaderLabels(
            ["Gravidade", "Regra", "ID", "Coluna", "O que se passa"]
        )
        self.tabela_revisor.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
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
        self.lista_conjuntos.setStyleSheet(tema.ESTILO_LISTAS)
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
        editar_colagem = QPushButton("Editar a colagem…")
        editar_colagem.setToolTip("Mudar este conjunto: peças por conjunto, nº de conjuntos (Qt), "
                                  "+Comp/+Larg, orlas antes e depois de colar, CNC.")
        editar_colagem.clicked.connect(self._editar_conjunto_atual)
        desfazer_colagem = QPushButton("Desfazer a colagem")
        desfazer_colagem.setToolTip("Tirar o código Colar das linhas deste conjunto (a Qt fica).")
        desfazer_colagem.clicked.connect(self._desfazer_colagem)
        linha_pdf.addWidget(editar_colagem)
        linha_pdf.addWidget(desfazer_colagem)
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
        self.tabela_cam = TabelaRealcada(0, 5)
        self.tabela_cam.setHorizontalHeaderLabels(
            ["Peça", "Medidas", "Artigo", "Forma", "O que corrigir no iMos"]
        )
        self.tabela_cam.horizontalHeader().setSectionResizeMode(
            4, QHeaderView.ResizeMode.Stretch
        )
        self.tabela_cam.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_cam.setToolTip("Clique numa peça para ver o desenho dela à direita.")
        self.tabela_cam.currentCellChanged.connect(lambda r, *_: self._mostrar_peca_cam(r))
        ve.addWidget(self.tabela_cam, 2)
        self.titulo_orlas = QLabel()
        self.titulo_orlas.setWordWrap(True)
        ve.addWidget(self.titulo_orlas)
        self.tabela_orlas = TabelaRealcada(0, 7)
        self.tabela_orlas.setHorizontalHeaderLabels(
            ["ID", "Descrição", "Material", "Lado", "Orla", "Origem"]
        )
        self.tabela_orlas.horizontalHeader().setSectionResizeMode(
            6, QHeaderView.ResizeMode.Stretch
        )
        self.tabela_orlas.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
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
            from app.ui.widgets.lista_material_ferragens import perguntar_lista_em_uso  # noqa: PLC0415

            resposta = perguntar_lista_em_uso(self, outro)
            if resposta is None:
                return False
            self.so_ver = resposta != "tomar"
        try:
            self.lista = lmi.ler_lista(self.caminho)
        except (OSError, ValueError) as erro:
            QMessageBox.critical(self, "Lista Material Integrada",
                                 f"Não foi possível ler a lista gravada:\n{erro}")
            return False
        if not self.so_ver:
            try:
                lmi.trancar(self.caminho)
            except OSError as erro:   # sem trinco não há edição: fica só para ver
                self.so_ver = True
                self._motivo_so_ver = f"não foi possível escrever na pasta da lista ({erro})."
        self._carregar_streamlit()
        self._carregar_ordem()
        leitura = self._ler_imos()
        if self.lista is None:
            if leitura is None:
                if not self.so_ver:
                    lmi.destrancar(self.caminho)  # a janela não chega a abrir
                return False
            linhas_imos, gravacao, avisos = leitura
            if not linhas_imos:
                QMessageBox.warning(self, "Lista Material Integrada",
                                    f"A obra «{self.obra}» não tem peças na base do iMos.")
                return False
            self.lista = lmi.nova_lista(self.obra, linhas_imos, gravacao, ordem=self.ordem,
                                        cabecalho=self.cabecalho_obra)
            self.lista["avisos_cam"] = avisos
            self.lista["avisos_maquinas"] = list(self._avisos_maquinas)
            if getattr(self, "_bom_zero", None):
                self.lista["bom_zero"] = dict(self._bom_zero)   # resposta da 1.ª leitura
            self.lista["avisos_sutado"] = self._sutados
            lmi.ignorar_sutados(self.lista, self._sutados_ignorados)
            if not self.so_ver:
                try:
                    lmi.gravar_lista(self.caminho, self.lista)
                except OSError as erro:
                    QMessageBox.warning(self, "Lista Material Integrada",
                                        f"Não foi possível gravar a lista:\n{erro}")
                    lmi.destrancar(self.caminho)
                    return False
            self._avisar_maquinas()
            # As ferramentas (rasgos, agrupar) analisam-se logo, para não ficarem esquecidas.
            QTimer.singleShot(300, lambda: self._depois_de_importar(reaplicar=False))
            self.status_label.setText(
                f"1.ª importação: {len(linhas_imos)} linhas lidas do iMos e gravadas."
            )
        elif leitura is not None:
            if self.cabecalho_obra:
                self.lista["cabecalho"] = dict(self.cabecalho_obra)
            self._juntar_leitura(*leitura, perguntar=False)
        elif not self._parou_para_cad:
            self.status_label.setText(
                "Não foi possível ler o iMos: a lista abriu como estava gravada."
            )
        self._guardar_ferragens_lidas()
        self._carregar_materiais()
        self._marcar_gravada()
        self._encher_tudo()
        if self.so_ver:
            self._modo_so_ver()
        elif self._obra_arquivada_por_fechar():
            QTimer.singleShot(300, self._rever_obra_arquivada)
        return True

    def _obra_arquivada_por_fechar(self) -> bool:
        """A obra foi produzida e entregue (Arquivado na Produção) e a lista ainda não fechou."""
        if self.lista is None:
            return False
        cab = {**(self.lista.get("cabecalho") or {}), **(self.cabecalho_obra or {})}
        return (str(cab.get("estado") or "").strip().casefold() == "arquivado"
                and lmi.estado_fase(self.lista, "fechar")["estado"] not in ("feita", "saltada"))

    def _rever_obra_arquivada(self) -> None:
        """Obra arquivada: tempos do Streamlit e preços de hoje, para fechar o custo real e
        comparar com o orçamento (o Paulo, 05-12-2026). Nada se grava sem o utilizador."""
        from app.services.lista_material_custo_service import eur  # noqa: PLC0415

        if self.so_ver or not self._obra_arquivada_por_fechar():
            return
        self.separadores.setCurrentWidget(self.pagina_custo)
        r = self.pagina_custo.rever_obra_arquivada()
        if lmi.estado_fase(self.lista, "custo")["estado"] == "por":
            lmi.marcar_fase(self.lista, "custo", "curso", "Obra arquivada: custo a fechar")
            self._marcar_alterada()
            self._encher_fases()
        linhas = ["• Tempos de produção: a consultar no Streamlit (chegam em segundos)."
                  if r["tempos"] else
                  "• Tempos de produção: não consegui pedir ao Streamlit — use «Consultar tempos»."]
        if not r["fixados"]:
            linhas.append("• Preços: ainda não foram fixados, por isso já são os de hoje.")
        elif r["diferencas"]:
            linhas.append(f"• Preços: {len(r['diferencas'])} mudaram desde que foram fixados "
                          "(PHC, WoodStore e Matérias-Primas).")
        else:
            linhas.append("• Preços: os fixados continuam iguais aos de hoje.")
        if r["sem_preco"]:
            nomes = ", ".join(l.descricao for l in r["sem_preco"][:5])
            linhas.append(f"• {len(r['sem_preco'])} linha(s) sem preço (contam 0 €), talvez "
                          f"materiais novos que não estão no PHC/WoodStore: {nomes}"
                          + ("…" if len(r["sem_preco"]) > 5 else "") + ".")
        if r["orcamento"] > 0:
            linhas.append(f"• Custo de hoje {eur(r['custo'])} para um orçamento de "
                          f"{eur(r['orcamento'])}.")
        caixa = QMessageBox(self)
        caixa.setIcon(QMessageBox.Icon.Information)
        caixa.setWindowTitle("Obra arquivada: fechar o custo")
        caixa.setText(
            "Esta obra já foi produzida e entregue (Arquivado na Produção). Revi o Custo da "
            "obra para o fechar com os valores reais:\n\n" + "\n".join(linhas)
            + "\n\nConfira o separador «Custo da obra», grave a lista e, no fim, "
            "«Fechar a lista».")
        ver = None
        if r["diferencas"]:
            ver = caixa.addButton("Ver os preços agora", QMessageBox.ButtonRole.AcceptRole)
            ver.setToolTip("Mostra os preços que mudaram; escolhe quais passam para os de hoje.")
        ok = caixa.addButton("Ver o custo", QMessageBox.ButtonRole.RejectRole)
        ok.setToolTip("Fecha este aviso e fica no separador «Custo da obra».")
        caixa.exec()
        if ver is not None and caixa.clickedButton() is ver:
            self.pagina_custo._atualizar_precos()
        self.status_label.setText("Obra arquivada: Custo da obra revisto; feche a lista quando "
                                  "estiver conferido.")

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
        self.desenho_btn.setChecked(bool(self.prefs.get("desenho_visivel", True)))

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
            if nome in self.TABELAS_COM_ORDEM:
                # Nas Orlas o utilizador arruma as colunas a arrastar o título (15-12-2026).
                cabecalho.setSectionsMovable(True)
                cabecalho.setToolTip(cabecalho.toolTip() + " Arraste o título para mudar a "
                                     "coluna de sítio (a ordem fica memorizada para si).")
                cabecalho.sectionMoved.connect(
                    lambda _l, _de, _para, n=nome, w=widget: self._ordem_mudou(n, w))

    #: Tabelas onde as colunas mudam de sítio a arrastar o título.
    TABELAS_COM_ORDEM = ("orlas_encomenda", "orlas_resumo")

    def _ordem_mudou(self, nome: str, widget) -> None:
        if getattr(self, "_a_aplicar_larguras", True) or self._a_encher:
            return
        cabecalho = self._cabecalho_de(widget)
        self.prefs.setdefault("ordem_colunas_tabelas", {})[nome] = [
            self._chave_coluna(widget, cabecalho.logicalIndex(v)) for v in range(cabecalho.count())]
        self._timer_larguras.start()
        self.status_label.setText("Ordem das colunas memorizada para si (botão direito no título "
                                  "› «Repor a ordem das colunas» volta à de origem).")

    def _aplicar_ordem_colunas(self, nome: str, widget) -> None:
        """Põe as colunas pela ordem que o utilizador arrastou (as novas ficam no fim)."""
        if nome not in self.TABELAS_COM_ORDEM:
            return
        cabecalho = self._cabecalho_de(widget)
        titulos = [self._chave_coluna(widget, c) for c in range(cabecalho.count())]
        guardada = [t for t in (self.prefs.get("ordem_colunas_tabelas") or {}).get(nome) or []
                    if t in titulos]
        ordem = guardada + [t for t in titulos if t not in guardada]
        antes = self._a_aplicar_larguras
        self._a_aplicar_larguras = True
        try:
            for destino, titulo in enumerate(ordem):
                atual = cabecalho.visualIndex(titulos.index(titulo))
                if atual != destino:
                    cabecalho.moveSection(atual, destino)
        finally:
            self._a_aplicar_larguras = antes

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

    def _ligar_menus_titulos(self) -> None:
        """Botão direito no título de qualquer tabela: mostrar/ocultar colunas (o Paulo, 30-11:
        em cada tabela, em vez das Preferências)."""
        for nome, widget in self._tabelas_com_larguras().items():
            cabecalho = self._cabecalho_de(widget)
            cabecalho.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            cabecalho.customContextMenuRequested.connect(
                lambda pos, n=nome, w=widget: self._menu_titulos(n, w, pos))
            cabecalho.setToolTip(cabecalho.toolTip() + " Botão direito: mostrar/ocultar colunas.")

    def _colunas_ocultas_de(self, nome: str) -> set[str]:
        if nome == "pecas":
            return set(self.prefs.get("colunas_ocultas", lmi.OCULTAS_PADRAO))
        return set((self.prefs.get("colunas_ocultas_tabelas") or {}).get(nome, []))

    def _menu_titulos(self, nome: str, widget, posicao) -> None:
        cabecalho = self._cabecalho_de(widget)
        menu = QMenu(self)
        menu.addSection("Colunas à vista")
        ocultas = self._colunas_ocultas_de(nome)
        acoes = {}
        for c in range(cabecalho.count()):
            chave = lmi.COLUNAS[c] if nome == "pecas" else self._chave_coluna(widget, c)
            if nome == "pecas" and chave == "ID":
                continue
            titulo = self._titulo(chave) if nome == "pecas" else chave
            acao = menu.addAction(titulo)
            acao.setCheckable(True)
            acao.setChecked(chave not in ocultas)
            acoes[acao] = chave
        menu.addSeparator()
        todas = menu.addAction(icone_simbolo("☰"), "Mostrar todas")
        larguras = menu.addAction(icone("atualizar"), "Repor as larguras desta tabela")
        ordem = None
        if nome in self.TABELAS_COM_ORDEM:
            ordem = menu.addAction(icone("atualizar"), "Repor a ordem das colunas")
        escolha = menu.exec(cabecalho.mapToGlobal(posicao))
        if escolha is None:
            return
        if ordem is not None and escolha == ordem:
            (self.prefs.get("ordem_colunas_tabelas") or {}).pop(nome, None)
            self._aplicar_ordem_colunas(nome, widget)
        elif escolha == larguras:
            (self.prefs.get("larguras") or {}).pop(nome, None)
            if isinstance(widget, QTreeWidget):
                for c in range(widget.columnCount()):
                    widget.resizeColumnToContents(c)
            else:
                widget.resizeColumnsToContents()
        elif escolha == todas:
            ocultas = set()
        elif escolha in acoes:
            chave = acoes[escolha]
            ocultas = (ocultas - {chave}) if escolha.isChecked() else (ocultas | {chave})
            if len(ocultas) >= cabecalho.count() - 1:
                self.status_label.setText("Tem de ficar pelo menos uma coluna à vista.")
                return
        if nome == "pecas":
            self.prefs["colunas_ocultas"] = sorted(ocultas)
            self._aplicar_colunas_ocultas()
        else:
            self.prefs.setdefault("colunas_ocultas_tabelas", {})[nome] = sorted(ocultas)
            self._aplicar_larguras(nome)
        self._timer_larguras.start()
        self.status_label.setText("Colunas desta tabela memorizadas para si (botão direito no título "
                                  "para voltar a mostrar).")

    def _aplicar_larguras(self, nome: str) -> None:
        """Põe as larguras guardadas por cima das automáticas e esconde as colunas ocultas."""
        guardadas = (self.prefs.get("larguras") or {}).get(nome) or {}
        widget = self._tabelas_com_larguras().get(nome)
        if widget is not None and nome != "pecas":
            ocultas = self._colunas_ocultas_de(nome)
            cabecalho = self._cabecalho_de(widget)
            for c in range(cabecalho.count()):
                escondida = self._chave_coluna(widget, c) in ocultas
                if isinstance(widget, QTreeWidget):
                    widget.setColumnHidden(c, escondida)
                else:
                    widget.setColumnHidden(c, escondida)
        if widget is not None:
            self._aplicar_ordem_colunas(nome, widget)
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

    def _ligar_menus_copiar(self) -> None:
        for tabela in (self.tabela_revisor, self.tabela_resumo_orlas, self.tabela_artigos,
                       self.tabela_lacagens, self.tabela_cam, self.tabela_orlas):
            tabela.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            tabela.customContextMenuRequested.connect(
                lambda pos, t=tabela: self._menu_so_copiar(t, pos))
            tabela.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tabela_lacagens.addAction(self._acao_copiar(self.tabela_lacagens))

    def _menu_so_copiar(self, tabela: QTableWidget, posicao) -> None:
        menu = QMenu(self)
        copiar = menu.addAction(icone_simbolo("⧉"), "Copiar\tCtrl+C")
        com_titulos = menu.addAction(icone_simbolo("☰"), "Copiar as linhas (com títulos)")
        ir = None
        item = tabela.itemAt(posicao)
        if tabela in (self.tabela_revisor, self.tabela_artigos, self.tabela_lacagens) and item:
            ir = menu.addAction(icone_simbolo("➜"), "Ir à peça nas Peças")
        escolha = menu.exec(tabela.viewport().mapToGlobal(posicao))
        if escolha == copiar:
            copiar_selecao(tabela)
        elif escolha == com_titulos:
            linhas = sorted({i.row() for i in tabela.selectedIndexes()} or {tabela.currentRow()})
            colunas = [c for c in range(tabela.columnCount()) if not tabela.isColumnHidden(c)]
            texto = ["\t".join(tabela.horizontalHeaderItem(c).text() for c in colunas)]
            texto += ["\t".join(tabela.item(r, c).text() if tabela.item(r, c) else ""
                                for c in colunas) for r in linhas if r >= 0]
            QGuiApplication.clipboard().setText("\r\n".join(texto))
        elif ir is not None and escolha == ir:
            if tabela is self.tabela_revisor:
                self._ir_aviso_revisor(item.row(), 0)
            elif tabela is self.tabela_artigos:
                self._ir_peca_do_artigo(item.row(), 0)
            else:
                ident = tabela.item(item.row(), 0).text()
                if ident.isdigit():
                    self._ir_para_id(int(ident), "Descricao")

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
        self._catalogo_woodstore = catalogo
        # As placas do Woodstore já aqui: o código FM… dá o preço do PHC às placas que não
        # estão nas Matérias-Primas (o Paulo, 19-12-2026).
        placas_ws = {}
        for nome in nomes:
            placa = lmi.placa_do_woodstore(nome, catalogo)
            if placa:
                placas_ws[nome] = placa
        try:
            from app.db.session import SessionLocal  # noqa: PLC0415
            from app.services.lista_material_custo_service import precos_das_placas  # noqa: PLC0415

            self._phc_placas: dict[str, dict] = {}
            with SessionLocal() as session:
                self._precos_placas = precos_das_placas(session, nomes, placas_ws,
                                                        self._phc_placas)
        except Exception:  # noqa: BLE001 - o preço é só referência
            self._precos_placas = {}
        try:
            from app.db.session import SessionLocal  # noqa: PLC0415

            refs = [g.get("ref_phc", "") for g in self.lista.get("ferragens_imos", [])]
            refs += [g.get("ref_phc", "") for g in self.lista.get("ferragens_extra", [])]
            refs += [m.get("ref_phc", "") for m in self.lista.get("ferragens_marcas", {}).values()]
            refs += [r for lista_refs in self._refs_orla.values() for r in lista_refs]
            refs += [e.get("ref", "") for e in self.lista.get("orlas_encomenda", {}).values()]
            refs += [m.get("ref", "") for m in self.lista.get("orlas_manuais", [])]
            refs += list((self.prefs.get("refs_orla_escolhidas") or {}).values())
            refs = sorted({str(r).strip() for r in refs if str(r or "").strip()})
            with SessionLocal() as session:
                self._mp_materiais, self._mp_refs = lmi.materias_primas_info(session, nomes, refs)
                self._phc = lmi.artigos_phc(session, refs)
                self._phc.update(getattr(self, "_phc_placas", {}) or {})
        except Exception:
            self._mp_materiais, self._mp_refs = {}, {}
        self._placas = {}
        for nome in nomes:
            placa = placas_ws.get(nome)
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
            self._avisos_maquinas = base_imos.avisos_maquinas_cam(dados, self.pasta_imorder)
            linhas = base_imos.montar_lista(dados)
        except Exception as erro:  # SQL do iMos, rede
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, "Lista Material Integrada",
                                f"Não foi possível ler a obra na base do iMos.\n\n{erro}")
            return None
        QApplication.restoreOverrideCursor()
        # Os desenhos podem ter mudado com a gravação do iMos.
        self._imagens = self._contornos = None
        self.painel_desenho.esquecer()
        gravacao = dados.ultima_gravacao.strftime("%Y-%m-%d %H:%M") if dados.ultima_gravacao else ""
        try:
            mapa = {str(i): l.valor("Artigo") for l in linhas for i in getattr(l, "ids_peca", [])}
            purch, spp = lmi.ler_ferragens_imos(self.cfg_imos, self.obra)
            try:
                topo = lmi.ler_artigo_de_topo(self.cfg_imos, self.obra)
            except Exception:  # sem o artigo de topo os perfis ficam sem artigo
                topo = {}
            # Quantidade dos artigos (e dos artigos dentro de artigos): como nas peças.
            fatores = lmi.fatores_de_quantidade(dados)
            self._ferragens_lidas = lmi.agrupar_ferragens(purch, spp, mapa, topo, fatores)
            n_ferragens_zero = lmi.ferragens_bom_zero(purch, spp, fatores)
        except Exception:  # sem ferragens: o resto da lista abre na mesma
            self._ferragens_lidas = None
            n_ferragens_zero = 0
        linhas_imos = self._filtrar_bom_zero(lmi.linhas_do_imos(linhas), n_ferragens_zero)
        entram = {linha["chave"] for linha in linhas_imos}
        sutados = [a for a in lmi.avisos_sutado(linhas, dados) if a["chave"] in entram]
        try:
            existem = base_imos.definicoes_existentes(
                self.cfg_imos, [a["sugestao"] for a in sutados])
        except Exception:  # sem esta consulta avisa-se na mesma, sem sugestão
            existem = set()
        for a in sutados:
            if a["sugestao"] not in existem:
                a["sugestao"] = ""
        self._parou_para_cad = not self._confirmar_sutados(sutados)
        if self._parou_para_cad:
            self._ferragens_lidas = None  # nada desta leitura entra na lista
            self.status_label.setText(
                "A lista não foi lida do iMos: altere no CAD, grave, gere o CAM outra vez e "
                "faça «Atualizar do iMos».")
            return None
        return linhas_imos, gravacao, lmi.avisos_cam(linhas, dados.formas)

    def _confirmar_sutados(self, sutados: list[dict]) -> bool:
        """Orla numa aresta cortada em ângulo (o Paulo, 24-12-2026): pergunta pelas peças ainda
        por decidir e guarda as ignoradas na lista. False = vai alterar no CAD."""
        self._sutados = sutados
        self._sutados_ignorados = []
        por_decidir = [] if self.so_ver else lmi.sutados_por_decidir(self.lista, sutados)
        if not por_decidir:
            return True
        ignorar = self._perguntar_sutados(por_decidir)
        if ignorar is None:
            return False
        if self.lista is None:
            self._sutados_ignorados = ignorar   # entram quando a lista for criada
        elif ignorar:
            lmi.ignorar_sutados(self.lista, ignorar)
            try:  # como no BOM 0: a lista aberta é a gravada; a resposta grava-se já
                lmi.gravar_lista(self.caminho, self.lista)
            except OSError:
                pass
        return True

    def _perguntar_sutados(self, avisos: list[dict]) -> list[dict] | None:
        """As peças a ignorar, ou None se o utilizador vai alterar no CAD."""
        janela = SutadosDialog(avisos, self)
        seguir = janela.exec() == QDialog.DialogCode.Accepted
        ignorar = janela.escolhidas() if seguir else None
        pecas = avisos if ignorar is None else ignorar
        diario_bordo.registar_acao(
            "Lista Material Integrada: orla em corte em ângulo",
            f"{self.obra}: {'ignorar' if seguir else 'vai alterar no CAD'} — "
            + (", ".join(f"{a['ncno'] or a['descricao']} ({a['definicao']})" for a in pecas)
               or "nenhuma peça"))
        if not seguir:
            QMessageBox.information(
                self, "Alterar no CAD",
                "A lista não foi gerada nem atualizada.\n\nDepois de mudar a definição de peça "
                "no CAD, grave o desenho e gere o CAM outra vez. Só depois volte a ler o iMos.")
        return ignorar

    def _filtrar_bom_zero(self, linhas_imos: list[dict], n_ferragens: int) -> list[dict]:
        """Artigos com «Quantity in BOM» = 0 no iMos (o Paulo, 19-12-2026, como a macro do
        Excel): pergunta se as peças com Qt 0 entram na lista. Por defeito, não entram. A
        resposta fica na lista e só se volta a perguntar se os artigos com BOM 0 mudarem."""
        zeros = lmi.artigos_qt_zero(linhas_imos)
        if not zeros:
            self._bom_zero = None
            if self.lista is not None:
                self.lista.pop("bom_zero", None)
            return linhas_imos
        artigos = list(zeros)
        importar = lmi.decisao_bom_zero_guardada(self.lista, artigos)
        perguntou = importar is None and not self.so_ver
        if importar is None:
            importar = self._perguntar_bom_zero(zeros, n_ferragens) if perguntou else False
        self._bom_zero = {"artigos": sorted(artigos), "importar": importar}
        if self.lista is not None and not self.so_ver:
            self.lista["bom_zero"] = dict(self._bom_zero)
            if perguntou:
                # A lista aberta é a que está gravada (ao abrir, ou depois do Gravar do
                # «Atualizar do iMos»): grava-se já a resposta, para não se perguntar outra vez.
                try:
                    lmi.gravar_lista(self.caminho, self.lista)
                except OSError:
                    pass
        return linhas_imos if importar else lmi.sem_qt_zero(linhas_imos)

    def _perguntar_bom_zero(self, zeros: dict[str, int], n_ferragens: int) -> bool:
        total = sum(zeros.values())
        mostrar = list(zeros.items())[:15]
        texto = "\n".join(f"• {artigo}: {n} peça(s)" for artigo, n in mostrar)
        if len(zeros) > len(mostrar):
            texto += f"\n• … e mais {len(zeros) - len(mostrar)} artigo(s)"
        caixa = QMessageBox(self)
        caixa.setIcon(QMessageBox.Icon.Question)
        caixa.setWindowTitle("Artigos com quantidade 0 no iMos")
        caixa.setText(
            f"Há {total} peça(s) com Qt 0 porque no iMos IX o campo «Quantity in BOM» "
            f"destes artigos está a 0:\n\n{texto}\n\n"
            + (f"As ferragens desses artigos ({n_ferragens} linha(s) do iMos) também têm "
               "qt 0 e não entram na lista.\n\n" if n_ferragens else "")
            + "Normalmente não faz sentido pôr na lista linhas com Qt 0. Quer importar estas "
              "peças?")
        nao = caixa.addButton("Não importar", QMessageBox.ButtonRole.NoRole)
        nao.setToolTip("As peças com Qt 0 ficam de fora da lista (recomendado). Se corrigir a "
                       "quantidade no iMos, entram no próximo «Atualizar do iMos».")
        sim = caixa.addButton("Importar com Qt 0", QMessageBox.ButtonRole.YesRole)
        sim.setToolTip("As peças entram na lista com Qt 0 (o Revisor avisa). As ferragens "
                       "desses artigos continuam de fora.")
        caixa.setDefaultButton(nao)
        caixa.setEscapeButton(nao)
        caixa.exec()
        importar = caixa.clickedButton() is sim
        diario_bordo.registar_acao(
            "Lista Material Integrada: artigos com BOM 0",
            f"{self.obra}: {', '.join(zeros)} — {'importar' if importar else 'não importar'}")
        return importar

    def _juntar_leitura(self, linhas_imos, gravacao, avisos, *, perguntar: bool) -> None:
        assert self.lista is not None
        resultado = lmi.fundir(self.lista, linhas_imos, gravacao)
        self.lista["avisos_cam"] = avisos
        self.lista["avisos_maquinas"] = list(self._avisos_maquinas)
        self.lista["avisos_sutado"] = self._sutados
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
        if not lmi.ids_bloqueados(self.lista):
            lmi.arrumar_novas(self.lista, self.ordem)
            lmi.renumerar_ids(self.lista)
        lmi.limpar_formulas(self.lista)
        try:
            lmi.gravar_lista(self.caminho, self.lista, copia_anterior=True)
        except OSError as erro:
            self.alterada = True
            QMessageBox.warning(self, "Atualizar do iMos",
                                f"Não foi possível gravar a lista:\n{erro}")
            self.status_label.setText(
                "A lista foi atualizada do iMos no ecrã, mas NÃO ficou gravada.")
            return
        self._marcar_gravada()
        self.alterada = False
        self.status_label.setText(
            f"Lista atualizada do iMos e gravada: {len(resultado.atualizadas)} célula(s), "
            f"{len(resultado.novas)} linha(s) nova(s), {len(resultado.saidas)} saída(s), "
            f"{len(resultado.conflitos)} conflito(s). A versão anterior ficou em _ARQUIVO."
            + (f" {resultado.ignoradas} peça(s) do iMos eliminada(s) na lista ficaram de fora."
               if resultado.ignoradas else "")
        )

    def _atualizar_do_imos(self) -> None:
        # O Paulo, 01-12-2026: houve quem carregasse a pensar que só refrescava o ecrã.
        resposta = QMessageBox.question(
            self, "Atualizar do iMos",
            "Quer mesmo ler outra vez a obra na base do iMos?\n\n"
            "Isto NÃO é refrescar o ecrã: as peças, medidas e ferragens que mudaram no iMos "
            "entram na lista (o que editou fica, e os conflitos são-lhe mostrados). A versão "
            "atual fica guardada em _ARQUIVO.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resposta != QMessageBox.StandardButton.Yes:
            self.status_label.setText("Atualizar do iMos cancelado: a lista ficou como estava.")
            return
        if self.alterada:
            self._gravar()
        leitura = self._ler_imos()
        if leitura is None:
            return
        self._juntar_leitura(*leitura, perguntar=True)
        self._guardar_ferragens_lidas()
        # Materiais novos que o iMos trouxe: placa do Woodstore, imagem e preço (antes ficavam
        # «não existe no Woodstore» até se fechar e abrir a lista — 1885, 05-12-2026).
        self._carregar_materiais()
        self._encher_tudo()
        self._avisar_maquinas()
        self._depois_de_importar()

    def _avisar_maquinas(self) -> None:
        """Ao ler o iMos: o CAM tem de estar gerado nas máquinas obrigatórias (o Paulo, 05-12)."""
        avisos = (self.lista or {}).get("avisos_maquinas") or []
        if avisos:
            QMessageBox.warning(
                self, "CAM das máquinas",
                "Atenção: as peças só se fazem na fábrica com o CAM gerado nas máquinas "
                "E-510, ABD, CNC (encosta trás), V310 e H600.\n\n• " + "\n• ".join(avisos)
                + "\n\nGere o CAM no iMos e depois «Atualizar do iMos». Fica também no Revisor.")

    # ---- ferramentas (macros do Excel) -----------------------------------------------

    def _depois_de_importar(self, reaplicar: bool = True) -> None:
        """Como a macro do Excel depois de importar: oferece o Corretor de rasgos e o Agrupar
        duplicados do gaveteiro (cada um desliga-se nas Preferências). Na 1.ª importação
        oferecem-se logo; nas atualizações, as já usadas repetem-se sozinhas com as escolhas
        de antes (o Paulo, 05-12-2026) e só se oferecem as que ainda não foram usadas."""
        if self.lista is None or self.so_ver:
            return
        usadas = lmi.ferramentas_usadas(self.lista)
        if reaplicar and usadas:
            foto = self._foto()
            feito = lmi.reaplicar_ferramentas(self.lista, self.prefs)
            if feito:
                self._desfazer.append(foto)
                del self._desfazer[:-MAX_DESFAZER]
                self._refazer.clear()
                self._depois_de_mudar()
                self.status_label.setText("Repetido depois de ler o iMos: " + "; ".join(feito)
                                          + ". Ctrl+Z desfaz.")
        if "rasgos" not in usadas and self.prefs.get("rasgos_ligado", True) \
                and lmi.rasgos_a_corrigir(self.lista, self.prefs):
            self._corrigir_rasgos()
        if "agrupar" not in usadas and self.prefs.get("agrupar_quando", "perguntar") == "perguntar":
            estat = lmi.estatisticas_duplicados(self.lista, self.prefs.get("agrupar_descricoes"))
            if any(d for _t, d in estat.values()):
                self._agrupar_gaveteiro()

    def _corrigir_rasgos(self) -> None:
        if self.lista is None:
            return
        itens = lmi.rasgos_a_corrigir(self.lista, self.prefs)
        if not itens:
            QMessageBox.information(self, "Corretor de rasgos de gaveta",
                                    "Não há rasgos a corrigir: as notas «Rasgo …mm» das peças da "
                                    "gaveta batem com o fundo (Esp + folga).")
            return
        if self.so_ver:
            self.status_label.setText(f"Há {len(itens)} rasgo(s) a corrigir (só quem edita pode).")
            return
        self._guardar_desfazer()
        janela = RasgosDialog(itens, lambda r: lmi.aplicar_rasgo(self.lista, r), self)
        janela.exec()
        if janela.aplicadas or janela.ignoradas:
            lmi.registar_ferramenta(self.lista, "rasgos", ignoradas=janela.ignoradas_ids)
            self._marcar_alterada()
        if janela.aplicadas:
            self._depois_de_mudar()
        self.status_label.setText(f"Corretor de rasgos: {janela.aplicadas} corrigido(s), "
                                  f"{janela.ignoradas} ignorado(s). Ctrl+Z desfaz.")

    def _agrupar_gaveteiro(self) -> None:
        if self.lista is None or self.so_ver:
            return
        descricoes = self.prefs.get("agrupar_descricoes") or lmi.PREFERENCIAS_PADRAO["agrupar_descricoes"]
        estat = lmi.estatisticas_duplicados(self.lista, descricoes)
        janela = AgruparGaveteiroDialog(estat, self)
        if janela.exec() != QDialog.DialogCode.Accepted or not janela.selecionadas():
            return
        self._guardar_desfazer()
        lmi.registar_ferramenta(self.lista, "agrupar", descricoes=janela.selecionadas())
        self._marcar_alterada()
        feitas = lmi.agrupar_duplicados(self.lista, janela.selecionadas())
        if feitas and not lmi.ids_bloqueados(self.lista):
            lmi.renumerar_ids(self.lista)
        self._depois_de_mudar()
        self.status_label.setText(f"Agrupar duplicados: {len(feitas)} linha(s) juntas noutras "
                                  "(saíram da lista). Ctrl+Z desfaz.")

    def _modo_so_ver(self) -> None:
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for w in (self.atualizar_btn, self.gravar_btn, self.combo_base, self.combo_encosto,
                  self.spin_desvio, self.check_rodar, self.sugerir_btn, self.ordenar_btn,
                  self.cutrite_btn, *self.fase_botoes.values()):
            w.setEnabled(False)
        self.status_label.setText(
            "Aberta só para ver: "
            + getattr(self, "_motivo_so_ver", "outra pessoa está a editar esta lista.")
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
        self._encher_palete()

    def _encher_cabecalho(self) -> None:
        l = self.lista or {}
        n = len([x for x in l.get("linhas", []) if not x.get("apagada")])
        self.cabecalho.setText(
            f"<b>{self.obra}</b> · {n} linhas · gravação do iMos: "
            f"{l.get('gravacao_imos') or '?'} · importada: {l.get('importada_em', '?')} · "
            f"gravada: {l.get('gravada_em', '—')} por {l.get('gravada_por', '—')}"
            + (" · <span style='color:#C0392B'><b>SÓ PARA VER</b></span>" if self.so_ver else "")
            + (f"<br><span style='color:#B9770E'><b>🔒 Enviada para o Cut-Rite</b> em "
               f"{lmi.ids_bloqueados(l)['quando']} por {lmi.ids_bloqueados(l)['quem']}: a ordem "
               "dos IDs está presa (linhas novas vão para o fim; as apagadas não renumeram).</span>"
               if lmi.ids_bloqueados(l) else "")
            + "<br><span style='color:#7F8C8D'>A Lista Material Excel da obra não é "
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
        linhas = list(self.lista["linhas"])
        cores = self.lista.get("cores", {})
        posicao = (self.tabela.currentRow(), self.tabela.currentColumn())
        rolagem = self.tabela.verticalScrollBar().value()
        self.tabela.setRowCount(len(linhas))
        riscado = QFont()
        riscado.setStrikeOut(True)
        ids_com_aviso = {chave[0] for chave in avisos}
        self._estado_por_linha = {}
        for r, linha in enumerate(linhas):
            editadas = set(lmi.linhas_editadas(linha))
            saiu = linha.get("apagada") or linha.get("estado") == lmi.ESTADO_SAIU
            # As cores da legenda que a linha tem (para filtrar clicando na legenda).
            self._estado_por_linha[r] = {e for e, tem in (
                ("editada", bool(editadas)), ("do_imos", bool(linha.get("do_imos"))),
                ("nova", linha.get("estado") == lmi.ESTADO_NOVA), ("saiu", bool(saiu)),
                ("aviso", linha["id"] in ids_com_aviso and not saiu)) if tem}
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
                if coluna in lmi.COLUNAS_NUMERO:
                    formula = lmi.formula_de(self.lista, linha["id"], coluna)
                    if formula:
                        item.setData(PAPEL_FORMULA, formula["f"])
                        item.setToolTip(
                            f"Conta: ={formula['f']}"
                            + (f"\n{formula['nota']}" if formula.get("nota") else "")
                            + "\n(O «f» é só do ecrã: as listas e o Cut-Rite levam o valor.)")
                if coluna == "Artigo" and not saiu and \
                        len(item.text().strip()) > lmi.MAX_ARTIGO_CUTRITE:
                    item.setForeground(QBrush(COR_AVISO))
                    item.setToolTip(f"Artigo com {len(item.text().strip())} caracteres: o Cut-Rite "
                                    f"aceita {lmi.MAX_ARTIGO_CUTRITE}. Encurte-o.")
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
        self._filtrar_pecas(self.pesquisa.text())
        if 0 <= posicao[0] < self.tabela.rowCount() and posicao[1] >= 0:
            self.tabela.setCurrentCell(*posicao)
        self.tabela.verticalScrollBar().setValue(rolagem)
        self._timer_desenho.start()  # a linha pode ser a mesma e a peça outra (ordenar)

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

    def _marcar_gravada(self) -> None:
        """A lista tal como está gravada: ao gravar outra vez, o Histórico diz o que mudou."""
        if self.lista is not None:
            self._gravada = json.dumps(self.lista, default=str)

    def _encher_historico(self) -> None:
        if self.lista is None:
            return
        quem = lmi.autores(self.lista)
        topo = [f"Criada por {quem['criada_por'] or '?'} em {quem['criada_em'] or '?'}."]
        if quem["gravada_por"]:
            topo.append(f"Última gravação: {quem['gravada_por']} em {quem['gravada_em']}.")
        if quem["todos"]:
            topo.append("Mexeram nesta lista: " + ", ".join(quem["todos"]) + ".")
        self.historico.setPlainText("\n".join(topo + [""] + [
            f"{h['quando']} · {h['quem']} · {h['o_que']}"
            for h in reversed(self.lista.get("historico", []))
        ]))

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
        original = item.text().strip()
        texto = original
        mudou_formula = False
        if coluna in lmi.COLUNAS_NUMERO:
            texto = lmi.avaliar(texto)
            antes = (lmi.formula_de(self.lista, linha["id"], coluna) or {}).get("f")
            nova = original.lstrip("=").strip() if lmi.e_formula(original) else None
            mudou_formula = antes != nova
        if linha["v"].get(coluna, "") == texto and not mudou_formula:
            if item.text() != texto:
                self._a_encher = True
                item.setText(texto)
                self._a_encher = False
            return
        self._guardar_desfazer()
        linha["v"][coluna] = texto
        if coluna in lmi.COLUNAS_NUMERO:
            lmi.definir_formula(self.lista, linha["id"], coluna, original)
        if coluna == "Material" and texto and texto not in self._materiais:
            self._carregar_materiais()  # material novo escrito à mão: placa, imagem e preço
        self._depois_de_mudar({coluna})
        if coluna == "Artigo" and len(texto) > lmi.MAX_ARTIGO_CUTRITE:
            self.status_label.setText(f"Atenção: o Artigo tem {len(texto)} caracteres; o Cut-Rite "
                                      f"aceita {lmi.MAX_ARTIGO_CUTRITE}.")
        if coluna == "Descricao" and linha.get("estado") == lmi.ESTADO_MANUAL:
            self._perguntar_ordem(linha)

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

    def _saiu_do_custo(self, indice: int) -> None:
        """Ao sair do Custo da obra com preços por fixar: «Pretende fixar os preços?»
        (o Paulo, 21-12-2026). Cancelar volta ao separador."""
        antes, self._separador_antes = self._separador_antes, indice
        if self.separadores.widget(antes) is not self.pagina_custo or indice == antes:
            return
        if self.pagina_custo.deve_perguntar_fixar() and not self.pagina_custo.perguntar_fixar():
            self.separadores.setCurrentWidget(self.pagina_custo)
            return
        self.pagina_custo.saiu()

    def _custo_a_vista(self, _indice: int = -1) -> None:
        """O custo só se calcula quando o separador está à vista (lê o Cut-Rite e a base)."""
        if self.separadores.currentWidget() is self.pagina_custo:
            self.pagina_custo.mostrar()

    def _marcar_alterada(self) -> None:
        self.alterada = True
        self.status_label.setText(
            "Há alterações por gravar."
            + (" A lista já foi para o Cut-Rite: se mudou peças, volte a enviar."
               if self.lista is not None and lmi.ids_bloqueados(self.lista) else ""))

    def _ids_presos(self, o_que: str) -> bool:
        """Depois do Cut-Rite a ordem dos IDs não muda: avisa e devolve True."""
        estado = lmi.ids_bloqueados(self.lista or {})
        if not estado:
            return False
        QMessageBox.information(
            self, "Lista já enviada para o Cut-Rite",
            f"A lista foi enviada para o Cut-Rite em {estado['quando']} por {estado['quem']}.\n\n"
            f"Não é possível {o_que}: cada ID está preso à sua peça (etiqueta, peças a repetir). "
            "Linhas novas entram no fim com o ID seguinte e as apagadas não renumeram as outras.\n\n"
            "Se for mesmo preciso (plano de corte novo), use o botão direito › «Desbloquear a "
            "ordem dos IDs…».")
        return True

    def _perguntar_ordem(self, linha: dict) -> None:
        """Linha inserida fora do sítio da lista da ordem das peças: reorganizar ou manter."""
        if self.lista is None or lmi.ids_bloqueados(self.lista) or \
                not lmi.linha_fora_de_ordem(self.lista, linha["id"], self.ordem):
            return
        caixa = QMessageBox(self)
        caixa.setWindowTitle("Ordem das peças")
        caixa.setIcon(QMessageBox.Icon.Question)
        caixa.setText(f"A linha «{linha['v'].get('Descricao', '')}» (ID {linha['id']}) não está no "
                      "sítio da lista da ordem das peças (Preferências › Ordem das peças).")
        caixa.setInformativeText("Reorganizar as linhas pela ordem das preferências (os IDs passam "
                                 "a 1, 2, 3… pela nova ordem), ou manter a linha onde a inseriu?")
        reorganizar = caixa.addButton("Reorganizar pela ordem", QMessageBox.ButtonRole.AcceptRole)
        caixa.addButton("Manter aqui", QMessageBox.ButtonRole.RejectRole)
        caixa.exec()
        if caixa.clickedButton() is reorganizar:
            self._guardar_desfazer()
            lmi.ordenar_lista(self.lista, self.ordem)
            self._depois_de_mudar()
            self._ir_para_id(linha["id"], "Descricao")
            self.status_label.setText(f"Linhas reorganizadas; a linha ficou com o ID {linha['id']}. "
                                      "Ctrl+Z desfaz.")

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
            assert self.lista is not None
            lmi.definir_formula(self.lista, linha["id"], coluna, texto)
            texto = lmi.avaliar(texto)
        linha["v"][coluna] = texto
        return True

    # ---- desfazer / refazer ----------------------------------------------------

    def _foto(self) -> str:
        assert self.lista is not None
        return json.dumps({k: self.lista.get(k) for k in
                           ("linhas", "cores", "orlas_aceites", "colagens", "formulas",
                            "orlas_encomenda", "orlas_manuais", "ferragens_marcas",
                            "ferragens_extra", "ferragens_ordem", "cutrite_enviado")})

    def _guardar_desfazer(self) -> None:
        if self.lista is None:
            return
        self._desfazer.append(self._foto())
        del self._desfazer[:-MAX_DESFAZER]
        self._refazer.clear()

    def _repor_foto(self, foto: str) -> None:
        assert self.lista is not None
        dados = json.loads(foto)
        for chave, valor in dados.items():
            if valor is None:
                self.lista.pop(chave, None)
            else:
                self.lista[chave] = valor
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
        # Como no Excel: só os valores das linhas que passam os OUTROS filtros (colunas,
        # pesquisa e cores); o filtro desta coluna não conta, para se poder voltar a marcar.
        texto = self.pesquisa.text().strip().casefold()
        valores = sorted(
            {self.tabela.item(r, c).text() for r in range(self.tabela.rowCount())
             if self.tabela.item(r, c) and self._linha_passa(r, texto, sem_coluna=coluna)},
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
        self._filtrar_pecas(self.pesquisa.text())

    def _titulos_com_filtro(self) -> None:
        for c, coluna in enumerate(lmi.COLUNAS):
            texto = self._titulo(coluna) + (" ▼" if coluna in self._filtros else "")
            self.tabela.horizontalHeaderItem(c).setText(texto)

    def _limpar_filtros(self) -> None:
        self._filtros.clear()
        self._titulos_com_filtro()
        for botao in getattr(self, "botoes_cor", {}).values():
            botao.blockSignals(True)
            botao.setChecked(False)
            botao.blockSignals(False)
        getattr(self, "_filtro_cores", set()).clear()
        self.pesquisa.clear()
        self._filtrar_pecas("")
        self._filtrar("")

    # ---- ordem das peças ---------------------------------------------------------

    def _ordenar(self) -> None:
        if self.lista is None or self.so_ver:
            return
        if self._ids_presos("ordenar as peças"):
            return
        self._guardar_desfazer()
        renumerou = lmi.ordenar_lista(self.lista, self.ordem)
        self.lista.setdefault("historico", []).append({
            "quando": lmi._agora(), "quem": lmi.utilizador_atual(),
            "o_que": "Peças ordenadas pela lista de descrições"
                     + (" e IDs renumerados" if renumerou else ""),
        })
        self._depois_de_mudar()
        self._encher_historico()
        self.status_label.setText(
            "Peças ordenadas" + (" e IDs 1, 2, 3… pela nova ordem (os códigos Colar seguem as "
                                 "suas peças)." if renumerou else ".")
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
        descricoes = [l["v"].get("Descricao", "") for l in (self.lista or {}).get("linhas", [])]
        janela = PreferenciasDialog(self.prefs, self._editar_ordem, self, descricoes)
        if janela.exec() != QDialog.DialogCode.Accepted:
            return
        novas = janela.resultado()
        novas["ordem_pecas"] = self.ordem
        self.prefs = novas
        if self._gravar_prefs():
            self.status_label.setText("Preferências gravadas (só para si).")
        self._aplicar_colunas_ocultas()
        for nome in self._tabelas_com_larguras():
            self._aplicar_larguras(nome)
        self._encher_resumos()
        self._encher_revisor()

    def _exportar(self, escolhidos: list[str] | None = None) -> None:
        if self.lista is None:
            return
        # Pasta principal da obra (o Paulo, 03-12-2026), como os da Lista Material_IMOS.
        pasta = self.pasta_obra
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
                self.lista.get("quebras_artigo", []),
                colunas_ocultas=sorted(self._colunas_ocultas_de("artigos")),
                quebras_linhas=self.lista.get("quebras_linhas", [])),
            "pdf_ferragens": lambda: exportar.pdf_ferragens(
                Path(f"{base}_FERRAGENS.pdf"), lmi.ferragens_da_lista(self.lista), self.lista,
                {g["chave"]: self._imagem_ferragem(g) for g in lmi.ferragens_da_lista(self.lista)}),
            "pdf_palete": lambda: exportar.pdf_palete(
                Path(f"{base}_ETIQUETA_PALETE.pdf"), self.lista, self._imagem_palete(),
                self.copias_palete.value()),
            "pdf_ferragens_artigo": lambda: exportar.pdf_ferragens_por_artigo(
                Path(f"{base}_FERRAGENS_POR_ARTIGO.pdf"),
                lmi.ferragens_por_artigo(lmi.ferragens_da_lista(self.lista)), self.lista),
            "pdf_colagens": lambda: exportar_pdf_colagens(Path(f"{base}_COLAGENS.pdf"), self.obra,
                                                          self._conjuntos)
            if self._conjuntos else None,
            "pdf_orlas": lambda: exportar.pdf_orlas(Path(f"{base}_ORLAS.pdf"), self.lista,
                                                    self._refs_orla, margem,
                                                    self.prefs.get("refs_orla_escolhidas"),
                                                    descricoes=self._descricao_ref),
            "pdf_placas": lambda: exportar.pdf_placas(Path(f"{base}_PLACAS.pdf"), self.lista,
                                                      self._placas, desperdicio),
            "pdf_lacagens": lambda: exportar.pdf_lacagem(Path(f"{base}_LACAGEM.pdf"), self.lista)
            if lmi.pecas_para_lacar(self.lista) else None,
            "excel": lambda: exportar.excel(lmi.excel_da_lista(pasta, self.obra),
                                            self.lista, margem=margem, desperdicio=desperdicio,
                                            placas=self._placas,
                                            ferragens=lmi.ferragens_da_lista(self.lista),
                                            ocultar=self._ocultas_artigo(),
                                            quebras=self.lista.get("quebras_artigo", []),
                                            refs=self._refs_orla,
                                            lembradas=self.prefs.get("refs_orla_escolhidas")),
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
        longos = lmi.artigos_longos(self.lista)
        if longos:
            if self.so_ver or QMessageBox.question(
                self, "Enviar Cut-Rite",
                f"{len(longos)} linha(s) com o Artigo com mais de {lmi.MAX_ARTIGO_CUTRITE} "
                "caracteres (o Cut-Rite dá erro):\n• "
                + "\n• ".join(f"ID {i}: {a}" for i, a in longos[:8])
                + f"\n\nCortar já na lista para {lmi.MAX_ARTIGO_CUTRITE} caracteres e continuar?",
            ) != QMessageBox.StandardButton.Yes:
                return
            self._guardar_desfazer()
            for ident, artigo in longos:
                linha = self._linha(ident)
                if linha:
                    linha["v"]["Artigo"] = artigo.strip()[:lmi.MAX_ARTIGO_CUTRITE].rstrip()
            self._depois_de_mudar({"Artigo"})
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
        destino = lmi.excel_da_lista(self.pasta_obra, self.obra)
        try:
            exportar.excel(destino, self.lista,
                           margem=float(self.prefs.get("margem_orlas", 8)) / 100,
                           desperdicio=float(self.prefs.get("desperdicio_placas", 20)) / 100,
                           placas=self._placas, ferragens=lmi.ferragens_da_lista(self.lista),
                           refs=self._refs_orla)
        except Exception as erro:
            QMessageBox.warning(self, "Enviar Cut-Rite", f"Não foi possível gravar o Excel:\n{erro}")
            return
        self._antes_do_envio = None
        if not self.so_ver:
            # O que este envio muda, para se desfazer se o Cut-Rite falhar (envio_cutrite_falhou).
            self._antes_do_envio = (dict(self.lista.get("fases", {})).get("cutrite"),
                                    not lmi.ids_bloqueados(self.lista))
            lmi.marcar_fase(self.lista, "cutrite", "curso")
            if not lmi.ids_bloqueados(self.lista):
                lmi.bloquear_ids(self.lista)
            self._marcar_alterada()
            self._encher_fases()
            self._encher_cabecalho()
        self.status_label.setText(f"Excel gravado ({destino.name}) e enviado para o CUT-RITE…")
        # False = a Produção nem chegou a começar (outro envio a decorrer, nome do plano em falta…).
        if self._enviar_cutrite(destino) is False:
            self.envio_cutrite_falhou()
            return
        if not self.so_ver:
            self._marcar_fases_do_cutrite()

    def envio_cutrite_falhou(self) -> None:
        """O envio para o Cut-Rite não se fez (29-12-2026, obra 2150_01_01: a lista ficava dada
        como enviada e com os IDs presos). Desfaz só o que ESTE envio marcou."""
        antes, self._antes_do_envio = getattr(self, "_antes_do_envio", None), None
        if antes is None or self.lista is None:
            return
        fase_antes, prendeu_os_ids = antes
        janela_fases = getattr(self, "_janela_fases", None)
        if janela_fases is not None:      # ainda aberta: não há fases para dar por feitas
            janela_fases.reject()
        if prendeu_os_ids:
            lmi.desbloquear_ids(self.lista, "o envio para o Cut-Rite falhou")
        if fase_antes is None:
            self.lista.get("fases", {}).pop("cutrite", None)
        else:
            self.lista["fases"]["cutrite"] = fase_antes
        self.lista.setdefault("historico", []).append({
            "quando": lmi._agora(), "quem": lmi.utilizador_atual(),
            "o_que": "O envio para o Cut-Rite falhou: a lista não ficou dada como enviada"})
        self._marcar_alterada()
        self._encher_fases()
        self._encher_cabecalho()
        self._encher_historico()
        self.status_label.setText(
            "O envio para o CUT-RITE falhou: a lista não ficou dada como enviada. Corrija e envie outra vez.")

    def _marcar_fases_do_cutrite(self) -> None:
        """Depois de ir para corte: escolher as fases a dar por feitas (o Paulo, 05-12-2026)."""
        janela = self._janela_fases = FasesCutriteDialog(lmi.fases_para_marcar_no_cutrite(self.lista), self)
        try:
            aceite = janela.exec() == QDialog.DialogCode.Accepted
        finally:
            self._janela_fases = None
        if not aceite:
            return
        for codigo in janela.escolhidas():
            lmi.marcar_fase(self.lista, codigo, "feita")
        self._marcar_alterada()
        self._encher_fases()
        self._encher_historico()
        self.status_label.setText(
            f"Enviada para o CUT-RITE; {len(janela.escolhidas())} fase(s) dada(s) por feita(s).")

    def _sugestoes_notas(self, indice, texto: str) -> list[str]:
        """As notas já escritas NESTA lista (o Paulo, 20-12-2026: só desta obra, nada se grava
        nem se mistura com outras obras ou utilizadores), primeiro as do mesmo tipo de peça."""
        if self.lista is None:
            return []
        ident = indice.siblingAtColumn(0).data(Qt.ItemDataRole.UserRole)
        linha = next((l for l in self.lista.get("linhas", []) if l.get("id") == ident), None)
        descricao = (linha or {}).get("v", {}).get("Descricao", "")
        return lmi.sugestoes_notas(self.lista, texto, descricao, excluir_id=ident)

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
        copiar_linha = menu.addAction(icone_simbolo("☰"), "Copiar a(s) linha(s) inteira(s)")
        copiar_linha.setToolTip("Copia as linhas escolhidas (todas as colunas) para depois as "
                                "inserir abaixo de outra linha, ou colar no Excel.")
        copiar_cutrite = menu.addAction(icone_simbolo("⇥"), "Copiar para colar no Cut-Rite")
        copiar_cutrite.setToolTip(
            "Copia as linhas escolhidas (inteiras) com as colunas pela ordem do Cut-Rite, como no "
            "«Enviar Cut-Rite». No Cut-Rite, colar na 1.ª coluna (Descrição) da lista de peças.")
        if self.so_ver:
            escolha = menu.exec(self.tabela.viewport().mapToGlobal(posicao))
            if escolha == copiar:
                copiar_selecao(self.tabela)
            elif escolha == copiar_linha:
                self._copiar_linhas()
            elif escolha == copiar_cutrite:
                self._copiar_para_cutrite()
            return
        colar = menu.addAction(icone_simbolo("📋"), "Colar\tCtrl+V")
        n_copiadas = len(getattr(self, "_linhas_copiadas", []) or [])
        inserir_copiadas = menu.addAction(
            icone_simbolo("⤓"), f"Inserir a(s) linha(s) copiada(s) abaixo ({n_copiadas})")
        inserir_copiadas.setToolTip("Insere abaixo desta linha uma cópia das linhas copiadas com "
                                    "«Copiar a(s) linha(s) inteira(s)».")
        inserir_copiadas.setEnabled(bool(n_copiadas))
        cortar = menu.addAction(icone_simbolo("✂"), "Cortar\tCtrl+X")
        limpar = menu.addAction(icone("acao_limpar"), "Limpar conteúdo\tDelete")
        menu.addSeparator()
        sub_preencher = menu.addMenu(icone_simbolo("⇣"), "Preencher")
        p_baixo = sub_preencher.addAction(icone_simbolo("↓"), "Para baixo\tCtrl+D")
        p_cima = sub_preencher.addAction(icone_simbolo("↑"), "Para cima")
        p_direita = sub_preencher.addAction(icone_simbolo("→"), "Para a direita\tCtrl+R")
        p_esquerda = sub_preencher.addAction(icone_simbolo("←"), "Para a esquerda")
        tem_codigo = any(str((self._linha(i) or {}).get("v", {}).get("Colar", "")).strip()
                         for i in self._ids_selecionados())
        colar_linhas = menu.addAction(icone_simbolo("⧈"), "Editar a colagem…" if tem_codigo
                                      else "Colagem das peças selecionadas…")
        colar_linhas.setToolTip("Escrever ou mudar o código Colar (peças a colar umas às outras): "
                                "conjuntos, sobremedida +Comp/+Larg, orlas antes/depois e CNC.")
        descolar = menu.addAction(icone_simbolo("⧉", "#C0392B"), "Desfazer a colagem")
        descolar.setToolTip("Tirar o código Colar do conjunto destas linhas (a Qt fica).")
        descolar.setEnabled(tem_codigo)
        sub_inserir = menu.addMenu(icone("acao_adicionar"), "Inserir linha")
        i_vazia_cima = sub_inserir.addAction(icone_simbolo("⤒"), "Vazia, acima")
        i_vazia_baixo = sub_inserir.addAction(icone_simbolo("⤓"), "Vazia, abaixo")
        i_copia = sub_inserir.addAction(icone_simbolo("⧉"), "Cópia desta linha, abaixo")
        menu.addSeparator()
        menu_de_cores(menu, CORES_PREENCHIMENTO, self._pintar)
        acoes_cor: dict = {}
        menu.addSeparator()
        procurar_ws = menu.addAction(icone_simbolo("🔍"), "Procurar o material no Woodstore…")
        procurar_ws.setToolTip("Consultar as placas do Woodstore (já filtradas pelo mais "
                               "parecido) e, se quiser, trocar o Material das peças.")
        criar_placa = menu.addAction(icone_simbolo("➕"), "Consultar / criar esta placa…")
        criar_placa.setToolTip(DICA_CRIAR_PLACA)
        filtrar = menu.addAction(icone_simbolo("▼"), "Filtrar por este valor")
        tirar_filtros = menu.addAction(icone_simbolo("⊘"), "Limpar filtros")
        substituir = menu.addAction(icone_simbolo("⇄"), "Pesquisar e substituir…\tCtrl+H")
        menu.addSeparator()
        repor = menu.addAction(icone("atualizar"), "Repor o valor do iMos nas células escolhidas")
        apagar = menu.addAction(icone("orcamento_eliminar"), "Eliminar linha(s)")
        apagar.setToolTip("Tira as linhas da lista de vez e os IDs voltam a ficar seguidos "
                          "(Ctrl+Z desfaz). As do iMos não voltam na próxima «Atualizar do iMos».")
        desbloquear = None
        if lmi.ids_bloqueados(self.lista):
            desbloquear = menu.addAction(icone_simbolo("🔓"), "Desbloquear a ordem dos IDs…")
            desbloquear.setToolTip("A lista já foi para o Cut-Rite: só para um plano de corte novo.")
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
            descolar: self._desfazer_colagem, inserir_copiadas: self._inserir_copiadas,
            copiar_cutrite: self._copiar_para_cutrite,
        }
        if desbloquear is not None:
            simples[desbloquear] = self._desbloquear_ids
        if escolha in simples:
            simples[escolha]()
            return
        if escolha in acoes_cor:
            self._pintar(acoes_cor[escolha])
            return
        itens = self.tabela.selectedItems()
        if escolha in (procurar_ws, criar_placa):
            item = self.tabela.itemAt(posicao) or self.tabela.currentItem()
            linha = self._linha(item.data(Qt.ItemDataRole.UserRole)) if item else None
            if linha is not None and escolha == criar_placa:
                self._consultar_placa(linha["v"].get("Material", ""))
            elif linha is not None:
                self._escolher_placa_woodstore(linha["v"].get("Material", ""),
                                               self._ids_selecionados())
            return
        if escolha == filtrar:
            item = self.tabela.currentItem()
            if item is not None:
                self._filtros[lmi.COLUNAS[item.column()]] = {item.text()}
                self._titulos_com_filtro()
                self._filtrar_pecas(self.pesquisa.text())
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
            self._inserir_linha(origem, acima=escolha == i_vazia_cima,
                                copia=escolha == i_copia)
            return
        elif escolha == apagar:
            n = lmi.eliminar_linhas(self.lista, self._ids_selecionados())
            if lmi.ids_bloqueados(self.lista):
                self._depois_de_mudar()
                self.status_label.setText(
                    f"{n} linha(s) eliminada(s). A lista já foi para o Cut-Rite: os IDs das "
                    "outras peças não mudaram. Ctrl+Z desfaz.")
                return
            lmi.renumerar_ids(self.lista)
            self._depois_de_mudar()
            self.status_label.setText(f"{n} linha(s) eliminada(s); IDs renumerados. Ctrl+Z desfaz.")
            return
        elif escolha == aceitar and itens:
            for item in itens:
                coluna = lmi.COLUNAS[item.column()]
                linha = self._linha(item.data(Qt.ItemDataRole.UserRole))
                if linha and coluna in lmi.COLUNAS_ORLA and linha["v"].get(coluna):
                    par = [linha["v"].get("Material", ""), linha["v"][coluna]]
                    if par not in self.lista["orlas_aceites"]:
                        self.lista["orlas_aceites"].append(par)
        self._depois_de_mudar()

    def _inserir_linha(self, origem: dict | None, *, acima: bool = False,
                       copia: bool = False) -> None:
        """Linha nova (vazia ou cópia). IDs 1, 2, 3… outra vez; depois do Cut-Rite vai para o
        fim com o ID seguinte."""
        assert self.lista is not None
        bloqueada = lmi.ids_bloqueados(self.lista)
        ident = origem["id"] if origem else None
        nova = lmi.nova_linha(self.lista, depois_de=None if acima else ident,
                              antes_de=ident if acima else None,
                              copia_de=origem if copia else None)
        if not bloqueada:
            lmi.renumerar_ids(self.lista)
        self._depois_de_mudar()
        self._ir_para_id(nova["id"], "Descricao")
        if bloqueada:
            QMessageBox.information(
                self, "Lista já enviada para o Cut-Rite",
                f"A lista já foi para o Cut-Rite ({bloqueada['quando']}): a ordem dos IDs não pode "
                f"mudar. A linha nova ficou no fim, com o ID {nova['id']}.")
            return
        self.status_label.setText(f"Linha nova com o ID {nova['id']} (os IDs de baixo subiram 1). "
                                  "Ctrl+Z desfaz.")
        if copia:
            self._perguntar_ordem(nova)

    def _desbloquear_ids(self) -> None:
        if self.lista is None or self.so_ver:
            return
        if QMessageBox.question(
            self, "Desbloquear a ordem dos IDs",
            "A lista já foi enviada para o Cut-Rite e as etiquetas levam estes IDs.\n\n"
            "Desbloquear só para fazer um plano de corte NOVO (os IDs podem voltar a mudar "
            "ao inserir, apagar ou ordenar). Desbloquear?",
        ) != QMessageBox.StandardButton.Yes:
            return
        self._guardar_desfazer()
        lmi.desbloquear_ids(self.lista, "plano de corte novo")
        self._depois_de_mudar()
        self._encher_cabecalho()
        self._encher_historico()

    def _assistente_colar(self) -> None:
        """Como o menu Colar do Excel (frmColar), também para editar uma colagem já feita:
        conjuntos (a Qt fica conjuntos × peças, com o «f»), sobremedida +Comp/+Larg (20 por
        defeito), orlas antes de colar (pode limpá-las) e depois de colar, CNC."""
        if self.lista is None or self.so_ver:
            return
        ids = [i for i in self._ids_selecionados() if self._linha(i)]
        if not ids:
            return
        from app.ui.widgets.lista_material_extras import ColarDialog  # noqa: PLC0415

        codigos = {str(self._linha(i)["v"].get("Colar", "") or "").strip() for i in ids}
        codigo_antigo = next(iter(codigos)) if len(codigos) == 1 else ""
        if codigo_antigo:
            # Editar: entram todas as linhas desse conjunto, mesmo as não escolhidas.
            ids = [l["id"] for l in lmi.linhas_ativas(self.lista)
                   if str(l["v"].get("Colar", "") or "").strip() == codigo_antigo]
        linhas = [self._linha(i) for i in ids]
        janela = ColarDialog(linhas, self, codigo_antigo=codigo_antigo)
        if janela.exec() != QDialog.DialogCode.Accepted:
            return
        self._guardar_desfazer()
        try:
            texto = lmi.aplicar_colagem(
                self.lista, janela.pecas(), conjuntos=janela.conjuntos(),
                mais_comp=janela.mais_comp(), mais_larg=janela.mais_larg(),
                orlas=janela.codigo().orlas, cnc_inicio=janela.cnc_antes.isChecked(),
                cnc_fim=janela.cnc_depois.isChecked(), orla_depois=janela.orla_depois(),
                limpar_orlas=janela.limpar_orlas.isChecked(), codigo_antigo=codigo_antigo,
            )
        except ValueError as erro:
            self._desfazer.pop()
            QMessageBox.warning(self, "Colar", f"O código não está certo: {erro}.")
            return
        self._depois_de_mudar()
        self.separadores.setCurrentWidget(self.pagina_colagens)
        for i, conjunto in enumerate(self._conjuntos):
            if conjunto.codigo == texto:
                self.lista_conjuntos.setCurrentRow(i)
        self.status_label.setText(
            f"Colagem «{texto}»: {janela.conjuntos()} conjunto(s); a Qt das linhas ficou com a "
            "conta (o «f»). Ctrl+Z desfaz.")

    def _desfazer_colagem(self) -> None:
        if self.lista is None or self.so_ver:
            return
        codigos = {str((self._linha(i) or {}).get("v", {}).get("Colar", "") or "").strip()
                   for i in self._ids_selecionados()} - {""}
        if not codigos:
            conjunto = self._conjunto_atual() if self.separadores.currentWidget() is \
                self.pagina_colagens else None
            codigos = {conjunto.codigo} if conjunto else set()
        if not codigos:
            return
        self._guardar_desfazer()
        n = sum(lmi.retirar_colagem(self.lista, c) for c in codigos)
        self._depois_de_mudar()
        self.status_label.setText(f"Colagem desfeita em {n} linha(s) ({', '.join(codigos)}); a Qt "
                                  "ficou. Ctrl+Z desfaz.")

    def _copiar_linhas(self) -> None:
        """Copia as linhas inteiras (sem os títulos): ficam guardadas para «Inserir a(s)
        linha(s) copiada(s) abaixo» e vão também para a área de transferência (Excel)."""
        import copy  # noqa: PLC0415

        linhas = sorted({i.row() for i in self.tabela.selectedIndexes()
                         if not self.tabela.isRowHidden(i.row())})
        if not linhas:
            return
        texto, copiadas = [], []
        for r in linhas:
            texto.append("\t".join(
                (self.tabela.item(r, c).text() if self.tabela.item(r, c) else "")
                for c in range(len(lmi.COLUNAS))
            ))
            item = self.tabela.item(r, 0)
            linha = self._linha(item.data(Qt.ItemDataRole.UserRole)) if item else None
            if linha:
                copiadas.append(copy.deepcopy(linha))
        QGuiApplication.clipboard().setText("\r\n".join(texto))
        self._linhas_copiadas = copiadas
        self.status_label.setText(f"{len(linhas)} linha(s) copiada(s). Botão direito › «Inserir a(s) "
                                  "linha(s) copiada(s) abaixo» para as pôr noutro sítio.")

    def _copiar_para_cutrite(self) -> None:
        """Copia as linhas escolhidas, inteiras, pela ordem das colunas do Cut-Rite (a mesma do
        «Enviar Cut-Rite»), para colar à mão na lista de peças. Não muda nada na lista."""
        linhas = []
        for r in sorted({i.row() for i in self.tabela.selectedIndexes()
                         if not self.tabela.isRowHidden(i.row())}):
            item = self.tabela.item(r, 0)
            linha = self._linha(item.data(Qt.ItemDataRole.UserRole)) if item else None
            if linha:
                linhas.append(linha)
        if not linhas:
            return
        QGuiApplication.clipboard().setText(exportar.texto_para_colar_no_cutrite(self.lista, linhas))
        self.status_label.setText(
            f"{len(linhas)} linha(s) copiada(s) pela ordem do Cut-Rite. No Cut-Rite, colar na 1.ª "
            "coluna (Descrição) da lista de peças.")

    def _inserir_copiadas(self) -> None:
        """Insere abaixo da linha atual uma cópia das linhas copiadas (IDs 1, 2, 3… outra vez;
        depois do Cut-Rite vão para o fim)."""
        copiadas = getattr(self, "_linhas_copiadas", []) or []
        if self.lista is None or self.so_ver or not copiadas:
            return
        atual = self.tabela.currentItem()
        origem = self._linha(atual.data(Qt.ItemDataRole.UserRole)) if atual else None
        self._guardar_desfazer()
        bloqueada = lmi.ids_bloqueados(self.lista)
        depois = origem["id"] if origem else None
        novas = []
        for copiada in copiadas:
            nova = lmi.nova_linha(self.lista, depois_de=depois, copia_de=copiada)
            novas.append(nova)
            depois = nova["id"]
        if not bloqueada:
            lmi.renumerar_ids(self.lista)
        self._depois_de_mudar()
        self._ir_para_id(novas[0]["id"], "Descricao")
        self.status_label.setText(
            f"{len(novas)} linha(s) inserida(s) "
            + ("no fim (a lista já foi para o Cut-Rite)." if bloqueada else "abaixo (os IDs foram "
               "renumerados).") + " Ctrl+Z desfaz.")
        if not bloqueada:
            self._perguntar_ordem(novas[0])

    def _filtrar(self, texto: str) -> None:
        """A pesquisa da barra: filtra o separador que está à frente (Peças, Ferragens ou as
        tabelas dos outros separadores). Nas Peças junta os filtros das colunas e das cores."""
        pagina = self.separadores.currentWidget() if hasattr(self, "separadores") else None
        if pagina is not None and pagina is getattr(self, "pagina_ferragens", None):
            self._filtrar_ferragens(texto)
            return
        if pagina is not None and self.tabela not in pagina.findChildren(QTableWidget):
            self._filtrar_tabelas(pagina, texto)
            return
        self._filtrar_pecas(texto)

    def _pesquisa_do_separador(self) -> None:
        pagina = self.separadores.currentWidget()
        nome = self.separadores.tabText(self.separadores.currentIndex()).split(" (")[0]
        self.pesquisa.setPlaceholderText(f"Pesquisar em {nome.lower()}…")
        if pagina is not None and self.tabela in pagina.findChildren(QTableWidget):
            self.pesquisa.setPlaceholderText("Pesquisar nas peças…")
        self._filtrar(self.pesquisa.text())  # também mostra tudo se a pesquisa ficou vazia

    def _filtrar_cor(self, chave: str, ligado: bool) -> None:
        """Clicar numa cor da legenda mostra só as linhas com essa cor."""
        if ligado:
            self._filtro_cores.add(chave)
        else:
            self._filtro_cores.discard(chave)
        self._filtrar_pecas(self.pesquisa.text())

    def _linha_passa(self, r: int, texto: str, sem_coluna: str | None = None) -> bool:
        """A linha passa a pesquisa, as cores e os filtros de coluna (menos o de `sem_coluna`)."""
        def celula(c: int) -> str:
            item = self.tabela.item(r, c)
            return item.text() if item else ""

        cores = getattr(self, "_filtro_cores", set())
        estados = getattr(self, "_estado_por_linha", {})
        return (not texto or any(
            texto in celula(c).casefold() for c in range(self.tabela.columnCount())
        )) and all(celula(lmi.COLUNAS.index(c)) in valores
                   for c, valores in self._filtros.items() if c != sem_coluna) \
            and (not cores or bool(cores & estados.get(r, set())))

    def _filtrar_pecas(self, texto: str) -> None:
        texto = (texto or "").strip().casefold()
        cores = getattr(self, "_filtro_cores", set())
        escondidas = 0
        for r in range(self.tabela.rowCount()):
            mostrar = self._linha_passa(r, texto)
            self.tabela.setRowHidden(r, not mostrar)
            escondidas += 0 if mostrar else 1
        if escondidas and (texto or self._filtros or cores):
            self.status_label.setText(
                f"Filtro: {self.tabela.rowCount() - escondidas} de {self.tabela.rowCount()} "
                "linhas à vista («Limpar filtros» mostra todas)."
            )

    def _filtrar_ferragens(self, texto: str) -> None:
        """Mostra só as ferragens com o texto em qualquer coluna (ou num corte por baixo);
        os grupos sem nenhuma à vista escondem-se."""
        texto = (texto or "").strip().casefold()
        arvore = self.arvore_ferragens
        colunas = arvore.columnCount()

        def tem(item) -> bool:
            return any(texto in item.text(c).casefold() for c in range(colunas))

        vistas = total = 0
        for i in range(arvore.topLevelItemCount()):
            pai = arvore.topLevelItem(i)
            algum = False
            for k in range(pai.childCount()):
                filho = pai.child(k)
                total += 1
                cortes = [filho.child(j) for j in range(filho.childCount())]
                mostrar = not texto or tem(filho) or any(tem(c) for c in cortes)
                filho.setHidden(not mostrar)
                for corte in cortes:
                    corte.setHidden(False)
                algum = algum or mostrar
                vistas += 1 if mostrar else 0
            pai.setHidden(not algum and bool(texto))
        if texto:
            self.status_label.setText(f"Pesquisa nas ferragens: {vistas} de {total} linhas à "
                                      "vista (o X da pesquisa mostra todas).")

    def _filtrar_tabelas(self, pagina: QWidget, texto: str) -> None:
        texto = (texto or "").strip().casefold()
        for tabela in pagina.findChildren(QTableWidget):
            for r in range(tabela.rowCount()):
                mostrar = not texto or any(
                    texto in (tabela.item(r, c).text() if tabela.item(r, c) else "").casefold()
                    for c in range(tabela.columnCount()))
                tabela.setRowHidden(r, not mostrar)

    def _soma_selecao(self) -> None:
        self._estatistica(self.tabela)

    @staticmethod
    def _numero_da_celula(texto: str) -> float | None:
        """Lê «1.298,35 €», «0,07», «19.2», «2.66 ml» como número (None = não é número)."""
        limpo = re.sub(r"[€%\s]|ml$|UN$|kg$|mm$", "", str(texto or "").strip(), flags=re.I)
        if not limpo or not re.fullmatch(r"-?[\d.,]+", limpo):
            return None
        if "," in limpo:
            limpo = limpo.replace(".", "").replace(",", ".")
        try:
            return float(limpo)
        except ValueError:
            return None

    def _ligar_estatisticas(self) -> None:
        for widget in self._tabelas_com_larguras().values():
            if widget is self.tabela:
                continue  # as Peças já estão ligadas (_soma_selecao)
            widget.itemSelectionChanged.connect(lambda w=widget: self._estatistica(w))
        self.separadores.currentChanged.connect(lambda _i: self.barra_selecao.setText(""))
        # A pesquisa da barra procura no separador que está à frente.
        self.separadores.currentChanged.connect(lambda _i: self._pesquisa_do_separador())

    def _estatistica(self, widget) -> None:
        """Seleção · Soma · Média · Contagem das células escolhidas, como o Excel, em
        «etiquetas» bonitas no canto de baixo (o Paulo, 30-11)."""
        textos = []
        if widget is self.arvore_ferragens:  # escolhem-se células, como nas Peças
            textos = [str(i.data() or "") for i in widget.selectedIndexes()
                      if not widget.isColumnHidden(i.column())]
        elif isinstance(widget, QTreeWidget):
            coluna = max(widget.currentColumn(), 0)
            textos = [i.text(coluna) for i in widget.selectedItems()]
        else:
            for indice in widget.selectedIndexes():
                if widget.isColumnHidden(indice.column()) or widget.isRowHidden(indice.row()):
                    continue
                item = widget.item(indice.row(), indice.column())
                textos.append(item.text() if item else "")
        if len(textos) < 2:
            self.barra_selecao.setText("")
            self.barra_selecao.setStyleSheet("")
            return
        numeros = [n for n in (self._numero_da_celula(t) for t in textos) if n is not None]
        preenchidas = sum(1 for t in textos if str(t).strip())

        def pilula(nome: str, valor: str, cor: str = "#3E2723") -> str:
            return (f"<span style='color:#8D6E63'>{nome}</span>&nbsp;"
                    f"<b style='color:{cor}; font-size:11pt'>{valor}</b>")

        partes = [pilula("Seleção", f"{len(textos)} células")]
        if numeros:
            casas = 0 if all(float(n).is_integer() for n in numeros) else 1
            partes.append(pilula("Soma", self._num(sum(numeros), casas or 1), "#1F5FBF"))
            partes.append(pilula("Média", self._num(sum(numeros) / len(numeros), 1)))
            partes.append(pilula("Mín", self._num(min(numeros), casas)))
            partes.append(pilula("Máx", self._num(max(numeros), casas)))
        partes.append(pilula("Contagem", str(preenchidas)))
        separador = "&nbsp;&nbsp;<span style='color:#BCAAA4'>│</span>&nbsp;&nbsp;"
        self.barra_selecao.setText(separador.join(partes))
        self.barra_selecao.setStyleSheet(
            "QLabel{background:#FBF8F3; border:1px solid #D7CCC8; border-radius:11px; "
            "padding:3px 12px;}")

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
                g["material"], g["orla"], lmi.texto_origem_orla(g), str(g["lados"]),
                g["larg_x_esp"], self._num(g["ml"]),
                str(g["ml_final"]), ", ".join(refs) or "— sem ligação no Streamlit",
                {True: "✔ mesma cor", False: "⚠ outra cor", None: "—"}[combina],
                ", ".join(str(i) for i in g["ids"]),
            ])
        self._encher_tabela(self.tabela_resumo_orlas, linhas, {3, 5, 6})
        for r, g in enumerate(resumo):
            if g.get("origem") == lmi.ORIGEM_COLAGEM:
                for c in (1, 2):
                    item = self.tabela_resumo_orlas.item(r, c)
                    if item is not None:
                        item.setBackground(QBrush(COR_COLAGEM))
        self.tabela_resumo_orlas.setColumnWidth(9, 300)
        self._aplicar_larguras("orlas_resumo")
        self.titulo_resumo_orlas.setText(
            f"<b>Resumo por material: {len(resumo)} pares material + orla.</b> ML × Qt + "
            f"{margem:.0%} (Preferências), arredondado ao metro; ESQ/DIR no Comp, CIMA/BAIXO na "
            "Larg; fita pela espessura da peça (até 12 mm → 15, 16 → 19, 19 → 22, 22 → 25…). Só "
            "conta PVC/FOL/ABS/LASER. Peça com outra espessura: o material aparece com ela."
            + ("" if self._aprovados else " <i>(Sem ligação ao Streamlit.)</i>")
        )
        encomenda = lmi.encomenda_orlas(
            resumo, self._refs_orla, self.lista.get("orlas_encomenda", {}),
            manuais=self.lista.get("orlas_manuais", []),
            lembradas=self.prefs.get("refs_orla_escolhidas") or {},
            mostrar_removidas=self.ver_orlas_removidas.isChecked())
        self._encomenda = encomenda
        self._a_encher = True
        self.tabela_encomenda.clearContents()
        self.tabela_encomenda.setRowCount(len(encomenda))
        riscado = QFont()
        riscado.setStrikeOut(True)
        indice = {c: i for i, (c, _t) in enumerate(self.COLUNAS_ENCOMENDA)}
        for r, e in enumerate(encomenda):
            ref = str(e.get("ref") or "")
            valores = {"orla": e["orla"], "larg_x_esp": e["larg_x_esp"],
                       "ml_final": str(e["ml_final"]), "origem": lmi.texto_origem_orla(e), "ref": ref,
                       "descricao_phc": self._descricao_ref(ref), "preco": self._preco_ref(ref),
                       "stock": e["stock"], "obs": e["obs"], "materiais": ", ".join(e["materiais"])}
            for c, (campo, _t) in enumerate(self.COLUNAS_ENCOMENDA):
                item = QTableWidgetItem(str(valores[campo]))
                item.setData(Qt.ItemDataRole.UserRole, e["chave"])
                item.setToolTip(str(valores[campo]))
                if campo not in self.EDITAVEIS_ENCOMENDA or self.so_ver or e["removida"]:
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if campo in e["editadas"]:
                    item.setBackground(QBrush(COR_EDITADA))
                    item.setToolTip(f"Mudado à mão. Calculado: «{e['calculado'].get(campo, '')}». "
                                    "Botão direito › Repor volta ao calculado.")
                elif e["manual"] and c < 3:
                    item.setBackground(QBrush(COR_NOVA))
                    item.setToolTip("Linha acrescentada à mão.")
                if campo == "ref" and not ref:
                    item.setToolTip("Sem Ref PHC: duplo clique para escrever, ou botão direito › "
                                    "Escolher a Ref PHC…")
                if campo == "ref" and ref and ref == e.get("ref_sugerida") and len(e["refs"]) > 1:
                    item.setToolTip("Sugerida: foi a escolhida da última vez para esta orla.")
                if campo == "preco":
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if campo in ("ml_final", "larg_x_esp"):
                    # O que se encomenda, em destaque: negrito, maior e ao centro (o Paulo, 30-11).
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    item.setFont(self._fonte_destaque)
                if e.get("origem") == lmi.ORIGEM_COLAGEM:
                    if campo in ("orla", "origem"):
                        item.setBackground(QBrush(COR_COLAGEM))
                    if campo == "origem":
                        item.setToolTip("Orla para pôr DEPOIS de colar: a espessura final mudou "
                                        f"(colagem {', '.join(e.get('colagens', []))}), por isso a "
                                        "fita é outra e encomenda-se à parte.")
                if e["removida"]:
                    item.setForeground(QBrush(COR_SAIU))
                    item.setFont(riscado)
                self.tabela_encomenda.setItem(r, c, item)
            self.tabela_encomenda.removeCellWidget(r, indice["ref"])
            refs = list(e["refs"])
            if ref and ref not in refs:
                refs.append(ref)
            if len(refs) > 1 and not self.so_ver and not e["removida"]:
                combo = ComboSemScroll()
                combo.addItem("— escolher —", "")
                for opcao in refs:
                    descricao = self._descricao_ref(opcao)
                    combo.addItem(f"{opcao} — {descricao}" if descricao else opcao, opcao)
                combo.setCurrentIndex(max(combo.findData(ref), 0))
                combo.setToolTip("O Streamlit tem várias Ref PHC para esta orla: escolha a que se "
                                 "encomenda (fica lembrada para as próximas listas).")
                combo.currentIndexChanged.connect(
                    lambda _i, chave=e["chave"], cb=combo: self._escolher_ref_orla(chave, cb.currentData()))
                self.tabela_encomenda.setCellWidget(r, indice["ref"], combo)
        self._a_encher = False
        self.tabela_encomenda.resizeColumnsToContents()
        self.tabela_encomenda.resizeRowsToContents()
        self.tabela_encomenda.setColumnWidth(indice["ref"],
                                             max(self.tabela_encomenda.columnWidth(indice["ref"]), 240))
        self.tabela_encomenda.setColumnWidth(indice["materiais"],
                                             min(self.tabela_encomenda.columnWidth(indice["materiais"]), 420))
        self._aplicar_larguras("orlas_encomenda")
        total = sum(lmi._f(e["ml_final"]) for e in encomenda if not e["removida"])
        self.titulo_encomenda.setText(
            f"<b>Encomenda de orlas: {len(encomenda)} orlas · {total:g} ML.</b> Por orla e largura de "
            f"fita, a somar os materiais. {len(resumo) - sem_ref} de {len(resumo)} pares têm Ref PHC "
            "no Streamlit. O botão Exportar tira o PDF/Excel para encomendar."
        )
        self.separadores.setTabText(self.separadores.indexOf(self.pagina_orlas),
                                    f"Orlas ({len(encomenda)})")

    def _descricao_ref(self, ref: str) -> str:
        if not ref:
            return ""
        artigo = getattr(self, "_phc", {}).get(ref.upper())
        if artigo and artigo.get("Descricao"):
            return str(artigo["Descricao"]).strip()
        return str(self._mp_refs.get(ref, {}).get("descricao", "") or "")

    def _preco_ref(self, ref: str) -> str:
        """Preço da orla (por metro) para o custo: Matérias-Primas ou PHC. Só no ecrã."""
        if not ref:
            return ""
        mp = self._mp_refs.get(ref, {})
        if lmi._f(mp.get("preco")) > 0:
            return f"{self._num(lmi._f(mp['preco']), 3)} € (MP)"
        artigo = getattr(self, "_phc", {}).get(ref.upper()) or {}
        preco = lmi._f(artigo.get("Preco_Custo")) or lmi._f(artigo.get("Preco_Ultimo"))
        if preco > 0:
            unidade = str(artigo.get("Unidade") or "").strip()
            return f"{self._num(preco, 3)} €{'/' + unidade if unidade else ''} (PHC)"
        return ""

    def _encomenda_mudou(self, item: QTableWidgetItem) -> None:
        if self._a_encher or self.lista is None or self.so_ver:
            return
        campo = self.COLUNAS_ENCOMENDA[item.column()][0]
        if campo not in self.EDITAVEIS_ENCOMENDA:
            return
        chave = item.data(Qt.ItemDataRole.UserRole)
        self._guardar_desfazer()
        lmi.mudar_orla_encomenda(self.lista, chave, campo, item.text().strip())
        if campo == "ref":
            self._lembrar_ref_orla(chave, item.text().strip())
        self._marcar_alterada()
        from PySide6.QtCore import QTimer  # noqa: PLC0415

        QTimer.singleShot(0, self._encher_resumo_orlas)

    def _lembrar_ref_orla(self, chave: str, ref: str) -> None:
        """A Ref PHC escolhida para esta orla + fita fica nas preferências (próximas listas)."""
        if chave.startswith("manual:") or not ref:
            return
        chave = chave.removesuffix("|colagem")
        self.prefs.setdefault("refs_orla_escolhidas", {})[chave] = ref
        self._timer_larguras.start()  # grava as preferências daqui a pouco, sem perguntar

    def _escolher_ref_orla(self, chave: str, ref: str) -> None:
        if self.lista is None or self._a_encher:
            return
        self._guardar_desfazer()
        lmi.mudar_orla_encomenda(self.lista, chave, "ref", ref or "")
        self._lembrar_ref_orla(chave, ref)
        self._marcar_alterada()
        from PySide6.QtCore import QTimer  # noqa: PLC0415

        QTimer.singleShot(0, self._encher_resumo_orlas)

    def _encomenda_escolhida(self) -> list[dict]:
        linhas = sorted({i.row() for i in self.tabela_encomenda.selectedIndexes()})
        if not linhas and self.tabela_encomenda.currentRow() >= 0:
            linhas = [self.tabela_encomenda.currentRow()]
        return [self._encomenda[r] for r in linhas if r < len(getattr(self, "_encomenda", []))]

    def _menu_encomenda(self, posicao) -> None:
        if self.lista is None:
            return
        escolhidas = self._encomenda_escolhida()
        item = self.tabela_encomenda.itemAt(posicao)
        campo = self.COLUNAS_ENCOMENDA[item.column()][0] if item else ""
        menu = QMenu(self)
        acoes = {}
        livre = not self.so_ver

        def acao(icon, texto, funcao, ativa=True):
            a = menu.addAction(icon, texto)
            a.setEnabled(bool(ativa))
            acoes[a] = funcao

        acao(icone_simbolo("⧉"), "Copiar\tCtrl+C", lambda: copiar_selecao(self.tabela_encomenda))
        acao(icone_simbolo("📋"), "Colar nas células escolhidas", self._colar_encomenda, livre)
        acao(icone("acao_limpar"), "Limpar as células escolhidas",
             lambda: self._escrever_encomenda(""), livre)
        menu.addSeparator()
        acao(icone("acao_adicionar"), "Inserir linha (vazia)", lambda: self._orla_manual(None), livre)
        acao(icone_simbolo("⧈"), "Inserir cópia desta linha",
             lambda: self._orla_manual(escolhidas[0] if escolhidas else None),
             livre and bool(escolhidas))
        acao(icone_simbolo("✎"), "Escrever outra Ref PHC…", lambda: self._outra_ref_orla(escolhidas),
             livre and bool(escolhidas))
        menu.addSeparator()
        acao(icone("orcamento_eliminar"), "Remover linha(s) (fica riscada)",
             lambda: self._remover_orlas(escolhidas, True), livre and bool(escolhidas))
        acao(icone_simbolo("↶"), "Recuperar linha(s)", lambda: self._remover_orlas(escolhidas, False),
             livre and any(e["removida"] for e in escolhidas))
        acao(icone("atualizar"), "Repor o valor calculado" + (" nesta coluna" if campo else ""),
             lambda: self._repor_orlas(escolhidas, campo), livre and any(e["editadas"] for e in escolhidas))
        menu.addSeparator()
        acao(icone_simbolo("↺"), f"Desfazer\tCtrl+Z ({len(self._desfazer)})", self._desfazer_ultima,
             livre and bool(self._desfazer))
        escolha = menu.exec(self.tabela_encomenda.viewport().mapToGlobal(posicao))
        if escolha in acoes:
            acoes[escolha]()

    def _escrever_encomenda(self, valor: str) -> None:
        if self.lista is None or self.so_ver:
            return
        celulas = [(i.row(), self.COLUNAS_ENCOMENDA[i.column()][0])
                   for i in self.tabela_encomenda.selectedIndexes()]
        celulas = [(r, c) for r, c in celulas if c in self.EDITAVEIS_ENCOMENDA
                   and r < len(self._encomenda) and not self._encomenda[r]["removida"]]
        if not celulas:
            self.status_label.setText("Nada mudou: escolha células que se podem escrever.")
            return
        self._guardar_desfazer()
        for r, campo in celulas:
            lmi.mudar_orla_encomenda(self.lista, self._encomenda[r]["chave"], campo, valor)
        self._marcar_alterada()
        self._encher_resumo_orlas()

    def _colar_encomenda(self) -> None:
        texto = QGuiApplication.clipboard().text().strip().split("\n")[0].split("\t")[0].strip()
        self._escrever_encomenda(texto)

    def _orla_manual(self, copia: dict | None) -> None:
        if self.lista is None or self.so_ver:
            return
        self._guardar_desfazer()
        lmi.nova_orla_manual(self.lista, copia)
        self._marcar_alterada()
        self._encher_resumo_orlas()
        ultima = self.tabela_encomenda.rowCount() - 1
        self.tabela_encomenda.setCurrentCell(ultima, 0)
        self.tabela_encomenda.scrollToBottom()
        self.status_label.setText("Linha de orla acrescentada no fim (a verde): duplo clique para "
                                  "escrever.")

    def _outra_ref_orla(self, escolhidas: list[dict]) -> None:
        from PySide6.QtWidgets import QInputDialog  # noqa: PLC0415

        if not escolhidas or self.lista is None:
            return
        ref, ok = QInputDialog.getText(self, "Ref PHC da orla", "Ref PHC (ex.: FO00035):",
                                       text=escolhidas[0].get("ref") or "")
        if not ok:
            return
        self._guardar_desfazer()
        for e in escolhidas:
            lmi.mudar_orla_encomenda(self.lista, e["chave"], "ref", ref.strip().upper())
            self._lembrar_ref_orla(e["chave"], ref.strip().upper())
        self._marcar_alterada()
        self._carregar_refs_phc([ref.strip().upper()])
        self._encher_resumo_orlas()

    def _remover_orlas(self, escolhidas: list[dict], remover: bool) -> None:
        if self.lista is None or self.so_ver or not escolhidas:
            return
        self._guardar_desfazer()
        for e in escolhidas:
            if remover:
                lmi.mudar_orla_encomenda(self.lista, e["chave"], "removida", True)
            elif e["chave"].startswith("manual:"):
                lmi.mudar_orla_encomenda(self.lista, e["chave"], "removida", False)
            else:
                (self.lista.get("orlas_encomenda") or {}).get(e["chave"], {}).pop("removida", None)
        self._marcar_alterada()
        self._encher_resumo_orlas()

    def _repor_orlas(self, escolhidas: list[dict], campo: str) -> None:
        if self.lista is None or self.so_ver:
            return
        self._guardar_desfazer()
        for e in escolhidas:
            lmi.repor_orla_encomenda(self.lista, e["chave"],
                                     [campo] if campo in e["editadas"] else None)
        self._marcar_alterada()
        self._encher_resumo_orlas()

    def _carregar_refs_phc(self, refs) -> None:
        novas = [r for r in refs if r and r.upper() not in getattr(self, "_phc", {})]
        if not novas:
            return
        try:
            from app.db.session import SessionLocal  # noqa: PLC0415

            with SessionLocal() as session:
                self._phc.update(lmi.artigos_phc(session, novas))
        except Exception:
            pass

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

    def _escolher_placa_woodstore(self, material: str, ids: list[int] | None = None) -> None:
        """Consultar o Woodstore e trocar o material nas peças (o Paulo, 05-12-2026)."""
        if self.lista is None or not material:
            return
        if not self._catalogo_woodstore:
            QMessageBox.warning(self, "Woodstore",
                                "Sem a tabela do Woodstore: " + (self._aviso_woodstore
                                                                 or "sem ligação."))
            return
        todas = [l["id"] for l in lmi.linhas_ativas(self.lista)
                 if l["v"].get("Material", "") == material]
        escolhidas = [i for i in (ids or []) if i in todas]
        janela = EscolherPlacaWoodstoreDialog(
            material, lmi.placas_do_woodstore(self._catalogo_woodstore, material),
            lmi.termo_woodstore(material), len(todas), len(escolhidas), self.so_ver, self)
        if janela.exec() != QDialog.DialogCode.Accepted or self.so_ver:
            return
        novo = janela.escolhido()
        self._guardar_desfazer()
        n = lmi.trocar_material(self.lista, material, novo,
                                escolhidas if janela.so_escolhidas() else None)
        if not n:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self._carregar_materiais()
        finally:
            QApplication.restoreOverrideCursor()
        self._depois_de_mudar({"Material"})
        self._encher_historico()
        self.status_label.setText(f"Material trocado em {n} peça(s): {material} → {novo}. "
                                  "Ctrl+Z desfaz.")

    def _consultar_placa(self, material: str) -> None:
        """A placa nos quatro sistemas e, se faltar, criá-la (o Paulo, 24-12-2026)."""
        from app.ui.dialogs.criar_placas_dialog import CriarPlacasDialog  # noqa: PLC0415

        CriarPlacasDialog(material, parent=self).exec()

    def _texto_preco_placa(self, material: str) -> str:
        """€/m² de referência: o das Matérias-Primas pela conta do Custo da obra; senão, o
        preço gravado na Matéria-Prima com o mesmo nome."""
        preco = self._precos_placas.get(material)
        if preco:
            if str(preco[1]).startswith("PHC"):   # pelo código FM do Woodstore (19-12-2026)
                desc = self._descricao_ref(preco[2])
                return (f"{self._num(preco[0], 2)} €/m² ({preco[1]}: {preco[2]}"
                        + (f" — {desc}" if desc else "") + ")")
            return f"{self._num(preco[0], 2)} €/m² ({preco[2] or 'MP'})"
        mp = lmi._f(self._mp_materiais.get(material, {}).get("preco"))
        return f"{self._num(mp, 2)} € (MP)" if mp > 0 else "—"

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
                imagem.setData(PAPEL_TEXTURA, pixmap_textura(caminho, 480, 240))
                imagem.setToolTip(dica_imagem(caminho, g["material"]))
            else:
                imagem.setText("sem imagem")
                imagem.setToolTip("Sem imagem no iMos nem nas Matérias-Primas. Ctrl+V cola "
                                  "a imagem copiada. Botão direito › Escolher imagem… ou Ver no site do fabricante.")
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
                self._texto_preco_placa(g["material"]),
            ]
            for c, texto in enumerate(valores, start=1):
                item = QTableWidgetItem(texto)
                item.setToolTip(texto)
                item.setData(Qt.ItemDataRole.UserRole, g["material"])
                if c in (4, 5, 6, 7, 8, 9, 10, 11, 12, 14):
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

    def _acao_colar_placas(self):
        from PySide6.QtGui import QAction  # noqa: PLC0415

        acao = QAction("Colar imagem", self.tabela_placas)
        acao.setShortcut("Ctrl+V")
        acao.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        acao.triggered.connect(self._colar_na_placa)
        return acao

    def _colar_na_placa(self) -> None:
        """Ctrl+V na coluna Imagem das Placas: a textura copiada fica nesse material."""
        item = self.tabela_placas.currentItem()
        if item is None or item.column() != 0:
            self.status_label.setText("Para colar a textura, escolha a célula da coluna Imagem.")
            return
        self._colar_imagem_material(item.data(Qt.ItemDataRole.UserRole))

    def _colar_imagem_material(self, material: str) -> None:
        if self.lista is None or self.so_ver or not material:
            return
        try:
            destino = guardar_imagem_da_area_de_transferencia(self.caminho.parent / "_IMAGENS", material)
        except OSError as erro:
            QMessageBox.warning(self, "Colar imagem", f"Não foi possível gravar a imagem:\n{erro}")
            return
        if destino is None:
            self.status_label.setText("Não há imagem copiada: copie a imagem (botão direito › Copiar "
                                      "imagem, no browser) e volte a colar.")
            return
        self.lista.setdefault("imagens_material", {})[material] = f"_IMAGENS/{destino.name}"
        self._marcar_alterada()
        self._encher_placas()
        self.status_label.setText(f"Imagem colada em {material}. Botão direito › Voltar à imagem do "
                                  "iMos desfaz.")

    def _menu_placas(self, posicao) -> None:
        item = self.tabela_placas.itemAt(posicao)
        if item is None or self.lista is None:
            return
        material = item.data(Qt.ItemDataRole.UserRole)
        menu = QMenu(self)
        escolher = menu.addAction(icone_simbolo("🖼"), "Escolher imagem…")
        colar = menu.addAction(icone_simbolo("📋"), "Colar imagem (copiada da Internet…)\tCtrl+V")
        colar.setEnabled(not self.so_ver)
        site = menu.addAction(icone_simbolo("🌐"), "Ver no site do fabricante")
        repor = menu.addAction(icone("atualizar"), "Voltar à imagem do iMos / Matérias-Primas")
        copiar = menu.addAction(icone_simbolo("⧉"), "Copiar")
        menu.addSeparator()
        woodstore = menu.addAction(icone_simbolo("🔍"), "Escolher a placa no Woodstore…")
        woodstore.setToolTip("Consultar a tabela do Woodstore e trocar este material em todas "
                             "as peças da lista.")
        criar = menu.addAction(icone_simbolo("➕"), "Consultar / criar esta placa…")
        criar.setToolTip(DICA_CRIAR_PLACA)
        escolher.setEnabled(not self.so_ver)
        repor.setEnabled(not self.so_ver and material in self.lista.get("imagens_material", {}))
        escolha = menu.exec(self.tabela_placas.viewport().mapToGlobal(posicao))
        if escolha == copiar:
            copiar_selecao(self.tabela_placas)
        elif escolha == woodstore:
            self._escolher_placa_woodstore(material)
        elif escolha == criar:
            self._consultar_placa(material)
        elif escolha == colar:
            self._colar_imagem_material(material)
        elif escolha == site:
            fabricante = (self._materiais.get(material, {}).get("fabricante")
                          or self._mp_materiais.get(material, {}).get("fabricante", ""))
            link = self._mp_materiais.get(material, {}).get("link") or \
                lmi.pagina_fabricante(material, fabricante)
            from app.domain.cores_materiais import codigos_do_texto  # noqa: PLC0415

            codigos = " ".join(sorted(codigos_do_texto(material))) or material
            QGuiApplication.clipboard().setText(codigos)
            from app.ui.helpers.abrir_link import abrir_link_web  # noqa: PLC0415

            abrir_link_web(link)
            self.status_label.setText(
                f"Aberto no navegador: {link}. O código «{codigos}» ficou copiado: se a pesquisa "
                "não o mostrar logo, cole-o (Ctrl+V) no campo Procurar do site. Guarde a imagem e "
                "use «Escolher imagem…».")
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
            for tipo in lmi.tipos_lacagem(self.prefs):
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
        janela = PreVisualizacaoArtigoDialog(
            self.lista, self._ocultas_artigo(), list(self.lista.get("quebras_artigo", [])), self,
            colunas_ocultas=sorted(self._colunas_ocultas_de("artigos")),
            quebras_linhas=self.lista.get("quebras_linhas", []))
        if janela.exec() != QDialog.DialogCode.Accepted or self.so_ver:
            return
        self._guardar_desfazer()
        self.lista["quebras_artigo"] = janela.quebras()
        self.lista["quebras_linhas"] = janela.quebras_linhas()
        self._marcar_alterada()
        self._encher_por_artigo()

    def _encher_revisor(self) -> None:
        if self.lista is None:
            return
        self._revisao = lmi.rever(
            self.lista, aprovados=self._aprovados, materiais=self._materiais,
            desligadas=self.prefs.get("regras_desligadas", []), prefs=self.prefs,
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
        # A página de cada fase (as Orlas e as Ferragens são divisórias: a página é a divisória,
        # não a tabela lá dentro — era por isso que não abriam; o Paulo, 30-11).
        separador = {
            "importar": None, "verificar": self.pagina_revisor, "preparar": None,
            "colagens": self.pagina_colagens,
            "lacagens": self.tabela_lacagens.parentWidget(),
            "orlas": self.pagina_orlas, "ferragens": self.pagina_ferragens,
            "artigo": self.tabela_artigos.parentWidget(),
            "cutrite": None, "exportar": None, "custo": self.pagina_custo,
            "fechar": self.historico,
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

    def _editar_conjunto_atual(self) -> None:
        conjunto = self._conjunto_atual()
        if conjunto is None or self.so_ver:
            return
        self._ir_para_id(conjunto.base.id_linha, "Colar")
        self._assistente_colar()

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
        sugestao = self.pasta_obra / f"COLAGENS_{self.obra}.pdf"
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
        antes = json.loads(self._gravada) if getattr(self, "_gravada", None) else None
        tamanho = len(self.lista.get("historico", []))
        lmi.registar_alteracoes(self.lista, antes)
        try:
            lmi.gravar_lista(self.caminho, self.lista)
        except OSError as erro:
            del self.lista.setdefault("historico", [])[tamanho:]
            QMessageBox.warning(self, "Gravar", f"Não foi possível gravar a lista:\n{erro}")
            return
        self._marcar_gravada()
        self._encher_historico()
        self.alterada = False
        self._encher_cabecalho()
        self.status_label.setText(f"Lista gravada em {self.caminho}.")

    def _pode_fechar(self) -> bool:
        """Pergunta se grava e abre o trinco. Só pergunta uma vez (Esc e o X)."""
        if getattr(self, "_fechar_confirmado", False):
            return True
        if self.pagina_custo.deve_perguntar_fixar() and not self.pagina_custo.perguntar_fixar(ao_fechar=True):
            return False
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

    def showEvent(self, evento) -> None:  # noqa: N802
        super().showEvent(evento)
        # O ícone do Martelo na barra de tarefas do Windows: logo ao abrir e outra vez depois
        # de a lista acabar de carregar (o Paulo, 15-12-2026: aparecia o ícone genérico).
        forcar_icone_windows(self)
        QTimer.singleShot(1500, lambda: forcar_icone_windows(self))

    def closeEvent(self, evento) -> None:  # noqa: N802
        if not self._pode_fechar():
            evento.ignore()
            return
        super().closeEvent(evento)
