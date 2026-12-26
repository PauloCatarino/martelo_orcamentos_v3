"""Auditoria 26-12-2026, achado 16: o nome do cliente no nome da pasta.

Duas garantias:

1. Os nomes «normais» continuam a dar EXATAMENTE o que davam (as pastas dos
   orçamentos que já existem foram criadas com esse nome).
2. Os caracteres que o Windows não aceita num nome de pasta deixam de passar.
"""

from __future__ import annotations

import pytest

from app.domain.clientes_simplex import validar_simplex
from app.domain.export_paths import nome_pasta_orcamento, simplificar_cliente

# Resultado fixado ANTES da correção (maiúsculas + espaços trocados por «_»).
NOMES_NORMAIS = [
    ("MÓVEIS J.F. VIVA", "MÓVEIS_J.F._VIVA"),
    ("JF_VIVA", "JF_VIVA"),
    ("Casa & Jardim Lda", "CASA_&_JARDIM_LDA"),
    ("João São-Pedro", "JOÃO_SÃO-PEDRO"),
    ("WERNAGEN", "WERNAGEN"),
    ("A48 - SISTEMAS DE SEGURANÇA LDA", "A48_-_SISTEMAS_DE_SEGURANÇA_LDA"),
    ("Linhas Direitas", "LINHAS_DIREITAS"),
    ("RIOCRIATIVO", "RIOCRIATIVO"),
    ("Maria do Carmo", "MARIA_DO_CARMO"),
    ("3D Cozinhas, Lda", "3D_COZINHAS,_LDA"),
    ("O'Neill Interiores", "O'NEILL_INTERIORES"),
    ("Arq. Ana (Porto)", "ARQ._ANA_(PORTO)"),
    ("Móveis+Design", "MÓVEIS+DESIGN"),
    ("  jf viva  ", "JF_VIVA"),
    ("Hotel D. Luís 2", "HOTEL_D._LUÍS_2"),
    ("A  B", "A__B"),
]


@pytest.mark.parametrize(("nome", "esperado"), NOMES_NORMAIS)
def test_nomes_normais_dao_o_mesmo_de_sempre(nome: str, esperado: str) -> None:
    assert simplificar_cliente(nome, None) == esperado
    assert simplificar_cliente(None, nome) == esperado
    assert nome_pasta_orcamento("260655", nome, None) == f"260655_{esperado}"


@pytest.mark.parametrize(
    ("nome", "esperado"),
    [
        ('Casa "Nova"', "CASA__NOVA"),
        ("a<b>c:d|e?f*g", "A_B_C_D_E_F_G"),
        ("linha1\nlinha2\tfim", "LINHA1_LINHA2_FIM"),
        ("a/b", "A_B"),
        ("a\\b", "A_B"),
        ("..\\..\\fora", "FORA"),
        # O Windows corta sozinho o ponto final: a pasta no disco é a mesma.
        ("Casa & Jardim Lda.", "CASA_&_JARDIM_LDA"),
        ("///", "CLIENTE"),
        (" . ", "CLIENTE"),
    ],
)
def test_caracteres_proibidos_nao_chegam_ao_nome_da_pasta(
    nome: str, esperado: str
) -> None:
    assert simplificar_cliente(nome, None) == esperado


def test_a_pasta_cria_se_mesmo_no_disco(tmp_path) -> None:
    for nome in ('Casa "Nova"', "a<b>c:d|e?f*g", "x\ty\nz", "a/b", "..\\..\\fora"):
        pasta = tmp_path / nome_pasta_orcamento("260001", nome, None)
        pasta.mkdir()
        # Fica dentro da pasta do ano e leva o número do orçamento.
        assert pasta.parent == tmp_path
        assert pasta.name.startswith("260001_")
        pasta.rmdir()


def test_validar_simplex_avisa_dos_caracteres_proibidos() -> None:
    assert validar_simplex("JF_VIVA") is None
    assert validar_simplex("J.F. & VIVA-2") is None
    for mau in ("A/B", "A\\B", 'A"B', "A:B", "A*B", "A?B", "A<B", "A>B", "A|B", "A\tB"):
        erro = validar_simplex(mau, nome_cliente="Cliente X")
        assert erro is not None, mau
        assert "PHC" in erro
