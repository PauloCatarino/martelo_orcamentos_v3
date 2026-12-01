"""Custo da obra (Lista Material Integrada): o motor puro."""

from __future__ import annotations

import pytest

from app.services import lista_material_custo_service as c

# O plano 1958_01_01_26_JF_VIVA do Cut-Rite (recortado): o «Resumo painéis» dá
# 10 mm 9,61 m² (4 restos X00148161) e 19 mm 16,56 m² (FM01536 ×3 + FM00043 ×1 + 2 restos).
BRD = """VER,V12.00.5.1,2.00
BRD1,X8276/261117144045-0012,AGL_10MM,2440.0,596.6,10.0,1,0.754,0
BRD1,X00149516,AGL_10MM,2850.0,379.0,10.0,1,1.881,0
BRD1,X00148161,AGL_10MM,2440.0,984.8,10.0,12,2.514,0
BRD1,FM00042,AGL_10MM,2850.0,2100.0,10.0,146,5.330,9
BRD1,X00149854,AGL_19MM,1220.0,617.0,19.0,1,1.932,0
BRD1,X00149876,AGL_19MM,1888.8,471.0,19.0,1,2.211,0
BRD1,FM01536,AGL_19MM,2440.0,1220.0,19.0,26,5.980,9
BRD1,FM00043,AGL_19MM,2850.0,2100.0,19.0,152,6.590,9
"""
PTN = """VER,V12.00.5.1,2.15
MAT1,AGL_10MM,AGL 10,10.0,0,,4.2,5,5.72,0.06,4,9.6100,0.1
MAT1,AGL_19MM,AGL 19,19.0,0,,7.0,42,13.7,0.26,6,16.5600,0.31
PTN1,3,,3,1,2:44
PTN1,3,,1,1,1:51
PTN1,7,,3,1,5:54
PTN1,8,,1,1,21:25
PTN1,5,,1,1,2:21
PTN1,6,,1,1,2:20
"""


def test_consumo_do_plano_bate_com_o_resumo_paineis():
    consumo = c.consumo_do_plano(PTN, BRD, "1958_01_01_26_JF_VIVA")
    dez, dezanove = consumo["AGL_10MM"], consumo["AGL_19MM"]
    assert dez.m2 == pytest.approx(9.61)
    assert dez.n_restos == 4 and dez.n_placas == 0
    assert dez.m2_restos == pytest.approx(2.4400 * 0.9848 * 4, abs=0.01)
    assert dezanove.m2 == pytest.approx(16.56)
    assert dezanove.n_placas == 4 and dezanove.n_restos == 2
    assert dezanove.m2_placas + dezanove.m2_restos == pytest.approx(16.56, abs=0.02)


def test_planos_da_obra_acha_todos_os_planos_da_versao(tmp_path):
    for nome in ("1958_01_01_26_JF_VIVA", "1958_01_02_26_JF_VIVA", "1958_02_01_26_JF_VIVA",
                 "1958_01_01_26_JF_VIVA_X"):
        (tmp_path / f"{nome}.ptn").write_text(PTN, encoding="cp1252")
    (tmp_path / "1958_01_01_26_JF_VIVA.brd").write_text(BRD, encoding="cp1252")
    nomes = [p.stem for p in c.planos_da_obra(tmp_path, "1958_01_26_JF_VIVA")]
    assert nomes == ["1958_01_01_26_JF_VIVA", "1958_01_02_26_JF_VIVA"]
    consumo, avisos = c.consumo_cutrite(tmp_path, "1958_01_26_JF_VIVA")
    assert consumo["AGL_10MM"].m2 == pytest.approx(9.61 * 2)
    assert any("sem o .brd" in a for a in avisos)


def test_placas_usam_o_cutrite_e_sem_plano_o_desperdicio():
    consumo = c.consumo_do_plano(PTN, BRD)
    resumo = [{"material": "AGL_19MM", "m2": 10.0}, {"material": "MDF_19MM", "m2": 10.0}]
    linhas = c.linhas_placas(resumo, consumo, {"AGL_19MM": (8.0, c.ORIGEM_MP, "PLC1")})
    por = {l.descricao: l for l in linhas}
    assert por["AGL_19MM"].qt == pytest.approx(16.56)
    assert "4 placas" in por["AGL_19MM"].conta and "2 restos" in por["AGL_19MM"].conta
    assert por["MDF_19MM"].qt == pytest.approx(12.0)
    assert por["MDF_19MM"].sem_preco and por["MDF_19MM"].aviso
    assert por["AGL_10MM"].qt == pytest.approx(9.61)   # só no plano: entra na mesma


FAMILIAS = {
    "ORL0001": {"descricao": "ORLA ABS 2.0MM", "preco": 37.0},
    "ORL0002": {"descricao": "ORLA PVC 0.4 BRANCO/CINZA/LINHO", "preco": 6.5},
    "ORL0003": {"descricao": "ORLA PVC 1.0 BRANCO/CINZA/LINHO", "preco": 11.5},
    "ORL0004": {"descricao": "ORLA PVC 0.4MM DESENHO MADEIRAS", "preco": 17.0},
    "ORL0005": {"descricao": "ORLA PVC 1.0MM DESENHO MADEIRAS", "preco": 20.0},
    "ORL0006": {"descricao": "ORLA LIVRE", "preco": 0.0},
}


@pytest.mark.parametrize("orla, materiais, esperada", [
    ("PVC_1.0_BRANCO", ["AGL_MLM_BRANCO_19MM"], "ORL0003"),
    ("PVC_0.4_LINHO", ["AGL_MLM_LINHO_19MM"], "ORL0002"),
    ("PVC_1.0_H1714", ["AGL_MLM_NOGUEIRA_H1714_19MM"], "ORL0005"),
    ("ABS_2.0_PRETO", ["HPL"], "ORL0001"),
])
def test_orla_sem_ref_leva_o_preco_da_familia(orla, materiais, esperada):
    esp = 2.0 if "2.0" in orla else (0.4 if "0.4" in orla else 1.0)
    e = {"orla": orla, "fita": 22, "larg_x_esp": f"22 x {esp}", "materiais": materiais,
         "ml_final": 10, "chave": orla}
    preco, origem, _ref, aviso = c.preco_orla(e, {}, {}, {}, FAMILIAS)
    assert origem == c.ORIGEM_FAMILIA
    assert preco == pytest.approx(FAMILIAS[esperada]["preco"] * 22 / 1000)
    assert esperada in aviso


def test_orla_da_placa_e_ref_phc_mandam_sobre_a_familia():
    e = {"orla": "PVC_1.0_X", "fita": 22, "larg_x_esp": "22 x 1.0", "materiais": ["PLACA"],
         "ref": ""}
    preco, _o, _r, aviso = c.preco_orla(e, {}, {}, {"PLACA": {"orla_10": "ORL0005"}}, FAMILIAS)
    assert preco == pytest.approx(20 * 0.022) and "indicada para a placa" in aviso
    e["ref"] = "FF01233"
    preco, origem, _r, aviso = c.preco_orla(e, {"FF01233": {"preco": 0.18, "unidade": "ML"}}, {},
                                            {}, FAMILIAS)
    assert (preco, origem, aviso) == (0.18, c.ORIGEM_MP, "")
    preco, origem, *_ = c.preco_orla(e, {}, {"FF01233": {"Preco_Custo": 0.3, "Unidade": "M"}},
                                     {}, FAMILIAS)
    assert (preco, origem) == (0.3, c.ORIGEM_PHC)


LACAGENS = {
    "ACB0001": {"descricao": "LACAGEM BRANCO MATE (1 FACE)", "preco": 42.0},
    "ACB0002": {"descricao": "LACAGEM BRANCO MATE (2 FACES)", "preco": 61.0},
    "ACB0003": {"descricao": "LACAGEM RAL MATE (1 FACE)", "preco": 47.5},
    "ACB0004": {"descricao": "LACAGEM RAL MATE (2 FACE)", "preco": 66.5},
}


def test_lacagens_por_tipo_faces_e_cor():
    assert c.lacagem_mp("B-2 Face + Topos", "", LACAGENS) == "ACB0002"
    assert c.lacagem_mp("A-1 Face + Topos", "RAL 7016", LACAGENS) == "ACB0003"
    assert c.lacagem_mp("B-2 Face + Topos", "RAL 9010 branco", LACAGENS) == "ACB0002"
    pecas = [{"v": {"Comp.": "1000", "Larg.": "500", "Qt.": "2", "Tipo_Lacagem": "B-2 Face + Topos"}},
             {"v": {"Comp.": "1000", "Larg.": "1000", "Qt.": "1", "Tipo_Lacagem": ""}}]
    linhas = {l.chave: l for l in c.linhas_lacagens(pecas, "", LACAGENS)}
    assert linhas["lacagem:B-2 Face + Topos"].qt == pytest.approx(1.0)
    assert linhas["lacagem:B-2 Face + Topos"].preco == 61.0
    assert linhas["lacagem:-"].preco == 42.0 and linhas["lacagem:-"].a_confirmar


def test_ferragens_vao_para_a_categoria_do_tipo_e_imos_fica_a_confirmar():
    ferragens = [
        {"chave": "a", "tipo": "ferragem", "descricao": "Dobradiça", "qt": 10, "un": "UN"},
        {"chave": "b", "tipo": "spp", "descricao": "Calha", "qt": 4.5, "un": "ml"},
        {"chave": "c", "tipo": "comprado", "descricao": "Lava-louça", "qt": 1, "un": "UN"},
        {"chave": "d", "tipo": "ferragem", "descricao": "Removida", "qt": 1, "removida": True},
    ]
    precos = {"a": (2.0, "Matérias-Primas"), "b": (10.0, "iMos (provisório)"), "c": (0.0, "")}
    linhas = {l.chave: l for l in c.linhas_ferragens(ferragens, precos)}
    assert set(linhas) == {"ferr:a", "ferr:b", "ferr:c"}
    assert linhas["ferr:a"].cat == "ferragens" and linhas["ferr:a"].custo == 20
    assert linhas["ferr:b"].cat == "perfis" and linhas["ferr:b"].a_confirmar
    assert linhas["ferr:c"].cat == "comprados" and linhas["ferr:c"].sem_preco


def _tarifa(linha):
    return {"corte": (80.0, "CORTE"), "montagem": (40.0, "MONTAGEM")}.get(linha.get("sector"), (0.0, ""))


def test_producao_registadas_depois_estimadas_depois_a_mao():
    tempos = {"sectors": [
        {"sector": "corte", "hours": "6.5", "estimated": "7", "state": "Concluído"},
        {"sector": "montagem", "hours": "0", "estimated": "22", "state": "Em curso"},
        {"sector": "embalagem", "hours": "0", "estimated": None, "state": "Em curso"},
        {"sector": "expedicao", "hours": "0", "estimated": None, "state": "Não aplicável"},
    ], "lines": [{"sector": "corte", "machine": "HKL 300", "quantity": "6.5"}]}
    linhas = {l.chave: l for l in c.linhas_producao(tempos, _tarifa)}
    assert linhas["prod:corte|HKL 300"].qt == 6.5 and linhas["prod:corte|HKL 300"].preco == 80
    assert linhas["prod:montagem|"].qt == 22 and linhas["prod:montagem|"].origem == c.ORIGEM_ESTIMADO
    assert linhas["prod:embalagem|"].qt == 0
    assert "prod:expedicao|" not in linhas


def test_preparacao_prefere_o_tempo_medido():
    tempos = {"sectors": [{"sector": "desenho", "hours": "14.5"},
                          {"sector": "plano_corte", "hours": "0.5"}]}
    linhas = {l.chave: l for l in c.linhas_preparacao(tempos, 12 * 3600, 0, 35.0, "DESENHO")}
    assert linhas["prep:desenho"].qt == 12 and linhas["prep:desenho"].origem == c.ORIGEM_MEDIDO
    assert "14 h 30 min" in linhas["prep:desenho"].conta
    assert linhas["prep:cutrite"].qt == 0.5 and linhas["prep:lista"].qt == 0
    assert linhas["prep:desenho"].custo == 12 * 35


def test_edicoes_fixar_e_atualizar_precos():
    custo: dict = {}

    def calculadas(preco=8.0):
        return [c.LinhaCusto("placa:A", "placas", "A", 10, "m²", preco, c.ORIGEM_MP)]

    assert c.fixar_precos(custo, calculadas()) == 1
    linhas = c.aplicar(calculadas(9.0), custo)
    assert linhas[0].preco == 8.0 and linhas[0].fixado          # o fixado manda
    dif = c.diferencas_de_preco(calculadas(9.0), custo)
    assert [(d.fixado, d.hoje) for d in dif] == [(8.0, 9.0)]
    c.aplicar_precos_de_hoje(custo, dif)
    assert c.aplicar(calculadas(9.0), custo)[0].preco == 9.0
    linha = c.aplicar(calculadas(9.0), custo)[0]
    c.editar(custo, linha, "preco", 7.5)
    c.editar(custo, linha, "qt", 12)
    linha = c.aplicar(calculadas(9.0), custo)[0]
    assert (linha.preco, linha.qt, linha.origem) == (7.5, 12, c.ORIGEM_MAO)
    assert linha.editadas["qt"] == 10 and linha.custo == 90
    c.editar(custo, linha, "qt", 10)                              # voltar ao calculado limpa
    assert "qt" not in custo["edicoes"]["placa:A"]
    c.repor(custo, "placa:A")
    assert "placa:A" not in custo["edicoes"]


def test_resumo_margens_coeficiente_e_painel():
    custo = {"margens": {"ferragens": 20}, "coeficiente": 5}
    extra = c.nova_extra(custo, "paulo", "Transporte")
    extra.update(preco=120, qt=1)
    linhas = [c.LinhaCusto("placa:A", "placas", "A", 10, "m²", 10, c.ORIGEM_MP),
              c.LinhaCusto("ferr:a", "ferragens", "Dob", 10, "UN", 5, c.ORIGEM_IMOS),
              c.LinhaCusto("ferr:b", "ferragens", "Sem", 1, "UN", 0, c.ORIGEM_SEM),
              c.LinhaCusto("prod:x", "producao", "Corte", 2, "h", 80, c.ORIGEM_STREAMLIT)]
    linhas += c.linhas_extras(custo)
    r = c.resumir(linhas, custo)
    assert r.custo == pytest.approx(100 + 50 + 160 + 120)
    assert r.por_cat["ferragens"]["com_margem"] == pytest.approx(60)
    assert r.com_margens == pytest.approx(100 + 60 + 160 * 1.12 + 120 * 1.10)
    assert r.sugerido == pytest.approx(r.com_margens * 1.05)
    assert (r.sem_preco, r.a_confirmar, r.horas) == (1, 1, 2)
    assert r.materiais == pytest.approx(150)
    assert c.peso_por_origem(linhas)[c.ORIGEM_MAO] == 120
    assert c.mais_caras(linhas, 2)[0].chave == "prod:x"
    assert c.margem_real(1000, 750) == pytest.approx(25)
    assert c.margem_real(0, 10) is None
    assert c.eur(2484.551) == "2.484,55 €"


def test_numeros_escritos_nas_celulas():
    from app.ui.widgets.lista_material_custo import ler_numero

    assert ler_numero("12,5") == 12.5
    assert ler_numero("20+20") == 40
    assert ler_numero("(400-20)/4") == 95
    assert ler_numero("1.234,50 €") == 1234.5
    assert ler_numero("abc") is None and ler_numero("") is None


def test_pdf_a3_e_excel_do_custo(tmp_path):
    from openpyxl import load_workbook

    from app.services import lista_material_custo_export as exp

    lista = {"obra": "1885_02_26_JF_VIVA", "cabecalho": {"cliente": "JF_VIVA"}}
    custo = {"margens": {"placas": 5}}
    linhas = [c.LinhaCusto("placa:A", "placas", "AGL & CO", 10, "m²", 10, c.ORIGEM_MP),
              c.LinhaCusto("ferr:a", "ferragens", "Dob", 4, "UN", 0, c.ORIGEM_SEM),
              c.LinhaCusto("prod:x", "producao", "Corte — HKL", 2, "h", 80, c.ORIGEM_STREAMLIT,
                           estimadas=3)]
    resumo = c.resumir(linhas, custo)
    orc = {"numero": "261023", "versao": "01", "preco": 1000.0, "partilhado_com": ["26.1885_01"]}
    pdf = exp.pdf_custo(tmp_path / "Custo.pdf", lista, linhas, resumo, orc)
    assert pdf.read_bytes()[:4] == b"%PDF"
    xlsx = exp.excel_custo(tmp_path / "Custo.xlsx", lista, linhas, custo, orc)
    livro = load_workbook(xlsx)
    assert livro["Linhas"]["K2"].value == "=B2*F2*H2"
    assert livro["Resumo"]["C5"].value == pytest.approx(0.05)
    exp.excel_custo(tmp_path / "Custo.xlsx", lista, linhas, custo, orc)   # o anterior vai para _ARQUIVO
    assert list((tmp_path / "_ARQUIVO").glob("Custo_*.xlsx"))


def test_precos_com_euro_na_lista_integrada():
    from app.services import lista_material_integrada_service as lmi

    assert lmi.ler_numero("8,62 €") == 8.62
    assert lmi.ler_numero("0,143") == 0.143            # sem arredondar a 1 casa
    assert lmi.ler_numero("abc €") is None
    assert lmi.texto_euros(8.62) == "8,62 €"
    assert lmi.texto_euros(0.012) == "0,012 €"
    assert lmi.texto_euros(2484.5, 2) == "2.484,50 €"
    assert lmi.texto_euros("") == ""
    lista = {"ferragens_extra": [{"chave": "extra:1", "preco": ""}]}
    lmi.mudar_ferragem(lista, "extra:1", "preco", "9,5 €")   # antes ficava a 0
    assert lista["ferragens_extra"][0]["preco"] == 9.5
    lmi.mudar_ferragem(lista, "extra:1", "preco", "")
    assert lista["ferragens_extra"][0]["preco"] == ""
