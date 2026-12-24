"""A regra do nome das placas e a comparação entre sistemas."""

from __future__ import annotations

import pytest

from app.domain import placas_nomes as pn
from app.domain.placas_nomes import Placa


@pytest.mark.parametrize(("placa", "desc1", "nome"), [
    (Placa("AGL", False, "MLM", "CARVALHO", "H1180", "ST37", 19),
     "AGL_MLM_CARVALHO_H1180/ST37_19MM", "AGL_MLM_CARV_H1180ST37_19MM"),
    (Placa("AGL", True, "MLM", "Cinza", "l166", "sc", 16),
     "AGL_MR_MLM_CINZA_L166/SC_16MM", "AGL_MR_MLM_CINZ_L166SC_16MM"),
    (Placa("AGL", False, "MLM", "CARVALHO", "84V", "", 19),
     "AGL_MLM_CARVALHO_84V_19MM", "AGL_MLM_CARV_84V_19MM"),
    (Placa("MDF", False, "FOLH", "CARVALHO", "US", "ALD/B", 8),
     "MDF_FOLH_CARVALHO_US_ALD/B_08MM", "MDF_FOLH_CARV_USALDB_08MM"),
    (Placa("MDF", True, "CRU", "", "", "", 19), "MDF_MR_CRU_19MM", "MDF_MR_CRU_19MM"),
    (Placa("AGL", False, "CRU", "BRANCO", "X1", "", 19), "AGL_STD_CRU_19MM", "AGL_STD_CRU_19MM"),
    (Placa("CTP", False, "HPL", "BRANCO", "B004", "FA", 19.6),
     "CONTRAPLACADO_HPL_BRANCO_B004/FA_19.6MM", "CTP_HPL_BRAN_B004FA_19MM"),
    (Placa("AGL", False, "MLM", "BRANCO", "0101", "", 19, "POLYREY"),
     "AGL_MLM_BRANCO_PY0101_19MM", "AGL_MLM_BRAN_PY0101_19MM"),
])
def test_regra_do_nome(placa, desc1, nome) -> None:
    assert (pn.descricao_1(placa), pn.nome_organizer(placa)) == (desc1, nome)
    assert pn.problemas_do_nome(nome, desc1, "TEXTO") == []


@pytest.mark.parametrize("outro", [
    "AGL_MLM_CARVALHO_HALIFAX_H1180/ST37_19MM",
    "AGL_MLM_CARVALH_H1180ST37_19MM",
    "AGL MLM CARVALHO HALIFAX H1180/ST37 2800X2070X19            ",
    "agl mlm carvalho h1180 st37 19 mm",
])
def test_a_mesma_placa_com_outros_nomes(outro) -> None:
    assert pn.chave_da_placa(outro) == pn.chave_da_placa("AGL_MLM_CARVALHO_H1180/ST37_19MM")


@pytest.mark.parametrize(("outro", "motivo"), [
    ("AGL_MLM_CARVALHO_H1180/ST37_08MM", "outra espessura"),
    ("AGL_MR_MLM_CARVALHO_H1180/ST37_19MM", "standard / hidrófugo"),
    ("AGL_MLM_CARVALHO_H1180/ST12_19MM", "outro acabamento"),
    ("MDF_MLM_CARVALHO_H1180/ST37_19MM", "outro substrato"),
])
def test_placas_parecidas_dizem_porque(outro, motivo) -> None:
    a, b = pn.chave_da_placa("AGL_MLM_CARVALHO_H1180/ST37_19MM"), pn.chave_da_placa(outro)
    assert a != b
    assert pn.mesma_cor(a, b)
    assert pn.diferencas(a, b) == [motivo]


def test_hidrofugo_e_folheado_sao_sinonimos() -> None:
    assert pn.chave_da_placa("MDF_HIDROFUGO_FOLHEADO_CARVALHO_US_A/B_19MM") == \
        pn.chave_da_placa("MDF MR FOLH CARVALHO US A/B 2800X2070X19")


def test_sem_referencia_compara_as_palavras() -> None:
    a = pn.chave_da_placa("AGL_MLM_CARVALHO_84V_19MM")
    assert a == pn.chave_da_placa("AGL MLM CARVALHO 84V 2800X2070X19")
    assert not pn.mesma_cor(a, pn.chave_da_placa("AGL_MLM_CARVALHO_85V_19MM"))
    crua, outra = pn.chave_da_placa("AGL_CRU_19MM"), pn.chave_da_placa("MDF_CRU_19MM")
    assert not pn.mesma_cor(crua, outra)


@pytest.mark.parametrize(("a", "b"), [
    ("AGL_TERM_BEGE_B116/SILK_19.6MM", "AGL_TERM_BEGE_B116/TOUCH_19.6MM"),
    ("AGL_IGN_MLM_NOGUEIRA_H3734/ST9_19MM", "AGL_MLM_NOGUEIRA_H3734/ST9_19MM"),
    ("MDF_MR_MLM_BRANCO_B3822/MA_12+12MM", "MDF_MR_MLM_BRANCO_B3822/MA_12MM"),
])
def test_nao_confunde_placas_diferentes(a, b) -> None:
    """Casos reais do Woodstore."""
    assert pn.chave_da_placa(a) != pn.chave_da_placa(b)


def test_sem_espessura_nao_ha_chave() -> None:
    assert pn.chave_da_placa("AGL_MLM_CARVALHO") is None
    assert pn.ler_placa("") is None


@pytest.mark.parametrize("codigo", [
    "AGL_MR_MLM_CINZA_L166/SC_16MM", "MDF_FOLH_CARVALHO_US_ALD/B_19MM",
    "AGL_MLM_CARVALHO_84V_19MM", "AGL_MLM_LINHO_CANCUN_12MM", "MDF_MR_CRU_19MM", "CONTRAPLACADO_HPL_BRANCO_B004/FA_19.6MM",
])
def test_ler_e_voltar_a_escrever(codigo) -> None:
    assert pn.descricao_1(pn.ler_placa(codigo)) == codigo


def test_nome_comercial_sai_da_descricao_1_e_fica_na_2() -> None:
    codigo = "AGL_MLM_PINHO_ALAND_H3430/ST22_19MM"
    assert pn.descricao_1(pn.ler_placa(codigo)) == "AGL_MLM_PINHO_H3430/ST22_19MM"
    assert pn.descricao_2(codigo, "Egger") == "PINHO ALAND EGGER 19MM"
    assert pn.descricao_phc(codigo, 2800, 2070) == "AGL MLM PINHO ALAND H3430/ST22 2800X2070X19"


def test_descricao_2_cabe_sempre() -> None:
    texto = pn.descricao_2("AGL_MR_MLM_LIGHT_MEDITERRANEAN_M3861/SMA_19MM", "SONAE")
    assert len(texto) <= pn.MAX_DESCRICAO_2
    assert pn.descricao_2("MDF_MR_CRU_19MM") == "MDF CRU HIDROFUGO 19MM"


def test_problemas_do_nome() -> None:
    problemas = pn.problemas_do_nome("A" * 31, "AÇO 19MM", "")
    assert any("31 caracteres" in p for p in problemas)
    assert any("Descrição 1: só letras" in p for p in problemas)
    assert any("Descrição 2: falta" in p for p in problemas)


def test_fabricantes() -> None:
    assert pn.fabricante_provavel("h1180") == "EGGER"
    assert pn.fabricante_provavel("L166") == "SONAE"
    assert pn.fabricante_provavel("84V") == ""
    assert pn.fabricante_normalizado("SONNAE") == pn.fabricante_normalizado("sonae") == "SONAE"
