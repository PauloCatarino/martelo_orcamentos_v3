"""Lista Material Integrada: a janela (sem ecrã) — comandos tipo Excel e separadores
novos (29-11-2026). A leitura do iMos e do Streamlit fica de fora: a lista é montada à
mão e posta no diálogo, como se tivesse sido lida."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from app.services import lista_material_integrada_service as lmi  # noqa: E402


def _linha(desc, comp, larg, ncno, *, qt="1", orla="PVC_1.0_LINHO",
           mat="AGL_MLM_LINHO_CANCUN_19MM", artigo="RP_01"):
    v = {c: "" for c in lmi.COLUNAS if c not in lmi.CALCULADAS}
    v.update({"Descricao": desc, "Material": mat, "Comp.": comp, "Larg.": larg,
              "Esp": "19.2", "Qt.": qt, "Veio": "N", "Orla ESQ": orla, "Artigo": artigo,
              "NCNO": ncno, "ISPEC": "0"})
    return {"chave": f"ncno:{ncno}", "v": v}


@pytest.fixture()
def janela(tmp_path):
    QApplication.instance() or QApplication([])
    from app.ui.dialogs.lista_material_integrada_dialog import ListaMaterialIntegradaDialog

    d = ListaMaterialIntegradaDialog(obra="OBRA", pasta_obra=tmp_path, cfg_imos=None,
                                     cabecalho={"cliente": "JF_VIVA", "ref_cliente": "1",
                                                "processo": "1885_02_01_26"})
    d.lista = lmi.nova_lista("OBRA", [
        _linha("Teto", "900", "580", "1"),
        _linha("Lateral Direita", "2307", "589", "2"),
        _linha("Porta", "2000", "400", "3", orla="PVC_1.0_LACAR", artigo="RP_10"),
        _linha("Fundo", "900", "580", "4", mat="MDF_MR_MLM_BRANCO_B3002/MA_19MM",
               orla="PVC_0.4_CARVALHO", artigo="RP_2"),
    ], ordem=lmi.ORDEM_PADRAO, cabecalho=d.cabecalho_obra)
    d._encher_tudo()
    yield d
    d.alterada = False
    d.so_ver = True
    d.close()


def _texto(d, r, coluna):
    return d.tabela.item(r, lmi.COLUNAS.index(coluna)).text()


def _selecionar(d, linhas, colunas):
    from PySide6.QtCore import QItemSelection, QItemSelectionModel

    modelo = d.tabela.selectionModel()
    modelo.clearSelection()
    for r in linhas:
        for coluna in colunas:
            c = lmi.COLUNAS.index(coluna)
            indice = d.tabela.model().index(r, c)
            modelo.select(QItemSelection(indice, indice), QItemSelectionModel.SelectionFlag.Select)
    d.tabela.setCurrentCell(linhas[0], lmi.COLUNAS.index(colunas[0]),
                            QItemSelectionModel.SelectionFlag.NoUpdate)


def test_colunas_ordem_e_calculadas(janela):
    d = janela
    titulos = [d.tabela.horizontalHeaderItem(c).text() for c in range(4)]
    assert titulos == ["ID", "Descrição", "Material", "Comp"]
    # ordenada pela lista do Excel: Lateral Direita, Teto, Fundo, Porta
    assert [_texto(d, r, "Descricao") for r in range(4)] == [
        "Lateral Direita", "Teto", "Fundo", "Porta"]
    assert _texto(d, 0, "ID") == "1"
    assert _texto(d, 0, "Esp.Mat") == "19" and _texto(d, 0, "Esp.Final") == "19"
    assert _texto(d, 0, "Cliente") == "JF_VIVA"


def test_copiar_colar_preencher_desfazer(janela):
    d = janela
    _selecionar(d, [0, 1], ["Comp.", "Larg."])
    d.tabela.acoes["copiar"]()
    assert QApplication.clipboard().text() == "2307\t589\n900\t580"
    QApplication.clipboard().setText("(1000-20)/2")
    _selecionar(d, [2, 3], ["Notas"])
    d._colar()
    assert _texto(d, 2, "Notas") == "(1000-20)/2"          # Notas não faz contas
    _selecionar(d, [2], ["Larg."])
    d._colar()
    assert _texto(d, 2, "Larg.") == "490"
    _selecionar(d, [0, 1, 2], ["Colar"])
    d.tabela.item(0, lmi.COLUNAS.index("Colar")).setText("1+2_O4L")
    _selecionar(d, [0, 1, 2], ["Colar"])
    d._preencher("baixo")
    assert [_texto(d, r, "Colar") for r in range(3)] == ["1+2_O4L"] * 3
    d._desfazer_ultima()
    assert _texto(d, 1, "Colar") == ""
    d._refazer_ultima()
    assert _texto(d, 1, "Colar") == "1+2_O4L"
    # células calculadas não se escrevem
    _selecionar(d, [0], ["Esp.Mat"])
    d._colar()
    assert _texto(d, 0, "Esp.Mat") == "19"


def test_limpar_cor_filtro_e_substituir(janela):
    d = janela
    _selecionar(d, [0], ["Orla ESQ"])
    d._limpar_celulas()
    assert _texto(d, 0, "Orla ESQ") == ""
    _selecionar(d, [1], ["Descricao"])
    d._pintar("#FFE066")
    assert d.lista["cores"] == {f"{d.lista['linhas'][1]['id']}|Descricao": "#FFE066"}
    d._filtros["Artigo"] = {"RP_10"}
    d._filtrar("")
    visiveis = [r for r in range(d.tabela.rowCount()) if not d.tabela.isRowHidden(r)]
    assert [_texto(d, r, "Descricao") for r in visiveis] == ["Porta"]
    d._limpar_filtros()
    assert not any(d.tabela.isRowHidden(r) for r in range(d.tabela.rowCount()))


def test_ordenar_e_separadores(janela, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    d = janela
    d.ordem = ["Porta", "Fundo"]
    monkeypatch.setattr(QMessageBox, "question",
                        lambda *a, **k: QMessageBox.StandardButton.Yes)
    d._ordenar()
    assert [_texto(d, r, "Descricao") for r in range(4)] == [
        "Porta", "Fundo", "Lateral Direita", "Teto"]
    assert [_texto(d, r, "ID") for r in range(4)] == ["1", "2", "3", "4"]
    assert d.tabela_resumo_orlas.rowCount() == 3
    assert d.tabela_placas.rowCount() == 2
    assert d.tabela_lacagens.rowCount() == 1
    assert d.tabela_artigos.rowCount() == 4
    assert d.tabela_artigos.horizontalHeaderItem(4).text() == "QT."
    # aviso de orla: MDF branco com PVC carvalho, e a sugestão não traz o carvalho
    assert d.tabela_orlas.rowCount() == 1
    assert "CARVALHO" not in d.tabela_orlas.item(0, 6).text()


def test_esc_nao_fecha_e_colunas_ocultas(janela):
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent

    d = janela
    d.show()
    d.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Escape,
                              Qt.KeyboardModifier.NoModifier))
    assert d.isVisible()
    d._aplicar_colunas_ocultas()
    assert d.tabela.isColumnHidden(lmi.COLUNAS.index("Grafico Orlas"))
    assert d.tabela.isColumnHidden(lmi.COLUNAS.index("Orla"))
    assert d.tabela.horizontalHeaderItem(lmi.COLUNAS.index("RP")).text() == "Posicao"


def test_revisor_espessura_e_fases(janela):
    from PySide6.QtWidgets import QTableWidgetItem

    d = janela
    linha = d.lista["linhas"][0]
    linha["v"]["Esp"] = "25.2"                           # material de 19 mm
    linha["v"]["Notas"] = "Rasgo__mm"
    d._depois_de_mudar()
    regras = {a.regra for a in d._revisao}
    assert {"espessura", "notas", "orla_cor", "lacagem"} <= regras
    material = d.tabela.item(0, lmi.COLUNAS.index("Material"))
    assert material.background().color().name().upper() == "#F8C471"
    assert "Revisor" in d.revisor_btn.text()
    d.fases.ativa = "colagens"
    d._marcar_fase("feita")
    assert lmi.estado_fase(d.lista, "colagens")["estado"] == "feita"
    assert "Fase «Colagens»" in d.lista["historico"][-1]["o_que"]
    assert isinstance(d.tabela.item(0, 0), QTableWidgetItem)


def test_exportar_pdfs_e_excel(janela, tmp_path):
    from openpyxl import load_workbook

    d = janela
    d.caminho = tmp_path / "Lista_Material_Integrada" / "LMI_OBRA.json"
    d._exportar(["pdf_pecas", "pdf_artigo", "pdf_orlas", "pdf_placas", "pdf_lacagens", "excel"])
    pasta = d.caminho.parent
    nomes = sorted(f.name for f in pasta.iterdir())
    assert "Lista_Material_OBRA_INTEGRADA.xlsx" in nomes
    assert {"LMI_OBRA_PECAS.pdf", "LMI_OBRA_POR_ARTIGO.pdf", "LMI_OBRA_ORLAS.pdf",
            "LMI_OBRA_PLACAS.pdf", "LMI_OBRA_LACAGENS.pdf"} <= set(nomes)
    livro = load_workbook(pasta / "Lista_Material_OBRA_INTEGRADA.xlsx")
    folha = livro["LISTAGEM_CUT_RITE"]
    titulos = [folha.cell(row=2, column=j).value for j in range(1, 28)]
    assert titulos[:5] == ["Descricao", "Material", "Comp", "Larg", "Qt"]
    assert titulos[18] == "ID"                          # coluna S, como no Excel
    assert folha.cell(row=3, column=1).value == "Lateral Direita"
    assert folha.cell(row=3, column=3).value == 2307
    # exportar outra vez: o anterior vai para _ARQUIVO (nada se apaga)
    d._exportar(["excel"])
    assert any((pasta / "_ARQUIVO").iterdir())
