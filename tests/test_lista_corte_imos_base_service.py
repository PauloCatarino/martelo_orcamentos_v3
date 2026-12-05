"""Lista de corte lida da base do iMos (ensaio em paralelo com o CSV do .cfg)."""

from __future__ import annotations

import pytest

from app.services import lista_corte_imos_base_service as svc


def _peca(pid, nome, *, cnt=1, mat="AGL_19MM", grid=0, comp=500, larg=300, esp=19.2,
          info1="", pos="RP_01.10001", ispec=0, matid=None, mpe=0, pai=0):
    return {
        "ID": pid, "CNT": cnt, "NAME1": nome, "MATID": matid if matid is not None else mat,
        "MATNAME": mat, "MATGRID": grid, "CLENG": comp, "CWIDTH": larg, "CTHK": esp,
        "INFO1": info1, "PARTPOSSTR": pos, "ISPEC": ispec, "MPE_TYPE": mpe, "PARENT_ID": pai,
    }


def _dados(**kw):
    """Obra com o RP_01 (piso R/C) e um gaveteiro dentro (sub-artigo, «Name» = o ID)."""
    base = dict(
        nome="TESTE",
        cabecalho={"ARTICLENO": "1608", "CLIENT": "CLIENTE_X", "CUSTOMER": ""},
        grupos=[
            {"ID": 100, "TYP": 2, "ARTID": 0, "ASSID": 0, "NAME": "RP_01"},
            {"ID": 101, "TYP": 3, "ARTID": 100, "ASSID": 0, "NAME": "Corpo"},
            {"ID": 200, "TYP": 2, "ARTID": 0, "ASSID": 101, "NAME": "BL_GVT"},
            {"ID": 201, "TYP": 3, "ARTID": 200, "ASSID": 0, "NAME": "Gaveta"},
            {"ID": 1, "TYP": 4, "ARTID": 0, "ASSID": 101, "NAME": "Lateral"},
            {"ID": 2, "TYP": 4, "ARTID": 0, "ASSID": 201, "NAME": "Frente"},
        ],
        artigos=[
            {"ID": 100, "GROUPNAME": "RP_01", "CPID": "R/C", "BOMFACTOR": 1},
            {"ID": 200, "GROUPNAME": "BL_GVT", "CPID": "200", "BOMFACTOR": 1},
        ],
        pecas=[_peca(1, "Lateral"), _peca(2, "Frente de gaveta", comp=160, larg=870)],
        orlas=[],
        programas=[],
    )
    base.update(kw)
    return svc.DadosObraImos(**base)


def _por_descricao(linhas):
    return {l.valor("Descricao"): l for l in linhas}


def test_sub_artigo_leva_o_piso_do_artigo_principal():
    linhas = _por_descricao(svc.montar_lista(_dados()))
    frente = linhas["Frente de gaveta"]
    assert frente.valor("Artigo/SubArtigo") == "BL_GVT"
    assert frente.valor("ArtigoNome") == "RP_01"
    # O «Name» do gaveteiro é o número dele (como o 49187 da APAGAR_14): o piso é o do RP.
    assert frente.valor(svc.DESCRICAO_ARTIGO) == "R/C"
    lateral = linhas["Lateral"]
    assert lateral.valor("Artigo/SubArtigo") == "RP_01"
    assert lateral.valor(svc.DESCRICAO_ARTIGO) == "R/C"
    assert lateral.valor("RP") == "RP_01"


def test_artigo_pendurado_pelo_artid_tambem_sobe_ao_principal():
    # Obra 1608_03: o sub-artigo «AT» liga ao AT_APT2_17 pelo ARTID, não pelo ASSID.
    dados = _dados(
        grupos=[
            {"ID": 100, "TYP": 2, "ARTID": 0, "ASSID": 0, "NAME": "RP_01"},
            {"ID": 200, "TYP": 2, "ARTID": 100, "ASSID": 0, "NAME": "AT"},
            {"ID": 201, "TYP": 3, "ARTID": 200, "ASSID": 0, "NAME": "Lateral"},
            {"ID": 1, "TYP": 4, "ARTID": 0, "ASSID": 201, "NAME": "Lateral"},
        ],
        artigos=[
            {"ID": 100, "GROUPNAME": "RP_01", "CPID": ".", "BOMFACTOR": 2},
            {"ID": 200, "GROUPNAME": "AT", "CPID": "200", "BOMFACTOR": 1},
        ],
        pecas=[_peca(1, "Lateral", cnt=1)],
    )
    (linha,) = svc.montar_lista(dados)
    assert linha.valor("ArtigoNome") == "RP_01"
    assert linha.valor("Artigo/SubArtigo") == "AT"
    assert linha.qt == 2  # a quantidade do artigo principal multiplica
    assert linha.valor(svc.DESCRICAO_ARTIGO) == ""  # "." não é piso


def test_artigo_com_quantidade_zero_da_linha_com_qt_zero():
    dados = _dados(artigos=[
        {"ID": 100, "GROUPNAME": "RP_01", "CPID": "R/C", "BOMFACTOR": 0},
        {"ID": 200, "GROUPNAME": "BL_GVT", "CPID": "200", "BOMFACTOR": 1},
    ])
    linhas = svc.montar_lista(dados)
    assert [l.valor("Qt.") for l in linhas] == ["0", "0"]


def test_peca_sem_material_fica_de_fora():
    dados = _dados(pecas=[_peca(1, "Lateral"), _peca(2, "Teto", mat="", matid="")])
    assert [l.valor("Descricao") for l in svc.montar_lista(dados)] == ["Lateral"]


def test_colunas_do_iMos():
    dados = _dados(
        pecas=[_peca(1, "Lateral", grid=2, comp=2225.8, larg=530, esp=19.2, info1="Rasgo",
                     ispec=2)],
        orlas=[
            {"ID": 1, "PRFNO": 1, "PRFNAME": "PVC_1.0", "PTYPE": "N"},
            {"ID": 1, "PRFNO": 2, "PRFNAME": "PVC_0.4_B", "PTYPE": "N"},
            {"ID": 1, "PRFNO": 3, "PRFNAME": "PVC_0.4_D", "PTYPE": "N"},
            {"ID": 1, "PRFNO": 4, "PRFNAME": "PVC_0.4_C", "PTYPE": "N"},
            {"ID": 1, "PRFNO": 5, "PRFNAME": "RECORTE", "PTYPE": "I"},
        ],
    )
    (linha,) = svc.montar_lista(dados)
    assert [linha.valor(c) for c in svc.COLUNAS_IMOS] == [
        "Lateral", "AGL_19MM", "2225.8", "530.0", "19.2", "1", "1",
        "PVC_1.0", "PVC_0.4_D", "PVC_0.4_C", "PVC_0.4_B", "", "",
        "1608", "CLIENTE_X", "RP_01", "Rasgo + CAM NAO ATRIBUIDO OU NAO CORRETO",
    ]
    assert linha.valor("ISPEC") == "2"
    assert linha.valor("Artigo") == "RP_01_R/C"
    assert linha.valor("Posicao") == "RP_01"


def test_saem_as_cinco_colunas_que_ninguem_usava():
    assert svc.COLUNAS_TIRADAS == ("Notas_1", "Cliente_Final", "CNC", "ABD", "BHT")
    assert not set(svc.COLUNAS_TIRADAS) & set(svc.COLUNAS_CSV)
    assert svc.COLUNAS_IMOS[-2:] == ("RP", "Notas")


@pytest.mark.parametrize("nome, sub, desc, esperado", [
    # Os casos do Excel da obra 1957_01_26 (editado pelo Paulo a 19-11-2026).
    ("RP_A_01", "RP_A_01", "MENINA", "RP_A_01_MENINA"),
    ("RP_A_01", "GV1", "MENINA", "RP_A_01_GV1_MENINA"),
    ("TRIANGULO", "TRIANGULO", "PECA_3LADOS", "TRIANGULO_PECA_3LADOS"),
    ("Peça de contorno", "Peça de contorno", "HEXAGUNO", "Peça de contorno_HEXAGUNO"),
    ("RP_01", "", "", "RP_01"),
    ("RP_01", "BL_GVT", "", "RP_01_BL_GVT"),
])
def test_artigo_composto(nome, sub, desc, esperado):
    assert svc.artigo_composto(nome, sub, desc) == esperado


def test_coluna_artigo_da_lista():
    linhas = _por_descricao(svc.montar_lista(_dados()))
    assert linhas["Lateral"].valor("Artigo") == "RP_01_R/C"
    assert linhas["Frente de gaveta"].valor("Artigo") == "RP_01_BL_GVT_R/C"
    # O RP continua lá, para a macro corrigir os rasgos por posição.
    assert linhas["Frente de gaveta"].valor("RP") == "RP_01"


def _frente_u(cut_mae=True, nome_mae="Frente de gaveta"):
    """Como a APAGAR_02: a mãe sem material e três filhas com material."""
    pecas = [
        _peca(10, nome_mae, mat="", matid="", comp=194, larg=796, mpe=1,
              info1="CNC-Recorte-> União 3 Peças", pos="GAVETA_U.10466"),
        _peca(11, "Frente de gaveta", comp=194, larg=60, pai=10, pos="GAVETA_U.10466.1"),
        _peca(12, "Frente de gaveta", comp=194, larg=60, pai=10, pos="GAVETA_U.10466.2"),
        _peca(13, "Frente de gaveta", comp=60, larg=676, pai=10, pos="GAVETA_U.10466.3"),
    ]
    if not cut_mae:  # o SELECT só traz a mãe com «Peça na lista de corte»
        pecas = pecas[1:]
    return _dados(
        pecas=pecas,
        orlas=[{"ID": i, "PRFNO": n, "PRFNAME": "PVC_1.0", "PTYPE": "O"}
               for i in (10, 11, 12, 13) for n in (1, 2, 3, 4)],
        programas=[
            {"PARTID": 10, "PROGRAMID": "p", "SEQUENCENUM": 1, "ATTRIBUTE": "ncnum", "ATTRVALUE": "10466"},
            {"PARTID": 10, "PROGRAMID": "p", "SEQUENCENUM": 1, "ATTRIBUTE": "machine", "ATTRVALUE": "LE_CNC"},
        ],
    )


def test_frente_u_sai_a_mae_sem_material_e_as_filhas():
    linhas = svc.montar_lista(_frente_u())
    (mae,) = [l for l in linhas if l.mae]
    assert mae.valor("Descricao") == "Frente Gaveta |U|"
    assert mae.valor("Material") == ""
    assert (mae.valor("Comp."), mae.valor("Larg."), mae.valor("Qt.")) == ("194.0", "796.0", "1")
    assert mae.valor("Notas") == "CNC-Recorte-> União 3 Peças"
    assert mae.valor("CNC_1") == "10466"
    # As orlas ficam nas filhas (senão o ResumoOrlas contava-as duas vezes).
    assert all(mae.valor(c) == "" for c in svc.ORLAS.values())
    filhas = [l for l in linhas if not l.mae]
    assert sum(l.qt for l in filhas) == 3
    assert all(l.valor("Material") == "AGL_19MM" for l in filhas)


def test_mae_sem_peca_na_lista_de_corte_nao_sai():
    linhas = svc.montar_lista(_frente_u(cut_mae=False))
    assert not any(l.mae for l in linhas)
    assert len(linhas) == 2  # as filhas: 194x60 (2) e 60x676 (1)


def test_outras_maes_continuam_de_fora():
    # Na base há milhares de mães com CUT_FLAG ligado (prateleiras amovíveis, fundos em L...).
    linhas = svc.montar_lista(_frente_u(nome_mae="Prateleira amovível"))
    assert not any(l.mae for l in linhas)


def test_mae_nao_entra_na_comparacao_com_o_cfg(tmp_path):
    linhas = svc.montar_lista(_frente_u())
    lidas = [r for r in svc.ler_csv(svc.escrever_csv(linhas, tmp_path / "l.csv"))
             if r["Material"]]  # o .cfg nunca exporta a mãe
    comp = svc.comparar_com_csv_imos(linhas, lidas)
    assert comp.iguais and comp.linhas_base == len(lidas)


def test_aviso_das_pecas_nao_retangulares_sem_cam():
    dados = _dados(
        pecas=[_peca(1, "Teto", ispec=1, comp=600, larg=500), _peca(2, "Topo", ispec=2),
               _peca(3, "Lateral"), _peca(4, "Fundo", ispec=2)],
        grupos=[{"ID": 100, "TYP": 2, "ARTID": 0, "ASSID": 0, "NAME": "RP_01"}]
        + [{"ID": i, "TYP": 4, "ARTID": 0, "ASSID": 100, "NAME": "x"} for i in (1, 2, 3, 4)],
        programas=[
            {"PARTID": 4, "PROGRAMID": "p", "SEQUENCENUM": 1, "ATTRIBUTE": "ncnum", "ATTRVALUE": "10050"},
        ],
    )
    avisos = svc.pecas_forma_sem_cam(svc.montar_lista(dados))
    assert len(avisos) == 3  # o Fundo tem CAM mas não tem arestas de recorte
    assert any(a.startswith("Teto (600.0 x 500.0") and "4 lados, não retangular" in a
               and "sem programa CAM" in a for a in avisos)
    assert any(a.startswith("Topo") and "mais de 4 lados" in a for a in avisos)


def _aresta(pid, n, comp, perfil="FRESAR_RECORTES_VARADO", prfb="32", ptype="O"):
    return {"ID": pid, "PRFNO": n, "PRFNAME": "CNC_FRESAR", "PRFID": perfil,
            "PRFB": prfb, "PRFLEN": comp, "PTYPE": ptype}


def _teto(arestas, com_cam=True):
    """Como o Teto do TRIANGULO (obra 1957_01_26): trapézio de 600 x 500."""
    return _dados(
        pecas=[_peca(1, "Teto", ispec=1, comp=599.9, larg=499.96)],
        grupos=[{"ID": 100, "TYP": 2, "ARTID": 0, "ASSID": 0, "NAME": "TRIANGULO"},
                {"ID": 1, "TYP": 4, "ARTID": 0, "ASSID": 100, "NAME": "x"}],
        orlas=arestas,
        programas=[{"PARTID": 1, "PROGRAMID": "p", "SEQUENCENUM": 1,
                    "ATTRIBUTE": "ncnum", "ATTRVALUE": "10012"}] if com_cam else [],
    )


MEDIDAS_TETO = (600, 500, 648.5153, 253.886)


def test_forma_so_os_lados_que_nao_sao_retos_precisam_do_perfil():
    # Lados retos (600 e 500) sem perfil: a serra corta-os. O de 648.5 tem o perfil.
    arestas = [_aresta(1, 1, 600, "PRF_00", "12"), _aresta(1, 2, 500, "PRF_00", "12"),
               _aresta(1, 3, 648.5153), _aresta(1, 4, 253.886)]
    assert svc.pecas_forma_sem_cam(svc.montar_lista(_teto(arestas))) == []


def test_forma_com_cam_so_de_furos_avisa_das_arestas_sem_perfil():
    # O Teto como está na 1957 a 19-11: só a aresta 2 (500) com o perfil.
    arestas = [_aresta(1, n, m, "PRF_00", "12") for n, m in enumerate(MEDIDAS_TETO, 1)]
    arestas[1] = _aresta(1, 2, 500)
    (aviso,) = svc.pecas_forma_sem_cam(svc.montar_lista(_teto(arestas)))
    assert "sem programa CAM" not in aviso
    # A 1 (600) é um lado inteiro: não entra. A 4 (253.9) é reta mas mais curta: entra.
    assert "aresta(s) 3 (648.5 mm), 4 (253.9 mm) não é(são) lado(s) inteiro(s)" in aviso


@pytest.mark.parametrize("perfil", svc.PERFIS_RECORTE)
def test_todos_os_perfis_de_recorte_contam(perfil):
    arestas = [_aresta(1, 1, 600, "PRF_00", "12"), _aresta(1, 2, 500, "PRF_00", "12"),
               _aresta(1, 3, 648.5153, perfil), _aresta(1, 4, 253.886, perfil)]
    assert svc.pecas_forma_sem_cam(svc.montar_lista(_teto(arestas))) == []


def test_forma_com_perfil_mas_orla_antes_do_cnc_avisa():
    arestas = [_aresta(1, 1, 600, prfb="12"), _aresta(1, 2, 500, "PRF_00", "12"),
               _aresta(1, 3, 648.5153, prfb="11"), _aresta(1, 4, 253.886)]
    (aviso,) = svc.pecas_forma_sem_cam(svc.montar_lista(_teto(arestas)))
    assert "não é(são) lado(s) inteiro(s)" not in aviso
    assert "aresta(s) 1 (600.0 mm), 3 (648.5 mm) com perfil de recorte mas sem «Orla depois de CNC»" in aviso


def test_forma_sem_cam_e_sem_perfil_diz_as_duas_coisas():
    arestas = [_aresta(1, n, m, "PRF_00", "12") for n, m in enumerate(MEDIDAS_TETO, 1)]
    (aviso,) = svc.pecas_forma_sem_cam(svc.montar_lista(_teto(arestas, com_cam=False)))
    assert "sem programa CAM" in aviso and "perfil de recorte" in aviso


def test_perfis_interiores_nao_contam():
    arestas = [_aresta(1, 1, 600, "PRF_00", "12"), _aresta(1, 2, 500, "PRF_00", "12"),
               _aresta(1, 3, 648.5153), _aresta(1, 4, 253.886),
               _aresta(1, 9, 100, "RASGO", "11", "I")]
    assert svc.pecas_forma_sem_cam(svc.montar_lista(_teto(arestas))) == []


def test_peca_retangular_nao_e_vista():
    arestas = [_aresta(1, n, m, "PRF_00", "12") for n, m in enumerate(MEDIDAS_TETO, 1)]
    dados = _teto(arestas, com_cam=False)
    dados.pecas[0]["ISPEC"] = 0
    assert svc.pecas_forma_sem_cam(svc.montar_lista(dados)) == []


def test_programas_cnc_sem_dummy_nem_espelhados():
    def prog(pid, seq, maq, nc, espelho="no"):
        return [
            {"PARTID": 1, "PROGRAMID": pid, "SEQUENCENUM": seq, "ATTRIBUTE": "machine", "ATTRVALUE": maq},
            {"PARTID": 1, "PROGRAMID": pid, "SEQUENCENUM": seq, "ATTRIBUTE": "ncnum", "ATTRVALUE": nc},
            {"PARTID": 1, "PROGRAMID": pid, "SEQUENCENUM": seq, "ATTRIBUTE": "mirrored", "ATTRVALUE": espelho},
        ]
    programas = (
        prog("a", 1, "Dummy_ABD", "10050_01") + prog("b", 1, "LE_CNC", "10050")
        + prog("c", 1, "LE_BHT_500_V1", "10050M", espelho="yes")
        + prog("d", 2, "LE_ABD", "10050") + prog("e", 3, "LE_ABD", "10050_2")
    )
    (linha,) = svc.montar_lista(_dados(pecas=[_peca(1, "Fundo")], programas=programas))
    assert (linha.valor("CNC_1"), linha.valor("CNC_2")) == ("10050", "10050_2")


def test_junta_pecas_iguais_e_separa_notas_diferentes():
    dados = _dados(pecas=[
        _peca(1, "Lateral"), _peca(2, "Lateral"), _peca(3, "Lateral", info1="Rasgo 'Tupia'"),
    ], grupos=[
        {"ID": 100, "TYP": 2, "ARTID": 0, "ASSID": 0, "NAME": "RP_01"},
        {"ID": 101, "TYP": 3, "ARTID": 100, "ASSID": 0, "NAME": "Corpo"},
        {"ID": 1, "TYP": 4, "ARTID": 0, "ASSID": 101, "NAME": "Lateral"},
        {"ID": 2, "TYP": 4, "ARTID": 0, "ASSID": 101, "NAME": "Lateral"},
        {"ID": 3, "TYP": 4, "ARTID": 0, "ASSID": 101, "NAME": "Lateral"},
    ])
    linhas = svc.montar_lista(dados)
    assert sorted((l.valor("Notas"), l.qt) for l in linhas) == [("", 2), ("Rasgo 'Tupia'", 1)]


@pytest.mark.parametrize("name, esperado", [
    (".", ""), ("", ""), ("100", ""), ("RP_01", ""), ("Piso 1º", "Piso 1º"),
])
def test_o_que_conta_como_piso(name, esperado):
    dados = _dados(artigos=[
        {"ID": 100, "GROUPNAME": "RP_01", "CPID": name, "BOMFACTOR": 1},
        {"ID": 200, "GROUPNAME": "BL_GVT", "CPID": "200", "BOMFACTOR": 1},
    ])
    assert {l.valor(svc.DESCRICAO_ARTIGO) for l in svc.montar_lista(dados)} == {esperado}


def test_sem_piso_no_principal_vale_o_do_sub_artigo():
    dados = _dados(artigos=[
        {"ID": 100, "GROUPNAME": "RP_01", "CPID": ".", "BOMFACTOR": 1},
        {"ID": 200, "GROUPNAME": "BL_GVT", "CPID": "Cave", "BOMFACTOR": 1},
    ])
    linhas = _por_descricao(svc.montar_lista(dados))
    assert linhas["Frente de gaveta"].valor(svc.DESCRICAO_ARTIGO) == "Cave"
    assert linhas["Lateral"].valor(svc.DESCRICAO_ARTIGO) == ""


def test_csv_como_o_do_imos(tmp_path):
    destino = svc.escrever_csv(svc.montar_lista(_dados()), tmp_path / "x" / "lista.csv")
    bruto = destino.read_bytes()
    texto = bruto.decode("cp1252")
    linhas = texto.split("\r\n")
    assert linhas[-1] == ""  # termina com CRLF
    assert "\n" not in texto.replace("\r\n", "")
    assert linhas[0] == ";".join(svc.CABECALHO_CSV.get(c, c) for c in svc.COLUNAS_CSV) + ";"
    assert linhas[0].startswith("Descricao;Material;Comp.;Larg.;Esp;Qt.;Veio;")
    assert all(ln.count(";") == len(svc.COLUNAS_CSV) for ln in linhas[:-1])
    # As 17 primeiras colunas são as do CSV do .cfg, pela mesma ordem; depois as novas.
    cab = linhas[0].split(";")
    assert cab[15] == "RP" and cab[16] == "Notas" and cab[17] == "Artigo"
    assert "BHT" not in cab and "Notas_1" not in cab
    # A 3.ª coluna nova chamava-se «Piso»: passa a «Descricao» (pedido do Paulo, 19-11-2026).
    assert cab[17:23] == ["Artigo", "Artigo/SubArtigo", "Descricao", "ArtigoNome", "ISPEC", "Posicao"]
    assert "Piso" not in cab
    lidas = svc.ler_csv(destino)
    assert {r[svc.DESCRICAO_ARTIGO] for r in lidas} == {"R/C"}


def test_ponto_e_virgula_no_texto_nao_parte_a_coluna(tmp_path):
    dados = _dados(pecas=[_peca(1, "Lateral", info1="Rasgo; furo")])
    destino = svc.escrever_csv(svc.montar_lista(dados), tmp_path / "l.csv")
    (linha,) = svc.ler_csv(destino)
    assert linha["Notas"] == "Rasgo, furo"


def test_comparacao_igual_e_diferente(tmp_path):
    linhas = svc.montar_lista(_dados())
    lidas = svc.ler_csv(svc.escrever_csv(linhas, tmp_path / "l.csv"))
    assert svc.comparar_com_csv_imos(linhas, lidas).iguais
    lidas[0]["Qt."] = "5"
    lidas[1]["Orla ESQ"] = "PVC_X"
    comp = svc.comparar_com_csv_imos(linhas, lidas)
    assert not comp.iguais
    assert any("base 1, CSV 5" in d for d in comp.diferencas)
    assert any(d.startswith("Coluna Orla ESQ") for d in comp.diferencas)


def test_comparacao_aceita_csv_do_cfg_v1_com_posicao(tmp_path):
    linhas = svc.montar_lista(_dados())
    lidas = svc.ler_csv(svc.escrever_csv(linhas, tmp_path / "l.csv"))
    for r in lidas:
        r["Posicao"] = r.pop("RP")
    assert svc.comparar_com_csv_imos(linhas, lidas).iguais


def test_ler_obra_so_faz_select_e_recusa_nomes_invalidos():
    consultas = []

    def executar(cfg, sql):
        consultas.append(sql)
        if "FROM PROADMIN" in sql:
            return [{"ID": 1, "ARTICLENO": "1", "CLIENT": "C", "CUSTOMER": "",
                     "GRAVADA": "2026-10-29 16:19:52"}]
        return []

    dados = svc.ler_obra({}, "1608_03_26_HIRONDELLES", executar=executar)
    assert dados.ultima_gravacao is not None and dados.ultima_gravacao.hour == 16
    assert all(sql.lstrip().upper().startswith("SELECT") for sql in consultas)
    assert all("N'1608_03_26_HIRONDELLES'" in sql for sql in consultas)
    with pytest.raises(ValueError):
        svc.ler_obra({}, "X'; DROP TABLE IDBGPL--", executar=executar)


def test_obra_que_nao_existe_no_imos():
    with pytest.raises(ValueError, match="Não encontrei"):
        svc.ler_obra({}, "APAGAR_99", executar=lambda cfg, sql: [])


# ---- ensaio: ficheiros na subpasta da obra --------------------------------


def test_procurar_csv_imos_prefere_o_nome_exato(tmp_path):
    pasta = tmp_path / "csv"
    pasta.mkdir()
    (pasta / "TESTE_SUBARTIGOSAPAGAR_14_Lista_Corte.csv").write_text("x")
    assert svc.procurar_csv_imos("APAGAR_14", (pasta,)).name.startswith("TESTE_")
    (pasta / "APAGAR_14_Lista_Corte.csv").write_text("x")
    assert svc.procurar_csv_imos("APAGAR_14", (pasta,)).name == "APAGAR_14_Lista_Corte.csv"
    assert svc.procurar_csv_imos("APAGAR_99", (pasta,)) is None
    assert svc.procurar_csv_imos("APAGAR_14", (tmp_path / "nao_existe",)) is None


def test_gravar_lista_base_escreve_csv_e_relatorio_na_subpasta(tmp_path):
    dados = _dados(nome="APAGAR_14")
    linhas = svc.montar_lista(dados)
    csv_imos = svc.escrever_csv(linhas, tmp_path / "cutrite" / "APAGAR_14_Lista_Corte.csv")

    ficheiros = svc.gravar_lista_base(tmp_path / "obra", dados, linhas, csv_imos=csv_imos)

    assert ficheiros.pasta == tmp_path / "obra" / svc.PASTA_LISTA_BASE
    assert ficheiros.csv.name == "APAGAR_14_Lista_Corte_Base.csv" and ficheiros.csv.is_file()
    # Na pasta principal só fica o Excel, criado depois se o utilizador quiser.
    assert [p.name for p in (tmp_path / "obra").iterdir()] == [svc.PASTA_LISTA_BASE]
    assert ficheiros.comparacao is not None and ficheiros.comparacao.iguais
    texto = ficheiros.relatorio.read_text(encoding="utf-8-sig")
    assert "IGUAIS" in texto and "APAGAR_14" in texto
    assert "IGUAIS" in ficheiros.resumo


def test_gravar_lista_base_avisa_quando_o_desenho_e_mais_recente_que_o_csv(tmp_path):
    from datetime import datetime, timedelta

    linhas = svc.montar_lista(_dados())
    csv_imos = svc.escrever_csv(linhas, tmp_path / "x.csv")
    dados = _dados(ultima_gravacao=datetime.now() + timedelta(hours=1))
    ficheiros = svc.gravar_lista_base(tmp_path / "obra", dados, linhas, csv_imos=csv_imos)
    assert "DEPOIS de o CSV ser exportado" in ficheiros.resumo


def test_resumo_do_ecra_corta_as_listas_compridas():
    texto = ["Resultado:", *(f"  - peça {n}" for n in range(39)), "Fim"]
    curto = svc._encurtar(texto)
    assert len(curto) == 9 and "e mais 33" in curto[7] and curto[-1] == "Fim"
    assert svc._encurtar(["A", "  - x"]) == ["A", "  - x"]


def test_gravar_lista_base_sem_csv_do_imos(tmp_path):
    dados = _dados()
    ficheiros = svc.gravar_lista_base(tmp_path, dados, svc.montar_lista(dados))
    assert ficheiros.comparacao is None
    assert "não houve comparação" in ficheiros.resumo


# --- Contorno das peças pelo XML do iMos (PXM_<obra>_*CADOUTPUT.xml) ---------------

def _parte_xml(pid, pontos, arestas, inicio=(0, 0), extra_seg=None):
    """Um <part> como o do iMos: o contorno (pontos finais com cid) e as arestas."""
    segs = "".join(
        f'<segment x="{x}" y="{y}" cid="{i}" sid="1" {extra_seg.get(i, "") if extra_seg else ""}/>'
        for i, (x, y) in enumerate(pontos, 1)
    )
    eds = "".join(
        f'<edge cid="{i}" name="{nome}" do="{seq}" />' for i, (nome, seq) in enumerate(arestas, 1)
    )
    return (f'<part id="{pid}" barcode="1"><description><contour x="{inicio[0]}" y="{inicio[1]}" z="0">'
            f'{segs}</contour><edges>{eds}</edges></description></part>')


def _xml(tmp_path, *partes, nome="OBRA"):
    pasta = tmp_path / "Imorder" / nome / "PXM"
    pasta.mkdir(parents=True)
    xml = pasta / f"PXM_{nome}_01_CADOUTPUT.xml"
    xml.write_text(f'<pxm><parts>{"".join(partes)}</parts></pxm>', encoding="utf-8")
    return tmp_path / "Imorder"


ANTES, DEPOIS, RECORTE = "before cnc", "after cnc", "FRESAR_RECORTES_VARADO"


def _dados_forma(pid=1, nome="OBRA"):
    return _dados(
        nome=nome,
        pecas=[_peca(pid, "Teto", ispec=1, comp=600, larg=500)],
        grupos=[{"ID": 100, "TYP": 2, "ARTID": 0, "ASSID": 0, "NAME": "RP_01"},
                {"ID": pid, "TYP": 4, "ARTID": 0, "ASSID": 100, "NAME": "x"}],
        programas=[{"PARTID": pid, "PROGRAMID": "p", "SEQUENCENUM": 1,
                    "ATTRIBUTE": "ncnum", "ATTRVALUE": "10012"}],
    )


def test_xml_teto_da_1957_so_a_aresta_inclinada_conta(tmp_path):
    # O Teto da 1957: (0,0)->(600,0)->(600,500)->(0,253.886)->(0,0). A 4 é reta e
    # está no retângulo (a serra corta-a); só a 3, inclinada, precisa do perfil.
    imorder = _xml(tmp_path, _parte_xml(
        1, [(600, 0), (600, 500), (0, 253.886), (0, 0)],
        [("PRF_00", ANTES), (RECORTE, DEPOIS), ("PRF_00", ANTES), ("PRF_00", ANTES)],
    ))
    dados = svc.juntar_formas_pxm(_dados_forma(), imorder)
    assert dados.aviso_formas == ""
    assert [a.reta_na_serra for a in dados.formas[1].arestas] == [True, True, False, True]
    (aviso,) = svc.pecas_forma_sem_cam(svc.montar_lista(dados))
    assert "aresta(s) 3 (648.5 mm) não é(são) lado(s) reto(s) da serra" in aviso
    assert "estimados" not in aviso


def test_xml_teto_com_o_perfil_na_inclinada_nao_avisa(tmp_path):
    imorder = _xml(tmp_path, _parte_xml(
        1, [(600, 0), (600, 500), (0, 253.886), (0, 0)],
        [("PRF_00", ANTES), ("PRF_00", ANTES), (RECORTE, DEPOIS), ("PRF_00", ANTES)],
    ))
    dados = svc.juntar_formas_pxm(_dados_forma(), imorder)
    assert svc.pecas_forma_sem_cam(svc.montar_lista(dados)) == []


def test_xml_peca_em_l_o_recorte_interior_precisa_do_perfil(tmp_path):
    # L de 800 x 600 com um recorte de 300 x 300: as arestas 3 e 4 são retas mas ficam
    # por dentro do retângulo (a serra não as corta); a 2 e a 5 estão em cima dele.
    pontos = [(800, 0), (800, 300), (500, 300), (500, 600), (0, 600), (0, 0)]
    imorder = _xml(tmp_path, _parte_xml(1, pontos, [("PRF_00", ANTES)] * 6))
    dados = svc.juntar_formas_pxm(_dados_forma(), imorder)
    assert [a.reta_na_serra for a in dados.formas[1].arestas] == [True, True, False, False, True, True]
    (aviso,) = svc.pecas_forma_sem_cam(svc.montar_lista(dados))
    assert "aresta(s) 3 (300.0 mm), 4 (300.0 mm) não é(são)" in aviso


def _cut_out(tmp_path, sequencia=DEPOIS):
    pontos = [(800, 0), (800, 300), (500, 300), (500, 600), (0, 600), (0, 0)]
    perfis = [("PRF_00", ANTES)] * 6
    perfis[2] = perfis[3] = (svc.PERFIL_CUT_OUT, sequencia)
    return svc.juntar_formas_pxm(_dados_forma(), _xml(tmp_path, _parte_xml(1, pontos, perfis)))


def test_cut_out_e_um_perfil_de_recorte(tmp_path):
    # 1947_01_26, Teto e Fundo do RP_N_04_RC: o artigo de cut-out recorta a peça e põe o
    # PRF_CORTE_sem_CAM, que já dá o CAM e a orla depois da CNC (o Paulo, 05-12-2026).
    dados = _cut_out(tmp_path)
    assert svc.arestas_a_corrigir(dados.formas[1]) == []
    (linha,) = svc.montar_lista(dados)
    assert svc.pecas_forma_sem_cam([linha]) == []
    assert svc.NOTA_CAM_EM_FALTA not in linha.valor("Notas")


def test_cut_out_com_a_orla_antes_do_cnc_avisa(tmp_path):
    (aviso,) = svc.pecas_forma_sem_cam(svc.montar_lista(_cut_out(tmp_path, "on cnc")))
    assert "com perfil de recorte mas sem «Orla depois de CNC»" in aviso


def test_cut_out_sem_xml_nao_avisa():
    assert svc._falhas_forma(
        [{"PRFNO": 1, "PRFLEN": 300, "PRFID": svc.PERFIL_CUT_OUT, "PRFB": "3"}], 800, 600
    ) == []


def test_xml_arco_nunca_e_lado_reto(tmp_path):
    # Um segmento com mais do que o ponto final (ex.: centro de um arco) não é reta,
    # mesmo que os pontos fiquem em cima do retângulo.
    pontos = [(600, 0), (600, 500), (0, 500), (0, 0)]
    imorder = _xml(tmp_path, _parte_xml(1, pontos, [("PRF_00", ANTES)] * 4,
                                        extra_seg={2: 'cx="500" cy="250"'}))
    dados = svc.juntar_formas_pxm(_dados_forma(), imorder)
    assert [a.reta_na_serra for a in dados.formas[1].arestas] == [True, False, True, True]


def test_xml_perfil_com_orla_antes_do_cnc_avisa(tmp_path):
    imorder = _xml(tmp_path, _parte_xml(
        1, [(600, 0), (600, 500), (0, 253.886), (0, 0)],
        [("PRF_00", ANTES), ("PRF_00", ANTES), (RECORTE, "on cnc"), ("PRF_00", ANTES)],
    ))
    dados = svc.juntar_formas_pxm(_dados_forma(), imorder)
    (aviso,) = svc.pecas_forma_sem_cam(svc.montar_lista(dados))
    assert "aresta(s) 3 (648.5 mm) com perfil de recorte mas sem «Orla depois de CNC»" in aviso


def test_sem_xml_estima_pelas_medidas_e_diz(tmp_path):
    dados = svc.juntar_formas_pxm(_dados_forma(), tmp_path / "nada")
    assert dados.formas == {} and "estimados pelas medidas" in dados.aviso_formas


def test_xml_mais_antigo_do_que_a_gravacao_nao_se_usa(tmp_path):
    import os
    from datetime import datetime
    imorder = _xml(tmp_path, _parte_xml(1, [(600, 0), (600, 500), (0, 500), (0, 0)],
                                        [("PRF_00", ANTES)] * 4))
    xml = next((imorder / "OBRA" / "PXM").glob("*.xml"))
    os.utime(xml, (datetime(2026, 11, 19, 9, 0).timestamp(),) * 2)
    dados = svc.DadosObraImos(**{**_dados_forma().__dict__,
                                 "ultima_gravacao": datetime(2026, 11, 19, 11, 0)})
    dados = svc.juntar_formas_pxm(dados, imorder)
    assert dados.formas == {} and "mais antigo" in dados.aviso_formas


def test_xml_arco_com_bulge_da_1957(tmp_path):
    # Como o Teto 7 da 1957: canto de raio 250, o arco vem com bulge 0.414 (1/4 de volta).
    pontos = [(800, 0), (800, 250), (550, 500), (0, 500), (0, 0)]
    imorder = _xml(tmp_path, _parte_xml(1, pontos, [("PRF_00", ANTES)] * 5,
                                        extra_seg={3: 'bulge="0.414213562373"'}))
    dados = svc.juntar_formas_pxm(_dados_forma(), imorder)
    arco = dados.formas[1].arestas[2]
    assert not arco.reta_na_serra
    assert round(arco.comprimento, 1) == 392.7  # pi x 250 / 2, não a corda (353.6)
    (aviso,) = svc.pecas_forma_sem_cam(svc.montar_lista(dados))
    assert "aresta(s) 3 (392.7 mm)" in aviso


def test_programa_so_na_maquina_dummy_avisa_assim():
    dados = _dados(
        pecas=[_peca(1, "Teto", ispec=3)],
        grupos=[{"ID": 100, "TYP": 2, "ARTID": 0, "ASSID": 0, "NAME": "RP_01"},
                {"ID": 1, "TYP": 4, "ARTID": 0, "ASSID": 100, "NAME": "x"}],
        programas=[
            {"PARTID": 1, "PROGRAMID": "p", "SEQUENCENUM": 1, "ATTRIBUTE": "ncnum", "ATTRVALUE": "10102_01"},
            {"PARTID": 1, "PROGRAMID": "p", "SEQUENCENUM": 1, "ATTRIBUTE": "machine", "ATTRVALUE": "Dummy_ABD"},
        ],
    )
    (aviso,) = svc.pecas_forma_sem_cam(svc.montar_lista(dados))
    assert "com arcos" in aviso
    assert "sem programa CAM numa CNC (só na máquina Dummy)" in aviso


def test_artigo_sem_nome_no_imos_fica_a_posicao():
    # O iMos põe "." no nome de um artigo novo: a coluna Artigo fica com a posição.
    assert svc.artigo_composto(".", ".", "") == ""
    dados = _dados(
        grupos=[{"ID": 100, "TYP": 2, "ARTID": 0, "ASSID": 0, "NAME": "."},
                {"ID": 1, "TYP": 4, "ARTID": 0, "ASSID": 100, "NAME": "x"}],
        artigos=[{"ID": 100, "GROUPNAME": ".", "CPID": "100", "BOMFACTOR": 1}],
        pecas=[_peca(1, "Teto", pos="7.10102")],
    )
    (linha,) = svc.montar_lista(dados)
    assert linha.valor("Artigo") == "7"


def test_nota_de_alerta_do_cam_junta_se_a_nota_do_imos(tmp_path):
    # Pedido do Paulo (19-11-2026): a peça com forma que a CNC não vai recortar leva
    # o alerta nas Notas; a nota que vem do iMos fica.
    imorder = _xml(tmp_path, _parte_xml(
        1, [(600, 0), (600, 500), (0, 253.886), (0, 0)], [("PRF_00", ANTES)] * 4,
    ))
    dados = svc.juntar_formas_pxm(_dados_forma(), imorder)
    dados.pecas[0]["INFO1"] = "Recorte a 45"
    (linha,) = svc.montar_lista(dados)
    assert linha.valor("Notas") == "Recorte a 45 + CAM NAO ATRIBUIDO OU NAO CORRETO"
    assert svc.tirar_nota_cam(linha.valor("Notas")) == "Recorte a 45"
    # Sem nota do iMos fica só o alerta.
    dados.pecas[0]["INFO1"] = ""
    (linha,) = svc.montar_lista(dados)
    assert linha.valor("Notas") == "CAM NAO ATRIBUIDO OU NAO CORRETO"


def test_peca_com_forma_certa_nao_leva_o_alerta(tmp_path):
    imorder = _xml(tmp_path, _parte_xml(
        1, [(600, 0), (600, 500), (0, 253.886), (0, 0)],
        [("PRF_00", ANTES), ("PRF_00", ANTES), (RECORTE, DEPOIS), ("PRF_00", ANTES)],
    ))
    dados = svc.juntar_formas_pxm(_dados_forma(), imorder)
    dados.pecas[0]["INFO1"] = "Recorte a 45"
    (linha,) = svc.montar_lista(dados)
    assert linha.valor("Notas") == "Recorte a 45"


def test_peca_com_forma_sem_cam_leva_o_alerta_e_a_comparacao_ignora_o(tmp_path):
    dados = _dados(pecas=[_peca(1, "Topo", ispec=2, info1="Nota iMos")])
    linhas = svc.montar_lista(dados)
    (linha,) = [l for l in linhas if l.valor("Descricao") == "Topo"]
    assert linha.valor("Notas").endswith("CAM NAO ATRIBUIDO OU NAO CORRETO")
    # O .cfg exporta a nota sem o alerta: a comparação continua igual.
    lidas = svc.ler_csv(svc.escrever_csv(linhas, tmp_path / "l.csv"))
    for r in lidas:
        r["Notas"] = svc.tirar_nota_cam(r["Notas"])
    assert svc.comparar_com_csv_imos(linhas, lidas).iguais


def _programas_maquinas(*pares):
    """Programas de uma peça: (workflow, máquina) de cada um, como no IDBCAMATTRVALUE."""
    linhas = []
    for n, (workflow, maquina) in enumerate(pares):
        for atributo, valor in (("workflow", workflow), ("machine", maquina), ("ncnum", "1")):
            linhas.append({"PARTID": 1, "PROGRAMID": f"p{n}", "SEQUENCENUM": 1,
                           "ATTRIBUTE": atributo, "ATTRVALUE": valor})
    return linhas


TODAS = [("CNC_CENTATEQ_E510", "CNC_CENTATEQ_E510"), ("LE_ABD", "LE_ABD"),
         ("LE_CNC_Encosta_Tras", "LE_CNC"), ("LE_DRILLTEQ_V310", "LE_DRILLTEQ_V310"),
         ("LE_H600", "LE_H_600")]


def test_cam_gerado_nas_maquinas_obrigatorias_nao_avisa(tmp_path):
    dados = _dados(nome="OBRA", programas=_programas_maquinas(*TODAS))
    assert svc.avisos_maquinas_cam(dados, tmp_path) == []


def test_cam_sem_uma_maquina_avisa(tmp_path):
    # O Paulo, 05-12-2026: as peças têm de se poder fazer nas máquinas assinaladas no iMos.
    dados = _dados(nome="OBRA", programas=_programas_maquinas(*TODAS[:-1], ("LE_BHT", "LE_BHT")))
    assert svc.avisos_maquinas_cam(dados, tmp_path) == [
        "LE_H600: o CAM desta máquina não foi gerado (nenhuma peça)."]


def test_cam_mais_antigo_do_que_o_desenho_avisa(tmp_path):
    import os
    from datetime import datetime

    pasta = tmp_path / "OBRA" / "PXM" / "LE_H_600" / "LE_H600"
    pasta.mkdir(parents=True)
    (pasta / "10001.mpr").write_text("[H", encoding="cp1252")
    os.utime(pasta / "10001.mpr", (datetime(2026, 12, 4, 9, 0).timestamp(),) * 2)
    dados = svc.DadosObraImos(**{**_dados(nome="OBRA", programas=_programas_maquinas(*TODAS)).__dict__,
                                 "ultima_gravacao": datetime(2026, 12, 4, 11, 0)})
    (aviso,) = svc.avisos_maquinas_cam(dados, tmp_path)
    assert aviso.startswith("LE_H600: os programas são de") and "Gere o CAM de novo" in aviso
