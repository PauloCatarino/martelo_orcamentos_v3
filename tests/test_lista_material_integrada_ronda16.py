"""Lista Material Integrada, 16.ª ronda (o Paulo, 19-12-2026): «Trocar por equivalente…» nas
Ferragens. A linha do iMos fica riscada e entra no lugar dela o artigo escolhido no PHC ou
nas Matérias-Primas (o mesmo noutra cor), com a pesquisa em pedaços separados por «%»."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QDialog  # noqa: E402

from app.services import lista_material_integrada_service as lmi  # noqa: E402

CANTO = {"ID": 1, "ARTICLE_ID": "FF04035", "TEXT_SHORT": "Canto Rodape_Aluminio_H120",
         "COLOR": "ALUMINIO", "SUPPLIER": "FEBOL", "ORDER_ID": "K510000603", "CONTYPE": 15,
         "CNT": 2, "ASSOCPART": "10", "BOM_FLAG": 1, "CONNECTORSETNAME": "CNT_RDP_PVC"}
DOBRADICA = {"ID": 2, "ARTICLE_ID": "FF00060", "TEXT_SHORT": "BLUM-Dobradiça Copo Recta",
             "CONTYPE": 15, "CNT": 6, "ASSOCPART": "10", "BOM_FLAG": 1}
RODAPE = {"ID": 3, "ARTICLE_ID": "FF00258", "TEXT_SHORT": "Rodape PVC_Branco_H_XXX",
          "RENDERP": "BRANCO", "CLENG": 1200, "WIDTH": 12, "THK": 120, "ASSOCPART": "10"}

# Descrições reais do PHC (19-12-2026), sem preços.
PHC = [
    {"origem": "PHC", "ref_phc": "FF01127", "descricao": "CANTO RODAPE  BRANCO SEM ALUMINIO H120",
     "un": "UN", "fornecedor": "ARTIMOL - ARTIGOS DE MOBILIARIO, LDA"},
    {"origem": "PHC", "ref_phc": "FF04035", "descricao": "CANTO RODAPE 90º BRANCO H120", "un": "UN"},
    {"origem": "PHC", "ref_phc": "FF00283", "descricao": "CANTO RODAPE 90º PRETO H120", "un": "UN",
     "fornecedor": "ARTIMOL - ARTIGOS DE MOBILIARIO, LDA"},
    {"origem": "PHC", "ref_phc": "FF00625", "descricao": "CANTO RODAPÉ ALUMINIO H120", "un": "UN"},
    {"origem": "PHC", "ref_phc": "FF00508", "descricao": "CANTO RODAPÉ ALUMINIO H150", "un": "UN",
     "fornecedor": "FEBOL FERRAGENS DA BORRALHA LDA"},
    {"origem": "PHC", "ref_phc": "FF04038", "descricao": "CANTO RODAPE FLEXIVEL 180º BRANCO H120",
     "un": "UN", "fornecedor": "FEBOL FERRAGENS DA BORRALHA LDA"},
]


def _lista() -> dict:
    return {"obra": "OBRA", "ferragens_imos": lmi.agrupar_ferragens(
        [CANTO, DOBRADICA], [RODAPE], {"10": "RP_K_38"})}


def _linha(lista: dict, ref: str, **opcoes) -> dict:
    return next(g for g in lmi.ferragens_da_lista(lista, **opcoes) if g["ref_phc"] == ref)


# ---------------------------------------------------------------------------
# 1. A pesquisa: pedaços separados por «%», sem a cor
# ---------------------------------------------------------------------------

def test_texto_da_pesquisa_sai_da_descricao_sem_a_cor():
    assert lmi.texto_para_equivalentes("Canto Rodape_Aluminio_H120", "ALUMINIO") == "canto%rodape%h120"
    assert lmi.texto_para_equivalentes("Rodape PVC_Branco_H_120", "BRANCO") == "rodape%pvc%h120"
    assert lmi.texto_para_equivalentes(
        "Corrediça Ext. Total Solft Close SILVER 450MM", "galvanizado") \
        == "corredica%ext%total%solft%close%450"


def test_pedacos_da_pesquisa_separados_por_percentagem():
    assert lmi.termos_de_pesquisa(" canto % rodapé%%H120 ") == ["canto", "rodapé", "H120"]
    assert lmi.termos_de_pesquisa("canto rodape") == ["canto rodape"]   # espaço = frase
    assert lmi.termos_de_pesquisa("a%'; DROP TABLE ST;--") == []        # nada inseguro passa
    assert lmi.termos_de_pesquisa("") == []


def test_sql_do_phc_exige_todos_os_pedacos_e_ignora_acentos():
    from app.services.phc_sql import assert_select_only

    sql = lmi.sql_catalogo_phc(["canto", "rodape", "h120"], 200)
    assert_select_only(sql)
    assert sql.startswith("SELECT TOP 200 ")
    assert sql.count("COLLATE Latin1_General_CI_AI LIKE") == 3
    assert "LIKE '%rodape%'" in sql and " AND (ref LIKE 'h120%'" in sql
    assert "inactivo = 0" in sql


# ---------------------------------------------------------------------------
# 2. Do mais parecido para o menos
# ---------------------------------------------------------------------------

def test_equivalentes_ordenados_por_semelhanca_sem_contar_a_cor():
    alvo = _linha(_lista(), "FF04035")
    ordenados = lmi.ordenar_equivalentes(alvo, PHC)
    refs = [r["ref_phc"] for r in ordenados]
    # A mesma altura primeiro; «sem alumínio» e «flexível» (palavras a mais) e o H150 no fim.
    assert set(refs[:3]) == {"FF04035", "FF00283", "FF00625"}
    assert refs.index("FF00508") > 2 and refs.index("FF04038") > 2
    por_ref = {r["ref_phc"]: r for r in ordenados}
    assert por_ref["FF04035"]["atual"] and not por_ref["FF00283"]["atual"]
    assert por_ref["FF00283"]["cor_lida"] == "PRETO"
    assert por_ref["FF00625"]["cor_lida"] == "ALUMINIO"
    assert por_ref["FF00625"]["semelhanca"] > por_ref["FF00508"]["semelhanca"]


def test_ja_escolhidos_antes_ficam_no_cimo():
    alvo = _linha(_lista(), "FF04035")
    ordenados = lmi.ordenar_equivalentes(alvo, PHC, {"FF04038": 2})
    assert ordenados[0]["ref_phc"] == "FF04038" and ordenados[0]["usada"] == 2


# ---------------------------------------------------------------------------
# 3. A troca: a antiga riscada, a nova no lugar dela
# ---------------------------------------------------------------------------

def test_trocar_risca_a_antiga_e_poe_a_nova_no_lugar():
    lista = _lista()
    antes = [g["ref_phc"] for g in lmi.ferragens_da_lista(lista)]
    canto = _linha(lista, "FF04035")
    nova = lmi.trocar_ferragem(lista, canto, PHC[2])
    depois = lmi.ferragens_da_lista(lista)
    # A mesma ordem, com a Ref nova no sítio da antiga e no mesmo grupo (não vai para «Extra»).
    assert [g["ref_phc"] for g in depois] == ["FF00283" if r == "FF04035" else r for r in antes]
    trocada = _linha(lista, "FF00283")
    assert trocada["tipo"] == lmi.TIPO_FERRAGEM and lmi.e_extra(trocada)
    assert (trocada["qt"], trocada["un"], trocada["cor"]) == (2.0, "UN", "PRETO")
    assert trocada["artigo_principal"] == "RP_K_38" and trocada["artigos_qt"] == {"RP_K_38": 2.0}
    assert trocada["jogos"] == ["CNT_RDP_PVC"]
    assert trocada["trocada_de"]["ref_phc"] == "FF04035"
    assert "FF04035" in lmi.texto_troca(trocada) and "ALUMINIO" in lmi.texto_troca(trocada)
    assert nova["preco"] == "" and trocada["preco_imos"] == 0.0   # o preço segue a Ref nova
    # A antiga só se vê em «mostrar removidas», riscada e logo acima da nova.
    todas = lmi.ferragens_da_lista(lista, mostrar_removidas=True)
    posicao = [g["ref_phc"] for g in todas].index("FF04035")
    assert todas[posicao]["removida"] and todas[posicao]["trocada_por"] == nova["chave"]
    assert todas[posicao + 1]["ref_phc"] == "FF00283"


def test_trocar_mantem_a_imagem_da_linha_antiga():
    """O Paulo, 19-12-2026: mesmo com a cor errada, é melhor uma imagem do que só texto."""
    lista = {"obra": "OBRA", "ferragens_imos": lmi.agrupar_ferragens(
        [dict(CANTO, PHOTO="canto_rodape.png")], [], {"10": "A"})}
    lmi.mudar_ferragem(lista, _linha(lista, "FF04035")["chave"], "imagem_lista", "_IMAGENS/c.png")
    lmi.trocar_ferragem(lista, _linha(lista, "FF04035"), PHC[2])
    nova = _linha(lista, "FF00283")
    assert nova["imagem"] == "canto_rodape.png" and nova["imagem_lista"] == "_IMAGENS/c.png"
    assert nova["trocada_de"]["ref_fornecedor"] == "K510000603"   # para a «<ref>.png» do iMos


def test_trocar_um_perfil_mantem_os_cortes_e_os_metros():
    lista = _lista()
    rodape = _linha(lista, "FF00258")
    lmi.trocar_ferragem(lista, rodape, {"origem": "PHC", "ref_phc": "FF00282",
                                        "descricao": "RODAPE PVC PRETO H120", "un": "ML"})
    novo = _linha(lista, "FF00282")
    assert novo["tipo"] == lmi.TIPO_SPP and novo["un"] == "ml" and novo["qt"] == 1.2
    assert [c["comp"] for c in lmi.cortes_da_ferragem(novo)] == [1200]
    assert not [g for g in lmi.ferragens_da_lista(lista) if g["ref_phc"] == "FF00258"]


def test_trocar_com_outra_quantidade_e_desfazer():
    lista = _lista()
    nova = lmi.trocar_ferragem(lista, _linha(lista, "FF04035"), PHC[3], qt=4)
    assert _linha(lista, "FF00625")["qt"] == 4.0
    assert lmi.desfazer_troca(lista, nova["chave"]) == _linha(lista, "FF04035")["chave"]
    assert not lista["ferragens_extra"] and not lista.get("ferragens_marcas")
    assert not _linha(lista, "FF04035")["removida"]
    assert lmi.desfazer_troca(lista, "extra:99") == ""


def test_troca_avisa_quando_o_imos_muda_a_quantidade_ou_a_linha():
    lista = _lista()
    lmi.trocar_ferragem(lista, _linha(lista, "FF04035"), PHC[2])
    assert _linha(lista, "FF00283")["avisos"] == []
    # «Atualizar do iMos» com mais cantos: a linha trocada não acompanha sozinha.
    lista["ferragens_imos"] = lmi.agrupar_ferragens([dict(CANTO, CNT=4), DOBRADICA], [], {"10": "A"})
    assert _linha(lista, "FF00283")["avisos"] == ["troca: no iMos a quantidade passou de 2 para 4"]
    # Corrigiram a ferragem no iMos: a linha original já não existe.
    lista["ferragens_imos"] = lmi.agrupar_ferragens(
        [dict(CANTO, ARTICLE_ID="FF00625"), DOBRADICA], [], {"10": "A"})
    assert _linha(lista, "FF00283")["avisos"][0].startswith("troca: a linha original já não vem")


def test_historico_diz_o_que_foi_trocado():
    import copy

    lista = _lista()
    antes = copy.deepcopy(lista)
    lmi.trocar_ferragem(lista, _linha(lista, "FF04035"), PHC[2])
    texto = lmi.resumo_alteracoes(antes, lista)
    assert "ferragem trocada: FF04035 «Canto Rodape_Aluminio_H120» → FF00283" in texto
    assert "ferragem trocada" not in lmi.resumo_alteracoes(copy.deepcopy(lista), lista)


# ---------------------------------------------------------------------------
# 4. Equivalências aprendidas: valem para todos os colegas
# ---------------------------------------------------------------------------

def test_equivalencias_ficam_num_ficheiro_de_todos(tmp_path):
    ficheiro = lmi.ficheiro_equivalencias(tmp_path)
    assert ficheiro.parent.name == lmi.PASTA_LISTA_GERAL
    assert lmi.ler_equivalencias(ficheiro) == []
    canto = _linha(_lista(), "FF04035")
    assert lmi.registar_equivalencia(ficheiro, canto, PHC[2])
    assert lmi.registar_equivalencia(ficheiro, canto, PHC[2])
    assert lmi.registar_equivalencia(ficheiro, {"ref_phc": "FF00283", "descricao": "x"}, PHC[3])
    assert not lmi.registar_equivalencia(ficheiro, canto, PHC[1])      # a própria Ref
    pares = lmi.ler_equivalencias(ficheiro)
    assert [(p["a"], p["b"], p["n"]) for p in pares] == [("FF04035", "FF00283", 2),
                                                         ("FF00283", "FF00625", 1)]
    # Quem tem o FF04035 vê o preto (2 vezes) e, por intermédio dele, o alumínio.
    assert lmi.equivalentes_usadas(pares, canto) == {"FF00283": 2, "FF00625": 1}
    assert lmi.equivalentes_usadas(pares, {"ref_phc": "FF00625"}) == {"FF00283": 1, "FF04035": 2}


def test_linha_sem_ref_phc_aprende_pela_descricao(tmp_path):
    ficheiro = lmi.ficheiro_equivalencias(tmp_path)
    grelha = {"ref_phc": "PHC ?", "descricao": "Grelha Veludo Reguas Altura 60mm", "cor": ""}
    assert lmi.registar_equivalencia(ficheiro, grelha, {"ref_phc": "FF09999", "descricao": "GRELHA"})
    assert lmi.equivalentes_usadas(lmi.ler_equivalencias(ficheiro), grelha) == {"FF09999": 1}


# ---------------------------------------------------------------------------
# 5. A janela e o menu
# ---------------------------------------------------------------------------

def test_janela_abre_com_a_pesquisa_preenchida_e_alarga_se_nao_houver_nada():
    QApplication.instance() or QApplication([])
    from app.ui.widgets.lista_material_ferragens import EquivalentesDialog

    pedidos = []

    def procurar(termo):
        pedidos.append(termo)
        return PHC if termo == "canto%rodape" else []

    alvo = dict(_linha(_lista(), "FF04035"), descricao="Canto Rodape_Aluminio_H120 Especial")
    janela = EquivalentesDialog(alvo, procurar, {"FF00625": 1})
    try:
        assert janela.termo.text() == "canto%rodape%h120%especial"
        janela._correr(alargar=True)
        assert pedidos == ["canto%rodape%h120%especial", "canto%rodape%h120", "canto%rodape"]
        assert janela.termo.text() == "canto%rodape"
        assert "canto%rodape" in janela.status_label.text()
        assert janela.tabela.item(0, 2).text() == "FF00625"       # já usado: no cimo
        assert janela.tabela.item(0, 0).text().startswith("★")
        assert janela.escolhidos()[0]["ref_phc"] == "FF00625"     # 1.ª linha que não é a atual
        assert janela.qt.text() == "2" and janela.btn_ok.text() == "Trocar"
        assert janela.status_label.text() and janela.btn_ok.toolTip() and janela.termo.toolTip()
        # Artigo por PAR numa linha em UN: avisa para confirmar a quantidade.
        janela._resultados = lmi.ordenar_equivalentes(alvo, [dict(PHC[2], un="PAR", preco=1.0)])
        janela._encher()
        janela.tabela.selectRow(0)
        janela._ver_escolhido()
        assert "por PAR" in janela.aviso.text() and "confirme a quantidade" in janela.aviso.text()
    finally:
        janela.close()


def _imagem_falsa(vistos: list, verdadeira):
    """Regista as Ref PHC por onde a procura da imagem passa."""
    def procurar(self, g):
        vistos.append(g.get("ref_phc"))
        return verdadeira(self, g)
    return procurar


def test_trocar_pelo_menu_grava_a_equivalencia_e_ctrl_z_desfaz(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])
    from app.ui.dialogs.lista_material_integrada_dialog import ListaMaterialIntegradaDialog
    from app.ui.widgets import lista_material_ferragens as lf

    d = ListaMaterialIntegradaDialog(obra="OBRA", pasta_obra=tmp_path / "obra", cfg_imos=None)
    try:
        d.lista = lmi.nova_lista("OBRA", [], ordem=lmi.ORDEM_PADRAO, cabecalho={})
        d.lista["ferragens_imos"] = _lista()["ferragens_imos"]
        d._encher_ferragens()
        monkeypatch.setattr(d, "_pasta_imagens_ferragens", lambda: tmp_path)
        monkeypatch.setattr(d, "_procurar_equivalentes", lambda termo: PHC)

        def usar(janela):
            janela._correr()
            janela.tabela.selectRow([r["ref_phc"] for r in janela._resultados].index("FF00283"))
            return QDialog.DialogCode.Accepted

        monkeypatch.setattr(lf.EquivalentesDialog, "exec", usar)
        d._trocar_ferragem(_linha(d.lista, "FF04035"))
        refs = [g["ref_phc"] for g in lmi.ferragens_da_lista(d.lista)]
        assert "FF00283" in refs and "FF04035" not in refs and d.alterada
        assert "1 trocada(s) por equivalente" in d.titulo_ferragens.text()
        assert "FF00283" in d.status_label.text()
        pares = lmi.ler_equivalencias(lmi.ficheiro_equivalencias(tmp_path))
        assert [(p["a"], p["b"]) for p in pares] == [("FF04035", "FF00283")]
        # A linha nova mostra a imagem da antiga, mesmo numa troca gravada sem a imagem.
        nova = _linha(d.lista, "FF00283")
        vistos = []
        monkeypatch.setattr(type(d), "_imagem_ferragem", _imagem_falsa(vistos, type(d)._imagem_ferragem))
        d._imagem_ferragem(dict(nova, imagem="", trocada_de={"chave": nova["trocada_de"]["chave"]}))
        assert vistos[-1] == "FF04035"
        monkeypatch.undo()
        monkeypatch.setattr(d, "_pasta_imagens_ferragens", lambda: tmp_path)
        # Eliminar a linha nova não deixa a obra sem a ferragem: volta a original.
        d._eliminar_ferragens([_linha(d.lista, "FF00283")])
        assert [g["ref_phc"] for g in lmi.ferragens_da_lista(d.lista)].count("FF04035") == 1
        d._desfazer_ultima()
        assert "FF00283" in [g["ref_phc"] for g in lmi.ferragens_da_lista(d.lista)]
        d._desfazer_troca_ferragem(_linha(d.lista, "FF00283"))
        assert not d.lista["ferragens_extra"]
    finally:
        d.alterada, d.so_ver = False, True
        d.close()
