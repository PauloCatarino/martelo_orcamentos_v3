"""Famílias de cor de materiais e orlas (Lista de Material Integrada, 29-11-2026).

Pedido do Paulo: em ~90 % dos casos a orla é da cor do material, e o aviso tem de
perceber que um MDF «BRANCO_B3002» não leva uma orla «CARVALHO», mesmo que o
Streamlit a tenha como aprovada. A cor de um material lê-se:

1. pelas palavras do nome (BRANCO, LINHO, NOGUEIRA…), em português, espanhol e
   inglês — os catálogos da Egger e da Finsa estão em espanhol, os da Innovus em
   inglês;
2. pelo código do decor (H1714, B3002, L166…), procurado nos catálogos dos
   fornecedores que estão no Martelo (``cores_decores_catalogo``, gerado por
   ``scripts/gerar_cores_decores.py`` a partir da base ``martelo_catalogos``).

Duas cores «combinam» quando têm uma família em comum. As madeiras são famílias
próprias (CARVALHO, NOGUEIRA, …): um carvalho não combina com um branco.
"""

from __future__ import annotations

import re
import unicodedata

# Palavra (sem acentos, maiúsculas) -> família de cor.
VOCABULARIO: dict[str, str] = {}


def _juntar(familia: str, *palavras: str) -> None:
    for palavra in palavras:
        VOCABULARIO[palavra] = familia


_juntar("BRANCO", "BRANCO", "BRANCA", "BLANCO", "BLANCA", "WHITE", "POLAR", "BLANQUEADO",
        "ALPINO", "NIEVE", "NEVE", "SNOW", "ALBA", "MILKY", "GLACIAR")
_juntar("PRETO", "PRETO", "PRETA", "NEGRO", "NEGRA", "BLACK")
_juntar("CINZA", "CINZA", "CINZENTO", "GRIS", "GREY", "GRAY", "PLATA", "PRATA", "SILVER",
        "GRAFITO", "GRAFITE", "GRAPHITE", "ANTRACITE", "ANTRACITA", "ANTHRACITE",
        "CEMENTO", "CIMENTO", "CEMENT", "HORMIGON", "BETAO", "CONCRETE", "INOX",
        "ALUMINIO", "ALUMINIUM", "ALUMINUM", "PIZARRA", "ARDOSIA", "SLATE", "PLOMO",
        "CHUMBO", "LEAD", "STONE", "PIEDRA", "PEDRA", "PERLA", "PEROLA", "PEARL",
        "NIEBLA", "BRUMA", "NEVOEIRO", "FOG", "TITANIO", "LAVA", "BASALTO", "BASALT")
_juntar("BEGE", "BEGE", "BEIGE", "LINHO", "LINO", "LINEN", "ARENA", "AREIA", "SAND",
        "CREMA", "CREME", "CREAM", "HUESO", "OSSO", "BONE", "MARFIL", "MARFIM", "IVORY",
        "CASHMERE", "CACHEMIRA", "CASHEMERE", "TOPO", "TAUPE", "VISON", "MAGNOLIA",
        "CANCUN", "CAMEL", "CAMELO", "CAPUCHINO", "CAPPUCCINO", "CHAMPAN", "CHAMPAGNE",
        "PARDO", "GREIGE", "CRUDO", "AVENA", "MANTEQUILLA", "TRIGO", "BISCUIT", "MERINO")
_juntar("CASTANHO", "CASTANHO", "MARRON", "MARROM", "BROWN", "CHOCO", "CHOCOLATE",
        "CAFE", "COFFEE", "TABACO", "TOBACCO", "MOKA", "MOCCA", "MOCHA")
_juntar("AZUL", "AZUL", "BLUE", "MARINO", "MARINHO", "NAVY", "AZULADO", "PETROLEO")
_juntar("VERDE", "VERDE", "GREEN", "SALVIA", "SALVA", "SAGE", "OLIVA", "OLIVE", "MUSGO")
_juntar("VERMELHO", "VERMELHO", "ROJO", "RED", "BURDEOS", "BORDEAUX", "BORDO", "GRANATE")
_juntar("AMARELO", "AMARELO", "AMARILLO", "YELLOW", "MOSTAZA", "MOSTARDA", "OCRE")
_juntar("ROSA", "ROSA", "PINK", "ROSE")
_juntar("LARANJA", "LARANJA", "NARANJA", "ORANGE", "TERRACOTA", "TERRACOTTA")
_juntar("BRONZE", "BRONZE", "BRONCE", "COBRE", "COPPER", "OURO", "ORO", "GOLD", "DORADO",
        "DOURADO", "LATAO", "LATON", "BRASS")
# Madeiras: cada uma é a sua família.
_juntar("CARVALHO", "CARVALHO", "ROBLE", "OAK", "CHENE")
_juntar("NOGUEIRA", "NOGUEIRA", "NOGAL", "WALNUT", "NOCE", "HICKORY")
_juntar("WENGE", "WENGE", "WENGUE")
_juntar("CEREJEIRA", "CEREJEIRA", "CEREZO", "CHERRY")
_juntar("FAIA", "FAIA", "HAYA", "BEECH")
_juntar("FREIXO", "FREIXO", "FRESNO", "ASH")
_juntar("PINHO", "PINHO", "PINO", "PINE")
_juntar("ACACIA", "ACACIA")
_juntar("TECA", "TECA", "TEAK")
_juntar("OLMO", "OLMO", "ULMEIRO", "ELM")
_juntar("ZEBRANO", "ZEBRANO")
_juntar("SUCUPIRA", "SUCUPIRA")
_juntar("MOGNO", "MOGNO", "CAOBA", "MAHOGANY", "SAPELLI", "SAPELE")
_juntar("BETULA", "BETULA", "ABEDUL", "BIRCH")
_juntar("ACER", "ACER", "ARCE", "MAPLE")
_juntar("CASTANHEIRO", "CASTANHEIRO", "CASTANO", "CHESTNUT")
_juntar("EUCALIPTO", "EUCALIPTO", "EUCALYPTUS")

FAMILIAS_MADEIRA = frozenset({
    "CARVALHO", "NOGUEIRA", "WENGE", "CEREJEIRA", "FAIA", "FREIXO", "PINHO", "ACACIA",
    "TECA", "OLMO", "ZEBRANO", "SUCUPIRA", "MOGNO", "BETULA", "ACER", "CASTANHEIRO",
    "EUCALIPTO",
})

# Orlas «da cor do material» (PVC_1.0_COR): combinam com qualquer material.
COMBINA_COM_TUDO = frozenset({"COR", "COR_3", "TRANSPARENTE", "TRANSLUCIDO"})

# Códigos de brancos que se usam na LE e que nem sempre estão nos catálogos.
BRANCOS_CONHECIDOS = frozenset({
    "W980", "W1000", "W1100", "W908", "W1200", "W1001", "B3002", "B3768", "B3822", "B3000",
    "U104", "U113",
})


def sem_acentos(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in texto if not unicodedata.combining(c)).upper()


def palavras(texto: str) -> list[str]:
    return [p for p in re.split(r"[^A-Z0-9]+", sem_acentos(texto)) if p]


def familias_do_texto(texto: str) -> set[str]:
    """As famílias de cor pelas palavras de um nome (sem olhar para códigos)."""
    return {VOCABULARIO[p] for p in palavras(texto) if p in VOCABULARIO}


def codigos_do_texto(texto: str) -> set[str]:
    """Códigos de decor no nome: uma letra ou duas seguidas de algarismos (H1714, B3002,
    L166, U104, W980) ou só algarismos com letra no fim (Finsa: 060, 25D, 659B)."""
    codigos = set()
    for p in palavras(texto):
        if re.fullmatch(r"[A-Z]{1,2}\d{2,5}", p) and not re.fullmatch(r"ST\d+", p):
            codigos.add(p)
    return codigos


def familias_de(texto: str, decores: dict[str, tuple[str, ...]] | None = None,
                aprendidos: dict[str, set[str]] | None = None) -> set[str]:
    """Famílias de cor de um material ou de uma orla: palavras + códigos de decor."""
    familias = familias_do_texto(texto)
    for codigo in codigos_do_texto(texto):
        if codigo in BRANCOS_CONHECIDOS:
            familias.add("BRANCO")
        familias.update((decores or {}).get(codigo, ()))
        familias.update((aprendidos or {}).get(codigo, ()))
    return familias


def combina_com_tudo(orla: str) -> bool:
    nome = sem_acentos(orla)
    return any(nome.endswith("_" + c) or ("_" + c + "_") in nome for c in COMBINA_COM_TUDO)
