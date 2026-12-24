"""O nome das placas: a regra para as novas e a comparação entre sistemas (o Paulo, 24-12-2026).

Módulo puro (sem Qt, sem bases de dados). A mesma placa aparece com nomes diferentes no iMos,
no Woodstore, no PHC e nas Matérias-Primas; por isso comparam-se as características
(substrato, hidrófugo, revestimento, referência, acabamento e espessura) e não o texto.

* **Descrição 1** do iMos = Material code do Woodstore. É a que vai para a lista de material.
* **Nome no Organizer**: o mesmo, encurtado, porque a árvore só guarda 30 caracteres.
* Nas placas novas não entra o nome comercial (HALIFAX, VICENZA…).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

MAX_NOME_IMOS = 30
#: O campo tem 50, mas o limite do Cut-Rite não se conhece: 42 é o código mais comprido, no
#: formato normal, que já passou em obras.
MAX_DESCRICAO = 42
MAX_DESCRICAO_2 = 32
MAX_REF_CLIENTE = 32

SUBSTRATOS = {"AGL": "Aglomerado", "MDF": "MDF", "CTP": "Contraplacado"}
REVESTIMENTOS = {
    "MLM": "Melamina", "FOLH": "Folha de madeira", "CRU": "Cru (sem revestimento)",
    "HPL": "HPL", "TERM": "Termolaminado",
}
FABRICANTES = ("EGGER", "SONAE", "FINSA", "POLYREY")
#: Uma referência só com algarismos leva as letras do fabricante: dois podem ter o mesmo número.
_LETRAS_FABRICANTE = {"EGGER": "EG", "SONAE": "IN", "FINSA": "FI", "POLYREY": "PY"}

_SINONIMOS = {
    "CONTRAPLACADO": "CTP", "HIDROFUGO": "MR", "HIDRO": "MR", "FOL": "FOLH",
    "FOLHEADO": "FOLH", "TERMOL": "TERM", "TERMOLAMINADO": "TERM", "MELAMINA": "MLM",
    "IGNIF": "IGN", "IGNIFUGO": "IGN",
}
#: Palavras que fazem outra placa mesmo com a mesma referência.
_DISTINGUEM = frozenset({"IGN", "FACE", "FACES", "1FACE", "2FACES"})
_REVESTIMENTOS_LIDOS = ("MLM", "FOLH", "HPL", "CPL", "TERM", "CRU")
_ESPESSURA_MM = re.compile(r"(?<![\d.,+])(\d+(?:[.,]\d+)?)\s*MM(?![A-Z0-9])")
_MEDIDAS = re.compile(r"(\d{3,4})\s*X\s*(\d{3,4})\s*X\s*(\d+(?:[.,]\d+)?)")
_REFERENCIA = re.compile(
    r"(?<![A-Z0-9])([A-Z]{1,2}\d{3,5})(?:/([A-Z]{2,8}\d{0,2}(?![A-Z0-9]))"
    r"|[_/ ]*([A-Z]{2,3}\d{0,2}(?![A-Z0-9])))?")


def limpar(texto: object) -> str:
    """Maiúsculas, sem acentos e sem espaços a mais."""
    sem = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", sem).strip().upper()


def ler_numero(texto: object) -> float | None:
    """«19», «19,6» ou «19.6»; ``None`` quando não é um número maior do que zero."""
    try:
        valor = float(str(texto).strip().replace(",", "."))
    except ValueError:
        return None
    return valor if 0 < valor < 100000 else None


def texto_numero(valor: float) -> str:
    return f"{valor:g}"


def texto_espessura(valor: float) -> str:
    """Sempre com dois algarismos: 08, 19; com decimais, um ponto: 19.6."""
    return f"{int(valor):02d}" if valor == int(valor) else texto_numero(valor)


@dataclass(frozen=True)
class Placa:
    """As características que identificam uma placa."""

    substrato: str = ""
    mr: bool = False
    revestimento: str = ""
    cor: str = ""
    referencia: str = ""
    acabamento: str = ""
    espessura: float = 0.0
    fabricante: str = ""


@dataclass(frozen=True)
class Chave:
    """O que se compara entre sistemas. Sem referência (folha, cru, 84V…) usam-se as palavras."""

    substrato: str
    mr: bool
    revestimento: str
    referencia: str
    acabamento: str
    espessura: float
    palavras: frozenset[str]


def _tokens(texto: str) -> list[str]:
    return [_SINONIMOS.get(t, t) for t in re.split(r"[^A-Z0-9.,]+", texto) if t]


def _partes(texto: object):
    limpo = limpar(texto)
    medidas = _MEDIDAS.search(limpo)
    espessuras = _ESPESSURA_MM.findall(limpo)
    valor = medidas[3] if medidas else (espessuras[-1] if espessuras else None)
    espessura = ler_numero(valor) if valor else None
    if not espessura:
        return None
    resto = _ESPESSURA_MM.sub(" ", _MEDIDAS.sub(" ", limpo))
    return resto, _tokens(resto), espessura


def chave_da_placa(texto: object) -> Chave | None:
    """A chave de um nome do iMos, Woodstore, PHC ou Matérias-Primas; ``None`` sem espessura."""
    partes = _partes(texto)
    if partes is None:
        return None
    resto, tokens, espessura = partes
    achada = _REFERENCIA.search(resto)
    substrato = next((t for t in tokens if t in SUBSTRATOS), "")
    revestimento = next((r for r in _REVESTIMENTOS_LIDOS if r in tokens), "")
    ignorar = {substrato, revestimento, "MR", "STD"}
    return Chave(
        substrato=substrato, mr="MR" in tokens, revestimento=revestimento,
        referencia=achada[1] if achada else "", acabamento=(achada[2] or achada[3] or "") if achada else "",
        espessura=espessura,
        palavras=frozenset(t for t in tokens if t not in ignorar
                           and (not achada or t in _DISTINGUEM)),
    )


def medida_da_chapa(texto: object) -> tuple[float, float] | None:
    """(comprimento, largura) escritos num nome do PHC: ``… 2800X2070X19``."""
    achada = _MEDIDAS.search(limpar(texto))
    return (float(achada[1]), float(achada[2])) if achada else None


def diferencas(a: Chave, b: Chave) -> list[str]:
    """Em que é que duas placas da mesma cor diferem, para mostrar nas «parecidas»."""
    lista = []
    if a.espessura != b.espessura:
        lista.append("outra espessura")
    if a.acabamento != b.acabamento:
        lista.append("outro acabamento")
    if a.mr != b.mr:
        lista.append("standard / hidrófugo")
    if a.revestimento != b.revestimento:
        lista.append("outro revestimento")
    if a.substrato != b.substrato:
        lista.append("outro substrato")
    if a.palavras != b.palavras:
        lista.append("outra composição")
    return lista


def mesma_cor(a: Chave, b: Chave) -> bool:
    if a.referencia or b.referencia:
        return a.referencia == b.referencia
    return bool(a.palavras) and a.palavras == b.palavras


def ler_placa(texto: object, fabricante: str = "") -> Placa | None:
    """As características lidas de um nome, para encher o formulário."""
    chave = chave_da_placa(texto)
    if chave is None:
        return None
    resto = _partes(texto)[0]
    tipos = {"MR", "STD", "PLACA", *SUBSTRATOS, *_REVESTIMENTOS_LIDOS}
    palavras = [t for t in _tokens(resto) if t not in tipos]
    referencia, acabamento = chave.referencia, chave.acabamento
    cores = [p for p in palavras if p.isalpha() and len(p) >= 4]
    cor = cores[0] if cores else ""
    if not referencia:
        # Folha: «CARVALHO US ALD/B». Outras: «CARVALHO 84V», ou só palavras («LINHO CANCUN»).
        restantes = palavras[palavras.index(cor) + 1:] if cor else palavras
        if chave.revestimento != "FOLH":
            inicio = next((i for i, p in enumerate(restantes) if not p.isalpha()), None)
            if inicio is None:
                cor, restantes = " ".join([cor, *restantes]).strip(), []
            else:
                restantes = restantes[inicio:]
        if restantes:
            referencia, acabamento = restantes[0], "/".join(restantes[1:])
    return Placa(
        substrato=chave.substrato, mr=chave.mr, revestimento=chave.revestimento, cor=cor,
        referencia=referencia, acabamento=acabamento, espessura=chave.espessura,
        fabricante=fabricante,
    )


def _juntar(*partes: str) -> str:
    return "_".join(p for p in partes if p)


def _referencia(placa: Placa) -> str:
    referencia = limpar(placa.referencia).replace(" ", "")
    if referencia.isdigit():
        return _LETRAS_FABRICANTE.get(placa.fabricante, "") + referencia
    return referencia


def _referencia_e_acabamento(placa: Placa) -> str:
    referencia, acabamento = _referencia(placa), limpar(placa.acabamento).replace(" ", "")
    if referencia and acabamento:
        return referencia + ("_" if placa.revestimento == "FOLH" else "/") + acabamento
    return referencia or acabamento


def descricao_1(placa: Placa) -> str:
    """``AGL_MR_MLM_CINZA_L166/SC_16MM``: o Material code do Woodstore."""
    cru = placa.revestimento == "CRU"
    return _juntar(
        "CONTRAPLACADO" if placa.substrato == "CTP" else placa.substrato,
        "MR" if placa.mr else ("STD" if cru else ""),
        placa.revestimento,
        "" if cru else limpar(placa.cor).replace(" ", "_"),
        "" if cru else _referencia_e_acabamento(placa),
        texto_espessura(placa.espessura) + "MM",
    )


def nome_organizer(placa: Placa) -> str:
    """O mesmo com a cor em 4 letras e a referência colada ao acabamento (30 caracteres)."""
    cru = placa.revestimento == "CRU"
    cor = "" if cru else "_".join(p[:4] for p in limpar(placa.cor).split())
    ref = "" if cru else re.sub(r"[^A-Z0-9]", "", _referencia_e_acabamento(placa))
    return _juntar(placa.substrato, "MR" if placa.mr else ("STD" if cru else ""),
                   placa.revestimento, cor, ref, f"{int(placa.espessura):02d}MM")


def descricao_2(codigo: str, fabricante: str = "") -> str:
    """O texto comercial: a cor por extenso (com o nome comercial, se o código o tiver)."""
    chave = chave_da_placa(codigo)
    if chave is None:
        return ""
    tipos = {"MR", "STD", *SUBSTRATOS, *_REVESTIMENTOS_LIDOS}
    palavras = [t for t in _tokens(_partes(codigo)[0]) if t not in tipos
                and t not in (chave.referencia, chave.acabamento)]
    if chave.revestimento == "CRU" or not palavras:
        palavras = [SUBSTRATOS.get(chave.substrato, ""), REVESTIMENTOS.get(chave.revestimento, "")]
        palavras = [limpar(p.split(" (")[0]) for p in palavras if p]
    partes = [*palavras, "HIDROFUGO" if chave.mr else "", limpar(fabricante),
              f"{texto_espessura(chave.espessura)}MM"]
    texto = " ".join(p for p in partes if p)
    if len(texto) > MAX_DESCRICAO_2 and fabricante:   # o fabricante tem um campo só para ele
        texto = " ".join(p for p in partes if p and p != limpar(fabricante))
    return texto[:MAX_DESCRICAO_2].rstrip()


def descricao_phc(codigo: str, comprimento: float, largura: float) -> str:
    """Como o PHC as escreve: ``AGL MLM CINZA L166/SC 2800X2070X16``."""
    chave = chave_da_placa(codigo)
    if chave is None:
        return ""
    nome = re.sub(r"_?\d+(?:[.,]\d+)?\s*MM$", "", limpar(codigo)).replace("_", " ")
    return (f"{nome} {texto_numero(comprimento)}X{texto_numero(largura)}"
            f"X{texto_numero(chave.espessura)}")


def fabricante_provavel(referencia: str) -> str:
    """O fabricante pela forma da referência. É só uma sugestão, que se pode mudar."""
    referencia = limpar(referencia)
    if re.fullmatch(r"[HFUW]\d{3,4}", referencia):
        return "EGGER"
    if re.fullmatch(r"[BLM]\d{3,4}", referencia):
        return "SONAE"
    return ""


def fabricante_normalizado(texto: object) -> str:
    """SONNAE, SOANE e sonae são a mesma casa."""
    nome = limpar(texto)
    return "SONAE" if nome in {"SONNAE", "SOANE", "SONAE INNOVUS", "INNOVUS"} else nome


def problemas_do_nome(nome: str, desc1: str, desc2: str) -> list[str]:
    """O que impede de criar a placa com estes textos."""
    problemas = []
    for titulo, texto, limite in (("Nome no Organizer", nome, MAX_NOME_IMOS),
                                  ("Descrição 1", desc1, MAX_DESCRICAO),
                                  ("Descrição 2", desc2, MAX_DESCRICAO_2)):
        if not texto.strip():
            problemas.append(f"{titulo}: falta preencher.")
        elif len(texto) > limite:
            problemas.append(f"{titulo}: tem {len(texto)} caracteres e o máximo é {limite}.")
    if nome and not re.fullmatch(r"[A-Z0-9_.]+", nome):
        problemas.append("Nome no Organizer: só letras sem acentos, algarismos, «_» e «.».")
    if desc1 and not re.fullmatch(r"[A-Z0-9_./]+", desc1):
        problemas.append("Descrição 1: só letras sem acentos, algarismos, «_», «.» e «/».")
    return problemas
