"""Zonas do configurador 3D: divisão linear e árvore de zonas (fase A).

Funções puras, sem Qt nem base de dados. Um artigo tem um interior (uma caixa com
largura, altura e profundidade) que se divide em zonas, e cada zona pode voltar a
dividir-se. Daqui saem as medidas ``HM`` / ``LM`` / ``PM`` de cada zona final e a
posição de cada divisor (prateleira, divisória, painel).

Divisão linear (a mesma lógica do imos):

- ``1:1``        duas partes iguais do espaço que sobra;
- ``500mm:1``    500 mm fixos e o resto;
- ``1:2:1``      proporções;
- ``3{1}``       repetição (também ``3*{1}`` e ``3*1``), igual a ``1:1:1``;
- ``1``          sozinho: sem divisão (uma só zona);
- ``0``          zona sem medida: o divisor fica encostado a esse lado, sem folga
                 (``1:0`` na horizontal põe a prateleira encostada em cima).

Sentidos e ordem das partes:

- ``V`` vertical: divide a largura, da esquerda para a direita;
- ``H`` horizontal: divide a altura, de baixo para cima;
- ``P`` profundidade: divide a profundidade, **da frente para trás**
  (``75mm:1`` recua 75 mm a partir da frente).

Eixos: X ao longo da largura (esquerda → direita), Y para cima, Z para a frente
(z = 0 é o fundo da caixa; a frente está em z + profundidade).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

VERTICAL = "V"
HORIZONTAL = "H"
PROFUNDIDADE = "P"
SENTIDOS = (VERTICAL, HORIZONTAL, PROFUNDIDADE)

# Tipo de divisor, como o «Tipo» do imos. VIRTUAL não tem peça (espessura 0).
DIVISOR_VIRTUAL = "VIRTUAL"
DIVISOR_DIVISORIA = "DIVISORIA"
DIVISOR_PAINEL = "PAINEL"
DIVISOR_PRATELEIRA_FIXA = "PRATELEIRA_FIXA"
DIVISOR_PRATELEIRA_AMOVIVEL = "PRATELEIRA_AMOVIVEL"
DIVISOR_FUNDO = "FUNDO"
DIVISOR_TETO = "TETO"
DIVISORES_POR_SENTIDO = {
    VERTICAL: (DIVISOR_DIVISORIA, DIVISOR_VIRTUAL),
    HORIZONTAL: (
        DIVISOR_PRATELEIRA_AMOVIVEL,
        DIVISOR_PRATELEIRA_FIXA,
        DIVISOR_FUNDO,
        DIVISOR_TETO,
        DIVISOR_VIRTUAL,
    ),
    PROFUNDIDADE: (DIVISOR_PAINEL, DIVISOR_VIRTUAL),
}

MAX_PARTES = 24
_MILESIMO = Decimal("0.001")
_ZERO = Decimal("0")
_PARTE = re.compile(r"^(\d+(?:[.,]\d+)?)(mm)?$")
_REPETICAO_CHAVETAS = re.compile(r"(\d+)\*?\{([^{}]*)\}")
_REPETICAO_SIMPLES = re.compile(r"(^|:)(\d+)\*(\d+(?:[.,]\d+)?(?:mm)?)")


class DivisaoInvalida(ValueError):
    """A expressão de divisão não se consegue ler ou não cabe no espaço."""


@dataclass(frozen=True)
class Parte:
    """Uma parte da divisão: medida fixa em mm, proporção do resto, ou encostada."""

    mm: Decimal | None = None
    proporcao: Decimal | None = None

    @property
    def encostada(self) -> bool:
        """Zona «0»: não tem medida; o divisor encosta a esse lado."""
        return self.mm is not None and self.mm == _ZERO


@dataclass(frozen=True)
class Caixa:
    """Volume de uma zona: canto de baixo, à esquerda e atrás, mais as medidas."""

    x: Decimal
    y: Decimal
    z: Decimal
    largura: Decimal
    altura: Decimal
    profundidade: Decimal


@dataclass
class Zona:
    """Nó da árvore: folha (sem ``filhos``) ou grupo dividido num sentido."""

    id: str
    sentido: str | None = None
    divisao: str | None = None
    divisor: str = DIVISOR_VIRTUAL
    filhos: list["Zona"] = field(default_factory=list)
    # Recuos da zona para FORA (3D 12.18d): mm a somar à caixa em cada lado
    # (x0 esquerda, x1 direita, y0 baixo, y1 cima, z0 trás, z1 frente). Os vizinhos não mudam.
    crescer: dict | None = None


@dataclass(frozen=True)
class ZonaResolvida:
    """Zona final com medidas: é daqui que saem HM, LM e PM."""

    id: str
    caixa: Caixa

    @property
    def hm(self) -> Decimal:
        return self.caixa.altura

    @property
    def lm(self) -> Decimal:
        return self.caixa.largura

    @property
    def pm(self) -> Decimal:
        return self.caixa.profundidade


@dataclass(frozen=True)
class DivisorResolvido:
    """Peça que separa duas zonas de um grupo (não existe nos divisores virtuais)."""

    zona_id: str
    indice: int
    tipo: str
    sentido: str
    caixa: Caixa


@dataclass(frozen=True)
class Resolucao:
    zonas: tuple[ZonaResolvida, ...]
    divisores: tuple[DivisorResolvido, ...]


def _decimal(valor) -> Decimal:
    if isinstance(valor, Decimal):
        return valor
    try:
        return Decimal(str(valor).replace(",", "."))
    except (InvalidOperation, ValueError) as erro:
        raise DivisaoInvalida(f"medida inválida: {valor!r}") from erro


def _arredondar(valor: Decimal) -> Decimal:
    return valor.quantize(_MILESIMO, rounding=ROUND_HALF_UP)


def _expandir_repeticoes(texto: str) -> str:
    def repetir(vezes: str, corpo: str) -> str:
        n = int(vezes)
        if not 1 <= n <= MAX_PARTES:
            raise DivisaoInvalida(f"repetição fora dos limites (1 a {MAX_PARTES}): {vezes}")
        return ":".join([corpo] * n)

    for _ in range(6):
        if "{" not in texto:
            break
        texto = _REPETICAO_CHAVETAS.sub(lambda m: repetir(m.group(1), m.group(2)), texto)
    return _REPETICAO_SIMPLES.sub(lambda m: m.group(1) + repetir(m.group(2), m.group(3)), texto)


def interpretar_divisao(expressao) -> list[Parte]:
    """Lê uma divisão linear e devolve as partes.

    Uma só parte (``1``) quer dizer «sem divisão». Lança ``DivisaoInvalida`` quando
    o texto não se consegue ler, quando há partes a mais, ou quando há várias partes
    e nenhuma é proporcional (não haveria quem ficasse com o espaço que sobra).
    """
    texto = re.sub(r"\s+", "", str(expressao or "")).lower()
    if not texto:
        raise DivisaoInvalida("divisão vazia")
    texto = _expandir_repeticoes(texto)
    partes: list[Parte] = []
    for pedaco in texto.split(":"):
        achado = _PARTE.match(pedaco)
        if not achado:
            raise DivisaoInvalida(f"não percebo «{pedaco}» (exemplos: 1:1, 500mm:1, 3{{1}})")
        valor = _decimal(achado.group(1))
        if valor == _ZERO:
            partes.append(Parte(mm=_ZERO))
        elif achado.group(2):
            partes.append(Parte(mm=valor))
        else:
            partes.append(Parte(proporcao=valor))
    if len(partes) > MAX_PARTES:
        raise DivisaoInvalida(f"partes a mais (máximo {MAX_PARTES})")
    if len(partes) > 1 and not any(p.proporcao for p in partes):
        raise DivisaoInvalida("falta uma parte proporcional (ex.: 500mm:1) para ficar com o espaço que sobra")
    return partes


def sem_divisao(expressao) -> bool:
    """True quando a expressão é uma só parte (``1``): a zona não se divide."""
    try:
        return len(interpretar_divisao(expressao)) == 1
    except DivisaoInvalida:
        return False


def calcular_tamanhos(partes: list[Parte], comprimento, espessura_divisor=0) -> list[Decimal]:
    """Medida de cada parte ao longo do sentido da divisão.

    ``comprimento`` é o espaço total; entre cada duas partes fica um divisor com
    ``espessura_divisor`` (0 nos virtuais). As partes fixas levam a sua medida e as
    proporcionais repartem o que sobra.
    """
    total = _decimal(comprimento)
    espessura = _decimal(espessura_divisor)
    if len(partes) <= 1:
        return [_arredondar(total)]
    livre = total - espessura * (len(partes) - 1)
    fixo = sum((p.mm for p in partes if p.mm is not None), _ZERO)
    soma_proporcoes = sum((p.proporcao for p in partes if p.proporcao), _ZERO)
    resto = livre - fixo
    if resto < _ZERO:
        raise DivisaoInvalida(
            f"não cabe: as medidas fixas e os divisores ocupam {_arredondar(total - resto)} mm e só há {_arredondar(total)} mm"
        )
    return [
        _arredondar(p.mm if p.mm is not None else resto * p.proporcao / soma_proporcoes)
        for p in partes
    ]


def resolver_zonas(raiz: Zona, caixa: Caixa, espessura_divisor=19) -> Resolucao:
    """Percorre a árvore e devolve as zonas finais e os divisores, com medidas e posição.

    As zonas «0» (encostadas) não aparecem no resultado: só servem para pôr o divisor
    encostado a esse lado.
    """
    espessura = _decimal(espessura_divisor)
    zonas: list[ZonaResolvida] = []
    divisores: list[DivisorResolvido] = []

    def percorrer(zona: Zona, cx: Caixa) -> None:
        if zona.crescer:
            cx = _crescida(cx, zona.crescer)
        if not zona.filhos:
            if cx.largura > _ZERO and cx.altura > _ZERO and cx.profundidade > _ZERO:
                zonas.append(ZonaResolvida(zona.id, cx))
            return
        if zona.sentido not in SENTIDOS:
            raise DivisaoInvalida(f"zona {zona.id}: sentido desconhecido ({zona.sentido!r})")
        partes = interpretar_divisao(zona.divisao)
        if len(partes) != len(zona.filhos):
            raise DivisaoInvalida(
                f"zona {zona.id}: a divisão «{zona.divisao}» tem {len(partes)} partes e há {len(zona.filhos)} zonas"
            )
        esp = _ZERO if zona.divisor == DIVISOR_VIRTUAL else espessura
        ao_longo = {VERTICAL: cx.largura, HORIZONTAL: cx.altura, PROFUNDIDADE: cx.profundidade}[zona.sentido]
        tamanhos = calcular_tamanhos(partes, ao_longo, esp)
        andado = _ZERO
        for indice, (filho, tamanho) in enumerate(zip(zona.filhos, tamanhos)):
            percorrer(filho, _fatia(cx, zona.sentido, andado, tamanho))
            andado += tamanho
            if indice < len(tamanhos) - 1:
                if esp > _ZERO:
                    divisores.append(
                        DivisorResolvido(zona.id, indice, zona.divisor, zona.sentido, _fatia(cx, zona.sentido, andado, esp))
                    )
                andado += esp

    percorrer(raiz, caixa)
    return Resolucao(tuple(zonas), tuple(divisores))


def _crescida(cx: Caixa, crescer: dict) -> Caixa:
    """A caixa aumentada para fora, lado a lado (valores negativos ou ilegíveis não contam)."""

    def mm(lado: str) -> Decimal:
        try:
            return max(_ZERO, _decimal(crescer.get(lado) or 0))
        except DivisaoInvalida:
            return _ZERO

    return Caixa(
        cx.x - mm("x0"),
        cx.y - mm("y0"),
        cx.z - mm("z0"),
        cx.largura + mm("x0") + mm("x1"),
        cx.altura + mm("y0") + mm("y1"),
        cx.profundidade + mm("z0") + mm("z1"),
    )


def _fatia(cx: Caixa, sentido: str, inicio: Decimal, tamanho: Decimal) -> Caixa:
    """Parte da caixa a ``inicio`` mm do princípio do sentido, com ``tamanho`` mm."""
    if sentido == VERTICAL:
        return Caixa(cx.x + inicio, cx.y, cx.z, tamanho, cx.altura, cx.profundidade)
    if sentido == HORIZONTAL:
        return Caixa(cx.x, cx.y + inicio, cx.z, cx.largura, tamanho, cx.profundidade)
    # profundidade: conta-se da frente (z + profundidade) para trás
    return Caixa(cx.x, cx.y, cx.z + cx.profundidade - inicio - tamanho, cx.largura, cx.altura, tamanho)


def zona_de_dict(dados: dict) -> Zona:
    """Constrói a árvore a partir do formato guardado (JSON da configuração)."""
    return Zona(
        id=str(dados["id"]),
        sentido=dados.get("sentido"),
        divisao=dados.get("divisao"),
        divisor=dados.get("divisor") or DIVISOR_VIRTUAL,
        filhos=[zona_de_dict(f) for f in dados.get("filhos") or []],
        crescer=dados.get("crescer") if isinstance(dados.get("crescer"), dict) else None,
    )
