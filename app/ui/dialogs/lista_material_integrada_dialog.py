"""Produção › Funções › «Lista Material Integrada (ensaio)…» (F0, 2.ª parte, 28-11-2026).

A lista de peças da obra lida da base do iMos e trabalhada dentro do Martelo, sem Excel.
Nesta fase de ensaio grava num ficheiro na subpasta ``Lista_Material_Integrada`` da obra
(não mexe na Lista Material Excel nem na base de dados do Martelo). Regras e decisões:
``docs/39_lista_material_integrada_estudo.md``; lógica: ``lista_material_integrada_service``.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QAction, QBrush, QColor, QDesktopServices, QFont, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton, QSplitter, QTableWidget,
    QTableWidgetItem, QTabWidget, QTextEdit, QVBoxLayout, QWidget,
)

from app.services import lista_corte_imos_base_service as base_imos
from app.services import lista_material_integrada_service as lmi
from app.ui.helpers.tabela_copiavel import copiar_selecao
from app.ui.widgets.colagem_desenho import (
    ColagemDesenho, ContornoPeca, exportar_pdf_colagens, instrucao,
)
from app.ui.widgets.combo_sem_scroll import ComboSemScroll, SpinDuploSemScroll

COR_EDITADA = QColor("#FFF2B3")    # mudada por quem faz a lista
COR_DO_IMOS = QColor("#CDEFEA")    # atualizada sozinha na última leitura do iMos
COR_NOVA = QColor("#DFF5D8")       # linha que entrou na última leitura
COR_SAIU = QColor("#9AA0A6")       # texto das linhas que saíram ou foram apagadas
COR_AVISO = QColor("#C0392B")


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
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.obra = obra
        self.pasta_obra = Path(pasta_obra)
        self.cfg_imos = cfg_imos
        self.pasta_imorder = Path(pasta_imorder) if pasta_imorder else None
        self.caminho = lmi.ficheiro_da_lista(self.pasta_obra, obra)
        self.lista: dict | None = None
        self.so_ver = False
        self.alterada = False
        self._a_encher = False
        self._imagens: dict[str, list[Path]] | None = None
        self._contornos: dict | None = None
        self._aprovados: set[tuple[str, str]] = set()
        self._refs_orla: dict[tuple[str, str], list[str]] = {}
        self._conjuntos: list[lmi.Conjunto] = []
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
        self.pasta_btn = QPushButton("Abrir pasta")
        self.pasta_btn.setToolTip("Abrir a pasta onde a lista de ensaio é gravada.")
        self.pesquisa = QLineEdit()
        self.pesquisa.setPlaceholderText("Pesquisar nas peças…")
        self.pesquisa.setToolTip("Mostra só as linhas com este texto em qualquer coluna.")
        self.ver_apagadas = QCheckBox("Mostrar apagadas")
        self.ver_apagadas.setToolTip("Mostrar também as linhas apagadas (riscadas).")
        for w in (self.atualizar_btn, self.gravar_btn, self.pdf_btn, self.pasta_btn):
            barra.addWidget(w)
        barra.addStretch(1)
        barra.addWidget(self.pesquisa, 1)
        barra.addWidget(self.ver_apagadas)
        layout.addLayout(barra)

        self.separadores = QTabWidget()
        layout.addWidget(self.separadores, 1)
        self._montar_pecas()
        self._montar_colagens()
        self._montar_avisos()
        self.historico = QTextEdit()
        self.historico.setReadOnly(True)
        self.separadores.addTab(self.historico, "Histórico")

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.atualizar_btn.clicked.connect(self._atualizar_do_imos)
        self.gravar_btn.clicked.connect(self._gravar)
        self.pdf_btn.clicked.connect(self._pdf_colagens)
        self.pasta_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.caminho.parent)))
        )
        self.pesquisa.textChanged.connect(self._filtrar)
        self.ver_apagadas.toggled.connect(lambda _x: self._encher_pecas())

    def _montar_pecas(self) -> None:
        pagina = QWidget()
        v = QVBoxLayout(pagina)
        legenda = QLabel(
            "<span style='background:#FFF2B3'>&nbsp;editada na lista&nbsp;</span> "
            "<span style='background:#CDEFEA'>&nbsp;atualizada do iMos&nbsp;</span> "
            "<span style='background:#DFF5D8'>&nbsp;linha nova&nbsp;</span> "
            "<span style='color:#9AA0A6'><s>&nbsp;saiu do iMos / apagada&nbsp;</s></span> "
            "<span style='color:#C0392B'>&nbsp;texto vermelho = aviso (passe o rato)</span> · "
            "Nas medidas pode escrever contas: 20+20, (1000-20)/2."
        )
        v.addWidget(legenda)
        self.tabela = QTableWidget(0, len(lmi.COLUNAS))
        self.tabela.setHorizontalHeaderLabels(list(lmi.COLUNAS))
        self.tabela.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tabela.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabela.customContextMenuRequested.connect(self._menu_pecas)
        self.tabela.itemChanged.connect(self._celula_mudou)
        self.tabela.itemSelectionChanged.connect(self._soma_selecao)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setToolTip(
            "Duplo clique para editar. Botão direito: repor o valor do iMos, apagar ou "
            "recuperar linhas, inserir linha, preencher para baixo, copiar."
        )
        copiar = QAction("Copiar", self.tabela)
        copiar.setShortcut("Ctrl+C")
        copiar.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        copiar.triggered.connect(lambda: copiar_selecao(self.tabela))
        self.tabela.addAction(copiar)
        v.addWidget(self.tabela, 1)
        self.separadores.addTab(pagina, "Peças")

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
        pagina.addWidget(direita)
        pagina.setSizes([320, 1100])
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
        self.tabela_orlas = QTableWidget(0, 6)
        self.tabela_orlas.setHorizontalHeaderLabels(
            ["ID", "Descrição", "Material", "Lado", "Orla", "Origem"]
        )
        self.tabela_orlas.horizontalHeader().setSectionResizeMode(
            5, QHeaderView.ResizeMode.Stretch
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
        leitura = self._ler_imos()
        if self.lista is None:
            if leitura is None:
                return False
            linhas_imos, gravacao, avisos = leitura
            if not linhas_imos:
                QMessageBox.warning(self, "Lista Material Integrada",
                                    f"A obra «{self.obra}» não tem peças na base do iMos.")
                return False
            self.lista = lmi.nova_lista(self.obra, linhas_imos, gravacao)
            self.lista["avisos_cam"] = avisos
            if not self.so_ver:
                lmi.gravar_lista(self.caminho, self.lista)
            self.status_label.setText(
                f"1.ª importação: {len(linhas_imos)} linhas lidas do iMos e gravadas."
            )
        elif leitura is not None:
            self._juntar_leitura(*leitura, perguntar=False)
        else:
            self.status_label.setText(
                "Não foi possível ler o iMos: a lista abriu como estava gravada."
            )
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
                self._refs_orla.setdefault(par, []).append(str(linha["referencia_phc_orla"]))
        except Exception:  # sem Streamlit: os avisos usam só a cor pelo nome
            self._aprovados = set()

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
        self.lista = lmi.aplicar_escolhas(resultado, janela.escolhas())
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
        self._encher_tudo()

    def _modo_so_ver(self) -> None:
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for w in (self.atualizar_btn, self.gravar_btn, self.combo_base, self.combo_encosto,
                  self.spin_desvio, self.check_rodar, self.sugerir_btn):
            w.setEnabled(False)
        self.status_label.setText(
            "Aberta só para ver: outra pessoa está a editar esta lista."
        )

    # ---- encher --------------------------------------------------------------

    def _encher_tudo(self) -> None:
        self._encher_cabecalho()
        self._encher_pecas()
        self._encher_colagens()
        self._encher_avisos()
        self._encher_historico()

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
        self.tabela.setRowCount(len(linhas))
        riscado = QFont()
        riscado.setStrikeOut(True)
        for r, linha in enumerate(linhas):
            editadas = set(lmi.linhas_editadas(linha))
            saiu = linha.get("apagada") or linha.get("estado") == lmi.ESTADO_SAIU
            for c, coluna in enumerate(lmi.COLUNAS):
                item = QTableWidgetItem(str(linha["v"].get(coluna, "")))
                item.setData(Qt.ItemDataRole.UserRole, linha["id"])
                if coluna in lmi.SO_LEITURA or saiu or self.so_ver:
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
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
        self.tabela.resizeColumnsToContents()
        for c, coluna in enumerate(lmi.COLUNAS):
            if coluna in ("Descricao", "Material", "Artigo", "Notas"):
                self.tabela.setColumnWidth(c, min(self.tabela.columnWidth(c), 260))
        self._a_encher = False
        self._filtrar(self.pesquisa.text())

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
        self.separadores.setTabText(1, f"Colagens ({len(self._conjuntos)})")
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
            ["Linhas (ID)", "Lados", "Material", "Orla", "Origem", "Ref PHC no Streamlit"]
        )
        self.tabela_orlas.setRowCount(len(pares))
        for r, grupo in enumerate(pares.values()):
            refs = self._refs_orla.get((grupo["material"], grupo["orla"]), [])
            sugestoes = sorted({
                o for (m, o) in self._aprovados if m == grupo["material"]
            })
            valores = [
                ", ".join(str(i) for i in grupo["ids"]), str(grupo["lados"]), grupo["material"],
                grupo["orla"],
                "veio do iMos" if not grupo["editadas"] else f"{grupo['editadas']} editada(s)",
                ", ".join(refs) or (
                    "orlas aprovadas: " + ", ".join(sugestoes) if sugestoes else "—"
                ),
            ]
            for c, texto in enumerate(valores):
                item = QTableWidgetItem(texto)
                item.setToolTip(texto)
                item.setData(Qt.ItemDataRole.UserRole, grupo["primeiro"])
                self.tabela_orlas.setItem(r, c, item)
        self.tabela_orlas.resizeColumnsToContents()
        self.tabela_orlas.setColumnWidth(0, min(self.tabela_orlas.columnWidth(0), 220))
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
        if linha is None:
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
        linha["v"][coluna] = texto
        self._marcar_alterada()
        self._encher_pecas()
        if coluna in ("Colar", "Comp.", "Larg.", "Esp", "Qt."):
            self._encher_colagens()
        if coluna in lmi.COLUNAS_ORLA or coluna == "Material":
            self._encher_avisos()

    def _marcar_alterada(self) -> None:
        self.alterada = True
        self.status_label.setText("Há alterações por gravar.")

    def _ids_selecionados(self) -> list[int]:
        ids = []
        for item in self.tabela.selectedItems():
            ident = item.data(Qt.ItemDataRole.UserRole)
            if ident not in ids:
                ids.append(ident)
        return ids

    def _menu_pecas(self, posicao) -> None:
        if self.lista is None or self.so_ver:
            return
        menu = QMenu(self)
        menu.setToolTipsVisible(True)
        repor = menu.addAction("Repor o valor do iMos nas células escolhidas")
        preencher = menu.addAction("Preencher para baixo (o valor da 1.ª célula)")
        menu.addSeparator()
        inserir = menu.addAction("Inserir linha (cópia desta)")
        apagar = menu.addAction("Apagar linha(s) (fica riscada)")
        recuperar = menu.addAction("Recuperar linha(s)")
        menu.addSeparator()
        aceitar = menu.addAction("Esta orla está certa para este material")
        copiar = menu.addAction("Copiar")
        escolha = menu.exec(self.tabela.viewport().mapToGlobal(posicao))
        if escolha is None:
            return
        itens = self.tabela.selectedItems()
        if escolha == copiar:
            copiar_selecao(self.tabela)
            return
        if escolha == repor:
            for item in itens:
                linha = self._linha(item.data(Qt.ItemDataRole.UserRole))
                coluna = lmi.COLUNAS[item.column()]
                if linha and coluna in linha["base"]:
                    linha["v"][coluna] = linha["base"][coluna]
        elif escolha == preencher and itens:
            por_coluna: dict[int, list[QTableWidgetItem]] = {}
            for item in sorted(itens, key=lambda i: i.row()):
                por_coluna.setdefault(item.column(), []).append(item)
            for coluna_i, lista_itens in por_coluna.items():
                coluna = lmi.COLUNAS[coluna_i]
                if coluna in lmi.SO_LEITURA:
                    continue
                valor = lista_itens[0].text()
                for item in lista_itens[1:]:
                    linha = self._linha(item.data(Qt.ItemDataRole.UserRole))
                    if linha:
                        linha["v"][coluna] = valor
        elif escolha == inserir and itens:
            origem = self._linha(itens[0].data(Qt.ItemDataRole.UserRole))
            novo_id = max(l["id"] for l in self.lista["linhas"]) + 1
            v = dict(origem["v"]) if origem else {c: "" for c in lmi.COLUNAS}
            v["ID"], v["NCNO"] = str(novo_id), ""
            indice = self.lista["linhas"].index(origem) + 1 if origem else len(self.lista["linhas"])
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
        self._marcar_alterada()
        self._encher_tudo()

    def _filtrar(self, texto: str) -> None:
        texto = (texto or "").strip().casefold()
        for r in range(self.tabela.rowCount()):
            mostrar = not texto or any(
                texto in (self.tabela.item(r, c).text().casefold() if self.tabela.item(r, c) else "")
                for c in range(self.tabela.columnCount())
            )
            self.tabela.setRowHidden(r, not mostrar)

    def _soma_selecao(self) -> None:
        valores = []
        for item in self.tabela.selectedItems():
            try:
                valores.append(float(item.text().replace(",", ".")))
            except ValueError:
                pass
        if len(valores) > 1:
            self.status_label.setText(
                f"Seleção: {len(valores)} números · soma {sum(valores):g} · "
                f"média {sum(valores) / len(valores):.1f}"
            )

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
        if aviso is None:
            return
        self.separadores.setCurrentIndex(0)
        self.pesquisa.clear()
        coluna = lmi.COLUNAS.index(aviso["coluna"])
        for linha in range(self.tabela.rowCount()):
            item = self.tabela.item(linha, 0)
            if item and item.data(Qt.ItemDataRole.UserRole) == aviso["id"]:
                self.tabela.setCurrentCell(linha, coluna)
                self.tabela.scrollToItem(self.tabela.item(linha, coluna))
                return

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
        if not self.so_ver and self.lista is not None:
            lmi.destrancar(self.caminho)
        self._fechar_confirmado = True
        return True

    def reject(self) -> None:
        if self._pode_fechar():
            super().reject()

    def closeEvent(self, evento) -> None:  # noqa: N802
        if not self._pode_fechar():
            evento.ignore()
            return
        super().closeEvent(evento)
