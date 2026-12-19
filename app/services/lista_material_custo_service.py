"""Custo da obra a partir da Lista Material Integrada (separador «Custo da obra»).

Pedido e respostas do Paulo (01-12-2026, estudo
``LE_CLAUDE\\...\\01_Lista_Material_Integrada\\CUSTEIO_OBRA_estudo_v1_20261201.md``):

* Placas: o consumo do **Cut-Rite** (m² das placas inteiras ``FM…`` + restos ``X…`` que o
  plano usou; registos MAT1/PTN1 do ``.ptn`` e BRD1 do ``.brd``). Sem plano: m² das peças
  + desperdício.
* Orlas sem Ref PHC: preço pela **família** das Matérias-Primas (``ORL…``, €/m² × fita),
  com aviso; nunca ficam vazias.
* Ferragens: o preço provisório do iMos entra, com a origem à vista.
* Lacagens: €/m² das Matérias-Primas (``LACAGEM … (1 FACE)/(2 FACES)``), com aviso.
* Horas: 1.º Streamlit (registadas), 2.º estimadas do Streamlit, 3.º à mão.
* Desenho e lista: o tempo que o Martelo mede no iMos e na lista; €/h da máquina
  «Desenho e plano de corte» (a dos orçamentos).
* Margens da Análise, editáveis só nesta obra; comparação com o preço do **orçamento**.

Tudo aqui é puro (sem Qt nem base): quem chama junta as fontes e grava ``lista["custo"]``.
"""

from __future__ import annotations

import csv
import io
import math
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Categorias, margens e cores (as do mockup aprovado a 01-12-2026)
# ---------------------------------------------------------------------------

#: (código, nome, margem por defeito %, cor). Margens = as da Análise (Custo_V3).
CATEGORIAS: tuple[tuple[str, str, float, str], ...] = (
    ("placas", "Placas", 0, "#8B6F4E"),
    ("orlas", "Orlas", 10, "#C49A5A"),
    ("ferragens", "Ferragens", 15, "#4F7A8C"),
    ("perfis", "Perfis e calhas (SPP)", 15, "#7E8F5A"),
    ("comprados", "Comprados", 10, "#A8695B"),
    ("lacagens", "Lacagens", 10, "#B9A27A"),
    ("producao", "Produção (fábrica)", 12, "#5A3E2B"),
    ("preparacao", "Preparação (CAD + lista)", 12, "#9C8FA6"),
    ("extras", "Extras", 10, "#6F8F8A"),
)
NOME_CATEGORIA = {c: n for c, n, _m, _k in CATEGORIAS}
COR_CATEGORIA = {c: k for c, _n, _m, k in CATEGORIAS}
MARGENS_PADRAO = {c: m for c, _n, m, _k in CATEGORIAS}
COEFICIENTE_PADRAO = 10.0
CATEGORIAS_MATERIAIS = ("placas", "orlas", "ferragens", "perfis", "comprados", "lacagens")
CATEGORIAS_HORAS = ("producao", "preparacao")

# Origens do preço (a cor do «chip» na tabela e o gráfico «Origem dos preços»).
ORIGEM_MP = "Matérias-Primas"
ORIGEM_PHC = "PHC"
ORIGEM_IMOS = "iMos (provisório)"
ORIGEM_FAMILIA = "Família (sugerido)"
ORIGEM_STREAMLIT = "Streamlit"
ORIGEM_ESTIMADO = "Estimado (Streamlit)"
ORIGEM_MEDIDO = "Medido no Martelo"
ORIGEM_MAO = "À mão"
ORIGEM_LISTA = "Lista"
ORIGEM_SEM = "Sem preço"
#: Placa sem preço nas Matérias-Primas, com o preço do PHC de uma placa só «parecida» no
#: Woodstore (o código não é igual ao material): a confirmar.
ORIGEM_PHC_PARECIDA = "PHC (placa parecida)"

#: Origens que pedem confirmação (amarelo + aviso): o utilizador decide se fica.
ORIGENS_A_CONFIRMAR = (ORIGEM_IMOS, ORIGEM_FAMILIA, ORIGEM_ESTIMADO, ORIGEM_PHC_PARECIDA)

DESPERDICIO_PADRAO = 20.0


def _f(valor) -> float:
    try:
        numero = float(str(valor).strip().replace(",", "."))
    except (TypeError, ValueError):
        return 0.0
    return numero if math.isfinite(numero) else 0.0


def _agora() -> str:
    return datetime.now().strftime("%d-%m-%Y %H:%M")


# ---------------------------------------------------------------------------
# Cut-Rite: consumo de placas por obra (placas inteiras FM + restos X)
# ---------------------------------------------------------------------------

@dataclass
class ConsumoMaterial:
    material: str
    m2: float = 0.0                 # o do Cut-Rite (MAT1 campo 11, «Resumo painéis»)
    m2_placas: float = 0.0          # placas inteiras (código FM…)
    m2_restos: float = 0.0          # restos aproveitados do Woodstore (código X…)
    n_placas: int = 0
    n_restos: int = 0
    paineis: list[dict] = field(default_factory=list)   # código, comp, larg, qt, m2
    planos: list[str] = field(default_factory=list)


def _linhas_csv(texto: str) -> list[list[str]]:
    return [r for r in csv.reader(io.StringIO(texto)) if r]


def ler_paineis_brd(texto: str) -> list[dict]:
    """As placas do stock do plano (``.brd``), pela ordem do ficheiro: o nº de cada uma
    (1, 2, 3…) é o que o ``.ptn`` usa nos PTN1."""
    paineis = []
    for r in _linhas_csv(texto):
        if r[0] != "BRD1" or len(r) < 6:
            continue
        paineis.append({"codigo": r[1].strip(), "material": r[2].strip(),
                        "comp": _f(r[3]), "larg": _f(r[4])})
    return paineis


def placas_usadas_ptn(texto: str) -> dict[int, int]:
    """Nº da placa no ``.brd`` → quantas o plano usou (soma dos padrões PTN1)."""
    usadas: dict[int, int] = {}
    for r in _linhas_csv(texto):
        if r[0] != "PTN1" or len(r) < 4:
            continue
        try:
            indice, qt = int(r[1]), int(float(r[3]))
        except ValueError:
            continue
        usadas[indice] = usadas.get(indice, 0) + qt
    return usadas


def consumo_do_plano(texto_ptn: str, texto_brd: str, nome: str = "") -> dict[str, ConsumoMaterial]:
    """Consumo por material de UM plano: o total do MAT1 (o mesmo do «Resumo painéis») e,
    quando o ``.brd`` bate certo, a divisão placas inteiras (FM) / restos (X)."""
    resultado: dict[str, ConsumoMaterial] = {}
    for r in _linhas_csv(texto_ptn):
        if r[0] == "MAT1" and len(r) >= 12 and r[1].strip():
            c = resultado.setdefault(r[1].strip(), ConsumoMaterial(r[1].strip()))
            c.m2 += _f(r[11])
            if nome and nome not in c.planos:
                c.planos.append(nome)
    paineis = ler_paineis_brd(texto_brd) if texto_brd else []
    for indice, qt in placas_usadas_ptn(texto_ptn).items():
        if not 1 <= indice <= len(paineis) or qt <= 0:
            continue
        p = paineis[indice - 1]
        c = resultado.setdefault(p["material"], ConsumoMaterial(p["material"]))
        m2 = p["comp"] * p["larg"] * qt / 1e6
        c.paineis.append({"codigo": p["codigo"], "comp": p["comp"], "larg": p["larg"],
                          "qt": qt, "m2": m2})
        if p["codigo"].upper().startswith("X"):
            c.m2_restos += m2
            c.n_restos += qt
        else:
            c.m2_placas += m2
            c.n_placas += qt
    return resultado


def somar_consumos(partes: list[dict[str, ConsumoMaterial]]) -> dict[str, ConsumoMaterial]:
    total: dict[str, ConsumoMaterial] = {}
    for parte in partes:
        for nome, c in parte.items():
            t = total.setdefault(nome, ConsumoMaterial(nome))
            t.m2 += c.m2
            t.m2_placas += c.m2_placas
            t.m2_restos += c.m2_restos
            t.n_placas += c.n_placas
            t.n_restos += c.n_restos
            t.paineis.extend(c.paineis)
            t.planos.extend(p for p in c.planos if p not in t.planos)
    return total


_PLANO = re.compile(r"^(\d+)_(\d{2})_(\d{2})_(\d{2})_(.+)$")
_OBRA = re.compile(r"^(_?\d+)_(\d{2})_(\d{2})_(.+)$")


def planos_da_obra(pasta: Path, obra: str, plano: str = "") -> list[Path]:
    """Os ``.ptn`` dos planos desta versão da obra (``1958_01_01_26_JF_VIVA``,
    ``1958_01_02_26_JF_VIVA``…). ``plano`` = o «Nome Plano CUT-RITE» da Produção; sem ele,
    tira-se da obra (``1958_01_26_JF_VIVA``)."""
    pasta = Path(pasta)
    m = _PLANO.match(str(plano or "").strip())
    if m:
        ordem, versao, _p, ano, cliente = m.groups()
    else:
        m = _OBRA.match(str(obra or "").strip())
        if not m:
            return []
        ordem, versao, ano, cliente = m.groups()
    if not pasta.is_dir():
        return []
    padrao = f"{ordem}_{versao}_*_{ano}_{cliente}.ptn"
    return sorted(p for p in pasta.glob(padrao)
                  if _PLANO.match(p.stem) and _PLANO.match(p.stem).group(5) == cliente)


def consumo_cutrite(pasta: Path, obra: str, plano: str = "") -> tuple[dict[str, ConsumoMaterial], list[str]]:
    """Consumo de placas da obra no Cut-Rite (todos os planos da versão). Só lê ficheiros."""
    partes, avisos = [], []
    for ptn in planos_da_obra(pasta, obra, plano):
        try:
            texto_ptn = ptn.read_bytes().decode("cp1252")
            brd = ptn.with_suffix(".brd")
            texto_brd = brd.read_bytes().decode("cp1252") if brd.is_file() else ""
        except OSError as erro:
            avisos.append(f"{ptn.name}: não foi possível ler ({erro}).")
            continue
        if not texto_brd:
            avisos.append(f"{ptn.stem}: sem o .brd; só o total por material (sem placas/restos).")
        partes.append(consumo_do_plano(texto_ptn, texto_brd, ptn.stem))
    return somar_consumos(partes), avisos


# ---------------------------------------------------------------------------
# A linha de custo
# ---------------------------------------------------------------------------

@dataclass
class LinhaCusto:
    chave: str
    cat: str
    descricao: str
    qt: float
    un: str
    preco: float = 0.0
    origem: str = ""
    ref: str = ""
    conta: str = ""                     # «12 placas + 3 restos = 40,32 m²», «172 ml × 22 mm»…
    aviso: str = ""                     # porque o preço é a confirmar
    estimadas: float | None = None      # horas estimadas (produção / preparação)
    incluir: bool = True
    editadas: dict = field(default_factory=dict)   # campo → valor calculado (antes da edição)
    fixado: str = ""                    # «01-12-2026 10:32» quando o preço vem da fotografia
    manual: bool = False                # linha extra escrita à mão

    @property
    def custo(self) -> float:
        return self.qt * self.preco if self.incluir else 0.0

    @property
    def sem_preco(self) -> bool:
        return self.incluir and self.preco <= 0 and self.qt > 0

    @property
    def a_confirmar(self) -> bool:
        return self.incluir and self.origem in ORIGENS_A_CONFIRMAR and "preco" not in self.editadas


# ---------------------------------------------------------------------------
# Placas
# ---------------------------------------------------------------------------

def _aviso_placa(preco: float, origem: str) -> str:
    if preco <= 0:
        return ("Material sem preço nas Matérias-Primas nem no PHC (código do Woodstore): "
                "escreva o €/m² ou associe-o na Análise da Lista Material.")
    if origem == ORIGEM_PHC_PARECIDA:
        return "Preço do PHC de uma placa só parecida no Woodstore: confirme ou escreva o €/m²."
    return ""


def linhas_placas(resumo_placas: list[dict], consumo: dict[str, ConsumoMaterial],
                  precos: dict[str, tuple[float, str, str]],
                  desperdicio: float = DESPERDICIO_PADRAO) -> list[LinhaCusto]:
    """Uma linha por material. Com plano no Cut-Rite conta o consumo dele; sem plano, os m²
    das peças + desperdício. ``precos``: material → (€/m², origem, ref)."""
    linhas = []
    materiais = list(dict.fromkeys([g["material"] for g in resumo_placas] + list(consumo)))
    m2_lista = {g["material"]: g["m2"] for g in resumo_placas}
    for material in materiais:
        preco, origem, ref = precos.get(material, (0.0, "", ""))
        c = consumo.get(material)
        if c and c.m2 > 0:
            qt = c.m2
            partes = []
            if c.n_placas:
                partes.append(f"{c.n_placas} placa{'s' if c.n_placas != 1 else ''} "
                              f"{_num(c.m2_placas)} m²")
            if c.n_restos:
                partes.append(f"{c.n_restos} resto{'s' if c.n_restos != 1 else ''} "
                              f"{_num(c.m2_restos)} m²")
            conta = "Cut-Rite: " + (" + ".join(partes) if partes else f"{_num(c.m2)} m²")
            if partes and abs(c.m2_placas + c.m2_restos - c.m2) > 0.05:
                conta += f" (total do plano {_num(c.m2)} m²)"
        else:
            m2 = m2_lista.get(material, 0.0)
            qt = m2 * (1 + desperdicio / 100)
            conta = f"Sem plano no Cut-Rite: {_num(m2)} m² das peças + {desperdicio:g} %"
        linhas.append(LinhaCusto(
            chave=f"placa:{material}", cat="placas", descricao=material, qt=qt, un="m²",
            preco=preco, origem=origem if preco > 0 else ORIGEM_SEM, ref=ref, conta=conta,
            aviso=_aviso_placa(preco, origem)))
    return linhas


# ---------------------------------------------------------------------------
# Orlas: Ref PHC → família das Matérias-Primas → família sugerida
# ---------------------------------------------------------------------------

_CORES_LISAS = ("BRANCO", "CINZA", "LINHO", "PRETO", "ANTRACITE", "MAGNOLIA", "CREME", "AREIA",
                "BEGE", "GRAFITE", "AZUL", "VERDE", "VERMELHO", "AMARELO", "ROSA")


def familia_sugerida(espessura: float, texto: str, familias: dict[str, dict]) -> str:
    """A família ``ORL…`` mais provável: ABS 2 mm, PVC 1,0 ou PVC 0,4; madeiras ou lisas
    pela cor no nome (do material ou da orla). "" = não há nenhuma com preço."""
    texto = str(texto or "").upper()
    lisa = any(c in texto for c in _CORES_LISAS)

    def procurar(*palavras):
        for ref, info in sorted(familias.items()):
            desc = str(info.get("descricao", "")).upper()
            if info.get("preco", 0) > 0 and all(p in desc for p in palavras):
                return ref
        return ""

    if "ABS" in texto or espessura >= 1.5:
        return procurar("ABS") or procurar("1.0", "MADEIRA")
    grossa = "1.0" if espessura >= 0.8 or espessura == 0 else "0.4"
    if lisa:
        return procurar(grossa, "BRANCO") or procurar(grossa)
    return procurar(grossa, "MADEIRA") or procurar(grossa)


def preco_orla(e: dict, refs_mp: dict, phc: dict, materiais_mp: dict,
               familias: dict[str, dict]) -> tuple[float, str, str, str]:
    """(€/ml, origem, ref, aviso) de uma linha da encomenda de orlas."""
    ref = str(e.get("ref") or "").strip()
    fita = _f(e.get("fita"))
    if ref:
        mp = refs_mp.get(ref) or {}
        if _f(mp.get("preco")) > 0:
            un = str(mp.get("unidade") or "").upper()
            if un == "M2" and fita:
                return _f(mp["preco"]) * fita / 1000, ORIGEM_MP, ref, ""
            if un in ("ML", "M", "MT", ""):
                return _f(mp["preco"]), ORIGEM_MP, ref, ""
        artigo = phc.get(ref.upper()) or {}
        base = _f(artigo.get("Preco_Custo")) or _f(artigo.get("Preco_Ultimo"))
        un = str(artigo.get("Unidade") or "").strip().upper()
        if base > 0 and un in ("ML", "M", "MT", ""):
            return base, ORIGEM_PHC, ref, ""
    esp = _orla_espessura(e)
    familia = ""
    for material in e.get("materiais") or []:
        info = materiais_mp.get(material) or {}
        familia = info.get("orla_04" if 0 < esp < 0.8 else "orla_10", "") or ""
        if familia and _f(familias.get(familia, {}).get("preco")) > 0:
            break
        familia = ""
    como = "a orla indicada para a placa nas Matérias-Primas"
    if not familia:
        familia = familia_sugerida(esp, " ".join([str(e.get("orla", ""))]
                                                 + list(e.get("materiais") or [])), familias)
        como = "sugerida pela espessura e pela cor"
    if familia and fita:
        info = familias[familia]
        preco = _f(info["preco"]) * fita / 1000
        aviso = (f"Sem Ref PHC com preço: {familia} «{info.get('descricao', '')}» "
                 f"({_num(_f(info['preco']), 2)} €/m² × fita {fita:g} mm), {como}. "
                 "Confirme ou escreva o preço.")
        return preco, ORIGEM_FAMILIA, ref, aviso
    return 0.0, ORIGEM_SEM, ref, "Orla sem preço: escreva o €/ml."


def _orla_espessura(e: dict) -> float:
    texto = str(e.get("larg_x_esp") or "")
    if "x" in texto:
        return _f(texto.split("x")[-1])
    achado = re.search(r"(\d+(?:[.,]\d+)?)", str(e.get("orla") or ""))
    return _f(achado.group(1)) if achado else 0.0


def linhas_orlas(encomenda: list[dict], refs_mp: dict, phc: dict, materiais_mp: dict,
                 familias: dict[str, dict]) -> list[LinhaCusto]:
    linhas = []
    for e in encomenda:
        if e.get("removida"):
            continue
        ml = _f(e.get("ml_final"))
        if ml <= 0:
            continue
        preco, origem, ref, aviso = preco_orla(e, refs_mp, phc, materiais_mp, familias)
        nome = str(e.get("orla") or "Orla")
        if e.get("larg_x_esp"):
            nome += f"  {e['larg_x_esp']}"
        if e.get("origem") == "colagem":
            nome += "  (depois de colar)"
        materiais = ", ".join(e.get("materiais") or [])
        linhas.append(LinhaCusto(
            chave=f"orla:{e.get('chave', nome)}", cat="orlas", descricao=nome, qt=ml, un="ml",
            preco=preco, origem=origem, ref=ref, aviso=aviso,
            conta=f"Separador Orlas (encomenda){' · ' + materiais if materiais else ''}"))
    return linhas


# ---------------------------------------------------------------------------
# Ferragens, perfis e comprados (o preço já vem do separador Ferragens)
# ---------------------------------------------------------------------------

#: Tipo da ferragem na lista → categoria do custo.
CAT_DO_TIPO = {"ferragem": "ferragens", "spp": "perfis", "comprado": "comprados",
               "extra": "ferragens"}


def origem_ferragem(origem: str) -> str:
    texto = str(origem or "")
    if texto.startswith("iMos"):
        return ORIGEM_IMOS
    if texto == "lista":
        return ORIGEM_LISTA
    if texto.startswith("Mat"):
        return ORIGEM_MP
    if texto == "PHC":
        return ORIGEM_PHC
    return ORIGEM_SEM


def linhas_ferragens(ferragens: list[dict], precos: dict[str, tuple[float, str]]) -> list[LinhaCusto]:
    """``precos``: chave da ferragem → (preço, origem) de ``lmi.preco_ferragem``."""
    linhas = []
    for g in ferragens:
        if g.get("removida") or g.get("fora_da_lista"):
            continue
        qt = _f(g.get("qt"))
        if qt <= 0:
            continue
        preco, origem = precos.get(g.get("chave", ""), (0.0, ""))
        origem = origem_ferragem(origem) if preco > 0 else ORIGEM_SEM
        aviso = ""
        if origem == ORIGEM_IMOS:
            aviso = "Preço do iMos (não é atualizado com frequência): confirme ou escreva o preço."
        elif origem == ORIGEM_SEM:
            aviso = "Sem preço nas Matérias-Primas, no PHC nem no iMos: escreva o preço."
        cat = CAT_DO_TIPO.get(str(g.get("tipo") or ""), "ferragens")
        descricao = str(g.get("descricao") or g.get("ref_fornecedor") or g.get("ref_phc") or "Ferragem")
        linhas.append(LinhaCusto(
            chave=f"ferr:{g.get('chave', descricao)}", cat=cat, descricao=descricao, qt=qt,
            un=str(g.get("un") or "UN"), preco=preco, origem=origem,
            ref=str(g.get("ref_phc") or ""), aviso=aviso,
            conta=str(g.get("artigo_principal") or "")))
    return linhas


# ---------------------------------------------------------------------------
# Lacagens: m² por Tipo_Lacagem, €/m² das Matérias-Primas
# ---------------------------------------------------------------------------

def faces_do_tipo(tipo: str) -> int:
    """«B-2 Face + Topos» → 2; os outros tipos da lista → 1."""
    return 2 if re.search(r"\b2\s*FACE", str(tipo or "").upper()) else 1


def lacagem_mp(tipo: str, cor: str, lacagens_mp: dict[str, dict]) -> str:
    """A matéria-prima ``LACAGEM …`` para o tipo e a cor: RAL se a cor tiver «RAL» e não for
    branco, senão BRANCO MATE; 1 ou 2 faces pelo tipo. "" = nenhuma com preço."""
    faces = faces_do_tipo(tipo)
    cor = str(cor or "").upper()
    ral = "RAL" in cor and "BRANCO" not in cor
    alvo_cor = "RAL" if ral else "BRANCO"
    alvo_face = "2 FACE" if faces == 2 else "1 FACE"
    candidatos = [(ref, info) for ref, info in sorted(lacagens_mp.items())
                  if _f(info.get("preco")) > 0 and alvo_face in str(info.get("descricao", "")).upper()]
    for ref, info in candidatos:
        if alvo_cor in str(info.get("descricao", "")).upper():
            return ref
    return candidatos[0][0] if candidatos else ""


def linhas_lacagens(pecas: list[dict], cor: str, lacagens_mp: dict[str, dict]) -> list[LinhaCusto]:
    """``pecas``: as linhas da lista que vão à lacagem (``lmi.candidatas_lacagem``)."""
    grupos: dict[str, dict] = {}
    for linha in pecas:
        v = linha.get("v", {})
        tipo = str(v.get("Tipo_Lacagem", "") or "").strip()
        g = grupos.setdefault(tipo, {"m2": 0.0, "pecas": 0})
        g["m2"] += _f(v.get("Comp.")) * _f(v.get("Larg.")) * _f(v.get("Qt.")) / 1e6
        g["pecas"] += int(_f(v.get("Qt.")))
    linhas = []
    for tipo, g in grupos.items():
        ref = lacagem_mp(tipo or "1 Face", cor, lacagens_mp)
        info = lacagens_mp.get(ref, {})
        preco = _f(info.get("preco"))
        nome = tipo or "Sem Tipo_Lacagem (conta 1 face)"
        aviso = (f"Preço sugerido: {ref} «{info.get('descricao', '')}». Confirme ou escreva o €/m²."
                 if preco else "Sem lacagem com preço nas Matérias-Primas: escreva o €/m².")
        linhas.append(LinhaCusto(
            chave=f"lacagem:{tipo or '-'}", cat="lacagens", descricao=f"Lacagem — {nome}",
            qt=g["m2"], un="m²", preco=preco, origem=ORIGEM_FAMILIA if preco else ORIGEM_SEM,
            ref=ref, aviso=aviso,
            conta=f"{g['pecas']} peça(s), {faces_do_tipo(tipo)} face(s), cor «{cor or '—'}»"))
    return linhas


# ---------------------------------------------------------------------------
# Produção (Streamlit) e preparação (desenho, lista, Cut-Rite)
# ---------------------------------------------------------------------------

#: Setores da fábrica, pela ordem do trabalho (os do Streamlit).
SETORES = (("corte", "Corte"), ("orlagem", "Orlagem"), ("cnc", "CNC"), ("montagem", "Montagem"),
           ("embalagem", "Embalagem"), ("expedicao", "Expedição"))


def linhas_producao(tempos: dict | None, tarifa) -> list[LinhaCusto]:
    """Uma linha por setor e máquina com horas registadas no Streamlit; setor sem horas:
    as estimadas do Streamlit (a confirmar) ou 0 h para escrever à mão.

    ``tempos``: o resultado de ``tempos_lista_material_service.fetch`` (gravado na lista).
    ``tarifa(linha_streamlit) -> (€/h, «código — nome»)``."""
    tempos = tempos or {}
    setores = {s["sector"]: s for s in tempos.get("sectors", [])}
    por_setor: dict[str, list[dict]] = {}
    for l in tempos.get("lines", []):
        if l.get("sector") in dict(SETORES) and _f(l.get("quantity")) > 0:
            por_setor.setdefault(l["sector"], []).append(l)
    linhas = []
    for setor, nome in SETORES:
        info = setores.get(setor, {})
        estimadas = _f(info.get("estimated")) if info.get("estimated") is not None else None
        if str(info.get("state", "")).startswith("Não aplicável") and not por_setor.get(setor):
            continue
        registos = por_setor.get(setor, [])
        if registos:
            for i, l in enumerate(registos):
                preco, maquina = tarifa(l)
                linhas.append(LinhaCusto(
                    chave=f"prod:{setor}|{l.get('machine') or ''}", cat="producao",
                    descricao=f"{nome} — {l.get('machine') or 'máquina por identificar'}",
                    qt=_f(l.get("quantity")), un="h", preco=preco,
                    origem=ORIGEM_STREAMLIT if preco else ORIGEM_SEM, ref=maquina,
                    estimadas=estimadas if i == 0 else None,
                    conta=f"Horas registadas no Streamlit · {info.get('state', '')}".rstrip(" ·"),
                    aviso="" if preco else "Máquina sem €/h no Martelo (Configurações › Operações / Máquinas)."))
            continue
        preco, maquina = tarifa({"sector": setor, "machine": ""})
        if estimadas:
            qt, origem, conta = estimadas, ORIGEM_ESTIMADO, "Sem horas registadas: contam as estimadas do Streamlit"
            aviso = "Horas estimadas (ainda sem registo no Streamlit): confirme ou escreva as horas."
        else:
            qt, origem = 0.0, ORIGEM_MAO
            conta = "Sem horas no Streamlit: escreva as horas" if tempos else \
                "Tempos do Streamlit ainda não consultados"
            aviso = ""
        linhas.append(LinhaCusto(
            chave=f"prod:{setor}|", cat="producao", descricao=nome, qt=qt, un="h", preco=preco,
            origem=origem if preco else ORIGEM_SEM, ref=maquina, estimadas=estimadas,
            conta=conta, aviso=aviso))
    return linhas


def linhas_preparacao(tempos: dict | None, medido_desenho_s: int, medido_lista_s: int,
                      preco_hora: float, maquina: str = "") -> list[LinhaCusto]:
    """Desenho no iMos e lista material: o tempo medido pelo Martelo (o Paulo, 01-12); o
    Caderno de Encargos do Streamlit fica ao lado. Plano de corte: o Cut-Rite do Caderno."""
    tempos = tempos or {}
    ce = {s["sector"]: _f(s.get("hours")) for s in tempos.get("sectors", [])
          if s.get("sector") in ("desenho", "plano_corte")}
    medido_d, medido_l = medido_desenho_s / 3600, medido_lista_s / 3600
    linhas = []

    def linha(chave, nome, medido, caderno, rotulo_caderno):
        if medido > 0:
            qt, origem = medido, ORIGEM_MEDIDO
            conta = f"Medido pelo Martelo: {_horas(medido)}"
            if caderno:
                conta += f" · {rotulo_caderno}: {_horas(caderno)}"
        elif caderno > 0:
            qt, origem, conta = caderno, ORIGEM_STREAMLIT, f"{rotulo_caderno}: {_horas(caderno)}"
        else:
            qt, origem, conta = 0.0, ORIGEM_MAO, "Sem tempo registado: escreva as horas"
        linhas.append(LinhaCusto(
            chave=chave, cat="preparacao", descricao=nome, qt=qt, un="h", preco=preco_hora,
            origem=origem if preco_hora else ORIGEM_SEM, ref=maquina,
            estimadas=caderno or None, conta=conta,
            aviso="" if preco_hora else "Sem €/h: a máquina «Desenho e plano de corte» não tem custo/hora."))

    linha("prep:desenho", "Desenho no iMos (CAD)", medido_d, ce.get("desenho", 0.0),
          "Caderno de Encargos")
    linha("prep:lista", "Lista Material (Excel e Lista Integrada)", medido_l, 0.0, "")
    linha("prep:cutrite", "Plano de corte (Cut-Rite)", 0.0, ce.get("plano_corte", 0.0),
          "Caderno de Encargos")
    return linhas


def _horas(h: float) -> str:
    minutos = int(round(h * 60))
    return f"{minutos // 60} h {minutos % 60:02d} min"


# ---------------------------------------------------------------------------
# Extras, edições, preços fixados
# ---------------------------------------------------------------------------

def linhas_extras(custo: dict) -> list[LinhaCusto]:
    linhas = []
    for e in custo.get("extras", []):
        preco = _f(e.get("preco"))
        linhas.append(LinhaCusto(
            chave=str(e["chave"]), cat="extras", descricao=str(e.get("descricao") or ""),
            qt=_f(e.get("qt")), un=str(e.get("un") or "vb"), preco=preco,
            origem=ORIGEM_MAO if preco else ORIGEM_SEM, incluir=e.get("incluir", True) is not False,
            manual=True, conta=f"Escrita por {e.get('quem', '')} em {e.get('quando', '')}".strip()))
    return linhas


def nova_extra(custo: dict, quem: str = "", descricao: str = "Linha nova") -> dict:
    extras = custo.setdefault("extras", [])
    numero = max((int(str(e["chave"]).split(":")[-1]) for e in extras
                  if str(e.get("chave", "")).split(":")[-1].isdigit()), default=0) + 1
    extra = {"chave": f"extra:{numero}", "descricao": descricao, "qt": 1, "un": "vb",
             "preco": 0, "incluir": True, "quem": quem, "quando": _agora()}
    extras.append(extra)
    return extra


CAMPOS_EDITAVEIS = ("descricao", "qt", "preco", "incluir")


def aplicar(linhas: list[LinhaCusto], custo: dict) -> list[LinhaCusto]:
    """Por cima do calculado: 1.º o preço fixado (fotografia), 2.º o que se escreveu à mão
    nesta obra (descrição, quantidade, preço, incluir). Guarda o calculado em ``editadas``."""
    fixados = custo.get("precos_fixados", {}).get("precos", {})
    quando = custo.get("precos_fixados", {}).get("quando", "")
    edicoes = custo.get("edicoes", {})
    for l in linhas:
        if l.manual:
            continue
        f = fixados.get(l.chave)
        if f is not None and _f(f.get("preco")) > 0:
            if abs(_f(f["preco"]) - l.preco) > 1e-9:
                l.editadas.setdefault("_preco_hoje", l.preco)
            l.preco = _f(f["preco"])
            l.origem = f.get("origem") or l.origem
            l.fixado = quando
        e = edicoes.get(l.chave, {})
        for campo in CAMPOS_EDITAVEIS:
            if campo not in e:
                continue
            atual = getattr(l, campo)
            novo = e[campo] if campo in ("descricao", "incluir") else _f(e[campo])
            if novo != atual:
                l.editadas[campo] = atual
                setattr(l, campo, novo)
                if campo == "preco":
                    l.origem = ORIGEM_MAO
    return linhas


def editar(custo: dict, linha: LinhaCusto, campo: str, valor) -> None:
    """Muda um campo de uma linha só nesta obra (linhas extra: na própria linha)."""
    if linha.manual:
        for e in custo.setdefault("extras", []):
            if e["chave"] == linha.chave:
                e[campo] = valor
        return
    e = custo.setdefault("edicoes", {}).setdefault(linha.chave, {})
    calculado = linha.editadas.get(campo, getattr(linha, campo))
    if (campo in ("descricao", "incluir") and valor == calculado) or \
            (campo in ("qt", "preco") and abs(_f(valor) - _f(calculado)) < 1e-9):
        e.pop(campo, None)
    else:
        e[campo] = valor
    if not e:
        custo["edicoes"].pop(linha.chave, None)


def repor(custo: dict, chave: str, campo: str | None = None) -> None:
    e = custo.get("edicoes", {}).get(chave)
    if e is None:
        return
    if campo is None:
        custo["edicoes"].pop(chave, None)
    else:
        e.pop(campo, None)
        if not e:
            custo["edicoes"].pop(chave, None)


def fixar_precos(custo: dict, calculadas: list[LinhaCusto], quem: str = "") -> int:
    """Fotografia dos preços de hoje. ``calculadas``: as linhas SEM ``aplicar`` (os preços
    escritos à mão continuam por cima, nas edições)."""
    precos = {l.chave: {"preco": l.preco, "origem": l.origem} for l in calculadas
              if not l.manual and l.cat not in CATEGORIAS_HORAS and l.preco > 0}
    custo["precos_fixados"] = {"quando": _agora(), "quem": quem, "precos": precos}
    return len(precos)


@dataclass
class Diferenca:
    chave: str
    descricao: str
    fixado: float
    hoje: float
    origem: str


def diferencas_de_preco(calculadas: list[LinhaCusto], custo: dict) -> list[Diferenca]:
    """Os preços fixados que hoje são outros (``calculadas``: SEM ``aplicar``)."""
    fixados = custo.get("precos_fixados", {}).get("precos", {})
    resultado = []
    for l in calculadas:
        f = fixados.get(l.chave)
        if f is None or l.preco <= 0:
            continue
        if abs(_f(f.get("preco")) - l.preco) > 0.0005:
            resultado.append(Diferenca(l.chave, l.descricao, _f(f.get("preco")), l.preco, l.origem))
    return resultado


def aplicar_precos_de_hoje(custo: dict, diferencas: list[Diferenca]) -> int:
    fixados = custo.setdefault("precos_fixados", {}).setdefault("precos", {})
    for d in diferencas:
        fixados[d.chave] = {"preco": d.hoje, "origem": d.origem}
    if diferencas:
        custo["precos_fixados"]["quando"] = _agora()
    return len(diferencas)


# ---------------------------------------------------------------------------
# Totais e painel
# ---------------------------------------------------------------------------

@dataclass
class Resumo:
    por_cat: dict[str, dict]
    custo: float
    com_margens: float
    coeficiente: float
    valor_coeficiente: float
    sugerido: float
    materiais: float
    horas_custo: float
    horas: float
    sem_preco: int
    a_confirmar: int


def margens(custo: dict) -> dict[str, float]:
    proprias = custo.get("margens", {})
    return {c: _f(proprias[c]) if c in proprias else m for c, m in MARGENS_PADRAO.items()}


def coeficiente(custo: dict) -> float:
    return _f(custo["coeficiente"]) if "coeficiente" in custo else COEFICIENTE_PADRAO


def resumir(linhas: list[LinhaCusto], custo: dict) -> Resumo:
    m = margens(custo)
    por_cat = {c: {"custo": 0.0, "linhas": 0, "sem_preco": 0, "a_confirmar": 0, "margem": m[c]}
               for c, *_ in CATEGORIAS}
    for l in linhas:
        g = por_cat.setdefault(l.cat, {"custo": 0.0, "linhas": 0, "sem_preco": 0,
                                       "a_confirmar": 0, "margem": 0.0})
        g["linhas"] += 1
        g["custo"] += l.custo
        g["sem_preco"] += 1 if l.sem_preco else 0
        g["a_confirmar"] += 1 if l.a_confirmar else 0
    total = com = 0.0
    for g in por_cat.values():
        g["com_margem"] = g["custo"] * (1 + g["margem"] / 100)
        total += g["custo"]
        com += g["com_margem"]
    coef = coeficiente(custo)
    valor_coef = com * coef / 100
    return Resumo(
        por_cat=por_cat, custo=total, com_margens=com, coeficiente=coef,
        valor_coeficiente=valor_coef, sugerido=com + valor_coef,
        materiais=sum(por_cat[c]["custo"] for c in CATEGORIAS_MATERIAIS),
        horas_custo=total - sum(por_cat[c]["custo"] for c in CATEGORIAS_MATERIAIS),
        horas=sum(l.qt for l in linhas if l.un == "h" and l.incluir),
        sem_preco=sum(g["sem_preco"] for g in por_cat.values()),
        a_confirmar=sum(g["a_confirmar"] for g in por_cat.values()))


def peso_por_origem(linhas: list[LinhaCusto]) -> dict[str, float]:
    """€ por origem do preço (o gráfico «Origem dos preços»)."""
    pesos: dict[str, float] = {}
    for l in linhas:
        if l.custo > 0:
            pesos[l.origem] = pesos.get(l.origem, 0.0) + l.custo
    return pesos


def mais_caras(linhas: list[LinhaCusto], n: int = 8) -> list[LinhaCusto]:
    return sorted((l for l in linhas if l.custo > 0), key=lambda l: -l.custo)[:n]


def margem_real(preco_venda: float, custo: float) -> float | None:
    """Margem sobre o preço de venda (%), ou None sem preço."""
    return (preco_venda - custo) / preco_venda * 100 if preco_venda > 0 else None


def _num(valor: float, casas: int = 2) -> str:
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", " ").replace(".", ",").replace(" ", ".")


def eur(valor: float) -> str:
    """2.484,55 € (como o resto do Martelo)."""
    return f"{'-' if valor < 0 else ''}{_num(abs(valor))} €"



# ---------------------------------------------------------------------------
# Leitura das fontes no Martelo (só SELECT)
# ---------------------------------------------------------------------------

@dataclass
class Fontes:
    """O que se lê uma vez na base do Martelo para o custo da obra."""

    familias_orla: dict[str, dict] = field(default_factory=dict)   # ORLxxxx → descrição, €/m²
    lacagens: dict[str, dict] = field(default_factory=dict)        # ACBxxxx → descrição, €/m²
    precos_placas: dict[str, tuple[float, str, str]] = field(default_factory=dict)
    phc_placas: dict[str, dict] = field(default_factory=dict)       # FMxxxxx → artigo do PHC
    maquinas: list[dict] = field(default_factory=list)
    preco_desenho: float = 0.0
    maquina_desenho: str = ""
    orcamento: dict = field(default_factory=dict)                   # número, versão, preço
    avisos: list[str] = field(default_factory=list)


def _texto_placa(texto) -> str:
    """O nome de uma placa sem «_», espaços repetidos nem maiúsculas/minúsculas:
    ``AGL_MLM_CARVALHO_SERRADO_M6054/NTL_30MM`` = «AGL MLM CARVALHO SERRADO M6054/NTL  30MM»."""
    return " ".join(str(texto or "").replace("_", " ").upper().split())


def _mp_da_placa_pela_descricao(material: str, catalogo) -> object | None:
    """A matéria-prima (placa) com a descrição igual ao nome do material, se for só uma."""
    from app.services import analise_custo_mapeamento_service as maps  # noqa: PLC0415

    alvo = _texto_placa(material)
    iguais = [mp for mp in catalogo if maps.category(mp) == "Placas"
              and _texto_placa(mp.descricao) == alvo]
    return iguais[0] if len(iguais) == 1 else None


def _preco_mp(mp) -> float:
    return _f(getattr(mp, "preco_liquido", 0) or 0)


def _ref_woodstore(placa: dict | None) -> str:
    """O código da placa no Woodstore (``FM00167``), que é a Ref do artigo no PHC."""
    ref = str((placa or {}).get("referencia") or "").strip().upper()
    return ref if re.fullmatch(r"[A-Z]{2}\d{5}", ref) else ""


def precos_das_placas(session, materiais: list[str], woodstore: dict[str, dict] | None = None,
                      phc_lido: dict | None = None) -> dict[str, tuple[float, str, str]]:
    """€/m² de cada material: (preço, origem, ref). A mesma conta do Custo da obra; também
    serve de referência no separador Placas.

    Ordem (o Paulo, 19-12-2026: «mais vale ter um valor de preço do que não ter nenhum»):
    1.º Matérias-Primas pela associação guardada, nome iMos ou grupo EGGER;
    2.º Matérias-Primas com a descrição igual ao nome do material (sem «_» nem espaços a mais);
    3.º pelo código da placa no Woodstore (``FM…``, ``woodstore``: material → placa de
    ``placa_do_woodstore``): primeiro nas Matérias-Primas (Ref PHC), depois no **PHC** (só
    SELECT; só preços em m²). Uma placa só «parecida» no Woodstore fica a confirmar.
    ``phc_lido`` (opcional) recebe os artigos do PHC lidos, para a descrição no ecrã."""
    from app.services import analise_custo_mapeamento_service as maps  # noqa: PLC0415

    catalogo = maps.load_catalog(session)
    mapeamentos = maps.load_mappings(session)
    try:
        componentes = maps.load_components(session)
    except RuntimeError:
        componentes = []
    try:
        from app.services.placas_referencias_service import listar_referencias  # noqa: PLC0415
        referencias = listar_referencias(session)
    except Exception:  # noqa: BLE001
        session.rollback()
        referencias = []
    precos = {}
    for material in materiais:
        linha = {"kind": "Placas", "key": "placa:" + material, "name": material, "unit": "m2",
                 "thickness": ""}
        preco = maps.resolve_price(linha, catalogo, mapeamentos, referencias, componentes)
        if preco and _f(preco.get("net")) > 0 and str(preco.get("unit", "")).upper() in ("M2", "M²"):
            precos[material] = (
                _f(preco["net"]), ORIGEM_MP,
                f"{preco.get('ref', '')} — {preco.get('description', '')}".strip(" —"))
            continue
        mp = _mp_da_placa_pela_descricao(material, catalogo)
        if mp is None:
            ref_ws = _ref_woodstore((woodstore or {}).get(material))
            pela_ref = [m for m in catalogo if ref_ws and maps.category(m) == "Placas"
                        and str(m.ref_phc or "").strip().upper() == ref_ws]
            mp = pela_ref[0] if len(pela_ref) == 1 else None
        if mp is not None and _preco_mp(mp) > 0 and str(mp.unidade or "").upper() in ("M2", "M²"):
            precos[material] = (_preco_mp(mp), ORIGEM_MP,
                                f"{mp.ref_le or mp.ref_phc or ''} — {mp.descricao or ''}".strip(" —"))
    # 3.º PHC pelo código FM do Woodstore, para as que continuam sem preço.
    faltam = {m: _ref_woodstore((woodstore or {}).get(m)) for m in materiais if m not in precos}
    faltam = {m: r for m, r in faltam.items() if r}
    if faltam:
        precos.update(precos_placas_phc(session, faltam, woodstore or {}, phc_lido))
    return precos


def precos_placas_phc(session, refs: dict[str, str], woodstore: dict[str, dict],
                      phc_lido: dict | None = None) -> dict[str, tuple[float, str, str]]:
    """Material → (€/m², origem, Ref PHC) pelo artigo ``FM…`` do PHC. SÓ LEITURA."""
    from app.services.custo_ferragens_service import ler_precos_phc  # noqa: PLC0415

    try:
        artigos = ler_precos_phc(session, list(refs.values()))
    except Exception:  # noqa: BLE001 - o PHC pode não responder; fica sem preço, como antes
        return {}
    if phc_lido is not None:
        phc_lido.update(artigos)
    return precos_placas_dos_artigos(refs, woodstore, artigos)


def precos_placas_dos_artigos(refs: dict[str, str], woodstore: dict[str, dict],
                              artigos: dict[str, dict]) -> dict[str, tuple[float, str, str]]:
    """A parte pura de ``precos_placas_phc``: preço de custo (ou o último) em m² (``MT2``)."""
    precos = {}
    for material, ref in refs.items():
        artigo = artigos.get(ref) or {}
        unidade = str(artigo.get("Unidade") or "").strip().upper()
        if unidade not in ("MT2", "M2", "M²"):
            continue        # placa à unidade ou noutra medida: não se adivinha a conta
        preco = _f(artigo.get("Preco_Custo")) or _f(artigo.get("Preco_Ultimo"))
        if preco <= 0:
            continue
        parecida = str((woodstore.get(material) or {}).get("estado") or "") != "igual"
        precos[material] = (preco, ORIGEM_PHC_PARECIDA if parecida else ORIGEM_PHC, ref)
    return precos


def ler_fontes(session, materiais: list[str], cabecalho: dict,
               woodstore: dict[str, dict] | None = None) -> Fontes:
    """Matérias-Primas (famílias de orla, lacagens, €/m² das placas), máquinas com €/h e o
    preço do orçamento da obra. Cada parte que falhe fica num aviso; o resto segue."""
    from sqlalchemy import select  # noqa: PLC0415

    from app.models.def_materia_prima import DefMateriaPrima  # noqa: PLC0415
    from app.services import analise_custo_mapeamento_service as maps  # noqa: PLC0415
    from app.services import tempos_lista_material_service as tempos  # noqa: PLC0415

    fontes = Fontes()
    try:
        for mp in session.execute(select(DefMateriaPrima).where(
                DefMateriaPrima.ativo.is_(True))).scalars():
            ref = str(mp.ref_le or "").upper()
            desc = str(mp.descricao or "")
            info = {"descricao": desc, "preco": float(mp.preco_liquido or 0),
                    "unidade": str(mp.unidade or "").upper()}
            if ref.startswith("ORL"):
                fontes.familias_orla[mp.ref_le] = info
            elif desc.upper().startswith("LACAGEM") and info["unidade"] == "M2":
                fontes.lacagens[mp.ref_le] = info
    except Exception:  # noqa: BLE001 - a base pode não responder; o custo abre na mesma
        session.rollback()
        fontes.avisos.append("Não foi possível ler as Matérias-Primas (orlas por família, lacagens).")
    try:
        fontes.precos_placas = precos_das_placas(session, materiais, woodstore, fontes.phc_placas)
    except Exception:  # noqa: BLE001
        session.rollback()
        fontes.avisos.append("Não foi possível ler o preço das placas nas Matérias-Primas.")
    try:
        fontes.maquinas = tempos.machines(session)
        for m in fontes.maquinas:
            if str(m.get("codigo", "")).upper() == "DESENHO" and m.get("custo_hora") is not None:
                fontes.preco_desenho = float(m["custo_hora"])
                fontes.maquina_desenho = f"{m['codigo']} — {m['nome']}"
    except Exception:  # noqa: BLE001
        session.rollback()
        fontes.avisos.append("Não foi possível ler as máquinas do Martelo (€/h).")
    try:
        fontes.orcamento = preco_do_orcamento(session, cabecalho)
    except Exception:  # noqa: BLE001
        session.rollback()
        fontes.avisos.append("Não foi possível ler o preço do orçamento.")
    return fontes


def preco_do_orcamento(session, cabecalho: dict) -> dict:
    """O preço do orçamento da obra: a versão do orçamento ligada à Produção; sem ela, o
    preço que a Produção copiou ao converter."""
    from sqlalchemy import select  # noqa: PLC0415

    from app.models.orcamento import Orcamento  # noqa: PLC0415
    from app.models.orcamento_versao import OrcamentoVersao  # noqa: PLC0415
    from app.models.producao import Producao  # noqa: PLC0415

    producao_id = cabecalho.get("producao_id")
    if not producao_id:
        return {}
    processo = session.get(Producao, int(producao_id))
    if processo is None:
        return {}
    resultado = {"numero": str(processo.num_orcamento or ""), "versao": str(processo.versao_orc or ""),
                 "preco": float(processo.preco_total or 0), "origem": "Produção (preço copiado do orçamento)"}
    if processo.orcamento_id:
        orc = session.get(Orcamento, processo.orcamento_id)
        versoes = session.execute(select(OrcamentoVersao).where(
            OrcamentoVersao.orcamento_id == processo.orcamento_id)).scalars().all()
        escolhida = None
        alvo = int(_f(processo.versao_orc)) if processo.versao_orc else None
        for v in versoes:
            if alvo is not None and v.numero_versao == alvo:
                escolhida = v
        if escolhida is None and len(versoes) == 1:
            escolhida = versoes[0]
        if escolhida is not None and escolhida.preco_total:
            resultado.update({"preco": float(escolhida.preco_total),
                              "numero": str(orc.num_orcamento if orc else resultado["numero"]),
                              "versao": f"{escolhida.numero_versao:02d}",
                              "origem": "Orçamento V3"})
        # O mesmo orçamento em várias obras (ex.: 1885_01 e 1885_02 do orçamento 261023): o
        # preço é de todas juntas e a margem real desta não se pode tirar dele sem aviso.
        outras = session.execute(select(Producao.codigo_processo).where(
            Producao.orcamento_id == processo.orcamento_id, Producao.id != processo.id,
            Producao.versao_orc == processo.versao_orc)).scalars().all()
        resultado["partilhado_com"] = sorted(str(o) for o in outras if o)
    return resultado if resultado["preco"] > 0 or resultado["numero"] else {}


def tarifa_da_maquina(maquinas: list[dict]):
    """``tarifa(linha) -> (€/h, «código — nome»)`` pela regra da Análise (nome no Streamlit,
    depois o setor)."""
    from app.services import tempos_lista_material_service as tempos  # noqa: PLC0415

    def tarifa(linha: dict) -> tuple[float, str]:
        maquina, _como = tempos.procurar_maquina(linha, maquinas)
        if maquina is None or maquina.get("custo_hora") is None:
            return 0.0, ""
        return float(maquina["custo_hora"]), f"{maquina['codigo']} — {maquina['nome']}"

    return tarifa
