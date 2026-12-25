"""Diálogo de criação da encomenda no iMos a partir de uma obra da Produção.

Nada é criado sem passar por aqui: o diálogo mostra o caminho que vai ser
percorrido, o nome que a encomenda vai ter (editável) e todos os valores que
vão para as colunas do iMos, incluindo o que teve de ser cortado.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractScrollArea,
    QCheckBox,
    QDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from app.core.session import app_session
from app.db.session import SessionLocal
from app.models.producao import Producao
from app.services.imos_cad_service import localizar_instalacao
from app.services.imos_encomenda_service import (
    COLUNAS_EDITAVEIS,
    PlanoCriacaoImos,
    executar,
    preparar,
)
from app.services.imos_escrita import (
    KEY_IMOS_ESCRITA_ATIVA,
    NoCriado,
    carregar_escrita_ativa,
    explicar_erro_escrita,
)
from app.services.imos_sql import (
    IMOS_NOME_MAX,
    IMOS_TIPO_ENCOMENDA,
    ImosConfig,
    load_imos_config,
)
from app.services.permission_service import (
    PERMISSAO_CRIAR_ENCOMENDA_IMOS,
    permissions_for_user,
    pode,
)
from app.ui.widgets.larguras_colunas import ligar_persistencia_larguras

COR_EM_FALTA = QColor("#8a5000")
COR_AVISO = QColor("#b00020")


def _linha_criado(no: NoCriado) -> str:
    """Uma linha do resumo final; a encomenda diz também os favoritos copiados."""
    linha = f"• {no.nome} — DIR_ID {no.dir_id}, PROADMIN {no.proadmin_id}"
    if no.tipo == IMOS_TIPO_ENCOMENDA:
        linha += f"\n   {no.favoritos} favoritos do Article Designer copiados"
    return linha


class ImosEncomendaDialog(QDialog):
    """Pré-visualiza e cria a encomenda do iMos para uma obra."""

    COLUNAS_CAMINHO = ["Nível", "Nome", "Estado"]
    COLUNAS_CAMPOS = ["Campo do Martelo", "Coluna iMos", "Valor que vai ser gravado", "Aviso"]

    def __init__(self, *, processo_id: int, parent=None) -> None:
        super().__init__(parent)

        self._processo_id = processo_id
        self._plano: PlanoCriacaoImos | None = None
        # A ligação com que o plano foi feito: é a que se mostra e a que grava.
        self._cfg: ImosConfig | None = None
        self._escrita_ativa = False
        self._pode_criar = False
        self._criada = False
        # Encomenda criada e, se pedido, para abrir e gravar no iX CAD a seguir
        # (fase E3) — quem o faz é a Produção, depois de o diálogo fechar.
        self._encomenda_criada: NoCriado | None = None
        self._abrir_a_seguir = False
        # Correções locais de TEXT_SHORT/TEXT_LONG: valem só para esta criação
        # e nunca são gravadas de volta na obra do Martelo.
        self._textos: dict[str, str] = {}
        self._a_render = False

        self.setWindowTitle("Criar Encomenda IMOS")
        self.setModal(True)
        self.setMinimumSize(760, 480)
        # Alta para se ver a lista toda, mas sem passar do ecrã (portátil, 150%);
        # os 48 px são a barra de título.
        disponivel = self.screen().availableGeometry()
        self.resize(
            min(960, disponivel.width() - 16), min(1020, disponivel.height() - 48)
        )

        self.cabecalho = QLabel(
            "O Martelo vai criar a encomenda no iMos a partir dos dados desta obra. "
            "Confirme o caminho e o nome antes de gravar — o iMos não tem "
            "desfazer, e o Martelo nunca substitui uma encomenda existente."
        )
        self.cabecalho.setWordWrap(True)

        # --- caminho -------------------------------------------------------
        self.caminho_table = QTableWidget(0, len(self.COLUNAS_CAMINHO))
        self.caminho_table.setHorizontalHeaderLabels(self.COLUNAS_CAMINHO)
        self.caminho_table.verticalHeader().setVisible(False)
        self.caminho_table.setAlternatingRowColors(True)
        self.caminho_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.caminho_table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.caminho_table.setToolTip(
            "A base de dados do iMos onde a encomenda vai ser criada e o caminho "
            "dentro dela, de cima para baixo. As pastas marcadas como "
            "'vai ser criada' ainda não existem e serão criadas agora."
        )
        # A altura é a das linhas: vê-se tudo sem barra e sem espaço vazio.
        self.caminho_table.setSizeAdjustPolicy(
            QAbstractScrollArea.SizeAdjustPolicy.AdjustToContents
        )
        self.caminho_table.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        # Larguras redimensionáveis e guardadas por utilizador, como nos
        # restantes menus.
        ligar_persistencia_larguras(self.caminho_table, "dialog_imos_encomenda_caminho")

        grupo_caminho = QGroupBox("Onde vai ser criada")
        layout_caminho = QVBoxLayout(grupo_caminho)
        layout_caminho.addWidget(self.caminho_table)

        # --- nome ----------------------------------------------------------
        self.nome_input = QLineEdit()
        self.nome_input.setMaxLength(IMOS_NOME_MAX)
        self.nome_input.setToolTip(
            "Nome da encomenda no iMos (campo NAME). O iMos só aceita "
            f"{IMOS_NOME_MAX} caracteres, por isso nomes de cliente compridos são "
            "cortados. Pode corrigir aqui antes de gravar."
        )
        self.nome_input.editingFinished.connect(self._recarregar)

        self.contador_label = QLabel("")
        self.contador_label.setToolTip(
            f"Caracteres usados no nome, de um máximo de {IMOS_NOME_MAX}."
        )
        self.nome_input.textChanged.connect(self._atualizar_contador)

        self.nome_original_label = QLabel("")
        self.nome_original_label.setWordWrap(True)
        self.nome_original_label.setVisible(False)

        # Aviso vivo do limite: o campo não deixa passar dos 30, mas o
        # utilizador tem de perceber porque é que parou de escrever.
        self.nome_limite_label = QLabel("")
        self.nome_limite_label.setWordWrap(True)
        self.nome_limite_label.setVisible(False)

        linha_nome = QHBoxLayout()
        linha_nome.addWidget(self.nome_input, stretch=1)
        linha_nome.addWidget(self.contador_label)

        grupo_nome = QGroupBox("Nome da encomenda")
        layout_nome = QVBoxLayout(grupo_nome)
        layout_nome.addLayout(linha_nome)
        layout_nome.addWidget(self.nome_limite_label)
        layout_nome.addWidget(self.nome_original_label)

        # --- campos --------------------------------------------------------
        self.campos_table = QTableWidget(0, len(self.COLUNAS_CAMPOS))
        self.campos_table.setHorizontalHeaderLabels(self.COLUNAS_CAMPOS)
        self.campos_table.verticalHeader().setVisible(False)
        self.campos_table.setAlternatingRowColors(True)
        self.campos_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.campos_table.setToolTip(
            "Valores da obra já traduzidos para as colunas do iMos. A coluna "
            "Aviso indica o que teve de ser cortado para caber. As linhas da "
            "Descrição produção e das Matérias usados podem ser corrigidas "
            "aqui com duplo clique — a obra no Martelo não é alterada."
        )
        self.campos_table.setMinimumHeight(190)
        # A edição é permitida linha a linha; ver _render_campos.
        self.campos_table.setEditTriggers(
            QTableWidget.EditTrigger.DoubleClicked
            | QTableWidget.EditTrigger.SelectedClicked
        )
        self.campos_table.itemChanged.connect(self._campo_editado)
        ligar_persistencia_larguras(self.campos_table, "dialog_imos_encomenda_campos")

        self.editaveis_label = QLabel(
            "Duplo clique na Descrição produção ou nas Matérias usados para as "
            "corrigir só para esta encomenda. A obra no Martelo fica na mesma."
        )
        self.editaveis_label.setWordWrap(True)

        grupo_campos = QGroupBox("O que vai ser gravado na encomenda")
        layout_campos = QVBoxLayout(grupo_campos)
        layout_campos.addWidget(self.campos_table)
        layout_campos.addWidget(self.editaveis_label)

        # --- avisos e botões ------------------------------------------------
        self.avisos_label = QLabel("")
        self.avisos_label.setWordWrap(True)

        self.criar_button = QPushButton("Criar no IMOS")
        self.criar_button.setToolTip(
            "Criar as pastas em falta e a encomenda no iMos, tudo na mesma "
            "operação. Se alguma parte falhar, não fica nada criado."
        )
        self.criar_button.setEnabled(False)
        self.criar_button.clicked.connect(self._criar)

        self.recarregar_button = QPushButton("Verificar de novo")
        self.recarregar_button.setToolTip(
            "Voltar a ler o iMos e recalcular o que falta criar."
        )
        self.recarregar_button.clicked.connect(self._recarregar)

        self.fechar_button = QPushButton("Fechar")
        self.fechar_button.setToolTip("Fechar sem criar nada.")
        self.fechar_button.clicked.connect(self.reject)

        self.abrir_ix_cad_check = QCheckBox("Abrir no iX CAD e gravar")
        if localizar_instalacao() is not None:
            self.abrir_ix_cad_check.setChecked(True)
            self.abrir_ix_cad_check.setToolTip(
                "Depois de criar, o Martelo faz o que hoje se faz à mão no "
                "Organizer e no iX CAD: prepara a pasta e o desenho da obra (a "
                "partir do IMOS.dwt deste PC), abre-a no iX CAD e grava-a. "
                "Não é preciso ir ao Organizer."
            )
        else:
            self.abrir_ix_cad_check.setEnabled(False)
            self.abrir_ix_cad_check.setToolTip(
                "O iX CAD não está instalado neste PC: a encomenda é só criada no "
                "iMos. Abra-a depois num PC com o iX CAD."
            )

        botoes = QHBoxLayout()
        botoes.addWidget(self.recarregar_button)
        botoes.addStretch()
        botoes.addWidget(self.abrir_ix_cad_check)
        botoes.addWidget(self.criar_button)
        botoes.addWidget(self.fechar_button)

        # A linha do supervisor acompanha o utilizador, como nos outros menus.
        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setObjectName("imosEncomendaStatus")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)
        # Num ecrã baixo é esta parte que ganha barra; os avisos e os botões
        # ficam de fora e vêem-se sempre.
        conteudo = QWidget()
        layout_conteudo = QVBoxLayout(conteudo)
        layout_conteudo.setContentsMargins(0, 0, 0, 0)
        layout_conteudo.setSpacing(10)
        layout_conteudo.addWidget(self.cabecalho)
        layout_conteudo.addWidget(grupo_caminho)
        layout_conteudo.addWidget(grupo_nome)
        layout_conteudo.addWidget(grupo_campos, stretch=1)
        self.area_conteudo = QScrollArea()
        self.area_conteudo.setWidgetResizable(True)
        self.area_conteudo.setFrameShape(QFrame.Shape.NoFrame)
        self.area_conteudo.setWidget(conteudo)
        layout.addWidget(self.area_conteudo, stretch=1)
        layout.addWidget(self.avisos_label)
        layout.addLayout(botoes)
        layout.addWidget(self.status_label)

        self._recarregar(primeira_vez=True)

    # ------------------------------------------------------------------
    # Carregamento
    # ------------------------------------------------------------------

    @property
    def criada(self) -> bool:
        """Indica se a encomenda chegou a ser criada nesta sessão do diálogo."""
        return self._criada

    @property
    def encomenda_criada(self) -> NoCriado | None:
        """A encomenda (não as pastas) criada nesta sessão do diálogo."""
        return self._encomenda_criada

    @property
    def abrir_a_seguir(self) -> bool:
        """A encomenda foi criada com «Abrir no iX CAD e gravar» marcado."""
        return self._abrir_a_seguir

    def _recarregar(self, *_args, primeira_vez: bool = False) -> None:
        """Refaz o plano contra o iMos; nada é escrito nesta operação.

        Aceita argumentos posicionais porque também está ligada ao ``clicked``
        de um botão, que envia o estado de seleção.
        """
        # Se a primeira leitura falhou, o nome sugerido ainda está por preencher.
        if self._plano is None and not self.nome_input.text().strip():
            primeira_vez = True
        nome = None if primeira_vez else self.nome_input.text().strip()
        self.status_label.setText("A ler o iMos…")
        self._cfg = None
        try:
            with SessionLocal() as session:
                processo = session.get(Producao, self._processo_id)
                if processo is None:
                    raise ValueError("Obra não encontrada.")
                cfg = self._cfg = load_imos_config(session)
                self._escrita_ativa = carregar_escrita_ativa(session)
                self._pode_criar = pode(
                    permissions_for_user(session, app_session.current_user),
                    PERMISSAO_CRIAR_ENCOMENDA_IMOS,
                )
                plano = preparar(
                    session,
                    cfg,
                    processo,
                    nome_encomenda=nome,
                    textos=self._textos,
                )
        except (SQLAlchemyError, ValueError, RuntimeError, OSError) as error:
            self._plano = None
            self.criar_button.setEnabled(False)
            # O caminho lido antes já não está confirmado: fica só a base.
            self.caminho_table.setRowCount(1)
            self._render_base("não confirmada", COR_AVISO)
            self.status_label.setText(f"Não foi possível preparar: {error}")
            return

        self._plano = plano
        if primeira_vez:
            self.nome_input.setText(plano.nome_encomenda)
        self._render()

    def _render(self) -> None:
        plano = self._plano
        if plano is None:
            return

        self._render_caminho(plano)
        self._render_campos(plano)
        self._render_nome(plano)
        self._render_avisos(plano)
        self._atualizar_contador()

    def _render_base(self, estado: str, cor: QColor | None = None) -> None:
        """Primeira linha do caminho: a base de dados da ligação em uso."""
        base = ((self._cfg or {}).get("database") or "").strip() or "(não definida)"
        for coluna, valor in enumerate(["Base de dados", base, estado]):
            item = QTableWidgetItem(valor)
            item.setToolTip(valor)
            fonte = item.font()
            fonte.setBold(True)
            item.setFont(fonte)
            if cor is not None:
                item.setForeground(cor)
            self.caminho_table.setItem(0, coluna, item)

    def _render_caminho(self, plano: PlanoCriacaoImos) -> None:
        niveis = plano.caminho.niveis
        etiquetas = ["Pasta raiz", "Ano", "Cliente", "Encomenda"]
        self.caminho_table.setRowCount(len(niveis) + 1)
        # Sem níveis, o plano parou antes de ir ao iMos (falta o cliente ou o nome).
        self._render_base("ligação confirmada" if niveis else "ainda não verificada")
        for linha, nivel in enumerate(niveis):
            if nivel.existe:
                estado = f"já existe (DIR_ID {nivel.dir_id})"
            elif nivel.tipo == IMOS_TIPO_ENCOMENDA:
                estado = "vai ser criada agora"
            else:
                estado = "vai ser criada (não existe)"
            valores = [
                etiquetas[linha] if linha < len(etiquetas) else "",
                nivel.nome,
                estado,
            ]
            for coluna, valor in enumerate(valores):
                item = QTableWidgetItem(valor)
                item.setToolTip(valor)
                if not nivel.existe:
                    item.setForeground(COR_EM_FALTA)
                self.caminho_table.setItem(linha + 1, coluna, item)

    def _render_campos(self, plano: PlanoCriacaoImos) -> None:
        # A encomenda e os dados do cliente vão para tabelas diferentes do
        # iMos, mas o utilizador só quer ver uma lista do que fica gravado.
        linhas = [(campo, "PROADMIN") for campo in plano.campos]
        linhas += [(campo, "CMSINCIDENTADRESS") for campo in plano.contacto]

        # A re-escrita da tabela dispara itemChanged; o _a_render impede que
        # isso seja confundido com uma edição do utilizador.
        self._a_render = True
        try:
            self.campos_table.setRowCount(len(linhas))
            for linha, (campo, tabela) in enumerate(linhas):
                editavel = campo.coluna in COLUNAS_EDITAVEIS
                if campo.truncado:
                    aviso = f"cortado de {len(campo.valor_original)} para {campo.limite}"
                elif campo.origem == "Editado aqui":
                    aviso = "editado aqui"
                elif campo.vazio:
                    aviso = "vazio na obra — pode escrever" if editavel else "vazio na obra"
                elif editavel:
                    aviso = "editável"
                else:
                    aviso = ""
                # Os caracteres trocados/invulgares são o aviso mais importante:
                # vêm primeiro, sem esconder o que já estava a ser dito.
                if campo.aviso_caracteres:
                    aviso = f"{campo.aviso_caracteres}{f' · {aviso}' if aviso else ''}"
                coluna_texto = (
                    campo.coluna
                    if tabela == "PROADMIN"
                    else f"{campo.coluna} (dados do cliente)"
                )
                valores = [campo.etiqueta, coluna_texto, campo.valor, aviso]
                for coluna, valor in enumerate(valores):
                    item = QTableWidgetItem(valor)
                    item.setToolTip(campo.valor_original if coluna == 2 else valor)
                    if campo.truncado or campo.substituidos or campo.suspeitos:
                        item.setForeground(COR_AVISO)
                    if coluna == 2 and editavel:
                        # O handler precisa de saber que coluna do iMos é esta
                        # e qual o limite dela.
                        item.setData(Qt.ItemDataRole.UserRole, campo.coluna)
                        item.setData(Qt.ItemDataRole.UserRole + 1, campo.limite)
                        dica = (
                            f"Duplo clique para corrigir (máximo {campo.limite} "
                            "caracteres). A obra no Martelo não é alterada."
                        )
                        # Num campo cortado, o valor original é a informação
                        # mais útil da dica: fica primeiro.
                        if campo.valor_original:
                            dica = f"{campo.valor_original}\n\n{dica}"
                        item.setToolTip(dica)
                    else:
                        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    self.campos_table.setItem(linha, coluna, item)
        finally:
            self._a_render = False

    def _render_nome(self, plano: PlanoCriacaoImos) -> None:
        if plano.nome_truncado:
            self.nome_original_label.setText(
                f"O nome completo seria '{plano.nome_sugerido}' "
                f"({len(plano.nome_sugerido)} caracteres). Foi cortado para caber "
                f"nos {IMOS_NOME_MAX} do iMos — reveja-o."
            )
            self.nome_original_label.setStyleSheet(f"color: {COR_AVISO.name()};")
        else:
            self.nome_original_label.setText("")
            self.nome_original_label.setStyleSheet("")
        self.nome_original_label.setVisible(plano.nome_truncado)

    def _render_avisos(self, plano: PlanoCriacaoImos) -> None:
        partes: list[str] = []
        if plano.ja_criada_com_este_nome:
            # Não é erro nem aviso: é o estado normal de uma obra cuja encomenda
            # já foi feita. Antes saía a vermelho, com "Não é possível criar" e
            # "confirme que não está a criar a mesma coisa outra vez" — dava a
            # entender que alguma coisa tinha corrido mal, quando estava tudo bem.
            partes.append(
                f"{plano.texto_ja_criada}\n"
                "Não há nada a criar. Para criar OUTRA encomenda para esta "
                "obra, altere o nome acima."
            )
        if plano.bloqueios:
            partes.append(
                "Não é possível criar:\n"
                + "\n".join(f"• {texto}" for texto in plano.bloqueios)
            )
        if plano.avisos:
            partes.append(
                "A confirmar:\n" + "\n".join(f"• {texto}" for texto in plano.avisos)
            )
        if not self._pode_criar:
            partes.append(
                "Não tem permissão para criar encomendas no iMos. Peça ao "
                "administrador para a atribuir em Configurações > Utilizadores "
                "e acessos."
            )
        if not self._escrita_ativa:
            partes.append(
                "A escrita no iMos está desligada. Ligue a definição "
                f"'{KEY_IMOS_ESCRITA_ATIVA}' em Configurações > Ligação iMos "
                "para poder criar."
            )

        self.avisos_label.setText("\n\n".join(partes))
        self.avisos_label.setVisible(bool(partes))
        self.avisos_label.setStyleSheet(
            f"color: {COR_AVISO.name()};"
            if plano.bloqueios or not self._pode_criar
            else ""
        )

        self.criar_button.setEnabled(
            plano.pode_criar and self._escrita_ativa and self._pode_criar
        )
        if not self._pode_criar:
            self.status_label.setText(
                "Leitura concluída. Não tem permissão para criar no iMos."
            )
        elif not self._escrita_ativa:
            self.status_label.setText("Leitura concluída. A escrita no iMos está desligada.")
        elif plano.bloqueios:
            self.status_label.setText("Leitura concluída. Resolva os pontos a vermelho.")
        elif plano.ja_criada_com_este_nome:
            self.status_label.setText("Esta encomenda já está criada no iMos.")
        elif plano.pastas_a_criar:
            self.status_label.setText(
                "Pronto a criar: "
                f"{len(plano.pastas_a_criar)} pasta(s) e a encomenda."
            )
        else:
            self.status_label.setText("Pronto a criar a encomenda.")

    def _atualizar_contador(self) -> None:
        usados = len(self.nome_input.text().strip())
        self.contador_label.setText(f"{usados}/{IMOS_NOME_MAX}")
        no_limite = usados >= IMOS_NOME_MAX
        self.contador_label.setStyleSheet(
            f"color: {COR_AVISO.name()};" if no_limite else ""
        )
        if no_limite:
            self.nome_limite_label.setText(
                f"Atingiu o máximo de {IMOS_NOME_MAX} caracteres que o iMos "
                "aceita no nome da encomenda — não é possível escrever mais."
            )
            self.nome_limite_label.setStyleSheet(f"color: {COR_AVISO.name()};")
        else:
            self.nome_limite_label.setText("")
            self.nome_limite_label.setStyleSheet("")
        # Vazias, as duas linhas de aviso só ocupavam espaço.
        self.nome_limite_label.setVisible(no_limite)

    def _campo_editado(self, item: QTableWidgetItem) -> None:
        """Guarda a correção local da Descrição produção / Matérias usados."""
        if self._a_render or item.column() != 2:
            return

        coluna = item.data(Qt.ItemDataRole.UserRole)
        if coluna not in COLUNAS_EDITAVEIS:
            return

        limite = int(item.data(Qt.ItemDataRole.UserRole + 1) or 0)
        texto = " ".join(str(item.text() or "").split())
        if len(texto) > limite:
            QMessageBox.warning(
                self,
                "Criar Encomenda IMOS",
                f"O iMos só aceita {limite} caracteres nesta coluna e escreveu "
                f"{len(texto)}. O texto foi cortado.",
            )
            texto = texto[:limite]

        self._textos[coluna] = texto
        # Fora do sinal: o recarregar volta a encher esta mesma tabela e
        # destruía a célula que o Qt ainda está a escrever (fecho sem mensagem,
        # como o do Enter no custeio a 18-09-2026).
        QTimer.singleShot(0, self._recarregar)

    # ------------------------------------------------------------------
    # Criação
    # ------------------------------------------------------------------

    def _criar(self) -> None:
        """Recalcula o plano com o nome atual e só depois cria."""
        self._recarregar()
        plano, cfg = self._plano, self._cfg
        if plano is None or cfg is None:
            return
        # Última barreira: o botão pode estar ativo e a permissão ter mudado.
        if not self._pode_criar:
            QMessageBox.warning(
                self,
                "Criar Encomenda IMOS",
                "Não tem permissão para criar encomendas no iMos.",
            )
            return
        if not plano.pode_criar or not self._escrita_ativa:
            QMessageBox.warning(
                self,
                "Criar Encomenda IMOS",
                "\n".join(plano.bloqueios)
                or "A escrita no iMos está desligada.",
            )
            return

        pastas = plano.pastas_a_criar
        resumo = [
            f"Base de dados: {cfg['database']}",
            f"Encomenda: {plano.nome_encomenda}",
            f"Em: {plano.caminho.texto()}",
        ]
        if pastas:
            resumo.append("Pastas a criar: " + ", ".join(pastas))
        confirmacao = QMessageBox.question(
            self,
            "Criar Encomenda IMOS",
            "Confirma a criação no iMos?\n\n"
            + "\n".join(resumo)
            + "\n\nO iMos não tem desfazer.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirmacao != QMessageBox.StandardButton.Yes:
            self.status_label.setText("Criação cancelada. Nada foi alterado no iMos.")
            return

        self.criar_button.setEnabled(False)
        self.status_label.setText("A criar no iMos…")
        try:
            with SessionLocal() as session:
                processo = session.get(Producao, self._processo_id)
                criados = executar(
                    session,
                    cfg,
                    plano,
                    processo=processo,
                    user_id=getattr(app_session.current_user, "id", None),
                )
        except (SQLAlchemyError, ValueError, RuntimeError, OSError) as error:
            texto = explicar_erro_escrita(error)
            self.status_label.setText(f"Falhou: {texto}")
            QMessageBox.warning(
                self,
                "Criar Encomenda IMOS",
                f"{texto}\n\nNada ficou criado: a operação foi revertida.",
            )
            self._recarregar()
            return

        self._criada = True
        self._encomenda_criada = next(
            (no for no in criados if no.tipo == IMOS_TIPO_ENCOMENDA), None
        )
        abrir = self.abrir_ix_cad_check.isChecked() and self._encomenda_criada is not None
        detalhe = "\n".join(_linha_criado(no) for no in criados)
        autor = getattr(app_session.current_user, "nome", "") or getattr(
            app_session.current_user, "username", ""
        )
        por_quem = f" por {autor}" if autor else ""
        self.status_label.setText(f"Encomenda criada no iMos{por_quem}.")
        seguinte = (
            "\n\nA seguir o Martelo abre a obra no iX CAD e grava-a: acompanhe "
            "na linha de estado da Produção."
            if abrir
            else ""
        )
        QMessageBox.information(
            self,
            "Criar Encomenda IMOS",
            f"Criado no iMos{por_quem}:\n\n"
            + detalhe
            + "\n\nFicou registado na base de dados do Martelo quem criou e "
            "quando: se alguém tentar criar esta encomenda outra vez, o "
            "Martelo avisa."
            "\n\nNo iX Organizer prima ↻ para a árvore refrescar."
            + seguinte,
        )
        if abrir:
            # O iX CAD pode demorar a arrancar: a espera fica na Produção, que
            # continua aberta; o diálogo fecha-se já.
            self._abrir_a_seguir = True
            self.accept()
            return
        self._recarregar()

    def keyPressEvent(self, event) -> None:  # noqa: N802 (API do Qt)
        """Enter no diálogo não pode disparar a criação por engano."""
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            event.ignore()
            return
        super().keyPressEvent(event)
