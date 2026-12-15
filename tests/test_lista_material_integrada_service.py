"""Lista Material Integrada (ensaio, 28-11-2026): fusão, avisos, colagens, ficheiro, PDF."""

from __future__ import annotations

import copy
import json
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from app.services import lista_corte_imos_base_service as base  # noqa: E402
from app.services import lista_material_integrada_service as lmi  # noqa: E402


def _linha(desc, *, comp="600", larg="300", esp="19", qt="1", mat="AGL_MLM_LINHO_19MM",
           orla="PVC_1.0_LINHO", ncnos=("10001",), notas="", artigo="RP_01", colar=""):
    v = {c: "" for c in lmi.COLUNAS}
    v.update({
        "Descricao": desc, "Material": mat, "Comp.": comp, "Larg.": larg, "Esp": esp,
        "Qt.": qt, "Veio": "0", "Orla ESQ": orla, "Notas": notas, "Artigo": artigo,
        "RP": "RP_01", "ISPEC": "0", "NCNO": ", ".join(ncnos), "Colar": colar,
    })
    return {"chave": lmi.chave_da_linha(list(ncnos), v), "v": v}


def _imos():
    return [
        _linha("Lateral", ncnos=("10001", "10002"), qt="2"),
        _linha("Teto", comp="900", ncnos=("10003",)),
        _linha("Fundo", comp="900", larg="580", ncnos=("10004",)),
        _linha("Prateleira", comp="860", ncnos=("10005",)),
    ]


# ---- números e fórmulas -----------------------------------------------------

@pytest.mark.parametrize("texto, esperado", [
    ("20+20", "40"), ("(1000-20)/2", "490"), ("=400/3", "133.3"), ("600", "600"),
    ("12,5", "12.5"), ("abc", "abc"), ("2/0", "2/0"), ("__import__('os')", "__import__('os')"),
])
def test_avaliar_so_contas_simples(texto, esperado):
    assert lmi.avaliar(texto) == esperado


# ---- fusão a 3 ---------------------------------------------------------------

def test_mesma_leitura_nao_muda_nada():
    lista = lmi.nova_lista("OBRA", _imos())
    assert [l["id"] for l in lista["linhas"]] == [1, 2, 3, 4]
    resultado = lmi.fundir(lista, _imos())
    assert resultado.sem_mudancas


def test_reimportar_mantem_edicoes_e_mostra_conflitos():
    lista = lmi.nova_lista("OBRA", _imos())
    lista["linhas"][0]["v"]["Notas"] = "NAO ESQUECER"      # eu mudo, o iMos também
    lista["linhas"][1]["v"]["Larg."] = "490"               # só eu mudo
    lista["linhas"][2]["v"]["Colar"] = "3+4_O4L"           # coluna só da lista
    novo = _imos()
    novo[0]["v"]["Notas"] = "NOTA DO IMOS"
    novo[2]["v"]["Comp."] = "910"                          # só o iMos muda
    novo.pop(3)                                            # a prateleira sai
    novo.append(_linha("Divisória", ncnos=("10099",)))     # peça nova
    r = lmi.fundir(lista, novo)
    assert r.atualizadas == [(3, "Comp.", "900", "910")]
    assert r.novas == [5]
    assert r.saidas == [4]
    assert [(c.id_linha, c.coluna, c.meu, c.imos) for c in r.conflitos] == [
        (1, "Notas", "NAO ESQUECER", "NOTA DO IMOS")
    ]
    assert r.mantidas == 1
    # a lista original não foi mexida
    assert lista["linhas"][2]["v"]["Comp."] == "900"
    nova = lmi.aplicar_escolhas(r, {})
    por_id = {l["id"]: l for l in nova["linhas"]}
    assert por_id[1]["v"]["Notas"] == "NAO ESQUECER"
    assert por_id[2]["v"]["Larg."] == "490"
    assert por_id[3]["v"]["Comp."] == "910" and por_id[3]["v"]["Colar"] == "3+4_O4L"
    assert por_id[4]["estado"] == lmi.ESTADO_SAIU
    assert por_id[5]["estado"] == lmi.ESTADO_NOVA and por_id[5]["v"]["ID"] == "5"
    # a base passou a ser o iMos novo: a nota continua a contar como editada
    assert lmi.linhas_editadas(por_id[1]) == ["Notas"]
    assert "Atualizada do iMos" in nova["historico"][-1]["o_que"]


def test_escolher_o_do_imos_no_conflito():
    lista = lmi.nova_lista("OBRA", _imos())
    lista["linhas"][0]["v"]["Notas"] = "MINHA"
    novo = _imos()
    novo[0]["v"]["Notas"] = "IMOS"
    r = lmi.fundir(lista, novo)
    nova = lmi.aplicar_escolhas(r, {(1, "Notas"): "imos"})
    assert nova["linhas"][0]["v"]["Notas"] == "IMOS"
    assert lmi.linhas_editadas(nova["linhas"][0]) == []


def test_linha_editada_que_saiu_do_imos_e_conflito():
    lista = lmi.nova_lista("OBRA", _imos())
    lista["linhas"][3]["v"]["Notas"] = "editada"
    novo = _imos()[:3]
    r = lmi.fundir(lista, novo)
    assert [(c.id_linha, c.coluna) for c in r.conflitos] == [(4, "")]
    nova = lmi.aplicar_escolhas(r, {(4, ""): "imos"})
    # 01-12-2026: sai mesmo da lista; como saiu do iMos, não fica no registo (pode voltar)
    assert [l["id"] for l in nova["linhas"]] == [1, 2, 3]
    assert nova.get("eliminadas", []) == []


# ---- eliminar linhas a sério e histórico (o Paulo, 01-12-2026) ----------------

def test_eliminar_tira_a_linha_e_nao_volta_do_imos():
    lista = lmi.nova_lista("OBRA", _imos())
    lista["cores"] = {"2|Notas": "#FFF2CC", "3|Notas": "#FFF2CC"}
    assert lmi.eliminar_linhas(lista, [2]) == 1
    lmi.renumerar_ids(lista)
    assert [(l["id"], l["v"]["Descricao"]) for l in lista["linhas"]] == [
        (1, "Lateral"), (2, "Fundo"), (3, "Prateleira")]
    assert lista["cores"] == {"2|Notas": "#FFF2CC"}       # a cor do Fundo seguiu-o
    assert "eliminada" in lista["historico"][-1]["o_que"]
    r = lmi.fundir(lista, _imos())
    assert r.novas == [] and r.ignoradas == 1 and r.sem_mudancas
    # a linha nova seguinte tem o ID logo a seguir (sem buracos)
    assert lmi.nova_linha(lista)["id"] == 4


def test_eliminar_depois_do_cutrite_nao_repete_ids():
    lista = lmi.nova_lista("OBRA", _imos())
    lmi.bloquear_ids(lista)
    lmi.eliminar_linhas(lista, [4])
    assert lmi.renumerar_ids(lista) == {}
    assert lmi.nova_linha(lista)["id"] == 5


def test_listas_antigas_com_linhas_riscadas_passam_a_eliminadas():
    lista = lmi.nova_lista("OBRA", _imos())
    lista["versao"] = 2
    lista["linhas"][3]["apagada"] = True
    lista = lmi.migrar(json.loads(json.dumps(lista)))
    assert lista["versao"] == lmi.VERSAO_FICHEIRO
    assert [l["id"] for l in lista["linhas"]] == [1, 2, 3]
    assert lmi.fundir(lista, _imos()).novas == []


def test_historico_regista_quem_alterou():
    lista = lmi.nova_lista("OBRA", _imos())
    assert lista["historico"][0]["o_que"].startswith("Lista criada")
    antes = json.loads(json.dumps(lista))
    assert lmi.registar_alteracoes(lista, antes) == ""      # nada mudou: nada se escreve
    lista["linhas"][0]["v"]["Notas"] = "x"
    lmi.eliminar_linhas(lista, [4], registar=False)
    lista.setdefault("ferragens_extra", []).append({"descricao": "Transformador"})
    texto = lmi.registar_alteracoes(lista, antes)
    assert texto == "1 célula(s) nas Peças, 1 linha(s) eliminada(s), ferragens"
    assert lista["historico"][-1]["o_que"] == f"Alterações gravadas: {texto}"
    quem = lmi.autores(lista)
    assert quem["criada_por"] == lista["historico"][0]["quem"] and quem["todos"]


def test_pecas_reagrupadas_ligam_pelo_ncno():
    lista = lmi.nova_lista("OBRA", _imos())
    lista["linhas"][0]["v"]["Notas"] = "minha"
    novo = _imos()
    # o iMos separou a lateral em duas linhas: a 1.ª fica com o 10001
    novo[0] = _linha("Lateral", ncnos=("10001",))
    r = lmi.fundir(lista, novo)
    assert 1 not in r.saidas
    assert r.lista["linhas"][0]["chave"] == "ncno:10001"
    assert r.lista["linhas"][0]["v"]["Notas"] == "minha"


def test_linhas_apagadas_e_manuais_nao_voltam_nem_saem():
    lista = lmi.nova_lista("OBRA", _imos())
    lista["linhas"][3]["apagada"] = True
    lista["linhas"].append({"id": 9, "chave": "manual:9", "v": dict(lista["linhas"][0]["v"]),
                            "base": {}, "estado": lmi.ESTADO_MANUAL, "apagada": False,
                            "do_imos": []})
    r = lmi.fundir(lista, _imos()[:3])
    assert r.saidas == [] and r.conflitos == []


def test_linhas_do_imos_levam_o_ncno():
    linha = base.LinhaCorte(colunas={c: "" for c in base.COLUNAS_CSV}, qt=2)
    linha.colunas.update({"Descricao": "Lateral", "Comp.": "600.0", "Larg.": "300.0"})
    linha.ncnos = ["10002", "10001"]
    [li] = lmi.linhas_do_imos([linha])
    assert li["chave"] == "ncno:10001,10002"
    assert li["v"]["Comp."] == "600" and li["v"]["Qt."] == "2"
    assert li["v"]["NCNO"] == "10002, 10001"


def test_montar_lista_guarda_os_ncno():
    dados = base.DadosObraImos(
        nome="T", cabecalho={"ARTICLENO": "1", "CLIENT": "C"}, grupos=[], artigos=[],
        pecas=[
            {"ID": i, "CNT": 1, "NAME1": "Lateral", "MATID": "AGL", "MATNAME": "AGL",
             "MATGRID": 0, "CLENG": 600, "CWIDTH": 300, "CTHK": 19, "INFO1": "",
             "PARTPOSSTR": "RP_01.1", "ISPEC": 0, "MPE_TYPE": 0, "PARENT_ID": 0,
             "NCNO": str(10000 + i)}
            for i in (1, 2)
        ],
        orlas=[], programas=[],
    )
    [linha] = base.montar_lista(dados)
    assert linha.qt == 2 and linha.ncnos == ["10001", "10002"] and linha.ids_peca == [1, 2]


# ---- orlas ---------------------------------------------------------------------

@pytest.mark.parametrize("material, orla, esperado", [
    ("AGL_MLM_LINHO_CANCUN_19MM", "PVC_1.0_LINHO", True),
    ("AGL_MLM_NOGUEIRA_H1714/ST19_19MM", "PVC_1.0_H1714", True),
    ("AGL_MLM_NOGUEIRA_H1714/ST19_19MM", "PVC_0.4_BRANCO", False),
    ("MDF_MR_MLM_BRANCO_B3002/MA_19MM", "PVC_0.4_LINHO", False),
    ("AGL_MLM_B3768_19MM", "PVC_1.0_BRANCO", True),
    ("AGL_MLM_B3768_19MM", "PVC_1.0_CARVALHO", False),
    ("AGL_MR_MLM_CINZA_CLARO_L166/SC_16MM", "PVC_0.4_CINZA", True),
    ("MDF_MR_MLM_BRANCO_B3002/MA_19MM", "PVC_1.0_LACAR", None),
    ("Tampo PostForming_30mm", "PVC_1.0_BRANCO", None),
])
def test_cor_da_orla_vs_material(material, orla, esperado):
    assert lmi.orla_combina(material, orla) is esperado


def test_codigos_de_cor_aprendidos_na_lista():
    # X999 não está nos catálogos: aprende-se pelo nome de outro material da lista.
    lista = lmi.nova_lista("OBRA", [
        _linha("Lateral", mat="AGL_MR_MLM_CINZA_CLARO_X999/SC_16MM", orla="PVC_0.4_CINZA"),
        _linha("Tampo", mat="AGL_HPL_X999_MA_19MM", orla="PVC_0.4_BRANCO", ncnos=("2",)),
        _linha("Frente", mat="AGL_HPL_X999_MA_19MM", orla="CNC_FRESAR", ncnos=("3",)),
    ])
    assert lmi.orla_combina("AGL_HPL_X999_MA_19MM", "PVC_0.4_BRANCO") is None
    [aviso] = lmi.avisos_orlas(lista)
    assert aviso["id"] == 2 and aviso["cor_material"] == ["CINZA"]


def test_codigos_dos_catalogos_dao_a_cor():
    # L166 = Light Grey (Innovus), H1714 = Nogal Lincoln (EGGER), B3002 = Special White.
    assert lmi.orla_combina("AGL_HPL_L166_MA_19MM", "PVC_0.4_CINZA") is True
    assert lmi.familias_cor("AGL_MLM_H1714/ST19_19MM") == {"NOGUEIRA"}
    assert lmi.orla_combina("AGL_MLM_H1714/ST19_19MM", "PVC_1.0_CARVALHO") is False
    assert lmi.orla_combina("AGL_MLM_NOGUEIRA_H1714/ST19_19MM", "PVC_1.0_COR") is True


def test_aprovado_no_streamlit_de_outra_cor_avisa_na_mesma():
    lista = lmi.nova_lista("OBRA", [_linha("Lateral", mat="MDF_MR_MLM_BRANCO_B3002/MA_19MM",
                                           orla="PVC_0.4_CARVALHO")])
    [aviso] = lmi.avisos_orlas(lista)
    assert aviso["coluna"] == "Orla ESQ" and aviso["editada"] is False
    aprovado = {("MDF_MR_MLM_BRANCO_B3002/MA_19MM", "PVC_0.4_CARVALHO")}
    assert len(lmi.avisos_orlas(lista, aprovado)) == 1
    lista["orlas_aceites"].append(["MDF_MR_MLM_BRANCO_B3002/MA_19MM", "PVC_0.4_CARVALHO"])
    assert lmi.avisos_orlas(lista) == []


def test_sugestoes_de_orla_so_da_mesma_cor():
    candidatas = ["PVC_0.4", "PVC_0.4_BRANCO", "PVC_0.4_CARVALHO", "PVC_0.4_LACAR",
                  "PVC_0.4_REFUGO", "PVC_1.0_BRANCO", "PVC_1.0_TERMOLAMINADO",
                  "SUTAR 1 COMP 45º", "PVC_1.0_B3002"]
    assert lmi.orlas_sugeridas("MDF_MR_MLM_BRANCO_B3002/MA_19MM", candidatas) == [
        "PVC_0.4_BRANCO", "PVC_1.0_B3002", "PVC_1.0_BRANCO",
    ]


# ---- colunas como no Excel, Veio, ordem das peças --------------------------------

def test_colunas_pela_ordem_do_excel_com_id_primeiro():
    assert lmi.COLUNAS[:8] == ("ID", "Descricao", "Material", "Comp.", "Larg.", "Qt.",
                               "Veio", "Orla")
    assert lmi.COLUNAS.index("Esp") > lmi.COLUNAS.index("Notas")
    assert lmi.COLUNAS.index("Colar") == lmi.COLUNAS.index("CNC_2") + 1


@pytest.mark.parametrize("veio, desc, mat, esperado", [
    ("1", "Lateral", "AGL", "S"), ("0", "Lateral", "AGL", "N"), ("", "Lateral", "AGL", "N"),
    ("1", "Gaveteiro Traseira Gaveta", "AGL", "N"), ("1", "Enchimento", "AGL", "N"),
    ("1", "Rodape Frente", "AGL_MLM_CARVALHO_SERRADO_M6054/NTL_19MM", "N"),
    ("1", "Rodape Frente", "AGL_MLM_LINHO_19MM", "S"), ("S", "Porta", "AGL", "S"),
])
def test_veio_em_s_n_como_a_macro(veio, desc, mat, esperado):
    assert lmi.veio_sn(veio, desc, mat) == esperado


def test_colunas_calculadas():
    lista = lmi.nova_lista("OBRA", _imos(), cabecalho={
        "cliente": "JF_VIVA", "ref_cliente": "2511034", "processo": "1885_02_01_26"})
    linha = lista["linhas"][0]
    linha["v"]["Esp"] = "19.2"
    assert lmi.valor(lista, linha, "Esp.Mat") == "19"
    assert lmi.valor(lista, linha, "Esp.Final") == "19"
    assert lmi.valor(lista, linha, "Grafico Orlas") == "111:111:000:000"
    assert lmi.valor(lista, linha, "Processo") == "1885_02_01_26"
    assert lmi.processo_cutrite("1885", "2", "1", "2026") == "1885_02_01_26"


def test_ordenar_como_a_lista_do_excel():
    linhas = [
        _linha("Prateleira Amovivel", comp="500", ncnos=("1",)),
        _linha("Peça Esquisita", ncnos=("2",)),
        _linha("Costa", comp="2000", larg="900", ncnos=("3",)),
        _linha("Painel_canto", ncnos=("4",)),
        _linha("Costa", comp="2400", larg="500", ncnos=("5",)),
        _linha("prateleira amovivel", comp="800", ncnos=("6",)),
    ]
    lista = lmi.nova_lista("OBRA", linhas, ordem=lmi.ORDEM_PADRAO)
    assert [(l["id"], l["v"]["NCNO"]) for l in lista["linhas"]] == [
        (1, "5"), (2, "3"), (3, "4"), (4, "6"), (5, "1"), (6, "2"),
    ]


def test_renumerar_so_sem_colagens_e_arrumar_novas():
    lista = lmi.nova_lista("OBRA", _imos())            # Lateral, Teto, Fundo, Prateleira
    ordem = ["Fundo", "Teto", "Lateral"]
    assert lmi.ordenar_lista(lista, ordem, renumerar=True) is True
    assert [l["v"]["Descricao"] for l in lista["linhas"]] == ["Fundo", "Teto", "Lateral",
                                                              "Prateleira"]
    assert [l["id"] for l in lista["linhas"]] == [1, 2, 3, 4]
    # 30-11: com códigos Colar também renumera, e o código segue as peças.
    lista["linhas"][0]["v"]["Colar"] = lista["linhas"][1]["v"]["Colar"] = "1+2_O4L"
    assert lmi.ordenar_lista(lista, list(reversed(ordem)), renumerar=True) is True
    por_desc = {l["v"]["Descricao"]: l for l in lista["linhas"]}
    assert [l["v"]["Descricao"] for l in lista["linhas"]][:3] == ["Lateral", "Teto", "Fundo"]
    assert por_desc["Fundo"]["v"]["Colar"] == "3+2_O4L" == por_desc["Teto"]["v"]["Colar"]
    # uma peça nova do iMos entra no sítio dela, não no fim
    novo = [_linha(l["v"]["Descricao"], comp=l["v"]["Comp."], larg=l["v"]["Larg."],
                   ncnos=tuple(l["v"]["NCNO"].split(", "))) for l in lista["linhas"]]
    novo.append(_linha("Teto", comp="400", ncnos=("777",)))
    r = lmi.fundir(lista, novo)
    lmi.arrumar_novas(r.lista, ["Lateral", "Teto", "Fundo"])
    descricoes = [l["v"]["Descricao"] for l in r.lista["linhas"]]
    assert descricoes.index("Teto") < descricoes.index("Fundo")
    assert r.lista["linhas"][descricoes.index("Fundo") - 1]["v"]["NCNO"] == "777"


def test_migrar_veio_da_versao_1():
    lista = lmi.nova_lista("OBRA", _imos())
    lista["versao"] = 1
    lista["linhas"][0]["v"]["Veio"] = "1"            # editado na lista
    for linha in lista["linhas"][1:]:
        linha["v"]["Veio"] = linha["base"]["Veio"] = "0"
    lista["linhas"][0]["base"]["Veio"] = "0"
    lmi.migrar(lista)
    assert lista["versao"] == lmi.VERSAO_FICHEIRO
    assert lista["linhas"][0]["v"]["Veio"] == "S" and lista["linhas"][0]["base"]["Veio"] == "N"
    assert all(l["v"]["Veio"] == "N" == l["base"]["Veio"] for l in lista["linhas"][1:])


def test_resumos_de_orlas_placas_e_artigos():
    lista = lmi.nova_lista("OBRA", [
        _linha("Lateral", comp="2000", larg="500", qt="2", ncnos=("1", "2")),
        _linha("Teto", comp="1000", larg="500", artigo="RP_10", ncnos=("3",)),
        _linha("Porta", comp="2000", larg="400", artigo="RP_2", orla="PVC_1.0_LACAR",
               ncnos=("4",)),
    ])
    [lacar, linho] = sorted(lmi.resumo_orlas(lista, margem=0.1), key=lambda g: g["orla"])
    assert linho["orla"] == "PVC_1.0_LINHO" and linho["lados"] == 3
    assert linho["ml"] == pytest.approx(5.0) and linho["ml_margem"] == pytest.approx(5.5)
    [placa] = lmi.resumo_placas(lista)
    assert placa["m2"] == pytest.approx(2.0 + 0.5 + 0.8) and placa["pecas"] == 4
    assert [a for a, _ in lmi.por_artigo(lista)] == ["RP_01", "RP_2", "RP_10"]
    assert [l["v"]["Descricao"] for l in lmi.candidatas_lacagem(lista)] == ["Porta"]


# ---- CAM -----------------------------------------------------------------------

def test_avisos_cam_com_contorno():
    linha = base.LinhaCorte(colunas={c: "" for c in base.COLUNAS_CSV}, qt=1)
    linha.colunas.update({"Descricao": "Tampo", "Comp.": "800", "Larg.": "600",
                          "Esp": "19", "ISPEC": "3"})
    linha.ncnos, linha.ids_peca = ["10446"], [7]
    forma = base.FormaPeca(
        arestas=(base.ArestaContorno(1, 800, True, "", ""),
                 base.ArestaContorno(2, 700, False, "", "")),
        percurso=((0, 0, 0, 0), (800, 0, 0, 1), (0, 600, 0.4, 2)),
    )
    [aviso] = lmi.avisos_cam([linha], {7: forma})
    assert aviso["falhas"] == ["sem programa CAM"]
    assert aviso["ncnos"] == ["10446"] and aviso["arestas_mal"] == [2]
    assert len(aviso["percurso"]) == 3
    linha.colunas["CNC_1"] = "1234"
    assert lmi.avisos_cam([linha], {7: forma}) == []


def test_indice_imagens_por_ncno(tmp_path):
    pasta = tmp_path / "OBRA" / "PXM"
    for maquina in ("Dummy_ABD", "LE_CNC"):
        destino = pasta / maquina / "PxmReport" / maquina
        destino.mkdir(parents=True)
        (destino / "10446_01_16690.png").write_bytes(b"x")
    indice = lmi.indice_imagens_pecas(tmp_path, "OBRA")
    assert list(indice) == ["10446"]
    assert "LE_CNC" in str(indice["10446"][0])  # a Dummy fica para o fim


# ---- colagens ------------------------------------------------------------------

def _lista_colagem(codigo="1+2_OC2", comp2="2000", larg2="80", qt2="2"):
    lista = lmi.nova_lista("OBRA", [
        _linha("Tampo", comp="2000", larg="600", qt="2", ncnos=("1",), colar=codigo),
        _linha("Reforço", comp=comp2, larg=larg2, qt=qt2, ncnos=("2",), colar=codigo),
    ])
    return lista


def test_conjunto_base_e_peca_estreita_encostada():
    [c] = lmi.conjuntos_colagem(_lista_colagem())
    assert c.base.id_linha == 1 and c.n_conjuntos == 2 and not c.avisos
    estreita = c.pecas[1]
    assert (estreita.encosto, estreita.x, estreita.y, estreita.w, estreita.h) == (
        "C1", 0.0, 0.0, 2000.0, 80.0)
    estreita.encosto, estreita.desvio = "C2", 0
    lmi.posicionar(c.base, estreita)
    assert estreita.y == 520.0
    lista = _lista_colagem()
    lmi.guardar_posicao(lista, c)
    [c2] = lmi.conjuntos_colagem(lista)
    assert c2.pecas[1].encosto == "C2" and c2.pecas[1].y == 520.0


def test_peca_estreita_na_largura_e_avisos():
    [c] = lmi.conjuntos_colagem(_lista_colagem(comp2="600", larg2="100"))
    estreita = c.pecas[1]
    assert estreita.encosto == "L1" and estreita.rodar is True
    assert (estreita.w, estreita.h) == (100.0, 600.0)
    [c] = lmi.conjuntos_colagem(_lista_colagem(comp2="2500", qt2="3"))
    assert any("sai fora" in a for a in c.avisos)
    assert any("conjuntos inteiros" in a for a in c.avisos)


def test_pecas_iguais():
    [c] = lmi.conjuntos_colagem(_lista_colagem(codigo="1+2_O4L", comp2="2000", larg2="600"))
    assert c.iguais


# ---- ficheiro e trinco ---------------------------------------------------------

def test_gravar_guarda_copia_e_trinco(tmp_path, monkeypatch):
    caminho = lmi.ficheiro_da_lista(tmp_path, "OBRA")
    lista = lmi.nova_lista("OBRA", _imos())
    lmi.gravar_lista(caminho, lista)
    lmi.gravar_lista(caminho, lista, copia_anterior=True)
    assert lmi.ler_lista(caminho)["linhas"][0]["v"]["Descricao"] == "Lateral"
    assert len(list((caminho.parent / "_ARQUIVO").glob("*.json"))) == 1
    lmi.trancar(caminho)
    assert lmi.quem_esta_a_editar(caminho) is None          # sou eu
    monkeypatch.setattr(lmi, "utilizador_atual", lambda: "OUTRO")
    assert lmi.quem_esta_a_editar(caminho)["quem"] != "OUTRO"
    lmi.destrancar(caminho)
    assert lmi.quem_esta_a_editar(caminho) is None
    assert json.loads(caminho.with_suffix(".trinco").read_text())["livre"] is True


# ---- PDF -----------------------------------------------------------------------

def test_pdf_das_colagens(tmp_path):
    from PySide6.QtWidgets import QApplication

    QApplication.instance() or QApplication([])
    from app.ui.widgets.colagem_desenho import exportar_pdf_colagens, instrucao

    lista = _lista_colagem()
    for i in range(3, 9):  # mais conjuntos, para passar de folha
        extra = copy.deepcopy(lista["linhas"][0])
        extra["id"] = i
        extra["v"]["ID"] = str(i)
        extra["v"]["Colar"] = f"{i}+{i}"
        lista["linhas"].append(extra)
    conjuntos = lmi.conjuntos_colagem(lista)
    assert "encostada ao comprimento C1" in instrucao(conjuntos[0], conjuntos[0].pecas[1])
    pdf = exportar_pdf_colagens(tmp_path / "COLAGENS.pdf", "OBRA", conjuntos)
    assert pdf.read_bytes().startswith(b"%PDF") and pdf.stat().st_size > 2000


# ---- 4.ª ronda: ordem com material, revisor, materiais, preferências -------------------

def test_ordem_descricao_material_comp():
    linhas = [
        _linha("Costa", comp="2000", mat="MDF_B", ncnos=("1",)),
        _linha("Costa", comp="2400", mat="AGL_L", ncnos=("2",)),
        _linha("Costa", comp="2500", mat="MDF_B", ncnos=("3",)),
        _linha("Costa", comp="1000", mat="AGL_L", ncnos=("4",)),
    ]
    lista = lmi.nova_lista("OBRA", linhas, ordem=lmi.ORDEM_PADRAO)
    assert [l["v"]["NCNO"] for l in lista["linhas"]] == ["2", "4", "3", "1"]


def test_revisor_regras_principais():
    lista = lmi.nova_lista("OBRA", [
        _linha("Lateral", esp="25.2", mat="MDF_BRANCO_B3822/MA_16MM", orla="PVC_1.0_BRANCO",
               notas="Rasgo__mm", ncnos=("1",)),
        _linha("Teto", qt="0", ncnos=("2",)),
        _linha("Porta", mat="", orla="PVC_1.0_LACAR", ncnos=("3",)),
    ])
    avisos = lmi.rever(lista, materiais={"AGL_MLM_LINHO_19MM": {"placa": (500, 400)}})
    regras = {(a.regra, a.id_linha) for a in avisos}
    assert ("espessura", 1) in regras and ("notas", 1) in regras
    assert ("medidas", 2) in regras and ("material", 3) in regras and ("lacagem", 3) in regras
    assert ("placa", 2) in regras                      # 600 x 300 não cabe em 500 x 400, nem rodada
    assert avisos[0].gravidade == lmi.ERRO
    assert lmi.rever(lista, desligadas=list(lmi.REGRAS)) == []
    # com código Colar, a espessura diferente é só informação
    lista["linhas"][0]["v"]["Colar"] = "1+1"
    [esp] = [a for a in lmi.rever(lista) if a.regra == "espessura"]
    assert esp.gravidade == lmi.INFO and "Colar" in esp.texto


def test_texturas_e_tracejados(tmp_path):
    for nome in ("EG_F425_M.JPG", "EG_H1714_ST19.jpg", "i_UNI_WHITE.jpg"):
        (tmp_path / nome).write_bytes(b"x")
    indice = lmi.indice_texturas(tmp_path)
    assert lmi.textura_do_render("EG_F425_ST10", indice).name == "EG_F425_M.JPG"
    assert lmi.textura_do_render("EG_H1714_ST19", indice).name == "EG_H1714_ST19.jpg"
    assert lmi.textura_do_render("i_Uni_WHITE", indice).name == "i_UNI_WHITE.jpg"
    assert lmi.textura_do_render("NADA_X", indice) is None
    (tmp_path / "MDF.pat").write_text("*MDF\n90, 0,0, 0,0.5\n", encoding="latin-1")
    assert lmi.ler_tracejado("mdf", tmp_path) == [(90.0, 0.0, 0.0, 0.0, 0.5)]


def test_placa_do_woodstore_e_estimativa():
    catalogo = [
        {"Codigo": "AGL_MLM_LINHO_CANCUN_19MM", "Comprimento": 2800, "Largura": 2070,
         "Espessura": 19, "Disponivel": 5},
        {"Codigo": "AGL_MLM_LINHO_CANCUN_19MM", "Comprimento": 1200, "Largura": 600,
         "Espessura": 19, "Disponivel": 2},
    ]
    placa = lmi.placa_do_woodstore("AGL_MLM_LINHO_CANCUN_19MM", catalogo)
    assert (placa["comp"], placa["larg"], placa["disponivel"]) == (2800, 2070, 7)
    assert lmi.placas_estimadas(158.39, placa) == 28
    assert lmi.placa_do_woodstore("X", []) is None


def test_preferencias_por_utilizador(monkeypatch):
    guardado = {}

    class Prefs:
        def __init__(self, _s):
            pass

        def obter_valor(self, user_id, chave, default=None):
            return guardado.get((user_id, chave), default)

        def guardar_valor(self, user_id, chave, valor):
            guardado[(user_id, chave)] = valor

    class Sistema:
        def __init__(self, _s):
            pass

        def obter_valor(self, chave, default=None):
            return default

    import app.services.system_setting_service as sss
    import app.services.user_pref_service as ups

    monkeypatch.setattr(ups, "UserPrefService", Prefs)
    monkeypatch.setattr(sss, "SystemSettingService", Sistema)
    prefs = lmi.ler_preferencias(None, user_id=7)
    assert prefs["ordem_pecas"] == list(lmi.ORDEM_PADRAO)
    assert prefs["colunas_ocultas"] == ["Orla", "Grafico Orlas"]
    prefs["ordem_pecas"] = ["Porta", "Porta", " Teto "]
    prefs["margem_orlas"] = 15
    lmi.gravar_preferencias(None, prefs, user_id=7)
    de_novo = lmi.ler_preferencias(None, user_id=7)
    assert de_novo["ordem_pecas"] == ["Porta", "Teto"] and de_novo["margem_orlas"] == 15
    assert lmi.ler_preferencias(None, user_id=8)["margem_orlas"] == 8



# ---- 5.ª ronda: orlas como o ResumoOrlas, ferragens, woodstore ---------------------------

@pytest.mark.parametrize("esp, fita", [(10.4, 15), (16.2, 19), (19.2, 22), (19, 22), (25.2, 28),
                                        (30.2, 33), (0, 0), (60, 60)])
def test_largura_da_fita_como_o_excel(esp, fita):
    assert lmi.largura_fita(esp) == fita


def test_resumo_e_encomenda_de_orlas():
    lista = lmi.nova_lista("OBRA", [
        _linha("Lateral", comp="2000", larg="500", esp="19.2", qt="2", ncnos=("1", "2")),
        _linha("Gaveta", comp="1000", larg="500", esp="30.2", ncnos=("3",),
               mat="AGL_MLM_LINHO_19MM"),
        _linha("Teto", comp="900", larg="500", esp="19.2", orla="CNC_FRESAR", ncnos=("4",)),
        _linha("Fundo", comp="1000", larg="500", esp="19.2", mat="AGL_MLM_OUTRO_19MM",
               ncnos=("5",)),
    ])
    resumo = lmi.resumo_orlas(lista, margem=0.08)
    assert [(g["material"], g["fita"]) for g in resumo] == [
        ("AGL_MLM_LINHO_19MM", 22), ("AGL_MLM_LINHO_30MM", 33), ("AGL_MLM_OUTRO_19MM", 22)]
    linho = resumo[0]
    assert linho["ml"] == pytest.approx(4.0) and linho["ml_final"] == 5   # 4.32 → 5
    assert linho["larg_x_esp"] == "22 x 1.0"
    encomenda = lmi.encomenda_orlas(resumo, {("AGL_MLM_LINHO_19MM", "PVC_1.0_LINHO"): ["FO00037"]},
                                    {"PVC_1.0_LINHO|33": {"obs": "urgente"}})
    assert [(e["orla"], e["fita"]) for e in encomenda] == [
        ("PVC_1.0_LINHO", 22), ("PVC_1.0_LINHO", 33)]
    e22 = next(e for e in encomenda if e["fita"] == 22)
    assert e22["ml_final"] == 6 and e22["ref"] == "FO00037" and len(e22["materiais"]) == 2
    assert next(e for e in encomenda if e["fita"] == 33)["obs"] == "urgente"


def test_agrupar_ferragens_e_avisos():
    purch = [
        {"ARTICLE_ID": "FF00003", "TEXT_SHORT": "Calço", "CONTYPE": 15, "CNT": 1,
         "ASSOCPART": "1", "BOM_FLAG": 1, "CONNECTORSETNAME": "Dob"},
        {"ARTICLE_ID": "FF00003", "TEXT_SHORT": "Calço", "CONTYPE": 15, "CNT": 1,
         "ASSOCPART": "2", "BOM_FLAG": 1},
        {"ARTICLE_ID": "PHC ?", "TEXT_SHORT": "Coisa", "CONTYPE": 15, "CNT": 3, "BOM_FLAG": 1},
        {"ARTICLE_ID": "", "TEXT_SHORT": "Cavilha", "CONTYPE": 15, "CNT": 1, "BOM_FLAG": 0},
        {"TEXT_SHORT": "Tanque", "CONTYPE": 11, "CNT": 1, "BOM_FLAG": 1, "LENGTH": 538},
    ]
    spp = [{"TEXT_SHORT": "Varão", "ARTICLE_ID": "FF00412", "CNT": 1, "CLENG": 864, "BOM_FLAG": 1}] * 2
    grupos = lmi.agrupar_ferragens(purch, spp, {"1": "RP_A", "2": "RP_B"})
    calco = next(g for g in grupos if g["ref_phc"] == "FF00003")
    assert calco["qt"] == 2 and calco["artigos"] == ["RP_A", "RP_B"] and calco["jogos"] == ["Dob"]
    assert lmi.avisos_ferragem(next(g for g in grupos if g["ref_phc"] == "PHC ?")) == ["Ref PHC suspeita"]
    varao = next(g for g in grupos if g["tipo"] == lmi.TIPO_SPP)
    assert varao["qt"] == pytest.approx(1.728) and varao["cortes"] == [864, 864]
    assert next(g for g in grupos if g["tipo"] == lmi.TIPO_COMPRADO)["medidas"] == "538"
    lista = {"ferragens_imos": grupos, "ferragens_marcas": {calco["chave"]: {"receb": True}}}
    visiveis = lmi.ferragens_da_lista(lista)
    assert all(not g["fora_da_lista"] for g in visiveis)
    assert next(g for g in visiveis if g["ref_phc"] == "FF00003")["receb"] is True
    assert len(lmi.ferragens_da_lista(lista, mostrar_fora=True)) == len(visiveis) + 1


def test_pagina_do_fabricante():
    # A EGGER não aceita o termo no endereço: abre a pesquisa (o código vai copiado).
    assert lmi.pagina_fabricante("AGL_MLM_NOGUEIRA_H1714/ST19_19MM") ==         "https://www.egger.com/pt/search/?country=PT"
    assert lmi.pagina_fabricante("AGL_FINSA_U12_19MM", "FINSA").startswith(
        "https://www.finsa.com/pt/search?q=")
    assert "sonaearauco" in lmi.pagina_fabricante("MDF_MR_MLM_BRANCO_B3002/MA_19MM")


def test_passos_da_colagem_e_orla_depois():
    lista = lmi.nova_lista("OBRA", [
        _linha("Tampo", comp="1200", larg="600", esp="19.2", ncnos=("1",),
               colar="CNC_1+2_OC2+OL1_CNC"),
        _linha("Reforço", comp="1200", larg="80", esp="19.2", ncnos=("2",),
               colar="CNC_1+2_OC2+OL1_CNC"),
    ])
    lista["linhas"][0]["v"]["+Comp"] = "10"
    [cj] = lmi.conjuntos_colagem(lista)
    assert cj.cnc_inicio and cj.cnc_fim and cj.orlas == ("OC2", "OL1")
    assert cj.lados_orla == {"C1", "C2", "L1"} and cj.esp_total == pytest.approx(38)  # 19 + 19 do material
    assert cj.orla_depois == "PVC_1.0_LINHO"
    passos = lmi.passos_colagem(cj)
    assert passos[0].startswith("1. CNC antes") and passos[-1].startswith("5. CNC depois")
    assert any("sobremedida: +10" in p for p in passos)
    assert any("nos 2 comprimentos" in p and "PVC_1.0_LINHO" in p for p in passos)
    lista["linhas"][1]["v"]["Notas"] = "Orla depois de colar: PVC_2.0_CARVALHO"
    [cj] = lmi.conjuntos_colagem(lista)
    assert cj.orla_depois == "PVC_2.0_CARVALHO"


# ---- 6.ª ronda (30-11-2026): IDs, Cut-Rite, fórmulas, colagens, orlas, ferragens --------

def test_ids_seguem_a_ordem_e_os_codigos_seguem_as_pecas():
    lista = lmi.nova_lista("OBRA", _imos())                    # IDs 1..4
    lista["linhas"][2]["v"]["Colar"] = lista["linhas"][3]["v"]["Colar"] = "3+4_O4L"
    lista["colagens"] = {"3+4_O4L": {"base": 3, "pos": {"4": {"encosto": "C1"}}}}
    lista["cores"] = {"4|Material": "#FFE066"}
    lmi.definir_formula(lista, 4, "Comp.", "430+430")
    nova = lmi.nova_linha(lista, antes_de=1, copia_de=lista["linhas"][0])
    lmi.renumerar_ids(lista)
    assert [l["id"] for l in lista["linhas"]] == [1, 2, 3, 4, 5] and nova["id"] == 1
    assert nova["v"]["Colar"] == "" and lista["linhas"][3]["v"]["Colar"] == "4+5_O4L"
    assert lista["colagens"] == {"4+5_O4L": {"base": 4, "pos": {"5": {"encosto": "C1"}}}}
    assert "5|Material" in lista["cores"] and lmi.formula_de(lista, 5, "Comp.")["f"] == "430+430"
    # apagar uma linha: as de baixo sobem; a apagada fica no fim da numeração
    lista["linhas"][0]["apagada"] = True
    lmi.renumerar_ids(lista)
    assert [l["id"] for l in lista["linhas"]] == [5, 1, 2, 3, 4]
    assert lista["linhas"][3]["v"]["Colar"] == "3+4_O4L"


def test_depois_do_cutrite_os_ids_ficam_presos():
    lista = lmi.nova_lista("OBRA", _imos())
    lmi.bloquear_ids(lista)
    assert lmi.ids_bloqueados(lista)["linhas"] == 4
    nova = lmi.nova_linha(lista, antes_de=1)                     # vai para o fim
    assert lista["linhas"][-1] is nova and nova["id"] == 5
    lista["linhas"][0]["apagada"] = True
    assert lmi.renumerar_ids(lista) == {}                         # não renumera
    assert lmi.ordenar_lista(lista, ["Prateleira"]) is False
    assert [l["id"] for l in lista["linhas"]] == [1, 2, 3, 4, 5]
    lmi.desbloquear_ids(lista, "plano novo")
    assert lmi.ids_bloqueados(lista) is None
    assert lmi.renumerar_ids(lista)


def test_linha_inserida_fora_da_ordem():
    ordem = ["Lateral", "Teto", "Fundo", "Prateleira"]
    lista = lmi.nova_lista("OBRA", _imos(), ordem=ordem)
    nova = lmi.nova_linha(lista, depois_de=4, copia_de=lista["linhas"][0])   # Lateral no fim
    assert lmi.linha_fora_de_ordem(lista, nova["id"], ordem)
    nova["v"]["Descricao"] = "Coisa fora da lista"
    assert not lmi.linha_fora_de_ordem(lista, nova["id"], ordem)


@pytest.mark.parametrize("texto, formula", [
    ("20+20", True), ("=(1000-20)/2", True), ("2*2", True), ("600", False), ("-5", False),
    ("18,5", False), ("abc", False), ("", False),
])
def test_e_formula(texto, formula):
    assert lmi.e_formula(texto) is formula


def test_formulas_guardadas_e_esquecidas():
    lista = lmi.nova_lista("OBRA", _imos())
    lmi.definir_formula(lista, 1, "Comp.", "=300+300", "nota")
    assert lmi.formula_de(lista, 1, "Comp.") == {"f": "300+300", "nota": "nota"}
    lista["linhas"][0]["v"]["Comp."] = "600"
    lmi.limpar_formulas(lista)
    assert lmi.formula_de(lista, 1, "Comp.")                    # 300+300 = 600: fica
    lista["linhas"][0]["v"]["Comp."] = "650"                       # o iMos mudou
    lmi.limpar_formulas(lista)
    assert lmi.formula_de(lista, 1, "Comp.") is None
    lmi.definir_formula(lista, 1, "Qt.", "4")
    assert lmi.formula_de(lista, 1, "Qt.") is None


def test_artigo_comprido_no_revisor():
    lista = lmi.nova_lista("OBRA", _imos())
    lista["linhas"][0]["v"]["Artigo"] = "RP_K_42_T3_DUPLEX_(a)_VARAO_RP_VARIAVEL"
    assert lmi.artigos_longos(lista) == [(1, "RP_K_42_T3_DUPLEX_(a)_VARAO_RP_VARIAVEL")]
    assert any(a.regra == "artigo" and a.gravidade == "erro" for a in lmi.rever(lista))


def _peca_30():
    # A peça do iMos tem 30.2 mm num material de 19 mm: precisa de colagem.
    return lmi.nova_lista("OBRA", [
        _linha("Tampo", comp="1000", larg="600", esp="30.2", qt="2", ncnos=("188",),
               mat="AGL_MLM_LINHO_CANCUN_19MM", orla="PVC_1.0_LINHO"),
        _linha("Lateral", ncnos=("189",)),
    ])


def test_aplicar_colagem_qt_com_conta_sobremedida_e_orlas():
    lista = _peca_30()
    tampo = next(l for l in lista["linhas"] if l["v"]["Descricao"] == "Tampo")
    t = tampo["id"]
    assert lmi.conjuntos_sugeridos(lista["linhas"], [(t, 2)]) == 2   # cada peça = 1 conjunto
    texto = lmi.aplicar_colagem(lista, [(t, 2)], conjuntos=2, mais_comp=20, mais_larg=20,
                                orlas=("O4L",), orla_depois="PVC_1.0_LINHO", limpar_orlas=True)
    v = tampo["v"]
    assert texto == f"{t}+{t}_O4L" and v["Colar"] == texto
    assert v["Qt."] == "4" and lmi.formula_de(lista, t, "Qt.")["f"] == "2*2"
    assert "2 conjunto(s)" in lmi.formula_de(lista, t, "Qt.")["nota"]
    assert v["+Comp"] == "20" == v["+Larg"] and v["Orla ESQ"] == ""
    assert "Orla depois de colar: PVC_1.0_LINHO" in v["Notas"]
    [cj] = lmi.conjuntos_colagem(lista)
    assert cj.esp_total == 38 and cj.n_conjuntos == 2
    assert any("A colagem dá 38 mm" in a for a in cj.avisos)      # ≠ 30.2 do iMos
    # orla depois de colar: por conjunto, na espessura colada (38 → fita 43), medida final
    resumo = {(g["orla"], g["fita"]): g for g in lmi.resumo_orlas(lista, margem=0)}
    g = resumo[("PVC_1.0_LINHO", 43)]
    assert g["ml"] == pytest.approx(2 * (1.0 + 1.0 + 0.6 + 0.6)) and g["colagens"] == [texto]
    assert g["material"] == "AGL_MLM_LINHO_CANCUN_38MM"
    assert any(a.regra == "colar" and "38 mm" in a.texto for a in lmi.rever(lista))
    # editar: o código antigo sai das linhas e a posição guardada passa para o novo
    lista["colagens"][texto] = {"base": t, "pos": {}}
    novo = lmi.aplicar_colagem(lista, [(t, 2)], conjuntos=1, codigo_antigo=texto)
    assert novo == f"{t}+{t}" and novo in lista["colagens"]
    assert tampo["v"]["Qt."] == "2" and tampo["v"]["+Comp"] == ""
    assert lmi.retirar_colagem(lista, novo) == 1 and tampo["v"]["Colar"] == ""


def test_orlas_antes_de_colar_na_espessura_do_material():
    lista = _peca_30()
    tampo = next(l for l in lista["linhas"] if l["v"]["Descricao"] == "Tampo")
    lmi.aplicar_colagem(lista, [(tampo["id"], 2)], conjuntos=1)   # orlas ficam: antes de colar
    fitas = {g["fita"] for g in lmi.resumo_orlas(lista) if tampo["id"] in g["ids"]}
    assert fitas == {22}                                          # 19 mm → 22, não 33


def test_encomenda_de_orlas_editada_removida_e_manual():
    lista = lmi.nova_lista("OBRA", _imos())
    resumo = lmi.resumo_orlas(lista)
    refs = {("AGL_MLM_LINHO_19MM", "PVC_1.0_LINHO"): ["FO00037", "FO00099"]}
    [e] = lmi.encomenda_orlas(resumo, refs, lembradas={"PVC_1.0_LINHO|22": "FO00099"})
    assert e["ref"] == "FO00099" == e["ref_sugerida"] and e["editadas"] == []
    lmi.mudar_orla_encomenda(lista, e["chave"], "ml_final", "100+20")
    lmi.mudar_orla_encomenda(lista, e["chave"], "obs", "rolo novo")
    [e] = lmi.encomenda_orlas(resumo, refs, lista["orlas_encomenda"])
    assert e["ml_final"] == "120" and e["editadas"] == ["ml_final"] and e["obs"] == "rolo novo"
    manual = lmi.nova_orla_manual(lista)
    lmi.mudar_orla_encomenda(lista, manual["chave"], "orla", "ABS_2_PRETO")
    lmi.mudar_orla_encomenda(lista, e["chave"], "removida", True)
    linhas = lmi.encomenda_orlas(resumo, refs, lista["orlas_encomenda"],
                                 manuais=lista["orlas_manuais"])
    assert [x["orla"] for x in linhas] == ["ABS_2_PRETO"] and linhas[0]["manual"]
    assert len(lmi.encomenda_orlas(resumo, refs, lista["orlas_encomenda"],
                                   manuais=lista["orlas_manuais"], mostrar_removidas=True)) == 2
    lmi.repor_orla_encomenda(lista, e["chave"])
    assert "ml_final" not in lista["orlas_encomenda"][e["chave"]]


def test_ferragens_editaveis_preco_e_artigos():
    purch = [
        {"ARTICLE_ID": "FF00060", "TEXT_SHORT": "Dobradiça", "CONTYPE": 15, "CNT": 1,
         "ASSOCPART": "1", "BOM_FLAG": 1, "COLOR": "Niquel", "COST_1": 2.47},
        {"ARTICLE_ID": "FF00060", "TEXT_SHORT": "Dobradiça", "CONTYPE": 15, "CNT": 1,
         "ASSOCPART": "2", "BOM_FLAG": 1, "COST_1": 2.47},
        {"ARTICLE_ID": "FF00060", "TEXT_SHORT": "Dobradiça", "CONTYPE": 15, "CNT": 1,
         "ASSOCPART": "3", "BOM_FLAG": 1, "COST_1": 2.47},
    ]
    lista = {"ferragens_imos": lmi.agrupar_ferragens(purch, [], {"1": "RP_10", "2": "RP_10",
                                                                 "3": "RP_9"})}
    [g] = lmi.ferragens_da_lista(lista)
    assert g["cor"] == "Niquel" and g["artigos_qt"] == {"RP_10": 2, "RP_9": 1}
    assert g["artigo_principal"] == "RP_10"
    assert lmi.preco_ferragem(g) == (2.47, "iMos (provisório)")
    assert lmi.preco_ferragem(g, {"FF00060": {"preco": 2.1}}) == (2.1, "Matérias-Primas")
    phc = {"FF00060": {"Preco_Custo": 250, "Unidade": "%"}}
    assert lmi.preco_ferragem(g, {}, phc) == (2.5, "PHC")
    assert lmi.preco_ferragem(g, {}, {"FF00060": {"Preco_Custo": 7, "Unidade": "KG"}})[1] == \
        "iMos (provisório)"
    lmi.mudar_ferragem(lista, g["chave"], "qt", "3+1")
    lmi.mudar_ferragem(lista, g["chave"], "preco", "2,30")
    [g] = lmi.ferragens_da_lista(lista)
    assert g["qt"] == 4 and set(g["editadas"]) == {"qt", "preco"}
    assert lmi.preco_ferragem(g) == (2.3, "lista")
    assert [(a, q) for a, _g, q in lmi.ferragens_por_artigo([g])] == [("RP_9", 1), ("RP_10", 2)]
    lmi.remover_ferragem(lista, g["chave"])
    assert lmi.ferragens_da_lista(lista) == []
    assert lmi.ferragens_da_lista(lista, mostrar_removidas=True)[0]["removida"]
    lmi.repor_ferragem(lista, g["chave"])
    [g] = lmi.ferragens_da_lista(lista)
    assert g["qt"] == 3 and g["editadas"] == []
    extra = lmi.acrescentar_extra(lista, "", "Enviar 2 réguas extra", 2)
    lmi.mudar_ferragem(lista, extra["chave"], "descricao", "Enviar 3 réguas extra")
    assert lista["ferragens_extra"][0]["descricao"] == "Enviar 3 réguas extra"


def test_termo_seguro_para_o_phc():
    assert lmi.termo_seguro("  corrediça  450 ") == "corrediça 450"
    assert lmi.termo_seguro("x'; DROP TABLE ST--") == ""
    assert lmi.termo_seguro("a") == ""


def _texto_pdf(caminho) -> str:
    from pypdf import PdfReader

    return "\n".join(p.extract_text() or "" for p in PdfReader(str(caminho)).pages)


def test_cutrite_sem_virgulas_e_pdf_com_paginas(tmp_path):
    from openpyxl import load_workbook

    from app.services import lista_material_integrada_export as exportar

    lista = lmi.nova_lista("OBRA", _imos(), cabecalho={"cliente": "JF_VIVA", "ref_cliente": "77"})
    lista["linhas"][0]["v"]["Notas"] = "Rasgo 5,5 mm"
    lista["linhas"][0]["v"]["Comp."] = "600.5"
    lmi.definir_formula(lista, lista["linhas"][0]["id"], "Comp.", "600+0.5")
    destino = exportar.excel(tmp_path / "L.xlsx", lista)
    folha = load_workbook(destino)["LISTAGEM_CUT_RITE"]
    titulos = [c.value for c in folha[2]]
    linha = [c.value for c in folha[3]]
    assert linha[titulos.index("Notas")] == "Rasgo 5.5 mm"
    assert linha[titulos.index("Comp")] == 600.5                   # o valor, nunca a conta
    texto = _texto_pdf(exportar.pdf_pecas(tmp_path / "P.pdf", lista))
    assert "pag: 1/1" in texto and "Cliente" not in texto and "JF_VIVA · Ref. 77" in texto
    lista["linhas"] *= 30                                          # várias páginas
    texto = _texto_pdf(exportar.pdf_pecas(tmp_path / "P2.pdf", lista))
    total = texto.count("pag: ")
    assert total >= 2 and f"pag: {total}/{total}" in texto


# ---- 8.ª ronda (30-11-2026) -----------------------------------------------------------

def test_tipos_de_lacagem_do_excel_e_do_utilizador():
    assert lmi.tipos_lacagem() == ["", "A-1 Face + Topos", "B-2 Face + Topos",
                                   "C-1 Face + Topos + 50mm Contraface", "D-1 Face", "E- Outro"]
    assert lmi.tipos_lacagem({"tipos_lacagem": ["X", " ", "Y"]}) == ["", "X", "Y"]


def test_orla_da_colagem_fica_numa_linha_a_parte():
    lista = _peca_30()
    tampo = next(l for l in lista["linhas"] if l["v"]["Descricao"] == "Tampo")
    codigo = lmi.aplicar_colagem(lista, [(tampo["id"], 2)], conjuntos=2, orlas=("O4L",),
                                 orla_depois="PVC_1.0_LINHO")
    resumo = lmi.resumo_orlas(lista, margem=0)
    colagem = [g for g in resumo if g["origem"] == lmi.ORIGEM_COLAGEM]
    assert len(colagem) == 1 and colagem[0]["fita"] == 43 and colagem[0]["colagens"] == [codigo]
    assert lmi.texto_origem_orla(colagem[0]) == f"Colagem ({codigo})"
    encomenda = lmi.encomenda_orlas(resumo)
    da_colagem = [e for e in encomenda if e["origem"] == lmi.ORIGEM_COLAGEM]
    assert [e["chave"] for e in da_colagem] == ["PVC_1.0_LINHO|43|colagem"]
    assert all(e["chave"].count("|") == 1 for e in encomenda if e["origem"] == lmi.ORIGEM_PECAS)
    # a mesma orla + fita nas peças e na colagem: duas linhas na encomenda
    resumo.append(dict(colagem[0], origem=lmi.ORIGEM_PECAS, colagens=[]))
    chaves = sorted(e["chave"] for e in lmi.encomenda_orlas(resumo) if e["orla"] == "PVC_1.0_LINHO"
                    and e["fita"] == 43)
    assert chaves == ["PVC_1.0_LINHO|43", "PVC_1.0_LINHO|43|colagem"]


SPP_R8 = [
    {"ID": 1, "CONID": "VARAO", "TEXT_SHORT": "Varao SILK", "ARTICLE_ID": "FF00888", "CNT": 1,
     "CLENG": 850.1, "LENGTH": 850.1, "WIDTH": 15, "THK": 31, "ASSOCPART": "10", "BOM_FLAG": 1,
     "RENDERP": "EG_U999", "COLOR": "Black", "PHOTO": "varao.jpg"},
    {"ID": 2, "CONID": "VARAO", "TEXT_SHORT": "Varao SILK", "ARTICLE_ID": "FF00888", "CNT": 1,
     "CLENG": 850.1, "LENGTH": 850.1, "WIDTH": 15, "THK": 31, "ASSOCPART": "11", "BOM_FLAG": 1,
     "RENDERP": "EG_U999"},
    {"ID": 22, "CONID": "VARAO", "TEXT_SHORT": "Varao SILK", "ARTICLE_ID": "FF00888", "CNT": 1,
     "CLENG": 850.1, "LENGTH": 850.1, "WIDTH": 15, "THK": 31, "ASSOCPART": "11", "BOM_FLAG": 1,
     "RENDERP": "EG_U999"},
    {"ID": 3, "CONID": "VARAO", "TEXT_SHORT": "Varao SILK", "ARTICLE_ID": "FF00888", "CNT": 1,
     "CLENG": 985, "LENGTH": 985, "WIDTH": 15, "THK": 31, "ASSOCPART": "10", "BOM_FLAG": 1,
     "RENDERP": "EG_U999"},
    {"ID": 4, "CONID": "RODAPE", "TEXT_SHORT": "Rodapé PVC H_XXX", "ARTICLE_ID": "FF00162",
     "CNT": 1, "CLENG": 1310, "WIDTH": 12, "THK": 120, "ASSOCPART": "10", "BOM_FLAG": 1},
]


def test_perfis_cortes_por_artigo_cor_e_rodape():
    purch = [{"ID": 9, "CONID": "Porta", "TEXT_SHORT": "", "ARTICLE_ID": "", "ORDER_ID": "",
              "CONN_ORDER_ID": "Porta Aro Aluminio Plus4_Vidro", "CONN_ARTICLE_ID": "FX1",
              "CONTYPE": 11, "CNT": 1, "LENGTH": 2425.9, "WIDTH": 671.5, "THK": 21,
              "ASSOCPART": "10", "BOM_FLAG": 1}]
    grupos = lmi.agrupar_ferragens(purch, SPP_R8, {"10": "RP_K_38", "11": "RP_K_10"})
    varao = next(g for g in grupos if g["ref_phc"] == "FF00888")
    assert varao["cor"] == "EG_U999" and varao["medidas"] == "15 x 31"
    cortes = lmi.cortes_por_artigo(varao)
    assert [(c["artigo"], c["comp"], c["qt"]) for c in cortes] == [
        ("RP_K_10", 850, 2), ("RP_K_38", 985, 1), ("RP_K_38", 850, 1)]
    assert lmi.texto_medida(cortes[0]) == "850 x 15 x 31"
    rodape = next(g for g in grupos if g["ref_phc"] == "FF00162")
    assert rodape["descricao"] == "Rodapé PVC H_120"
    porta = next(g for g in grupos if g["tipo"] == lmi.TIPO_COMPRADO)
    assert porta["ref_fornecedor"] == "Porta Aro Aluminio Plus4_Vidro"
    assert porta["ref_phc"] == "FX1" and porta["medidas"] == "2426 x 672 x 21"


def test_ferragem_artigo_e_cortes_escritos_a_mao_e_eliminar_extra():
    lista = {"ferragens_imos": lmi.agrupar_ferragens([], SPP_R8, {"10": "RP_K_38"}),
             "ferragens_extra": []}
    chave = lista["ferragens_imos"][0]["chave"]
    lmi.mudar_ferragem(lista, chave, "artigo", "RP_K_99")
    lmi.mudar_ferragem(lista, chave, "cortes_texto", "2 x 900")
    g = next(x for x in lmi.ferragens_da_lista(lista) if x["chave"] == chave)
    assert g["artigo_principal"] == "RP_K_99" and g["cortes_texto"] == "2 x 900"
    assert isinstance(g["cortes"], list) and "artigo" in g["editadas"]
    extra = lmi.acrescentar_extra(lista, "", "Régua extra", 2)
    assert lmi.eliminar_extra(lista, extra["chave"]) and not lista["ferragens_extra"]
    assert not lmi.eliminar_extra(lista, chave)                 # as do iMos não se eliminam


def _lista_gaveta():
    return lmi.nova_lista("OBRA", [
        _linha("Gaveteiro Fundo Gaveta", comp="500", mat="MDF_CRU_10MM", ncnos=("1",)),
        _linha("Gaveteiro Lateral Gaveta", comp="500", notas="Rasgo__mm CNC", ncnos=("2",)),
        _linha("Gaveteiro Lateral Gaveta", comp="500", notas="Rasgo 11mm", ncnos=("3",)),
        _linha("Gaveteiro Lateral Gaveta", comp="500", notas="Rasgo 09mm", ncnos=("4",)),
        _linha("Lateral Gaveta", comp="400", mat="AGL_16MM", notas="Rasgo 9mm", ncnos=("5",)),
    ])


def test_corretor_de_rasgos_como_o_excel():
    assert lmi.substituir_rasgo("Rasgo__mm CNC", 11) == "Rasgo 11mm CNC"
    assert lmi.substituir_rasgo("rasgo 09 mm", 7) == "Rasgo 7mm"
    lista = _lista_gaveta()
    lista["linhas"][-1]["v"]["RP"] = "RP_02"              # sem fundo nesta posição
    itens = lmi.rasgos_a_corrigir(lista)
    por_nota = {r.notas: r for r in itens}
    assert set(por_nota) == {"Rasgo__mm CNC", "Rasgo 09mm", "Rasgo 9mm"}   # 11 já está certo
    assert por_nota["Rasgo__mm CNC"].notas_nova == "Rasgo 11mm CNC"
    assert por_nota["Rasgo__mm CNC"].fundo_esp == 10 and por_nota["Rasgo__mm CNC"].fundo_id
    assert por_nota["Rasgo 9mm"].rasgo == 17 and por_nota["Rasgo 9mm"].fundo_id is None
    assert [r.rasgo for r in lmi.rasgos_a_corrigir(lista, dict(lmi.PREFERENCIAS_PADRAO,
                                                              rasgos_folga=2))][:1] == [12]
    lmi.aplicar_rasgo(lista, por_nota["Rasgo__mm CNC"])
    assert any(l["v"]["Notas"] == "Rasgo 11mm CNC" for l in lista["linhas"])
    assert any(a.regra == "rasgo" for a in lmi.rever(lista))


def test_ferramentas_repetem_se_com_as_escolhas_de_antes():
    # O Paulo, 05-12-2026: o que foi ignorado no Corretor continua ignorado na atualização.
    lista = _lista_gaveta()
    assert lmi.reaplicar_ferramentas(lista) == []          # nunca usadas: não faz nada
    ignorada = next(r for r in lmi.rasgos_a_corrigir(lista) if r.notas == "Rasgo 09mm")
    lmi.registar_ferramenta(lista, "rasgos", ignoradas=[ignorada.id_linha])
    lmi.registar_ferramenta(lista, "rasgos", ignoradas=[])  # junta, não perde as de antes
    assert lmi.ferramentas_usadas(lista)["rasgos"]["ignoradas"] == [ignorada.id_linha]
    (feito,) = lmi.reaplicar_ferramentas(lista)
    assert feito.startswith("Corretor de rasgos: 2")
    notas = {l["v"]["Notas"] for l in lista["linhas"]}
    assert "Rasgo 09mm" in notas and "Rasgo 11mm CNC" in notas
    assert lista["historico"][-1]["o_que"].startswith("Ferramentas repetidas")


def test_agrupar_duplicados_do_gaveteiro():
    lista = lmi.nova_lista("OBRA", [
        _linha("Gaveteiro Vista", comp="500", larg="200", qt="1", ncnos=("1",)),
        _linha("Gaveteiro Vista", comp="500", larg="200", qt="2", ncnos=("2",)),
        _linha("Gaveteiro Vista", comp="500", larg="150", qt="1", ncnos=("3",)),
        _linha("Gaveteiro Lateral Gaveta", comp="450", larg="120", qt="2", ncnos=("4",)),
        _linha("Gaveteiro Lateral Gaveta", comp="450", larg="120", qt="2", ncnos=("5",)),
    ])
    estat = lmi.estatisticas_duplicados(lista, ["Gaveteiro Vista", "Gaveteiro Lateral Gaveta"])
    assert estat == {"Gaveteiro Vista": (3, 1), "Gaveteiro Lateral Gaveta": (2, 1)}
    feitas = lmi.agrupar_duplicados(lista, ["Gaveteiro Vista"])
    assert len(feitas) == 1
    vistas = [l for l in lmi.linhas_ativas(lista) if l["v"]["Descricao"] == "Gaveteiro Vista"]
    assert sorted(l["v"]["Qt."] for l in vistas) == ["1", "3"]
    # 01-12-2026: a linha junta sai da lista e fica no registo (não volta do iMos)
    assert len(lista["linhas"]) == 4
    assert lista["eliminadas"][0]["motivo"].startswith("agrupada na linha")


def test_etiqueta_de_palete(tmp_path):
    from app.services import lista_material_integrada_export as ex

    lista = lmi.nova_lista("1885_02_26_JF_VIVA", [_linha("Teto")],
                           cabecalho={"cliente": "JF_VIVA", "ref_cliente": "2511034"})
    dados = lmi.dados_palete(lista)
    assert dados["processo"] == "1885_02_26_JF_VIVA" and dados["ref_cliente"] == "2511034"
    lista["palete"] = {"peso": "120", "volumes": "1", "total_volumes": "3"}
    assert lmi.dados_palete(lista)["peso"] == "120"
    destino = ex.pdf_palete(tmp_path / "palete.pdf", lista, None, copias=2)
    from pypdf import PdfReader

    r = PdfReader(str(destino))
    texto = r.pages[0].extract_text()
    assert len(r.pages) == 2 and "Etiqueta Palete" in texto and "2511034" in texto
    assert "120 kg" in texto


def test_pdf_por_artigo_colunas_e_quebras_por_linha(tmp_path):
    from app.services import lista_material_integrada_export as ex

    linhas = [_linha("Teto", ncnos=(str(i),), artigo=f"RP_K_{i // 40:02d}") for i in range(1, 121)]
    lista = lmi.nova_lista("OBRA", linhas)
    alvo = lista["linhas"][30]["id"]
    lmi.mudar_quebra_linha(lista, alvo, True)
    registo = []
    destino = ex.pdf_por_artigo(tmp_path / "a.pdf", lista, colunas_ocultas=["Cliente", "Notas"],
                                quebras_linhas=lista["quebras_linhas"], registo=registo)
    pares = ex.linhas_por_artigo(lista)
    inicio = next(i for i, (_a, l) in enumerate(pares) if l["id"] == alvo)
    assert (2, inicio) in registo and registo[0] == (1, 0)
    from pypdf import PdfReader

    texto = PdfReader(str(destino)).pages[0].extract_text()
    # Desde 15-12-2026 os títulos saem em maiúsculas.
    assert "REF_CLIENTE" in texto and "NOTAS" not in texto.split("REF_CLIENTE")[1][:40]
    lmi.mudar_quebra_linha(lista, alvo, False)
    assert lista["quebras_linhas"] == []


def test_pdf_ferragens_por_folhas_com_perfis_por_artigo():
    from app.services import lista_material_integrada_export as ex

    lista = {"ferragens_imos": lmi.agrupar_ferragens(
        [{"ID": 1, "ARTICLE_ID": "FF1", "TEXT_SHORT": "Dobradiça", "CONTYPE": 15, "CNT": 2,
          "ASSOCPART": "10", "BOM_FLAG": 1},
         {"ID": 2, "TEXT_SHORT": "Tanque", "CONTYPE": 11, "CNT": 1, "LENGTH": 538, "WIDTH": 461.6,
          "THK": 590.5, "BOM_FLAG": 1}], SPP_R8, {"10": "RP_K_38", "11": "RP_K_10"})}
    lmi.acrescentar_extra(lista, "", "Régua extra", 2)
    secoes = ex.linhas_pdf_ferragens(lmi.ferragens_da_lista(lista))
    titulos = [s["titulo"].split(" (")[0] for s in secoes]
    assert titulos == ["FERRAGENS", "PERFIS & CALHAS", "OBJETOS COMPRADOS", "EXTRAS"]
    assert all(s["nova_pagina"] for s in secoes)
    perfis = secoes[1]
    assert "Comp (mm)" in perfis["cabecalhos"] and "Artigo" in perfis["cabecalhos"]
    artigos = [l[perfis["cabecalhos"].index("Artigo")] for l in perfis["linhas"]]
    assert "RP_K_10" in artigos and "RP_K_38" in artigos
    comprados = secoes[2]
    assert "Dimensões (C x L x E)" in comprados["cabecalhos"]
    assert comprados["linhas"][0][comprados["cabecalhos"].index("Dimensões (C x L x E)")] \
        == "538 x 462 x 591"


def test_perfil_sem_peca_tem_o_artigo_do_topo():
    spp = [{"ID": 50, "TEXT_SHORT": "Varao", "ARTICLE_ID": "FF00888", "CNT": 1, "CLENG": 850,
            "ASSOCPART": "999", "BOM_FLAG": 1}]
    sem_topo = lmi.agrupar_ferragens([], spp, {"10": "RP_K_37"})
    assert lmi.cortes_por_artigo(sem_topo[0])[0]["artigo"] == ""
    com_topo = lmi.agrupar_ferragens([], spp, {"10": "RP_K_37", "11": "RP_K_37"},
                                     {"10": "T1", "11": "T1", "50": "T1"})
    assert lmi.cortes_por_artigo(com_topo[0])[0]["artigo"] == "RP_K_37"


# ---------------------------------------------------------------------------
# 9.ª ronda (30-11-2026)
# ---------------------------------------------------------------------------

def test_perfis_contam_as_linhas_e_nao_o_cnt():
    """Calhas FLOW: 2 linhas SUP (CNT 1) + 2 linhas INF (CNT 2) são 4 calhas, como na lista
    .rdl do iMos (COUNT das linhas), não 6."""
    spp = [{"ID": i, "TEXT_SHORT": "Calha Flow", "ARTICLE_ID": "FF04260", "CNT": cnt,
            "LENGTH": 1929, "CLENG": 0, "BOM_FLAG": 1} for i, cnt in ((1, 1), (2, 1), (3, 2), (4, 2))]
    calha = lmi.agrupar_ferragens([], spp)[0]
    assert calha["cortes"] == [1929] * 4 and calha["qt"] == pytest.approx(4 * 1.929)


def _ferr(ref, desc, jogo, qt=1, assoc="10"):
    return {"ARTICLE_ID": ref, "TEXT_SHORT": desc, "CONTYPE": 15, "CNT": qt, "ASSOCPART": assoc,
            "BOM_FLAG": 1, "CONNECTORSETNAME": jogo}


def test_ferragens_ordenadas_por_conjuntos_de_jogos():
    purch = [
        _ferr("FF00030", "PARAFUSO 3,5X18", "Dob_Recta_BL"),
        _ferr("FF00003", "BLUM-Calco Euro H0", "Dob_Recta_BL"),
        _ferr("FF00003", "BLUM-Calco Euro H0", "Dobr_Recta_BL_TIC"),
        _ferr("FF00060", "BLUM-Dobradiça Copo Recta 75B1550", "Dob_Recta_BL"),
        _ferr("FF00060", "BLUM-Dobradiça Copo Recta 75B1550", "Dobr_Recta_BL_TIC"),
        _ferr("FF00132", "K-PUSH EXPULSADOR", "Dobr_Recta_BL_TIC"),
        _ferr("FF00133", "K-PUSH BASE EXPULSADOR", "Dobr_Recta_BL_TIC"),
        _ferr("FF00017", "Corrediça Ext. Total 450MM", "DTC_450"),
        _ferr("FF00099", "Amortecedor", ""),
        _ferr("FF00035", "PARAFUSO 3,5X50", "Parafuso_Estrela"),
    ]
    lista = {"ferragens_imos": lmi.agrupar_ferragens(purch, [])}
    ordem = [(g["ref_phc"], g["conjunto"]) for g in lmi.ferragens_da_lista(lista)]
    refs = [r for r, _c in ordem]
    # Dobradiça primeiro (o nome parece-se com o do jogo), o calço logo a seguir e o tic-tac
    # (expulsador + base) no mesmo conjunto; os parafusos todos seguidos no fim.
    i = refs.index("FF00060")
    assert refs[i:i + 4] == ["FF00060", "FF00003", "FF00133", "FF00132"]
    assert refs[-2:] == ["FF00030", "FF00035"]
    assert ordem[-1][1] == lmi.CONJUNTO_FIXACAO
    assert dict(ordem)["FF00099"] == ""               # sem jogo: sozinha
    ns = {g["ref_phc"]: g["conjunto_n"] for g in lmi.ferragens_da_lista(lista)}
    assert ns["FF00060"] == ns["FF00003"] == ns["FF00132"] != ns["FF00017"]


def test_ferragem_comum_a_muitos_jogos_nao_junta_conjuntos():
    purch = [_ferr("C1", "Copo comum", j) for j in ("J1", "J1", "J2", "J3", "J4")]
    purch += [_ferr("D1", "Dobradiça J1", "J1"), _ferr("D2", "Dobradiça J2", "J2")]
    grupos = lmi.ordenar_ferragens_por_conjunto(lmi.agrupar_ferragens(purch, []))
    n = {g["ref_phc"]: g["conjunto_n"] for g in grupos}
    assert n["D1"] != n["D2"] and n["C1"] == n["D1"]  # o copo vai para o jogo de mais vezes


def test_pdf_perfis_do_maior_para_o_menor_com_imagem_em_todas_as_linhas():
    from app.services import lista_material_integrada_export as ex

    lista = {"ferragens_imos": lmi.agrupar_ferragens([], SPP_R8, {"10": "RP_K_38", "11": "RP_K_10"})}
    perfis = ex.linhas_pdf_ferragens(lmi.ferragens_da_lista(lista), lambda g: "IMG")
    varoes = [l for l in perfis[0]["linhas"] if l[1] == "FF00888"]
    comps = [int(l[perfis[0]["cabecalhos"].index("Comp (mm)")]) for l in varoes]
    assert comps == sorted(comps, reverse=True) and comps[0] == 985
    assert all(l[0] == "IMG" for l in varoes)


def test_margens_minimas_nos_pdf(tmp_path):
    from pypdf import PdfReader

    from app.services import lista_material_integrada_export as ex

    assert ex.MARGEM_LADO_MM <= 5 and ex.MARGEM_CIMA_MM <= 5
    lista = {"obra": "X", "ferragens_imos": lmi.agrupar_ferragens([], SPP_R8)}
    destino = ex.pdf_ferragens(tmp_path / "f.pdf", lmi.ferragens_da_lista(lista), lista)
    assert len(PdfReader(str(destino)).pages) == 1


def test_quantidade_dos_artigos_multiplica_ferragens_e_perfis():
    """MOB_BASE (qt 4) com o LAV_02 (qt 2) dentro: as ferragens e os perfis do LAV_02 contam
    2 x 4 = 8 vezes, como as peças (o Paulo, 30-11-2026). O iMos guarda-os uma vez só."""
    from types import SimpleNamespace

    grupos = [
        {"ID": 100, "TYP": 2, "ARTID": 0, "ASSID": 0, "NAME": "MOB_BASE"},
        {"ID": 110, "TYP": 2, "ARTID": 100, "ASSID": 0, "NAME": "LAV_02"},
        {"ID": 111, "TYP": 3, "ARTID": 110, "ASSID": 0, "NAME": "Grupo"},
        {"ID": 500, "TYP": 5, "ARTID": 0, "ASSID": 111, "NAME": "Dobradica"},
        {"ID": 501, "TYP": 5, "ARTID": 0, "ASSID": 111, "NAME": "Perfil"},
        {"ID": 200, "TYP": 2, "ARTID": 0, "ASSID": 0, "NAME": "RP_01"},
        {"ID": 600, "TYP": 5, "ARTID": 0, "ASSID": 200, "NAME": "Dobradica"},
    ]
    artigos = [{"ID": 100, "BOMFACTOR": 4, "GROUPNAME": "MOB_BASE", "CPID": "."},
               {"ID": 110, "BOMFACTOR": 2, "GROUPNAME": "LAV_02", "CPID": "."},
               {"ID": 200, "BOMFACTOR": 1, "GROUPNAME": "RP_01", "CPID": "."}]
    fatores = lmi.fatores_de_quantidade(SimpleNamespace(grupos=grupos, artigos=artigos))
    assert fatores["500"] == 8 and fatores["111"] == 8 and "600" not in fatores
    purch = [{"ID": 500, "ARTICLE_ID": "FF00060", "TEXT_SHORT": "Dobradiça", "CONTYPE": 15,
              "CNT": 1, "BOM_FLAG": 1},
             {"ID": 600, "ARTICLE_ID": "FF00060", "TEXT_SHORT": "Dobradiça", "CONTYPE": 15,
              "CNT": 1, "BOM_FLAG": 1}]
    spp = [{"ID": 501, "ARTICLE_ID": "FF00203", "TEXT_SHORT": "Perfil", "CNT": 1, "CLENG": 451,
            "BOM_FLAG": 1}]
    grupos_f = lmi.agrupar_ferragens(purch, spp, fator_de=fatores)
    dobradica = next(g for g in grupos_f if g["ref_phc"] == "FF00060")
    perfil = next(g for g in grupos_f if g["ref_phc"] == "FF00203")
    assert dobradica["qt"] == 9                       # 1 x 8 (LAV_02 na MOB_BASE) + 1 (RP_01)
    assert perfil["cortes"] == [451] * 8 and perfil["qt"] == pytest.approx(8 * 0.451)
    # Artigo com quantidade 0: não entra
    assert lmi.agrupar_ferragens(purch[:1], [], fator_de={"500": 0}) == []


def test_repartir_paginas_por_artigo():
    from app.services.lista_material_integrada_export import repartir_paginas

    assert repartir_paginas(0, [], [], 66) == []
    assert repartir_paginas(60, [], [0, 30], 66) == [(0, 60)]
    # As quebras escolhidas mandam; o que não cabe reparte-se onde começa um artigo.
    assert repartir_paginas(100, [30], [0, 30, 60], 66) == [(0, 30), (30, 60), (60, 100)]
    paginas = repartir_paginas(654, [], range(0, 654, 25), 66, 64)
    assert len(paginas) == 10 and all(f - i <= 66 for i, f in paginas)
    assert paginas[0][0] == 0 and paginas[-1][1] == 654
    assert all(a[1] == b[0] for a, b in zip(paginas, paginas[1:]))


def test_pdf_por_artigo_letra_do_excel_e_folha_aproveitada(tmp_path):
    """Com espaço: tudo a 12 (o ID a 16 negrito, desde 10-12-2026); numa página cheia a letra
    desce, as linhas chegam ao fundo da folha e nenhum texto se perde."""
    from pypdf import PdfReader

    from app.services import lista_material_integrada_export as ex

    nota = "PUXADOR TIC-TAC + RASGOS IMITAR RIPADO (PAINE SANDWICH 0.8+19+0.8) E MAIS TEXTO"
    for n, letra_artigo in ((25, 13), (64, None)):     # 13 desde 15-12-2026 (era 12)
        linhas = [_linha("Teto", ncnos=(str(i),), artigo="RP_K_01") for i in range(n)]
        linhas[3]["v"]["Notas"] = nota
        destino = ex.pdf_por_artigo(tmp_path / f"{n}.pdf", lmi.nova_lista("OBRA", linhas),
                                    colunas_ocultas=["ORLA ESQ", "ORLA DIR", "ORLA CIMA", "ORLA BAIXO"])
        paginas = PdfReader(str(destino)).pages
        assert len(paginas) == 1
        letras, fundo = {}, []

        def ver(texto, _cm, tm, _fonte, tamanho):
            if texto.strip():
                letras.setdefault(texto.strip(), round(tamanho, 1))
                fundo.append(tm[5])

        corrido = " ".join(paginas[0].extract_text(visitor_text=ver).split())
        assert nota in corrido
        if letra_artigo:
            assert letras["RP_K_01"] == letra_artigo and letras["TETO"] == letra_artigo
        else:
            assert 8 <= letras["RP_K_01"] < 13 and letras["TETO"] >= 8
        assert sorted(y for y in fundo if y > 15)[0] < 45      # a última linha chega ao fundo


@pytest.mark.parametrize("material, esp, gravidade", [
    ("AGL_MLM_LINHO_CANCUN_19MM", "19.2", None),          # a mesma espessura inteira
    ("AGL_MLM_LINHO_CANCUN_19MM", "20", "info"),          # até 1 mm: a placa real
    ("MDF_STD_HPL_CARVALHO_H3359/ST32_19MM", "20.8", "info"),   # HPL nas duas faces
    ("AGL_FOLHEADO_CARVALHO_19MM", "21.5", "info"),       # folheado nas duas faces
    ("AGL_FOLHEADO_CARVALHO_19MM", "38", "aviso"),        # colagem
    ("AGL_MLM_LINHO_CANCUN_19MM", "21", "aviso"),         # sem revestimento: pode ser colagem
    ("AGL_MLM_LINHO_CANCUN_19MM", "16", "aviso"),
])
def test_revisor_espessura_ate_1mm_ou_revestida_so_informa(material, esp, gravidade):
    # O Paulo, 05-12-2026: um folheado ou HPL de 19 mm tem 20.6 a 21.5 mm na prática.
    v = {c: "" for c in lmi.COLUNAS if c not in lmi.CALCULADAS}
    v.update({"Descricao": "Porta", "Material": material, "Esp": esp, "Comp.": "700",
              "Larg.": "400", "Qt.": "1"})
    lista = lmi.nova_lista("OBRA", [{"chave": "ncno:1", "v": v}], ordem=lmi.ORDEM_PADRAO)
    avisos = [a for a in lmi.rever(lista) if a.regra == "espessura"]
    assert [a.gravidade for a in avisos] == ([gravidade] if gravidade else [])


def test_revisor_avisa_do_cam_das_maquinas():
    v = {c: "" for c in lmi.COLUNAS if c not in lmi.CALCULADAS}
    v.update({"Descricao": "Teto", "Material": "AGL_19MM", "Esp": "19", "Comp.": "700",
              "Larg.": "400", "Qt.": "1"})
    lista = lmi.nova_lista("OBRA", [{"chave": "ncno:1", "v": v}], ordem=lmi.ORDEM_PADRAO)
    lista["avisos_maquinas"] = ["LE_H600: o CAM desta máquina não foi gerado (nenhuma peça)."]
    (aviso,) = [a for a in lmi.rever(lista) if a.regra == "maquinas"]
    assert aviso.gravidade == "aviso" and "LE_H600" in aviso.texto


CATALOGO_WS = [
    {"Codigo": "MDF_MR_MLM_BRANCO_B3822/MA_10MM", "Material": "BRANCO", "Comprimento": 2800,
     "Largura": 2070, "Espessura": 10, "Disponivel": 3},
    {"Codigo": "MDF_MR_MLM_BRANCO_B3822/MA_10MM", "Material": "BRANCO", "Comprimento": 1230,
     "Largura": 444, "Espessura": 10, "Disponivel": 1},
    {"Codigo": "MDF_MR_MLM_BRANCO_B3822/MA_25MM", "Material": "BRANCO", "Comprimento": 2800,
     "Largura": 2070, "Espessura": 25, "Disponivel": 2},
    {"Codigo": "AGL_MLM_LINHO_CANCUN_19MM", "Material": "LINHO", "Comprimento": 2850,
     "Largura": 2100, "Espessura": 19, "Disponivel": 9},
]


def test_placas_do_woodstore_por_codigo_com_sugestoes_primeiro():
    # O Paulo, 05-12-2026: o nome do iMos tem uma gralha (B3022 em vez de B3822).
    placas = lmi.placas_do_woodstore(CATALOGO_WS, "MDF_MR_MLM_BRANCO_B3022/MA_25MM")
    assert placas[0]["codigo"] == "MDF_MR_MLM_BRANCO_B3822/MA_25MM" and placas[0]["parecenca"] > 0
    dez = next(p for p in placas if p["codigo"].endswith("MA_10MM"))
    assert (dez["comp"], dez["larg"], dez["disponivel"]) == (2800, 2070, 4)   # juntas
    assert lmi.placas_do_woodstore(CATALOGO_WS, "AGL_MLM_LINHO_CANCUN_19MM")[0]["igual"]


def test_termo_para_procurar_no_woodstore():
    assert lmi.termo_woodstore("MDF_MR_MLM_BRANCO_B3822/MA_10MM") == "B3822"
    assert lmi.termo_woodstore("AGL_MLM_LINHO_CANCUN_19MM") == "LINHO CANCUN"


def test_trocar_material_em_todas_ou_nas_escolhidas():
    lista = lmi.nova_lista("OBRA", [
        _linha("Porta", mat="MDF_MR_MLM_BRANCO_B3022/MA_25MM", ncnos=("1",)),
        _linha("Porta", mat="MDF_MR_MLM_BRANCO_B3022/MA_25MM", ncnos=("2",)),
        _linha("Teto", mat="AGL_16MM", ncnos=("3",)),
    ])
    novo = "MDF_MR_MLM_BRANCO_B3822/MA_25MM"
    primeira = lista["linhas"][0]["id"]
    assert lmi.trocar_material(lista, "MDF_MR_MLM_BRANCO_B3022/MA_25MM", novo, [primeira]) == 1
    assert lmi.trocar_material(lista, "MDF_MR_MLM_BRANCO_B3022/MA_25MM", novo) == 1
    assert [l["v"]["Material"] for l in lista["linhas"]] == [novo, novo, "AGL_16MM"]
    assert "Material" in lmi.linhas_editadas(lista["linhas"][0])   # fica a amarelo
    assert lista["historico"][-1]["o_que"].startswith("Material trocado pelo do Woodstore")
