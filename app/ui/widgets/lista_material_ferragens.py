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

from PySide6.QtCore import Qt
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
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)
        layout.addWidget(caixa)
        self.status_label = QLabel("Se não encontrar, feche e use «Linha livre» (escreve tudo à mão).")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        self.termo.returnPressed.connect(self._correr)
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
                                       f"{preco:.2f} €" if preco else "")):
                item = QTableWidgetItem(str(texto))
                item.setToolTip(str(texto))
                self.tabela.setItem(r, c, item)
        self.tabela.resizeColumnsToContents()
        self.status_label.setText(f"{len(self._resultados)} resultado(s). Escolha e carregue em "
                                  "Acrescentar.")

    def escolhidos(self) -> list[dict]:
        linhas = sorted({i.row() for i in self.tabela.selectedIndexes()})
        return [self._resultados[r] for r in linhas if r < len(self._resultados)]

    def quantidade(self) -> float:
        return lmi._f(lmi.avaliar(self.qt.text())) or 1.0


# ---------------------------------------------------------------------------
# As minhas listas de ferragens (preferências de cada utilizador)
# ---------------------------------------------------------------------------

class ListasFerragensDialog(QDialog):
    """As listas de ferragens de cada um (ex.: «Cozinha — enviar sempre»): criar, mudar o
    nome, tirar listas; acrescentar e tirar linhas; marcar as linhas a pôr nesta obra."""

    COLUNAS = (("descricao", "Descrição"), ("ref_phc", "Ref PHC"), ("qt", "Qt"), ("un", "UN"),
               ("obs", "Notas"), ("imagem", "Imagem (ficheiro)"))

    def __init__(self, listas: dict, parent=None, novas_linhas: list[dict] | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("As minhas listas de ferragens (só para si)")
        self.resize(1000, 600)
        self.listas: dict[str, list[dict]] = copy.deepcopy(listas or {})
        self._atual = ""
        self._a_encher = False
        layout = QVBoxLayout(self)
        explica = QLabel(
            "Ferragens e materiais que a produção costuma mandar e que não estão desenhados "
            "no iMos (réguas extra, ripa de apoio, tampas autocolantes…). Marque as linhas e "
            "carregue em «Pôr as marcadas na obra»."
        )
        explica.setWordWrap(True)
        layout.addWidget(explica)
        divisao = QSplitter(Qt.Orientation.Horizontal)
        esquerda = QWidget()
        ve = QVBoxLayout(esquerda)
        ve.addWidget(QLabel("<b>Listas</b>"))
        self.nomes = QListWidget()
        _estilo_listas(self.nomes)
        self.nomes.setToolTip("Escolha a lista para ver as linhas.")
        ve.addWidget(self.nomes, 1)
        botoes = QHBoxLayout()
        for texto, dica, funcao in (
            ("Nova…", "Criar uma lista nova.", self._nova),
            ("Nome…", "Mudar o nome da lista escolhida.", self._renomear),
            ("Tirar", "Tirar a lista escolhida (pede confirmação).", self._tirar),
        ):
            b = QPushButton(texto)
            b.setToolTip(dica)
            b.clicked.connect(funcao)
            botoes.addWidget(b)
        ve.addLayout(botoes)
        divisao.addWidget(esquerda)
        direita = QWidget()
        vd = QVBoxLayout(direita)
        self.titulo = QLabel()
        vd.addWidget(self.titulo)
        self.tabela = QTableWidget(0, len(self.COLUNAS))
        self.tabela.setHorizontalHeaderLabels([t for _c, t in self.COLUNAS])
        self.tabela.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tabela.setToolTip("Duplo clique para escrever. A caixa da 1.ª coluna marca a linha "
                               "para pôr na obra.")
        self.tabela.itemChanged.connect(self._celula_mudou)
        vd.addWidget(self.tabela, 1)
        linhas = QHBoxLayout()
        for texto, dica, funcao in (
            ("+ Linha", "Acrescentar uma linha vazia a esta lista.", self._mais_linha),
            ("Imagem…", "Escolher a imagem da linha escolhida.", self._imagem),
            ("Tirar linha", "Tirar as linhas escolhidas desta lista.", self._tirar_linha),
            ("Marcar todas", "Marcar todas as linhas para pôr na obra.", lambda: self._marcar(True)),
            ("Desmarcar", "Desmarcar todas as linhas.", lambda: self._marcar(False)),
        ):
            b = QPushButton(texto)
            b.setToolTip(dica)
            b.clicked.connect(funcao)
            linhas.addWidget(b)
        linhas.addStretch(1)
        vd.addLayout(linhas)
        divisao.addWidget(direita)
        divisao.setSizes([260, 740])
        layout.addWidget(divisao, 1)
        caixa = QDialogButtonBox()
        por = caixa.addButton("Pôr as marcadas na obra", QDialogButtonBox.ButtonRole.AcceptRole)
        por.setToolTip("Gravar as listas e acrescentar as linhas marcadas às ferragens desta obra.")
        gravar = caixa.addButton("Só gravar as listas", QDialogButtonBox.ButtonRole.ApplyRole)
        gravar.setToolTip("Gravar as listas sem pôr nada na obra.")
        cancelar = caixa.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        cancelar.setToolTip("Fechar sem gravar nada.")
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)
        self.so_gravar = False
        gravar.clicked.connect(self._so_gravar)
        layout.addWidget(caixa)
        self.status_label = QLabel("As listas ficam nas suas preferências (servem para todas as obras).")
        layout.addWidget(self.status_label)
        self.nomes.currentTextChanged.connect(self._mostrar)
        if novas_linhas:
            self._nova(novas_linhas)
        self._encher_nomes()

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
        nome, ok = QInputDialog.getText(self, "Mudar o nome", "Nome novo:", text=self._atual)
        nome = nome.strip()
        if ok and nome and nome != self._atual:
            self.listas[nome] = self.listas.pop(self._atual)
            self._atual = nome
            self._encher_nomes(nome)

    def _tirar(self) -> None:
        if not self._atual:
            return
        if QMessageBox.question(self, "Tirar lista", f"Tirar a lista «{self._atual}» das suas "
                                "listas?") != QMessageBox.StandardButton.Yes:
            return
        self.listas.pop(self._atual, None)
        self._atual = ""
        self._encher_nomes()

    # ---- linhas ----
    def _mostrar(self, nome: str) -> None:
        self._atual = nome or ""
        linhas = self.listas.get(self._atual, [])
        self._a_encher = True
        self.tabela.setRowCount(len(linhas))
        for r, linha in enumerate(linhas):
            for c, (campo, _t) in enumerate(self.COLUNAS):
                valor = linha.get(campo, "")
                texto = f"{valor:g}" if isinstance(valor, float) else str(valor or "")
                item = QTableWidgetItem(texto)
                if c == 0:
                    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                    item.setCheckState(Qt.CheckState.Unchecked)
                self.tabela.setItem(r, c, item)
        self._a_encher = False
        self.titulo.setText(f"<b>{self._atual or '(sem lista)'}</b> · {len(linhas)} linha(s)")

    def _celula_mudou(self, item: QTableWidgetItem) -> None:
        if self._a_encher or not self._atual:
            return
        linhas = self.listas[self._atual]
        if item.row() >= len(linhas):
            return
        campo = self.COLUNAS[item.column()][0]
        texto = item.text().strip()
        linhas[item.row()][campo] = (lmi._f(lmi.avaliar(texto)) or 1.0) if campo == "qt" else texto

    def _mais_linha(self) -> None:
        if not self._atual:
            self.status_label.setText("Crie ou escolha primeiro uma lista.")
            return
        self.listas[self._atual].append({"descricao": "", "ref_phc": "", "qt": 1.0, "un": "UN",
                                         "obs": "", "imagem": ""})
        self._mostrar(self._atual)
        self.tabela.setCurrentCell(self.tabela.rowCount() - 1, 0)
        self.tabela.editItem(self.tabela.item(self.tabela.rowCount() - 1, 0))

    def _imagem(self) -> None:
        r = self.tabela.currentRow()
        if not self._atual or r < 0:
            return
        ficheiro, _ = QFileDialog.getOpenFileName(self, "Imagem da ferragem", "",
                                                  "Imagens (*.jpg *.jpeg *.png *.bmp)")
        if ficheiro:
            self.listas[self._atual][r]["imagem"] = ficheiro
            self._mostrar(self._atual)

    def _tirar_linha(self) -> None:
        if not self._atual:
            return
        for r in sorted({i.row() for i in self.tabela.selectedIndexes()}, reverse=True):
            if r < len(self.listas[self._atual]):
                del self.listas[self._atual][r]
        self._mostrar(self._atual)

    def _marcar(self, marcar: bool) -> None:
        for r in range(self.tabela.rowCount()):
            self.tabela.item(r, 0).setCheckState(
                Qt.CheckState.Checked if marcar else Qt.CheckState.Unchecked)

    def _so_gravar(self) -> None:
        self.so_gravar = True
        self.accept()

    def marcadas(self) -> list[dict]:
        if self.so_gravar or not self._atual:
            return []
        linhas = self.listas.get(self._atual, [])
        return [dict(linhas[r]) for r in range(min(self.tabela.rowCount(), len(linhas)))
                if self.tabela.item(r, 0).checkState() == Qt.CheckState.Checked]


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
