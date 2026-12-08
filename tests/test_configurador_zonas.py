"""Testes da divisão linear e da árvore de zonas do configurador 3D (fase A)."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest

from app.domain.configurador_zonas import (
    DIVISOR_VIRTUAL,
    DIVISORES_POR_SENTIDO,
    HORIZONTAL,
    Caixa,
    DivisaoInvalida,
    Parte,
    Zona,
    calcular_tamanhos,
    interpretar_divisao,
    resolver_zonas,
    sem_divisao,
    zona_de_dict,
)

CASOS = json.loads((Path(__file__).parent / "configurador_zonas_casos.json").read_text(encoding="utf-8"))
D = Decimal


def _caixa(valores) -> Caixa:
    return Caixa(*[D(str(v)) for v in valores])


def _lista(cx: Caixa) -> list[Decimal]:
    return [cx.x, cx.y, cx.z, cx.largura, cx.altura, cx.profundidade]


def _iguais(obtido: list[Decimal], esperado: list) -> bool:
    return all(abs(a - D(str(b))) <= D("0.002") for a, b in zip(obtido, esperado))


# ---------- divisão linear ----------

def test_partes_iguais_e_proporcoes() -> None:
    assert interpretar_divisao("1:1") == [Parte(proporcao=D("1")), Parte(proporcao=D("1"))]
    assert interpretar_divisao(" 1 : 2 ") == [Parte(proporcao=D("1")), Parte(proporcao=D("2"))]


def test_medida_fixa_com_virgula_ou_ponto() -> None:
    assert interpretar_divisao("500mm:1")[0] == Parte(mm=D("500"))
    assert interpretar_divisao("37,5MM:1")[0] == Parte(mm=D("37.5"))


def test_repeticoes() -> None:
    tres = [Parte(proporcao=D("1"))] * 3
    assert interpretar_divisao("3{1}") == tres
    assert interpretar_divisao("3*{1}") == tres
    assert interpretar_divisao("3*1") == tres
    assert len(interpretar_divisao("2{1}:300mm")) == 3


def test_um_sozinho_quer_dizer_sem_divisao() -> None:
    assert sem_divisao("1") is True
    assert sem_divisao("1:1") is False
    assert sem_divisao("xpto") is False


def test_zero_e_zona_encostada() -> None:
    partes = interpretar_divisao("1:0")
    assert partes[1].encostada is True
    assert partes[0].encostada is False
    assert interpretar_divisao("0mm:1")[0].encostada is True


@pytest.mark.parametrize("texto", ["", "abc", "1:", "1;1", "500mm:400mm", "0:0", "30{1}", ":".join(["1"] * 25)])
def test_divisoes_invalidas(texto: str) -> None:
    with pytest.raises(DivisaoInvalida):
        interpretar_divisao(texto)


def test_tamanhos_com_e_sem_divisor() -> None:
    partes = interpretar_divisao("1:1")
    assert calcular_tamanhos(partes, 1000, 0) == [D("500.000"), D("500.000")]
    assert calcular_tamanhos(partes, 1000, 19) == [D("490.500"), D("490.500")]
    assert calcular_tamanhos(interpretar_divisao("300mm:1:300mm"), 1000, 19) == [D("300.000"), D("362.000"), D("300.000")]


def test_tamanhos_somam_o_comprimento() -> None:
    tamanhos = calcular_tamanhos(interpretar_divisao("1:2:1"), 962, 19)
    assert abs(sum(tamanhos) + 2 * 19 - 962) <= D("0.002")


def test_nao_cabe() -> None:
    with pytest.raises(DivisaoInvalida, match="não cabe"):
        calcular_tamanhos(interpretar_divisao("900mm:1"), 800, 19)


def test_tipos_de_divisor_por_sentido() -> None:
    assert "PRATELEIRA_AMOVIVEL" in DIVISORES_POR_SENTIDO[HORIZONTAL]
    assert "TETO" in DIVISORES_POR_SENTIDO[HORIZONTAL]
    for tipos in DIVISORES_POR_SENTIDO.values():
        assert DIVISOR_VIRTUAL in tipos


# ---------- árvore de zonas: casos comuns com a página 3D ----------

@pytest.mark.parametrize("caso", CASOS["casos"], ids=lambda c: c["nome"])
def test_casos_comuns(caso: dict) -> None:
    resultado = resolver_zonas(zona_de_dict(caso["arvore"]), _caixa(CASOS["caixa"]), CASOS["espessura_divisor"])

    assert [z.id for z in resultado.zonas] == list(caso["zonas"])
    for zona in resultado.zonas:
        assert _iguais(_lista(zona.caixa), caso["zonas"][zona.id]), zona
    assert len(resultado.divisores) == len(caso["divisores"])
    for divisor, (zona_id, indice, tipo, caixa) in zip(resultado.divisores, caso["divisores"]):
        assert (divisor.zona_id, divisor.indice, divisor.tipo) == (zona_id, indice, tipo)
        assert _iguais(_lista(divisor.caixa), caixa), divisor


@pytest.mark.parametrize("caso", CASOS["invalidos"], ids=lambda c: c["nome"])
def test_casos_invalidos(caso: dict) -> None:
    with pytest.raises(DivisaoInvalida):
        resolver_zonas(zona_de_dict(caso["arvore"]), _caixa(CASOS["caixa"]), CASOS["espessura_divisor"])


def test_zona_final_da_hm_lm_pm() -> None:
    resultado = resolver_zonas(Zona("a"), _caixa([0, 0, 0, 962, 2462, 578]))
    zona = resultado.zonas[0]
    assert (zona.hm, zona.lm, zona.pm) == (D("2462"), D("962"), D("578"))


def test_sentido_desconhecido() -> None:
    arvore = Zona("g", sentido="X", divisao="1:1", filhos=[Zona("a"), Zona("b")])
    with pytest.raises(DivisaoInvalida, match="sentido"):
        resolver_zonas(arvore, _caixa([0, 0, 0, 100, 100, 100]))
