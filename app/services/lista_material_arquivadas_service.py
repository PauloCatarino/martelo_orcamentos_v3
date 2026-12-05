"""Obras arquivadas com a Lista Material Integrada por fechar.

Uma obra passa a «Arquivado» quando foi produzida e entregue ao cliente. É nessa altura
que o custo real se fecha: os tempos de produção já estão no Streamlit e os preços das
placas e ferragens novas já entraram no PHC/WoodStore (o Paulo, 05-12-2026).

Este serviço só lê: procura, das obras arquivadas de uma pessoa, as que têm lista
gravada e ainda não passaram por «Fechar a lista». O aviso diário mostra-as; quem abre a
lista é que revê tempos e preços.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from app.services import lista_material_integrada_service as lmi
from app.services.producao_service import gerar_nome_enc_imos_ix

ESTADO_ARQUIVADO = "Arquivado"


@dataclass(frozen=True)
class ListaPorFechar:
    producao_id: int
    obra: str          # o nome da encomenda do iMos (o da lista)
    cliente: str
    caminho: Path
    custo: str         # estado da fase «Custo da obra»: por / curso / feita


def nome_da_lista(processo) -> str:
    return gerar_nome_enc_imos_ix(
        processo.ano, processo.num_enc_phc, processo.versao_obra,
        nome_cliente_simplex=processo.nome_cliente_simplex,
        nome_cliente=processo.nome_cliente, ref_cliente=processo.ref_cliente,
    )


def listas_por_fechar(processos: Iterable, responsavel: str = "") -> list[ListaPorFechar]:
    """As obras arquivadas (do ``responsavel``, se dado) com lista gravada por fechar."""
    alvo = (responsavel or "").strip().casefold()
    resultado = []
    for p in processos:
        if (p.estado or "").strip() != ESTADO_ARQUIVADO:
            continue
        if alvo and (p.responsavel or "").strip().casefold() != alvo:
            continue
        pasta = str(p.pasta_servidor or "").strip()
        if not pasta:
            continue
        try:
            nome = nome_da_lista(p)
            caminho = lmi.ficheiro_da_lista(Path(pasta), nome)
            lista = lmi.ler_lista(caminho)
        except (OSError, ValueError, TypeError):
            continue  # pasta fora de alcance ou lista estragada: não é para aqui
        if lista is None:
            continue
        if lmi.estado_fase(lista, "fechar")["estado"] in ("feita", "saltada"):
            continue
        resultado.append(ListaPorFechar(
            p.id, nome, str(p.nome_cliente_simplex or p.nome_cliente or ""), caminho,
            lmi.estado_fase(lista, "custo")["estado"]))
    return resultado


def procurar(session, responsavel: str = "") -> list[ListaPorFechar]:
    """Lê as obras arquivadas na base do Martelo e procura as listas por fechar."""
    from sqlalchemy import select  # noqa: PLC0415

    from app.models.producao import Producao  # noqa: PLC0415

    processos = session.scalars(
        select(Producao).where(Producao.estado == ESTADO_ARQUIVADO)).all()
    return listas_por_fechar(processos, responsavel)
