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

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QDialogButtonBox, QFileDialog, QGridLayout, QHBoxLayout,
    QHeaderView, QInputDialog, QLabel, QLineEdit, QMessageBox, QPushButton, QSplitter,
    QTableWidget, QTableWidgetItem, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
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
        self.tabela.horizontalHeader().setSectionResizeMode(
            self.COLUNAS.index("Descrição"), QHeaderView.ResizeMode.Stretch)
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
        procurar_btn.clicked.connect(lambda _x=False: self._correr())
        self.btn_ok, self.btn_procurar = ok, procurar_btn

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
        self._encher()
        self.status_label.setText(f"{len(self._resultados)} resultado(s). Escolha e carregue em "
                                  "Acrescentar.")

    def _valores_linha(self, linha: dict) -> tuple:
        return (linha.get("origem", ""), linha.get("ref_phc", ""), linha.get("descricao", ""),
                linha.get("un", ""), lmi.texto_euros(linha.get("preco") or 0))

    def _encher(self) -> None:
        self.tabela.setRowCount(len(self._resultados))
        for r, linha in enumerate(self._resultados):
            for c, texto in enumerate(self._valores_linha(linha)):
                item = QTableWidgetItem(str(texto))
                item.setToolTip(str(texto))
                self.tabela.setItem(r, c, item)
        self.tabela.resizeColumnsToContents()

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


class EquivalentesDialog(CatalogoFerragensDialog):
    """«Trocar por equivalente…» (o Paulo, 19-12-2026): procura nas Matérias-Primas e no PHC
    artigos parecidos com a linha escolhida (o mesmo noutra cor ou medida) e mostra-os do
    mais parecido para o menos. A pesquisa abre preenchida com a descrição da linha sem a
    cor, em pedaços separados por «%» (têm de existir todos, por qualquer ordem).

    ``g``: a linha das ferragens; ``ja_usadas``: {Ref PHC: vezes} dos artigos que já foram
    escolhidos como equivalentes desta (por qualquer colega), que ficam no cimo."""

    COLUNAS = ("Parecido", "Origem", "Ref PHC", "Descrição", "Cor", "UN", "Fornecedor", "Preço")
    _UN_IGUAIS = {"UND": "UN", "UNI": "UN", "": "UN", "M": "ML", "MT": "ML"}

    def __init__(self, g: dict, procurar: Callable[[str], list[dict]],
                 ja_usadas: dict[str, int] | None = None, parent=None) -> None:
        super().__init__(procurar, parent)
        self.g = g
        self.ja_usadas = ja_usadas or {}
        self.setWindowTitle("Trocar por equivalente")
        self.resize(1150, 640)
        layout = self.layout()
        qt = f"{lmi._f(g.get('qt')):.2f}" if g.get("un") == "ml" else f"{lmi._f(g.get('qt')):g}"
        partes = [g.get("ref_phc") or "sem Ref PHC", f"<b>{g.get('descricao', '')}</b>"]
        partes += [f"cor {g['cor']}"] if g.get("cor") else []
        partes += [g["fornecedor"]] if g.get("fornecedor") else []
        partes.append(f"{qt} {g.get('un') or 'UN'}")
        cabecalho = QLabel("Linha a trocar: " + " · ".join(partes))
        cabecalho.setWordWrap(True)
        cabecalho.setToolTip("A linha que vai ficar riscada. A nova entra no lugar dela, com a "
                             "mesma quantidade, artigo, cortes e notas.")
        layout.insertWidget(0, cabecalho)
        ajuda = QLabel("Pesquisa por pedaços separados por <b>%</b>: têm de existir todos na "
                       "descrição, por qualquer ordem e sem olhar a acentos. Tire um pedaço "
                       "para ver mais artigos (ex.: <i>canto%rodape</i>), ou junte a cor "
                       "(ex.: <i>canto%rodape%h120%preto</i>).")
        ajuda.setWordWrap(True)
        layout.insertWidget(2, ajuda)
        self.aviso = QLabel("")
        self.aviso.setWordWrap(True)
        self.aviso.setStyleSheet("color: #B9770E;")
        layout.insertWidget(layout.indexOf(self.status_label), self.aviso)
        self.termo.setPlaceholderText("Pedaços da descrição separados por % (ex.: canto%rodape%h120)…")
        self.termo.setToolTip("Cada pedaço separado por % tem de existir na descrição ou na Ref "
                              "PHC. Enter procura nas Matérias-Primas e no PHC (só leitura).")
        self.termo.setText(lmi.texto_para_equivalentes(g.get("descricao", ""), g.get("cor", "")))
        self.tabela.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tabela.setToolTip("Do mais parecido para o menos. ★ = já escolhido antes como "
                               "equivalente desta ferragem. Escolha uma linha e carregue em Trocar.")
        self.tabela.itemSelectionChanged.connect(self._ver_escolhido)
        self.qt.setText(qt.replace(".", ","))
        self.qt.setToolTip("Quantidade da linha nova (vem a da linha antiga). Mude-a se o artigo "
                           "novo se vender noutra unidade (par, kit…).")
        self.btn_ok.setText("Trocar")
        self.btn_ok.setToolTip("Risca a linha antiga e põe este artigo no lugar dela. Ctrl+Z desfaz.")
        self.status_label.setText("A procurar artigos parecidos…")
        if self.termo.text():
            QTimer.singleShot(0, lambda: self._correr(alargar=True))

    def _valores_linha(self, linha: dict) -> tuple:
        parecido = f"{linha.get('semelhanca', 0) * 100:.0f}%"
        if linha.get("usada"):
            parecido = f"★ {parecido}"
        if linha.get("atual"):
            parecido += " (atual)"
        return (parecido, linha.get("origem", ""), linha.get("ref_phc", ""),
                linha.get("descricao", ""), linha.get("cor_lida", ""), linha.get("un", ""),
                linha.get("fornecedor", ""), lmi.texto_euros(linha.get("preco") or 0))

    def _correr(self, alargar: bool = False) -> None:
        """Procura com todos os pedaços; ``alargar`` (só ao abrir): sem resultados, tenta com
        menos pedaços (os 3, 2 e 1 primeiros) e diz com quais procurou."""
        termos = lmi.termos_de_pesquisa(self.termo.text())
        if not termos:
            self.status_label.setText("Escreva pelo menos 2 letras (pedaços separados por %).")
            return
        tentativas = [termos]
        if alargar:
            tentativas += [termos[:n] for n in (3, 2, 1) if n < len(termos)]
        resultados, usados = [], termos
        for usados in tentativas:
            try:
                resultados = self._procurar("%".join(usados))
            except Exception as erro:  # base, PHC
                self.status_label.setText(f"Não foi possível procurar: {erro}")
                return
            if resultados:
                break
        self.termo.setText("%".join(usados))
        self._resultados = lmi.ordenar_equivalentes(self.g, resultados, self.ja_usadas)
        self._encher()
        fornecedor = self.COLUNAS.index("Fornecedor")   # nomes compridos não empurram o preço
        self.tabela.setColumnWidth(fornecedor, min(self.tabela.columnWidth(fornecedor), 220))
        fonte = QFont()
        fonte.setBold(True)
        for r, linha in enumerate(self._resultados):
            if linha.get("usada"):
                self.tabela.item(r, 0).setToolTip(
                    f"Já escolhido {linha['usada']} vez(es) como equivalente desta ferragem.")
                for c in range(self.tabela.columnCount()):
                    self.tabela.item(r, c).setFont(fonte)
            if linha.get("atual"):
                for c in range(self.tabela.columnCount()):
                    self.tabela.item(r, c).setForeground(QBrush(QColor("#7F8C8D")))
                self.tabela.item(r, 0).setToolTip("É a Ref PHC que a linha já tem.")
        primeira = next((r for r, l in enumerate(self._resultados) if not l.get("atual")), None)
        if primeira is not None:
            self.tabela.selectRow(primeira)
        nota = "" if usados == termos else \
            " Com todos os pedaços não havia nada: procurei só com «" + "%".join(usados) + "»."
        self.status_label.setText(
            f"{len(self._resultados)} artigo(s), do mais parecido para o menos.{nota} Escolha e "
            "carregue em Trocar." if self._resultados else
            "Nada encontrado. Tire pedaços da pesquisa (ou escreva outros) e carregue em Enter.")
        self._ver_escolhido()

    def _unidade(self, un: str) -> str:
        un = str(un or "").strip().upper()
        return self._UN_IGUAIS.get(un, un)

    def _ver_escolhido(self) -> None:
        """Avisa do que convém confirmar no artigo escolhido (unidade, preço, a própria Ref)."""
        escolhidos = self.escolhidos()
        if not escolhidos:
            self.aviso.setText("")
            return
        r, avisos = escolhidos[0], []
        if r.get("atual"):
            avisos.append("É a Ref PHC que a linha já tem: só muda a descrição para a do catálogo.")
        un_linha, un_artigo = self._unidade(self.g.get("un")), self._unidade(r.get("un"))
        if un_linha != un_artigo:
            avisos.append(f"No catálogo este artigo é por {un_artigo} e a linha está em "
                          f"{un_linha}: confirme a quantidade.")
        if not lmi._f(r.get("preco")):
            avisos.append("Sem preço no catálogo: a linha nova pode ficar sem preço.")
        self.aviso.setText("⚠ " + " ".join(avisos) if avisos else "")


# ---------------------------------------------------------------------------
# As minhas listas de ferragens (preferências de cada utilizador)
# ---------------------------------------------------------------------------

PASTA_IMAGENS_PADRAO = (r"\\SERVER_LE\_Lanca_Encanto\LancaEncanto\Dep._Orcamentos"
                        r"\Base_Dados_Orcamento\Minhas_Imagens_Lista_Ferragens")
CHAVE_PASTA_IMAGENS = "pasta_imagens_lista_ferragens"


def _nome_pasta(texto: str) -> str:
    import re  # noqa: PLC0415

    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(texto or "")).strip("_") or "SEM_NOME"


# Pastas e subpastas das minhas listas (o Paulo, 10-12-2026): o nome guardado de cada lista é
# o caminho dela, com as partes separadas por «/» (ex.: «ROUPEIROS/Portas de correr»). Uma
# lista sem «/» fica na raiz, como sempre; nada muda nas listas que já existiam.
SEPARADOR_PASTAS = "/"


def partes_do_caminho(caminho: str) -> list[str]:
    return [p.strip() for p in str(caminho or "").split(SEPARADOR_PASTAS) if p.strip()]


def juntar_caminho(*partes: str) -> str:
    return SEPARADOR_PASTAS.join(p for parte in partes for p in partes_do_caminho(parte))


def nome_curto(caminho: str) -> str:
    partes = partes_do_caminho(caminho)
    return partes[-1] if partes else ""


def pasta_mae(caminho: str) -> str:
    return juntar_caminho(*partes_do_caminho(caminho)[:-1])


def dentro_de(caminho: str, pasta: str) -> bool:
    """O caminho é a pasta ou está dentro dela (a qualquer profundidade)."""
    a, b = partes_do_caminho(caminho), partes_do_caminho(pasta)
    return bool(b) and [x.casefold() for x in a[:len(b)]] == [x.casefold() for x in b]


def limpar_nome(nome: str) -> str:
    """O nome de uma pasta escrito pelo utilizador: sem «/» (é o separador)."""
    return " ".join(str(nome or "").replace(SEPARADOR_PASTAS, "-").replace("\\", "-").split())


def mudar_pasta(listas: dict, antiga: str, nova: str) -> dict:
    """As listas com a pasta ``antiga`` (e tudo o que tem dentro) passada para ``nova``, sem
    mudar a ordem nem as linhas. Usa-se para renomear e para mover."""
    n = len(partes_do_caminho(antiga))
    resultado = {}
    for caminho, linhas in listas.items():
        if dentro_de(caminho, antiga):
            caminho = juntar_caminho(nova, *partes_do_caminho(caminho)[n:])
        resultado[caminho] = linhas
    return resultado


def escolher_lista_destino(parent, listas: dict, quantas: int, sugerida: str = "",
                           de_onde: str = "", geral: bool = False) -> str | None:
    """Pergunta para que lista (pasta ou subpasta) vão as linhas importadas (o Paulo,
    15-12-2026). Pode escolher uma das que existem ou escrever um nome novo («/» faz
    subpasta). Devolve o caminho da lista, ou None se cancelou."""
    nomes = sorted((c for c in listas if partes_do_caminho(c)), key=str.casefold)
    atual = next((k for k, c in enumerate(nomes)
                  if juntar_caminho(c).casefold() == juntar_caminho(sugerida).casefold()), 0)
    texto, ok = QInputDialog.getItem(
        parent, "Importar para a lista geral" if geral else "Importar para a minha lista",
        f"Importar {quantas} linha(s){' ' + de_onde if de_onde else ''} para que pasta ou "
        f"subpasta {'da lista geral' if geral else 'das suas listas'}?\n\nEscolha uma, ou "
        "escreva um nome novo (com «/» faz subpasta, ex.: COZINHA/Baldes).", nomes, atual, True)
    if not ok:
        return None
    caminho = ""
    for parte in partes_do_caminho(texto):
        # Uma pasta que já existe fica escrita como está (COZINHA e cozinha são a mesma).
        caminho = juntar_caminho(caminho, limpar_nome(parte))
        caminho = next((juntar_caminho(c) for c in listas
                        if juntar_caminho(c).casefold() == caminho.casefold()), caminho)
    if not caminho:
        return None
    return next((c for c in listas if juntar_caminho(c).casefold() == caminho.casefold()),
                caminho)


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
                 listas_colegas: Callable[[], dict] | None = None,
                 lista_geral: Callable[..., None] | None = None,
                 geral: dict | None = None) -> None:
        """``lista_geral``: abre a lista geral (recebe esta janela, para lhe passar as linhas
        importadas). ``geral``: esta janela É a lista geral (ver :class:`ListaGeralDialog`)."""
        super().__init__(parent)
        self._geral = geral
        self._abrir_lista_geral = lista_geral
        self._botoes_de_edicao: list[QPushButton] = []
        self.setWindowTitle("Lista geral de ferragens (de todos)" if geral else
                            "As minhas listas de ferragens (só para si)")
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
            "A lista geral é de TODOS: todos a veem, mudam, acrescentam e tiram linhas (uma "
            "pessoa a editar de cada vez). Marque as linhas (caixa na Descrição) e carregue em "
            "«Importar para a minha lista…» (pergunta a pasta) ou em «Pôr as marcadas na obra». "
            "As pastas e as linhas funcionam como nas suas listas. Só fica gravado para os "
            "colegas com «Gravar a lista geral»."
            if geral else
            "Ferragens e materiais que a produção costuma mandar e que não estão desenhados no "
            "iMos (réguas extra, ripa de apoio, tampas autocolantes…). Cada lista é como uma pasta "
            "com os acessórios dentro. Marque as linhas (caixa na Descrição) e carregue em «Pôr as "
            "marcadas na obra». Imagem: duplo clique na célula (abre a sua pasta) ou Ctrl+V para "
            "colar uma imagem copiada. «Procurar no PHC…» traz a Ref do PHC (fica fixa; a "
            "descrição pode mudar); «Lista geral…» e «Das listas dos colegas…» copiam linhas "
            "para as suas listas. Botão direito na tabela ou no título das colunas: mais opções."
        )
        explica.setWordWrap(True)
        layout.addWidget(explica)
        divisao = QSplitter(Qt.Orientation.Horizontal)
        esquerda = QWidget()
        ve = QVBoxLayout(esquerda)
        ve.addWidget(QLabel("<b>Listas</b>"))
        self.nomes = QTreeWidget()
        self.nomes.setHeaderHidden(True)
        self.nomes.setColumnCount(1)
        _estilo_listas(self.nomes)
        self.nomes.setToolTip("As suas listas, em pastas e subpastas (como no Explorador do "
                              "Windows). Escolha uma para ver os acessórios dela. Cada pasta pode "
                              "ter linhas e também subpastas. Botão direito: mais opções.")
        self.nomes.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.nomes.customContextMenuRequested.connect(self._menu_pastas)
        ve.addWidget(self.nomes, 1)
        botoes = QGridLayout()
        for k, (texto, dica, funcao, icone) in enumerate((
            ("Nova…", "Criar uma lista (pasta) nova na raiz (pede o nome). As linhas escrevem-se "
             "à direita.", self._nova, ""),
            ("Subpasta…", "Criar uma subpasta dentro da lista escolhida (pede o nome). Pode "
             "haver subpastas dentro de subpastas.", self._nova_subpasta, "pasta_abrir"),
            ("Renomear…", "Mudar o nome da lista escolhida (as linhas e as subpastas ficam "
             "iguais).", self._renomear, ""),
            ("Remover", "Remover a lista escolhida das suas listas, com todas as linhas e "
             "subpastas dela (pede confirmação; as imagens ficam na pasta).", self._tirar, ""),
        )):
            botoes.addWidget(self._botao(texto, dica, funcao, icone), k // 2, k % 2)
        ve.addLayout(botoes)
        divisao.addWidget(esquerda)
        direita = QWidget()
        vd = QVBoxLayout(direita)
        # Barra de cima (o Paulo, 15-12-2026): o nome da lista e os botões de arrumar.
        barra = QHBoxLayout()
        self.titulo = QLabel()
        barra.addWidget(self.titulo)
        barra.addSpacing(12)
        for texto, dica, passo, simbolo in (
            ("Subir", "Mover a(s) linha(s) escolhida(s) uma posição para cima. Escolha uma ou "
             "várias linhas (Ctrl ou Shift); sem nenhuma escolhida, move as marcadas (caixa na "
             "Descrição).", -1, "▲"),
            ("Descer", "Mover a(s) linha(s) escolhida(s) uma posição para baixo. Escolha uma ou "
             "várias linhas (Ctrl ou Shift); sem nenhuma escolhida, move as marcadas (caixa na "
             "Descrição).", 1, "▼"),
        ):
            botao = self._botao(texto, dica, lambda _x=False, p=passo: self._mover_varias(p),
                                simbolo)
            self._botoes_de_edicao.append(botao)
            barra.addWidget(botao)
        if not geral and lista_geral is not None:
            barra.addSpacing(12)
            barra.addWidget(self._botao(
                "Lista geral…", "Abrir a lista geral de ferragens (de todos): marcar linhas e "
                "importá-las para as suas listas (pergunta a pasta) ou pô-las logo na obra. "
                "Também a pode mudar.", lambda _x=False: self._abrir_lista_geral(self),
                "nav_materias_primas"))
        barra.addStretch(1)
        vd.addLayout(barra)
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
             "(as deles não mudam). Pergunta para que pasta ou subpasta vão.",
             lambda: self._dos_colegas(), "nav_clientes"),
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
            botao = self._botao(texto, dica, funcao, icone)
            if texto not in ("Marcar todas", "Desmarcar"):
                self._botoes_de_edicao.append(botao)
            linhas.addWidget(botao)
        linhas.addStretch(1)
        vd.addLayout(linhas)
        divisao.addWidget(direita)
        divisao.setSizes([280, 1150])
        layout.addWidget(divisao, 1)
        self.so_gravar = False
        for botao in esquerda.findChildren(QPushButton):
            self._botoes_de_edicao.append(botao)
        if geral:
            self._montar_rodape_geral(layout)
        else:
            caixa = QDialogButtonBox()
            por = caixa.addButton("Pôr as marcadas na obra", QDialogButtonBox.ButtonRole.AcceptRole)
            por.setToolTip("Gravar as listas e acrescentar as linhas marcadas às ferragens desta "
                           "obra (só passam as colunas que a lista de ferragens tem).")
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
        self.nomes.currentItemChanged.connect(
            lambda item, _antes: self._mostrar(self._caminho_do_item(item)))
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

            if nome and len(nome) <= 2:   # um símbolo (▲, ▼…)
                from app.ui.widgets.lista_material_extras import icone_simbolo  # noqa: PLC0415

                botao.setIcon(icone_simbolo(nome))
            elif nome:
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
    @staticmethod
    def _caminho_do_item(item) -> str:
        return str(item.data(0, Qt.ItemDataRole.UserRole) or "") if item is not None else ""

    def _item_do_caminho(self, caminho: str):
        return self._itens.get(juntar_caminho(caminho).casefold()) if caminho else None

    def _encher_nomes(self, escolher: str = "") -> None:
        """Monta a árvore de pastas a partir dos caminhos das listas (a pasta-mãe de uma
        subpasta existe sempre, mesmo sem linhas)."""
        fechadas = {c for c, item in getattr(self, "_itens", {}).items()
                    if item.childCount() and not item.isExpanded()}
        for caminho in list(self.listas):
            mae = pasta_mae(caminho)
            while mae:
                if not any(juntar_caminho(c).casefold() == mae.casefold() for c in self.listas):
                    self.listas[mae] = []
                mae = pasta_mae(mae)
        self.nomes.blockSignals(True)
        self.nomes.clear()
        self._itens: dict[str, QTreeWidgetItem] = {}
        for caminho in sorted(self.listas, key=lambda c: [p.casefold()
                                                          for p in partes_do_caminho(c)]):
            if not partes_do_caminho(caminho):
                continue
            item = QTreeWidgetItem([nome_curto(caminho)])
            item.setData(0, Qt.ItemDataRole.UserRole, caminho)
            item.setToolTip(0, f"{caminho.replace(SEPARADOR_PASTAS, ' › ')} · "
                               f"{len(self.listas[caminho])} linha(s)")
            pai = self._itens.get(pasta_mae(caminho).casefold())
            if pai is not None:
                pai.addChild(item)
            else:
                self.nomes.addTopLevelItem(item)
            self._itens[juntar_caminho(caminho).casefold()] = item
        for chave, item in self._itens.items():
            item.setExpanded(chave not in fechadas)
        self.nomes.blockSignals(False)
        alvo = escolher or self._atual
        item = self._item_do_caminho(alvo) or self.nomes.topLevelItem(0)
        if item is not None:
            self.nomes.blockSignals(True)
            self.nomes.setCurrentItem(item)
            self.nomes.blockSignals(False)
        self._mostrar(self._caminho_do_item(item))

    def _existe(self, caminho: str, excepto: str = "") -> bool:
        return any(juntar_caminho(c).casefold() == juntar_caminho(caminho).casefold()
                   and c != excepto for c in self.listas)

    def _nova(self, linhas: list[dict] | bool | None = None, dentro: str = "") -> None:
        onde = f" dentro de «{dentro.replace(SEPARADOR_PASTAS, ' › ')}»" if dentro else ""
        nome, ok = QInputDialog.getText(self, "Subpasta nova" if dentro else "Lista nova",
                                        f"Nome da lista{onde}:")
        nome = limpar_nome(nome)
        if not ok or not nome:
            return
        caminho = juntar_caminho(dentro, nome)
        existente = next((c for c in self.listas
                          if juntar_caminho(c).casefold() == caminho.casefold()), None)
        caminho = existente or caminho
        self.listas.setdefault(caminho, [])
        if isinstance(linhas, list):
            self.listas[caminho] += [dict(l) for l in linhas]
        self._atual = caminho
        self._encher_nomes(caminho)
        if existente and not isinstance(linhas, list):
            self.status_label.setText(f"A lista «{nome}» já existia aí: ficou escolhida.")

    def _nova_subpasta(self) -> None:
        if not self._atual:
            self.status_label.setText("Escolha primeiro a lista onde criar a subpasta.")
            return
        self._nova(dentro=self._atual)

    def _renomear(self) -> None:
        if not self._atual:
            return
        nome, ok = QInputDialog.getText(self, "Renomear lista", "Nome novo:",
                                        text=nome_curto(self._atual))
        nome = limpar_nome(nome)
        if not ok or not nome or nome == nome_curto(self._atual):
            return
        self._passar_para(self._atual, juntar_caminho(pasta_mae(self._atual), nome))

    def _passar_para(self, antiga: str, nova: str) -> bool:
        """Renomear ou mover: a pasta e tudo o que tem dentro mudam de caminho."""
        n = len(partes_do_caminho(antiga))
        fora = {juntar_caminho(c).casefold() for c in self.listas if not dentro_de(c, antiga)}
        novos = {juntar_caminho(nova, *partes_do_caminho(c)[n:]).casefold()
                 for c in self.listas if dentro_de(c, antiga)}
        if novos & fora:
            self.status_label.setText(
                f"Já existe uma lista «{nome_curto(nova)}» nesse sítio: escolha outro nome.")
            return False
        self.listas = mudar_pasta(self.listas, antiga, nova)
        self._atual = nova
        self._itens = {}
        self._encher_nomes(nova)
        return True

    def _mover_pasta(self) -> None:
        """Passar a lista escolhida (com as subpastas) para dentro de outra, ou para a raiz."""
        if not self._atual:
            return
        raiz = "(raiz: sem pasta-mãe)"
        destinos = [raiz] + sorted((c for c in self.listas if not dentro_de(c, self._atual)),
                                   key=str.casefold)
        escolha, ok = QInputDialog.getItem(
            self, "Mover lista", f"Mover «{nome_curto(self._atual)}» para dentro de:",
            destinos, 0, False)
        if not ok:
            return
        mae = "" if escolha == raiz else escolha
        if mae.casefold() == pasta_mae(self._atual).casefold():
            return
        self._passar_para(self._atual, juntar_caminho(mae, nome_curto(self._atual)))

    def _tirar(self) -> None:
        if not self._atual:
            return
        dentro = [c for c in self.listas if dentro_de(c, self._atual)]
        linhas = sum(len(self.listas[c]) for c in dentro)
        extra = f" e as {len(dentro) - 1} subpasta(s) dela" if len(dentro) > 1 else ""
        if QMessageBox.question(
                self, "Remover lista",
                f"Remover a lista «{nome_curto(self._atual)}»{extra} das suas listas "
                f"({linhas} linha(s) ao todo)? (As imagens ficam na pasta.)"
        ) != QMessageBox.StandardButton.Yes:
            return
        for caminho in dentro:
            self.listas.pop(caminho, None)
        self._atual = ""
        self._encher_nomes()

    def _menu_pastas(self, posicao) -> None:
        from PySide6.QtWidgets import QMenu  # noqa: PLC0415

        item = self.nomes.itemAt(posicao)
        if item is not None:
            self.nomes.setCurrentItem(item)
        tem = item is not None
        menu = QMenu(self)
        for icone, texto, funcao, ativa in (
            ("acao_adicionar", "Lista nova na raiz…", lambda: self._nova(), True),
            ("pasta_abrir", "Subpasta nova aqui dentro…", self._nova_subpasta, tem),
            (None, "", None, False),
            ("✎", "Renomear…", self._renomear, tem),
            ("➜", "Mover para outra pasta…", self._mover_pasta, tem),
            (None, "", None, False),
            ("orcamento_eliminar", "Remover", self._tirar, tem),
        ):
            if icone is None:
                menu.addSeparator()
                continue
            menu.addAction(self._icone_menu(icone), texto, funcao).setEnabled(bool(ativa))
        menu.exec(self.nomes.viewport().mapToGlobal(posicao))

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
        caminho = self._atual.replace(SEPARADOR_PASTAS, " › ")
        self.titulo.setText(f"<b>{caminho or '(sem lista)'}</b> · {len(linhas)} linha(s)")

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
        janela = ListasColegasDialog(colegas, self._atual or "a lista que escolher", self)
        if janela.exec() != QDialog.DialogCode.Accepted:
            return
        self.receber_linhas(janela.escolhidas(), "das listas dos colegas", depois)

    def receber_linhas(self, novas: list[dict], de_onde: str = "",
                       depois: int | None = None) -> str | None:
        """Linhas importadas (lista geral, listas dos colegas): pergunta para que pasta ou
        subpasta vão (o Paulo, 15-12-2026) e põe-nas lá. Devolve a lista de destino."""
        if not novas:
            self.status_label.setText("Não marcou nenhuma linha.")
            return None
        destino = escolher_lista_destino(self, self.listas, len(novas), self._atual, de_onde,
                                         geral=bool(self._geral))
        if destino is None:
            return None
        self.listas.setdefault(destino, [])
        if destino != self._atual:
            self._atual, depois = destino, None
            self._encher_nomes(destino)
        self._acrescentar([dict(l) for l in novas], depois)
        self.status_label.setText(
            f"{len(novas)} linha(s) importada(s) {de_onde} para "
            f"«{destino.replace(SEPARADOR_PASTAS, ' › ')}».".replace("  ", " "))
        return destino

    def _abrir_link(self, linha: dict | None) -> None:
        from app.ui.helpers.abrir_link import abrir_link_web  # noqa: PLC0415

        abrir_link_web(str((linha or {}).get("link") or ""))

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

    def _mover_varias(self, passo: int) -> None:
        """Os botões Subir/Descer: move uma ou várias linhas uma posição (o Paulo, 15-12-2026),
        como as setas da lista de ferragens da obra. Linhas seguidas movem-se em bloco."""
        linhas = self.listas.get(self._atual, [])
        escolhidas = sorted({i.row() for i in self.tabela.selectedIndexes()
                             if 0 <= i.row() < len(linhas)}) \
            or sorted(r for r in self._linhas_marcadas() if r < len(linhas))
        if not escolhidas:
            self.status_label.setText("Escolha primeiro a(s) linha(s) a mover (ou marque-as na "
                                      "caixa da Descrição).")
            return
        a_mover = {id(linhas[r]) for r in escolhidas}
        marcadas = {id(linhas[r]) for r in self._linhas_marcadas() if r < len(linhas)}
        mexeu = False
        for i in (range(len(linhas)) if passo < 0 else range(len(linhas) - 1, -1, -1)):
            j = i + passo
            if id(linhas[i]) in a_mover and 0 <= j < len(linhas) \
                    and id(linhas[j]) not in a_mover:
                linhas[i], linhas[j] = linhas[j], linhas[i]
                mexeu = True
        if not mexeu:
            self.status_label.setText("A(s) linha(s) já está(ão) no "
                                      + ("topo" if passo < 0 else "fim") + " da lista.")
            return
        self._mostrar(self._atual)
        self._a_encher = True
        self.tabela.clearSelection()
        modo = self.tabela.selectionMode()
        self.tabela.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        for r, linha in enumerate(linhas):
            self.tabela.item(r, self.COL_MARCA).setCheckState(
                Qt.CheckState.Checked if id(linha) in marcadas else Qt.CheckState.Unchecked)
            if id(linha) in a_mover:
                self.tabela.selectRow(r)
        self.tabela.setSelectionMode(modo)
        self._a_encher = False
        self.status_label.setText(f"{len(escolhidas)} linha(s) movida(s) para "
                                  + ("cima." if passo < 0 else "baixo."))

    def _linhas_escolhidas(self) -> list[int]:
        """As linhas a tratar em conjunto: as marcadas (caixa na Descrição); sem nenhuma
        marcada, as escolhidas com o rato."""
        total = len(self.listas.get(self._atual, []))
        marcadas = sorted(r for r in self._linhas_marcadas() if r < total)
        if marcadas:
            return marcadas
        return sorted({i.row() for i in self.tabela.selectedIndexes() if i.row() < total})

    def _mover_linhas(self, linhas: list[int] | None = None) -> None:
        """Passar linhas desta lista para outra (o Paulo, 10-12-2026): saem daqui e ficam no
        fim da lista de destino."""
        if not self._atual:
            return
        linhas = self._linhas_escolhidas() if linhas is None else sorted(set(linhas))
        if not linhas:
            self.status_label.setText("Marque (caixa na Descrição) ou escolha primeiro as linhas "
                                      "a mover.")
            return
        destinos = sorted((c for c in self.listas if c != self._atual), key=str.casefold)
        if not destinos:
            self.status_label.setText("Não há outra lista para onde mover: crie primeiro a "
                                      "lista de destino («Nova…» ou «Subpasta…»).")
            return
        destino, ok = QInputDialog.getItem(
            self, "Mover linhas para outra lista",
            f"Mover {len(linhas)} linha(s) de «{nome_curto(self._atual)}» para a lista:",
            destinos, 0, False)
        if not ok or destino not in self.listas:
            return
        origem = self.listas[self._atual]
        movidas = [origem[r] for r in linhas if r < len(origem)]
        for r in sorted(linhas, reverse=True):
            if r < len(origem):
                del origem[r]
        self.listas[destino] += movidas
        # Desmarcar sem escrever nas linhas (a tabela ainda mostra as de antes de mover).
        self._a_encher = True
        self._marcar(False)
        self._a_encher = False
        self._encher_nomes(self._atual)
        self.status_label.setText(
            f"{len(movidas)} linha(s) movida(s) para «{destino.replace(SEPARADOR_PASTAS, ' › ')}». "
            "As imagens ficam onde estavam. Só fica gravado com «Só gravar as listas» ou «Pôr as "
            "marcadas na obra».")

    @staticmethod
    def _icone_menu(nome: str):
        """Ícone de uma opção do botão direito: um ícone do Martelo (nome) ou um símbolo."""
        from PySide6.QtGui import QIcon  # noqa: PLC0415

        try:
            from app.ui import icones  # noqa: PLC0415
            from app.ui.widgets.lista_material_extras import icone_simbolo  # noqa: PLC0415

            return icones.icone(nome) if len(nome) > 2 else icone_simbolo(nome)
        except Exception:  # pragma: no cover - sem ícones
            return QIcon()

    def _menu_tabela(self, posicao) -> None:
        from PySide6.QtWidgets import QMenu  # noqa: PLC0415

        r = self.tabela.rowAt(posicao.y())
        tem = 0 <= r < len(self.listas.get(self._atual, []))
        escolhidas = {i.row() for i in self.tabela.selectedIndexes()}
        if tem and r not in escolhidas:  # clicar dentro da seleção não a desfaz
            self.tabela.setCurrentCell(r, max(self.tabela.columnAt(posicao.x()), 0))
        linha = self.listas[self._atual][r] if tem else None
        a_mover = self._linhas_escolhidas() or ([r] if tem else [])
        menu = QMenu(self)
        menu.setToolTipsVisible(True)

        def acao(icone, texto, funcao, ativa=True, dica=""):
            a = menu.addAction(self._icone_menu(icone), texto, funcao)
            a.setEnabled(bool(ativa))
            if dica:
                a.setToolTip(dica)
            return a

        acao("⤓", "Inserir linha abaixo", lambda: self._mais_linha(r if tem else None),
             self._atual)
        acao("⧈", "Duplicar linha", lambda: self._mais_linha(r, dict(linha or {})), tem)
        acao("🔎", "Procurar no PHC e inserir abaixo…",
             lambda: self._do_catalogo(r if tem else None), self._atual)
        acao("nav_clientes", "Inserir das listas dos colegas…",
             lambda: self._dos_colegas(r if tem else None), self._listas_colegas is not None)
        if not self._geral and self._abrir_lista_geral is not None:
            acao("nav_materias_primas", "Importar da lista geral…",
                 lambda: self._abrir_lista_geral(self))
        acao("🌐", "Abrir o endereço web", lambda: self._abrir_link(linha),
             tem and (linha or {}).get("link"))
        menu.addSeparator()
        acao("➜", f"Mover para outra lista… ({len(a_mover)})", lambda: self._mover_linhas(a_mover),
             a_mover and len(self.listas) > 1,
             "Passa as linhas marcadas (caixa na Descrição) para outra lista ou subpasta; sem "
             "nenhuma marcada, as linhas escolhidas com o rato. Saem desta lista.")
        acao("orcamento_eliminar", "Remover linha(s)", self._tirar_linha, tem)
        menu.addSeparator()
        acao("pasta_abrir", "Escolher imagem…", lambda: self._imagem(r), tem)
        acao("acao_importar", "Colar imagem\tCtrl+V", lambda: self._colar_imagem(r), tem)

        def tirar_imagem():
            linha["imagem"] = ""
            self._mostrar(self._atual)

        acao("acao_limpar", "Remover a imagem", tirar_imagem, tem and (linha or {}).get("imagem"))
        menu.addSeparator()
        acao("▲", "Subir", lambda: self._mover_varias(-1), tem)
        acao("▼", "Descer", lambda: self._mover_varias(1), tem)
        menu.addSeparator()
        acao("check_indicator_checked", "Marcar todas", lambda: self._marcar(True))
        acao("☐", "Desmarcar todas", lambda: self._marcar(False))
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
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.resize(1100, 680)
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
        # Todas as colunas se alargam a arrastar a divisória do título (o Paulo, 15-12-2026:
        # com a 1.ª a esticar sozinha, só mexia empurrando as da direita).
        cabecalho = self.arvore.header()
        cabecalho.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        cabecalho.setStretchLastSection(True)
        cabecalho.setSectionsMovable(True)
        cabecalho.setToolTip("Arraste a divisória entre títulos para alargar ou estreitar a "
                             "coluna; arraste o título para a mudar de sítio.")
        for coluna, largura in enumerate((470, 100, 50, 50, 90)):
            self.arvore.setColumnWidth(coluna, largura)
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
# Lista geral de ferragens (de todos)
# ---------------------------------------------------------------------------

NOME_PASTA_GERAL = "_LISTA_GERAL"


def perguntar_lista_em_uso(parent, quem: dict) -> str | None:
    """A lista está trancada por um colega: «ver», «tomar» (a edição, com confirmação) ou
    None (cancelar). O trinco pode ter ficado esquecido (o Martelo do colega fechou-se
    sozinho): «Tomar a edição» evita esperar que caduque."""
    caixa = QMessageBox(parent)
    caixa.setIcon(QMessageBox.Icon.Question)
    caixa.setWindowTitle("Lista em uso")
    caixa.setText(
        f"A lista está aberta para editar por {quem.get('quem', 'um colega')} "
        f"(PC {quem.get('pc', '?')}, desde {quem.get('desde', '?')}).\n\n"
        "Para não se perderem alterações, só uma pessoa edita de cada vez.")
    ver = caixa.addButton("Abrir só para ver", QMessageBox.ButtonRole.AcceptRole)
    ver.setToolTip("Abrir a lista sem a poder mudar. O colega continua a editar.")
    tomar = caixa.addButton("Tomar a edição", QMessageBox.ButtonRole.ActionRole)
    tomar.setToolTip(
        "Passar a ser você a editar. Use só se o colega já não estiver a trabalhar na lista "
        "(por exemplo, o Martelo dele fechou-se sozinho): se ele gravar depois de si, a "
        "gravação dele é recusada.")
    caixa.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole).setToolTip(
        "Não abrir a lista.")
    caixa.setDefaultButton(ver)
    caixa.exec()
    if caixa.clickedButton() is tomar:
        return "tomar" if confirmar_tomar_edicao(parent, quem) else "ver"
    return "ver" if caixa.clickedButton() is ver else None


def confirmar_tomar_edicao(parent, quem: dict) -> bool:
    return QMessageBox.question(
        parent, "Tomar a edição",
        f"Confirma que {quem.get('quem', 'o colega')} já não está a trabalhar nesta "
        "lista?\n\nSe ele gravar depois de si, a gravação dele é recusada.",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes


class ListaGeralDialog(ListasFerragensDialog):
    """A lista geral de ferragens (o Paulo, 15-12-2026): uma só, de todos, guardada num
    ficheiro da pasta partilhada. Todos a mudam (um a editar de cada vez: os outros abrem só
    para ver e importar). Das linhas marcadas: «Importar para a minha lista…» (pergunta a
    pasta) ou «Pôr as marcadas na obra».

    ``importar``: recebe as linhas e devolve a lista de destino (ou None se cancelou).
    ``por_na_obra``: recebe as linhas e põe-nas nas ferragens da obra (None = sem obra)."""

    def __init__(self, caminho: Path, parent=None, *,
                 importar: Callable[[list[dict]], str | None] | None = None,
                 por_na_obra: Callable[[list[dict]], None] | None = None, **opcoes) -> None:
        self.caminho = Path(caminho)
        dados = lmi.ler_lista_geral(self.caminho)
        quem = lmi.quem_esta_a_editar(self.caminho)
        self._quem_edita = quem
        erro_trinco = None
        if quem is None:
            try:
                lmi.trancar(self.caminho)
            except OSError as erro:   # sem trinco não há edição: fica só para ver
                erro_trinco = erro
        self.so_ver = quem is not None or erro_trinco is not None
        self._importar, self._por_na_obra = importar, por_na_obra
        opcoes["utilizador"] = NOME_PASTA_GERAL   # imagens em <pasta>/_LISTA_GERAL/<lista>
        opcoes.pop("lista_geral", None)
        super().__init__(dados["listas"], parent, geral={"caminho": self.caminho}, **opcoes)
        self._gravadas = copy.deepcopy(self.listas)
        if self.so_ver:
            self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            for botao in self._botoes_de_edicao + [self.gravar_btn]:
                botao.setEnabled(False)
                botao.setToolTip(
                    "Só para ver: outra pessoa está a editar a lista geral." if quem else
                    "Só para ver: não foi possível escrever na pasta da lista geral.")
            self.status_label.setText(
                f"{quem.get('quem', 'Um colega')} está a editar a lista geral (desde "
                f"{quem.get('desde', '?')}, no PC {quem.get('pc', '?')}): abriu só para ver e "
                "importar. Feche e volte a abrir mais tarde para a mudar." if quem else
                f"Sem acesso de escrita à pasta da lista geral ({erro_trinco}): abriu só para "
                "ver e importar.")
        else:
            gravada = (f"Última gravação: {dados['gravada_em']} por {dados['gravada_por']}. "
                       if dados["gravada_em"] else "A lista geral ainda está vazia. ")
            self.status_label.setText(
                gravada + f"Ficheiro: {self.caminho}. Só fica gravado para os colegas com "
                "«Gravar a lista geral».")

    def _montar_rodape_geral(self, layout) -> None:
        linha = QHBoxLayout()
        linha.addStretch(1)
        self.importar_btn = self._botao(
            "Importar para a minha lista…", "Copiar as linhas marcadas (caixa na Descrição) para "
            "as suas listas: pergunta para que pasta ou subpasta. A lista geral não muda.",
            self._importar_marcadas, "acao_importar")
        self.obra_btn = self._botao(
            "Pôr as marcadas na obra", "Acrescentar as linhas marcadas diretamente às ferragens "
            "da obra aberta (só passam as colunas que a lista de ferragens tem).",
            self._por_marcadas_na_obra, "lista_material_integrada")
        self.gravar_btn = self._botao(
            "Gravar a lista geral", "Gravar o que mudou na lista geral, para todos os colegas "
            "(a versão anterior fica guardada em _ARQUIVO).", self._gravar_geral, "acao_guardar")
        fechar = self._botao("Fechar", "Fechar a lista geral (pergunta se há alterações por "
                             "gravar).", self.reject, "acao_voltar")
        if self._quem_edita is not None:
            linha.addWidget(self._botao(
                "Tomar a edição", "Passar a ser você a editar a lista geral. Use só se o "
                "colega já não estiver a trabalhar nela (por exemplo, o Martelo dele fechou-se "
                "sozinho). Pede confirmação e fecha a janela: volte a abri-la para editar.",
                self._tomar_edicao, "acao_editar"))
        self.importar_btn.setEnabled(self._importar is not None)
        self.obra_btn.setEnabled(self._por_na_obra is not None)
        if self._por_na_obra is None:
            self.obra_btn.setToolTip("Só com uma obra aberta para editar na Lista Material "
                                     "Integrada.")
        for botao in (self.importar_btn, self.obra_btn, self.gravar_btn, fechar):
            linha.addWidget(botao)
        layout.addLayout(linha)

    def _tomar_edicao(self) -> None:
        if not confirmar_tomar_edicao(self, self._quem_edita):
            return
        try:
            lmi.trancar(self.caminho)
        except OSError as erro:
            self.status_label.setText(f"Não foi possível tomar a edição: {erro}")
            return
        # Fecha-se e volta-se a abrir: assim a lista é lida outra vez do ficheiro.
        QMessageBox.information(self, "Tomar a edição", "A edição da lista geral passou para "
                                "si. Volte a abrir a lista geral para a mudar.")
        super().reject()

    def _marcadas_agora(self) -> list[dict]:
        linhas = self.listas.get(self._atual, [])
        origem = f"Lista geral › {self._atual.replace(SEPARADOR_PASTAS, ' › ')}"
        resultado = []
        for r in sorted(self._linhas_marcadas()):
            if r < len(linhas):
                nova = lmi.linha_minha_lista(linhas[r])
                if not lmi.ref_fixa(nova):
                    nova["origem"] = origem
                resultado.append(nova)
        if not resultado:
            self.status_label.setText("Marque primeiro as linhas (caixa na Descrição).")
        return resultado

    def _importar_marcadas(self) -> None:
        marcadas = self._marcadas_agora()
        if not marcadas or self._importar is None:
            return
        destino = self._importar(marcadas)
        if destino:
            self._marcar(False)
            self.status_label.setText(
                f"{len(marcadas)} linha(s) importada(s) para a sua lista "
                f"«{destino.replace(SEPARADOR_PASTAS, ' › ')}».")

    def _por_marcadas_na_obra(self) -> None:
        marcadas = self._marcadas_agora()
        if not marcadas or self._por_na_obra is None:
            return
        self._por_na_obra(marcadas)
        self._marcar(False)
        self.status_label.setText(f"{len(marcadas)} linha(s) posta(s) nas ferragens da obra "
                                  "(a verde, na lista de ferragens).")

    def alterada(self) -> bool:
        return not self.so_ver and self.listas != self._gravadas

    def _gravar_geral(self) -> bool:
        if self.so_ver:
            return False
        try:
            lmi.gravar_lista_geral(self.caminho, self.listas)
        except OSError as erro:
            QMessageBox.warning(self, "Lista geral",
                                f"Não foi possível gravar a lista geral:\n{erro}")
            return False
        self._gravadas = copy.deepcopy(self.listas)
        self.status_label.setText("Lista geral gravada: os colegas já a veem assim.")
        return True

    def _pode_fechar(self) -> bool:
        if not self.alterada():
            return True
        resposta = QMessageBox.question(
            self, "Lista geral", "Mudou a lista geral e ainda não gravou.\n\nGravar agora, "
            "para todos os colegas?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            | QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Yes)
        if resposta == QMessageBox.StandardButton.Cancel:
            return False
        return resposta == QMessageBox.StandardButton.No or self._gravar_geral()

    def done(self, resultado: int) -> None:  # noqa: D102
        if not self.so_ver:
            try:
                lmi.destrancar(self.caminho)
            except OSError:
                pass
        self._guardar_estado_colunas()
        super().done(resultado)

    def reject(self) -> None:  # noqa: D102
        if self._pode_fechar():
            super().reject()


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
