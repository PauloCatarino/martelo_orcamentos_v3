"""Production cost helpers from machine tariffs (phase 8S.1/8S.4).

Cut cost uses the unit perimeter × quantity × €/ML (+ setup × quantity);
edging production cost uses a tariff per edged side, split by the real side
measure (short/long) plus setup × quantity. The caller only invokes these when
the piece actually has the matching operation. The tariffs themselves are chosen
by the caller via ``escolher_tarifa`` (STD, or SERIE with per-field fallback to
STD when the SERIE value is not defined).
"""

from __future__ import annotations

from decimal import Decimal

from app.domain.medidas import normalizar_numero
from app.domain.orla_types import ORLA_FINA, ORLA_GROSSA
from app.domain.orlas import digitos_orla

# Reasons returned to the caller, which formats the production observation.
MOTIVO_SEM_TARIFA = "SEM_TARIFA"
MOTIVO_SEM_DADOS = "SEM_DADOS"
MOTIVO_SEM_ESCALOES = "SEM_ESCALOES"
MOTIVO_MAQUINA_INCOMPATIVEL = "MAQUINA_INCOMPATIVEL"


def calcular_comprimento_rasgo_ml(comp_real, larg_real, rasgo_qt_comp, rasgo_qt_larg):
    """Return geometric groove length in metres for one piece."""
    qt_comp = int(rasgo_qt_comp or 0)
    qt_larg = int(rasgo_qt_larg or 0)
    if qt_comp < 0 or qt_larg < 0 or (qt_comp == 0 and qt_larg == 0):
        return None
    comp = normalizar_numero(comp_real)
    larg = normalizar_numero(larg_real)
    if (qt_comp and comp is None) or (qt_larg and larg is None):
        return None
    return ((comp or Decimal("0")) * qt_comp + (larg or Decimal("0")) * qt_larg) / Decimal("1000")


def calcular_custo_rasgo_cnc(
    comp_real, larg_real, qt_total, rasgo_qt_comp, rasgo_qt_larg, preco_ml, permite_rasgos=True
):
    """Price a groove by its geometric length, never by cutter travel."""
    if not permite_rasgos:
        return None, MOTIVO_MAQUINA_INCOMPATIVEL
    preco = normalizar_numero(preco_ml)
    if preco is None:
        return None, MOTIVO_SEM_TARIFA
    ml = calcular_comprimento_rasgo_ml(comp_real, larg_real, rasgo_qt_comp, rasgo_qt_larg)
    if ml is None:
        return None, MOTIVO_SEM_DADOS
    qt = normalizar_numero(qt_total)
    if qt is None:
        qt = Decimal("1")
    return ml * qt * preco, None


def calcular_custo_furacao(
    furos_por_unidade, qt_total, preco_furo, permite_furacao=True
) -> tuple[Decimal | None, str | None]:
    """Return (custo_furacao, motivo): n.º furos × QT × €/furo da máquina.

    Machine without drilling capability -> (None, MAQUINA_INCOMPATIVEL);
    missing €/furo tariff -> (None, SEM_TARIFA); missing/zero hole count ->
    (None, SEM_DADOS). Never raises.
    """
    if not permite_furacao:
        return None, MOTIVO_MAQUINA_INCOMPATIVEL
    preco = normalizar_numero(preco_furo)
    if preco is None:
        return None, MOTIVO_SEM_TARIFA
    furos = normalizar_numero(furos_por_unidade)
    if furos is None or furos <= 0:
        return None, MOTIVO_SEM_DADOS
    qt = normalizar_numero(qt_total)
    if qt is None:
        qt = Decimal("1")
    return furos * qt * preco, None


def calcular_custo_revestimento_faces(
    area_m2, num_faces, qt_total, preco_m2_face
) -> tuple[Decimal | None, str | None]:
    """Return (custo_revestimento, motivo): área × n.º faces × QT × €/m²/face.

    Missing €/m² tariff -> (None, SEM_TARIFA); missing area or zero faces ->
    (None, SEM_DADOS). Never raises.
    """
    preco = normalizar_numero(preco_m2_face)
    if preco is None:
        return None, MOTIVO_SEM_TARIFA
    area = normalizar_numero(area_m2)
    faces = normalizar_numero(num_faces)
    if area is None or faces is None or faces <= 0:
        return None, MOTIVO_SEM_DADOS
    qt = normalizar_numero(qt_total)
    if qt is None:
        qt = Decimal("1")
    return area * faces * qt * preco, None


def escolher_tarifa(valor_std, valor_serie, usar_serie: bool) -> tuple:
    """Pick a tariff value: STD, or SERIE with fallback to STD when undefined.

    Returns ``(valor, fallback)``: with ``usar_serie`` False the STD value is
    used as today; with ``usar_serie`` True the SERIE value wins, but an empty
    SERIE falls back to the STD value (``fallback`` True flags that case so the
    caller can say "SERIE não definida — fallback"). Never raises.
    """
    if not usar_serie:
        return normalizar_numero(valor_std), False

    serie = normalizar_numero(valor_serie)
    if serie is not None:
        return serie, False

    return normalizar_numero(valor_std), True


def preco_peca_escalao(escalao, usar_serie: bool) -> tuple:
    """Return ``(preco_peca, fallback)`` of an area tier for the wanted type.

    SERIE uses ``preco_peca_serie`` with fallback to ``preco_peca_std`` when it
    is not defined (same rule as ``escolher_tarifa``).
    """
    if escalao is None:
        return None, False

    return escolher_tarifa(
        getattr(escalao, "preco_peca_std", None),
        getattr(escalao, "preco_peca_serie", None),
        usar_serie,
    )


def aplicar_fator_serie(custo_producao, fator_serie) -> Decimal | None:
    """Multiply a line's custo_producao by its manual série factor.

    Empty/invalid factor leaves the cost unchanged (factor 1); empty cost stays
    empty. Only custo_producao is adjusted by this factor — never the partial
    production costs. Never raises.
    """
    custo = normalizar_numero(custo_producao)
    if custo is None:
        return None

    fator = normalizar_numero(fator_serie)
    if fator is None or fator <= 0:
        return custo

    return custo * fator


def selecionar_escalao_area(escaloes_ativos, area_m2):
    """Return the area tier that applies to ``area_m2`` (or None).

    ``escaloes_ativos`` must already be active and ordered by ``nivel``. The first
    tier whose ``area_max_m2`` is None (no limit) or >= the area wins. Returns None
    when the area exceeds every finite tier and there is no no-limit tier.
    """
    area = normalizar_numero(area_m2)
    if area is None:
        return None

    for escalao in escaloes_ativos:
        limite = normalizar_numero(getattr(escalao, "area_max_m2", None))
        if limite is None or area <= limite:
            return escalao

    return None


def calcular_custo_cnc(
    area_m2,
    qt_total,
    escaloes_ativos,
    usar_serie: bool = False,
) -> tuple[Decimal | None, str | None]:
    """Return (custo_cnc, motivo) priced by the machine's area tier.

    ``custo = preco_peca(escalão) * qt_total``, with the tier price chosen by
    ``usar_serie`` (SERIE falls back to STD when not defined). No active tiers /
    no matching tier / tier without price -> (None, SEM_ESCALOES). Missing area
    -> (None, SEM_DADOS) and the caller must NOT duplicate the dimensions
    warning. Never raises.
    """
    if not escaloes_ativos:
        return None, MOTIVO_SEM_ESCALOES

    area = normalizar_numero(area_m2)
    if area is None:
        return None, MOTIVO_SEM_DADOS

    escalao = selecionar_escalao_area(escaloes_ativos, area)
    if escalao is None:
        return None, MOTIVO_SEM_ESCALOES

    preco, _fallback = preco_peca_escalao(escalao, usar_serie)
    if preco is None:
        return None, MOTIVO_SEM_ESCALOES

    qt = normalizar_numero(qt_total)
    if qt is None:
        qt = Decimal("1")

    return preco * qt, None


def calcular_custo_corte(
    perimetro_ml,
    qt_total,
    preco_ml_std,
    custo_setup_peca_std,
) -> tuple[Decimal | None, str | None]:
    """Return (custo_corte, motivo).

    ``custo = perimetro_ml * qt_total * preco_ml_std + qt_total * setup``. Without
    the machine €/ML -> (None, SEM_TARIFA); without the perimeter -> (None,
    SEM_DADOS). Never raises.
    """
    preco = normalizar_numero(preco_ml_std)
    if preco is None:
        return None, MOTIVO_SEM_TARIFA

    perimetro = normalizar_numero(perimetro_ml)
    if perimetro is None:
        return None, MOTIVO_SEM_DADOS

    qt = normalizar_numero(qt_total)
    if qt is None:
        qt = Decimal("1")

    custo = perimetro * qt * preco
    setup = normalizar_numero(custo_setup_peca_std)
    if setup is not None:
        custo += qt * setup

    return custo, None


def calcular_custo_orlagem_lados(
    codigo_orlas,
    comp_real,
    larg_real,
    qt_total,
    preco_lado_curto,
    preco_lado_longo,
    limite_mm,
    custo_setup_peca,
) -> tuple[Decimal | None, str | None]:
    """Return (custo_orlagem, motivo), priced by each edged side.

    C1/C2 use ``comp_real``; L1/L2 use ``larg_real``. The raw measure is used
    as-is, without the edge-bander material margin. No edging (empty/invalid
    code or ``0000``) -> (0, None) with no setup and no warning. Missing side
    tariffs when there is edging -> (None, SEM_TARIFA). Missing side measure
    when a matching side is edged -> (None, SEM_DADOS). Never raises.
    """
    digitos = digitos_orla(codigo_orlas)
    if (
        digitos is None
        or all(digito == 0 for digito in digitos)
        or any(digito not in (0, ORLA_FINA, ORLA_GROSSA) for digito in digitos)
    ):
        return Decimal("0"), None

    lados_orlados = [digito for digito in digitos if digito in (ORLA_FINA, ORLA_GROSSA)]
    if not lados_orlados:
        return Decimal("0"), None

    preco_curto = normalizar_numero(preco_lado_curto)
    preco_longo = normalizar_numero(preco_lado_longo)
    if preco_curto is None or preco_longo is None:
        return None, MOTIVO_SEM_TARIFA

    comp = normalizar_numero(comp_real)
    larg = normalizar_numero(larg_real)
    limite = normalizar_numero(limite_mm) or Decimal("1500")
    qt = normalizar_numero(qt_total)
    if qt is None:
        qt = Decimal("1")

    medidas = (comp, comp, larg, larg)
    custo_unitario = Decimal("0")
    for digito, medida in zip(digitos, medidas, strict=True):
        if digito == 0:
            continue
        if medida is None:
            return None, MOTIVO_SEM_DADOS
        custo_unitario += preco_curto if medida <= limite else preco_longo

    custo = custo_unitario * qt
    setup = normalizar_numero(custo_setup_peca) or Decimal("0")
    custo += qt * setup

    return custo, None


def somar_custo_producao(*parciais) -> Decimal | None:
    """Sum the production partials; empty ones count as 0, all-empty -> None."""
    presentes = [normalizar_numero(p) for p in parciais if p is not None]
    if not presentes:
        return None

    return sum(presentes, Decimal("0"))


_UNIDADES_TEMPO_M2 = ("M2",)
_UNIDADES_TEMPO_HORA = ("HORA",)
_UNIDADES_TEMPO_LOTE = ("LOTE", "OPERACAO")


def calcular_tempo_operacao(
    unidade_tempo,
    quantidade_base,
    tempo_setup_minutos,
    tempo_por_unidade_minutos,
    area_m2,
    qt_total,
) -> tuple[Decimal | None, Decimal | None]:
    """Return (setup_min, variavel_min) of an assembly/manual operation.

    tempo = setup + quantidade_calculada × tempo_por_unidade, with the calculated
    quantity per ``unidade_tempo``: PECA/UN/FURO/ML -> base × qt_total (base empty
    -> qt_total); M2 -> area_m2 × qt_total; HORA -> base hours × 60 (the operation
    time itself); LOTE/OPERACAO -> base or 1. Returns (None, None) when the
    operation has no time configured (so the caller ignores it without a warning).
    Never raises.
    """
    setup = normalizar_numero(tempo_setup_minutos)
    por_unidade = normalizar_numero(tempo_por_unidade_minutos)
    base = normalizar_numero(quantidade_base)
    qt = normalizar_numero(qt_total)
    if qt is None:
        qt = Decimal("1")
    unid = (unidade_tempo or "").strip().upper()

    if unid in _UNIDADES_TEMPO_HORA:
        # quantidade_base is the time in hours -> minutes (the operation time).
        if base is None and setup is None:
            return None, None
        return (setup or Decimal("0")), (base or Decimal("0")) * Decimal("60")

    if setup is None and por_unidade is None:
        return None, None

    por_unidade = por_unidade or Decimal("0")
    if unid in _UNIDADES_TEMPO_M2:
        quantidade_calculada = (normalizar_numero(area_m2) or Decimal("0")) * qt
    elif unid in _UNIDADES_TEMPO_LOTE:
        quantidade_calculada = base if base is not None else Decimal("1")
    else:  # PECA, UN, FURO, ML or empty -> per unit
        quantidade_calculada = (base if base is not None else Decimal("1")) * qt

    return (setup or Decimal("0")), quantidade_calculada * por_unidade


def calcular_custo_por_minutos(tempo_minutos, custo_hora_std) -> Decimal | None:
    """Return ``tempo × custo_hora_std / 60`` (€) or None when data is missing.

    Multiplies before dividing so clean inputs give exact results (no Decimal
    division artifacts).
    """
    tempo = normalizar_numero(tempo_minutos)
    custo_hora = normalizar_numero(custo_hora_std)
    if tempo is None or custo_hora is None:
        return None

    return (tempo * custo_hora) / Decimal("60")
