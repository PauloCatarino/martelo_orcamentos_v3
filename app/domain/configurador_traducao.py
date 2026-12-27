"""Configurador 3D: da configuração de um artigo para o «artigo» do custeio (fase B).

Função pura, sem Qt nem base de dados. Recebe a configuração que a página 3D
guarda (volume, árvore de zonas, peças) e devolve o dicionário que o
``OrcamentoPassosService`` já sabe montar com os serviços normais do custeio.
Não há aqui nenhuma conta de preços: o preço é sempre o do custeio.

Formato da configuração (tudo em mm)::

    {"codigo": "R1", "nome": "R1", "qt": 1, "H": 2500, "L": 1000, "P": 600,
     "vs": {"MATERIAL_PORTAS": {"op": "...", "ref": "PLC0056"}},
     "interior": {"x": 19, "y": 119, "z": 22,
                  "largura": 962, "altura": 2362, "profundidade": 578},
     "espessura_divisor": 19,
     "arvore": {"id": "g", "sentido": "V", "divisao": "1:1",
                "divisor": "DIVISORIA", "filhos": [{"id": "a"}, {"id": "b"}]},
     "estrutura": [{"u": "e1", "peca_id": 5, "qt": 2,
                    "trocas": {"*MATERIAL": "PLC0020", "FERRAGEM_PUXADOR": "FER0104"}}],
     "divisores": {"g:0": {"peca_id": 9}},
     "pecas": [{"u": "p1", "zona": "a", "peca_id": 7, "qt": 3},
               {"u": "p2", "zona": "a", "ref": "FER0094"},
               {"u": "p3", "zona": "bX", "peca_id": 8}],
     "zonas_extra": [{"id": "bX", "nome": "Bloco de gavetas",
                      "comp": 610, "larg": 837, "esp": 600}],
     "modulos": [{"u": "1", "modulo_id": 13, "nome": "MODULO 2 PORTAS + 3 GAVETAS",
                  "comp": 2400, "larg": 1005, "esp": 700}],
     "operacoes": [{"u": "o1", "zona": "bX", "descricao": "MONTAGEM GAVETEIRO",
                    "maquina": "MANUAL", "minutos": 60, "qt": 1}]}

Como fica no custeio:

- uma divisão «Corpo» com as medidas do artigo (``H``, ``L``, ``P``), onde entram
  as peças da ``estrutura`` (laterais, teto, fundo, costas, portas…) e as peças
  dos divisores;
- uma divisão por cada zona final que tenha peças, com ``HM`` / ``LM`` / ``PM``
  iguais às medidas da zona;
- uma divisão por cada ``zonas_extra`` com peças: são os blocos dentro de blocos e as
  zonas interiores dos blocos, que a árvore do artigo não conhece;
- a peça de um divisor leva as medidas em número (as da caixa do divisor), porque
  pertence ao grupo e não a uma zona final;
- cada ``operacoes`` é uma linha de operação manual (mão de obra, montagem, CNC): máquina
  pelo código, minutos por unidade e quantidade. Fica na divisão da sua ``zona`` (ou no
  «Corpo», quando não tem zona ou a zona não tem peças).

Sem ``interior``, o interior é o volume todo do artigo. Sem ``arvore``, o
interior é uma só zona com o id ``"interior"``.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from app.domain.configurador_zonas import (
    HORIZONTAL,
    VERTICAL,
    Caixa,
    DivisaoInvalida,
    Zona,
    resolver_zonas,
    zona_de_dict,
)

CORPO = "corpo"
ZONA_UNICA = "interior"
ESPESSURA_DIVISOR_PADRAO = 19


class ConfiguracaoInvalida(ValueError):
    """A configuração não se consegue traduzir (falta uma medida, zona desconhecida…)."""


def _numero(valor, campo: str) -> Decimal:
    try:
        numero = Decimal(str(valor).replace(",", "."))
    except Exception as erro:  # noqa: BLE001 - qualquer valor ilegível é o mesmo erro
        raise ConfiguracaoInvalida(f"falta a medida «{campo}» ou não é um número") from erro
    if numero <= 0:
        raise ConfiguracaoInvalida(f"a medida «{campo}» tem de ser maior do que zero")
    return numero


def _limpo(valor: Decimal) -> int | float:
    """Número sem zeros a mais, para ficar legível na linha de custeio."""
    arredondado = valor.quantize(Decimal("0.1"))
    return int(arredondado) if arredondado == arredondado.to_integral_value() else float(arredondado)


def _caixa_interior(config: dict, altura: Decimal, largura: Decimal, profundidade: Decimal) -> Caixa:
    interior = config.get("interior")
    if not interior:
        zero = Decimal("0")
        return Caixa(zero, zero, zero, largura, altura, profundidade)
    return Caixa(
        Decimal(str(interior.get("x", 0))),
        Decimal(str(interior.get("y", 0))),
        Decimal(str(interior.get("z", 0))),
        _numero(interior.get("largura"), "interior.largura"),
        _numero(interior.get("altura"), "interior.altura"),
        _numero(interior.get("profundidade"), "interior.profundidade"),
    )


def _u(*partes) -> str:
    """Identificador de bloco sem «:», que o custeio usa para separar bloco, posição e código."""
    return "-".join(str(parte).replace(":", "-") for parte in partes)


def _peca(origem: dict, bloco: str, **medidas) -> dict[str, Any]:
    """Peça no formato do custeio: da biblioteca (``peca_id``) ou das Matérias-Primas (``ref``)."""
    if not origem.get("peca_id") and not origem.get("ref"):
        raise ConfiguracaoInvalida(f"a peça «{origem.get('u', '?')}» não tem peça da biblioteca nem referência")
    peca: dict[str, Any] = {"u": _u(origem["u"]), "mod": bloco}
    for campo in ("peca_id", "ref", "qt", "comp", "larg", "esp", "trocas", "porta_comprada"):
        if origem.get(campo) not in (None, ""):
            peca[campo] = origem[campo]
    peca.update(medidas)
    return peca


def _operacao(origem: dict, bloco: str) -> dict[str, Any]:
    """Operação manual no formato do custeio: descrição, máquina (código), minutos e quantidade."""
    descricao = str(origem.get("descricao") or "").strip()
    if not descricao:
        raise ConfiguracaoInvalida(f"a operação «{origem.get('u', '?')}» não tem descrição")
    minutos = _numero(origem.get("minutos"), f"operação «{descricao}»: minutos")
    quantidade = _numero(origem.get("qt") or 1, f"operação «{descricao}»: quantidade")
    return {
        "u": _u(origem.get("u") or descricao),
        "mod": bloco,
        "descricao": descricao,
        "maquina": str(origem.get("maquina") or "").strip().upper(),
        "minutos": float(minutos),
        "qt": _limpo(quantidade),
    }


def artigo_de_configuracao(config: dict) -> dict[str, Any]:
    """Traduz a configuração de um artigo no dicionário do ``OrcamentoPassosService``."""
    altura = _numero(config.get("H"), "H")
    largura = _numero(config.get("L"), "L")
    profundidade = _numero(config.get("P"), "P")
    arvore = zona_de_dict(config["arvore"]) if config.get("arvore") else Zona(ZONA_UNICA)
    try:
        resolucao = resolver_zonas(
            arvore,
            _caixa_interior(config, altura, largura, profundidade),
            config.get("espessura_divisor", ESPESSURA_DIVISOR_PADRAO),
        )
    except DivisaoInvalida as erro:
        raise ConfiguracaoInvalida(str(erro)) from erro

    zonas_finais = {zona.id: zona for zona in resolucao.zonas}
    pecas_zona = list(config.get("pecas") or [])
    # Zonas que a árvore do artigo não dá: os blocos dentro de blocos e as zonas interiores dos blocos.
    # Vêm já com as medidas (o desenho é que as sabe) e cada uma vira uma divisão própria.
    extras = {str(zona["id"]): zona for zona in config.get("zonas_extra") or []}
    for peca in pecas_zona:
        if str(peca.get("zona")) not in zonas_finais and str(peca.get("zona")) not in extras:
            raise ConfiguracaoInvalida(f"a peça «{peca.get('u', '?')}» está numa zona que não existe ({peca.get('zona')!r})")

    zonas: list[dict[str, Any]] = [{"u": CORPO, "nome": "Corpo", "comp": "H", "larg": "L", "esp": "P"}]
    pecas: list[dict[str, Any]] = [_peca(peca, CORPO) for peca in config.get("estrutura") or []]

    escolhas_divisor = config.get("divisores") or {}
    for divisor in resolucao.divisores:
        chave = f"{divisor.zona_id}:{divisor.indice}"
        escolha = escolhas_divisor.get(chave)
        if not escolha:
            raise ConfiguracaoInvalida(f"falta escolher a peça do divisor «{chave}» ({divisor.tipo})")
        cx = divisor.caixa
        if divisor.sentido == HORIZONTAL:  # prateleira, fundo, teto: comprimento × profundidade
            comp, larg = cx.largura, cx.profundidade
        elif divisor.sentido == VERTICAL:  # divisória: altura × profundidade
            comp, larg = cx.altura, cx.profundidade
        else:  # painel em profundidade: altura × largura
            comp, larg = cx.altura, cx.largura
        # Roupeiro sutado: a divisória ou prateleira recortada pelo contorno traz a medida desenhada, e essa manda.
        medidas = {"comp": escolha.get("comp") or _limpo(comp), "larg": escolha.get("larg") or _limpo(larg)}
        pecas.append(_peca({"u": _u("d", divisor.zona_id, divisor.indice), **escolha}, CORPO, **medidas))

    ordem = {zona.id: indice for indice, zona in enumerate(resolucao.zonas)}
    com_pecas = sorted({str(peca["zona"]) for peca in pecas_zona if str(peca["zona"]) in ordem}, key=ordem.__getitem__)
    for numero, zona_id in enumerate(com_pecas, start=1):
        zona = zonas_finais[zona_id]
        zonas.append(
            {"u": _u("z", zona_id), "nome": f"Zona {numero}", "comp": _limpo(zona.hm), "larg": _limpo(zona.lm), "esp": _limpo(zona.pm)}
        )
        pecas.extend(_peca(peca, _u("z", zona_id)) for peca in pecas_zona if str(peca["zona"]) == zona_id)

    for zona_id, extra in extras.items():
        dela = [peca for peca in pecas_zona if str(peca["zona"]) == zona_id]
        if not dela:
            continue
        bloco = _u("x", zona_id)
        zonas.append(
            {
                "u": bloco,
                "nome": str(extra.get("nome") or "Bloco"),
                "comp": _limpo(_numero(extra.get("comp"), f"zonas_extra[{zona_id}].comp")),
                "larg": _limpo(_numero(extra.get("larg"), f"zonas_extra[{zona_id}].larg")),
                "esp": _limpo(_numero(extra.get("esp"), f"zonas_extra[{zona_id}].esp")),
            }
        )
        pecas.extend(_peca(peca, bloco) for peca in dela)

    # Operações manuais (mão de obra, montagem, CNC): cada uma na divisão da sua zona.
    blocos_zona = {zona_id: _u("z", zona_id) for zona_id in com_pecas}
    blocos_zona.update(
        {zona_id: _u("x", zona_id) for zona_id in extras if any(str(p["zona"]) == zona_id for p in pecas_zona)}
    )
    ops = [_operacao(op, blocos_zona.get(str(op.get("zona")), CORPO)) for op in config.get("operacoes") or []]

    # Módulos da Biblioteca de Módulos do Martelo postos no desenho: entram tal como estão na biblioteca,
    # com as medidas do sítio onde ficaram (o desenho 3D deles é só aproximado).
    mods = [
        {
            "u": _u("m", mod["u"]),
            "modulo_id": int(mod["modulo_id"]),
            "comp": mod.get("comp", "H"),
            "larg": mod.get("larg", "L"),
            "esp": mod.get("esp", "P"),
            **({"nome": str(mod["nome"])} if mod.get("nome") else {}),
            # quantidades por código de linha (ex.: a operação de CNC de um recorte = n.º de peças tocadas)
            **({"qts": dict(mod["qts"])} if mod.get("qts") else {}),
        }
        for mod in config.get("modulos") or []
    ]

    artigo: dict[str, Any] = {
        "H": _limpo(altura), "L": _limpo(largura), "P": _limpo(profundidade),
        "qt": config.get("qt") or 1,
        "zonas": zonas,
        "pecas": pecas,
    }  # fmt: skip
    if mods:
        artigo["mods"] = mods
    if ops:
        artigo["ops"] = ops
    for campo in ("codigo", "nome", "descricao", "tipo", "vs", "preco_manual"):
        if config.get(campo) not in (None, ""):
            artigo[campo] = config[campo]
    return artigo
