"""Lista Material Integrada, 14.ª ronda (o Paulo, 15-12-2026, depois dos testes dos colegas):
Cut-Rite pela obra da lista aberta, Preparação a validar os PDF da lista integrada, cortes de
perfis agrupados, lista geral de ferragens, setas nas minhas listas, PDF das orlas e das
ferragens."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QHeaderView, QInputDialog, QMessageBox  # noqa: E402

from app.services import lista_material_integrada_export as ex  # noqa: E402
from app.services import lista_material_integrada_service as lmi  # noqa: E402
from app.services import producao_preparacao_service as prep  # noqa: E402

# O rodapé da cozinha do exemplo do Paulo: três medidas, uma delas com duas peças.
SPP = [
    {"ID": n, "CONID": "RODAPE", "TEXT_SHORT": "Rodapé PVC H_XXX", "ARTICLE_ID": "FF00162",
     "CNT": 1, "CLENG": comp, "WIDTH": 12, "THK": 120, "ASSOCPART": peca, "BOM_FLAG": 1}
    for n, (comp, peca) in enumerate(((1310, "10"), (543, "11"), (543, "11"), (520, "12")), 1)
]
ARTIGOS = {"10": "CZ_01", "11": "CZ_02", "12": "CZ_03"}


def _lista() -> dict:
    return {"obra": "OBRA", "ferragens_imos": lmi.agrupar_ferragens([], SPP, ARTIGOS)}


def _rodape(lista: dict) -> dict:
    return lmi.ferragens_da_lista(lista)[0]


def _ids(lista: dict) -> dict[int, str]:
    return {c["comp"]: c["id"] for c in lmi.cortes_da_ferragem(_rodape(lista))}


# ---------------------------------------------------------------------------
# Cortes de perfis: agrupar e mudar o comprimento
# ---------------------------------------------------------------------------

def test_agrupar_cortes_soma_comp_vezes_qt():
    lista = _lista()
    rodape = _rodape(lista)
    assert [(c["comp"], c["qt"]) for c in lmi.cortes_da_ferragem(rodape)] == [
        (1310, 1), (543, 2), (520, 1)]
    ids = _ids(lista)
    assert lmi.agrupar_cortes(lista, rodape["chave"], [ids[1310], ids[543], ids[520]])
    cortes = lmi.cortes_da_ferragem(_rodape(lista))
    assert len(cortes) == 1
    grupo = cortes[0]
    assert grupo["comp"] == 1310 + 2 * 543 + 520 == 2916      # a Qt 2 conta duas vezes
    assert grupo["qt"] == 1 and grupo["conta"] == "1310 + 2×543 + 520"
    assert grupo["artigo"] == "CZ_01, CZ_02, CZ_03" and len(grupo["membros"]) == 3
    assert round(_rodape(lista)["qt"], 3) == 2.916             # os metros não mudam


def test_agrupar_so_alguns_cortes_e_desagrupar():
    lista = _lista()
    chave = _rodape(lista)["chave"]
    ids = _ids(lista)
    assert not lmi.agrupar_cortes(lista, chave, [ids[1310]])   # um só não é grupo
    assert lmi.agrupar_cortes(lista, chave, [ids[543], ids[520]])
    cortes = lmi.cortes_da_ferragem(_rodape(lista))
    assert [(c["comp"], c["qt"], "grupo" in c) for c in cortes] == [
        (1310, 1, False), (1606, 1, True)]
    assert lmi.desagrupar_cortes(lista, chave, ["grupo:0"])
    assert len(lmi.cortes_da_ferragem(_rodape(lista))) == 3
    assert "cortes_grupos" not in lista["ferragens_marcas"][chave]
    assert not lmi.desagrupar_cortes(lista, chave, ["grupo:0"])


def test_mudar_o_comprimento_de_um_corte_e_do_total_do_grupo():
    lista = _lista()
    chave = _rodape(lista)["chave"]
    ids = _ids(lista)
    lmi.mudar_comp_corte(lista, chave, ids[520], "520+5")      # aceita contas
    corte = next(c for c in lmi.cortes_da_ferragem(_rodape(lista)) if c["id"] == ids[520])
    assert corte["comp"] == 525 and corte["editado"] and corte["comp_imos"] == 520
    assert round(_rodape(lista)["qt"], 3) == 2.921             # os metros acompanham
    lmi.agrupar_cortes(lista, chave, [ids[1310], ids[520]])
    grupo = next(c for c in lmi.cortes_da_ferragem(_rodape(lista)) if "grupo" in c)
    assert grupo["comp"] == 1835 and not grupo["editado"]      # soma já com o corte mudado
    lmi.mudar_comp_corte(lista, chave, "grupo:0", "1850")      # ajuste do total, à mão
    grupo = next(c for c in lmi.cortes_da_ferragem(_rodape(lista)) if "grupo" in c)
    assert grupo["comp"] == 1850 and grupo["editado"] and grupo["comp_soma"] == 1835
    lmi.mudar_comp_corte(lista, chave, "grupo:0", "")          # vazio volta à soma
    lmi.mudar_comp_corte(lista, chave, ids[520], "")           # vazio volta ao iMos
    assert not any(c["editado"] for c in lmi.cortes_da_ferragem(_rodape(lista)))
    lmi.repor_ferragem(lista, chave)                           # «Repor» desfaz os grupos
    assert len(lmi.cortes_da_ferragem(_rodape(lista))) == 3


def test_grupo_desfaz_se_quando_os_cortes_saem_do_imos():
    lista = _lista()
    chave = _rodape(lista)["chave"]
    ids = _ids(lista)
    lmi.agrupar_cortes(lista, chave, [ids[1310], ids[520]])
    lista["ferragens_imos"] = lmi.agrupar_ferragens([], SPP[:3], ARTIGOS)   # sai o de 520
    assert [(c["comp"], "grupo" in c) for c in lmi.cortes_da_ferragem(_rodape(lista))] == [
        (1310, False), (543, False)]


def test_pdf_dos_perfis_mostra_o_corte_agrupado_numa_linha_com_a_conta():
    lista = _lista()
    chave = _rodape(lista)["chave"]
    ids = _ids(lista)
    lmi.agrupar_cortes(lista, chave, [ids[543], ids[520]])
    secao = ex.linhas_pdf_ferragens(lmi.ferragens_da_lista(lista))[0]
    comp, qt = secao["cabecalhos"].index("Comp (mm)"), secao["cabecalhos"].index("Qt")
    assert [(l[qt], l[comp]) for l in secao["linhas"]] == [
        ("1", "1606\n= 2×543 + 520"), ("1", "1310")]       # do maior para o menor


def test_janela_agrupa_os_cortes_escolhidos_e_ctrl_z_desfaz(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])
    from app.ui.dialogs.lista_material_integrada_dialog import ListaMaterialIntegradaDialog

    d = ListaMaterialIntegradaDialog(obra="OBRA", pasta_obra=tmp_path, cfg_imos=None)
    try:
        d.lista = lmi.nova_lista("OBRA", [], ordem=lmi.ORDEM_PADRAO, cabecalho={})
        d.lista["ferragens_imos"] = lmi.agrupar_ferragens([], SPP, ARTIGOS)
        d._encher_ferragens()
        perfil = d.arvore_ferragens.topLevelItem(0).child(0)
        assert perfil.childCount() == 3
        d._agrupar_cortes()                                    # sem cortes escolhidos: só avisa
        assert "escolha duas ou mais" in d.status_label.text()
        for k in (1, 2):
            perfil.child(k).setSelected(True)
        d._agrupar_cortes()
        perfil = d.arvore_ferragens.topLevelItem(0).child(0)
        assert perfil.childCount() == 2
        grupo = perfil.child(1)
        assert grupo.childCount() == 2 and "Agrupado" in grupo.text(2)
        coluna = [c for c, _t in d.COLUNAS_FERRAGEM].index("cortes")
        assert grupo.text(coluna).startswith("1606 x 12 x 120 mm") and "2×543 + 520" in grupo.text(coluna)
        monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("1620", True))
        d._mudar_comp_corte(grupo)
        grupo = d.arvore_ferragens.topLevelItem(0).child(0).child(1)
        assert grupo.text(coluna).startswith("1620 x")
        d._desfazer_ultima()
        d._desfazer_ultima()
        assert d.arvore_ferragens.topLevelItem(0).child(0).childCount() == 3
    finally:
        d.alterada, d.so_ver = False, True
        d.close()


# ---------------------------------------------------------------------------
# PDF: títulos em maiúsculas, colunas das orlas e das ferragens
# ---------------------------------------------------------------------------

def test_pdf_das_orlas_tem_a_ordem_pedida_e_nao_tem_a_origem(tmp_path):
    from pypdf import PdfReader

    assert [t for t, _w in ex.COLUNAS_PDF_ORLAS] == [
        "Materiais", "Orla", "Larg x Esp", "Ref PHC", "ML", "Stock / enc.", "Notas"]
    encomenda = [{"materiais": ["AGL_LINHO_19MM"], "orla": "PVC_0.4_LINHO", "larg_x_esp": "22 x 0.4",
                  "ref": "FO00035", "refs": ["FO00035"], "ml_final": 346, "stock": "", "obs": "x"}]
    assert ex.linhas_pdf_orlas(encomenda, {"FO00035": "ORLA PVC LINHO CANCUN"}) == [
        ["AGL_LINHO_19MM", "PVC_0.4_LINHO", "22 x 0.4", "FO00035", "346", "", "x"]]
    v = {c: "" for c in lmi.COLUNAS}
    v.update({"Descricao": "Teto", "Material": "AGL_MLM_LINHO_CANCUN_19MM", "Comp.": "900",
              "Larg.": "580", "Esp": "19", "Qt.": "1", "Artigo": "RP_01", "NCNO": "1",
              "Orla ESQ": "PVC_0.4_LINHO"})
    lista = lmi.nova_lista("OBRA", [{"chave": lmi.chave_da_linha(["1"], v), "v": v}],
                           ordem=lmi.ORDEM_PADRAO, cabecalho={})
    destino = ex.pdf_orlas(tmp_path / "orlas.pdf", lista)
    texto = " ".join(PdfReader(str(destino)).pages[0].extract_text().split())
    assert "ORIGEM" not in texto.upper()
    for titulo in ("MATERIAIS", "LARG X ESP", "REF PHC", "ML", "NOTAS"):
        assert titulo in texto
    # A descrição da orla no PHC deixou de ir para o papel (o Paulo, 15-12-2026, 2.º pedido).
    assert "DESCRI" not in texto.upper()
    assert "ML A ENCOMENDAR" not in texto.upper() and "C/ MARGEM" not in texto.upper()
    assert texto.index("MATERIAIS") < texto.index("ORLA") < texto.index("REF PHC") \
        < texto.index("STOCK")


def test_pdf_das_ferragens_qt_sem_unidade_enc_e_envia_estreitas():
    lista = {"obra": "OBRA", "ferragens_imos": lmi.agrupar_ferragens(
        [{"ID": 1, "ARTICLE_ID": "FF00001", "TEXT_SHORT": "Dobradiça", "CONTYPE": 15, "CNT": 4,
          "ASSOCPART": "10", "BOM_FLAG": 1}], SPP, ARTIGOS)}
    lmi.acrescentar_extra(lista, "", "Fita LED", 2.5, "ml")
    lmi.mudar_ferragem(lista, _rodape({"ferragens_imos": [
        g for g in lista["ferragens_imos"] if g["tipo"] == lmi.TIPO_SPP]})["chave"],
        "cortes_texto", "cortar na obra")
    secoes = ex.linhas_pdf_ferragens(lmi.ferragens_da_lista(lista))
    assert len(secoes) == 3
    for secao in secoes:
        assert secao["cabecalhos"][-2:] == ["Enc", "Envia"] and "Receb" not in secao["cabecalhos"]
        assert secao["larguras"][-2:] == ex.LARGURAS_VISTOS
        assert secao["larguras"][-2] == min(secao["larguras"])       # a mais estreita de todas
        assert sum(secao["larguras"]) == 200 and secao["zebra"]
        qt = secao["cabecalhos"].index("Qt")
        for linha in secao["linhas"]:
            assert linha[qt].replace(".", "").isdigit()               # só o valor, sem «ml»


def test_pdf_com_titulos_em_maiusculas_e_letra_um_ponto_acima(tmp_path):
    from pypdf import PdfReader

    lista = {"obra": "OBRA", "ferragens_imos": lmi.agrupar_ferragens(
        [{"ID": n, "ARTICLE_ID": f"FF0000{n}", "TEXT_SHORT": f"Ferragem {n}", "CONTYPE": 15,
          "CNT": 1, "ASSOCPART": "10", "BOM_FLAG": 1} for n in range(1, 5)], [], ARTIGOS)}
    destino = ex.pdf_ferragens(tmp_path / "f.pdf", lmi.ferragens_da_lista(lista), lista)
    pagina = PdfReader(str(destino)).pages[0]
    texto = " ".join(pagina.extract_text().split())
    for titulo in ("REF PHC", "DESCRIÇÃO", "ARTIGO", "ENC", "ENVIA"):
        assert titulo in texto
    assert "Receb" not in texto
    tamanhos = set()
    pagina.extract_text(visitor_text=lambda t, cm, tm, fonte, tamanho: tamanhos.add(
        round(tamanho * tm[3], 1)) if t.strip().startswith("Ferragem") else None)
    assert tamanhos == {8.0}                                          # era 7
    assert (ex.LETRA_POR_ARTIGO, ex.LETRAS_POR_ARTIGO["ID"], ex.LETRA_TITULOS_POR_ARTIGO) \
        == (13, 17, 13)


# ---------------------------------------------------------------------------
# Preparação de Produção: valem os PDF da Lista Material Integrada
# ---------------------------------------------------------------------------

def _contexto(base: Path) -> prep.PreparacaoContexto:
    obra = base / "1885_02_01_JF_VIVA"
    obra.mkdir(parents=True, exist_ok=True)
    nome = "1885_02_26_JF_VIVA"
    return prep.PreparacaoContexto(
        codigo_processo="26.1885_02_01_JF_VIVA", pasta_obra=obra, nome_enc_imos=nome,
        nome_plano_cut_rite="1885_02_01_26_JF_VIVA", pasta_layouts_pdf_imos=base / "layouts",
        conj_pdf_origem=base / "layouts" / f"{nome}.pdf", pasta_origem_cnc=base / "cnc",
        pasta_origem_cnc_obra=base / "cnc" / nome, pasta_programas_obra=obra / nome,
        pasta_destino_cnc=base / "mpr", pasta_destino_cnc_ano=base / "mpr" / "2026_MPR",
        pasta_destino_cnc_obra=base / "mpr" / "2026_MPR" / nome,
        conj_pdf=obra / f"CONJ_{nome}.pdf", projeto_pdf=obra / prep.PROJETO_PRODUCAO_PDF_NOME)


CHAVES_LISTAS = ("lista_material_pdf", "ferragens_a4_pdf", "etiqueta_palete_pdf",
                 "resumo_ml_orlas_pdf")


def test_preparacao_aceita_os_pdf_da_lista_material_integrada(tmp_path):
    contexto = _contexto(tmp_path)
    estados = {e.key: e for e in prep.recolher_estados(contexto)}
    for chave in CHAVES_LISTAS:
        assert estados[chave].estado == prep.ESTADO_PENDENTE
        assert "LMI_" in estados[chave].detalhe and "LMI_" in estados[chave].label
    obra = "1885_02_26_JF_VIVA"
    for sufixo in ("POR_ARTIGO", "FERRAGENS", "ETIQUETA_PALETE", "ORLAS"):
        (contexto.pasta_obra / f"LMI_{obra}_{sufixo}.pdf").write_bytes(b"%PDF")
    # Um Excel de ferragens mais novo não torna «desatualizado» o PDF da lista integrada.
    (contexto.pasta_obra / "1_List_Ferragens.xlsx").write_bytes(b"x")
    os.utime(contexto.pasta_obra / f"LMI_{obra}_FERRAGENS.pdf", (1_700_000_000, 1_700_000_000))
    estados = {e.key: e for e in prep.recolher_estados(contexto)}
    for chave in CHAVES_LISTAS:
        assert estados[chave].estado == prep.ESTADO_OK, chave
        assert "LMI_" in estados[chave].detalhe


def test_preparacao_continua_a_aceitar_os_pdf_do_excel_e_nao_confunde_ferragens(tmp_path):
    contexto = _contexto(tmp_path)
    obra = "1885_02_26_JF_VIVA"
    (contexto.pasta_obra / f"6_Lista_Material_{obra}.pdf").write_bytes(b"%PDF")
    # O «ferragens por artigo» da lista integrada não é o PDF das ferragens do armazém.
    (contexto.pasta_obra / f"LMI_{obra}_FERRAGENS_POR_ARTIGO.pdf").write_bytes(b"%PDF")
    estados = {e.key: e for e in prep.recolher_estados(contexto)}
    assert estados["lista_material_pdf"].estado == prep.ESTADO_OK
    assert estados["ferragens_a4_pdf"].estado == prep.ESTADO_PENDENTE


# ---------------------------------------------------------------------------
# As minhas listas: setas, colunas da lista dos colegas e lista geral
# ---------------------------------------------------------------------------

def _linhas(*nomes: str) -> list[dict]:
    return [lmi.linha_minha_lista({"descricao": nome}) for nome in nomes]


def _descricoes(dialogo) -> list[str]:
    return [l["descricao"] for l in dialogo.listas[dialogo._atual]]


def test_minhas_listas_botoes_subir_e_descer_movem_varias_linhas():
    QApplication.instance() or QApplication([])
    from app.ui.widgets import lista_material_ferragens as lf

    dialogo = lf.ListasFerragensDialog({"Cozinha": _linhas("A", "B", "C", "D")})
    dialogo.tabela.item(2, dialogo.COL_MARCA).setCheckState(Qt.CheckState.Checked)   # C marcada
    dialogo.tabela.clearSelection()
    dialogo._mover_varias(-1)                       # sem linha escolhida: move as marcadas
    assert _descricoes(dialogo) == ["A", "C", "B", "D"]
    assert dialogo._linhas_marcadas() == {1}        # a marca acompanha a linha
    dialogo.tabela.clearSelection()
    dialogo.tabela.setSelectionMode(dialogo.tabela.SelectionMode.MultiSelection)
    dialogo.tabela.selectRow(0)
    dialogo.tabela.selectRow(1)
    dialogo._mover_varias(1)                        # duas linhas em bloco
    assert _descricoes(dialogo) == ["B", "A", "C", "D"]
    assert {i.row() for i in dialogo.tabela.selectedIndexes()} == {1, 2}
    dialogo._mover_varias(1)
    dialogo._mover_varias(1)                        # já no fim: não mexe
    assert _descricoes(dialogo) == ["B", "D", "A", "C"]
    assert "fim" in dialogo.status_label.text()


def test_lista_dos_colegas_deixa_alargar_a_primeira_coluna():
    QApplication.instance() or QApplication([])
    from app.ui.widgets import lista_material_ferragens as lf

    janela = lf.ListasColegasDialog({"Angela": {"COZINHA/BALDES": _linhas("Balde")}}, "Luz")
    cabecalho = janela.arvore.header()
    assert cabecalho.sectionResizeMode(0) == QHeaderView.ResizeMode.Interactive
    janela.arvore.setColumnWidth(0, 610)
    assert janela.arvore.columnWidth(0) == 610


def test_importar_dos_colegas_pergunta_a_pasta_e_pode_criar_uma_nova(monkeypatch):
    QApplication.instance() or QApplication([])
    from PySide6.QtWidgets import QDialog

    from app.ui.widgets import lista_material_ferragens as lf

    def escolher_tudo(self):
        for item, _l, _o in self._linhas:
            item.setCheckState(0, Qt.CheckState.Checked)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(lf.ListasColegasDialog, "exec", escolher_tudo)
    monkeypatch.setattr(lf.QInputDialog, "getItem", lambda *a, **k: ("cozinha / Baldes", True))
    dialogo = lf.ListasFerragensDialog(
        {"Cozinha": _linhas("A")}, listas_colegas=lambda: {"Angela": {"X": _linhas("Balde")}})
    dialogo._dos_colegas()
    assert [l["descricao"] for l in dialogo.listas["Cozinha/Baldes"]] == ["Balde"]
    assert dialogo._atual == "Cozinha/Baldes"       # a subpasta nova fica dentro da que existia
    monkeypatch.setattr(lf.QInputDialog, "getItem", lambda *a, **k: ("", False))   # cancelou
    dialogo._dos_colegas()
    assert len(dialogo.listas["Cozinha/Baldes"]) == 1


def test_lista_geral_grava_para_todos_importa_e_poe_na_obra(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])
    from app.ui.widgets import lista_material_ferragens as lf

    caminho = lmi.ficheiro_lista_geral(tmp_path)
    assert caminho.parent.name == "_LISTA_GERAL" and lmi.ler_lista_geral(caminho)["listas"] == {}
    importadas, na_obra = [], []

    def importar(linhas):
        importadas.extend(linhas)
        return "Cozinha/Baldes"

    geral = lf.ListaGeralDialog(caminho, pasta_imagens=tmp_path, importar=importar,
                                por_na_obra=na_obra.extend)
    assert not geral.so_ver and "geral" in geral.windowTitle().lower()
    geral.listas["BALDES"] = _linhas("Balde 24L", "Balde 2x15L")
    geral._encher_nomes("BALDES")
    assert geral.alterada()
    assert geral._gravar_geral() and not geral.alterada()
    assert [l["descricao"] for l in lmi.ler_lista_geral(caminho)["listas"]["BALDES"]] == [
        "Balde 24L", "Balde 2x15L"]

    geral._importar_marcadas()                      # nada marcado: só avisa
    assert not importadas and "Marque" in geral.status_label.text()
    geral.tabela.item(1, geral.COL_MARCA).setCheckState(Qt.CheckState.Checked)
    geral._importar_marcadas()
    assert [l["descricao"] for l in importadas] == ["Balde 2x15L"]
    assert importadas[0]["origem"] == "Lista geral › BALDES"
    assert "Cozinha › Baldes" in geral.status_label.text() and not geral._linhas_marcadas()
    geral.tabela.item(0, geral.COL_MARCA).setCheckState(Qt.CheckState.Checked)
    geral._por_marcadas_na_obra()
    assert [l["descricao"] for l in na_obra] == ["Balde 24L"]

    # Outra gravação no mesmo dia: a cópia de segurança do dia fica como estava de manhã.
    geral.listas["BALDES"].append(lmi.linha_minha_lista({"descricao": "Balde 9004"}))
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    geral.reject()                                  # fechar com alterações: pergunta e grava
    assert len(lmi.ler_lista_geral(caminho)["listas"]["BALDES"]) == 3
    copias = list((caminho.parent / "_ARQUIVO").glob("*.json"))
    assert len(copias) == 1
    assert lmi.quem_esta_a_editar(caminho) is None  # o trinco fica livre ao fechar


def test_lista_geral_aberta_por_outro_fica_so_para_ver_e_importar(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])
    from app.ui.widgets import lista_material_ferragens as lf

    caminho = lmi.ficheiro_lista_geral(tmp_path)
    lmi.gravar_lista_geral(caminho, {"LUZ": _linhas("Transformador")})
    monkeypatch.setattr(lmi, "quem_esta_a_editar", lambda c: {
        "quem": "Angela", "pc": "PC-ANGELA", "desde": "2026-12-15 10:00:00"})
    importadas = []
    geral = lf.ListaGeralDialog(caminho, pasta_imagens=tmp_path,
                                importar=lambda l: importadas.extend(l) or "Luz")
    assert geral.so_ver and "Angela" in geral.status_label.text()
    assert not geral.gravar_btn.isEnabled() and not geral.obra_btn.isEnabled()
    assert geral.importar_btn.isEnabled()
    geral.tabela.item(0, geral.COL_MARCA).setCheckState(Qt.CheckState.Checked)
    geral._importar_marcadas()
    assert [l["descricao"] for l in importadas] == ["Transformador"]
    geral.reject()                                  # não pergunta nada nem mexe no trinco
    assert not caminho.with_suffix(".trinco").exists()


def test_minhas_listas_abrem_a_lista_geral_e_recebem_as_linhas(monkeypatch):
    QApplication.instance() or QApplication([])
    from app.ui.widgets import lista_material_ferragens as lf

    pedidos = []
    dialogo = lf.ListasFerragensDialog({"Cozinha": _linhas("A")}, lista_geral=pedidos.append)
    botao = next(b for b in dialogo.findChildren(lf.QPushButton) if b.text() == "Lista geral…")
    botao.click()
    assert pedidos == [dialogo]
    monkeypatch.setattr(lf.QInputDialog, "getItem", lambda *a, **k: ("Luz", True))
    assert dialogo.receber_linhas(_linhas("LED"), "da lista geral") == "Luz"
    assert [l["descricao"] for l in dialogo.listas["Luz"]] == ["LED"]


# ---------------------------------------------------------------------------
# Janela: Orlas com colunas que se arrastam; Cut-Rite pela obra da lista
# ---------------------------------------------------------------------------

def test_orlas_colunas_mudam_de_sitio_e_a_ordem_fica_memorizada(tmp_path):
    QApplication.instance() or QApplication([])
    from app.ui.dialogs.lista_material_integrada_dialog import ListaMaterialIntegradaDialog

    d = ListaMaterialIntegradaDialog(obra="OBRA", pasta_obra=tmp_path, cfg_imos=None)
    try:
        cabecalho = d.tabela_encomenda.horizontalHeader()
        assert cabecalho.sectionsMovable()
        assert not d.tabela.horizontalHeader().sectionsMovable()     # só nas Orlas
        assert not d.windowIcon().isNull()                           # ícone na barra do Windows
        assert d.windowFlags() & Qt.WindowType.WindowSystemMenuHint
        titulos = [t for _c, t in d.COLUNAS_ENCOMENDA]
        ultima = len(titulos) - 1
        cabecalho.moveSection(ultima, 0)                             # «Materiais» para o início
        assert d.prefs["ordem_colunas_tabelas"]["orlas_encomenda"][0] == "Materiais"
        cabecalho.moveSection(0, ultima)                             # como estava…
        d.prefs["ordem_colunas_tabelas"]["orlas_encomenda"] = ["Materiais", "Orla"]
        d._aplicar_larguras("orlas_encomenda")                       # …e a guardada volta
        assert cabecalho.visualIndex(ultima) == 0 and cabecalho.visualIndex(0) == 1
    finally:
        d._timer_larguras.stop()
        d.alterada, d.so_ver = False, True
        d.close()


def test_cutrite_usa_a_obra_da_lista_aberta_e_nao_a_escolhida_na_producao(monkeypatch):
    """O colega tinha outra obra escolhida na Produção: o plano saía com o nome dessa."""
    from types import SimpleNamespace

    from app.ui.pages import producao_page as pp

    criados = []

    class Trabalho:
        def __init__(self, **dados):
            criados.append(dados)
            raise RuntimeError("chega: só interessa com que dados ia ser lançado")

    class Mudo:
        def __getattr__(self, _nome):
            return lambda *a, **k: None

    monkeypatch.setattr(pp, "_CutRiteWorker", Trabalho)
    monkeypatch.setattr(pp, "CutRiteProgressDialog", lambda _pai: Mudo())
    monkeypatch.setattr(pp, "QThread", lambda _pai: Mudo())
    monkeypatch.setattr(pp.diario_bordo, "registar_acao", lambda *a, **k: None)
    outra = SimpleNamespace(id=99)
    pagina = SimpleNamespace(
        _cutrite_thread=None, cutrite_button=Mudo(),
        _processo_selecionado=lambda: outra,
        nome_plano_corte_input=SimpleNamespace(text=lambda: "0412_01_01_26_OUTRO_CLIENTE"),
        nome_enc_imos_ix_input=SimpleNamespace(text=lambda: "0412_01_26_OUTRO_CLIENTE"),
        _pasta_servidor_da_obra=lambda _p: "X:/outra")
    da_lista = SimpleNamespace(id=7, ano="2026", num_enc_phc="1885", versao_obra="02",
                               versao_plano="01", nome_cliente_simplex="JF_VIVA",
                               nome_cliente="JF VIVA", ref_cliente="")
    contexto = pp.ProducaoPage._contexto_cutrite_da_lista(
        pagina, da_lista, Path("X:/obras/1885_02"), "1885_02_26_JF_VIVA")
    assert contexto["nome_plano"].startswith("1885_02_01_26") and contexto["processo_id"] == 7
    try:
        pp.ProducaoPage._enviar_cutrite(pagina, fonte_excel=Path("lmi.xlsx"), contexto=contexto)
    except RuntimeError:
        pass
    assert criados == [{"processo_id": 7, "pasta_servidor": str(Path("X:/obras/1885_02")),
                        "nome_plano": contexto["nome_plano"],
                        "nome_enc_imos": "1885_02_26_JF_VIVA", "fonte_excel": Path("lmi.xlsx")}]


def test_da_lista_integrada_abre_a_lista_geral_importa_e_poe_na_obra(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])
    from app.ui.dialogs.lista_material_integrada_dialog import ListaMaterialIntegradaDialog
    from app.ui.widgets import lista_material_ferragens as lf

    lmi.gravar_lista_geral(lmi.ficheiro_lista_geral(tmp_path),
                           {"BALDES": _linhas("Balde 24L", "Balde 9004")})
    d = ListaMaterialIntegradaDialog(obra="OBRA", pasta_obra=tmp_path / "obra", cfg_imos=None)
    try:
        d.lista = lmi.nova_lista("OBRA", [], ordem=lmi.ORDEM_PADRAO, cabecalho={})
        d._encher_ferragens()
        monkeypatch.setattr(d, "_pasta_imagens_ferragens", lambda: tmp_path)
        monkeypatch.setattr(d, "_listas_dos_colegas", lambda: {})
        monkeypatch.setattr(d, "_gravar_prefs", lambda: True)
        monkeypatch.setattr(d, "_gravar_prefs_silencioso", lambda: None)
        monkeypatch.setattr(lf.QInputDialog, "getItem", lambda *a, **k: ("Cozinha/Baldes", True))

        def usar(geral):
            geral.tabela.item(0, geral.COL_MARCA).setCheckState(Qt.CheckState.Checked)
            geral._importar_marcadas()
            geral.tabela.item(1, geral.COL_MARCA).setCheckState(Qt.CheckState.Checked)
            geral._por_marcadas_na_obra()
            geral.reject()
            return 0

        monkeypatch.setattr(lf.ListaGeralDialog, "exec", usar)
        d._abrir_lista_geral()
        minhas = d.prefs["listas_ferragens"]["Cozinha/Baldes"]
        assert [l["descricao"] for l in minhas] == ["Balde 24L"]
        extras = [g for g in lmi.ferragens_da_lista(d.lista) if lmi.e_extra(g)]
        assert [g["descricao"] for g in extras] == ["Balde 9004"]
        assert d.alterada
    finally:
        d.alterada, d.so_ver = False, True
        d.close()


def test_pdf_das_orlas_tem_as_linhas_mais_altas():
    """A lista de orlas é curta: as linhas levam mais folga do que as das outras listas."""
    assert ex.FOLGA_LINHAS_PDF_ORLAS >= 5


def test_pdf_das_ferragens_linha_sem_imagem_tem_altura_minima(tmp_path):
    """Uma ferragem sem imagem (ex.: um interruptor) não sai numa linha baixinha."""
    from reportlab.lib.units import mm
    from reportlab.platypus import Spacer

    lista = {"obra": "OBRA", "ferragens_imos": lmi.agrupar_ferragens(
        [{"ID": 1, "ARTICLE_ID": "FF00001", "TEXT_SHORT": "Interruptor", "CONTYPE": 15, "CNT": 1,
          "ASSOCPART": "10", "BOM_FLAG": 1}], SPP, ARTIGOS)}
    ferragens = lmi.ferragens_da_lista(lista)
    vistas = []
    original = ex.linhas_pdf_ferragens

    def espia(lista_f, imagem=lambda g: ""):
        secoes = original(lista_f, imagem)
        vistas.extend(secoes)
        return secoes

    ex.linhas_pdf_ferragens = espia
    try:
        ex.pdf_ferragens(tmp_path / "f.pdf", ferragens, lista)
    finally:
        ex.linhas_pdf_ferragens = original
    celula = vistas[0]["linhas"][0][0]
    assert isinstance(celula, Spacer)
    assert celula.height >= ex.ALTURA_MINIMA_LINHA_FERRAGENS_MM * mm - 0.01
    assert ex.ALTURA_MINIMA_LINHA_FERRAGENS_MM >= 9


def test_icone_do_windows_nunca_levanta_erro():
    """Só cosmético: fora do Windows ou sem janela devolve False em vez de rebentar."""
    from app.ui.icones import forcar_icone_windows

    assert forcar_icone_windows(object()) is False



def test_pdf_das_ferragens_imagem_baixa_tambem_tem_altura_minima(tmp_path):
    """Uma imagem larga e baixa (um cabo, um interruptor) não deixa a linha ficar baixinha."""
    from PySide6.QtGui import QImage
    from reportlab.lib.units import mm

    figura = tmp_path / "cabo.png"
    imagem = QImage(400, 40, QImage.Format.Format_RGB32)
    imagem.fill(0xFFFFFF)
    assert imagem.save(str(figura))
    lista = {"obra": "OBRA", "ferragens_imos": lmi.agrupar_ferragens(
        [{"ID": 1, "ARTICLE_ID": "FF00001", "TEXT_SHORT": "Interruptor", "CONTYPE": 15, "CNT": 1,
          "ASSOCPART": "10", "BOM_FLAG": 1}], SPP, ARTIGOS)}
    ferragens = lmi.ferragens_da_lista(lista)
    vistas = []
    original = ex.linhas_pdf_ferragens

    def espia(lista_f, imagem=lambda g: ""):
        secoes = original(lista_f, imagem)
        vistas.extend(secoes)
        return secoes

    ex.linhas_pdf_ferragens = espia
    try:
        ex.pdf_ferragens(tmp_path / "f.pdf", ferragens, lista,
                         {ferragens[0]["chave"]: str(figura)})
    finally:
        ex.linhas_pdf_ferragens = original
    celula = vistas[0]["linhas"][0][0]
    assert celula.wrap(100, 100)[1] >= ex.ALTURA_MINIMA_LINHA_FERRAGENS_MM * mm - 0.01
