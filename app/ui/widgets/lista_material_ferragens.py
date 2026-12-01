"""Lista Material Integrada — janelas do separador Ferragens (5.ª ronda de pedidos do Paulo,
30-11-2026): procurar no catálogo (Matérias-Primas do Martelo e PHC), as listas de ferragens
de cada utilizador («enviar 2 réguas extra», «tampas autocolantes»…) e a ferragem por artigo
(com o PDF para a produção).

Só Qt; as consultas estão em :mod:`app.services.lista_material_integrada_service`.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QHeaderView,
    QInputDialog, QLabel, QLineEdit, QListWidget, QMessageBox, QPushButton, QSplitter,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from app.services import lista_material_integrada_service as lmi


def _estilo_listas(widget) -> None:
    try:
        from app.ui import tema  # noqa: PLC0415

        widget.setStyleSheet(tema.ESTILO_LISTAS)
    except Exception:  # pragma: no cover - sem tema
        pass


# ---------------------------------------------------------------------------
# Procurar no catálogo (Matérias-Primas do Martelo e PHC)
# ---------------------------------------------------------------------------

class CatalogoFerragensDialog(QDialog):
    """Procura uma ferragem nas Matérias-Primas do Martelo e no PHC (só leitura) para a
    acrescentar à lista. ``procurar(termo)`` devolve [{origem, ref_phc, descricao, un, preco}]."""

    COLUNAS = ("Origem", "Ref PHC", "Descrição", "UN", "Preço")

    def __init__(self, procurar: Callable[[str], list[dict]], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Acrescentar ferragem do catálogo")
        self.resize(900, 560)
        self._procurar = procurar
        self._resultados: list[dict] = []
        layout = QVBoxLayout(self)
        linha = QHBoxLayout()
        self.termo = QLineEdit()
        self.termo.setClearButtonEnabled(True)
        self.termo.setPlaceholderText("Ref PHC ou parte da descrição (ex.: FF01295, corrediça 450)…")
        self.termo.setToolTip("Escreva e carregue em Enter: procura nas Matérias-Primas do Martelo "
                              "e no PHC (só leitura).")
        procurar_btn = QPushButton("Procurar")
        procurar_btn.setToolTip("Procurar nas Matérias-Primas e no PHC.")
        linha.addWidget(self.termo, 1)
        linha.addWidget(procurar_btn)
        layout.addLayout(linha)
        self.tabela = QTableWidget(0, len(self.COLUNAS))
        self.tabela.setHorizontalHeaderLabels(list(self.COLUNAS))
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.tabela.setToolTip("Escolha uma ou mais linhas (Ctrl+clique) e carregue em Acrescentar.")
        self.tabela.doubleClicked.connect(lambda _i: self.accept())
        layout.addWidget(self.tabela, 1)
        linha_qt = QHBoxLayout()
        linha_qt.addWidget(QLabel("Quantidade:"))
        self.qt = QLineEdit("1")
        self.qt.setMaximumWidth(80)
        self.qt.setToolTip("Quantidade de cada ferragem escolhida (pode escrever contas: 2*4).")
        linha_qt.addWidget(self.qt)
        linha_qt.addStretch(1)
        layout.addLayout(linha_qt)
        caixa = QDialogButtonBox()
        ok = caixa.addButton("Acrescentar", QDialogButtonBox.ButtonRole.AcceptRole)
        ok.setToolTip("Acrescentar as linhas escolhidas à lista de ferragens desta obra.")
        cancelar = caixa.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Fechar sem acrescentar.")
        # Enter no campo de pesquisa só procura (não acrescenta logo; o Paulo, 30-11).
        for b in (ok, cancelar, procurar_btn):
            b.setAutoDefault(False)
            b.setDefault(False)
        caixa.accepted.connect(self._aceitar)
        caixa.rejected.connect(self.reject)
        layout.addWidget(caixa)
        self.status_label = QLabel("Se não encontrar, feche e use «Linha livre» (escreve tudo à mão).")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        procurar_btn.clicked.connect(self._correr)

    def _correr(self) -> None:
        termo = self.termo.text().strip()
        if len(termo) < 2:
            self.status_label.setText("Escreva pelo menos 2 letras.")
            return
        try:
            self._resultados = self._procurar(termo)
        except Exception as erro:  # base, PHC
            self.status_label.setText(f"Não foi possível procurar: {erro}")
            return
        self.tabela.setRowCount(len(self._resultados))
        for r, linha in enumerate(self._resultados):
            preco = linha.get("preco") or 0
            for c, texto in enumerate((linha.get("origem", ""), linha.get("ref_phc", ""),
                                       linha.get("descricao", ""), linha.get("un", ""),
                                       lmi.texto_euros(preco))):
                item = QTableWidgetItem(str(texto))
                item.setToolTip(str(texto))
                self.tabela.setItem(r, c, item)
        self.tabela.resizeColumnsToContents()
        self.status_label.setText(f"{len(self._resultados)} resultado(s). Escolha e carregue em "
                                  "Acrescentar.")

    def keyPressEvent(self, evento) -> None:  # noqa: N802
        if evento.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            foco = self.focusWidget()
            if foco is self.termo:
                self._correr()
            elif foco is self.tabela and self.escolhidos():
                self.accept()
            return
        super().keyPressEvent(evento)

    def _aceitar(self) -> None:
        if not self.escolhidos():
            self.status_label.setText("Escolha primeiro uma ou mais linhas dos resultados.")
            return
        self.accept()

    def escolhidos(self) -> list[dict]:
        linhas = sorted({i.row() for i in self.tabela.selectedIndexes()})
        return [self._resultados[r] for r in linhas if r < len(self._resultados)]

    def quantidade(self) -> float:
        return lmi._f(lmi.avaliar(self.qt.text())) or 1.0


# ---------------------------------------------------------------------------
# As minhas listas de ferragens (preferências de cada utilizador)
# ---------------------------------------------------------------------------

PASTA_IMAGENS_PADRAO = (r"\\SERVER_LE\_Lanca_Encanto\LancaEncanto\Dep._Orcamentos"
                        r"\Base_Dados_Orcamento\Minhas_Imagens_Lista_Ferragens")
CHAVE_PASTA_IMAGENS = "pasta_imagens_lista_ferragens"


def _nome_pasta(texto: str) -> str:
    import re  # noqa: PLC0415

    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(texto or "")).strip("_") or "SEM_NOME"


class ListasFerragensDialog(QDialog):
    """As listas de ferragens de cada um (ex.: «Cozinha — enviar sempre»): cada lista é como
    uma pasta com os acessórios dentro. Criar, mudar o nome, tirar listas; linhas com imagem
    (duplo clique na imagem escolhe o ficheiro, Ctrl+V cola uma imagem copiada da Internet);
    colunas que se arrastam e se escondem (botão direito no título).

    As imagens ficam em ``pasta_imagens/<utilizador>/<lista>/`` (a pasta é a das Definições
    do Martelo, «pasta_imagens_lista_ferragens»); pode escolher imagens de outros
    utilizadores, que ficam onde estão."""

    # 01-12-2026 (o Paulo): mais colunas. Só as que a lista de ferragens da obra tem é que
    # passam para a obra (material e endereço web ficam só aqui).
    COLUNAS = (("imagem", "Imagem"), ("descricao", "Descrição"), ("ref_phc", "Ref PHC"),
               ("qt", "Qt"), ("un", "UN"), ("cor", "Cor"), ("comp", "Comp"), ("larg", "Larg"),
               ("esp", "Esp"), ("material", "Material"), ("fornecedor", "Fornecedor"),
               ("ref_fornecedor", "Ref Fornecedor"), ("preco", "Preço €"),
               ("link", "Endereço web"), ("obs", "Notas"), ("origem", "Origem"))
    COL_IMAGEM, COL_MARCA = 0, 1
    NUMEROS = {"qt", "comp", "larg", "esp", "preco"}
    SO_LEITURA = {"imagem", "origem"}

    def __init__(self, listas: dict, parent=None, novas_linhas: list[dict] | None = None, *,
                 pasta_imagens: str | Path | None = None, utilizador: str = "",
                 estado_colunas: dict | None = None,
                 procurar: Callable[[str], list[dict]] | None = None,
                 listas_colegas: Callable[[], dict] | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("As minhas listas de ferragens (só para si)")
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.resize(1450, 820)
        self._tamanho_do_ecra()
        self.listas: dict[str, list[dict]] = copy.deepcopy(listas or {})
        self._procurar = procurar
        self._listas_colegas = listas_colegas
        self.pasta_imagens = Path(pasta_imagens) if pasta_imagens else None
        self.utilizador = _nome_pasta(utilizador or "utilizador")
        self.estado_colunas = dict(estado_colunas or {})
        self._atual = ""
        self._a_encher = False
        layout = QVBoxLayout(self)
        explica = QLabel(
            "Ferragens e materiais que a produção costuma mandar e que não estão desenhados no "
            "iMos (réguas extra, ripa de apoio, tampas autocolantes…). Cada lista é como uma pasta "
            "com os acessórios dentro. Marque as linhas (caixa na Descrição) e carregue em «Pôr as "
            "marcadas na obra». Imagem: duplo clique na célula (abre a sua pasta) ou Ctrl+V para "
            "colar uma imagem copiada. «Procurar no PHC…» traz a Ref do PHC (fica fixa; a "
            "descrição pode mudar) e «Das listas dos colegas…» copia linhas de outros. "
            "Botão direito na tabela ou no título das colunas: mais opções."
        )
        explica.setWordWrap(True)
        layout.addWidget(explica)
        divisao = QSplitter(Qt.Orientation.Horizontal)
        esquerda = QWidget()
        ve = QVBoxLayout(esquerda)
        ve.addWidget(QLabel("<b>Listas</b>"))
        self.nomes = QListWidget()
        _estilo_listas(self.nomes)
        self.nomes.setToolTip("Escolha a lista para ver os acessórios dela.")
        ve.addWidget(self.nomes, 1)
        botoes = QHBoxLayout()
        for texto, dica, funcao, icone in (
            ("Nova…", "Criar uma lista nova (pede o nome). As linhas escrevem-se à direita.",
             self._nova, ""),
            ("Renomear…", "Mudar o nome da lista escolhida (as linhas ficam iguais).",
             self._renomear, ""),
            ("Remover", "Remover a lista escolhida das suas listas, com todas as linhas dela "
             "(pede confirmação; as imagens ficam na pasta).", self._tirar, ""),
        ):
            botoes.addWidget(self._botao(texto, dica, funcao, icone))
        ve.addLayout(botoes)
        divisao.addWidget(esquerda)
        direita = QWidget()
        vd = QVBoxLayout(direita)
        self.titulo = QLabel()
        vd.addWidget(self.titulo)
        self.tabela = QTableWidget(0, len(self.COLUNAS))
        self.tabela.setHorizontalHeaderLabels([t for _c, t in self.COLUNAS])
        self.tabela.setIconSize(QSize(64, 48))
        self.tabela.verticalHeader().setDefaultSectionSize(54)
        cabecalho = self.tabela.horizontalHeader()
        cabecalho.setSectionsMovable(True)
        cabecalho.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        cabecalho.setStretchLastSection(False)
        cabecalho.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        cabecalho.customContextMenuRequested.connect(self._menu_titulos)
        cabecalho.setToolTip("Arraste o título para mudar a coluna de sítio; arraste a divisória "
                             "entre títulos para a alargar ou estreitar; botão direito para "
                             "mostrar ou esconder colunas.")
        for campo, largura in self.LARGURAS.items():
            self.tabela.setColumnWidth(self._col(campo), largura)
        self.tabela.setToolTip("Duplo clique para escrever (na Imagem: escolher o ficheiro). Ctrl+V "
                               "numa célula da Imagem cola a imagem copiada. A caixa da Descrição "
                               "marca a linha para pôr na obra. Botão direito: mais opções.")
        self.tabela.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabela.customContextMenuRequested.connect(self._menu_tabela)
        self.tabela.itemChanged.connect(self._celula_mudou)
        self.tabela.cellDoubleClicked.connect(self._duplo_clique)
        vd.addWidget(self.tabela, 1)
        linhas = QHBoxLayout()
        for texto, dica, funcao, icone in (
            ("Inserir linha", "Inserir uma linha vazia no fim desta lista (escreve tudo à mão; "
             "para inserir no meio, botão direito numa linha).", lambda: self._mais_linha(), ""),
            ("Procurar no PHC…", "Procurar a ferragem no PHC (e nas Matérias-Primas do Martelo) e "
             "acrescentá-la a esta lista. A Ref PHC fica fixa; a descrição pode mudar.",
             lambda: self._do_catalogo(), ""),
            ("Das listas dos colegas…", "Ver as listas dos outros utilizadores e copiar linhas "
             "para esta lista (as deles não mudam).", lambda: self._dos_colegas(), "nav_clientes"),
            ("Imagem…", "Escolher o ficheiro da imagem da linha escolhida (abre a sua pasta de "
             "imagens).", self._imagem, "pasta_abrir"),
            ("Colar imagem", "Colar a imagem copiada (ex.: recortada da Internet) na linha "
             "escolhida; fica gravada na sua pasta de imagens.", self._colar_imagem,
             "acao_importar"),
            ("Remover linha", "Remover desta lista as linhas escolhidas (a obra não muda).",
             self._tirar_linha, ""),
            ("Marcar todas", "Marcar todas as linhas desta lista para pôr na obra.",
             lambda: self._marcar(True), "check_indicator_checked"),
            ("Desmarcar", "Desmarcar todas as linhas desta lista.", lambda: self._marcar(False),
             "acao_limpar"),
        ):
            linhas.addWidget(self._botao(texto, dica, funcao, icone))
        linhas.addStretch(1)
        vd.addLayout(linhas)
        divisao.addWidget(direita)
        divisao.setSizes([280, 1150])
        layout.addWidget(divisao, 1)
        caixa = QDialogButtonBox()
        por = caixa.addButton("Pôr as marcadas na obra", QDialogButtonBox.ButtonRole.AcceptRole)
        por.setToolTip("Gravar as listas e acrescentar as linhas marcadas às ferragens desta obra "
                       "(só passam as colunas que a lista de ferragens tem).")
        gravar = caixa.addButton("Só gravar as listas", QDialogButtonBox.ButtonRole.ApplyRole)
        gravar.setToolTip("Gravar as listas sem pôr nada na obra.")
        cancelar = caixa.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Fechar sem gravar nada (o que mudou nas listas perde-se).")
        for b, icone in ((por, "lista_material_integrada"), (gravar, "acao_guardar"),
                         (cancelar, "acao_voltar")):
            b.setAutoDefault(False)
            self._por_icone(b, icone)
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)
        self.so_gravar = False
        gravar.clicked.connect(self._so_gravar)
        layout.addWidget(caixa)
        self.status_label = QLabel(
            "As listas ficam nas suas preferências (servem para todas as obras); as imagens na "
            f"pasta {self._pasta_do_utilizador() or '(sem pasta nas Definições)'}.")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        from PySide6.QtGui import QKeySequence, QShortcut  # noqa: PLC0415

        atalho = QShortcut(QKeySequence.StandardKey.Paste, self.tabela)
        atalho.setContext(Qt.ShortcutContext.WidgetShortcut)
        atalho.activated.connect(self._colar)
        self._aplicar_estado_colunas()
        self.nomes.currentTextChanged.connect(self._mostrar)
        if novas_linhas:
            self._nova(novas_linhas)
        self._encher_nomes()

    #: Larguras iniciais (pixels); todas se ajustam arrastando a divisória do título.
    LARGURAS = {"imagem": 80, "descricao": 340, "ref_phc": 110, "qt": 50, "un": 50,
                "cor": 100, "comp": 70, "larg": 70, "esp": 60, "material": 120,
                "fornecedor": 160, "ref_fornecedor": 120, "preco": 80, "link": 160,
                "obs": 200, "origem": 160}

    def _col(self, campo: str) -> int:
        return [c for c, _t in self.COLUNAS].index(campo)

    def _tamanho_do_ecra(self) -> None:
        """Abre grande (92% do ecrã), para se ver mais conteúdo."""
        ecra = self.screen() if hasattr(self, "screen") else None
        if ecra is None:
            return
        area = ecra.availableGeometry()
        largura = max(self.width(), int(area.width() * 0.92))
        altura = max(self.height(), int(area.height() * 0.92))
        self.resize(min(largura, area.width()), min(altura, area.height()))

    @staticmethod
    def _por_icone(botao, nome: str = "") -> None:
        try:
            from app.ui import icones  # noqa: PLC0415

            if nome:
                botao.setIcon(icones.icone(nome))
            else:
                icones.decorar_botoes(botao)
        except Exception:  # pragma: no cover - sem ícones
            pass

    def _botao(self, texto: str, dica: str, funcao, icone: str = "") -> QPushButton:
        b = QPushButton(texto)
        b.setToolTip(dica)
        b.setAutoDefault(False)
        b.clicked.connect(funcao)
        self._por_icone(b, icone)
        return b

    # ---- pastas das imagens ----
    def _pasta_do_utilizador(self, lista: str = "") -> Path | None:
        if self.pasta_imagens is None:
            return None
        pasta = self.pasta_imagens / self.utilizador
        return pasta / _nome_pasta(lista) if lista else pasta

    # ---- colunas ----
    def _aplicar_estado_colunas(self) -> None:
        cabecalho = self.tabela.horizontalHeader()
        ordem = self.estado_colunas.get("ordem") or []
        campos = [c for c, _t in self.COLUNAS]
        for destino, campo in enumerate(c for c in ordem if c in campos):
            logico = campos.index(campo)
            cabecalho.moveSection(cabecalho.visualIndex(logico), destino)
        for campo in self.estado_colunas.get("ocultas") or []:
            if campo in campos and campos.index(campo) != self.COL_MARCA:
                self.tabela.setColumnHidden(campos.index(campo), True)
        for campo, largura in (self.estado_colunas.get("larguras") or {}).items():
            if campo in campos and isinstance(largura, int) and 20 <= largura <= 2000:
                self.tabela.setColumnWidth(campos.index(campo), largura)

    def _guardar_estado_colunas(self) -> None:
        cabecalho = self.tabela.horizontalHeader()
        campos = [c for c, _t in self.COLUNAS]
        self.estado_colunas = {
            "ordem": [campos[cabecalho.logicalIndex(v)] for v in range(len(campos))],
            "ocultas": [c for k, c in enumerate(campos) if self.tabela.isColumnHidden(k)],
            "larguras": {c: self.tabela.columnWidth(k) for k, c in enumerate(campos)
                         if not self.tabela.isColumnHidden(k)},
        }

    def _menu_titulos(self, posicao) -> None:
        from PySide6.QtWidgets import QMenu  # noqa: PLC0415

        menu = QMenu(self)
        for k, (_campo, titulo) in enumerate(self.COLUNAS):
            acao = menu.addAction(titulo)
            acao.setCheckable(True)
            acao.setChecked(not self.tabela.isColumnHidden(k))
            acao.setEnabled(k != self.COL_MARCA)
            acao.toggled.connect(lambda marcada, col=k: self.tabela.setColumnHidden(col, not marcada))
        menu.addSeparator()
        menu.addAction("Mostrar todas e repor a ordem", self._repor_colunas)
        menu.exec(self.tabela.horizontalHeader().mapToGlobal(posicao))

    def _repor_colunas(self) -> None:
        cabecalho = self.tabela.horizontalHeader()
        for k in range(len(self.COLUNAS)):
            self.tabela.setColumnHidden(k, False)
            cabecalho.moveSection(cabecalho.visualIndex(k), k)

    # ---- listas ----
    def _encher_nomes(self, escolher: str = "") -> None:
        self.nomes.blockSignals(True)
        self.nomes.clear()
        self.nomes.addItems(sorted(self.listas, key=str.casefold))
        self.nomes.blockSignals(False)
        alvo = escolher or self._atual or (self.nomes.item(0).text() if self.nomes.count() else "")
        encontrados = self.nomes.findItems(alvo, Qt.MatchFlag.MatchExactly) if alvo else []
        if encontrados:
            self.nomes.setCurrentItem(encontrados[0])
        self._mostrar(alvo if encontrados else "")

    def _nova(self, linhas: list[dict] | bool | None = None) -> None:
        nome, ok = QInputDialog.getText(self, "Lista nova", "Nome da lista:")
        nome = nome.strip()
        if not ok or not nome:
            return
        self.listas.setdefault(nome, [])
        if isinstance(linhas, list):
            self.listas[nome] += [dict(l) for l in linhas]
        self._atual = nome
        self._encher_nomes(nome)

    def _renomear(self) -> None:
        if not self._atual:
            return
        nome, ok = QInputDialog.getText(self, "Renomear lista", "Nome novo:", text=self._atual)
        nome = nome.strip()
        if ok and nome and nome != self._atual:
            self.listas[nome] = self.listas.pop(self._atual)
            self._atual = nome
            self._encher_nomes(nome)

    def _tirar(self) -> None:
        if not self._atual:
            return
        if QMessageBox.question(self, "Remover lista", f"Remover a lista «{self._atual}» das suas "
                                "listas? (As imagens ficam na pasta.)") != QMessageBox.StandardButton.Yes:
            return
        self.listas.pop(self._atual, None)
        self._atual = ""
        self._encher_nomes()

    # ---- linhas ----
    def _mostrar(self, nome: str) -> None:
        from PySide6.QtGui import QIcon  # noqa: PLC0415

        marcadas = self._linhas_marcadas() if nome == self._atual else set()
        self._atual = nome or ""
        linhas = self.listas.get(self._atual, [])
        self._a_encher = True
        self.tabela.setRowCount(len(linhas))
        for r, linha in enumerate(linhas):
            for c, (campo, _t) in enumerate(self.COLUNAS):
                valor = linha.get(campo, "")
                if campo == "imagem":
                    item = QTableWidgetItem()
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    if valor and Path(valor).is_file():
                        item.setIcon(QIcon(str(valor)))
                        item.setToolTip(str(valor))
                    else:
                        item.setText("(duplo clique)" if not valor else "(não encontrada)")
                        item.setToolTip(str(valor) or "Duplo clique escolhe a imagem; Ctrl+V cola.")
                else:
                    if campo == "preco":
                        texto = lmi.texto_euros(valor)   # «12,50 €» (o Paulo, 01-12-2026)
                    else:
                        texto = f"{valor:g}" if isinstance(valor, float) else str(valor or "")
                    item = QTableWidgetItem(texto)
                    if campo in self.SO_LEITURA or (campo == "ref_phc" and lmi.ref_fixa(linha)):
                        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                        item.setBackground(QBrush(QColor("#ECEFF1")))
                        item.setToolTip(
                            "Ref do PHC: não se muda (é ela que conta para o PHC). A descrição "
                            "pode mudar." if campo == "ref_phc" else
                            "De onde veio a linha (PHC, Matérias-Primas, lista de um colega).")
                    elif campo == "link" and texto:
                        item.setToolTip(f"{texto}\n(botão direito › Abrir o endereço web)")
                    elif texto:
                        item.setToolTip(texto)
                if c == self.COL_MARCA:
                    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                    item.setCheckState(Qt.CheckState.Checked if r in marcadas
                                       else Qt.CheckState.Unchecked)
                self.tabela.setItem(r, c, item)
        self._a_encher = False
        self.titulo.setText(f"<b>{self._atual or '(sem lista)'}</b> · {len(linhas)} linha(s)")

    def _linhas_marcadas(self) -> set[int]:
        return {r for r in range(self.tabela.rowCount())
                if self.tabela.item(r, self.COL_MARCA) is not None
                and self.tabela.item(r, self.COL_MARCA).checkState() == Qt.CheckState.Checked}

    def _celula_mudou(self, item: QTableWidgetItem) -> None:
        if self._a_encher or not self._atual:
            return
        linhas = self.listas[self._atual]
        if item.row() >= len(linhas):
            return
        campo = self.COLUNAS[item.column()][0]
        if campo in self.SO_LEITURA or (campo == "ref_phc" and lmi.ref_fixa(linhas[item.row()])):
            return
        texto = item.text().strip()
        if campo == "qt":
            linhas[item.row()][campo] = lmi._f(lmi.avaliar(texto)) or 1.0
        elif campo == "preco":
            # Aceita «12,50 €» e não arredonda (o avaliar dava 0 com o «€»).
            numero = lmi.ler_numero(texto)
            linhas[item.row()][campo] = numero if texto and numero is not None else ""
            self._a_encher = True
            item.setText(lmi.texto_euros(linhas[item.row()][campo]))
            self._a_encher = False
        elif campo in self.NUMEROS:
            linhas[item.row()][campo] = lmi.avaliar(texto) if texto else ""
        else:
            linhas[item.row()][campo] = texto

    def _mais_linha(self, depois: int | None = None, copia: dict | None = None) -> None:
        if not self._atual:
            self.status_label.setText("Crie ou escolha primeiro uma lista.")
            return
        nova = dict(copia) if copia else lmi.linha_minha_lista()
        linhas = self.listas[self._atual]
        posicao = len(linhas) if depois is None else depois + 1
        linhas.insert(posicao, nova)
        self._mostrar(self._atual)
        self.tabela.setCurrentCell(posicao, self.COL_MARCA)
        if not copia:
            self.tabela.editItem(self.tabela.item(posicao, self.COL_MARCA))

    def _duplo_clique(self, r: int, c: int) -> None:
        if c == self.COL_IMAGEM:
            self._imagem(r)

    def _nome_imagem(self, r: int) -> str:
        linha = self.listas[self._atual][r]
        return linha.get("ref_phc") or linha.get("descricao") or f"linha_{r + 1}"

    def _imagem(self, r: int | None = None) -> None:
        r = self.tabela.currentRow() if r is None or isinstance(r, bool) else r
        if not self._atual or r < 0 or r >= len(self.listas.get(self._atual, [])):
            return
        pasta = self._pasta_do_utilizador(self._atual)
        inicio = ""
        if pasta is not None:
            try:
                pasta.mkdir(parents=True, exist_ok=True)
                inicio = str(pasta)
            except OSError:
                inicio = str(self.pasta_imagens) if self.pasta_imagens else ""
        ficheiro, _ = QFileDialog.getOpenFileName(
            self, "Imagem da ferragem (a sua pasta; pode ir às pastas dos colegas)", inicio,
            "Imagens (*.jpg *.jpeg *.png *.bmp)")
        if not ficheiro:
            return
        caminho = Path(ficheiro)
        if pasta is not None and self.pasta_imagens not in caminho.parents:
            # Imagem de fora da pasta partilhada: copia-se para a pasta do utilizador.
            import shutil  # noqa: PLC0415

            try:
                destino = pasta / (_nome_pasta(self._nome_imagem(r)) + caminho.suffix.lower())
                if destino.exists():
                    from app.services.lista_material_integrada_export import guardar_antigo  # noqa: PLC0415

                    guardar_antigo(destino)
                shutil.copyfile(caminho, destino)
                caminho = destino
            except OSError as erro:
                self.status_label.setText(f"Não foi possível copiar para a pasta de imagens: {erro}")
        self.listas[self._atual][r]["imagem"] = str(caminho)
        self._mostrar(self._atual)
        self.status_label.setText(f"Imagem: {caminho}")

    def _colar_imagem(self, r: int | None = None) -> bool:
        from app.ui.widgets.lista_material_ferramentas import (  # noqa: PLC0415
            guardar_imagem_da_area_de_transferencia,
        )

        r = self.tabela.currentRow() if r is None or isinstance(r, bool) else r
        if not self._atual or r < 0 or r >= len(self.listas.get(self._atual, [])):
            self.status_label.setText("Escolha primeiro a linha onde colar a imagem.")
            return False
        pasta = self._pasta_do_utilizador(self._atual)
        if pasta is None:
            self.status_label.setText("Falta a pasta das imagens nas Definições do Martelo "
                                      f"({CHAVE_PASTA_IMAGENS}).")
            return False
        try:
            destino = guardar_imagem_da_area_de_transferencia(pasta, self._nome_imagem(r))
        except OSError as erro:
            self.status_label.setText(f"Não foi possível gravar a imagem: {erro}")
            return False
        if destino is None:
            self.status_label.setText("Não há nenhuma imagem copiada (copie a imagem e volte a "
                                      "colar).")
            return False
        self.listas[self._atual][r]["imagem"] = str(destino)
        self._mostrar(self._atual)
        self.status_label.setText(f"Imagem colada e gravada em {destino}")
        return True

    def _colar(self) -> None:
        """Ctrl+V: na coluna da imagem cola a imagem; nas outras, o texto copiado."""
        r, c = self.tabela.currentRow(), self.tabela.currentColumn()
        if r < 0:
            return
        if c == self.COL_IMAGEM:
            self._colar_imagem(r)
            return
        from PySide6.QtGui import QGuiApplication  # noqa: PLC0415

        texto = QGuiApplication.clipboard().text().split("\n")[0].split("\t")[0].strip()
        item = self.tabela.item(r, c)
        if item is not None and texto and item.flags() & Qt.ItemFlag.ItemIsEditable:
            item.setText(texto)

    # ---- PHC e listas dos colegas (o Paulo, 01-12-2026) ----
    def _acrescentar(self, linhas: list[dict], depois: int | None = None) -> None:
        if not self._atual:
            self.status_label.setText("Crie ou escolha primeiro uma lista.")
            return
        destino = self.listas[self._atual]
        posicao = len(destino) if depois is None else depois + 1
        destino[posicao:posicao] = linhas
        self._mostrar(self._atual)
        if linhas:
            self.tabela.setCurrentCell(posicao, self.COL_MARCA)

    def _do_catalogo(self, depois: int | None = None) -> None:
        if not self._atual:
            self.status_label.setText("Crie ou escolha primeiro uma lista.")
            return
        if self._procurar is None:
            self.status_label.setText("A pesquisa no PHC não está disponível aqui.")
            return
        janela = CatalogoFerragensDialog(self._procurar, self)
        janela.setWindowTitle(f"Procurar no PHC e acrescentar à lista «{self._atual}»")
        if janela.exec() != QDialog.DialogCode.Accepted:
            return
        qt = janela.quantidade()
        novas = []
        for resultado in janela.escolhidos():
            linha = lmi.linha_do_catalogo(resultado)
            linha["qt"] = qt
            novas.append(linha)
        self._acrescentar(novas, depois)
        self.status_label.setText(
            f"{len(novas)} linha(s) do catálogo acrescentada(s). A Ref PHC fica fixa (cinzento); "
            "a descrição pode mudar com duplo clique.")

    def _dos_colegas(self, depois: int | None = None) -> None:
        if not self._atual:
            self.status_label.setText("Crie ou escolha primeiro uma lista.")
            return
        if self._listas_colegas is None:
            self.status_label.setText("As listas dos colegas não estão disponíveis aqui.")
            return
        try:
            colegas = self._listas_colegas()
        except Exception as erro:  # base de dados
            self.status_label.setText(f"Não foi possível ler as listas dos colegas: {erro}")
            return
        if not colegas:
            self.status_label.setText("Os colegas ainda não têm listas de ferragens.")
            return
        janela = ListasColegasDialog(colegas, self._atual, self)
        if janela.exec() != QDialog.DialogCode.Accepted:
            return
        novas = janela.escolhidas()
        self._acrescentar(novas, depois)
        self.status_label.setText(f"{len(novas)} linha(s) copiada(s) das listas dos colegas.")

    def _abrir_link(self, linha: dict | None) -> None:
        from PySide6.QtCore import QUrl  # noqa: PLC0415
        from PySide6.QtGui import QDesktopServices  # noqa: PLC0415

        endereco = str((linha or {}).get("link") or "").strip()
        if endereco:
            if "://" not in endereco:
                endereco = "https://" + endereco
            QDesktopServices.openUrl(QUrl(endereco))

    def _tirar_linha(self) -> None:
        if not self._atual:
            return
        for r in sorted({i.row() for i in self.tabela.selectedIndexes()}, reverse=True):
            if r < len(self.listas[self._atual]):
                del self.listas[self._atual][r]
        self._mostrar(self._atual)

    def _mover(self, passo: int) -> None:
        r = self.tabela.currentRow()
        linhas = self.listas.get(self._atual, [])
        alvo = r + passo
        if 0 <= r < len(linhas) and 0 <= alvo < len(linhas):
            linhas[r], linhas[alvo] = linhas[alvo], linhas[r]
            self._mostrar(self._atual)
            self.tabela.setCurrentCell(alvo, self.COL_MARCA)

    def _menu_tabela(self, posicao) -> None:
        from PySide6.QtWidgets import QMenu  # noqa: PLC0415

        r = self.tabela.rowAt(posicao.y())
        tem = 0 <= r < len(self.listas.get(self._atual, []))
        if tem:
            self.tabela.setCurrentCell(r, max(self.tabela.columnAt(posicao.x()), 0))
        linha = self.listas[self._atual][r] if tem else None
        menu = QMenu(self)
        menu.setToolTipsVisible(True)
        menu.addAction("Inserir linha abaixo", lambda: self._mais_linha(r if tem else None)) \
            .setEnabled(bool(self._atual))
        menu.addAction("Duplicar linha", lambda: self._mais_linha(r, dict(linha or {}))) \
            .setEnabled(tem)
        menu.addAction("Procurar no PHC e inserir abaixo…",
                       lambda: self._do_catalogo(r if tem else None)).setEnabled(bool(self._atual))
        menu.addAction("Inserir das listas dos colegas…",
                       lambda: self._dos_colegas(r if tem else None)).setEnabled(bool(self._atual))
        menu.addAction("Abrir o endereço web", lambda: self._abrir_link(linha)).setEnabled(
            tem and bool((linha or {}).get("link")))
        menu.addAction("Remover linha(s)", self._tirar_linha).setEnabled(tem)
        menu.addSeparator()
        menu.addAction("Escolher imagem…", lambda: self._imagem(r)).setEnabled(tem)
        menu.addAction("Colar imagem\tCtrl+V", lambda: self._colar_imagem(r)).setEnabled(tem)

        def tirar_imagem():
            linha["imagem"] = ""
            self._mostrar(self._atual)

        menu.addAction("Remover a imagem", tirar_imagem).setEnabled(tem and bool((linha or {}).get("imagem")))
        menu.addSeparator()
        menu.addAction("Subir", lambda: self._mover(-1)).setEnabled(tem and r > 0)
        menu.addAction("Descer", lambda: self._mover(1)).setEnabled(
            tem and r < len(self.listas.get(self._atual, [])) - 1)
        menu.addSeparator()
        menu.addAction("Marcar todas", lambda: self._marcar(True))
        menu.addAction("Desmarcar todas", lambda: self._marcar(False))
        menu.exec(self.tabela.viewport().mapToGlobal(posicao))

    def _marcar(self, marcar: bool) -> None:
        for r in range(self.tabela.rowCount()):
            self.tabela.item(r, self.COL_MARCA).setCheckState(
                Qt.CheckState.Checked if marcar else Qt.CheckState.Unchecked)

    def _so_gravar(self) -> None:
        self.so_gravar = True
        self.accept()

    def accept(self) -> None:  # noqa: D102
        self._guardar_estado_colunas()
        super().accept()

    def marcadas(self) -> list[dict]:
        if self.so_gravar or not self._atual:
            return []
        linhas = self.listas.get(self._atual, [])
        return [dict(linhas[r]) for r in sorted(self._linhas_marcadas()) if r < len(linhas)]


class ListasColegasDialog(QDialog):
    """As listas de ferragens dos outros utilizadores (só leitura): marcar linhas (ou uma
    lista inteira) e copiá-las para a minha lista."""

    def __init__(self, colegas: dict[str, dict[str, list]], destino: str, parent=None) -> None:
        from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem  # noqa: PLC0415

        super().__init__(parent)
        self.setWindowTitle(f"Listas dos colegas → copiar para «{destino}»")
        self.resize(1000, 640)
        layout = QVBoxLayout(self)
        explica = QLabel("Marque as linhas a copiar (marcar uma lista marca as linhas todas). As "
                         "listas dos colegas não mudam; as linhas copiadas ficam na sua lista e "
                         "pode mudá-las à vontade.")
        explica.setWordWrap(True)
        layout.addWidget(explica)
        self.pesquisa = QLineEdit()
        self.pesquisa.setClearButtonEnabled(True)
        self.pesquisa.setPlaceholderText("Pesquisar (descrição, Ref PHC, notas)…")
        self.pesquisa.setToolTip("Mostra só as linhas com este texto.")
        layout.addWidget(self.pesquisa)
        self.arvore = QTreeWidget()
        self.arvore.setHeaderLabels(["Colega / lista / descrição", "Ref PHC", "Qt", "UN", "Cor",
                                     "Notas"])
        self.arvore.setToolTip("Marque as linhas a copiar para a sua lista.")
        self.arvore.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        _estilo_listas(self.arvore)
        self._linhas: list[tuple[QTreeWidgetItem, dict, str]] = []
        for colega in sorted(colegas, key=str.casefold):
            pai = QTreeWidgetItem([colega])
            pai.setFlags(pai.flags() | Qt.ItemFlag.ItemIsAutoTristate
                         | Qt.ItemFlag.ItemIsUserCheckable)
            pai.setCheckState(0, Qt.CheckState.Unchecked)
            self.arvore.addTopLevelItem(pai)
            for nome in sorted(colegas[colega], key=str.casefold):
                lista = QTreeWidgetItem([nome])
                lista.setFlags(lista.flags() | Qt.ItemFlag.ItemIsAutoTristate
                               | Qt.ItemFlag.ItemIsUserCheckable)
                lista.setCheckState(0, Qt.CheckState.Unchecked)
                pai.addChild(lista)
                for linha in colegas[colega][nome]:
                    if not isinstance(linha, dict):
                        continue
                    qt = lmi._f(linha.get("qt")) or 1
                    filho = QTreeWidgetItem([str(linha.get("descricao") or ""),
                                             str(linha.get("ref_phc") or ""), f"{qt:g}",
                                             str(linha.get("un") or "UN"),
                                             str(linha.get("cor") or ""),
                                             str(linha.get("obs") or "")])
                    filho.setFlags(filho.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                    filho.setCheckState(0, Qt.CheckState.Unchecked)
                    lista.addChild(filho)
                    self._linhas.append((filho, linha, f"{colega} › {nome}"))
            pai.setExpanded(True)
        layout.addWidget(self.arvore, 1)
        caixa = QDialogButtonBox()
        ok = caixa.addButton("Copiar as marcadas", QDialogButtonBox.ButtonRole.AcceptRole)
        ok.setToolTip(f"Copiar as linhas marcadas para a sua lista «{destino}».")
        cancelar = caixa.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Fechar sem copiar.")
        for b in (ok, cancelar):
            b.setAutoDefault(False)
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)
        layout.addWidget(caixa)
        self.status_label = QLabel(f"{len(self._linhas)} linha(s) nas listas dos colegas.")
        layout.addWidget(self.status_label)
        self.pesquisa.textChanged.connect(self._filtrar)

    def _filtrar(self, texto: str) -> None:
        texto = (texto or "").strip().casefold()
        for item, linha, _origem in self._linhas:
            alvo = " ".join(str(linha.get(c) or "") for c in ("descricao", "ref_phc", "obs",
                                                               "cor")).casefold()
            item.setHidden(bool(texto) and texto not in alvo)

    def escolhidas(self) -> list[dict]:
        """As linhas marcadas, como linhas novas da minha lista (com a origem escrita)."""
        resultado = []
        for item, linha, origem in self._linhas:
            if item.checkState(0) == Qt.CheckState.Checked:
                nova = lmi.linha_minha_lista(linha)
                if not lmi.ref_fixa(nova):
                    nova["origem"] = f"Lista de {origem}"
                resultado.append(nova)
        return resultado


# ---------------------------------------------------------------------------
# Em que artigos entra uma ferragem
# ---------------------------------------------------------------------------

class FerragemArtigosDialog(QDialog):
    """A ferragem (ou as ferragens) com o artigo e a quantidade em cada artigo, e o PDF para a
    produção («50 corrediças de 450 mm: quantas em cada artigo»)."""

    def __init__(self, titulo: str, linhas: list[tuple[str, dict, float]],
                 gerar_pdf: Callable[[list[tuple[str, dict, float]]], Path | None],
                 parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(titulo)
        self.resize(820, 560)
        self.linhas = linhas
        self._gerar_pdf = gerar_pdf
        layout = QVBoxLayout(self)
        total = sum(q for _a, _g, q in linhas)
        layout.addWidget(QLabel(f"<b>{titulo}</b> · {len(linhas)} linha(s) · total {total:g}"))
        self.tabela = QTableWidget(len(linhas), 5)
        self.tabela.setHorizontalHeaderLabels(["Artigo", "Ref PHC", "Descrição", "Qt", "UN"])
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        for r, (artigo, g, qt) in enumerate(linhas):
            for c, texto in enumerate((artigo, g.get("ref_phc", ""), g.get("descricao", ""),
                                       f"{qt:g}", g.get("un", ""))):
                item = QTableWidgetItem(texto)
                item.setToolTip(texto)
                if c == 3:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.tabela.setItem(r, c, item)
        self.tabela.resizeColumnsToContents()
        self.tabela.setToolTip("Ctrl+C copia as células escolhidas.")
        layout.addWidget(self.tabela, 1)
        caixa = QDialogButtonBox()
        pdf = caixa.addButton("PDF para imprimir…", QDialogButtonBox.ButtonRole.ActionRole)
        pdf.setToolTip("Gravar o PDF desta lista na pasta da obra e abri-lo (para ver e imprimir).")
        fechar = caixa.addButton("Fechar", QDialogButtonBox.ButtonRole.RejectRole)
        fechar.setToolTip("Fechar.")
        pdf.clicked.connect(self._pdf)
        caixa.rejected.connect(self.reject)
        layout.addWidget(caixa)
        self.status_label = QLabel("As quantidades por artigo vêm das peças onde o iMos pôs a ferragem.")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

    def _pdf(self) -> None:
        try:
            caminho = self._gerar_pdf(self.linhas)
        except OSError as erro:
            self.status_label.setText(f"Não foi possível gravar o PDF (está aberto?): {erro}")
            return
        if caminho:
            from PySide6.QtCore import QUrl  # noqa: PLC0415
            from PySide6.QtGui import QDesktopServices  # noqa: PLC0415

            self.status_label.setText(f"PDF gravado: {caminho}")
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(caminho)))
