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


FERRAGENS_PURCH = [
    {"ID": 1, "ARTICLE_ID": "FF00003", "TEXT_SHORT": "Calço Euro", "ORDER_ID": "174H7100E",
     "SUPPLIER": "BLUM", "CONTYPE": 15, "CNT": 1, "ASSOCPART": "10", "BOM_FLAG": 1,
     "CONNECTORSETNAME": "Dob_Recta"},
    {"ID": 2, "ARTICLE_ID": "FF00003", "TEXT_SHORT": "Calço Euro", "ORDER_ID": "174H7100E",
     "SUPPLIER": "BLUM", "CONTYPE": 15, "CNT": 1, "ASSOCPART": "11", "BOM_FLAG": 1},
    {"ID": 3, "ARTICLE_ID": "", "TEXT_SHORT": "Cavilha 8x35", "CONTYPE": 15, "CNT": 1,
     "BOM_FLAG": 0},
    {"ID": 4, "TEXT_SHORT": "Porta Aro Aluminio", "CONTYPE": 11, "CNT": 1, "BOM_FLAG": 1,
     "LENGTH": 2425.9, "WIDTH": 671.5, "THK": 21},
]
FERRAGENS_SPP = [
    {"ID": 5, "TEXT_SHORT": "Calha LED", "ARTICLE_ID": "phc", "CNT": 2, "CLENG": 495,
     "BOM_FLAG": 1},
    {"ID": 6, "TEXT_SHORT": "Calha LED", "ARTICLE_ID": "phc", "CNT": 1, "CLENG": 2245,
     "BOM_FLAG": 1},
]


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
    porta = next(l for l in d.lista["linhas"] if l["v"]["Descricao"] == "Porta")
    porta["v"]["Tipo_Lacagem"] = "LACADO"
    d.lista["lacagem"] = {"fornecedor": "Megamóveis", "cor": "RAL 9010"}
    d.lista["ferragens_imos"] = lmi.agrupar_ferragens(FERRAGENS_PURCH, FERRAGENS_SPP, {})
    d.lista["quebras_artigo"] = ["RP_2"]
    d._exportar(["pdf_pecas", "pdf_artigo", "pdf_orlas", "pdf_placas", "pdf_lacagens",
                 "pdf_ferragens", "excel"])
    pasta = d.caminho.parent
    nomes = sorted(f.name for f in pasta.iterdir())
    assert "Lista_Material_OBRA_INTEGRADA.xlsx" in nomes
    assert {"LMI_OBRA_PECAS.pdf", "LMI_OBRA_POR_ARTIGO.pdf", "LMI_OBRA_ORLAS.pdf",
            "LMI_OBRA_PLACAS.pdf", "LMI_OBRA_LACAGEM.pdf", "LMI_OBRA_FERRAGENS.pdf"} <= set(nomes)
    livro = load_workbook(pasta / "Lista_Material_OBRA_INTEGRADA.xlsx")
    assert {"1_FERRAGENS", "3_SPP", "Encomenda_Orlas", "ResumoOrlas"} <= set(livro.sheetnames)
    assert livro["LISTAGEM_por_Artigo"].row_breaks.brk  # a quebra antes do RP_2
    folha = livro["LISTAGEM_CUT_RITE"]
    titulos = [folha.cell(row=2, column=j).value for j in range(1, 28)]
    assert titulos[:5] == ["Descricao", "Material", "Comp", "Larg", "Qt"]
    assert titulos[18] == "ID"                          # coluna S, como no Excel
    assert folha.cell(row=3, column=1).value == "Lateral Direita"
    assert folha.cell(row=3, column=3).value == 2307
    # exportar outra vez: o anterior vai para _ARQUIVO (nada se apaga)
    d._exportar(["excel"])
    assert any((pasta / "_ARQUIVO").iterdir())


def test_placas_validacao_woodstore(janela):
    d = janela
    d._placas = {"AGL_MLM_LINHO_CANCUN_19MM": {
        "comp": 2850, "larg": 2100, "esp": 19, "codigo": "AGL_MLM_LINHO_CANCUN_19MM",
        "origem": "código igual", "estado": "igual", "disponivel": 364, "referencia": "1"}}
    d._materiais["MDF_MR_MLM_BRANCO_B3002/MA_19MM"] = {"woodstore": "nao"}
    d._encher_placas()
    titulos = [d.tabela_placas.horizontalHeaderItem(c).text() for c in range(14)]
    assert "Tracejado" not in titulos and titulos[1:7] == [
        "Material", "Código Woodstore", "Validação", "Comprimento", "Largura", "Esp"]
    linhas = {d.tabela_placas.item(r, 1).text(): r for r in range(d.tabela_placas.rowCount())}
    r = linhas["AGL_MLM_LINHO_CANCUN_19MM"]
    assert d.tabela_placas.item(r, 3).text().startswith("✔")
    assert d.tabela_placas.item(r, 4).text() == "2850"
    d._encher_revisor()
    assert any(a.regra == "woodstore" and a.gravidade == "erro" for a in d._revisao)


def test_por_artigo_gaveteiro_e_quebras(janela, monkeypatch):
    d = janela
    gaveta = d.lista["linhas"][0]
    gaveta["v"]["Descricao"] = "Gaveteiro Lateral Gaveta"
    d.prefs["ocultar_gaveteiro"] = False
    d._encher_por_artigo()
    assert d.tabela_artigos.rowCount() == 4
    monkeypatch.setattr(d, "_gravar_prefs", lambda: True)
    d.ocultar_gaveteiro.setChecked(True)
    assert d.tabela_artigos.rowCount() == 3
    from app.ui.widgets.lista_material_extras import PreVisualizacaoArtigoDialog

    previa = PreVisualizacaoArtigoDialog(d.lista, d._ocultas_artigo(), [], d)
    previa._automaticas()
    assert previa.quebras() == ["RP_2", "RP_10"]
    assert previa.paginas.widget() is not None
    assert lmi.quebras_automaticas(["RP_K_40_A", "RP_K_40_B", "RP_K_41_A"]) == ["RP_K_41_A"]


def test_ferragens_separador_e_extra(janela, monkeypatch):
    d = janela
    d.lista["ferragens_imos"] = lmi.agrupar_ferragens(FERRAGENS_PURCH, FERRAGENS_SPP, {"10": "RP_01"})
    d._encher_ferragens()
    assert d.arvore_ferragens.topLevelItemCount() == 3          # ferragens, perfis, comprados
    ferragem = d.arvore_ferragens.topLevelItem(0).child(0)
    assert ferragem.text(1) == "FF00003" and ferragem.text(3) == "2"
    from PySide6.QtCore import Qt

    ferragem.setCheckState(8, Qt.CheckState.Checked)
    assert d.lista["ferragens_marcas"][ferragem.data(0, Qt.ItemDataRole.UserRole)["chave"]]["receb"]
    spp = d.arvore_ferragens.topLevelItem(1).child(0)
    assert spp.text(3) == "3.24" and "3 cortes" in spp.text(6)
    d.ver_fora.setChecked(True)
    assert d.arvore_ferragens.topLevelItem(0).childCount() == 2   # + cavilha fora da lista
    lmi.acrescentar_extra(d.lista, "FF09999", "Transformador LED 60 W", 2)
    d._encher_ferragens()
    assert d.arvore_ferragens.topLevelItemCount() == 4


def test_encomenda_de_orlas_editavel(janela):
    d = janela
    assert d.tabela_encomenda.rowCount() >= 1
    item = d.tabela_encomenda.item(0, 5)
    item.setText("pedir 2 rolos")
    chave = item.data(0x0100)
    assert d.lista["orlas_encomenda"][chave]["obs"] == "pedir 2 rolos"
    assert d.tabela_resumo_orlas.horizontalHeaderItem(3).text() == "Larg x Esp"


def test_todos_os_botoes_tem_dica(janela):
    from PySide6.QtWidgets import QCheckBox, QPushButton

    sem = [b.text() for b in janela.findChildren(QPushButton) + janela.findChildren(QCheckBox)
           if not b.toolTip().strip()]
    assert sem == []


def test_enviar_cutrite_grava_o_excel_e_chama_a_producao(janela, tmp_path):
    from app.services import cutrite_service as cs

    d = janela
    d.caminho = tmp_path / "Lista_Material_Integrada" / "LMI_OBRA.json"
    d._revisao = []
    enviados = []
    d._enviar_cutrite = enviados.append
    d._enviar_para_cutrite()
    [caminho] = enviados
    assert caminho.name == "Lista_Material_OBRA_INTEGRADA.xlsx" and caminho.is_file()
    headers, linhas, _ = cs._load_cutrite_source_table(caminho)
    assert cs.cutrite_export_column_count(headers) == cs.CUTRITE_EXPORT_MAX_COL + 1  # com Colar
    assert linhas[0][0] == "Lateral Direita" and linhas[0][13] == "111:111:000:000"
    assert lmi.estado_fase(d.lista, "cutrite")["estado"] == "curso"


def test_assistente_colar_escreve_o_codigo(janela, monkeypatch):
    from PySide6.QtWidgets import QDialog

    from app.ui.widgets import lista_material_extras as ex

    d = janela
    _selecionar(d, [1, 2], ["Descricao"])          # Teto e Fundo

    class Falso(ex.ColarDialog):
        def exec(self):
            self.comprimentos.setValue(2)
            self.larguras.setValue(2)
            self.cnc_depois.setChecked(True)
            return QDialog.DialogCode.Accepted

    monkeypatch.setattr(ex, "ColarDialog", Falso)
    d._assistente_colar()
    ids = [l["id"] for l in d.lista["linhas"] if l["v"]["Colar"]]
    assert len(ids) == 2
    codigo = d.lista["linhas"][1]["v"]["Colar"]
    assert codigo.endswith("_O4L_CNC") and "Orla depois de colar" in d.lista["linhas"][1]["v"]["Notas"]
    assert d.lista_conjuntos.count() == 1
    assert "Orla DEPOIS de colar" in d.texto_conjunto.text()


def test_por_artigo_cor_so_em_id_e_artigo(janela):
    d = janela
    fundo_id = d.tabela_artigos.item(0, 0).background().color().name().upper()
    fundo_artigo = d.tabela_artigos.item(0, 1).background().color().name().upper()
    assert fundo_id == fundo_artigo != "#000000"
    from PySide6.QtCore import Qt
    assert d.tabela_artigos.item(0, 2).background().style() == Qt.BrushStyle.NoBrush


def test_larguras_memorizadas(janela, monkeypatch):
    d = janela
    gravadas = []
    monkeypatch.setattr(d, "_gravar_prefs_silencioso", lambda: gravadas.append(dict(d.prefs)))
    d._registar_sempre = True
    c = lmi.COLUNAS.index("Material")
    d.tabela.setColumnWidth(c, 333)
    assert d.prefs["larguras"]["pecas"]["Material"] == 333
    d._timer_larguras.timeout.emit()
    assert gravadas and gravadas[-1]["larguras"]["pecas"]["Material"] == 333
    d._registar_sempre = False
    d.tabela.setColumnWidth(c, 50)                  # automático (sem rato): não conta
    assert d.prefs["larguras"]["pecas"]["Material"] == 333
    d._encher_pecas()                               # ao voltar a encher, repõe a do utilizador
    assert d.tabela.columnWidth(c) == 333
    d.prefs["larguras"]["artigos"] = {"Notas": 401}
    d._encher_por_artigo()
    assert d.tabela_artigos.columnWidth(10) == 401
