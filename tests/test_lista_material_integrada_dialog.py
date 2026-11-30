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
    col = {c: i for i, (c, _t) in enumerate(d.COLUNAS_FERRAGEM)}
    assert ferragem.text(col["ref_phc"]) == "FF00003" and ferragem.text(col["qt"]) == "2"
    assert ferragem.text(col["artigo"]) == "RP_01"
    from PySide6.QtCore import Qt

    chave = ferragem.data(0, Qt.ItemDataRole.UserRole)["chave"]
    ferragem.setText(col["obs"], "levar 2 a mais")      # Notas: texto livre
    assert d.lista["ferragens_marcas"][chave]["obs"] == "levar 2 a mais"
    QApplication.processEvents()
    d._encher_ferragens()
    ferragem = d.arvore_ferragens.topLevelItem(0).child(0)
    ferragem.setText(col["qt"], "2+2")                    # contas também aqui
    QApplication.processEvents()
    d._encher_ferragens()
    ferragem = d.arvore_ferragens.topLevelItem(0).child(0)
    assert ferragem.text(col["qt"]) == "4" and "qt" in ferragem.data(0, Qt.ItemDataRole.UserRole)["editadas"]
    spp = d.arvore_ferragens.topLevelItem(1).child(0)
    assert spp.text(col["qt"]) == "3.24" and "3 cortes" in spp.text(col["cortes"])
    d.ver_fora.setChecked(True)
    assert d.arvore_ferragens.topLevelItem(0).childCount() == 2   # + cavilha fora da lista
    lmi.acrescentar_extra(d.lista, "FF09999", "Transformador LED 60 W", 2)
    d._encher_ferragens()
    assert d.arvore_ferragens.topLevelItemCount() == 4


def test_encomenda_de_orlas_editavel(janela):
    d = janela
    assert d.tabela_encomenda.rowCount() >= 1
    obs = [c for c, _t in d.COLUNAS_ENCOMENDA].index("obs")
    item = d.tabela_encomenda.item(0, obs)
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


# ---- 6.ª ronda (30-11-2026) -----------------------------------------------------------

def _sem_janelas(monkeypatch, resposta="Yes"):
    """As caixas de mensagem respondem sozinhas (os testes não têm ninguém a clicar)."""
    from PySide6.QtWidgets import QMessageBox

    avisos = []
    monkeypatch.setattr(QMessageBox, "question",
                        lambda *a, **k: getattr(QMessageBox.StandardButton, resposta))
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: avisos.append(a[2]))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: avisos.append(a[2]))
    monkeypatch.setattr(QMessageBox, "exec", lambda self: avisos.append(self.text()) or 0)
    return avisos


def test_inserir_e_apagar_renumera_e_pergunta_a_ordem(janela, monkeypatch):
    d = janela
    avisos = _sem_janelas(monkeypatch)
    ultima = d.lista["linhas"][-1]
    d._inserir_linha(ultima, copia=False)
    assert [l["id"] for l in d.lista["linhas"]] == [1, 2, 3, 4, 5]
    primeira = d.lista["linhas"][0]
    d._inserir_linha(primeira, acima=True, copia=False)
    assert d.lista["linhas"][0]["id"] == 1 and primeira["id"] == 2
    # cópia de uma linha da lista da ordem, posta no fim: pergunta se reorganiza
    d._inserir_linha(d.lista["linhas"][-1], copia=True)
    assert not avisos                                               # Fundo copiado a seguir ao Fundo: está no sítio
    d.lista["linhas"][-1]["v"]["Descricao"] = "Teto"
    d._perguntar_ordem(d.lista["linhas"][-1])
    assert avisos and "não está no sítio" in avisos[-1]


def test_depois_do_cutrite_nao_renumera(janela, monkeypatch, tmp_path):
    d = janela
    avisos = _sem_janelas(monkeypatch)
    d.caminho = tmp_path / "Lista_Material_Integrada" / "LMI_OBRA.json"
    d._revisao = []
    d._enviar_cutrite = lambda _c: None
    d._enviar_para_cutrite()
    assert lmi.ids_bloqueados(d.lista) and "Cut-Rite" in d.cabecalho.text()
    d._inserir_linha(d.lista["linhas"][0], acima=True)
    assert d.lista["linhas"][-1]["id"] == 5 and "ficou no fim" in avisos[-1]
    d._ordenar()
    assert "Não é possível ordenar" in avisos[-1]
    d._desbloquear_ids()
    assert not lmi.ids_bloqueados(d.lista)


def test_cutrite_corta_artigos_compridos(janela, monkeypatch, tmp_path):
    d = janela
    _sem_janelas(monkeypatch)
    d.caminho = tmp_path / "Lista_Material_Integrada" / "LMI_OBRA.json"
    d._revisao = []
    d._enviar_cutrite = lambda _c: None
    d.lista["linhas"][0]["v"]["Artigo"] = "RP_K_42_T3_DUPLEX_(a)_VARAO_RP_VARIAVEL"
    d._encher_pecas()
    c = lmi.COLUNAS.index("Artigo")
    assert d.tabela.item(0, c).foreground().color().name().upper() == "#C0392B"
    d._enviar_para_cutrite()
    assert d.lista["linhas"][0]["v"]["Artigo"] == "RP_K_42_T3_DUPLEX_(a)_VARAO_RP"
    assert len(d.lista["linhas"][0]["v"]["Artigo"]) == lmi.MAX_ARTIGO_CUTRITE


def test_formula_fica_com_f_e_dica(janela):
    from app.ui.dialogs.lista_material_integrada_dialog import PAPEL_FORMULA

    d = janela
    c = lmi.COLUNAS.index("Comp.")
    d.tabela.item(0, c).setText("=450+450")
    assert d.lista["linhas"][0]["v"]["Comp."] == "900"
    item = d.tabela.item(0, c)
    assert item.text() == "900" and item.data(PAPEL_FORMULA) == "450+450"
    assert "Conta: =450+450" in item.toolTip()
    d.tabela.item(0, c).setText("905")                  # valor escrito: a conta vai-se
    assert d.tabela.item(0, c).data(PAPEL_FORMULA) is None


def test_pesquisa_tem_o_x_para_limpar(janela):
    assert janela.pesquisa.isClearButtonEnabled()


def test_assistente_colar_conjuntos_sobremedida_e_limpar_orlas(janela, monkeypatch):
    from PySide6.QtWidgets import QDialog

    from app.ui.widgets import lista_material_extras as ex

    d = janela
    _selecionar(d, [0], ["Descricao"])

    class Falso(ex.ColarDialog):
        def exec(self):
            assert self.mais_comp() == 20 == self.mais_larg()      # 20 por defeito
            self.n_conjuntos.setValue(2)
            self.limpar_orlas.setChecked(True)
            self.comprimentos.setValue(2)
            self.larguras.setValue(2)
            return QDialog.DialogCode.Accepted

    monkeypatch.setattr(ex, "ColarDialog", Falso)
    d._assistente_colar()
    linha = d.lista["linhas"][0]
    assert linha["v"]["Qt."] == "4" and linha["v"]["+Comp"] == "20"
    assert linha["v"]["Orla ESQ"] == "" and linha["v"]["Colar"].endswith("_O4L")
    assert lmi.formula_de(d.lista, linha["id"], "Qt.")["f"] == "2*2"
    # editar a colagem: a janela abre com os valores dela
    vistos = {}

    class Ver(ex.ColarDialog):
        def exec(self):
            vistos.update(conj=self.conjuntos(), mais=self.mais_comp(), c=self.comprimentos.value())
            return QDialog.DialogCode.Rejected

    monkeypatch.setattr(ex, "ColarDialog", Ver)
    _selecionar(d, [0], ["Descricao"])
    d._assistente_colar()
    assert vistos == {"conj": 2, "mais": 20, "c": 2}
    _selecionar(d, [0], ["Descricao"])
    d._desfazer_colagem()
    assert d.lista["linhas"][0]["v"]["Colar"] == ""


def test_colunas_ocultas_por_tabela(janela):
    d = janela
    d.prefs["colunas_ocultas_tabelas"] = {"artigos": ["Cliente"]}
    d._encher_por_artigo()
    c = [t for _c, t in __import__("app.services.lista_material_integrada_export",
                                   fromlist=["x"]).POR_ARTIGO].index("Cliente")
    assert d.tabela_artigos.isColumnHidden(c)
    d.prefs["colunas_ocultas"] = ["Notas"]
    d._aplicar_colunas_ocultas()
    assert d.tabela.isColumnHidden(lmi.COLUNAS.index("Notas"))


def test_preferencias_lista_de_pecas_a_ocultar(janela):
    from app.ui.widgets.lista_material_extras import PreferenciasDialog

    janela_prefs = PreferenciasDialog(dict(lmi.PREFERENCIAS_PADRAO), None, janela,
                                      ["Teto", "Fundo"])
    janela_prefs._mais_descricao("Costa Gaveta")
    janela_prefs.descricoes_gaveteiro.setCurrentRow(0)
    janela_prefs._remover_descricao()
    resultado = janela_prefs.resultado()
    assert "Costa Gaveta" in resultado["descricoes_gaveteiro"]
    assert "Gaveteiro Lateral Gaveta" not in resultado["descricoes_gaveteiro"]
    assert "colunas_ocultas" not in resultado or resultado["colunas_ocultas"] == list(lmi.OCULTAS_PADRAO)


def test_previsualizacao_duas_vezes_sem_ficheiro_preso(janela):
    from app.ui.widgets.lista_material_extras import PreVisualizacaoArtigoDialog

    previa = PreVisualizacaoArtigoDialog(janela.lista, None, [], janela)
    previa._automaticas()
    previa._desenhar()
    assert "Não foi possível" not in previa.status_label.text()
    assert "::item:selected" in previa.artigos.styleSheet()


def test_encomenda_de_orlas_inserir_remover_repor(janela):
    d = janela
    antes = d.tabela_encomenda.rowCount()
    d._orla_manual(None)
    assert d.tabela_encomenda.rowCount() == antes + 1
    e = d._encomenda[0]
    d._remover_orlas([e], True)
    assert d.tabela_encomenda.rowCount() == antes
    d.ver_orlas_removidas.setChecked(True)
    assert d.tabela_encomenda.rowCount() == antes + 1
    removida = next(x for x in d._encomenda if x["removida"])
    d._remover_orlas([removida], False)
    assert not any(x["removida"] for x in d._encomenda)


def test_ferragens_vistas_livre_e_artigos(janela, monkeypatch):
    from app.ui.widgets import lista_material_ferragens as lf

    d = janela
    d.lista["ferragens_imos"] = lmi.agrupar_ferragens(FERRAGENS_PURCH, FERRAGENS_SPP,
                                                      {"10": "RP_01", "11": "RP_10"})
    d._encher_ferragens()
    for botao in d.ver_ferragens.buttons():
        if botao.property("codigo") == "artigo":
            botao.setChecked(True)
    nomes = [d.arvore_ferragens.topLevelItem(i).text(0)
             for i in range(d.arvore_ferragens.topLevelItemCount())]
    assert any(n.startswith("RP_01") for n in nomes) and any(n.startswith("RP_10") for n in nomes)
    d._ferragem_livre()
    assert d._modo_ferragens() == "tipo" and d.lista["ferragens_extra"]
    abertas = []
    monkeypatch.setattr(lf.FerragemArtigosDialog, "exec", lambda self: abertas.append(self.linhas))
    monkeypatch.setattr("app.ui.dialogs.lista_material_integrada_dialog.FerragemArtigosDialog",
                        lf.FerragemArtigosDialog)
    g = d.lista["ferragens_imos"][0]
    d._ver_artigos_ferragem(lmi.ferragens_da_lista(d.lista)[0])
    assert [(a, q) for a, _g, q in abertas[0]] == [("RP_01", 1), ("RP_10", 1)]
    assert g["chave"]
