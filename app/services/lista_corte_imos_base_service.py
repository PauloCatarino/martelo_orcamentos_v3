"""Lista de corte das peças lida diretamente da base do iMos (29-10-2026).

Hoje as peças chegam à Lista Material por um CSV que o próprio iMos escreve com o
princípio «Processar transferência de dados» (``EXPORT_CSV_CUT_RITE_LE.cfg``), na pasta
``I:\\Cutrite\\Work\\Cutrite_Import_CSV``. Este módulo faz a mesma lista dentro do
Martelo: lê a obra na base do iMos (só SELECT) e escreve um CSV com as 17 primeiras colunas
do CSV do ``.cfg`` (Descricao a Notas), pela mesma ordem, e mais cinco que o ``.cfg`` não
consegue dar:

- ``Artigo``: o que vai para a coluna Artigo da LISTAGEM_CUT_RITE (19-11-2026):
  ``ArtigoNome[_Artigo/SubArtigo]_Descricao``, com o sub-artigo só quando é diferente
  do ArtigoNome (ver :func:`artigo_composto`);
- ``Artigo/SubArtigo``: o artigo mais próximo da peça (num gaveteiro, o sub-artigo);
- ``Descricao`` (2.ª coluna com este nome; até 19-11-2026 chamava-se ``Piso``): o campo
  «Descricao» do artigo PRINCIPAL no iMos (``IDBINFO.CPID``; ex.: MENINA), vazio quando
  não foi preenchido;
- ``ArtigoNome``: o nome do artigo principal;
- ``ISPEC``: a forma da peça (0 = retangular de 4 lados);
- ``Posicao``: a posição do artigo no iMos (por agora igual ao RP; ainda não se usa).

Desde 19-11-2026 (pedido do Paulo) saem as colunas Notas_1, Cliente_Final, CNC, ABD e
BHT: nenhuma fórmula, macro ou função do Martelo as usava. A macro
(``Import_Base_Imos_1``) passou a copiar para a LISTA_ORDENADA pelo NOME da coluna.

Nasceu como ensaio em paralelo (29-10-2026). Desde 03-12-2026, por decisão do Paulo, é o
caminho normal do botão «Lista Material_IMOS»; o CSV do ``.cfg`` e a macro
``Import_CSV_Imos_1`` ficam só para quando a base do iMos não der a lista.

Regras do motor do iMos que a lista reproduz (confirmadas a 29-10-2026 contra os CSV do
``.cfg`` de 8 obras, ~2100 linhas, todas as colunas iguais):

- entram as peças da ``IDBGPL`` com o mesmo filtro do ``.cfg`` (``CUT_FLAG`` e ``TYP``) e
  com material; as que não têm material o ``.cfg`` também deixa de fora;
- a quantidade é ``CNT`` × as quantidades (``IDBINFO.BOMFACTOR``) de todos os artigos
  acima da peça: um artigo com quantidade 0 dá linhas com Qt. 0 (a macro pergunta se as
  importa), um com 2 dobra as peças;
- um artigo ou grupo liga ao de cima pelo ``ARTID`` quando o tem, senão pelo ``ASSID``;
- Veio = 1 quando o material tem veio (``MATGRID`` diferente de 0);
- orlas = ``IDBPRF`` (sem os perfis interiores ``PTYPE='I'``): 1 ESQ, 3 DIR, 4 CIMA, 2 BAIXO;
- CNC_1 e CNC_2 = o 1.º e o 2.º número de programa (``ncnum``) diferentes, pela ordem da
  sequência, sem as máquinas ``Dummy*`` nem os programas espelhados;
- Enc. = ``PROADMIN.ARTICLENO``, Cliente = ``CLIENT``;
- Notas = ``INFO1`` da peça.

Multipeça (19-11-2026, regra R102 do iMos): a peça-mãe (``MPE_TYPE = 1``) não tem material
e o ``.cfg`` nunca a exporta. A da frente de gaveta em U (com vidro) tem de ir à lista, com
as medidas, a nota e o CNC, mas SEM material, para o Cut-Rite não a cortar (cortam-se as
filhas). Sai só a mãe com «Peça na lista de corte» (``CUT_FLAG <> 0``), com filhas e com
«frente» no nome: na base há milhares de outras mães com ``CUT_FLAG`` ligado (prateleiras
amovíveis, fundos em L, maleiros...), que continuam de fora (saem só as filhas).

Junta numa linha só as peças com TODAS as colunas iguais. O ``.cfg`` junta por menos
colunas (sem as Notas) e chega a pôr a nota de uma peça noutra (obra 1608_03, RP_APT4_14).
"""

from __future__ import annotations

import csv
import math
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable

from app.services.imos_sql import ImosConfig, nome_imos_valido, run_imos_select

# As colunas do CSV do .cfg que a lista da base continua a dar, pela mesma ordem
# (a Import_CSV_Imos_1 copia o CSV do .cfg POR POSIÇÃO para a LISTA_ORDENADA, B a W;
# desde 19-11-2026 a Import_Base_Imos_1 copia pelo nome).
COLUNAS_IMOS: tuple[str, ...] = (
    "Descricao", "Material", "Comp.", "Larg.", "Esp", "Qt.", "Veio",
    "Orla ESQ", "Orla DIR", "Orla CIMA", "Orla BAIXO", "CNC_1", "CNC_2",
    "Enc.", "Cliente", "RP", "Notas",
)
# Colunas do CSV do .cfg que a lista da base deixou de escrever (19-11-2026).
COLUNAS_TIRADAS: tuple[str, ...] = ("Notas_1", "Cliente_Final", "CNC", "ABD", "BHT")
# Colunas que só a leitura da base consegue dar; ficam depois das do .cfg.
# A 2.ª «Descricao» (a do artigo) chamava-se «Piso» até 19-11-2026; dentro do Martelo
# é a chave DESCRICAO_ARTIGO, no CSV e no Excel sai com o nome «Descricao».
DESCRICAO_ARTIGO = "Descricao do artigo"
COLUNAS_NOVAS: tuple[str, ...] = (
    "Artigo", "Artigo/SubArtigo", DESCRICAO_ARTIGO, "ArtigoNome", "ISPEC", "Posicao",
)
COLUNAS_CSV: tuple[str, ...] = COLUNAS_IMOS + COLUNAS_NOVAS
# Nome de cada coluna no cabeçalho do CSV (a macro procura pelo nome; a 1.ª
# «Descricao», a da peça, é a que ela encontra primeiro).
CABECALHO_CSV: dict[str, str] = {DESCRICAO_ARTIGO: "Descricao"}

# Peças não retangulares (ISPEC <> 0): a forma faz-se na CNC. Os lados retos corta-os
# a serra; os outros têm de levar um perfil de recorte (o perfil tem o CAM da fresa) e
# a orla vem depois da CNC. Na IDBPRF: PRFID = «Nome de perfil»; o 1.º algarismo do
# PRFB = «Sequência de processamento» (3 = «Orla depois de CNC»; 1 = o normal).
# O perfil que o artigo de cut-out (recortes de pilares e vigas) põe sozinho nas arestas que
# recorta: já dá o CAM e já põe a orla depois da CNC. É um perfil de recorte como os outros
# (o Paulo, 05-12-2026).
PERFIL_CUT_OUT = "PRF_CORTE_sem_CAM"
# Perfis de recorte aceites (o Paulo, 19-11-2026: todos os que existem na base).
PERFIS_RECORTE: tuple[str, ...] = (
    "FRESAR_RECORTES_VARADO",
    "FRESAR_REC_VARADO_com_Orla_1mm",
    "FRESA_REC_VARADO_com_Orla_05mm",
    "SERRA_RECORTES_VARADO",
    PERFIL_CUT_OUT,
)
SEQUENCIA_ORLA_DEPOIS_CNC = "3"
# Alerta que vai para as Notas de uma peça com forma que a CNC não vai recortar
# (o texto é do Paulo, 19-11-2026; sem acentos, como as notas do Cut-Rite).
NOTA_CAM_EM_FALTA = "CAM NAO ATRIBUIDO OU NAO CORRETO"
# A base não guarda os pontos do contorno. Vêm do XML que o iMos escreve ao gravar
# (``<Imorder>\<obra>\PXM\PXM_<obra>_*CADOUTPUT.xml``): lado reto que a serra corta =
# segmento a direito, na horizontal ou na vertical, em cima do retângulo da peça.
# Sem o XML: aresta com o comprimento ou a largura inteiros da peça (com esta folga, mm).
FOLGA_LADO_RETO_MM = 1.0
# No XML a sequência vem em texto: «before cnc», «on cnc» ou «after cnc».
SEQUENCIA_XML_DEPOIS_CNC = "after cnc"
PASTA_IMORDER_DEFEITO = Path(r"I:\Factory\Imorder")
# A frente de gaveta em U (multipeça): descrição da linha da mãe na lista.
DESCRICAO_FRENTE_U = "Frente Gaveta |U|"
# O que significa o ISPEC (forma da peça na IDBGPL).
FORMAS_ISPEC = {
    1: "4 lados, não retangular",
    2: "mais de 4 lados",
    3: "com arcos",
}

# Onde ficam os ficheiros de apoio (o CSV que a macro lê e a comparação): numa subpasta,
# para na pasta principal da obra ficar só o Excel da Lista Material.
PASTA_LISTA_BASE = "Lista_Base_iMos"
# Onde o .cfg escreve o CSV (a mesma pasta da macro Import_CSV_Imos_1).
PASTAS_CSV_IMOS: tuple[Path, ...] = (
    Path(r"I:\Cutrite\Work\Cutrite_Import_CSV"),
    Path(r"\\SERVER_LE\Homag_iX\Cutrite\Work\Cutrite_Import_CSV"),
)

# O mesmo FILTER do .cfg: só peças cortadas, sem ferragens nem uniões.
TIPOS_FORA = (11, 15, 16, 17, 18, 19, 20, 43, 44)
# Orlas: número do perfil na IDBPRF -> coluna do CSV.
ORLAS = {1: "Orla ESQ", 3: "Orla DIR", 4: "Orla CIMA", 2: "Orla BAIXO"}
# O «Name» do artigo vem com "." quando ninguém o preencheu.
PISO_VAZIO = ("", ".")

Executar = Callable[[ImosConfig, str], list[dict]]


@dataclass(frozen=True)
class DadosObraImos:
    """O que a lista precisa da base do iMos para uma obra (linhas tal como vêm do SQL)."""

    nome: str
    cabecalho: dict
    grupos: list[dict]
    artigos: list[dict]
    pecas: list[dict]
    orlas: list[dict]
    programas: list[dict]
    ultima_gravacao: datetime | None = None
    # Contorno das peças não retangulares, do XML do iMos (ID da peça -> forma).
    formas: dict[int, "FormaPeca"] = field(default_factory=dict)
    # O que se passou com o XML (para o relatório): vazio quando foi lido.
    aviso_formas: str = ""


@dataclass(frozen=True)
class ArestaContorno:
    """Uma aresta do contorno de uma peça, tal como vem no XML do iMos."""

    numero: int
    comprimento: float
    reta_na_serra: bool  # a direito, em cima do retângulo da peça: corta-a a serra
    perfil: str
    sequencia: str  # «before cnc», «on cnc», «after cnc»


@dataclass(frozen=True)
class FormaPeca:
    """O contorno de uma peça lido do XML do iMos."""

    arestas: tuple[ArestaContorno, ...]
    # O percurso do contorno, para o desenhar: (x, y, bulge, cid) de cada ponto; o 1.º
    # ponto é o início (bulge 0, cid 0). Lista Material Integrada, 28-11-2026.
    percurso: tuple[tuple[float, float, float, int], ...] = ()


@dataclass
class LinhaCorte:
    """Uma linha da lista: as colunas (sem a Qt.) e a quantidade somada."""

    colunas: dict[str, str]
    qt: float = 0.0
    # Linha da peça-mãe de uma multipeça (a frente em U): não se compara com o .cfg.
    mae: bool = False
    # Peça não retangular: o que falta para a CNC lhe dar a forma (ver pecas_forma_sem_cam).
    falhas_forma: list[str] = field(default_factory=list)
    # Tem programa CAM, mas só nas máquinas Dummy* (não vai a nenhuma CNC).
    so_dummy: bool = False
    # Nº da peça no iMos (IDBGPL.NCNO, o do código de barras) e ID desta gravação de
    # cada peça juntada na linha. O NCNO mantém-se quando a obra volta a ser gravada:
    # é a chave para reimportar sem perder o trabalho (Lista Material Integrada).
    ncnos: list[str] = field(default_factory=list)
    ids_peca: list[int] = field(default_factory=list)

    def valor(self, coluna: str) -> str:
        if coluna == "Qt.":
            return f"{self.qt:.0f}"
        return self.colunas.get(coluna, "")


@dataclass
class ComparacaoLista:
    """Resultado de comparar a lista da base com um CSV do .cfg."""

    pecas_base: float
    pecas_csv: float
    linhas_base: int
    linhas_csv: int
    diferencas: list[str] = field(default_factory=list)

    @property
    def iguais(self) -> bool:
        return not self.diferencas


def _texto(valor) -> str:
    return "" if valor is None else str(valor).strip()


def _inteiro(valor, defeito: int = 0) -> int:
    try:
        return int(float(valor))
    except (TypeError, ValueError):
        return defeito


def _numero(valor, defeito: float = 0.0) -> float:
    try:
        return float(valor)
    except (TypeError, ValueError):
        return defeito


# ---------------------------------------------------------------------------
# Leitura da base (só SELECT)
# ---------------------------------------------------------------------------

def ler_obra(
    cfg: ImosConfig, nome_obra: str, *, executar: Executar = run_imos_select
) -> DadosObraImos:
    """Lê da base do iMos tudo o que a lista de corte da obra precisa."""
    nome = _texto(nome_obra)
    if not nome_imos_valido(nome):
        raise ValueError(
            f"Nome Enc IMOS IX inválido: «{nome}». Tem de ser igual ao nome da "
            "encomenda no iMos."
        )
    obra = "N'" + nome.replace("'", "''") + "'"
    cabecalhos = executar(
        cfg,
        "SELECT ID, ARTICLENO, CLIENT, CUSTOMER, CONVERT(varchar(19), LCHANGE, 120) AS GRAVADA "
        f"FROM PROADMIN WHERE NAME = {obra} ORDER BY LCHANGE DESC",
    )
    if not cabecalhos:
        raise ValueError(
            f"Não encontrei no iMos a encomenda «{nome}».\n\n"
            "Confirme o Nome Enc IMOS IX da obra: tem de ser igual ao nome da "
            "encomenda no iMos."
        )
    fora = ", ".join(str(t) for t in TIPOS_FORA)
    pecas = executar(
        cfg,
        "SELECT ID, CNT, NAME1, MATID, MATNAME, MATGRID, CLENG, CWIDTH, CTHK, INFO1, "
        f"PARTPOSSTR, ISPEC, MPE_TYPE, PARENT_ID, NCNO, KMS FROM IDBGPL WHERE ORDERID = {obra} "
        f"AND (CUT_FLAG <> 0 OR CUT_FLAG IS NULL) AND TYP NOT IN ({fora}) ORDER BY ID",
    )
    grupos = executar(
        cfg, f"SELECT ID, TYP, ARTID, ASSID, NAME FROM IDBGRPS WHERE ORDERID = {obra}"
    )
    artigos = executar(
        cfg,
        f"SELECT ID, GROUPNAME, CPID, BOMFACTOR FROM IDBINFO WHERE ORDERID = {obra}",
    )
    orlas = executar(
        cfg,
        "SELECT ID, PRFNO, PRFNAME, PRFID, PRFB, PRFLEN, PTYPE, PRFTHK, STARTANGLE, ENDANGLE "
        "FROM IDBPRF "
        f"WHERE ORDERID = {obra}",
    )
    programas = executar(
        cfg,
        "SELECT c.PARTID, c.PROGRAMID, c.SEQUENCENUM, a.ATTRIBUTE, a.ATTRVALUE "
        "FROM IDBCAMPROGRAM c JOIN IDBCAMATTRVALUE a ON a.ATTRSETID = c.ATTRSETID "
        f"WHERE c.ORDERID = {obra} AND a.ATTRIBUTE IN ('ncnum', 'machine', 'mirrored', "
        "'workflow')",
    )
    gravada = None
    texto = _texto(cabecalhos[0].get("GRAVADA"))
    if texto:
        try:
            gravada = datetime.strptime(texto[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            gravada = None
    return DadosObraImos(
        nome=nome,
        cabecalho=cabecalhos[0],
        grupos=grupos,
        artigos=artigos,
        pecas=pecas,
        orlas=orlas,
        programas=programas,
        ultima_gravacao=gravada,
    )


# ---------------------------------------------------------------------------
# Contorno das peças: o XML que o iMos escreve ao gravar (só leitura)
# ---------------------------------------------------------------------------

def procurar_xml_pxm(pasta_imorder: Path, nome_obra: str) -> Path | None:
    """O ``PXM_<obra>_*CADOUTPUT.xml`` mais recente da obra, ou None."""
    pasta = Path(pasta_imorder) / nome_obra / "PXM"
    try:
        candidatos = [p for p in pasta.glob(f"PXM_{nome_obra}_*CADOUTPUT.xml") if p.is_file()]
    except OSError:
        return None
    return max(candidatos, key=lambda p: p.stat().st_mtime) if candidatos else None


def _comprimento_segmento(x0: float, y0: float, x1: float, y1: float, bulge: float) -> float:
    """Comprimento de um segmento; com ``bulge`` (arco, como no DXF), o do arco.

    No XML do iMos um arco é um ``<segment>`` com ``bulge`` = tan(ângulo/4): um quarto
    de círculo tem 0.414 (obra 1957_01_26, canto de raio 250).
    """
    corda = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    if not bulge:
        return corda
    angulo = 4 * math.atan(abs(bulge))
    return corda * angulo / (2 * math.sin(angulo / 2))


def _segmento_a_direito(segmento: ET.Element) -> bool:
    """Um segmento simples (só ponto final): reta. Arcos e o resto não."""
    if segmento.tag != "segment":
        return False
    if set(segmento.attrib) - {"x", "y", "z", "cid", "sid"}:
        return False
    return all(filho.tag == "attributes" for filho in segmento)


def forma_do_xml(parte: ET.Element) -> FormaPeca | None:
    """Lê o contorno e as arestas de um ``<part>`` do XML do iMos."""
    descricao = parte.find("description")
    if descricao is None:
        return None
    contorno = descricao.find("contour")
    if contorno is None:
        return None
    arestas_xml = {
        _inteiro(e.get("cid")): e
        for e in (descricao.find("edges") if descricao.find("edges") is not None else [])
    }
    ponto = (_numero(contorno.get("x")), _numero(contorno.get("y")))
    pontos = [ponto]
    percurso = [(ponto[0], ponto[1], 0.0, 0)]
    troços: list[tuple[int, tuple[float, float], tuple[float, float], bool, float]] = []
    for segmento in contorno:
        if segmento.tag == "attributes":
            continue
        fim = (_numero(segmento.get("x")), _numero(segmento.get("y")))
        cid = _inteiro(segmento.get("cid"))
        if cid:
            troços.append(
                (cid, ponto, fim, _segmento_a_direito(segmento), _numero(segmento.get("bulge")))
            )
        pontos.append(fim)
        percurso.append((fim[0], fim[1], _numero(segmento.get("bulge")), cid))
        ponto = fim
    if not troços:
        return None
    xs, ys = [p[0] for p in pontos], [p[1] for p in pontos]
    folga = FOLGA_LADO_RETO_MM
    arestas = []
    for cid, (x0, y0), (x1, y1), direito, bulge in troços:
        horizontal = abs(y1 - y0) <= folga
        vertical = abs(x1 - x0) <= folga
        no_retangulo = (
            (horizontal and min(abs(y0 - min(ys)), abs(y0 - max(ys))) <= folga)
            or (vertical and min(abs(x0 - min(xs)), abs(x0 - max(xs))) <= folga)
        )
        aresta = arestas_xml.get(cid)
        arestas.append(ArestaContorno(
            numero=cid,
            comprimento=_comprimento_segmento(x0, y0, x1, y1, bulge),
            reta_na_serra=direito and no_retangulo,
            perfil=_texto(aresta.get("name")) if aresta is not None else "",
            sequencia=_texto(aresta.get("do")).lower() if aresta is not None else "",
        ))
    return FormaPeca(arestas=tuple(arestas), percurso=tuple(percurso))


def aresta_sem_recorte(a: ArestaContorno) -> bool:
    """A serra não a corta e não há nada que a CNC use para a recortar."""
    return not a.reta_na_serra and a.perfil not in PERFIS_RECORTE


def arestas_a_corrigir(forma: FormaPeca) -> list[int]:
    """Os números das arestas a vermelho no desenho: sem recorte, ou com a orla antes da CNC."""
    return sorted({
        a.numero for a in forma.arestas
        if aresta_sem_recorte(a)
        or (a.perfil in PERFIS_RECORTE and a.sequencia != SEQUENCIA_XML_DEPOIS_CNC)
    })


def ler_formas_pxm(xml: Path, ids: set[int]) -> dict[int, FormaPeca]:
    """As formas das peças ``ids`` no XML do iMos (as que lá estiverem)."""
    formas: dict[int, FormaPeca] = {}
    for parte in ET.parse(xml).getroot().iter("part"):
        pid = _inteiro(parte.get("id"))
        if pid in ids:
            forma = forma_do_xml(parte)
            if forma is not None:
                formas[pid] = forma
    return formas


def juntar_formas_pxm(dados: DadosObraImos, pasta_imorder: Path | None) -> DadosObraImos:
    """Junta aos dados o contorno das peças não retangulares, lido do XML do iMos.

    Só se usa o XML se for da mesma gravação que a base (os IDs das peças mudam a
    cada gravação). Sem XML, o aviso estima os lados retos pelas medidas.
    """
    ids = {
        _inteiro(p.get("ID")) for p in dados.pecas if _inteiro(p.get("ISPEC")) != 0
    }
    if not ids:
        return dados
    xml = procurar_xml_pxm(pasta_imorder or PASTA_IMORDER_DEFEITO, dados.nome)
    if xml is None:
        return replace(dados, aviso_formas=(
            "XML do contorno do iMos não encontrado: os lados retos foram estimados "
            "pelas medidas."
        ))
    try:
        gravado = datetime.fromtimestamp(xml.stat().st_mtime)
        if dados.ultima_gravacao and gravado < dados.ultima_gravacao - timedelta(minutes=2):
            return replace(dados, aviso_formas=(
                f"XML do contorno do iMos ({xml.name}, {_hora(gravado)}) é mais antigo do "
                "que a gravação do desenho: os lados retos foram estimados pelas medidas."
            ))
        formas = ler_formas_pxm(xml, ids)
    except (OSError, ET.ParseError) as erro:
        return replace(dados, aviso_formas=(
            f"Não foi possível ler o XML do contorno do iMos ({erro}): os lados retos "
            "foram estimados pelas medidas."
        ))
    em_falta = len(ids - set(formas))
    aviso = (
        f"{em_falta} peça(s) não retangular(es) sem contorno no XML do iMos: estimadas "
        "pelas medidas." if em_falta else ""
    )
    return replace(dados, formas=formas, aviso_formas=aviso)


# ---------------------------------------------------------------------------
# Montagem da lista (sem base: testável com linhas inventadas)
# ---------------------------------------------------------------------------

def _cadeia_artigos(dados: DadosObraImos) -> Callable[[int], list[dict]]:
    """Devolve f(id da peça) -> artigos acima dela, do mais próximo ao principal.

    Na ``IDBGRPS`` cada linha aponta para a de cima pelo ``ARTID`` (o 1.º grupo de um
    artigo, ou um artigo pendurado diretamente noutro) ou pelo ``ASSID`` (o grupo pai).
    Os artigos são as linhas com ``TYP`` 2; os dados deles estão na ``IDBINFO``.
    """
    grupos = {_inteiro(g.get("ID")): g for g in dados.grupos}
    info = {_inteiro(a.get("ID")): a for a in dados.artigos}

    def acima(id_peca: int) -> list[dict]:
        artigos: list[dict] = []
        atual, vistos = grupos.get(id_peca), set()
        while atual is not None:
            gid = _inteiro(atual.get("ID"))
            if gid in vistos:
                break
            vistos.add(gid)
            if _inteiro(atual.get("TYP")) == 2:
                a = info.get(gid, {})
                bom = a.get("BOMFACTOR")
                artigos.append({
                    "id": gid,
                    "nome": _texto(a.get("GROUPNAME")) or _texto(atual.get("NAME")),
                    "name": _texto(a.get("CPID")),
                    "quantidade": 1.0 if bom is None or _texto(bom) == "" else _numero(bom, 1.0),
                })
            artid, assid = _inteiro(atual.get("ARTID")), _inteiro(atual.get("ASSID"))
            seguinte = artid or assid
            atual = grupos.get(seguinte) if seguinte else None
        return artigos

    return acima


def _piso(artigos: list[dict]) -> str:
    """O piso é o «Name» do artigo principal; se esse não tiver piso, o do mais próximo.

    Não é piso: o "." por defeito, o próprio número do artigo (o iMos preenche o «Name»
    de um artigo novo com o ID dele, ex.: 49187) e o nome do grupo repetido.
    """
    for artigo in reversed(artigos):
        nome = artigo["name"]
        if nome in PISO_VAZIO or nome == str(artigo["id"]) or nome == artigo["nome"]:
            continue
        return nome
    return ""


def _programas_por_peca(dados: DadosObraImos) -> dict[int, list[str]]:
    """Números de programa CNC de cada peça, como o ``PXM_PROGRAM_INFO_VALID`` do .cfg."""
    por_programa: dict[tuple[int, str], dict] = defaultdict(dict)
    for linha in dados.programas:
        chave = (_inteiro(linha.get("PARTID")), _texto(linha.get("PROGRAMID")))
        atributos = por_programa[chave]
        atributos["seq"] = _inteiro(linha.get("SEQUENCENUM"))
        atributos[_texto(linha.get("ATTRIBUTE")).lower()] = _texto(linha.get("ATTRVALUE"))
    por_peca: dict[int, list[dict]] = defaultdict(list)
    for (id_peca, _), atributos in por_programa.items():
        por_peca[id_peca].append(atributos)
    numeros: dict[int, list[str]] = {}
    for id_peca, progs in por_peca.items():
        lista: list[str] = []
        for prog in sorted(progs, key=lambda p: p.get("seq", 0)):
            numero = prog.get("ncnum", "")
            if not numero or prog.get("machine", "").startswith("Dummy"):
                continue
            if prog.get("mirrored", "").lower() == "yes" or numero in lista:
                continue
            lista.append(numero)
        numeros[id_peca] = lista
    return numeros


# As máquinas para que o CAM da obra tem de ser gerado: as que se assinalam no iMos ao gerar
# o CAM (o «workflow» de cada programa). Sem elas a peça não se faz na fábrica (o Paulo,
# 05-12-2026). A LE_BHT_500_Encosta_Tras e a STANDARD não são obrigatórias.
MAQUINAS_CAM_OBRIGATORIAS: tuple[str, ...] = (
    "CNC_CENTATEQ_E510", "LE_ABD", "LE_CNC_Encosta_Tras", "LE_DRILLTEQ_V310", "LE_H600",
)


def avisos_maquinas_cam(
    dados: DadosObraImos, pasta_imorder: Path | None = None,
    obrigatorias: tuple[str, ...] = MAQUINAS_CAM_OBRIGATORIAS,
) -> list[str]:
    """O que falta ao CAM da obra nas máquinas obrigatórias: nenhum programa gerado, ou
    programas (.mpr) mais antigos do que a última gravação do desenho."""
    por_programa: dict[tuple[int, str], dict] = defaultdict(dict)
    for linha in dados.programas:
        chave = (_inteiro(linha.get("PARTID")), _texto(linha.get("PROGRAMID")))
        por_programa[chave][_texto(linha.get("ATTRIBUTE")).lower()] = _texto(linha.get("ATTRVALUE"))
    pecas: dict[str, set[int]] = defaultdict(set)
    maquina_de: dict[str, str] = {}
    for (id_peca, _prog), atributos in por_programa.items():
        workflow = atributos.get("workflow", "")
        if workflow:
            pecas[workflow].add(id_peca)
            maquina_de.setdefault(workflow, atributos.get("machine", ""))
    raiz = Path(pasta_imorder or PASTA_IMORDER_DEFEITO) / dados.nome / "PXM"
    avisos = []
    for workflow in obrigatorias:
        if not pecas.get(workflow):
            avisos.append(f"{workflow}: o CAM desta máquina não foi gerado (nenhuma peça).")
            continue
        if dados.ultima_gravacao is None:
            continue
        pasta = raiz / maquina_de.get(workflow, "") / workflow
        try:
            programas = sorted(pasta.glob("*.mpr"))[:40]
            recente = max((p.stat().st_mtime for p in programas), default=None)
        except OSError:
            continue  # sem acesso à pasta: fica só a verificação pela base
        if recente is not None and datetime.fromtimestamp(recente) < (
                dados.ultima_gravacao - timedelta(minutes=2)):
            avisos.append(
                f"{workflow}: os programas são de {_hora(datetime.fromtimestamp(recente))}, antes "
                f"da última gravação do desenho ({_hora(dados.ultima_gravacao)}). Gere o CAM de novo.")
    return avisos


def artigo_composto(artigo_nome: str, sub_artigo: str, descricao: str) -> str:
    """A coluna Artigo da lista: ``ArtigoNome[_Artigo/SubArtigo]_Descricao``.

    Regra do Paulo (19-11-2026, Excel da obra 1957_01_26): a ``Descricao`` é a do artigo
    (ex.: RP_A_01_MENINA); o Artigo/SubArtigo só entra quando é diferente do ArtigoNome
    (ex.: RP_A_01_GV1_MENINA). As partes vazias não entram. A Posicao não entra.
    """
    partes = [artigo_nome]
    if sub_artigo and sub_artigo != artigo_nome:
        partes.append(sub_artigo)
    partes.append(descricao)
    # O iMos põe "." num artigo a que ninguém deu nome: não entra.
    return "_".join(p for p in partes if p and p not in PISO_VAZIO)


def _e_lado_reto(aresta: dict, comp: float, larg: float) -> bool:
    """A aresta é um lado inteiro da peça (a serra corta-o): tem o comp. ou a larg."""
    medida = _numero(aresta.get("PRFLEN"))
    return any(abs(medida - lado) <= FOLGA_LADO_RETO_MM for lado in (comp, larg) if lado)


def _falhas_forma(arestas: list[dict], comp: float = 0.0, larg: float = 0.0) -> list[str]:
    """O que falta às arestas de uma peça não retangular para a CNC lhe dar a forma.

    Regra do Paulo (19-11-2026): os lados retos corta-os a serra; as outras arestas do
    contorno (``PTYPE`` diferente de «I») têm de ter um perfil de recorte
    (``PERFIS_RECORTE``). Qualquer aresta com perfil de recorte tem de estar com
    «Orla depois de CNC». Como a base não tem os pontos do contorno, lado reto = aresta
    com o comprimento ou a largura inteiros da peça: um lado reto mais curto (ex.: o
    lado de 253.9 de um trapézio de 600 x 500) aparece no aviso e confirma-se à vista.
    """
    if not arestas:
        return ["sem arestas na base"]
    com_perfil = [a for a in arestas if _texto(a.get("PRFID")) in PERFIS_RECORTE]
    sem_perfil = [
        a for a in arestas
        if a not in com_perfil and not _e_lado_reto(a, comp, larg)
    ]
    sequencia_errada = [
        a for a in com_perfil
        if not _texto(a.get("PRFB")).startswith(SEQUENCIA_ORLA_DEPOIS_CNC)
    ]
    falhas = []

    def lados(lista: list[dict]) -> str:
        ordenadas = sorted(lista, key=lambda a: _inteiro(a.get("PRFNO")))
        return ", ".join(
            f"{_inteiro(a.get('PRFNO'))} ({_numero(a.get('PRFLEN')):.1f} mm)"
            if _texto(a.get("PRFLEN")) else str(_inteiro(a.get("PRFNO")))
            for a in ordenadas
        )

    if sem_perfil:
        falhas.append(
            f"aresta(s) {lados(sem_perfil)} não é(são) lado(s) inteiro(s) da peça e "
            "não tem(têm) perfil de recorte"
        )
    if sequencia_errada:
        falhas.append(
            f"aresta(s) {lados(sequencia_errada)} com perfil de recorte mas sem "
            "«Orla depois de CNC»"
        )
    return falhas


def _falhas_forma_xml(forma: FormaPeca) -> list[str]:
    """Como :func:`_falhas_forma`, mas com o contorno verdadeiro (XML do iMos)."""
    precisam = [a for a in forma.arestas if aresta_sem_recorte(a)]
    sequencia_errada = [
        a for a in forma.arestas
        if a.perfil in PERFIS_RECORTE and a.sequencia != SEQUENCIA_XML_DEPOIS_CNC
    ]

    def lados(lista: list[ArestaContorno]) -> str:
        return ", ".join(
            f"{a.numero} ({a.comprimento:.1f} mm)" for a in sorted(lista, key=lambda a: a.numero)
        )

    falhas = []
    if precisam:
        falhas.append(
            f"aresta(s) {lados(precisam)} não é(são) lado(s) reto(s) da serra e não "
            "tem(têm) perfil de recorte"
        )
    if sequencia_errada:
        falhas.append(
            f"aresta(s) {lados(sequencia_errada)} com perfil de recorte mas sem "
            "«Orla depois de CNC»"
        )
    return falhas


def _e_frente_u(peca: dict, maes_com_filhas: set[int]) -> bool:
    """A peça-mãe da frente de gaveta em U, que vai à lista sem material."""
    return (
        _inteiro(peca.get("MPE_TYPE")) == 1
        and _inteiro(peca.get("ID")) in maes_com_filhas
        and "frente" in _texto(peca.get("NAME1")).casefold()
    )


def juntar_nota(nota: str, extra: str) -> str:
    """Junta ``extra`` à nota da peça sem a perder (``"nota + extra"``)."""
    if not nota:
        return extra
    if extra in nota:
        return nota
    return f"{nota} + {extra}"


def tirar_nota_cam(nota: str) -> str:
    """A nota como veio do iMos, sem o alerta do CAM (para comparar com o .cfg)."""
    for forma in (f" + {NOTA_CAM_EM_FALTA}", NOTA_CAM_EM_FALTA):
        if nota.endswith(forma):
            return nota[: -len(forma)]
    return nota


def montar_lista(dados: DadosObraImos) -> list[LinhaCorte]:
    """Monta as linhas da lista de corte, juntando as peças com as colunas todas iguais."""
    acima = _cadeia_artigos(dados)
    # Os IDs mudam sempre que a obra é gravada: liga-se pelo PARENT_ID desta leitura.
    maes_com_filhas = {
        _inteiro(p.get("PARENT_ID")) for p in dados.pecas if _inteiro(p.get("PARENT_ID"))
    }
    programas = _programas_por_peca(dados)
    # Peças com programa só nas máquinas Dummy* (sem CNC a sério): o aviso diz isso.
    so_dummy = {
        _inteiro(l.get("PARTID")) for l in dados.programas
        if _texto(l.get("ATTRIBUTE")).lower() == "machine"
        and _texto(l.get("ATTRVALUE")).startswith("Dummy")
    }
    orlas: dict[int, dict[str, str]] = defaultdict(dict)
    arestas: dict[int, list[dict]] = defaultdict(list)
    for linha in dados.orlas:
        if _texto(linha.get("PTYPE")).upper() == "I":
            continue  # perfis interiores (rasgos, cavidades)
        arestas[_inteiro(linha.get("ID"))].append(linha)
        coluna = ORLAS.get(_inteiro(linha.get("PRFNO")))
        if coluna:
            orlas[_inteiro(linha.get("ID"))][coluna] = _texto(linha.get("PRFNAME"))
    cab = dados.cabecalho

    linhas: dict[tuple, LinhaCorte] = {}
    for peca in dados.pecas:
        material = _texto(peca.get("MATNAME")) or _texto(peca.get("MATID"))
        mae = not material and _e_frente_u(peca, maes_com_filhas)
        if not material and not mae:
            continue  # sem material: o .cfg também não a exporta
        id_peca = _inteiro(peca.get("ID"))
        artigos = acima(id_peca)
        quantidade = _numero(peca.get("CNT"))
        for artigo in artigos:
            quantidade *= artigo["quantidade"]
        ncs = programas.get(id_peca, [])
        descricao = DESCRICAO_FRENTE_U if mae else _texto(peca.get("NAME1"))
        sub_artigo = artigos[0]["nome"] if artigos else ""
        artigo_nome = artigos[-1]["nome"] if artigos else ""
        rp = _texto(peca.get("PARTPOSSTR")).split(".")[0]
        descricao_artigo = _piso(artigos)
        falhas: list[str] = []
        if not mae and _inteiro(peca.get("ISPEC")) != 0:
            forma = dados.formas.get(id_peca)
            falhas = (
                _falhas_forma_xml(forma) if forma is not None
                else [
                    f + " [lados retos estimados pelas medidas]"
                    for f in _falhas_forma(
                        arestas.get(id_peca, []),
                        _numero(peca.get("CLENG")), _numero(peca.get("CWIDTH")),
                    )
                ]
            )
        notas = _texto(peca.get("INFO1"))
        if not mae and _inteiro(peca.get("ISPEC")) != 0 and (falhas or not ncs):
            # Pedido do Paulo (19-11-2026): mais um aviso, na própria lista. A nota
            # que vem do iMos fica; o alerta junta-se a ela.
            notas = juntar_nota(notas, NOTA_CAM_EM_FALTA)
        colunas = {
            "Descricao": descricao,
            "Material": material,
            "Comp.": f"{_numero(peca.get('CLENG')):.1f}",
            "Larg.": f"{_numero(peca.get('CWIDTH')):.1f}",
            "Esp": f"{_numero(peca.get('CTHK')):.1f}",
            "Veio": "0" if _inteiro(peca.get("MATGRID")) == 0 else "1",
            "CNC_1": ncs[0] if ncs else "",
            "CNC_2": ncs[1] if len(ncs) > 1 else "",
            "Enc.": _texto(cab.get("ARTICLENO")),
            "Cliente": _texto(cab.get("CLIENT")),
            "RP": rp,
            "Notas": notas,
            "Artigo": artigo_composto(artigo_nome, sub_artigo, descricao_artigo) or rp,
            "Artigo/SubArtigo": sub_artigo,
            DESCRICAO_ARTIGO: descricao_artigo,
            "ArtigoNome": artigo_nome,
            "ISPEC": str(_inteiro(peca.get("ISPEC"))),
            "Posicao": rp,
        }
        for coluna in ORLAS.values():
            # A mãe da frente em U não leva orlas: as filhas já as têm (senão o
            # ResumoOrlas contava-as duas vezes).
            colunas[coluna] = "" if mae else orlas.get(id_peca, {}).get(coluna, "")
        chave = tuple(colunas[c] for c in COLUNAS_CSV if c != "Qt.")
        if chave not in linhas:
            linhas[chave] = LinhaCorte(
                colunas=colunas, mae=mae, so_dummy=id_peca in so_dummy and not ncs
            )
        linhas[chave].qt += quantidade
        ncno = _texto(peca.get("NCNO"))
        if ncno and ncno not in linhas[chave].ncnos:
            linhas[chave].ncnos.append(ncno)
        linhas[chave].ids_peca.append(id_peca)
        for falha in falhas:
            if falha not in linhas[chave].falhas_forma:
                linhas[chave].falhas_forma.append(falha)
    # Como o .cfg (POSITION_SORT): por posição; dentro dela, pela ordem das peças.
    return sorted(linhas.values(), key=lambda l: l.colunas["RP"])


def pecas_forma_sem_cam(linhas: list[LinhaCorte]) -> list[str]:
    """As peças não retangulares (ISPEC <> 0) que a CNC não vai recortar, para avisar.

    Uma peça com contorno especial tem de ser feita na CNC. Avisa quando:

    - não tem programa CAM (CNC_1 vazio). O ``NCNO`` não serve: o iMos preenche-o
      sempre (é o número reservado); vale o programa na base (``IDBCAMPROGRAM``);
    - tem programa (ex.: só furos), mas alguma aresta do contorno não tem o perfil de
      recorte ou não está com «Orla depois de CNC» (ideia do Paulo, 19-11-2026): sem
      isso a fresa não dá a forma à peça.
    """
    avisos = []
    for linha in linhas:
        ispec = _inteiro(linha.valor("ISPEC"))
        if linha.mae or ispec == 0:
            continue
        if linha.valor("CNC_1"):
            sem_cam = []
        elif linha.so_dummy:
            sem_cam = ["sem programa CAM numa CNC (só na máquina Dummy)"]
        else:
            sem_cam = ["sem programa CAM"]
        falhas = sem_cam + linha.falhas_forma
        if not falhas:
            continue
        forma = FORMAS_ISPEC.get(ispec, f"forma especial, ISPEC {ispec}")
        avisos.append(
            f"{linha.valor('Descricao')} ({linha.valor('Comp.')} x {linha.valor('Larg.')}, "
            f"{linha.valor('Artigo')}; {forma}): " + "; ".join(falhas)
        )
    return avisos


# ---------------------------------------------------------------------------
# Corte em ângulo (sutado) com orla na mesma aresta (o Paulo, 24-12-2026)
# ---------------------------------------------------------------------------
# O iMos desconta a orla medida na face inclinada (esp / cos do ângulo) e só volta a somar a
# espessura: a medida de corte encolhe umas décimas e o corte da CNC fica recuado do vértice.
# Avisa-se em qualquer ângulo; a medida NÃO se corrige na lista (a CNC cortava igual).

TOLERANCIA_ANGULO = 0.1  # graus: restos de arredondamento do desenho (há 0.05 na base)
# Perfis de recorte sem orla: a espessura de 0.1 é fictícia. Os «com_Orla» levam-na mesmo.
PERFIS_SEM_ORLA = tuple(p for p in PERFIS_RECORTE if "com_Orla" not in p)


def lados_sutados(arestas: list[dict]) -> list[dict]:
    """As arestas do contorno com orla verdadeira e corte em ângulo (0 = a direito)."""
    lados = []
    for a in sorted(arestas, key=lambda a: _inteiro(a.get("PRFNO"))):
        esp = _numero(a.get("PRFTHK"))
        angulos = [_numero(a.get("STARTANGLE")), _numero(a.get("ENDANGLE"))]
        maior = max(abs(angulo) for angulo in angulos)
        if (_texto(a.get("PTYPE")).upper() == "I" or esp <= 0 or maior <= TOLERANCIA_ANGULO
                or _texto(a.get("PRFID")) in PERFIS_SEM_ORLA):
            continue
        numero = _inteiro(a.get("PRFNO"))
        lados.append({
            "numero": numero,
            "lado": ORLAS.get(numero, f"aresta {numero}").removeprefix("Orla "),
            "orla": _texto(a.get("PRFNAME")) or _texto(a.get("PRFID")),
            "esp": round(esp, 2),
            "angulos": [round(angulo, 1) for angulo in angulos],
            "falta": round(esp * (1 / math.cos(math.radians(maior)) - 1), 3),
        })
    return lados


def definicao_sem_orla(definicao: str, lados: list[dict]) -> str:
    """O nome da definição de peça sem orla nesses lados: LT_2101, lados 2 e 4 → LT_2000.

    Nome = prefixo + 4 algarismos, o N.º do lado N (0 sem orla, 1 = 0.4 mm, 2 = 1 mm).
    "" quando o nome não é assim, ou já diz que esses lados não têm orla.
    """
    achado = re.fullmatch(r"(.+_)([0-2]{4})", definicao)
    if not achado or not lados:
        return ""
    algarismos = list(achado.group(2))
    for lado in lados:
        n = lado["numero"]
        if not 1 <= n <= 4 or algarismos[n - 1] == "0":
            return ""
        algarismos[n - 1] = "0"
    return achado.group(1) + "".join(algarismos)


def definicoes_existentes(
    cfg: ImosConfig, nomes, *, executar: Executar = run_imos_select
) -> set[str]:
    """Quais destas definições de peça existem na base da obra (tabela KMS, só SELECT)."""
    nomes = sorted({n for n in nomes if n})
    if not nomes:
        return set()
    lista_sql = ", ".join("N'" + n.replace("'", "''") + "'" for n in nomes)
    linhas = executar(cfg, f"SELECT NAME FROM KMS WHERE NAME IN ({lista_sql})")
    return {_texto(linha.get("NAME")) for linha in linhas}


# ---------------------------------------------------------------------------
# CSV
# ---------------------------------------------------------------------------

def escrever_csv(linhas: list[LinhaCorte], destino: Path) -> Path:
    """Escreve o CSV como o do iMos: «;», CRLF, ANSI e uma «;» no fim de cada linha."""
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    texto = ["".join(f"{CABECALHO_CSV.get(c, c)};" for c in COLUNAS_CSV)]
    for linha in linhas:
        texto.append("".join(f"{linha.valor(c).replace(';', ',')};" for c in COLUNAS_CSV))
    destino.write_bytes(("\r\n".join(texto) + "\r\n").encode("cp1252", errors="replace"))
    return destino


def ler_csv(caminho: Path) -> list[dict[str, str]]:
    """Lê um CSV da lista de corte (do .cfg ou deste módulo).

    A 2.ª coluna «Descricao» (a do artigo, neste módulo) fica com a chave
    ``DESCRICAO_ARTIGO``, para não tapar a da peça.
    """
    with Path(caminho).open(encoding="cp1252", errors="replace", newline="") as f:
        leitor = csv.reader(f, delimiter=";")
        cabecalho = next(leitor, [])
        nomes: list[str] = []
        for nome in (c.strip() for c in cabecalho):
            if nome == "Descricao" and nome in nomes:
                nome = DESCRICAO_ARTIGO
            nomes.append(nome)
        return [
            {k: (v or "").strip() for k, v in zip(nomes, valores) if k}
            for valores in leitor
            if any(v.strip() for v in valores)
        ]


# ---------------------------------------------------------------------------
# Comparação com o CSV do .cfg
# ---------------------------------------------------------------------------

_COLUNAS_COMPARADAS = (
    "Veio", "Orla ESQ", "Orla DIR", "Orla CIMA", "Orla BAIXO", "CNC_1", "CNC_2",
    "Enc.", "Cliente",
)


def comparar_com_csv_imos(
    linhas: list[LinhaCorte], linhas_csv: list[dict[str, str]], *, maximo: int = 40
) -> ComparacaoLista:
    """Compara a lista da base com o CSV do .cfg, peça a peça e coluna a coluna.

    Agrupa pelas colunas que identificam a peça (descrição, material, medidas, posição,
    notas) e compara as quantidades e o resto das colunas do CSV antigo. As colunas
    novas não entram: o .cfg não as tem; nem a linha da frente em U, que o .cfg
    nunca exporta.
    """
    col_pos = next(
        (c for c in ("RP", "Posicao", "Artigo") if linhas_csv and c in linhas_csv[0]), "RP"
    )

    def chave(get, pos) -> tuple:
        # O alerta do CAM é do Martelo: o .cfg não o tem.
        return (get("Descricao"), get("Material"), get("Comp."), get("Larg."), get("Esp"),
                pos, tirar_nota_cam(get("Notas")))

    qt_base: dict[tuple, float] = defaultdict(float)
    qt_csv: dict[tuple, float] = defaultdict(float)
    val_base: dict[tuple, dict[str, set]] = defaultdict(lambda: defaultdict(set))
    val_csv: dict[tuple, dict[str, set]] = defaultdict(lambda: defaultdict(set))
    for linha in linhas:
        if linha.mae:
            continue
        k = chave(linha.valor, linha.valor("RP"))
        qt_base[k] += linha.qt
        for c in _COLUNAS_COMPARADAS:
            val_base[k][c].add(linha.valor(c))
    for r in linhas_csv:
        k = chave(lambda c: r.get(c, ""), r.get(col_pos, ""))
        qt_csv[k] += _numero(r.get("Qt."))
        for c in _COLUNAS_COMPARADAS:
            val_csv[k][c].add(r.get(c, ""))

    diferencas: list[str] = []
    for k in sorted(set(qt_base) | set(qt_csv)):
        b, c = qt_base.get(k, 0.0), qt_csv.get(k, 0.0)
        if abs(b - c) > 1e-6:
            desc, mat, comp, larg, _, pos, notas = k
            diferencas.append(
                f"{pos} | {desc} | {mat} | {comp} x {larg}"
                + (f" | nota «{notas}»" if notas else "")
                + f": base {b:g}, CSV {c:g}"
            )
    for c in _COLUNAS_COMPARADAS:
        erradas = [k for k in qt_base if k in qt_csv and val_base[k][c] != val_csv[k][c]]
        if erradas:
            k = erradas[0]
            diferencas.append(
                f"Coluna {c}: diferente em {len(erradas)} peça(s); ex.: {k[5]} | {k[0]} "
                f"{k[2]} x {k[3]}: base {sorted(val_base[k][c])}, CSV {sorted(val_csv[k][c])}"
            )
    total = len(diferencas)
    if total > maximo:
        diferencas = diferencas[:maximo] + [f"... e mais {total - maximo} diferença(s)."]
    return ComparacaoLista(
        pecas_base=sum(qt_base.values()),
        pecas_csv=sum(qt_csv.values()),
        linhas_base=sum(1 for l in linhas if not l.mae),
        linhas_csv=len(linhas_csv),
        diferencas=diferencas,
    )


# ---------------------------------------------------------------------------
# Ficheiros de apoio na subpasta da obra
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FicheirosListaBase:
    """Os ficheiros de apoio da lista de uma obra e o resultado da comparação."""

    pasta: Path
    csv: Path
    relatorio: Path
    csv_imos: Path | None
    comparacao: ComparacaoLista | None
    resumo: str


def procurar_csv_imos(
    nome_enc: str, pastas: tuple[Path, ...] = PASTAS_CSV_IMOS
) -> Path | None:
    """O CSV do .cfg que a ``Import_CSV_Imos_1`` importaria para esta obra.

    A macro aceita o 1.º ``*.csv`` com o nome da obra; aqui vale primeiro o nome
    exato que o .cfg escreve (``<obra>_Lista_Corte.csv``).
    """
    nome = _texto(nome_enc)
    if not nome:
        return None
    for pasta in pastas:
        try:
            exato = pasta / f"{nome}_Lista_Corte.csv"
            if exato.is_file():
                return exato
            if not pasta.is_dir():
                continue
            for ficheiro in sorted(pasta.glob("*.csv")):
                if nome.casefold() in ficheiro.name.casefold():
                    return ficheiro
        except OSError:
            continue
    return None


def _hora(valor: datetime | None) -> str:
    return valor.strftime("%d-%m-%Y %H:%M") if valor else "(sem data)"


def _encurtar(texto: list[str], maximo: int = 6) -> list[str]:
    """As linhas para o ecrã: das listas («  - …») só as primeiras; o resto fica no ficheiro."""
    curto: list[str] = []
    seguidas = 0
    for linha in [*texto, ""]:
        if linha.startswith("  - "):
            seguidas += 1
            if seguidas <= maximo:
                curto.append(linha)
            continue
        if seguidas > maximo:
            curto.append(f"  … e mais {seguidas - maximo} (lista completa no ficheiro da comparação)")
        seguidas = 0
        curto.append(linha)
    return curto[:-1]


def gravar_lista_base(
    pasta_obra: Path,
    dados: DadosObraImos,
    linhas: list[LinhaCorte],
    *,
    csv_imos: Path | None = None,
    agora: datetime | None = None,
) -> FicheirosListaBase:
    """Escreve o CSV e o relatório da comparação na subpasta de apoio da obra."""
    pasta = Path(pasta_obra) / PASTA_LISTA_BASE
    nome = dados.nome
    csv_base = escrever_csv(linhas, pasta / f"{nome}_Lista_Corte_Base.csv")
    pecas = sum(l.qt for l in linhas)

    texto = [
        "Lista de corte lida pelo Martelo da base do iMos",
        f"Obra: {nome}",
        f"Lida em: {_hora(agora or datetime.now())}",
        f"Desenho gravado no iMos: {_hora(dados.ultima_gravacao)}",
        f"Lista da base: {len(linhas)} linhas, {pecas:g} peças",
    ]
    comparacao = None
    if csv_imos is None:
        texto.append("CSV do iMos: não encontrado — não houve comparação.")
    else:
        try:
            exportado = datetime.fromtimestamp(csv_imos.stat().st_mtime)
            comparacao = comparar_com_csv_imos(linhas, ler_csv(csv_imos))
        except OSError as erro:
            texto.append(f"CSV do iMos: não foi possível ler {csv_imos} ({erro}).")
        else:
            texto.append(
                f"CSV do iMos: {csv_imos} (exportado {_hora(exportado)}): "
                f"{comparacao.linhas_csv} linhas, {comparacao.pecas_csv:g} peças"
            )
            if dados.ultima_gravacao and dados.ultima_gravacao > exportado:
                texto.append(
                    "ATENÇÃO: o desenho foi gravado DEPOIS de o CSV ser exportado; as "
                    "diferenças podem ser só isso. Exporte o CSV outra vez para comparar."
                )
            if comparacao.iguais:
                texto.append("Resultado: as peças, quantidades e colunas do CSV são IGUAIS.")
            else:
                texto.append(f"Resultado: {len(comparacao.diferencas)} diferença(s):")
                texto.extend(f"  - {d}" for d in comparacao.diferencas)
    texto.append(
        "As linhas iguais em todas as colunas ficam numa só (o .cfg às vezes parte-as); "
        "por isso o número de linhas pode ser menor com as mesmas peças."
    )
    maes = [l for l in linhas if l.mae]
    if maes:
        texto.append(
            f"Frente em U: {len(maes)} linha(s) «{DESCRICAO_FRENTE_U}» sem material "
            "(o Cut-Rite não as corta; cortam-se as peças que as compõem). O CSV do "
            "iMos não as tem: ficam fora da comparação."
        )
    sem_cam = pecas_forma_sem_cam(linhas)
    if sem_cam:
        texto.append(
            f"ATENÇÃO: {len(sem_cam)} peça(s) não retangular(es) que a CNC não vai "
            "recortar (falta o CAM, ou o perfil de recorte / «Orla depois de CNC» "
            "nas arestas que não são lados retos):"
        )
        texto.extend(f"  - {p}" for p in sem_cam)
    if dados.aviso_formas:
        texto.append(dados.aviso_formas)
    texto.append(
        "Coluna Artigo = ArtigoNome_Descricao do artigo, com o Artigo/SubArtigo no meio "
        "quando é diferente do ArtigoNome. Colunas só no separador da importação: "
        "Artigo/SubArtigo, Descricao (do artigo), ArtigoNome, ISPEC, Posicao. Saíram: "
        + ", ".join(COLUNAS_TIRADAS) + "."
    )
    relatorio = pasta / f"{nome}_Comparacao_com_CSV_iMos.txt"
    relatorio.write_text("\r\n".join(texto) + "\r\n", encoding="utf-8-sig", newline="")
    return FicheirosListaBase(
        pasta=pasta,
        csv=csv_base,
        relatorio=relatorio,
        csv_imos=csv_imos,
        comparacao=comparacao,
        resumo="\n".join(_encurtar(texto)),
    )
