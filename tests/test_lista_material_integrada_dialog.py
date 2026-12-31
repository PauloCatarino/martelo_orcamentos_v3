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
    # Uma linha da IDBSPP = um perfil (o CNT não conta, como na lista .rdl).
    {"ID": 5, "TEXT_SHORT": "Calha LED", "ARTICLE_ID": "phc", "CNT": 1, "CLENG": 495,
     "BOM_FLAG": 1},
    {"ID": 51, "TEXT_SHORT": "Calha LED", "ARTICLE_ID": "phc", "CNT": 1, "CLENG": 495,
     "BOM_FLAG": 1},
    {"ID": 6, "TEXT_SHORT": "Calha LED", "ARTICLE_ID": "phc", "CNT": 1, "CLENG": 2245,
     "BOM_FLAG": 1},
]


@pytest.fixture(autouse=True)
def _fases_do_cutrite_sem_janela(monkeypatch):
    # Depois de enviar para o Cut-Rite abre uma janela modal: nos testes responde «Agora não».
    from PySide6.QtWidgets import QDialog

    from app.ui.dialogs import lista_material_integrada_dialog as mod

    monkeypatch.setattr(mod.FasesCutriteDialog, "exec",
                        lambda self: QDialog.DialogCode.Rejected)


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


def test_filtro_de_coluna_so_lista_valores_das_linhas_a_vista(janela, monkeypatch):
    """Como no Excel: com «Artigo» filtrado, o filtro de «Material» só mostra os materiais
    desse artigo; o da própria coluna «Artigo» continua a mostrar todos."""
    from app.ui.dialogs import lista_material_integrada_dialog as modulo

    d = janela
    vistos = {}

    class Falsa:
        def __init__(self, titulo, valores, escolhidos, parent=None):
            vistos[titulo] = valores

        def exec(self):
            return 0                                   # Cancelar: não muda o filtro

    monkeypatch.setattr(modulo, "FiltroColunaDialog", Falsa)
    c_art, c_mat = lmi.COLUNAS.index("Artigo"), lmi.COLUNAS.index("Material")
    todos = lambda c: {d.tabela.item(r, c).text() for r in range(d.tabela.rowCount())}  # noqa: E731
    assert len(todos(c_mat)) > 1 and len(todos(c_art)) > 1
    d._filtros["Artigo"] = {"RP_2"}
    d._filtrar("")
    d._filtro_coluna(c_mat)
    d._filtro_coluna(c_art)
    assert vistos[d._titulo("Material")] == ["MDF_MR_MLM_BRANCO_B3002/MA_19MM"]
    assert set(vistos[d._titulo("Artigo")]) == todos(c_art)
    # a pesquisa geral também limita a lista
    d._limpar_filtros()
    d.pesquisa.setText("Fundo")
    d._filtro_coluna(c_art)
    assert vistos[d._titulo("Artigo")] == ["RP_2"]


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
    pasta = tmp_path  # a pasta principal da obra
    nomes = sorted(f.name for f in pasta.iterdir())
    assert "LMI_OBRA_LISTA_MATERIAL.xlsx" in nomes
    assert {"LMI_OBRA_PECAS.pdf", "LMI_OBRA_POR_ARTIGO.pdf", "LMI_OBRA_ORLAS.pdf",
            "LMI_OBRA_PLACAS.pdf", "LMI_OBRA_LACAGEM.pdf", "LMI_OBRA_FERRAGENS.pdf"} <= set(nomes)
    livro = load_workbook(pasta / "LMI_OBRA_LISTA_MATERIAL.xlsx")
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
    assert d.tabela_resumo_orlas.horizontalHeaderItem(4).text() == "Larg x Esp"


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
    assert caminho.parent == tmp_path
    # O botão CUT-RITE não pode confundir este Excel com o da Lista Material_IMOS.
    with pytest.raises(ValueError):
        cs.find_lista_material_workbook(tmp_path, nome_enc_imos="OBRA")
    assert caminho.name == "LMI_OBRA_LISTA_MATERIAL.xlsx" and caminho.is_file()
    headers, linhas, _ = cs._load_cutrite_source_table(caminho)
    assert cs.cutrite_export_column_count(headers) == cs.CUTRITE_EXPORT_MAX_COL + 1  # com Colar
    assert linhas[0][0] == "Lateral Direita" and linhas[0][13] == "111:111:000:000"
    assert lmi.estado_fase(d.lista, "cutrite")["estado"] == "curso"


def test_enviar_cutrite_deixa_marcar_as_fases_feitas(janela, tmp_path, monkeypatch):
    # O Paulo, 05-12-2026: a obra que vai para corte está preparada; o Custo da obra e
    # «Fechar a lista» ficam para quando for arquivada.
    from PySide6.QtWidgets import QDialog

    from app.ui.dialogs import lista_material_integrada_dialog as mod

    d = janela
    d.caminho = tmp_path / "Lista_Material_Integrada" / "LMI_OBRA.json"
    d._revisao = []
    d._enviar_cutrite = lambda _c: None
    lmi.marcar_fase(d.lista, "lacagens", "saltada", "Obra sem lacagem")
    vistas = {}

    def responder(janela_fases):
        vistas.update({c: (x.isChecked(), x.isEnabled()) for c, x in janela_fases.caixas.items()})
        janela_fases.caixas["artigo"].setChecked(False)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(mod.FasesCutriteDialog, "exec", responder)
    d._enviar_para_cutrite()
    assert "custo" not in vistas and "fechar" not in vistas
    assert vistas["cutrite"] == (True, True) and vistas["exportar"] == (False, True)
    assert vistas["lacagens"] == (True, False)  # já saltada: fica como está
    estados = {c: lmi.estado_fase(d.lista, c)["estado"] for c, _n in lmi.FASES}
    assert estados["verificar"] == estados["cutrite"] == "feita"
    assert estados["lacagens"] == "saltada"
    assert estados["artigo"] == estados["exportar"] == estados["custo"] == "por"


def test_envio_para_o_cutrite_que_nao_comeca_nao_marca_a_lista(janela, tmp_path, monkeypatch):
    """Auditoria de 31-12-2026: a Produção recusa o envio (outro a decorrer, nome do plano em
    falta…) e a lista ficava dada como enviada, com os IDs presos."""
    from app.ui.dialogs import lista_material_integrada_dialog as mod

    d = janela
    d.caminho = tmp_path / "Lista_Material_Integrada" / "LMI_OBRA.json"
    d._revisao = []
    d._enviar_cutrite = lambda _c: False
    monkeypatch.setattr(mod.FasesCutriteDialog, "exec",
                        lambda self: pytest.fail("não há fases para dar por feitas"))
    d._enviar_para_cutrite()
    assert lmi.ids_bloqueados(d.lista) is None
    assert lmi.estado_fase(d.lista, "cutrite")["estado"] == "por"
    assert "falhou" in d.status_label.text()


def test_envio_para_o_cutrite_que_falha_desfaz_so_o_que_marcou(janela, tmp_path, monkeypatch):
    """29-12-2026, obra 2150_01_01: o Cut-Rite não gravou o plano e a lista ficou «enviada»."""
    from PySide6.QtWidgets import QDialog

    from app.ui.dialogs import lista_material_integrada_dialog as mod

    d = janela
    d.caminho = tmp_path / "Lista_Material_Integrada" / "LMI_OBRA.json"
    d._revisao = []
    d._enviar_cutrite = lambda _c: True                 # começou; o resultado vem depois
    monkeypatch.setattr(mod.FasesCutriteDialog, "exec", lambda self: QDialog.DialogCode.Accepted)
    d._enviar_para_cutrite()
    assert lmi.ids_bloqueados(d.lista) and lmi.estado_fase(d.lista, "cutrite")["estado"] == "feita"
    d.envio_cutrite_falhou()                            # é a Produção que chama, quando falha
    assert lmi.ids_bloqueados(d.lista) is None
    assert lmi.estado_fase(d.lista, "cutrite")["estado"] == "por"
    assert "falhou" in d.lista["historico"][-1]["o_que"]
    d.envio_cutrite_falhou()                            # chamada a mais: não mexe em nada
    assert len([h for h in d.lista["historico"] if "falhou: a lista" in h["o_que"]]) == 1

    # Lista já enviada antes (etiquetas feitas): um novo envio que falha não solta os IDs.
    d._enviar_para_cutrite()
    preso = lmi.ids_bloqueados(d.lista)
    d._enviar_para_cutrite()
    d.envio_cutrite_falhou()
    assert lmi.ids_bloqueados(d.lista) == preso
    assert lmi.estado_fase(d.lista, "cutrite")["estado"] == "feita"


def test_producao_avisa_a_lista_quando_o_cutrite_falha(monkeypatch):
    from types import SimpleNamespace

    from app.ui.pages import producao_page as pp

    avisadas = []
    monkeypatch.setattr(pp.QMessageBox, "critical", lambda *a, **k: None)
    monkeypatch.setattr(pp.QMessageBox, "information", lambda *a, **k: None)
    lista = SimpleNamespace(envio_cutrite_falhou=lambda: avisadas.append("OBRA"))
    pagina = SimpleNamespace(_cutrite_dialog=None, status_label=SimpleNamespace(setText=lambda _t: None),
                             _listas_integradas={"OBRA": lista}, _cutrite_lista="OBRA")
    pp.ProducaoPage._cutrite_falhou(pagina, "sem .mpd")
    assert avisadas == ["OBRA"]
    pagina._cutrite_lista = None                        # envio pelo botão da Produção: ninguém a avisar
    pp.ProducaoPage._cutrite_falhou(pagina, "sem .mpd")
    assert avisadas == ["OBRA"]
    # outro envio a decorrer: devolve False e a lista sabe que não foi enviada
    pagina._cutrite_thread = object()
    assert pp.ProducaoPage._enviar_cutrite(pagina, fonte_excel=None, contexto={"processo_id": 1}) is False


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


# ---- 8.ª ronda (30-11-2026) -----------------------------------------------------------

def test_linha_do_tempo_abre_orlas_e_ferragens(janela):
    d = janela
    d._fase_escolhida("orlas")
    assert d.separadores.currentWidget() is d.pagina_orlas
    d._fase_escolhida("ferragens")
    assert d.separadores.currentWidget() is d.pagina_ferragens
    d._fase_escolhida("colagens")
    assert d.separadores.currentWidget() is d.pagina_colagens


def test_copiar_linha_inteira_e_inserir_abaixo(janela, monkeypatch):
    d = janela
    _sem_janelas(monkeypatch)
    _selecionar(d, [0], ["Descricao"])
    descricao = _texto(d, 0, "Descricao")
    d._copiar_linhas()
    texto = QApplication.clipboard().text()
    assert not texto.startswith("ID\t") and descricao in texto    # sem títulos
    d.tabela.setCurrentCell(2, lmi.COLUNAS.index("Descricao"))
    antes = len(d.lista["linhas"])
    d._inserir_copiadas()
    assert len(d.lista["linhas"]) == antes + 1
    assert d.lista["linhas"][3]["v"]["Descricao"] == descricao
    assert [l["id"] for l in d.lista["linhas"]] == list(range(1, antes + 2))


def test_copiar_para_colar_no_cutrite_igual_ao_envio(janela, tmp_path):
    """A cópia à mão leva as mesmas colunas, pela mesma ordem, do Excel do «Enviar Cut-Rite»."""
    from openpyxl import load_workbook
    from PySide6.QtCore import Qt

    from app.services import lista_material_integrada_export as exportar

    d = janela
    d.lista["linhas"][1]["v"]["Notas"] = "linha 1\nlinha 2\tfim"     # não pode desalinhar
    antes = lmi.ids_bloqueados(d.lista)
    _selecionar(d, [0, 1], ["Notas"])                    # seleção parcial: vão as linhas inteiras
    d._copiar_para_cutrite()
    copiadas = [t.split("\t") for t in QApplication.clipboard().text().split("\r\n")]
    assert len(copiadas) == 2
    assert lmi.ids_bloqueados(d.lista) == antes          # copiar não prende a ordem dos IDs

    folha = load_workbook(exportar.excel(tmp_path / "envio.xlsx", d.lista))["LISTAGEM_CUT_RITE"]
    ids = [int(d.tabela.item(r, 0).data(Qt.ItemDataRole.UserRole)) for r in (0, 1)]
    do_excel = {f[18]: f for f in folha.iter_rows(min_row=3, values_only=True)}   # coluna S = ID
    for ident, campos in zip(ids, copiadas):
        assert len(campos) == len(exportar.EXCEL_CUTRITE)
        for (coluna, _t), campo, celula in zip(exportar.EXCEL_CUTRITE, campos, do_excel[ident]):
            if coluna == "Notas":
                assert campo.split() == str(celula or "").split()
            elif coluna in exportar.NUMEROS and campo:
                assert float(campo) == float(celula)
            else:
                assert campo == str(celula if celula is not None else "")
    assert copiadas[0][0] == _texto(d, 0, "Descricao")   # cola-se a partir da Descrição


def test_rodape_contagem_soma_media(janela):
    d = janela
    _selecionar(d, [0, 1], ["Comp.", "Larg."])
    texto = d.barra_selecao.text()
    for parte in ("Seleção", "Soma", "Média", "Contagem", "4 células"):
        assert parte in texto
    assert "4.376" in texto                     # 900 + 580 + 2307 + 589
    assert d._numero_da_celula("1.298,35 €") == 1298.35
    assert d._numero_da_celula("19.2") == 19.2 and d._numero_da_celula("RP_01") is None


def test_lacagem_com_as_opcoes_do_excel_e_das_preferencias(janela):
    d = janela
    d._encher_lacagens()
    combo = d.tabela_lacagens.cellWidget(0, 8)
    opcoes = [combo.itemData(i) for i in range(combo.count())]
    assert "A-1 Face + Topos" in opcoes and "E- Outro" in opcoes
    d.prefs["tipos_lacagem"] = ["Só uma face"]
    d._encher_lacagens()
    combo = d.tabela_lacagens.cellWidget(0, 8)
    assert [combo.itemData(i) for i in range(combo.count())] == ["", "Só uma face"]


def test_ferragens_imagem_euro_perfis_por_artigo_e_tab(janela, monkeypatch):
    from PySide6.QtCore import Qt

    d = janela
    spp = [{"ID": i, "TEXT_SHORT": "Varao SILK", "ARTICLE_ID": "FF00888", "CNT": 1, "CLENG": 850,
            "WIDTH": 15, "THK": 31, "ASSOCPART": "10", "BOM_FLAG": 1} for i in (7, 8)]
    d.lista["ferragens_imos"] = lmi.agrupar_ferragens(FERRAGENS_PURCH, spp, {"10": "RP_01"})
    d.lista["ferragens_marcas"] = {d.lista["ferragens_imos"][0]["chave"]: {"preco": "1.5"}}
    d._encher_ferragens()
    col = {c: i for i, (c, _t) in enumerate(d.COLUNAS_FERRAGEM)}
    assert d.COLUNAS_FERRAGEM[0][0] == "imagem" and col["ref_phc"] == 1
    ferragem = d.arvore_ferragens.topLevelItem(0).child(0)
    assert ferragem.text(col["preco"]).endswith("€") and ferragem.text(col["total"]).endswith("€")
    perfil = d.arvore_ferragens.topLevelItem(1).child(0)
    assert perfil.childCount() == 1                               # 2 cortes de 850 no RP_01
    corte = perfil.child(0)
    assert corte.text(col["qt"]) == "2" and corte.text(col["artigo"]) == "RP_01"
    assert corte.text(col["cortes"]) == "850 x 15 x 31 mm"
    # Tab: da Ref PHC passa à Descrição; da última editável passa à linha de baixo
    arvore = d.arvore_ferragens
    proxima = arvore.proxima_celula(ferragem, col["ref_phc"], 1)
    assert proxima == (ferragem, col["descricao"])
    fim = arvore.proxima_celula(ferragem, col["preco"], 1)
    assert fim[0] is not ferragem and fim[1] == col["ref_phc"]
    assert arvore.proxima_celula(ferragem, col["descricao"], -1) == (ferragem, col["ref_phc"])
    assert not d._celula_ferragem_editavel(arvore.indexFromItem(ferragem, col["imagem"]))
    assert d._celula_ferragem_editavel(arvore.indexFromItem(ferragem, col["artigo"]))
    # mudar uma célula atualiza a linha sem refazer a árvore (o Tab continua)
    ferragem.setText(col["cortes"], "4 x 900")
    assert arvore.topLevelItem(0).child(0) is ferragem
    chave = ferragem.data(0, Qt.ItemDataRole.UserRole)["chave"]
    assert d.lista["ferragens_marcas"][chave]["cortes_texto"] == "4 x 900"
    assert ferragem.text(col["cortes"]) == "4 x 900"


def test_ferragens_copiar_inserir_eliminar_e_colar_imagem(janela, monkeypatch, tmp_path):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage

    d = janela
    d.caminho = tmp_path / "Lista_Material_Integrada" / "LMI_OBRA.json"
    d.lista["ferragens_imos"] = lmi.agrupar_ferragens(FERRAGENS_PURCH, [], {"10": "RP_01"})
    d._encher_ferragens()
    ferragem = d.arvore_ferragens.topLevelItem(0).child(0)
    d.arvore_ferragens.setCurrentItem(ferragem)
    ferragem.setSelected(True)
    d._copiar_ferragens()
    assert not QApplication.clipboard().text().startswith("Imagem")
    d._inserir_ferragens_copiadas()
    extras = d.lista["ferragens_extra"]
    assert len(extras) == 1 and extras[0]["ref_phc"] == "FF00003"
    imagem = QImage(20, 20, QImage.Format.Format_RGB32)
    imagem.fill(0xFF8800)
    QApplication.clipboard().setImage(imagem)
    g = next(x for x in lmi.ferragens_da_lista(d.lista) if x["chave"] == extras[0]["chave"])
    d._colar_imagem_ferragem(g)
    assert extras[0]["imagem_lista"].startswith("_IMAGENS/")
    assert (d.caminho.parent / extras[0]["imagem_lista"]).is_file()
    d._eliminar_ferragens([g])
    assert d.lista["ferragens_extra"] == []
    assert d.arvore_ferragens.topLevelItem(0).child(0).data(0, Qt.ItemDataRole.UserRole)


def test_etiqueta_de_palete_editavel(janela, tmp_path):
    d = janela
    d.caminho = tmp_path / "Lista_Material_Integrada" / "LMI_OBRA.json"
    d._encher_palete()
    assert d.campos_palete["processo"].text() == "OBRA"
    assert d.campos_palete["ref_cliente"].text() == "1"
    d.campos_palete["peso"].setText("85")
    d._campo_palete_mudou("peso")
    assert d.lista["palete"]["peso"] == "85" and d.alterada
    d._exportar(["pdf_palete"])
    assert (tmp_path / "LMI_OBRA_ETIQUETA_PALETE.pdf").is_file()


def test_ferramentas_rasgos_e_agrupar(janela, monkeypatch):
    from app.ui.dialogs import lista_material_integrada_dialog as modulo

    d = janela
    _sem_janelas(monkeypatch)
    d.lista["linhas"][0]["v"].update({"Descricao": "Gaveteiro Fundo Gaveta",
                                      "Material": "MDF_CRU_10MM", "RP": "P1"})
    d.lista["linhas"][1]["v"].update({"Descricao": "Gaveteiro Lateral Gaveta", "RP": "P1",
                                      "Notas": "Rasgo__mm"})

    class Rasgos(modulo.RasgosDialog):
        def exec(self):
            self._restantes(True)
            return 1

    monkeypatch.setattr(modulo, "RasgosDialog", Rasgos)
    d._corrigir_rasgos()
    assert d.lista["linhas"][1]["v"]["Notas"] == "Rasgo 11mm"
    d.lista["linhas"][2]["v"].update({"Descricao": "Gaveteiro Vista", "Comp.": "500",
                                      "Larg.": "200", "Material": "M", "Qt.": "1"})
    d.lista["linhas"][3]["v"].update({"Descricao": "Gaveteiro Vista", "Comp.": "500",
                                      "Larg.": "200", "Material": "M", "Qt.": "2"})

    class Agrupar(modulo.AgruparGaveteiroDialog):
        def exec(self):
            assert self.estatisticas["Gaveteiro Vista"] == (2, 1)
            self.caixas["Gaveteiro Vista"].setChecked(True)
            return 1

    monkeypatch.setattr(modulo, "AgruparGaveteiroDialog", Agrupar)
    d._agrupar_gaveteiro()
    vistas = [l for l in lmi.linhas_ativas(d.lista) if l["v"]["Descricao"] == "Gaveteiro Vista"]
    assert len(vistas) == 1 and vistas[0]["v"]["Qt."] == "3"

    # O Paulo, 05-12-2026: depois de usadas, repetem-se sozinhas ao ler o iMos outra vez.
    assert set(lmi.ferramentas_usadas(d.lista)) == {"rasgos", "agrupar"}
    d.lista["linhas"][1]["v"]["Notas"] = "Rasgo__mm"          # o iMos voltou a trazer o rasgo
    nova = dict(vistas[0], id=99, v={**vistas[0]["v"], "Qt.": "1"}, chave="ncno:99")
    d.lista["linhas"].append(nova)                            # e mais uma vista igual

    def nao_abrir(*_a, **_k):
        raise AssertionError("não devia abrir a janela")

    monkeypatch.setattr(modulo, "RasgosDialog", nao_abrir)
    monkeypatch.setattr(modulo, "AgruparGaveteiroDialog", nao_abrir)
    d._depois_de_importar()
    assert d.lista["linhas"][1]["v"]["Notas"] == "Rasgo 11mm"
    vistas = [l for l in lmi.linhas_ativas(d.lista) if l["v"]["Descricao"] == "Gaveteiro Vista"]
    assert len(vistas) == 1 and vistas[0]["v"]["Qt."] == "4"
    assert "Repetido depois de ler o iMos" in d.status_label.text()
    d._desfazer_ultima()  # Ctrl+Z volta a como o iMos trouxe
    assert d.lista["linhas"][1]["v"]["Notas"] == "Rasgo__mm"


def test_previsualizacao_com_quebras_por_linha(janela):
    from app.ui.widgets.lista_material_ferramentas import PreVisualizacaoArtigoDialog

    d = janela
    previa = PreVisualizacaoArtigoDialog(d.lista, None, [], d, colunas_ocultas=["Cliente"])
    assert previa.linhas.rowCount() == len(previa.pares)
    previa._alternar_quebra(2)
    assert previa.quebras_linhas() == [previa.pares[2][1]["id"]]
    assert 2 in previa.linhas.manuais
    previa._mover_quebra(2, 3)
    assert previa.quebras_linhas() == [previa.pares[3][1]["id"]]
    previa._limpar()
    assert previa.quebras_linhas() == [] and previa.quebras() == []
    assert previa.isMaximized() or previa.windowState() & previa.windowState().WindowMaximized


def test_catalogo_enter_procura_e_nao_acrescenta(janela):
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent

    from app.ui.widgets.lista_material_ferragens import CatalogoFerragensDialog

    procuras = []
    janela_cat = CatalogoFerragensDialog(
        lambda termo: procuras.append(termo) or [{"origem": "PHC", "ref_phc": "FF1",
                                                 "descricao": "Corrediça 450", "un": "UN"}], janela)
    janela_cat.show()
    janela_cat.termo.setFocus()
    janela_cat.termo.setText("corrediça")
    QApplication.sendEvent(janela_cat, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return,
                                                 Qt.KeyboardModifier.NoModifier))
    assert procuras == ["corrediça"] and janela_cat.result() == 0
    assert janela_cat.tabela.rowCount() == 1
    janela_cat.close()


def test_as_minhas_listas_colunas_e_imagens(janela, tmp_path):
    from PySide6.QtGui import QImage

    from app.ui.widgets.lista_material_ferragens import ListasFerragensDialog

    listas = {"Enviar sempre": [{"descricao": "Régua extra", "ref_phc": "", "qt": 2.0, "un": "UN",
                                 "obs": "", "imagem": ""}]}
    dialogo = ListasFerragensDialog(listas, janela, pasta_imagens=tmp_path, utilizador="paulo",
                                    estado_colunas={"ocultas": ["obs"]})
    col_obs = [c for c, _t in dialogo.COLUNAS].index("obs")
    assert dialogo.tabela.isColumnHidden(col_obs)
    assert dialogo.tabela.horizontalHeader().sectionsMovable()
    imagem = QImage(16, 16, QImage.Format.Format_RGB32)
    imagem.fill(0x3366CC)
    # A área de transferência do Windows é partilhada e às vezes está ocupada por outro
    # programa: tenta-se algumas vezes antes de dar o teste como falhado.
    colou = False
    for _ in range(20):
        QApplication.clipboard().setImage(imagem)
        QApplication.processEvents()
        if dialogo._colar_imagem(0):
            colou = True
            break
    assert colou
    caminho = dialogo.listas["Enviar sempre"][0]["imagem"]
    assert caminho.startswith(str(tmp_path / "paulo" / "Enviar_sempre"))
    dialogo.tabela.item(0, dialogo.COL_MARCA).setCheckState(
        __import__("PySide6.QtCore", fromlist=["Qt"]).Qt.CheckState.Checked)
    dialogo.accept()
    assert dialogo.marcadas()[0]["descricao"] == "Régua extra"
    assert dialogo.estado_colunas["ocultas"] == ["obs"]


def test_preferencias_lacagem_gaveteiro_e_rasgos(janela):
    from app.ui.widgets.lista_material_extras import PreferenciasDialog

    prefs = PreferenciasDialog(dict(lmi.PREFERENCIAS_PADRAO), None, janela, ["Teto"])
    prefs.tipos_lacagem._mais("F- Verniz")
    prefs.rasgos_folga.setValue(2)
    prefs.agrupar_quando.setChecked(False)
    resultado = prefs.resultado()
    assert resultado["tipos_lacagem"][-1] == "F- Verniz" and "A-1 Face + Topos" in resultado["tipos_lacagem"]
    assert resultado["rasgos_folga"] == 2 and resultado["agrupar_quando"] == "nunca"
    assert resultado["rasgos_fundos"][0] == "Gaveteiro Fundo Gaveta"


def test_contorno_numero_da_aresta_fica_fora_da_peca():
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QPolygonF

    from app.ui.widgets.colagem_desenho import ContornoPeca, posicao_numero_aresta

    quadrado = QPolygonF([QPointF(0, 0), QPointF(100, 0), QPointF(100, 100), QPointF(0, 100)])
    for p0, p1 in ((QPointF(0, 0), QPointF(100, 0)), (QPointF(100, 0), QPointF(100, 100)),
                   (QPointF(100, 100), QPointF(0, 100)), (QPointF(0, 100), QPointF(0, 0))):
        ponto = posicao_numero_aresta(p0, p1, quadrado, 15)
        assert not quadrado.containsPoint(ponto, Qt.FillRule.OddEvenFill)
    # Peça em L: o número da aresta do canto de dentro também fica fora da peça.
    em_l = QPolygonF([QPointF(0, 0), QPointF(100, 0), QPointF(100, 45), QPointF(50, 45),
                      QPointF(50, 80), QPointF(0, 80)])
    ponto = posicao_numero_aresta(QPointF(100, 45), QPointF(50, 45), em_l, 10)
    assert not em_l.containsPoint(ponto, Qt.FillRule.OddEvenFill) and ponto.y() > 45
    w = ContornoPeca()
    w.resize(500, 500)
    w.mostrar([(0, 0, 0, 0), (610, 0, 0, 1), (610, 1800, 0, 2), (0, 1800, 0, 3), (0, 0, 0, 4)],
              {3}, "")
    assert not w.grab().isNull()


def test_pesquisa_filtra_o_separador_ferragens(janela):
    d = janela
    d.lista["ferragens_imos"] = lmi.agrupar_ferragens(FERRAGENS_PURCH, FERRAGENS_SPP, {"10": "RP_01"})
    d._encher_ferragens()
    d.separadores.setCurrentWidget(d.pagina_ferragens)
    d.pesquisa.setText("calha")
    arvore = d.arvore_ferragens
    vistos = [arvore.topLevelItem(i).child(k).text(3) for i in range(arvore.topLevelItemCount())
              if not arvore.topLevelItem(i).isHidden()
              for k in range(arvore.topLevelItem(i).childCount())
              if not arvore.topLevelItem(i).child(k).isHidden()]
    assert vistos and all("calha" in " ".join(
        arvore.topLevelItem(i).child(k).text(c) for c in range(arvore.columnCount())).casefold()
        for i in range(arvore.topLevelItemCount()) for k in range(arvore.topLevelItem(i).childCount())
        if not arvore.topLevelItem(i).child(k).isHidden())
    assert arvore.topLevelItem(0).isHidden()          # o grupo Ferragens não tem calhas
    assert "Pesquisar em ferragens" in d.pesquisa.placeholderText()
    d._encher_ferragens()                             # refazer a árvore mantém a pesquisa
    assert arvore.topLevelItem(0).isHidden()
    d.pesquisa.clear()
    assert not arvore.topLevelItem(0).isHidden()
    # As Peças não ficaram filtradas pela pesquisa das ferragens
    d.separadores.setCurrentIndex(0)
    assert not any(d.tabela.isRowHidden(r) for r in range(d.tabela.rowCount()))


def test_clicar_numa_cor_da_legenda_filtra_as_pecas(janela):
    d = janela
    d.tabela.item(0, lmi.COLUNAS.index("Comp.")).setText("950")    # editada na lista
    QApplication.processEvents()
    d._encher_pecas()
    d.botoes_cor["editada"].setChecked(True)
    visiveis = [r for r in range(d.tabela.rowCount()) if not d.tabela.isRowHidden(r)]
    assert visiveis == [0]
    d.botoes_cor["editada"].setChecked(False)
    assert not any(d.tabela.isRowHidden(r) for r in range(d.tabela.rowCount()))
    d.botoes_cor["nova"].setChecked(True)                           # nenhuma nova
    assert all(d.tabela.isRowHidden(r) for r in range(d.tabela.rowCount()))
    d._limpar_filtros()
    assert not d.botoes_cor["nova"].isChecked()
    assert not any(d.tabela.isRowHidden(r) for r in range(d.tabela.rowCount()))


# ---- melhorias depois dos testes do Pedro (01-12-2026) --------------------------------

def test_atualizar_do_imos_pede_confirmacao(janela, monkeypatch):
    d = janela
    _sem_janelas(monkeypatch, resposta="No")
    lidas = []
    monkeypatch.setattr(d, "_ler_imos", lambda: lidas.append(1))
    d._atualizar_do_imos()
    assert lidas == [] and "cancelado" in d.status_label.text()
    _sem_janelas(monkeypatch, resposta="Yes")
    d._atualizar_do_imos()
    assert lidas == [1]


def test_gravar_regista_quem_alterou_e_sem_caixa_das_apagadas(janela, tmp_path):
    d = janela
    assert not hasattr(d, "ver_apagadas")
    d.caminho = tmp_path / "Lista_Material_Integrada" / "LMI_OBRA.json"
    d._marcar_gravada()
    d.lista["linhas"][0]["v"]["Notas"] = "nota nova"
    d.alterada = True
    d._gravar()
    assert d.lista["historico"][-1]["o_que"] == "Alterações gravadas: 1 célula(s) nas Peças"
    assert d.historico.toPlainText().startswith("Criada por")
    d._gravar()                                    # sem mudanças: não escreve outra linha
    assert sum("Alterações gravadas" in h["o_que"] for h in d.lista["historico"]) == 1


def test_ferragens_inserir_vazia_acima_e_copiadas_abaixo(janela):
    d = janela
    d.lista["ferragens_imos"] = lmi.agrupar_ferragens(FERRAGENS_PURCH, [], {"10": "RP_01"})
    d._encher_ferragens()
    primeira = lmi.ferragens_da_lista(d.lista)[0]
    d._ferragem_livre(primeira, "acima")
    lista = lmi.ferragens_da_lista(d.lista)
    assert lmi.e_extra(lista[0]) and lista[1]["chave"] == primeira["chave"]
    assert lista[0]["tipo"] == primeira["tipo"]    # no mesmo grupo, não no Extra
    d._ferragens_copiadas = [primeira, primeira]
    d._inserir_ferragens_copiadas(primeira)
    chaves = [g["chave"] for g in lmi.ferragens_da_lista(d.lista)]
    i = chaves.index(primeira["chave"])
    assert chaves[i + 1] == "extra:2" and chaves[i + 2] == "extra:3"


def test_minhas_listas_phc_ref_fixa_e_listas_dos_colegas(janela, monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QDialog

    from app.ui.widgets import lista_material_ferragens as lf

    resultado = {"origem": "PHC", "ref_phc": "FF01295", "descricao": "TRANSF LED 60W 24V",
                 "un": "UN", "preco": 12.5, "fornecedor": "HAFELE", "comp": "150"}
    colegas = {"Pedro": {"Iluminacao": [{"descricao": "Conector", "ref_phc": "", "qt": 4,
                                         "un": "UN"}]}}
    dialogo = lf.ListasFerragensDialog({"Iluminacao": []}, janela,
                                       procurar=lambda termo: [resultado],
                                       listas_colegas=lambda: colegas)
    monkeypatch.setattr(lf.CatalogoFerragensDialog, "exec",
                        lambda self: QDialog.DialogCode.Accepted)
    monkeypatch.setattr(lf.CatalogoFerragensDialog, "escolhidos", lambda self: [resultado])
    dialogo._do_catalogo()
    linha = dialogo.listas["Iluminacao"][0]
    assert linha["ref_phc"] == "FF01295" and linha["origem"] == "PHC" and linha["preco"] == 12.5
    campos = [c for c, _t in dialogo.COLUNAS]
    ref = dialogo.tabela.item(0, campos.index("ref_phc"))
    assert not ref.flags() & Qt.ItemFlag.ItemIsEditable            # a Ref do PHC não muda
    dialogo.tabela.item(0, campos.index("descricao")).setText("Transformador LED 60 W")
    assert linha["descricao"] == "Transformador LED 60 W"            # a descrição muda

    def escolher_tudo(self):
        for item, _l, _o in self._linhas:
            item.setCheckState(0, Qt.CheckState.Checked)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(lf.ListasColegasDialog, "exec", escolher_tudo)
    # 15-12-2026: ao importar pergunta-se a pasta de destino.
    monkeypatch.setattr(lf.QInputDialog, "getItem", lambda *a, **k: ("Iluminacao", True))
    dialogo._dos_colegas()
    copiada = dialogo.listas["Iluminacao"][1]
    assert copiada["descricao"] == "Conector" and copiada["origem"].startswith("Lista de Pedro")
    assert colegas["Pedro"]["Iluminacao"][0].get("origem") is None   # a do colega não muda

    # Na obra só entram as colunas que a lista de ferragens tem.
    nova = lmi.extra_da_minha_lista(janela.lista, linha)
    assert nova["ref_phc"] == "FF01295" and nova["medidas"] == "150"
    assert nova["fornecedor"] == "HAFELE" and "link" not in nova and "material" not in nova


def test_minhas_listas_botoes_icones_e_coluna_descricao_ajustavel(janela):
    from PySide6.QtWidgets import QHeaderView, QPushButton

    from app.ui.widgets import lista_material_ferragens as lf

    dialogo = lf.ListasFerragensDialog({"Iluminacao": []}, janela,
                                       estado_colunas={"larguras": {"descricao": 410}})
    botoes = {b.text(): b for b in dialogo.findChildren(QPushButton)}
    for nome in ("Renomear…", "Remover", "Inserir linha", "Remover linha", "Marcar todas",
                 "Desmarcar", "Imagem…", "Colar imagem", "Das listas dos colegas…"):
        assert nome in botoes, nome
        assert botoes[nome].toolTip() and not botoes[nome].icon().isNull(), nome
    for antigo in ("Nome…", "Tirar", "+ Linha", "Tirar linha"):
        assert antigo not in botoes
    campos = [c for c, _t in dialogo.COLUNAS]
    col = campos.index("descricao")
    cabecalho = dialogo.tabela.horizontalHeader()
    assert cabecalho.sectionResizeMode(col) == QHeaderView.ResizeMode.Interactive
    assert dialogo.tabela.columnWidth(col) == 410                    # largura guardada volta
    dialogo.tabela.setColumnWidth(col, 300)
    dialogo._guardar_estado_colunas()
    assert dialogo.estado_colunas["larguras"]["descricao"] == 300


def test_ferragens_conta_com_f_e_cores_por_celula(janela):
    """04-12-2026: a Qt com conta mostra o «f» e as células escolhidas pintam-se, como nas
    Peças; fica gravado na lista e o Ctrl+Z desfaz."""
    from PySide6.QtCore import Qt

    from app.ui.dialogs.lista_material_integrada_dialog import PAPEL_FORMULA

    d = janela
    d.lista["ferragens_imos"] = lmi.agrupar_ferragens(FERRAGENS_PURCH, FERRAGENS_SPP, {"10": "RP_01"})
    d._encher_ferragens()
    arvore = d.arvore_ferragens
    col = {c: i for i, (c, _t) in enumerate(d.COLUNAS_FERRAGEM)}
    ferragem = arvore.topLevelItem(0).child(0)
    chave = ferragem.data(0, Qt.ItemDataRole.UserRole)["chave"]
    ferragem.setText(col["qt"], "=20+20")
    assert ferragem.text(col["qt"]) == "40" and ferragem.data(col["qt"], PAPEL_FORMULA) == "20+20"
    assert "20+20" in ferragem.toolTip(col["qt"])
    n = len(d._desfazer)
    ferragem.setText(col["qt"], "=20+20")          # abrir e sair sem mudar
    assert ferragem.text(col["qt"]) == "40" and len(d._desfazer) == n
    ferragem.setText(col["qt"], "41")              # um valor escrito esquece a conta
    assert ferragem.data(col["qt"], PAPEL_FORMULA) is None

    perfil = arvore.topLevelItem(1).child(0)
    arvore.clearSelection()
    escolha = arvore.selectionModel()
    for item, campo in ((ferragem, "descricao"), (ferragem, "qt"), (perfil, "obs")):
        escolha.select(arvore.indexFromItem(item, col[campo]),
                       escolha.SelectionFlag.Select)
    d._pintar_ferragens("#FFE066")
    assert len(arvore.selectedIndexes()) == 3      # a seleção não se perde
    assert ferragem.background(col["qt"]).color().name() == "#ffe066"
    assert ferragem.background(col["un"]).color().name() != "#ffe066"
    assert d.lista["ferragens_marcas"][chave]["cores_celulas"] == {
        "descricao": "#FFE066", "qt": "#FFE066"}
    d._encher_ferragens()                          # e depois de refazer o separador
    perfil = arvore.topLevelItem(1).child(0)
    assert perfil.background(col["obs"]).color().name() == "#ffe066"
    d._desfazer_ultima()
    assert "cores_celulas" not in d.lista["ferragens_marcas"][chave]


def test_ferragens_copiar_so_as_celulas(janela):
    d = janela
    d.lista["ferragens_imos"] = lmi.agrupar_ferragens(FERRAGENS_PURCH, [], {"10": "RP_01"})
    d._encher_ferragens()
    col = {c: i for i, (c, _t) in enumerate(d.COLUNAS_FERRAGEM)}
    d.arvore_ferragens.setCurrentItem(d.arvore_ferragens.topLevelItem(0).child(0), col["ref_phc"])
    d._copiar_celulas_ferragens()
    assert QApplication.clipboard().text() == "FF00003" and len(d._ferragens_copiadas) == 1


def test_pecas_linha_da_celula_escolhida_em_tom_suave(janela):
    d = janela
    d.resize(1400, 800)
    d.show()
    _selecionar(d, [1], ["Descricao"])
    assert d.tabela.linhas_realcadas() == [1]
    imagem = d.tabela.viewport().grab().toImage()

    def cor(r, coluna):
        caixa = d.tabela.visualItemRect(d.tabela.item(r, lmi.COLUNAS.index(coluna)))
        return imagem.pixelColor(caixa.right() - 3, caixa.center().y())

    assert cor(1, "Material") != cor(2, "Material")   # a linha toda, não só a célula
    assert cor(1, "Material").lightness() > 200       # mas suave


def test_ferragens_mostra_a_conta_escrita_e_o_valor_do_imos(janela):
    """O Paulo, 04-12-2026: escrever mesmo na célula (editor) e ver a conta e o que veio do iMos."""
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QLineEdit

    d = janela
    d.lista["ferragens_imos"] = lmi.agrupar_ferragens(FERRAGENS_PURCH, [], {"10": "RP_01"})
    d._encher_ferragens()
    d.show()
    d.separadores.setCurrentWidget(d.pagina_ferragens)
    arvore = d.arvore_ferragens
    col = {c: i for i, (c, _t) in enumerate(d.COLUNAS_FERRAGEM)}
    ferragem = arvore.topLevelItem(0).child(0)
    # A coluna «Qt: conta e iMos» saiu (o Paulo, 05-12): a conta e o valor do iMos ficam na
    # dica da célula e no painel da direita.
    assert "qt_imos" not in col
    for conta, detalhe in (("2+20", "=2+20  ·  iMos: 2"), ("30", "iMos: 2")):
        arvore.setCurrentItem(ferragem, col["qt"])
        arvore.editItem(ferragem, col["qt"])
        editor = arvore.viewport().findChildren(QLineEdit)[-1]  # o novo
        editor.setText(conta)
        QTest.keyClick(editor, Qt.Key.Key_Return)
        QApplication.processEvents()
        ferragem = arvore.topLevelItem(0).child(0)
        arvore.setCurrentItem(ferragem, col["qt"])
        assert "No iMos: «2»" in ferragem.toolTip(col["qt"])
        assert detalhe in d.detalhe_ferragem.text()
    assert ferragem.text(col["qt"]) == "30"


def test_placas_colar_textura_na_coluna_imagem(janela, tmp_path):
    from PySide6.QtGui import QImage

    from app.ui.dialogs.lista_material_integrada_dialog import PAPEL_TEXTURA

    d = janela
    d.caminho = tmp_path / "Lista_Material_Integrada" / "LMI_OBRA.json"
    imagem = QImage(300, 300, QImage.Format.Format_RGB32)
    imagem.fill(0xFF8800)
    QApplication.clipboard().setImage(imagem)
    d.tabela_placas.setCurrentCell(0, 1)
    d._colar_na_placa()
    assert not d.lista.get("imagens_material")          # só na coluna Imagem
    d.tabela_placas.setCurrentCell(0, 0)
    material = d.tabela_placas.item(0, 1).text()
    d._colar_na_placa()
    assert (d.caminho.parent / d.lista["imagens_material"][material]).is_file()
    assert d.tabela_placas.item(0, 0).data(PAPEL_TEXTURA) is not None and d.alterada
    d.show()
    d.separadores.setCurrentWidget(d.tabela_placas.parentWidget())
    d.tabela_placas.setColumnWidth(0, 200)
    QApplication.processEvents()
    desenho = d.tabela_placas.viewport().grab().toImage()
    ponta = desenho.pixelColor(190, 25)
    assert ponta.red() > 200 and ponta.blue() < 40       # enche a célula toda


def test_todos_os_separadores_realcam_a_linha(janela):
    from app.ui.widgets.tabela_lista_material import ArvoreRealcada, TabelaRealcada

    d = janela
    for nome, tabela in d._tabelas_com_larguras().items():
        assert isinstance(tabela, (TabelaRealcada, ArvoreRealcada)), nome
        assert tabela.selectionBehavior() == tabela.SelectionBehavior.SelectItems, nome


def test_desenho_da_peca_ao_lado_das_pecas(janela, tmp_path, monkeypatch):
    # O Paulo, 04-12-2026: passar linha a linha e ver a peça com as mecanizações; o painel
    # oculta-se e mostra-se, porque tira espaço às colunas.
    import time

    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage

    d = janela
    monkeypatch.setattr(d, "_gravar_prefs_silencioso", lambda: None)
    d._timer_larguras.timeout.disconnect()
    d.pasta_imorder = tmp_path
    for maquina in ("CNC_E510", "Dummy_ABD"):
        pasta = tmp_path / "OBRA" / "PXM" / maquina / "PxmReport" / maquina
        pasta.mkdir(parents=True)
        imagem = QImage(40, 30, QImage.Format.Format_RGB32)
        imagem.fill(Qt.GlobalColor.white)
        imagem.setPixel(20, 15, 0)
        imagem.save(str(pasta / "2_99.png"))
    (tmp_path / "OBRA" / "PXM" / "PXM_OBRA_01_CADOUTPUT.xml").write_text(
        '<pxm><part id="9" barcode="2"><description><contour x="0" y="0">'
        '<segment x="600" y="0" cid="1"/><segment x="600" y="300" cid="2"/>'
        '<segment x="0" y="300" cid="3"/><segment x="0" y="0" cid="4"/></contour>'
        "</description></part></pxm>", encoding="utf-8")
    d.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    d.show()
    painel = d.painel_desenho
    assert not painel.isVisible()
    d.desenho_btn.click()
    assert painel.isVisible() and d.prefs["desenho_visivel"] is True

    def ir(descricao):
        r = next(r for r in range(d.tabela.rowCount()) if _texto(d, r, "Descricao") == descricao)
        d.tabela.setCurrentCell(r, 1)
        d._mostrar_desenho()
        limite = time.time() + 5
        while "imagens" not in painel._leitura and time.time() < limite:
            time.sleep(0.01)
        painel._ver_leitura()

    ir("Lateral Direita")
    assert painel.imagem.ficheiro.name == "2_99.png"
    assert painel.maquina.text() == "CNC_E510 (1 de 2)"
    assert len(painel.contorno.percurso) == 5 and not painel.contorno.arestas_mal
    painel.seguinte.click()
    assert painel.maquina.text() == "Sem programa de CNC (2 de 2)"
    ir("Teto")  # sem imagem nem contorno: não fica o desenho da peça anterior
    assert painel.imagem.ficheiro is None and "não tem imagem" in painel.imagem.text()
    assert painel.contorno.percurso == []
    painel.ocultar.emit()
    assert not painel.isVisible() and d.prefs["desenho_visivel"] is False


def test_imagem_da_peca_sem_as_margens_brancas():
    QApplication.instance() or QApplication([])
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage

    from app.ui.widgets.painel_desenho_peca import sem_margens

    imagem = QImage(200, 100, QImage.Format.Format_ARGB32)
    imagem.fill(Qt.GlobalColor.transparent)
    for x in range(50, 100):
        imagem.setPixel(x, 40, 0xFF000000)
    tamanho = sem_margens(imagem).size()
    assert (tamanho.width(), tamanho.height()) == (66, 17)


def test_obra_arquivada_reve_tempos_e_precos_ao_abrir(janela, monkeypatch):
    # O Paulo, 05-12-2026: obra produzida e entregue = altura de fechar o custo real.
    from types import SimpleNamespace

    from PySide6.QtWidgets import QMessageBox

    d = janela
    assert not d._obra_arquivada_por_fechar()
    d.cabecalho_obra["estado"] = "Arquivado"
    assert d._obra_arquivada_por_fechar()
    monkeypatch.setattr(d.pagina_custo, "rever_obra_arquivada", lambda: {
        "diferencas": [1, 2], "sem_preco": [SimpleNamespace(descricao="Placa nova")],
        "tempos": True, "custo": 1000.0, "orcamento": 1500.0, "fixados": True})
    textos = []
    monkeypatch.setattr(QMessageBox, "exec", lambda caixa: textos.append(caixa.text()))
    d._rever_obra_arquivada()
    (texto,) = textos
    assert "2 mudaram" in texto and "Placa nova" in texto and "Streamlit" in texto
    assert "orçamento" in texto
    assert lmi.estado_fase(d.lista, "custo")["estado"] == "curso"
    assert d.separadores.currentWidget() is d.pagina_custo
    lmi.marcar_fase(d.lista, "fechar", "feita")
    assert not d._obra_arquivada_por_fechar()


def test_filtro_marca_ao_clicar_no_nome():
    # O Paulo, 05-12-2026: clicar no nome também marca, e a linha escolhida lê-se.
    from PySide6.QtCore import Qt

    from app.ui.widgets.tabela_lista_material import FiltroColunaDialog

    QApplication.instance() or QApplication([])
    f = FiltroColunaDialog("Material", ["A", "B"], None)
    item = f.lista.item(1)
    f.lista.itemPressed.emit(item)
    f.lista.itemClicked.emit(item)
    assert f.escolhidos() == {"A"}
    f.lista.itemPressed.emit(item)
    item.setCheckState(Qt.CheckState.Checked)          # clique no quadrado: o Qt já marcou
    f.lista.itemClicked.emit(item)
    assert f.escolhidos() is None
    assert "::item:selected" in f.lista.styleSheet()


def test_escolher_placa_no_woodstore_troca_nas_pecas(janela, monkeypatch):
    from PySide6.QtWidgets import QDialog

    from app.ui.dialogs import lista_material_integrada_dialog as mod
    from app.ui.widgets.lista_material_ferramentas import EscolherPlacaWoodstoreDialog

    d = janela
    d._catalogo_woodstore = [
        {"Codigo": "MDF_MR_MLM_BRANCO_B3822/MA_25MM", "Material": "BRANCO", "Comprimento": 2800,
         "Largura": 2070, "Espessura": 25, "Disponivel": 2},
        {"Codigo": "AGL_MLM_LINHO_CANCUN_19MM", "Material": "LINHO", "Comprimento": 2850,
         "Largura": 2100, "Espessura": 19, "Disponivel": 9},
    ]
    for l in d.lista["linhas"][:2]:
        l["v"]["Material"] = "MDF_MR_MLM_BRANCO_B3022/MA_25MM"
    monkeypatch.setattr(d, "_carregar_materiais", lambda: None)
    vistas = {}

    def responder(janela_ws):
        # A gralha B3022 não aparece: a procura fica vazia e a sugestão vem primeiro.
        vistas.update(procura=janela_ws.procura.text(), primeira=janela_ws.escolhido(),
                      linhas=janela_ws.tabela.rowCount())
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(EscolherPlacaWoodstoreDialog, "exec", responder)
    d._escolher_placa_woodstore("MDF_MR_MLM_BRANCO_B3022/MA_25MM")
    assert vistas == {"procura": "", "primeira": "MDF_MR_MLM_BRANCO_B3822/MA_25MM", "linhas": 1}
    assert [l["v"]["Material"] for l in d.lista["linhas"][:2]] == ["MDF_MR_MLM_BRANCO_B3822/MA_25MM"] * 2
    assert "Material trocado em 2 peça(s)" in d.status_label.text()
    assert mod.EscolherPlacaWoodstoreDialog is EscolherPlacaWoodstoreDialog


def test_woodstore_pesquisa_multitexto():
    # O Paulo, 20-12-2026: vários pedaços separados por «%», por qualquer ordem, todos têm
    # de existir (como nas outras pesquisas do Martelo); acentos e maiúsculas não contam.
    from app.ui.widgets.lista_material_ferramentas import EscolherPlacaWoodstoreDialog

    QApplication.instance() or QApplication([])
    catalogo = [
        {"Codigo": "MDF_MR_MLM_BRANCO_B3822/MA_25MM", "Material": "BRANCO", "Comprimento": 2800,
         "Largura": 2070, "Espessura": 25, "Disponivel": 2},
        {"Codigo": "MDF_MR_MLM_BRANCO_B3822/MA_19MM", "Material": "BRANCO", "Comprimento": 2800,
         "Largura": 2070, "Espessura": 19, "Disponivel": 4},
        {"Codigo": "AGL_MLM_LINHO_CANCUN_19MM", "Material": "LINHO CANCÚN", "Comprimento": 2850,
         "Largura": 2100, "Espessura": 19, "Disponivel": 9},
    ]
    j = EscolherPlacaWoodstoreDialog("X", lmi.placas_do_woodstore(catalogo, "X"), "", 1)

    def codigos(texto):
        j.procura.setText(texto)
        assert j.tabela.rowCount() == len(j.visiveis())
        return sorted(p["codigo"] for p in j.visiveis())

    assert len(codigos("")) == 3
    assert codigos("19mm%branco") == ["MDF_MR_MLM_BRANCO_B3822/MA_19MM"]
    assert codigos("BRANCO % mdf") == ["MDF_MR_MLM_BRANCO_B3822/MA_19MM",
                                       "MDF_MR_MLM_BRANCO_B3822/MA_25MM"]
    assert codigos("cancun%linho") == ["AGL_MLM_LINHO_CANCUN_19MM"]      # sem o acento
    assert codigos("cancún agl") == ["AGL_MLM_LINHO_CANCUN_19MM"]        # o espaço também separa
    assert codigos("B3822/MA_25") == ["MDF_MR_MLM_BRANCO_B3822/MA_25MM"]  # como antes
    assert codigos("branco%linho") == []                                  # têm de existir TODOS
    assert "%" in j.procura.toolTip() and "%" in j.procura.placeholderText()


def test_sugestoes_notas_so_desta_lista_e_do_mesmo_tipo_primeiro():
    # O Paulo, 20-12-2026: como o Excel, sugere o que já foi escrito NESTA obra; nas portas
    # vêm primeiro as notas das outras portas; quase iguais contam como uma.
    linhas = [
        {"id": 1, "v": {"Descricao": "Porta Esq", "Notas": "Lacar 1 face + pux tic-tac"}},
        {"id": 2, "v": {"Descricao": "Portas Dir", "Notas": "lacar 1 face +  pux TIC-TAC"}},
        {"id": 3, "v": {"Descricao": "Porta", "Notas": "Lacar 1 face + pux tic-tac"}},
        {"id": 4, "v": {"Descricao": "Lateral", "Notas": "Lacar 2 faces"}},
        {"id": 5, "v": {"Descricao": "Lateral", "Notas": "Lacar 2 faces"}},
        {"id": 6, "v": {"Descricao": "Lateral", "Notas": "Lacar 2 faces"}},
        {"id": 7, "v": {"Descricao": "Fundo", "Notas": "Rasgo 9mm Orla depois de colar: ORL_X"}},
        {"id": 8, "v": {"Descricao": "Porta", "Notas": "Antiga"}, "apagada": True},
        {"id": 9, "v": {"Descricao": "Porta", "Notas": ""}},
    ]
    lista = {"linhas": linhas}
    # Na porta: a das portas vem primeiro, apesar de «Lacar 2 faces» ser mais usada.
    assert lmi.sugestoes_notas(lista, "lac", "Porta") == [
        "Lacar 1 face + pux tic-tac", "Lacar 2 faces"]
    # Numa lateral é ao contrário.
    assert lmi.sugestoes_notas(lista, "lac", "Lateral")[0] == "Lacar 2 faces"
    # Pedaços a meio, por qualquer ordem, sem acentos nem maiúsculas.
    assert lmi.sugestoes_notas(lista, "TÍC face", "Porta") == ["Lacar 1 face + pux tic-tac"]
    # O que o Martelo escreve sozinho («Orla depois de colar») não entra; as apagadas também não.
    assert lmi.sugestoes_notas(lista, "rasgo", "Fundo") == ["Rasgo 9mm"]
    assert lmi.sugestoes_notas(lista, "antig", "Porta") == []
    # A própria linha não conta e o texto já igual não se sugere.
    assert lmi.sugestoes_notas({"linhas": linhas[:1]}, "lac", "Porta", excluir_id=1) == []
    assert lmi.sugestoes_notas(lista, "lacar 2 faces", "Lateral") == []
    assert lmi.sugestoes_notas(lista, "  ", "Porta") == []


def test_notas_sugestoes_ao_escrever_na_grelha(janela):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QLineEdit

    d = janela
    d.so_ver = False
    d.show()
    col = lmi.COLUNAS.index("Notas")
    linhas = {_texto(d, r, "Descricao"): r for r in range(d.tabela.rowCount())}
    # Uma nota já escrita na lateral; agora escreve-se na porta.
    d.tabela.item(linhas["Lateral Direita"], col).setText("Lacar 1 face + pux tic-tac")
    r = linhas["Porta"]

    def editar(texto):
        d.tabela.setCurrentCell(r, col)
        d.tabela.editItem(d.tabela.item(r, col))
        QApplication.processEvents()
        editor = d.tabela.findChild(QLineEdit)
        assert editor is not None and editor.isVisible()
        editor.clear()
        QTest.keyClicks(editor, texto)
        QApplication.processEvents()
        return editor

    # 1) Seta para baixo + Enter: usa a sugestão e continua a escrever; Enter grava.
    editor = editar("tic")
    popup = editor._sugestoes.popup()
    assert popup.isVisible()
    assert editor._sugestoes.modelo.stringList() == ["Lacar 1 face + pux tic-tac"]
    assert not popup.currentIndex().isValid()          # nada escolhido à partida
    QTest.keyClick(popup, Qt.Key.Key_Down)
    QTest.keyClick(popup, Qt.Key.Key_Return)
    QApplication.processEvents()
    assert not popup.isVisible()
    assert editor.text() == "Lacar 1 face + pux tic-tac"
    assert d.tabela.state() == d.tabela.State.EditingState   # ainda dá para alterar
    QTest.keyClicks(editor, " 2x")
    QTest.keyClick(editor, Qt.Key.Key_Return)
    QApplication.processEvents()
    assert _texto(d, r, "Notas") == "Lacar 1 face + pux tic-tac 2x"

    # 2) Sem escolher nenhuma sugestão, o Enter grava o que se escreveu (como sempre).
    editor = editar("Lac")
    popup = editor._sugestoes.popup()
    assert popup.isVisible()
    QTest.keyClick(popup, Qt.Key.Key_Return)
    QApplication.processEvents()
    assert _texto(d, r, "Notas") == "Lac"


def test_lista_integrada_abre_em_janela_propria():
    # O Paulo, 05-12-2026: poder usar o Martelo com a lista aberta.
    import inspect

    from app.ui.pages.producao_page import ProducaoPage

    fonte = inspect.getsource(ProducaoPage._lista_material_integrada)
    assert "parent=None" in fonte and "janela.exec()" not in fonte
    assert "_listas_integradas.get(nome_enc)" in fonte
    from app.ui.main_window import MainWindow

    assert "fechar_listas_integradas" in inspect.getsource(MainWindow.closeEvent)


def test_setas_das_ferragens_movem_as_linhas_escolhidas(janela):
    """As setas ao lado de «mostrar removidas» (o Paulo, 10-12-2026)."""
    d = janela
    purch = [{"ID": n, "ARTICLE_ID": f"FF{n:05d}", "TEXT_SHORT": nome, "CONTYPE": 15, "CNT": 1,
              "ASSOCPART": "10", "BOM_FLAG": 1}
             for n, nome in enumerate(("Alfa", "Beta", "Delta"), start=1)]
    d.lista["ferragens_imos"] = lmi.agrupar_ferragens(purch, [], {"10": "RP_01"})
    d._encher_ferragens()
    assert d.btn_ferragem_subir.toolTip() and d.btn_ferragem_descer.toolTip()
    antes = [g["chave"] for g in lmi.ferragens_da_lista(d.lista)
             if g["tipo"] == lmi.TIPO_FERRAGEM]
    assert len(antes) >= 2
    d._escolher_ferragens([antes[1]])
    assert [g["chave"] for g in d._ferragens_escolhidas()] == [antes[1]]
    d.btn_ferragem_subir.click()
    depois = [g["chave"] for g in lmi.ferragens_da_lista(d.lista)
              if g["tipo"] == lmi.TIPO_FERRAGEM]
    assert depois[:2] == [antes[1], antes[0]]
    assert [g["chave"] for g in d._ferragens_escolhidas()] == [antes[1]]   # continua escolhida
    d.btn_ferragem_subir.click()                   # já está no topo: nada muda
    assert "topo" in d.status_label.text()
    d.btn_ferragem_descer.click()
    assert [g["chave"] for g in lmi.ferragens_da_lista(d.lista)
            if g["tipo"] == lmi.TIPO_FERRAGEM] == antes
    d._desfazer_ultima()                           # Ctrl+Z volta ao passo anterior
    assert [g["chave"] for g in lmi.ferragens_da_lista(d.lista)
            if g["tipo"] == lmi.TIPO_FERRAGEM][:2] == [antes[1], antes[0]]
    d._ordem_automatica_ferragens()
    assert "ferragens_ordem" not in d.lista


def test_inserir_das_minhas_listas_fica_abaixo_da_linha_escolhida(janela, monkeypatch):
    from PySide6.QtWidgets import QDialog

    from app.ui.dialogs import lista_material_integrada_dialog as modulo

    class Falsa:
        listas, estado_colunas = {}, {}

        def __init__(self, *_a, **_k):
            pass

        def exec(self):
            return QDialog.DialogCode.Accepted

        def marcadas(self):
            return [{"descricao": "Transformador 24W", "qt": 1}, {"descricao": "Cabo", "qt": 2}]

    monkeypatch.setattr(modulo, "ListasFerragensDialog", Falsa)
    monkeypatch.setattr(janela, "_gravar_prefs", lambda *a, **k: None)
    d = janela
    purch = [{"ID": n, "ARTICLE_ID": f"FF{n:05d}", "TEXT_SHORT": nome, "CONTYPE": 15, "CNT": 1,
              "ASSOCPART": "10", "BOM_FLAG": 1}
             for n, nome in enumerate(("Alfa", "Beta", "Delta"), start=1)]
    d.lista["ferragens_imos"] = lmi.agrupar_ferragens(purch, [], {"10": "RP_01"})
    d._encher_ferragens()
    alfa = lmi.ferragens_da_lista(d.lista)[0]
    d._ferragens_das_listas(alfa)
    nomes = [g["descricao"] for g in lmi.ferragens_da_lista(d.lista)]
    assert nomes == ["Alfa", "Transformador 24W", "Cabo", "Beta", "Delta"]
    d._ferragens_das_listas()                      # sem linha escolhida: grupo Extra, no fim
    ultimo = lmi.ferragens_da_lista(d.lista)[-1]
    assert ultimo["descricao"] == "Cabo" and ultimo["tipo"] == lmi.TIPO_EXTRA
    d._ferragens_das_listas(False)                 # o clique do botão manda um False: não rebenta


def test_coluna_imagem_das_ferragens_nunca_fica_estreita(janela):
    """Uma largura pequena memorizada para a coluna Imagem é esquecida: a imagem vê-se sempre
    (o Paulo, 15-12-2026: ficava estreita depois de mudar o comprimento de um corte)."""
    d = janela
    d.lista["ferragens_imos"] = lmi.agrupar_ferragens(FERRAGENS_PURCH, [], {"10": "RP_01"})
    chave = d._chave_coluna(d.arvore_ferragens, 0)
    d.prefs.setdefault("larguras", {})["ferragens"] = {chave: 12}
    d._encher_ferragens()
    assert d.arvore_ferragens.columnWidth(0) >= d.LARGURA_MINIMA_IMAGEM
    assert chave not in d.prefs["larguras"]["ferragens"]
    # E encher a árvore não memoriza larguras automáticas como se fossem do utilizador.
    d._registar_sempre = True
    d.prefs["larguras"]["ferragens"] = {}
    d._encher_ferragens()
    assert d.prefs["larguras"]["ferragens"] == {}
    assert "color: #000000" in d.btn_agrupar_cortes.styleSheet()



def test_separador_orlas_tem_botao_do_pdf(janela, monkeypatch):
    d = janela
    pedidos = []
    monkeypatch.setattr(d, "_exportar", lambda escolhidos=None: pedidos.append(escolhidos))
    assert d.btn_pdf_orlas.toolTip()
    d.btn_pdf_orlas.click()
    assert pedidos == [["pdf_orlas"]]
