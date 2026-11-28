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
    assert nova["linhas"][3]["apagada"] is True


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
    lista = lmi.nova_lista("OBRA", [
        _linha("Lateral", mat="AGL_MR_MLM_CINZA_CLARO_L166/SC_16MM", orla="PVC_0.4_CINZA"),
        _linha("Tampo", mat="AGL_HPL_L166_MA_19MM", orla="PVC_0.4_CINZA", ncnos=("2",)),
        _linha("Frente", mat="AGL_HPL_L166_MA_19MM", orla="CNC_FRESAR", ncnos=("3",)),
    ])
    assert lmi.orla_combina("AGL_HPL_L166_MA_19MM", "PVC_0.4_CINZA") is False
    assert lmi.avisos_orlas(lista) == []


def test_avisos_de_orla_respeitam_streamlit_e_aceites():
    lista = lmi.nova_lista("OBRA", [_linha("Lateral", mat="AGL_MLM_B3768_19MM",
                                           orla="PVC_1.0_CARVALHO")])
    [aviso] = lmi.avisos_orlas(lista)
    assert aviso["coluna"] == "Orla ESQ" and aviso["editada"] is False
    assert lmi.avisos_orlas(lista, {("AGL_MLM_B3768_19MM", "PVC_1.0_CARVALHO")}) == []
    lista["orlas_aceites"].append(["AGL_MLM_B3768_19MM", "PVC_1.0_CARVALHO"])
    assert lmi.avisos_orlas(lista) == []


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
