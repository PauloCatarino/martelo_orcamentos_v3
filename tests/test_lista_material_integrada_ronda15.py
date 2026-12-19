"""Lista Material Integrada, 15.ª ronda (o Paulo, 19-12-2026, obras 2069_01 e 1910_01):
coluna «Env» no PDF do armazém, «Cortes / medidas» das linhas à mão no PDF, preço das placas
pelo código FM do Woodstore no PHC e pergunta dos artigos com «Quantity in BOM» = 0."""

from __future__ import annotations

import os
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from app.services import lista_material_custo_service as c  # noqa: E402
from app.services import lista_material_integrada_export as ex  # noqa: E402
from app.services import lista_material_integrada_service as lmi  # noqa: E402

DOBRADICA = {"ID": 1, "ARTICLE_ID": "FF00001", "TEXT_SHORT": "Dobradiça", "CONTYPE": 15,
             "CNT": 4, "ASSOCPART": "10", "BOM_FLAG": 1}


def _secao(secoes, titulo):
    return next(s for s in secoes if s["titulo"].upper().startswith(titulo))


# ---------------------------------------------------------------------------
# 1. PDF do armazém: «Env» em vez de «Envia», com a largura do «Enc»
# ---------------------------------------------------------------------------

def test_vistos_enc_e_env_com_a_mesma_largura():
    assert ex.VISTOS_PDF == ["Enc", "Env"]
    assert ex.LARGURAS_VISTOS[0] == ex.LARGURAS_VISTOS[1]
    lista = {"obra": "OBRA", "ferragens_imos": lmi.agrupar_ferragens([DOBRADICA], [], {"10": "A"})}
    for secao in ex.linhas_pdf_ferragens(lmi.ferragens_da_lista(lista)):
        assert secao["cabecalhos"][-2:] == ["Enc", "Env"]
        assert "Envia" not in secao["cabecalhos"]
        assert sum(secao["larguras"]) == 200


# ---------------------------------------------------------------------------
# 2. PDF do armazém: «Cortes / medidas» das linhas preenchidas à mão
# ---------------------------------------------------------------------------

def test_extras_com_cortes_medidas_saem_no_pdf():
    """A fita LED da 2069_01: «5 x 4.5» na coluna Cortes / medidas tem de sair no PDF."""
    lista = {"obra": "OBRA", "ferragens_imos": []}
    fita = lmi.acrescentar_extra(lista, "FF01486", "FITA LED CONTINUO", 2, "ML")
    lmi.mudar_ferragem(lista, fita["chave"], "cortes_texto", "5 x 4.5")
    lmi.mudar_ferragem(lista, fita["chave"], "obs", "4600")
    lmi.acrescentar_extra(lista, "FF01331", "CAIXA DISTRIBUICAO", 1)
    extras = _secao(ex.linhas_pdf_ferragens(lmi.ferragens_da_lista(lista)), "EXTRAS")
    coluna = extras["cabecalhos"].index(ex.TITULO_MEDIDAS_PDF)
    assert [linha[coluna] for linha in extras["linhas"]] == ["5 x 4.5", ""]
    notas = extras["cabecalhos"].index("Notas")
    assert extras["linhas"][0][notas] == "4600"
    assert len(extras["cabecalhos"]) == len(extras["larguras"]) == len(extras["linhas"][0])
    assert sum(extras["larguras"]) == 200


def test_sem_medidas_escritas_o_pdf_fica_como_estava():
    lista = {"obra": "OBRA", "ferragens_imos": lmi.agrupar_ferragens([DOBRADICA], [], {"10": "A"})}
    lmi.acrescentar_extra(lista, "FF01331", "CAIXA DISTRIBUICAO", 1)
    for secao in ex.linhas_pdf_ferragens(lmi.ferragens_da_lista(lista)):
        assert ex.TITULO_MEDIDAS_PDF not in secao["cabecalhos"]
        assert sum(secao["larguras"]) == 200


def test_ferragem_com_medidas_escritas_tambem_sai():
    lista = {"obra": "OBRA", "ferragens_imos": lmi.agrupar_ferragens([DOBRADICA], [], {"10": "A"})}
    chave = lmi.ferragens_da_lista(lista)[0]["chave"]
    lmi.mudar_ferragem(lista, chave, "cortes_texto", "1800")
    ferragens = _secao(ex.linhas_pdf_ferragens(lmi.ferragens_da_lista(lista)), "FERRAGENS")
    coluna = ferragens["cabecalhos"].index(ex.TITULO_MEDIDAS_PDF)
    assert ferragens["linhas"][0][coluna] == "1800"
    assert len(ferragens["cabecalhos"]) == len(ferragens["larguras"]) == len(ferragens["linhas"][0])
    assert sum(ferragens["larguras"]) == 200


def test_pdf_ferragens_com_medidas_gera_o_ficheiro(tmp_path):
    from pypdf import PdfReader

    lista = {"obra": "OBRA", "ferragens_imos": []}
    fita = lmi.acrescentar_extra(lista, "FF01486", "FITA LED CONTINUO", 2, "ML")
    lmi.mudar_ferragem(lista, fita["chave"], "cortes_texto", "5 x 4.5")
    destino = ex.pdf_ferragens(tmp_path / "f.pdf", lmi.ferragens_da_lista(lista), lista)
    texto = "".join(p.extract_text() for p in PdfReader(str(destino)).pages)
    assert "CORTES /" in texto and "MEDIDAS" in texto and "5 x 4.5" in texto and "ENV" in texto
    assert "ENVIA" not in texto


# ---------------------------------------------------------------------------
# 3. Custo da obra: placa sem preço nas Matérias-Primas
# ---------------------------------------------------------------------------

def _mp(ident, ref_le, descricao, preco, ref_phc=""):
    return SimpleNamespace(id=ident, ref_le=ref_le, ref_phc=ref_phc, descricao=descricao,
                           unidade="M2", preco_liquido=preco, familia_martelo="PLACAS", nome_imos="", espessura=None,
                           familia_original_excel="PLACAS")


def test_descricao_igual_sem_traco_baixo_nem_espacos_a_mais():
    """A PLC0047 tem dois espaços antes de «30MM»: continua a ser a mesma placa."""
    catalogo = [_mp(1, "PLC0047", "AGL MLM CARVALHO SERRADO M6054/NTL  30MM", 22.22),
                _mp(2, "PLC0046", "AGL MLM CARVALHO SERRADO M6054/NTL 19MM", 33.33)]
    mp = c._mp_da_placa_pela_descricao("AGL_MLM_CARVALHO_SERRADO_M6054/NTL_30MM", catalogo)
    assert mp is catalogo[0]
    assert c._mp_da_placa_pela_descricao("AGL_MLM_OUTRA_30MM", catalogo) is None


def test_preco_do_phc_pelo_codigo_do_woodstore():
    refs = {"AGL_30": "FM00167", "AGL_UN": "FM00001", "PARECIDA": "FM00974"}
    woodstore = {"AGL_30": {"estado": "igual"}, "AGL_UN": {"estado": "igual"},
                 "PARECIDA": {"estado": "parecido"}}
    artigos = {
        "FM00167": {"Ref": "FM00167", "Preco_Custo": 11.11, "Preco_Ultimo": 0, "Unidade": "MT2"},
        "FM00001": {"Ref": "FM00001", "Preco_Custo": 55.55, "Preco_Ultimo": 0, "Unidade": "UN"},
        "FM00974": {"Ref": "FM00974", "Preco_Custo": 0, "Preco_Ultimo": 44.44, "Unidade": "MT2"},
    }
    precos = c.precos_placas_dos_artigos(refs, woodstore, artigos)
    assert precos["AGL_30"] == (11.11, c.ORIGEM_PHC, "FM00167")
    assert "AGL_UN" not in precos                          # à unidade: não se adivinha
    assert precos["PARECIDA"] == (44.44, c.ORIGEM_PHC_PARECIDA, "FM00974")
    assert c.ORIGEM_PHC_PARECIDA in c.ORIGENS_A_CONFIRMAR


def test_ref_woodstore_so_aceita_codigos_do_phc():
    assert c._ref_woodstore({"referencia": " fm00167 "}) == "FM00167"
    assert c._ref_woodstore({"referencia": "123; DROP"}) == ""
    assert c._ref_woodstore(None) == ""


def test_linha_da_placa_com_preco_do_phc_e_avisos():
    resumo = [{"material": "AGL_30", "m2": 5.0}, {"material": "SEM", "m2": 1.0},
              {"material": "PAR", "m2": 1.0}]
    precos = {"AGL_30": (11.11, c.ORIGEM_PHC, "FM00167"),
              "PAR": (77.77, c.ORIGEM_PHC_PARECIDA, "FM00974")}
    linhas = {l.descricao: l for l in c.linhas_placas(resumo, {}, precos)}
    assert linhas["AGL_30"].preco == 11.11 and linhas["AGL_30"].origem == c.ORIGEM_PHC
    assert not linhas["AGL_30"].aviso and not linhas["AGL_30"].sem_preco
    assert linhas["SEM"].sem_preco and "PHC" in linhas["SEM"].aviso
    assert linhas["PAR"].a_confirmar and "parecida" in linhas["PAR"].aviso


def test_precos_das_placas_ordem_mp_depois_phc(monkeypatch):
    """Sem associação: 1.º a descrição nas Matérias-Primas, 2.º a Ref PHC = FM nas MP, 3.º o PHC."""
    from app.services import analise_custo_mapeamento_service as maps
    from app.services import custo_ferragens_service as cf

    catalogo = [_mp(1, "PLC0047", "AGL MLM CARVALHO SERRADO M6054/NTL  30MM", 22.22),
                _mp(2, "PLC0099", "PLACA COM OUTRO NOME", 66.66, ref_phc="FM00500")]
    monkeypatch.setattr(maps, "load_catalog", lambda s: catalogo)
    monkeypatch.setattr(maps, "load_mappings", lambda s: {})
    monkeypatch.setattr(maps, "load_components", lambda s: [])
    lidas = []

    def ler_phc(_s, refs):
        lidas.extend(refs)
        return {"FM00167": {"Ref": "FM00167", "Descricao": "AGL 30", "Preco_Custo": 11.11,
                            "Unidade": "MT2"}}

    monkeypatch.setattr(cf, "ler_precos_phc", ler_phc)
    sessao = SimpleNamespace(rollback=lambda: None)
    woodstore = {"AGL_MLM_CARVALHO_SERRADO_M6054/NTL_30MM": {"referencia": "FM00999",
                                                            "estado": "igual"},
                 "NOME_IMOS_DIFERENTE": {"referencia": "FM00500", "estado": "igual"},
                 "SO_NO_PHC": {"referencia": "FM00167", "estado": "igual"}}
    phc_lido = {}
    precos = c.precos_das_placas(sessao, list(woodstore), woodstore, phc_lido)
    assert precos["AGL_MLM_CARVALHO_SERRADO_M6054/NTL_30MM"][:2] == (22.22, c.ORIGEM_MP)
    assert precos["NOME_IMOS_DIFERENTE"][:2] == (66.66, c.ORIGEM_MP)
    assert precos["SO_NO_PHC"] == (11.11, c.ORIGEM_PHC, "FM00167")
    assert lidas == ["FM00167"]                         # ao PHC só vão as que faltam
    assert "FM00167" in phc_lido


# ---------------------------------------------------------------------------
# 4. Artigos com «Quantity in BOM» = 0
# ---------------------------------------------------------------------------

def _peca(artigo, qt):
    return {"chave": f"{artigo}{qt}", "v": {"Artigo": artigo, "Qt.": qt, "Descricao": "Lateral"}}


def test_artigos_com_qt_zero():
    linhas = [_peca("RP_01", "2"), _peca("RP_02", "0"), _peca("RP_02", "0"), _peca("", "0")]
    assert lmi.artigos_qt_zero(linhas) == {"RP_02": 2, "(sem artigo)": 1}
    assert lmi.sem_qt_zero(linhas) == [linhas[0]]


def test_ferragens_do_artigo_com_bom_zero_nao_entram_e_contam():
    purch = [DOBRADICA, {**DOBRADICA, "ID": 2}]
    fatores = {"2": 0.0}
    assert lmi.ferragens_bom_zero(purch, [], fatores) == 1
    ferragens = lmi.agrupar_ferragens(purch, [], {"10": "A"}, fator_de=fatores)
    assert ferragens[0]["qt"] == 4                           # só a do artigo com BOM 1


def test_decisao_guardada_so_vale_para_os_mesmos_artigos():
    lista = {"bom_zero": {"artigos": ["RP_02"], "importar": False}}
    assert lmi.decisao_bom_zero_guardada(lista, ["RP_02"]) is False
    assert lmi.decisao_bom_zero_guardada(lista, ["RP_02", "RP_03"]) is None
    assert lmi.decisao_bom_zero_guardada(None, ["RP_02"]) is None


def _janela(lista, so_ver=False, resposta=False):
    perguntas = []

    def perguntar(zeros, n):
        perguntas.append((dict(zeros), n))
        return resposta

    return SimpleNamespace(lista=lista, so_ver=so_ver, caminho="x.json", _bom_zero=None,
                           _perguntar_bom_zero=perguntar), perguntas


def test_janela_pergunta_uma_vez_e_tira_as_linhas(monkeypatch):
    from app.ui.dialogs.lista_material_integrada_dialog import ListaMaterialIntegradaDialog as D

    gravadas = []
    monkeypatch.setattr(lmi, "gravar_lista", lambda caminho, lista, **k: gravadas.append(caminho))
    linhas = [_peca("RP_01", "2"), _peca("RP_02", "0")]
    lista = {"linhas": []}
    janela, perguntas = _janela(lista)
    assert D._filtrar_bom_zero(janela, linhas, 3) == [linhas[0]]
    assert perguntas == [({"RP_02": 1}, 3)]
    assert lista["bom_zero"] == {"artigos": ["RP_02"], "importar": False} and gravadas
    # Na leitura seguinte, com os mesmos artigos, já não pergunta.
    assert D._filtrar_bom_zero(janela, linhas, 3) == [linhas[0]]
    assert len(perguntas) == 1


def test_janela_importar_com_qt_zero_e_so_ver_nao_pergunta(monkeypatch):
    from app.ui.dialogs.lista_material_integrada_dialog import ListaMaterialIntegradaDialog as D

    monkeypatch.setattr(lmi, "gravar_lista", lambda *a, **k: None)
    linhas = [_peca("RP_01", "2"), _peca("RP_02", "0")]
    janela, _ = _janela({"linhas": []}, resposta=True)
    assert D._filtrar_bom_zero(janela, linhas, 0) == linhas
    leitor, perguntas = _janela({"linhas": []}, so_ver=True, resposta=True)
    assert D._filtrar_bom_zero(leitor, linhas, 0) == [linhas[0]] and not perguntas
