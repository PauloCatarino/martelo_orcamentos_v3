"""Consultar e criar placas: o PHC, o Woodstore, o iMos e as Matérias-Primas lado a lado.

Só LÊ as bases. A única coisa que cria é um ficheiro ZIP, igual aos que o Organizer exporta,
que depois se importa à mão em Integração › Importar (testado pelo Paulo a 24-12-2026).
"""

from __future__ import annotations

import re
import uuid
import zipfile
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from urllib.parse import quote

from sqlalchemy.orm import Session

from app.domain import placas_nomes as pn
from app.domain.materia_prima_types import FAMILIA_PLACAS
from app.domain.pesquisa_texto import normalizar
from app.services import textura_imos_service as tex

PASTA_ZIP = Path(r"I:\Library\ImportExport\ZIP")
RAIZ_CASA = "_LANCA_ENCANTO"
IMOS, WOODSTORE, PHC, MARTELO = "IMOS", "Woodstore", "PHC", "Matérias-Primas"
SISTEMAS = (IMOS, WOODSTORE, PHC, MARTELO)
_TIPO_PASTA = 1000001
COR_PROPRIA, COR_DA_REFERENCIA = "a própria cor", "usada na mesma referência"
_ESPESSURA_IMOS = re.compile(r"\$Espessura_\d{2}(\+\d+(\.\d+)?)?")
_CORES_COM_VEIO = (
    "CARVALHO NOGUEIRA FAIA WENGUE ACACIA ROBLE PINHO PINHEIRO CEREJEIRA MAPLE MOGNO LARICO OLMO "
    "FREIXO CASTANHO TECA BETULA OAK"
).split()


@dataclass
class PlacaExistente:
    """Uma placa e o que há dela em cada sistema: ``{sistema: [(identificador, texto)]}``."""

    chave: pn.Chave | None
    em: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    custo: float = 0.0
    fabricante: str = ""
    #: (comprimento, largura) da chapa, do Woodstore ou do PHC.
    medida: tuple[float, float] | None = None

    @property
    def nome(self) -> str:
        """O texto que manda: o do Woodstore; na falta dele, o do iMos, PHC ou Martelo."""
        for sistema in (WOODSTORE, IMOS, PHC, MARTELO):
            if self.em.get(sistema):
                return self.em[sistema][0][1]
        return ""

    def identificadores(self, sistema: str) -> str:
        return ", ".join(dict.fromkeys(i for i, _t in self.em.get(sistema, []) if i))

    @property
    def ref_phc(self) -> str:
        return self.em[PHC][0][0] if self.em.get(PHC) else ""

    @property
    def nome_diferente(self) -> bool:
        """No iMos com um texto que não é o do Woodstore: o Cut-Rite não a liga."""
        codigos = {t for _i, t in self.em.get(WOODSTORE, [])}
        return bool(codigos) and any(t not in codigos for _i, t in self.em.get(IMOS, []))


@dataclass
class Catalogo:
    placas: list[PlacaExistente] = field(default_factory=list)
    imos: list[dict] = field(default_factory=list)
    pastas: dict[int, tuple[str, int]] = field(default_factory=dict)
    renders: list[str] = field(default_factory=list)
    #: O maior número já usado na árvore de materiais (pastas e placas).
    ultimo_id: int = 0
    #: O mesmo, na árvore dos princípios de cor.
    ultimo_id_cor: int = 0
    avisos: dict[str, str] = field(default_factory=dict)


# ---- leitura ---------------------------------------------------------------


def _numero(valor: object) -> float:
    return pn.ler_numero(valor) or 0.0


def _texto(valor: object) -> str:
    return str(valor or "").strip()


def _config_imos(session: Session):
    from app.services.imos_sql import BASE_NOVA, _com_base, load_imos_config  # noqa: PLC0415

    return _com_base(load_imos_config(session), BASE_NOVA)


def caminho_pasta(pastas: dict[int, tuple[str, int]], ident: int) -> list[int]:
    """Os ids da pasta até à raiz, a começar por ela."""
    caminho: list[int] = []
    while ident in pastas and ident not in caminho:
        caminho.append(ident)
        ident = pastas[ident][1]
    return caminho


def pastas_da_casa(pastas: dict[int, tuple[str, int]]) -> dict[int, str]:
    """``{id: AGLOMERADO\\MELAMINAS\\19MM}``, com o que ficou em «Importar» marcado."""
    resultado = {}
    for ident in pastas:
        nomes = [pastas[i][0] for i in caminho_pasta(pastas, ident)]
        if RAIZ_CASA in nomes[1:]:
            corte = nomes.index(RAIZ_CASA)
            prefixo = "Importar\\" if any(n.casefold() == "importar" for n in nomes[corte:]) else ""
            resultado[ident] = prefixo + "\\".join(reversed(nomes[:corte]))
    return resultado


def _ler_imos(cfg) -> tuple[list[dict], dict[int, tuple[str, int]], list[str], int, int]:
    from app.services.imos_sql import run_imos_select  # noqa: PLC0415

    linhas = run_imos_select(
        cfg, f"SELECT DIR_ID, NAME, PARENT_ID FROM MATFOLDER WHERE TYPE IN ({_TIPO_PASTA}, 1000015)")
    pastas = {int(l["DIR_ID"]): (_texto(l["NAME"]), int(l["PARENT_ID"] or 0)) for l in linhas}
    casa = pastas_da_casa(pastas)
    if not casa:
        raise RuntimeError(f"Não encontrei a pasta {RAIZ_CASA} nos materiais do iMos.")
    materiais = run_imos_select(cfg, (
        "SELECT m.NAME, m.TEXT, m.RENDER_PRZ, m.COST, m.CFACTOR, m.CLASS_CUT, m.SURF_LOC, "
        "m.GRAIN, m.MATCAT, m.STHK, m.PRODUCER, m.SDWEIGHT, f.PARENT_ID "
        "FROM MATFOLDER f JOIN MAT m ON m.NAME = f.NAME "
        f"WHERE f.TYPE = 100 AND f.PARENT_ID IN ({','.join(map(str, casa))})"))
    for m in materiais:
        m["pasta"] = casa.get(int(m["PARENT_ID"]), "")
    renders = [_texto(r["NAME"]) for r in run_imos_select(cfg, "SELECT NAME FROM RENDER ORDER BY NAME")]
    ultimo = run_imos_select(cfg, "SELECT MAX(DIR_ID) AS N FROM MATFOLDER")[0]["N"]
    ultimo_cor = run_imos_select(cfg, "SELECT MAX(DIR_ID) AS N FROM RENDERFOLDER")[0]["N"]
    return materiais, pastas, renders, int(ultimo), int(ultimo_cor)


def ler_catalogo(session: Session) -> Catalogo:
    """Lê os quatro sistemas. O que não responder fica em ``avisos`` e os outros mostram-se."""
    from app.repositories.def_materia_prima_repository import DefMateriaPrimaRepository  # noqa: PLC0415
    from app.services.phc_materiais_service import query_phc_materiais  # noqa: PLC0415
    from app.services.woodstore_service import query_woodstore  # noqa: PLC0415

    catalogo = Catalogo()
    lidos: dict[str, list] = {}

    def tentar(sistema: str, ler) -> None:
        try:
            lidos[sistema] = ler()
        except Exception as erro:  # noqa: BLE001 - um sistema em baixo não tapa os outros
            catalogo.avisos[sistema] = str(erro) or erro.__class__.__name__

    def imos() -> list[dict]:
        (materiais, catalogo.pastas, catalogo.renders, catalogo.ultimo_id,
         catalogo.ultimo_id_cor) = _ler_imos(_config_imos(session))
        return materiais

    tentar(IMOS, imos)
    tentar(WOODSTORE, lambda: query_woodstore(session))
    tentar(PHC, lambda: query_phc_materiais(session))
    tentar(MARTELO, lambda: DefMateriaPrimaRepository(session).list_active())
    catalogo.imos = lidos.get(IMOS, [])
    catalogo.placas = juntar_placas(
        catalogo.imos, lidos.get(WOODSTORE, []), lidos.get(PHC, []), lidos.get(MARTELO, []))
    return catalogo


def juntar_placas(imos: Iterable[dict], woodstore: Iterable[dict], phc: Iterable[dict],
                  materias: Iterable) -> list[PlacaExistente]:
    """Junta numa linha a mesma placa dos quatro sistemas, mesmo com nomes diferentes."""
    placas: dict[object, PlacaExistente] = {}
    por_fm: dict[str, PlacaExistente] = {}

    def juntar(sistema: str, ident: str, texto: str, alvo: PlacaExistente | None = None):
        chave = pn.chave_da_placa(texto)
        placa = alvo or placas.setdefault(chave or pn.limpar(texto), PlacaExistente(chave))
        entrada = (ident, texto)
        if entrada not in placa.em.setdefault(sistema, []):
            placa.em[sistema].append(entrada)
        return placa

    for w in woodstore:
        codigo, referencia = _texto(w.get("Codigo")), _texto(w.get("Referencia")).upper()
        if not codigo or referencia.startswith(("X", "REST")):   # sobras e retalhos
            continue
        fm = re.match(r"FM\d+", referencia)
        placa = juntar(WOODSTORE, fm[0] if fm else referencia, codigo)
        medida = _numero(w.get("Comprimento")), _numero(w.get("Largura"))
        placa.medida = placa.medida or (medida if all(medida) else None)
        if fm:
            por_fm.setdefault(fm[0], placa)
    for m in imos:
        placa = juntar(IMOS, _texto(m.get("NAME")), _texto(m.get("TEXT")) or _texto(m.get("NAME")))
        placa.fabricante = placa.fabricante or pn.fabricante_normalizado(m.get("PRODUCER"))
    for p in phc:
        ref, descricao = _texto(p.get("Ref")), _texto(p.get("Descricao"))
        # A referência FM do Woodstore manda; sem ela, só entram as que têm espessura no nome.
        alvo = por_fm.get(ref)
        if _texto(p.get("Familia")) != "FM00000" or not (alvo or pn.chave_da_placa(descricao)):
            continue
        placa = juntar(PHC, ref, descricao, alvo)
        placa.custo = placa.custo or _numero(p.get("Preco_Custo"))
        placa.medida = placa.medida or pn.medida_da_chapa(descricao)
    for mp in materias:
        familia = _texto(mp.familia_martelo or mp.familia_original_excel).upper()
        if familia == FAMILIA_PLACAS and pn.chave_da_placa(mp.descricao):
            juntar(MARTELO, _texto(mp.ref_le), _texto(mp.descricao),
                   por_fm.get(_texto(mp.ref_phc).upper()))
    return sorted(placas.values(), key=lambda p: p.nome)


# ---- procurar ----------------------------------------------------------------


def procurar(placas: Iterable[PlacaExistente], termo: str) -> list[PlacaExistente]:
    """Vários pedaços, por qualquer ordem, separados por espaço ou «%»."""
    # Um número curto é a espessura: «16» não pode apanhar a L166.
    pedacos = [re.compile(rf"(?<!\d){t}(?!\d)|(?<!\d)0{t}(?!\d)" if re.fullmatch(r"\d{1,2}", t)
                          else re.escape(t))
               for t in normalizar(str(termo or "").replace("%", " ")).split()]
    return [p for p in placas if all(
        t.search(normalizar(" ".join(f"{i} {x}" for lista in p.em.values() for i, x in lista)))
        for t in pedacos)]


def iguais_e_parecidas(placas: Iterable[PlacaExistente], codigo: str
                       ) -> tuple[list[PlacaExistente], list[tuple[PlacaExistente, str]]]:
    """(as que são esta placa, as da mesma cor com o motivo de serem outra)."""
    chave, alvo = pn.chave_da_placa(codigo), pn.limpar(codigo)
    iguais, parecidas = [], []
    for p in placas:
        if (chave and p.chave == chave) or any(
                pn.limpar(t) == alvo for lista in p.em.values() for _i, t in lista):
            iguais.append(p)
        elif chave and p.chave and pn.mesma_cor(chave, p.chave):
            parecidas.append((p, ", ".join(pn.diferencas(chave, p.chave))))
    return iguais, sorted(parecidas, key=lambda x: (x[1].count(","), x[0].nome))


# ---- sugestões a partir das placas que já existem ----------------------------


@dataclass
class Sugestao:
    """O que o iMos precisa além do nome, copiado do que é mais comum nas placas irmãs."""

    pasta: int = 0
    espessura: str = ""
    categoria: str = "Particle board"
    classe_corte: str = "0"
    superficie: str = "2"
    fator: str = "1.15"
    peso: str = "650"
    veio: bool = False


def _mais_comum(linhas: list[dict], campo: str, por_defeito: str) -> str:
    contagem = Counter(_texto(l.get(campo)) for l in linhas if _texto(l.get(campo)))
    return contagem.most_common(1)[0][0] if contagem else por_defeito


def sugerir(catalogo: Catalogo, placa: pn.Placa) -> Sugestao:
    lidas = [(m, pn.chave_da_placa(m.get("TEXT"))) for m in catalogo.imos]
    irmas = [(m, c) for m, c in lidas if c and c.substrato == placa.substrato
             and c.revestimento == placa.revestimento]
    mesma_esp = [m for m, c in irmas if c.espessura == placa.espessura]
    base = mesma_esp or [m for m, _c in irmas]
    variavel = f"$Espessura_{int(placa.espessura):02d}"
    decimal = round(placa.espessura - int(placa.espessura), 2)
    conhecidas = {_texto(m.get("STHK")).split("+")[0] for m in catalogo.imos}
    if variavel not in conhecidas:
        espessura = pn.texto_numero(placa.espessura)   # sem variável no iMos: o número
    else:
        espessura = variavel + (f"+{decimal:g}" if decimal else "")
        # Na folha e no HPL a casa soma a espessura das capas (ex.: $Espessura_19+1.5).
        comum = _mais_comum(mesma_esp, "STHK", "")
        if not decimal and _ESPESSURA_IMOS.fullmatch(comum) and comum.startswith(variavel):
            espessura = comum
    chave = pn.chave_da_placa(pn.descricao_1(placa))
    mesma = [m for m, c in lidas if c and chave and pn.mesma_cor(c, chave)]
    if mesma:
        veio = _mais_comum(mesma, "GRAIN", "0") == "1"
    else:
        veio = placa.revestimento != "CRU" and any(
            p in _CORES_COM_VEIO for p in pn.limpar(placa.cor).split())
    return Sugestao(
        pasta=_sugerir_pasta(catalogo, base, mesma_esp), espessura=espessura,
        categoria=_mais_comum(base, "MATCAT", "MDF" if placa.substrato == "MDF" else "Particle board"),
        classe_corte=_mais_comum(base, "CLASS_CUT", "0"),
        superficie=_mais_comum(base, "SURF_LOC", "2"), fator=_mais_comum(base, "CFACTOR", "1.15"),
        peso=_mais_comum(base, "SDWEIGHT", "650"), veio=veio,
    )


def pastas_para_criar(catalogo: Catalogo) -> dict[int, str]:
    """As pastas onde se arruma uma placa nova (sem «Importar» nem as temporárias)."""
    return {i: nome for i, nome in pastas_da_casa(catalogo.pastas).items()
            if nome and not nome.startswith("Importar") and "TEMPORARIOS" not in nome}


def _sugerir_pasta(catalogo: Catalogo, base: list[dict], mesma_esp: list[dict]) -> int:
    permitidas = pastas_para_criar(catalogo)
    contagem = Counter(int(m["PARENT_ID"]) for m in base if int(m["PARENT_ID"]) in permitidas)
    if not contagem:
        return 0
    pasta = contagem.most_common(1)[0][0]
    if not mesma_esp and re.fullmatch(r"\d+(MM)?", catalogo.pastas[pasta][0]):
        # Ainda não há nenhuma com esta espessura: a pasta de cima, e não a de outra espessura.
        pasta = catalogo.pastas[pasta][1]
    return pasta


def sugerir_cores(catalogo: Catalogo, placa: pn.Placa, limite: int = 12) -> list[tuple[str, str]]:
    """Princípios de cor que JÁ existem no iMos: ``[(nome, porquê)]``, o melhor primeiro.

    Uma cor parecida serve: no CAD basta a peça ter a cor do material (o Paulo, 24-12-2026).
    """
    achadas: dict[str, str] = {}
    referencia = pn.limpar(placa.referencia)
    if referencia and any(c.isdigit() for c in referencia):
        padrao = re.compile(rf"(^|_){re.escape(referencia)}(_|$)")
        acabamento = pn.limpar(placa.acabamento)
        proprias = [r for r in catalogo.renders if padrao.search(r.upper())]
        proprias.sort(key=lambda r: not (acabamento and r.upper().endswith("_" + acabamento)))
        achadas.update((r, COR_PROPRIA) for r in proprias)
    chave = pn.chave_da_placa(pn.descricao_1(placa))
    existentes = set(catalogo.renders)
    cor = pn.limpar(placa.cor).split(" ")[0]
    mesma, parecida = Counter(), Counter()
    for m in catalogo.imos:
        render, outra = _texto(m.get("RENDER_PRZ")), pn.chave_da_placa(m.get("TEXT"))
        if render not in existentes:
            continue
        if chave and outra and pn.mesma_cor(chave, outra):
            mesma[render] += 1
        elif (cor in re.split(r"[_/ ]", pn.limpar(m.get("TEXT"))) if cor else
              chave and outra and (chave.substrato, chave.revestimento)
              == (outra.substrato, outra.revestimento)):
            parecida[render] += 1
    for contagem, motivo in ((mesma, COR_DA_REFERENCIA), (parecida, f"parecida ({cor or 'mesmo tipo de placa'})")):
        for render, _n in contagem.most_common():
            achadas.setdefault(render, motivo)
    return list(achadas.items())[:limite]


# ---- pedido à Dulce ------------------------------------------------------------


def texto_pedido(codigo: str, fabricante: str, comprimento: float, largura: float,
                 existente: PlacaExistente | None = None) -> str:
    """O texto para colar no Teams, só com o que falta criar. Vazio se não faltar nada."""
    em = existente.em if existente else {}
    chave = pn.chave_da_placa(codigo)
    if chave is None or (em.get(PHC) and em.get(WOODSTORE)):
        return ""
    ref = existente.ref_phc if existente else ""
    medida = (f"{pn.texto_numero(comprimento)} x {pn.texto_numero(largura)} x "
              f"{pn.texto_numero(chave.espessura)} mm")
    linhas = ["Olá Dulce, preciso que cries esta placa, por favor:", ""]
    if ref:
        linhas += [f"PHC: já existe, com a referência {ref}.", ""]
    else:
        linhas += ["1. PHC (primeiro, para dar a referência FM)",
                   f"Descrição: {pn.descricao_phc(codigo, comprimento, largura)}",
                   "Família: FM00000 (madeiras)",
                   f"Fabricante: {fabricante or 'por confirmar'}", f"Medida: {medida}", ""]
    if em.get(WOODSTORE):
        linhas += ["Woodstore: já existe, com o Material code " + em[WOODSTORE][0][1] + ".", ""]
    else:
        linhas += [("2. " if not ref else "") + "Woodstore",
                   f"Referência: {ref or 'a FM que o PHC der'}",
                   f"Material code: {codigo}", f"Medida: {medida}",
                   "O Material code tem de ficar exatamente assim, letra por letra: é por ele que "
                   "o corte encontra a placa.", ""]
    linhas.append("Quando estiver, diz-me qual é a referência FM.")
    return "\n".join(linhas)


# ---- o ZIP para o Organizer ------------------------------------------------------


@dataclass(frozen=True)
class DadosZip:
    nome: str
    descricao_1: str
    descricao_2: str
    fabricante: str
    ref_phc: str
    cor: str
    custo: float
    comprimento: float
    largura: float
    espessura: str
    veio: bool
    pasta: int
    categoria: str
    classe_corte: str = "0"
    superficie: str = "2"
    fator: str = "1.15"
    peso: str = "650"
    #: Preenchida quando a cor é nova e o ZIP também a leva, com a imagem e o DWG.
    textura: tex.Textura | None = None


def problemas_do_zip(dados: DadosZip, catalogo: Catalogo) -> list[str]:
    problemas = pn.problemas_do_nome(dados.nome, dados.descricao_1, dados.descricao_2)
    if pn.chave_da_placa(dados.descricao_1) is None:
        problemas.append("Descrição 1: falta a espessura no fim (ex.: _19MM).")
    if len(dados.ref_phc) > pn.MAX_REF_CLIENTE:
        problemas.append(f"Referência PHC: o máximo é {pn.MAX_REF_CLIENTE} caracteres.")
    if not (_ESPESSURA_IMOS.fullmatch(dados.espessura) or pn.ler_numero(dados.espessura)):
        problemas.append("Espessura no iMos: escreva $Espessura_19, $Espessura_19+0.6 ou um número.")
    if dados.textura:
        if dados.cor in catalogo.renders:
            problemas.append(f"Cor no iMos: a cor {dados.cor} já existe. Escolha-a na lista.")
    elif dados.cor not in catalogo.renders:
        problemas.append("Cor no iMos: escolha um princípio de cor que já exista.")
    if dados.pasta not in pastas_para_criar(catalogo):
        problemas.append("Pasta no Organizer: escolha uma.")
    if dados.comprimento <= 0 or dados.largura <= 0:
        problemas.append("Medida da chapa: falta preencher.")
    return problemas


def _campo(nome: str, valor: object, tipo: int, extra: str = "") -> str:
    # Como o Organizer escreve: tudo codificado menos «/» e «$».
    return f'<FLD DB="{nome}" VAL="{quote(str(valor), safe="/$")}" TYP="{tipo}"{extra}></FLD>'


def _campos_da_cor(dados: DadosZip) -> list[tuple]:
    """O princípio de cor, com os valores do que o Organizer aceitou a 24-12-2026 (M6053)."""
    t = dados.textura
    codigo = dados.descricao_1.split("_")
    return [
        ("NAME", t.cor, 0), ("RENDER_MAT", t.material, 0), ("ROTATION", t.rotacao, 2),
        ("SCALEFAKT", 1000, 2), ("CATALOG_ID", -1, 1), ("WORKPLAN_ID", 0, 1), ("INORDER", "", 0),
        ("CODE1", "_".join(codigo[-2:-1])[:30], 0), ("CODE2", "", 0), ("CODE3", "", 0),
        ("SOURCE", "IMOSADMIN", 0), ("PRODUCER", dados.fabricante, 0), ("SYS", 0, 1),
        ("SCOST", "", 0), ("SCFACTOR", "", 0),
        *((f"USEAT{onde}", 0, 1) for onde in ("WALL", "FLOOR", "CEILING", "WINDOW")),
        ("PBR_PACKORM", 0, 1), ("PBR_USEROUGH", 1, 1),
        ("PBR_TEXTURESIZEHEIGHT", 1000, 2), ("PBR_TEXTURESIZEWIDTH", 1000, 2),
        ("PBR_DIFFTEX", "", 0), ("PBR_ALPHATEX", "", 0), ("PBR_ALPHAMUL", 0, 2),
        ("PBR_NRMTEX", "", 0), ("PBR_NRMSTR", 0, 2), ("PBR_ROUGHTEX", "", 0),
        ("PBR_ROUGHMUL", 0, 2), ("PBR_METALTEX", "", 0), ("PBR_METALMUL", 0, 2),
        ("PBR_EMISTEX", "", 0), ("PBR_EMISSTR", 0, 2), ("PBR_TRANSTEX", "", 0),
        ("PBR_TRANSSTR", 0, 2), ("PBR_TRANSIOR", "1.4500000476837158", 2),
        ("PBR_DIFFCOL", -1, 1), ("PBR_EMISCOL", -16777216, 1), ("PBR_ENABLED", 0, 1),
    ]


def xml_da_placa(dados: DadosZip, pastas: dict[int, tuple[str, int]], ultimo_id: int,
                 ultimo_id_cor: int = 0) -> str:
    """O ``imostransfer.xml`` com a placa, a chapa e as pastas (a ordem dos campos é a do iMos)."""
    variavel = dados.espessura if dados.espessura.startswith("$") else ""
    numero = "0" if variavel else pn.texto_numero(pn.ler_numero(dados.espessura) or 0)
    veio = int(dados.veio)
    material = [
        ("NAME", dados.nome, 0), ("TEXT", dados.descricao_1, 0), ("THK", numero, 2),
        ("THK_ORD", numero, 2), ("CPLUSF", 0, 1), ("CPLUSV", 0, 2), ("CFACTOR", dados.fator, 2),
        ("COST", pn.texto_numero(dados.custo), 2), ("ORDERID", dados.descricao_2, 0),
        ("CLASS_CUT", dados.classe_corte, 0), ("SURF_LOC", dados.superficie, 1),
        ("AUFMASSSAE", 0, 2), ("BESTELLUNG", dados.ref_phc, 0), ("COMMENT", "", 0),
        ("A_COLOR", 0, 1), ("DATUM", 0, 1), ("VON_", "", 0), ("RENDER_PRZ", dados.cor, 0),
        ("NEW_IMPORT", 0, 1), ("DB_PATH", "", 0), ("GRAIN", veio, 1), ("CPLUSV_Y", 0, 2),
        ("MATCAT", dados.categoria, 0), ("CATALOG_ID", -1, 1), ("WORKPLAN_ID", 0, 1),
        ("INORDER", "", 0), ("STHK", variavel, 0), ("STHK_ORD", variavel, 0), ("SCFACTOR", "", 0),
        ("SCOST", "", 0), ("SOURCE", "IMOSADMIN", 0), ("PRODUCER", dados.fabricante, 0),
        ("SYS", 0, 1), ("SUPPLIER", "", 0), ("SDWEIGHT", dados.peso, 0), ("OVERSIZEX", "", 0),
        ("OVERSIZEY", "", 0),
    ]
    chapa = [
        ("ID", uuid.uuid4(), 7), ("MATID", dados.nome, 0), ("IMOSMATID", dados.nome, 0),
        ("PRODUCER", dados.fabricante, 0), ("CNT", 1000, 1),
        ("L", pn.texto_numero(dados.comprimento), 2), ("B", pn.texto_numero(dados.largura), 2),
        ("H", 0, 2), ("GRAIN", veio, 1), ("MODE", 1, 1), ("PRIO", 0, 1), ("RESTID", "", 0),
        ("PROTECTIONBOARD", "", 0), ("CUTFACTOR", 0, 2),
    ]
    linhas = ['<?xml version="1.0" encoding="utf-8" standalone="yes"?>',
              '<XML Type="CMS-XMLExport" ExportVersion="17.0.2.95">']
    cor = [(188, _campos_da_cor(dados))] if dados.textura else []
    for tabela, campos in ((100, material), (334, chapa), *cor):
        linhas += [f'<Set TABLE="{tabela}" DELSET="0">', *(_campo(*c) for c in campos), "</Set>"]
    linhas.append("<Folder>")
    # O número da placa é provisório: o Organizer dá os dele ao importar.
    linhas.append(_campo("MATFOLDER", dados.nome, 100,
                         f' ID="{ultimo_id + 1}" PAR="{dados.pasta}"'))
    for ident in caminho_pasta(pastas, dados.pasta):
        nome, pai = pastas[ident]
        tipo = _TIPO_PASTA if pai else 1000015
        linhas.append(_campo("MATFOLDER", nome, tipo, f' ID="{ident}" PAR="{pai}"'))
    if dados.textura:
        # Os números também são provisórios: o Organizer põe a cor em «Importar» pelos nomes.
        a, b, c = (ultimo_id_cor + n for n in (1, 2, 3))
        linhas += [_campo("RENDERFOLDER", nome, tipo, f' ID="{ident}" PAR="{pai}"')
                   for nome, tipo, ident, pai in (
                       (dados.cor, 188, a, b), ("MADEIRAS" if dados.veio else "OUTROS", _TIPO_PASTA, b, c),
                       ("LANCA_ENCANTO", _TIPO_PASTA, c, 1), ("Color_principals", 1000039, 1, 0))]
    linhas += ["</Folder>", "</XML>"]
    return "\r\n".join(linhas)


def ja_no_imos(session: Session, nome: str, descricao_1: str) -> list[str]:
    """Volta a perguntar ao iMos, em TODOS os materiais, se o nome ou a Descrição 1 já existem."""
    from app.services.imos_sql import run_imos_select  # noqa: PLC0415

    def sql(texto: str) -> str:
        return "'" + texto.replace("'", "''") + "'"

    linhas = run_imos_select(_config_imos(session), (
        f"SELECT NAME, TEXT FROM MAT WHERE NAME = {sql(nome)} OR TEXT = {sql(descricao_1)}"))
    return [f"{_texto(l['NAME'])} ({_texto(l['TEXT'])})" for l in linhas]


def gravar_zip(dados: DadosZip, catalogo: Catalogo, pasta: Path = PASTA_ZIP) -> Path:
    """Grava o ZIP. Nunca escreve por cima: se já houver um, fica «…_v2.zip»."""
    problemas = problemas_do_zip(dados, catalogo)
    if problemas:
        raise ValueError("\n".join(problemas))
    ficheiros = tex.criar_ficheiros(dados.textura) if dados.textura else {}
    memoria = BytesIO()
    with zipfile.ZipFile(memoria, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("DB/imostransfer.xml", xml_da_placa(
            dados, catalogo.pastas, catalogo.ultimo_id, catalogo.ultimo_id_cor).encode("utf-8"))
        for caminho, conteudo in ficheiros.items():
            z.writestr(caminho, conteudo)
    versao = 1
    while True:
        destino = Path(pasta) / f"{dados.nome}{f'_v{versao}' if versao > 1 else ''}.zip"
        try:
            with destino.open("xb") as ficheiro:
                ficheiro.write(memoria.getvalue())
            return destino
        except FileExistsError:
            versao += 1
