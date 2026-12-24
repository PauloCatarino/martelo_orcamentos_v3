"""Produção › Funções › «Consultar e criar placas…» (o Paulo, 24-12-2026).

À esquerda procura-se a placa e vê-se em que sistemas existe; à direita propõe-se o nome de uma
nova, prepara-se o pedido para as compras (colar no Teams) e o ZIP para importar no Organizer.
Só lê as bases de dados: a única coisa que grava é o ficheiro ZIP.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QSignalBlocker, QThread, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QDialog, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton, QSplitter,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from app.core.session import app_session
from app.db.session import SessionLocal
from app.domain import placas_nomes as pn
from app.services import criar_placas_service as svc
from app.services import textura_imos_service as tex
from app.services.permission_service import (
    PERMISSAO_CRIAR_PLACAS_IMOS, permissions_for_user, pode,
)
from app.ui import tema
from app.ui.icones import decorar_botoes
from app.ui.widgets.barra_pesquisa import CampoPesquisa
from app.ui.widgets.combo_sem_scroll import ComboPesquisavel, ComboSemScroll

MAX_LINHAS = 300
DICA_PEDIDO = ("Preparar o texto com o que falta criar no PHC e no Woodstore, para copiar e "
               "colar no Teams.")
#: As leituras em curso vivem aqui: fechar a janela a meio não pode destruir a thread.
_LEITURAS: set[QThread] = set()


class _Leitura(QThread):
    lido = Signal(object)
    falhou = Signal(str)

    def run(self) -> None:  # noqa: D102 - QThread
        try:
            with SessionLocal() as session:
                self.lido.emit(svc.ler_catalogo(session))
        except Exception as erro:  # noqa: BLE001 - tem de chegar ao ecrã
            self.falhou.emit(str(erro) or erro.__class__.__name__)


class CriarPlacasDialog(QDialog):
    """Consultar uma placa nos quatro sistemas e preparar a criação de uma nova."""

    COLUNAS = ("Placa", *svc.SISTEMAS)

    def __init__(self, material: str = "", parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Consultar e criar placas")
        self.resize(1320, 780)
        self.setMinimumSize(980, 620)
        self._material = str(material or "").strip()
        self._catalogo = svc.Catalogo()
        #: A textura nova que o ZIP pode levar, e a imagem escolhida à mão: (referência, ficheiro).
        self._textura: tex.Textura | None = None
        self._imagem_escolhida: tuple[str, Path] | None = None
        self._tem_ix = tex.consola_ix() is not None
        self._visiveis: list[svc.PlacaExistente] = []
        self._igual: svc.PlacaExistente | None = None
        self._sugestao = svc.Sugestao()
        self._pode_criar = self._ler_permissao()

        divisor = QSplitter(Qt.Orientation.Horizontal)
        divisor.addWidget(self._montar_consulta())
        divisor.addWidget(self._montar_criacao())
        divisor.setStretchFactor(0, 3)
        divisor.setStretchFactor(1, 2)
        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        self.fechar_button = QPushButton("Fechar")
        self.fechar_button.setToolTip("Fechar a janela.")
        self.fechar_button.clicked.connect(self.reject)
        fundo = QHBoxLayout()
        fundo.addWidget(self.status_label, 1)
        fundo.addWidget(self.fechar_button)
        layout = QVBoxLayout(self)
        layout.addWidget(divisor, 1)
        layout.addLayout(fundo)
        decorar_botoes(self.atualizar_button, self.repor_button, self.pedido_button,
                       self.zip_button, self.fechar_button)
        for botao in self.findChildren(QPushButton):
            botao.setAutoDefault(False)   # Enter na pesquisa não pode carregar num botão
        self._sugerir()
        QTimer.singleShot(0, self.atualizar)

    # ---- montagem ------------------------------------------------------------
    @staticmethod
    def _ler_permissao() -> bool:
        with SessionLocal() as session:
            return pode(permissions_for_user(session, app_session.current_user),
                        PERMISSAO_CRIAR_PLACAS_IMOS)

    @staticmethod
    def _tabela(colunas, dica: str) -> QTableWidget:
        tabela = QTableWidget(0, len(colunas))
        tabela.setHorizontalHeaderLabels(colunas)
        tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        tabela.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        tabela.setAlternatingRowColors(True)
        tabela.verticalHeader().setVisible(False)
        tabela.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        tabela.setToolTip(dica)
        return tabela

    def _montar_consulta(self) -> QWidget:
        painel = QWidget()
        v = QVBoxLayout(painel)
        v.setContentsMargins(0, 0, 6, 0)
        topo = QHBoxLayout()
        self.pesquisa = CampoPesquisa(placeholder="Ex.: h1180 19   ou   branco%mr%16")
        self.pesquisa.pesquisa_mudou.connect(lambda _t: self._listar())
        self.atualizar_button = QPushButton("Atualizar")
        self.atualizar_button.setToolTip("Voltar a ler o PHC, o Woodstore, o iMos e as "
                                         "Matérias-Primas (demora uns 10 segundos).")
        self.atualizar_button.clicked.connect(self.atualizar)
        topo.addWidget(self.pesquisa, 1)
        topo.addWidget(self.atualizar_button)
        v.addLayout(topo)
        self.tabela = self._tabela(self.COLUNAS, (
            "Uma linha por placa, mesmo que tenha nomes diferentes em cada sistema.\n"
            "Clique numa para passar os dados dela para o lado direito."))
        self.tabela.itemSelectionChanged.connect(self._ao_escolher)
        v.addWidget(self.tabela, 3)
        self.detalhe = QLabel("Escolha uma placa para ver o nome dela em cada sistema.")
        self.detalhe.setWordWrap(True)
        self.detalhe.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        v.addWidget(self.detalhe)
        v.addWidget(QLabel("<b>A mesma cor, em placas que já existem</b>"))
        self.parecidas = self._tabela(("Placa", "Diferença", "Onde existe"), (
            "Placas com a mesma referência da que está a preparar à direita."))
        v.addWidget(self.parecidas, 1)
        return painel

    def _campo(self, dica: str, ao_mudar) -> QLineEdit:
        campo = QLineEdit()
        campo.setToolTip(dica)
        campo.textEdited.connect(lambda _t: ao_mudar())
        return campo

    def _montar_criacao(self) -> QWidget:
        painel = QWidget()
        v = QVBoxLayout(painel)
        v.setContentsMargins(6, 0, 0, 0)

        grupo = QGroupBox("1. A placa")
        f = QFormLayout(grupo)
        self.substrato = ComboSemScroll()
        for chave, texto in pn.SUBSTRATOS.items():
            self.substrato.addItem(texto, chave)
        self.substrato.setToolTip("O material da base.")
        self.mr = QCheckBox("Hidrófugo (MR)")
        self.mr.setToolTip("Marque se a placa for hidrófuga.")
        self.revestimento = ComboSemScroll()
        for chave, texto in pn.REVESTIMENTOS.items():
            self.revestimento.addItem(texto, chave)
        self.revestimento.setToolTip("O que cobre a placa.")
        self.cor = self._campo("Uma palavra, sem o nome comercial: CARVALHO, BRANCO, CINZA…",
                               self._sugerir)
        self.referencia = self._campo("A referência do fabricante (ex.: H1180). Na folha de "
                                      "madeira, o corte (ex.: US).", self._mudou_referencia)
        self.acabamento = self._campo("O acabamento (ex.: ST37). Na folha de madeira, a "
                                      "qualidade (ex.: A/B).", self._sugerir)
        self.espessura = self._campo("A espessura em mm (ex.: 19 ou 19,6).", self._sugerir)
        self.comprimento = self._campo("O comprimento da chapa inteira, em mm.", self._conferir)
        self.largura = self._campo("A largura da chapa inteira, em mm.", self._conferir)
        self.fabricante = ComboSemScroll()
        self.fabricante.setEditable(True)
        self.fabricante.addItems(["", *pn.FABRICANTES])
        self.fabricante.setToolTip("Quem fabrica a placa (fica no campo Fornecedor do iMos, em "
                                   "maiúsculas). Pode escrever outro.")
        f.addRow("Base:", self._lado(self.substrato, self.mr))
        f.addRow("Revestimento:", self.revestimento)
        f.addRow("Cor ou madeira:", self.cor)
        f.addRow("Referência / acabamento:", self._lado(self.referencia, self.acabamento))
        f.addRow("Espessura (mm):", self.espessura)
        f.addRow("Chapa (mm):", self._lado(self.comprimento, QLabel("x"), self.largura))
        f.addRow("Fabricante:", self.fabricante)
        v.addWidget(grupo)

        grupo = QGroupBox("2. Os nomes (pode alterar)")
        f = QFormLayout(grupo)
        self.descricao_1 = self._campo("Igual ao Material code do Woodstore, letra por letra: é "
                                       "este texto que vai para a lista e para o Cut-Rite.",
                                       self._conferir)
        self.nome = self._campo("O nome na árvore do Organizer: até 30 caracteres.", self._conferir)
        self.descricao_2 = self._campo("Texto comercial, em maiúsculas: até 32 caracteres.",
                                       self._conferir)
        self.repor_button = QPushButton("Repor sugestão")
        self.repor_button.setToolTip("Voltar aos nomes feitos pela regra.")
        self.repor_button.clicked.connect(self._sugerir)
        f.addRow("Descrição 1\n(MaterialCodeWoodStore):", self.descricao_1)
        f.addRow("Nome no Organizer:", self.nome)
        f.addRow("Descrição 2:", self.descricao_2)
        f.addRow("", self.repor_button)
        self.aviso = QLabel("")
        self.aviso.setWordWrap(True)
        f.addRow(self.aviso)
        v.addWidget(grupo)

        grupo = QGroupBox("3. No iMos")
        f = QFormLayout(grupo)
        self.cor_imos = ComboPesquisavel()
        self.cor_imos.currentIndexChanged.connect(lambda _i: self._mostrar_cor())
        self.imagem = QLabel()
        self.imagem.setFixedSize(150, 90)
        self.imagem.setToolTip("A cor escolhida, como aparece no iMos.")
        self.imagem_button = QPushButton("Escolher imagem…")
        self.imagem_button.setToolTip(
            "Escolher a imagem do decor para criar uma cor nova com textura. Pode ser da biblioteca "
            "do iMos ou do fornecedor." if self._tem_ix else
            "Para criar uma textura nova este PC precisa do iX CAD instalado.")
        self.imagem_button.setEnabled(self._tem_ix)
        self.imagem_button.clicked.connect(self._escolher_imagem)
        self.veio_imagem = ComboSemScroll()
        self.veio_imagem.addItem("Veio ao alto na imagem", 90)
        self.veio_imagem.addItem("Veio deitado na imagem", 0)
        self.veio_imagem.setToolTip(
            "Só para uma textura nova: como se vê o veio na imagem ao lado. Serve para o CAD o pôr "
            "ao comprimento da peça.")
        self.pasta = ComboPesquisavel()
        self.espessura_imos = self._campo(
            "A espessura no iMos: a variável ($Espessura_19), com as capas se for preciso "
            "($Espessura_19+0.6), ou um número. Vem do que é habitual nas placas iguais.",
            self._conferir)
        self.veio = QCheckBox("Com veio")
        self.veio.setToolTip("Marque se o desenho da placa tiver sentido (madeiras).")
        self.custo = self._campo("Preço de custo em €/m². Vem do PHC quando a placa lá existe.",
                                 self._conferir)
        self.ref_phc = self._campo("A referência FM do PHC (fica na «Ref Cliente» do iMos).",
                                   self._conferir)
        f.addRow("Cor:", self._lado(self.cor_imos, self.imagem))
        f.addRow("Textura nova:", self._lado(self.imagem_button, self.veio_imagem))
        f.addRow("Pasta no Organizer:", self.pasta)
        f.addRow("Espessura:", self._lado(self.espessura_imos, self.veio))
        f.addRow("Referência PHC / preço €/m²:", self._lado(self.ref_phc, self.custo))
        v.addWidget(grupo)

        self.pedido_button = QPushButton("Pedido à Dulce…")
        self.pedido_button.clicked.connect(self._pedido)
        self.zip_button = QPushButton("Criar ZIP para o iMos…")
        self.zip_button.clicked.connect(self._criar_zip)
        v.addWidget(self._lado(self.pedido_button, self.zip_button))
        v.addStretch(1)

        self.substrato.currentIndexChanged.connect(lambda _i: self._sugerir())
        self.revestimento.currentIndexChanged.connect(lambda _i: self._sugerir())
        self.mr.toggled.connect(lambda _b: self._sugerir())
        self.fabricante.currentTextChanged.connect(lambda _t: self._sugerir())
        self.comprimento.setText("2800")
        self.largura.setText("2070")
        return painel

    @staticmethod
    def _lado(*pecas: QWidget) -> QWidget:
        caixa = QWidget()
        h = QHBoxLayout(caixa)
        h.setContentsMargins(0, 0, 0, 0)
        for p in pecas:
            h.addWidget(p, 0 if isinstance(p, (QLabel, QCheckBox)) else 1)
        return caixa

    def _supervisor(self, texto: str, cor: str = tema.TEXTO_NORMAL) -> None:
        self.status_label.setStyleSheet(f"color: {cor};")
        self.status_label.setText(texto)

    # ---- leitura ---------------------------------------------------------------
    def atualizar(self) -> None:
        self.atualizar_button.setEnabled(False)
        self.zip_button.setEnabled(False)
        self._supervisor("A ler o PHC, o Woodstore, o iMos e as Matérias-Primas…")
        leitura = _Leitura()
        _LEITURAS.add(leitura)
        leitura.lido.connect(self._ao_ler)
        leitura.falhou.connect(self._ao_falhar)
        leitura.finished.connect(lambda: _LEITURAS.discard(leitura))
        leitura.start()

    def _ao_falhar(self, erro: str) -> None:
        self.atualizar_button.setEnabled(True)
        self._supervisor(f"Não consegui ler as placas: {erro}", tema.TEXTO_ERRO)

    def _ao_ler(self, catalogo: svc.Catalogo) -> None:
        self._catalogo = catalogo
        self.atualizar_button.setEnabled(True)
        with QSignalBlocker(self.pasta):
            atual = self.pasta.currentData()
            self.pasta.clear()
            for ident, nome in sorted(svc.pastas_para_criar(catalogo).items(), key=lambda x: x[1]):
                self.pasta.addItem(nome, ident)
            self.pasta.setCurrentIndex(self.pasta.findData(atual))
        material, self._material = self._material, ""
        if material:
            self._abrir_com(material)
        else:
            self._listar()
            self._sugerir()
        if catalogo.avisos:
            self._supervisor("Sem resposta de: " + "; ".join(
                f"{s} ({e.splitlines()[0][:120]})" for s, e in catalogo.avisos.items())
                + ". Nesses sistemas não dá para saber se a placa existe.", tema.TEXTO_AVISO)

    def _abrir_com(self, material: str) -> None:
        """Vem da Lista Material Integrada: procura o material e prepara-o à direita."""
        placa = pn.ler_placa(material)
        chave = pn.chave_da_placa(material)
        termo = (chave.referencia if chave else "") or (placa.cor if placa else "") or material
        self.pesquisa.definir_texto(termo)
        self._listar()
        iguais, _p = svc.iguais_e_parecidas(self._catalogo.placas, material)
        if iguais and iguais[0] in self._visiveis:
            self.tabela.selectRow(self._visiveis.index(iguais[0]))
        elif placa:
            self._preencher(placa)
        else:
            self._supervisor(f"«{material}» não tem a espessura no nome: preencha os dados à "
                             "direita.", tema.TEXTO_AVISO)

    # ---- consulta ----------------------------------------------------------------
    def _listar(self) -> None:
        achadas = svc.procurar(self._catalogo.placas, self.pesquisa.texto())
        self._visiveis = achadas[:MAX_LINHAS]
        with QSignalBlocker(self.tabela):
            self.tabela.clearSelection()
            self.tabela.setRowCount(len(self._visiveis))
            for r, placa in enumerate(self._visiveis):
                self.tabela.setItem(r, 0, QTableWidgetItem(placa.nome))
                for c, sistema in enumerate(svc.SISTEMAS, start=1):
                    self.tabela.setItem(r, c, self._celula(placa, sistema))
        for c in range(1, len(self.COLUNAS)):
            self.tabela.resizeColumnToContents(c)
        if not self._catalogo.placas:
            return
        texto = f"{len(achadas)} de {len(self._catalogo.placas)} placas."
        if len(achadas) > MAX_LINHAS:
            texto += f" Mostro as primeiras {MAX_LINHAS}: escreva mais um pedaço do nome."
        elif not achadas:
            texto = "Nenhuma placa com esse texto. Preencha os dados à direita para propor uma nova."
        self._supervisor(texto)

    def _celula(self, placa: svc.PlacaExistente, sistema: str) -> QTableWidgetItem:
        entradas = placa.em.get(sistema, [])
        if entradas:
            diferente = sistema == svc.IMOS and placa.nome_diferente
            texto = "⚠ outro nome" if diferente else "✔ sim"
            item = QTableWidgetItem(texto)
            item.setForeground(QColor(tema.TEXTO_AVISO if diferente else tema.TEXTO_OK))
            item.setToolTip("\n".join(f"{i}  {t}" for i, t in entradas) + (
                "\nA Descrição 1 do iMos não é igual ao Material code do Woodstore."
                if diferente else ""))
        elif sistema in self._catalogo.avisos:
            item = QTableWidgetItem("? sem ligação")
            item.setForeground(QColor(tema.TEXTO_AVISO))
        else:
            item = QTableWidgetItem("✖ não")
            item.setForeground(QColor(tema.TEXTO_ERRO))
        return item

    def _ao_escolher(self) -> None:
        linha = self.tabela.currentRow()
        if not self.tabela.selectedItems() or not 0 <= linha < len(self._visiveis):
            return
        placa = self._visiveis[linha]
        self.detalhe.setText("<br>".join(
            f"<b>{s}:</b> " + ("; ".join(f"{i} — {t}" for i, t in placa.em[s]) if placa.em.get(s)
                               else "sem ligação" if s in self._catalogo.avisos
                               else "não existe") for s in svc.SISTEMAS))
        lida = pn.ler_placa(placa.nome, placa.fabricante)
        if lida:
            self._preencher(lida)

    # ---- proposta ------------------------------------------------------------------
    def _preencher(self, placa: pn.Placa) -> None:
        campos = (self.substrato, self.revestimento, self.mr, self.fabricante)
        bloqueios = [QSignalBlocker(c) for c in campos]
        for combo, valor in ((self.substrato, placa.substrato),
                             (self.revestimento, placa.revestimento)):
            if combo.findData(valor) >= 0:
                combo.setCurrentIndex(combo.findData(valor))
        self.mr.setChecked(placa.mr)
        self.fabricante.setEditText(
            placa.fabricante or pn.fabricante_provavel(placa.referencia))
        self.cor.setText(placa.cor)
        self.referencia.setText(placa.referencia)
        self.acabamento.setText(placa.acabamento)
        self.espessura.setText(pn.texto_numero(placa.espessura))
        del bloqueios
        self._sugerir()

    def _mudou_referencia(self) -> None:
        provavel = pn.fabricante_provavel(self.referencia.text())
        if provavel and not self.fabricante.currentText().strip():
            with QSignalBlocker(self.fabricante):
                self.fabricante.setEditText(provavel)
        self._sugerir()

    def _placa(self) -> pn.Placa | None:
        espessura = pn.ler_numero(self.espessura.text())
        if espessura is None:
            return None
        return pn.Placa(
            self.substrato.currentData(), self.mr.isChecked(), self.revestimento.currentData(),
            self.cor.text(), self.referencia.text(), self.acabamento.text(), espessura,
            pn.fabricante_normalizado(self.fabricante.currentText()))

    def _sugerir(self) -> None:
        """Refaz os nomes e o que vai para o iMos a partir dos dados da placa."""
        cru = self.revestimento.currentData() == "CRU"
        for campo in (self.cor, self.referencia, self.acabamento):
            campo.setEnabled(not cru)
        placa = self._placa()
        if placa is None:
            for campo in (self.descricao_1, self.nome, self.descricao_2):
                campo.clear()
            self._conferir()
            return
        codigo = pn.descricao_1(placa)
        iguais, _p = svc.iguais_e_parecidas(self._catalogo.placas, codigo)
        # Se já existe no Woodstore, manda o texto de lá, letra por letra.
        no_woodstore = next((p for p in iguais if p.em.get(svc.WOODSTORE)), None)
        if no_woodstore:
            codigo = no_woodstore.em[svc.WOODSTORE][0][1]
        self.descricao_1.setText(codigo)
        self.nome.setText(pn.nome_organizer(placa))
        self.descricao_2.setText(pn.descricao_2(codigo, placa.fabricante))
        no_phc = next((p for p in iguais if p.em.get(svc.PHC)), None)
        self.ref_phc.setText(no_phc.ref_phc if no_phc else "")
        self.custo.setText(pn.texto_numero(no_phc.custo) if no_phc and no_phc.custo else "")
        medida = next((p.medida for p in iguais if p.medida), None)
        if medida:
            self.comprimento.setText(pn.texto_numero(medida[0]))
            self.largura.setText(pn.texto_numero(medida[1]))
        self._sugestao = svc.sugerir(self._catalogo, placa)
        self.espessura_imos.setText(self._sugestao.espessura)
        self.veio.setChecked(self._sugestao.veio)
        self.pasta.setCurrentIndex(self.pasta.findData(self._sugestao.pasta))
        cores = svc.sugerir_cores(self._catalogo, placa)
        self._textura = self._textura_nova(placa, tem_cor=any(
            m in (svc.COR_PROPRIA, svc.COR_DA_REFERENCIA) for _r, m in cores))
        if self._textura:
            cores.insert(0, (self._textura.cor, "nova, com a imagem " + self._textura.imagem.name))
        with QSignalBlocker(self.cor_imos):
            self.cor_imos.clear()
            for render, motivo in cores:
                self.cor_imos.addItem(f"{render}  ·  {motivo}", render)
            sugeridas = {render for render, _m in cores}
            for render in self._catalogo.renders:
                if render not in sugeridas:
                    self.cor_imos.addItem(render, render)
            self.cor_imos.setCurrentIndex(0 if cores else -1)
        self._mostrar_cor()
        self._conferir()

    def _indice(self) -> dict[str, Path]:
        from app.services.lista_material_integrada_service import indice_texturas  # noqa: PLC0415

        if not hasattr(self, "_texturas"):
            self._texturas = indice_texturas()
        return self._texturas

    def _textura_nova(self, placa: pn.Placa, tem_cor: bool) -> tex.Textura | None:
        """A cor nova que o ZIP pode levar: com a imagem escolhida, ou com a do decor na biblioteca."""
        if not self._tem_ix or not self._catalogo.renders:
            return None
        escolhida = self._imagem_escolhida
        a_mao = escolhida is not None and escolhida[0] == placa.referencia
        if tem_cor and not a_mao:
            return None
        try:
            imagem = escolhida[1] if a_mao else tex.imagem_do_decor(placa, self._indice())
            if imagem is None:
                return None
            nomes = tex.nomes_livres(
                placa, {*self._catalogo.renders, *self._indice(), *tex.nomes_da_biblioteca()})
            rotacao = 90 if tex.veio_ao_alto(imagem) else 0
        except (OSError, ValueError, tex.Image.DecompressionBombError) as erro:
            self._supervisor(f"Não consegui preparar a textura: {erro}", tema.TEXTO_AVISO)
            return None
        if nomes is None:
            if a_mao:
                self._supervisor("Já existe uma cor com este nome no iMos: escolha-a na lista.",
                                 tema.TEXTO_AVISO)
            return None
        self.veio_imagem.setCurrentIndex(self.veio_imagem.findData(rotacao))
        return tex.Textura(*nomes, imagem, rotacao)

    def _escolher_imagem(self) -> None:
        placa = self._placa()
        if placa is None or not (placa.referencia.strip() or placa.cor.strip()):
            QMessageBox.information(self, "Escolher imagem",
                                    "Preencha primeiro a cor ou a referência, e a espessura.")
            return
        caminho, _f = QFileDialog.getOpenFileName(
            self, "Imagem do decor", str(tex.PASTA_IVIS), "Imagens (*.jpg *.jpeg *.png *.bmp)")
        if not caminho:
            return
        self._imagem_escolhida = (placa.referencia, Path(caminho))
        self._textura = self._textura_nova(placa, tem_cor=True)
        if self._textura is None:
            return
        # Só muda a cor: o que já foi acertado à mão nos outros campos fica como está.
        with QSignalBlocker(self.cor_imos):
            if "nova, com a imagem" in self.cor_imos.itemText(0):
                self.cor_imos.removeItem(0)
            self.cor_imos.insertItem(
                0, f"{self._textura.cor}  ·  nova, com a imagem {self._textura.imagem.name}",
                self._textura.cor)
            self.cor_imos.setCurrentIndex(0)
        self._mostrar_cor()

    def _mostrar_cor(self) -> None:
        from app.services.lista_material_integrada_service import textura_do_render  # noqa: PLC0415
        from app.ui.widgets.lista_material_extras import pixmap_textura  # noqa: PLC0415

        render = self.cor_imos.currentData()
        nova = bool(self._textura and render == self._textura.cor)
        self.veio_imagem.setEnabled(nova)
        caminho = self._textura.imagem if nova else (
            textura_do_render(render, self._indice()) if render else None)
        imagem = pixmap_textura(caminho, 150, 90)
        if imagem is None:
            self.imagem.setText("sem imagem" if render else "")
        else:
            self.imagem.setPixmap(imagem)

    def _conferir(self) -> None:
        """Vê se a placa já existe e diz o que falta."""
        codigo, nome = self.descricao_1.text().strip(), self.nome.text().strip()
        iguais, parecidas = (svc.iguais_e_parecidas(self._catalogo.placas, codigo)
                             if codigo else ([], []))
        self._igual = next((p for p in iguais if p.em.get(svc.IMOS)), iguais[0] if iguais else None)
        linhas = [(p, "é a mesma placa") for p in iguais] + parecidas
        self.parecidas.setRowCount(len(linhas))
        for r, (placa, motivo) in enumerate(linhas):
            for c, texto in enumerate((placa.nome, motivo,
                                       ", ".join(s for s in svc.SISTEMAS if placa.em.get(s)))):
                item = QTableWidgetItem(texto)
                item.setToolTip(texto)
                self.parecidas.setItem(r, c, item)
        self.parecidas.setColumnWidth(1, 170)
        self.parecidas.setColumnWidth(2, 150)

        em = self._igual.em if self._igual else {}
        mesmo_nome = next((m for m in self._catalogo.imos
                           if str(m.get("NAME") or "").strip().upper() == nome.upper()), None)
        problemas = pn.problemas_do_nome(nome, codigo, self.descricao_2.text().strip()) \
            if codigo else ["Preencha a espessura e os dados da placa."]
        bloqueado = True
        if em.get(svc.IMOS):
            texto = (f"Já existe no iMos: {self._igual.identificadores(svc.IMOS)}. Não crie outra.")
            cor = tema.TEXTO_ERRO
        elif mesmo_nome and nome:
            texto = f"Já há uma placa no iMos com este nome: {mesmo_nome.get('TEXT')}."
            cor = tema.TEXTO_ERRO
        elif problemas:
            texto, cor = "\n".join(problemas), tema.TEXTO_ERRO if codigo else tema.TEXTO_AVISO
        else:
            bloqueado = False
            faltam = [s for s in (svc.PHC, svc.WOODSTORE) if not em.get(s)]
            sem_ligacao = [s for s in svc.SISTEMAS if s in self._catalogo.avisos]
            if svc.WOODSTORE in sem_ligacao:
                # A Descrição 1 tem de ser a do Woodstore (caso da U216, 24-12-2026).
                bloqueado = True
                texto = ("Sem ligação ao Woodstore: não dá para confirmar que a Descrição 1 é "
                         "igual ao Material code. O ZIP fica desligado.")
                cor = tema.TEXTO_AVISO
            elif sem_ligacao:
                texto = "Não sei se existe: sem ligação a " + ", ".join(sem_ligacao) + "."
                cor = tema.TEXTO_AVISO
            elif faltam:
                texto = ("Não existe no iMos. Falta também em: " + ", ".join(faltam)
                         + ". Peça primeiro à Dulce.")
                cor = tema.TEXTO_AVISO
            else:
                texto, cor = "Já existe no PHC e no Woodstore. Só falta no iMos.", tema.TEXTO_OK
        self.aviso.setStyleSheet(f"color: {cor}; font-weight: 600;")
        self.aviso.setText(texto)
        self._acertar_botoes(bloqueado, texto)

    def _acertar_botoes(self, bloqueado: bool, motivo: str) -> None:
        completo = bool(pn.chave_da_placa(self.descricao_1.text()))
        em = self._igual.em if self._igual else {}
        falta_pedir = not (em.get(svc.PHC) and em.get(svc.WOODSTORE))
        sem_ligacao = [s for s in (svc.PHC, svc.WOODSTORE) if s in self._catalogo.avisos]
        self.pedido_button.setEnabled(completo and falta_pedir and not sem_ligacao)
        if sem_ligacao:
            self.pedido_button.setToolTip(
                f"Sem ligação a {' e '.join(sem_ligacao)}: não dá para saber o que falta criar.")
        elif not falta_pedir:
            self.pedido_button.setToolTip("Já existe no PHC e no Woodstore: não há nada a pedir.")
        else:
            self.pedido_button.setToolTip(DICA_PEDIDO)
        self.zip_button.setEnabled(
            self._pode_criar and not bloqueado and bool(self._catalogo.imos))
        if not self._pode_criar:
            dica = "O seu utilizador não tem o acesso «Criar placas iMos» (Configurações › Utilizadores e Acessos)."
        elif not self._catalogo.imos:
            dica = "Sem ligação ao iMos: não dá para saber se a placa já existe."
        elif bloqueado:
            dica = motivo
        else:
            dica = ("Gravar o ficheiro para importar no Organizer. Mostra tudo antes e não "
                    "escreve na base do iMos.")
        self.zip_button.setToolTip(dica)

    # ---- ações -------------------------------------------------------------------------
    def _texto_do_pedido(self) -> str:
        return svc.texto_pedido(
            self.descricao_1.text().strip(), pn.fabricante_normalizado(self.fabricante.currentText()),
            pn.ler_numero(self.comprimento.text()) or 0, pn.ler_numero(self.largura.text()) or 0,
            self._igual)

    def _pedido(self) -> None:
        if not (pn.ler_numero(self.comprimento.text()) and pn.ler_numero(self.largura.text())):
            self._supervisor("Preencha a medida da chapa antes de preparar o pedido.",
                             tema.TEXTO_AVISO)
            return
        janela = QDialog(self)
        janela.setWindowTitle("Pedido à Dulce (Teams)")
        janela.resize(620, 440)
        v = QVBoxLayout(janela)
        v.addWidget(QLabel("Pode alterar o texto. Depois copie e cole no Teams, na conversa com "
                           "a Dulce."))
        texto = QPlainTextEdit(self._texto_do_pedido())
        texto.setToolTip("O texto do pedido, só com o que falta criar.")
        v.addWidget(texto, 1)
        copiar = QPushButton("Copiar e fechar")
        copiar.setToolTip("Copia o texto para o colar no Teams (Ctrl+V).")
        copiar.clicked.connect(janela.accept)
        decorar_botoes(copiar)
        v.addWidget(copiar)
        if janela.exec() == QDialog.DialogCode.Accepted:
            QGuiApplication.clipboard().setText(texto.toPlainText())
            self._supervisor("Pedido copiado: cole-o no Teams, na conversa com a Dulce.",
                             tema.TEXTO_OK)

    def _dados_zip(self) -> svc.DadosZip:
        s = self._sugestao
        textura = None
        if self._textura and self.cor_imos.currentData() == self._textura.cor:
            textura = replace(self._textura, rotacao=self.veio_imagem.currentData())
        return svc.DadosZip(
            nome=self.nome.text().strip(), descricao_1=self.descricao_1.text().strip(),
            descricao_2=pn.limpar(self.descricao_2.text()),
            fabricante=pn.fabricante_normalizado(self.fabricante.currentText()),
            ref_phc=self.ref_phc.text().strip().upper(), cor=self.cor_imos.currentData() or "",
            custo=pn.ler_numero(self.custo.text()) or 0.0,
            comprimento=pn.ler_numero(self.comprimento.text()) or 0.0,
            largura=pn.ler_numero(self.largura.text()) or 0.0,
            espessura=self.espessura_imos.text().strip().replace(",", "."),
            veio=self.veio.isChecked(), pasta=int(self.pasta.currentData() or 0),
            categoria=s.categoria, classe_corte=s.classe_corte, superficie=s.superficie,
            fator=s.fator, peso=s.peso, textura=textura)

    def _criar_zip(self) -> None:
        dados = self._dados_zip()
        problemas = svc.problemas_do_zip(dados, self._catalogo)
        if problemas:
            QMessageBox.warning(self, "Criar ZIP para o iMos", "\n".join(problemas))
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            with SessionLocal() as session:
                repetidas = svc.ja_no_imos(session, dados.nome, dados.descricao_1)
            erro = ""
        except Exception as exc:  # noqa: BLE001 - sem confirmação não se cria
            repetidas, erro = [], str(exc) or exc.__class__.__name__
        finally:
            QApplication.restoreOverrideCursor()
        if erro or repetidas:
            QMessageBox.warning(self, "Criar ZIP para o iMos", (
                f"Não consegui confirmar no iMos se a placa já existe:\n{erro}" if erro else
                "Esta placa já existe no iMos:\n" + "\n".join(repetidas)))
            return
        if QMessageBox.question(self, "Criar ZIP para o iMos", self._resumo(dados)) \
                != QMessageBox.StandardButton.Yes:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)   # a textura leva uns segundos
        try:
            destino, falha = svc.gravar_zip(dados, self._catalogo), None
        except (OSError, ValueError) as exc:
            falha = exc
        finally:
            QApplication.restoreOverrideCursor()
        if falha is not None:
            QMessageBox.warning(self, "Criar ZIP para o iMos", f"Não foi possível gravar:\n{falha}")
            return
        pasta = self.pasta.currentText()
        self._supervisor(f"ZIP criado: {destino}", tema.TEXTO_OK)
        QMessageBox.information(self, "ZIP criado", (
            f"{destino}\n\nNo Organizer, ligado à imos_LE2:\n"
            "1. Integração › Importar e escolha este ficheiro.\n"
            f"2. Confirme que só aparece esta placa{' e a cor ' + dados.cor if dados.textura else ''} "
            "e importe.\n"
            f"3. A placa fica dentro da pasta «Importar». Mude-a para {svc.RAIZ_CASA}\\{pasta}."
            + ("\n4. Feche e abra o Organizer e o iX CAD para verem a textura nova." if dados.textura else "")))

    def _resumo(self, d: svc.DadosZip) -> str:
        avisos = []
        em = self._igual.em if self._igual else {}
        for sistema in (svc.PHC, svc.WOODSTORE):
            if sistema in self._catalogo.avisos:
                avisos.append(f"⚠ Sem ligação ao {sistema}: não sei se lá existe.")
            elif not em.get(sistema):
                avisos.append(f"⚠ Ainda não a encontro no {sistema}.")
        if not d.custo:
            avisos.append("⚠ Vai sem preço.")
        return "\n".join([
            "Criar o ficheiro desta placa?", "", f"Nome: {d.nome}", f"Descrição 1: {d.descricao_1}",
            f"Descrição 2: {d.descricao_2}", f"Fornecedor: {d.fabricante or '—'}",
            f"Ref Cliente: {d.ref_phc or '—'}",
            f"Cor: {d.cor}" + (f" (nova, com a imagem {d.textura.imagem.name})" if d.textura else ""),
            f"Espessura: {d.espessura}   Veio: {'sim' if d.veio else 'não'}",
            f"Chapa: {pn.texto_numero(d.comprimento)} x {pn.texto_numero(d.largura)}",
            f"Preço: {pn.texto_numero(d.custo)} €/m²   Fator: {d.fator}   Peso: {d.peso} kg/m³",
            f"Categoria: {d.categoria}", f"Pasta: {self.pasta.currentText()}",
            *([""] + avisos if avisos else []),
        ])
