"""Lista de Material Integrada — ENSAIO dentro do Martelo (F0, 2.ª parte, 28-11-2026).

Estudo e decisões: ``docs/39_lista_material_integrada_estudo.md``. Este módulo não tem
Qt: lê as linhas que :mod:`lista_corte_imos_base_service` monta da base do iMos e guarda
a lista de trabalho num ficheiro JSON na pasta da obra (subpasta ``PASTA_LISTA``). Nesta
fase de ensaio NÃO há tabelas novas na base de dados do Martelo: o Paulo testa numa obra
real e, depois de validado, a lista passa para tabelas ``lm_*`` (F1).

O que faz:

- **reimportar sem perder o trabalho** (pedido do Paulo, 28-11): cada linha tem uma chave
  feita com os Nº das peças no iMos (``IDBGPL.NCNO``, o do código de barras), que não
  mudam quando a obra volta a ser gravada (confirmado em 16 obras, 3 129 peças). A fusão
  é a 3 (o que veio do iMos da última vez / o que está na lista / o que vem agora):
  só o iMos mudou → atualiza; só o utilizador mudou → fica; os dois mudaram para valores
  diferentes → conflito, escolhido à mão;
- **avisos de CAM**: peças com forma (ISPEC 1 a 3) sem programa ou com o contorno sem
  perfil de recorte — as mesmas regras da lista da base (nota «CAM NAO ATRIBUIDO…»);
- **avisos de orla**: a cor da orla não tem nada a ver com a do material (ex.: AGL branco
  B3768 com PVC carvalho). Em ~90 % dos casos a orla é da cor do material; os casos
  particulares aceitam-se uma vez e ficam guardados na lista;
- **colagens**: as linhas com o mesmo código na coluna Colar formam um conjunto; a peça
  base é a maior e as outras encostam a um comprimento (C1/C2) ou a uma largura (L1/L2)
  da base, ou ao centro, com um desvio em mm que o utilizador acerta.
"""

from __future__ import annotations

import ast
import copy
import math
import getpass
import json
import operator
import os
import re
import socket
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from app.domain import codigo_colar
from app.services.ficheiro_partilhado import gravar_texto_atomico

PASTA_LISTA = "Lista_Material_Integrada"
# 2 (29-11-2026): Veio passou a S/N, como na LISTAGEM_CUT_RITE do Excel.
# 3 (01-12-2026): as linhas apagadas saem da lista (registo «eliminadas»).
VERSAO_FICHEIRO = 3

# Colunas da lista, pela ordem da LISTAGEM_CUT_RITE do Excel (pedido do Paulo, 29-11:
# a mesma ordem, com o ID em 1.º). «ID» é o número da linha (fixo depois de criado: o
# código Colar aponta para ele); no fim, as colunas que só esta lista tem.
COLUNAS: tuple[str, ...] = (
    "ID", "Descricao", "Material", "Comp.", "Larg.", "Qt.", "Veio", "Orla", "Cliente",
    "Ref_Cliente", "Processo", "Artigo", "Notas", "Esp", "Grafico Orlas", "Orla ESQ",
    "Orla DIR", "Orla CIMA", "Orla BAIXO", "CNC_1", "CNC_2", "Colar", "+Comp", "+Larg",
    "Esp.Mat", "Esp.Final", "Tipo_Lacagem", "RP", "ISPEC", "NCNO",
)
# Título de cada coluna na grelha (o Excel escreve Comp, Larg e Qt sem ponto).
TITULOS: dict[str, str] = {
    "Comp.": "Comp", "Larg.": "Larg", "Qt.": "Qt", "Descricao": "Descrição",
    # «RP» é o campo Posição do iMos (o Paulo, 29-11): o nome muda só no título.
    "RP": "Posicao",
}
# Escondidas por defeito (ficam na lista e no Excel/Cut-Rite, pela mesma ordem).
OCULTAS_PADRAO: tuple[str, ...] = ("Orla", "Grafico Orlas")
# As que vêm do iMos (entram na fusão). Colar, Orla, +Comp, +Larg e Tipo_Lacagem são
# só de quem faz a lista.
COLUNAS_IMOS: tuple[str, ...] = (
    "Descricao", "Material", "Comp.", "Larg.", "Esp", "Qt.", "Veio",
    "Orla ESQ", "Orla DIR", "Orla CIMA", "Orla BAIXO", "CNC_1", "CNC_2",
    "Artigo", "Notas", "RP", "ISPEC", "NCNO",
)
# Calculadas (como as fórmulas do Excel): não se guardam nas linhas.
CALCULADAS: tuple[str, ...] = (
    "Cliente", "Ref_Cliente", "Processo", "Grafico Orlas", "Esp.Mat", "Esp.Final",
)
SO_LEITURA: tuple[str, ...] = ("ID", "ISPEC", "NCNO") + CALCULADAS
COLUNAS_NUMERO: tuple[str, ...] = ("Comp.", "Larg.", "Esp", "Qt.", "+Comp", "+Larg")
COLUNAS_ORLA: tuple[str, ...] = ("Orla ESQ", "Orla DIR", "Orla CIMA", "Orla BAIXO")
GRAFICO_ORLAS = "111:111:000:000"   # o mesmo em todas as linhas (Copia_List_Soft_Cut_Rite)

# Ordem das peças: a lista da folha DEFENICOES do Excel (coluna A, a partir da linha 4),
# tal como estava a 29-11-2026. Cada utilizador pode mudá-la (Opções › Ordem das peças).
ORDEM_PADRAO: tuple[str, ...] = (
    "Costa", "Costas", "Costa_Gaveta", "Costa Canto Recorte", "Enchimento Guarnicao",
    "Guarnição", "Divisória", "Painel", "Painel Costa", "Painel Canto",
    "Painel Acabamento", "Lateral Acabamento", "Fundo Acabamento", "Lateral",
    "Lateral Canto", "Lateral Esquerda", "Lateral Direita", "Regua Aro Correr Inf",
    "Regua Aro Correr Sup", "Regua Aro Correr Vertical", "Tampo", "Topo", "Topo Canto L",
    "Teto", "Fundo", "Fundo Canto L", "Maleiro", "Prateleira Fixa",
    "Prateleira Fixa Canto L", "Prateleira Amovivel", "Prateleira Amovivel Canto L",
    "Frente Falsa", "Porta Direita", "Porta Esquerda", "Porta Correr Painel", "Porta",
    "Porta_Descer/Subir", "Gaveteiro Lateral", "Gaveteiro Vista",
    "Travessa Tampo Gaveteiro", "Gaveteiro Tampo", "Gaveteiro Fundo", "Frente Gaveta",
    "Frente de Gaveta", "Gaveteiro Lateral Gaveta", "Lateral Gaveta",
    "Gaveteiro Lateral Gaveta_Vidro", "Gaveteiro Fundo Gaveta", "Fundo Gaveta",
    "Prateleira Correr", "Gaveteiro Fundo Gaveta Veludo", "Gaveteiro Traseira Gaveta",
    "Divisoes Gaveta Acrilica", "Vista Vertical", "Vista Horizontal", "Sanca",
    "Remate Teto", "Rodape", "Rodape Frente", "Rodape Interior", "Guarnição Vertical",
    "Guarnição Horizontal", "Enchimento",
)
CHAVE_ORDEM = "lista_material_integrada_ordem_pecas"

ESTADO_NOVA = "nova"     # entrou na última importação
ESTADO_SAIU = "saiu"     # já não está no iMos: fica riscada até alguém a eliminar
ESTADO_MANUAL = "manual"  # acrescentada à mão na lista

# Se o «trinco» de edição tiver mais do que isto, considera-se esquecido. Cada gravação
# renova a hora (``renovar_trinco``), por isso só caduca a quem deixou de trabalhar.
TRINCO_VALIDADE_HORAS = 2
TRINCO_VALIDADE = timedelta(hours=TRINCO_VALIDADE_HORAS)


# ---------------------------------------------------------------------------
# Linhas a partir do iMos
# ---------------------------------------------------------------------------

def _num(texto: str) -> str:
    """Números como texto curto: «600.0» → «600», «18.5» fica."""
    try:
        valor = float(str(texto).replace(",", "."))
    except (TypeError, ValueError):
        return str(texto or "")
    return f"{valor:.0f}" if valor == int(valor) else f"{valor:g}"


def assinatura(v: dict) -> str:
    """2.ª chave de uma linha, quando não há NCNO (ex.: linhas agrupadas)."""
    partes = [v.get(c, "") for c in ("Artigo", "Descricao", "Material", "Comp.", "Larg.", "Esp")]
    return "ass:" + "|".join(_num(p) if i >= 3 else p for i, p in enumerate(partes))


def chave_da_linha(ncnos: list[str], v: dict) -> str:
    if ncnos:
        return "ncno:" + ",".join(sorted(ncnos, key=lambda n: (len(n), n)))
    return assinatura(v)


# Material com veio que nas peças abaixo não interessa (Converter_Veio_ListaOrdenada).
_MATERIAL_VEIO_ESPECIAL = "AGL_MLM_CARVALHO_SERRADO_M6054/NTL_19MM"


def veio_sn(veio: str, descricao: str = "", material: str = "") -> str:
    """Veio do iMos (1/0) em S/N, com as exceções da macro do Excel
    (Converter_Veio_ListaOrdenada): Traseira, Enchimento e Rodape Interior nunca têm
    veio; Gaveteiro Vista e Rodape Frente não têm no carvalho serrado M6054."""
    texto = str(veio or "").strip().upper()
    if texto in ("S", "N"):
        valor = texto
    else:
        try:
            valor = "S" if int(float(texto.replace(",", "."))) == 1 else "N"
        except ValueError:
            valor = "N"
    desc = str(descricao or "").casefold()
    if any(p in desc for p in ("traseira", "enchimento", "rodape interior")):
        return "N"
    if ("gaveteiro vista" in desc or "rodape frente" in desc) and \
            str(material or "").casefold() == _MATERIAL_VEIO_ESPECIAL.casefold():
        return "N"
    return valor


def linhas_do_imos(linhas_corte) -> list[dict]:
    """As linhas da lista da base do iMos (``LinhaCorte``) no formato da lista integrada."""
    resultado = []
    for linha in linhas_corte:
        v = {c: "" for c in COLUNAS if c not in CALCULADAS}
        for coluna in COLUNAS_IMOS:
            if coluna == "NCNO":
                continue
            v[coluna] = linha.valor(coluna)
        for coluna in COLUNAS_NUMERO:
            v[coluna] = _num(v[coluna]) if v[coluna] != "" else ""
        v["Veio"] = veio_sn(v["Veio"], v["Descricao"], v["Material"])
        ncnos = list(getattr(linha, "ncnos", []) or [])
        v["NCNO"] = ", ".join(ncnos)
        resultado.append({"chave": chave_da_linha(ncnos, v), "v": v})
    return resultado


# ---------------------------------------------------------------------------
# Artigos com «Quantity in BOM» = 0 (o Paulo, 19-12-2026; era a pergunta da macro do Excel)
# ---------------------------------------------------------------------------
# No iMos iX o desenhador põe a quantidade de cada artigo no campo BOM. Com 0, as peças desse
# artigo vêm com Qt 0 e as ferragens com qt 0 (estas já não entram: ``agrupar_ferragens``).
# Ao ler o iMos pergunta-se se as peças com Qt 0 entram; a resposta fica em
# ``lista["bom_zero"]`` = {"artigos": [...], "importar": bool} e só se volta a perguntar
# quando a lista de artigos com BOM 0 mudar.


def qt_zero(linha: dict) -> bool:
    """Peça do iMos com Qt 0 (artigo com «Quantity in BOM» = 0)."""
    return _f(linha["v"].get("Qt.")) <= 0


def artigos_qt_zero(linhas_imos: list[dict]) -> dict[str, int]:
    """Artigo → quantas peças vêm do iMos com Qt 0, pela ordem em que aparecem."""
    artigos: dict[str, int] = {}
    for linha in linhas_imos:
        if qt_zero(linha):
            artigo = str(linha["v"].get("Artigo", "") or "").strip() or "(sem artigo)"
            artigos[artigo] = artigos.get(artigo, 0) + 1
    return artigos


def sem_qt_zero(linhas_imos: list[dict]) -> list[dict]:
    """As peças do iMos sem as de Qt 0."""
    return [linha for linha in linhas_imos if not qt_zero(linha)]


def ferragens_bom_zero(purch: list[dict], spp: list[dict], fator_de: dict[str, float]) -> int:
    """Quantas linhas de ferragens/perfis do iMos ficam de fora por o artigo ter BOM 0."""
    return sum(1 for linha in list(purch) + list(spp)
               if fator_de.get(str(linha.get("ID") or ""), 1.0) == 0)


def decisao_bom_zero_guardada(lista: dict | None, artigos: list[str]) -> bool | None:
    """A resposta já dada para estes artigos (True = importar), ou None se for preciso
    perguntar (nunca se perguntou, ou há artigos novos com BOM 0)."""
    guardada = (lista or {}).get("bom_zero") or {}
    if sorted(guardada.get("artigos") or []) == sorted(artigos) and "importar" in guardada:
        return bool(guardada["importar"])
    return None


def nova_lista(
    obra: str, linhas_imos: list[dict], gravacao_imos: str = "",
    ordem: list[str] | tuple[str, ...] | None = None, cabecalho: dict | None = None,
) -> dict:
    """A lista de trabalho na 1.ª importação: ordenada pela lista de descrições (como a
    LISTA_ORDENADA do Excel) e com os IDs 1, 2, 3… por essa ordem."""
    if ordem is not None:
        linhas_imos = ordenar_linhas(linhas_imos, ordem)
    linhas = []
    for numero, linha in enumerate(linhas_imos, start=1):
        v = dict(linha["v"])
        v["ID"] = str(numero)
        linhas.append({
            "id": numero, "chave": linha["chave"], "v": v,
            "base": {c: v.get(c, "") for c in COLUNAS_IMOS},
            "estado": "", "apagada": False, "do_imos": [],
        })
    return {
        "versao": VERSAO_FICHEIRO, "obra": obra, "gravacao_imos": gravacao_imos,
        "importada_em": _agora(), "linhas": linhas, "orlas_aceites": [],
        "colagens": {}, "avisos_cam": [], "cores": {}, "cabecalho": dict(cabecalho or {}),
        "historico": [
            {"quando": _agora(), "quem": utilizador_atual(),
             "o_que": f"Lista criada (1.ª importação do iMos: {len(linhas)} linhas)"}
        ],
    }


def migrar(lista: dict) -> dict:
    """Põe uma lista gravada por uma versão anterior no formato atual (na própria lista).

    Versão 1 → 2: Veio de 1/0 para S/N, no valor e na base (senão a próxima leitura do
    iMos parecia ter mudado o veio em todas as linhas).
    """
    if int(lista.get("versao", 1)) < 2:
        for linha in lista.get("linhas", []):
            v, base = linha.get("v", {}), linha.get("base", {})
            desc, mat = v.get("Descricao", ""), v.get("Material", "")
            if "Veio" in base:
                antes = base["Veio"]
                base["Veio"] = veio_sn(antes, base.get("Descricao", desc), base.get("Material", mat))
                if v.get("Veio", "") == antes:
                    v["Veio"] = base["Veio"]
                else:
                    v["Veio"] = veio_sn(v.get("Veio", ""), desc, mat)
            elif "Veio" in v:
                v["Veio"] = veio_sn(v["Veio"], desc, mat)
        lista["versao"] = 2
    if int(lista.get("versao", 1)) < 3:
        # Versão 2 → 3 (o Paulo, 01-12-2026): as linhas apagadas deixam de ficar escondidas
        # (riscadas) na lista; passam para o registo das eliminadas.
        apagadas = [l["id"] for l in lista.get("linhas", []) if l.get("apagada")]
        if apagadas:
            eliminar_linhas(lista, apagadas, motivo="apagada numa versão anterior",
                            registar=False)
        lista["versao"] = 3
    lista.setdefault("cores", {})
    lista.setdefault("cabecalho", {})
    return lista


# ---------------------------------------------------------------------------
# Colunas calculadas (as fórmulas da LISTAGEM_CUT_RITE)
# ---------------------------------------------------------------------------

def esp_material(material: str) -> str:
    """Espessura no nome do material (EspMaterialMM): «…_19MM» → 19."""
    achados = re.findall(r"(\d+(?:[.,]\d+)?)\s*MM", str(material or "").upper())
    return _num(achados[-1]) if achados else ""


def esp_final(esp: str) -> str:
    """Espessura inteira (EspInteiro): 19.2 → 19, 10.4 → 10."""
    try:
        return str(int(float(str(esp).replace(",", "."))))
    except (TypeError, ValueError):
        return ""


def processo_cutrite(num_enc_phc: str, versao_obra: str, versao_plano: str, ano: str) -> str:
    """O «Processo» do Cut-Rite: 1885_01_01_26 (Enc PHC, versão da obra, plano, ano)."""
    partes = [str(num_enc_phc or "").strip(), str(versao_obra or "").strip().zfill(2),
              str(versao_plano or "").strip().zfill(2), str(ano or "").strip()[-2:]]
    return "_".join(p for p in partes if p)


def valor(lista: dict, linha: dict, coluna: str) -> str:
    """O valor de uma célula, com as colunas calculadas resolvidas."""
    v = linha.get("v", {})
    if coluna not in CALCULADAS:
        return str(v.get(coluna, "") or "")
    cab = lista.get("cabecalho", {}) or {}
    if coluna == "Cliente":
        return str(cab.get("cliente", ""))
    if coluna == "Ref_Cliente":
        return str(cab.get("ref_cliente", ""))
    if coluna == "Processo":
        return str(cab.get("processo", ""))
    if coluna == "Grafico Orlas":
        return GRAFICO_ORLAS
    if coluna == "Esp.Mat":
        return esp_material(v.get("Material", ""))
    if coluna == "Esp.Final":
        return esp_final(v.get("Esp", ""))
    return ""


# ---------------------------------------------------------------------------
# Ordem das peças (lista de descrições, como a folha DEFENICOES)
# ---------------------------------------------------------------------------

def _norma_descricao(texto: str) -> str:
    """«Painel_Canto», «Painel canto» e «Painel Canto» contam como a mesma descrição
    (no Excel eram precisas as três variantes na lista)."""
    from app.domain.cores_materiais import sem_acentos  # noqa: PLC0415

    return re.sub(r"[\s_]+", " ", sem_acentos(texto)).strip()


def chave_de_ordem(v: dict, posicoes: dict[str, int], maior_medida: bool = True) -> tuple:
    """1.º a descrição (pela ordem da lista; as que não estão na lista vão para o fim, por
    ordem alfabética), 2.º o material, 3.º o maior Comp primeiro (o Paulo, 29-11)."""
    descricao = _norma_descricao(v.get("Descricao", ""))
    posicao = posicoes.get(descricao, len(posicoes))
    fora = descricao if posicao == len(posicoes) else ""
    material = str(v.get("Material", "") or "").casefold()
    comp = -_f(v.get("Comp.")) if maior_medida else 0.0
    return (posicao, fora, material, comp)


def posicoes_da_ordem(ordem) -> dict[str, int]:
    posicoes: dict[str, int] = {}
    for texto in ordem or ():
        posicoes.setdefault(_norma_descricao(texto), len(posicoes))
    return posicoes


def ordenar_linhas(linhas: list[dict], ordem, maior_medida: bool = True) -> list[dict]:
    """Ordena como a macro do Excel: primeiro as descrições da lista, pela ordem dela (e,
    dentro de cada uma, a maior medida primeiro: OrdenarPorDescricao_DimMaiorDecrescente);
    depois as que não estão na lista, pela ordem em que vieram."""
    posicoes = posicoes_da_ordem(ordem)
    return sorted(linhas, key=lambda l: chave_de_ordem(l["v"], posicoes, maior_medida))


def ordenar_lista(lista: dict, ordem, *, renumerar: bool = True) -> bool:
    """Reordena as linhas da lista e (``renumerar``) põe os IDs 1, 2, 3… pela nova ordem;
    os códigos Colar, as colagens, as cores e as fórmulas seguem as suas peças
    (:func:`renumerar_ids`). Depois de a lista ir para o Cut-Rite a ordem não muda.
    Devolve True se algum ID mudou."""
    if ids_bloqueados(lista):
        return False
    lista["linhas"] = ordenar_linhas(lista["linhas"], ordem)
    if not renumerar:
        return False
    return bool(renumerar_ids(lista))


def arrumar_novas(lista: dict, ordem) -> None:
    """Põe as linhas novas (da última leitura do iMos) no sítio pela ordem das peças,
    sem mexer na ordem das outras."""
    posicoes = posicoes_da_ordem(ordem)
    novas = [l for l in lista["linhas"] if l.get("estado") == ESTADO_NOVA]
    if not novas:
        return
    resto = [l for l in lista["linhas"] if l.get("estado") != ESTADO_NOVA]
    for nova in novas:
        chave = chave_de_ordem(nova["v"], posicoes)
        indice = len(resto)
        for i, linha in enumerate(resto):
            if chave_de_ordem(linha["v"], posicoes) > chave:
                indice = i
                break
        resto.insert(indice, nova)
    lista["linhas"] = resto


# ---------------------------------------------------------------------------
# Preferências de cada utilizador (tabela user_prefs: os utilizadores normais não
# podem escrever nas system_settings)
# ---------------------------------------------------------------------------

CHAVE_PREFERENCIAS = "lista_material_integrada"
PREFERENCIAS_PADRAO: dict = {
    "ordem_pecas": None,            # None = a do Martelo (system_settings) ou a do Excel
    "colunas_ocultas": list(OCULTAS_PADRAO),
    "margem_orlas": 8,              # % somada aos ML de orla (o ResumoOrlas do Excel usa 8 %)
    "desperdicio_placas": 20,       # % somada aos m² das placas
    "regras_desligadas": [],        # códigos de regras do revisor que não avisam
    "exportar": ["pdf_artigo", "pdf_colagens", "excel"],
    # Larguras das colunas de cada tabela, arrastadas pelo utilizador: {tabela: {coluna: px}}.
    "larguras": {},
    # O desenho da peça ao lado da tabela das Peças: à vista ou não, e a largura (px).
    "desenho_visivel": True,
    "desenho_largura": 520,
    # Por artigo: esconder as peças do gaveteiro (como o OcultaLinhasPecas_Gaveteiro do Excel).
    "ocultar_gaveteiro": False,
    # As descrições que o «Ocultar» esconde no Por artigo (o Paulo, 30-11: lista editável,
    # para simplificar a folha A3 que vai para os operadores).
    "descricoes_gaveteiro": [
        "Gaveteiro Lateral Gaveta", "Gaveteiro Fundo Gaveta", "Gaveteiro Traseira Gaveta",
        "Gaveteiro Lateral Gaveta_Vidro", "Gaveteiro Fundo Gaveta Veludo", "Lateral Gaveta",
        "Fundo Gaveta", "Traseira Gaveta", "Costa_Gaveta",
    ],
    # Colunas escondidas nas outras tabelas (botão direito no título): {tabela: [colunas]}.
    "colunas_ocultas_tabelas": {},
    # Ref PHC escolhida para cada orla + largura de fita (memória para as próximas listas).
    "refs_orla_escolhidas": {},
    # As listas de ferragens de cada um (ex.: «Enviar sempre»: réguas extra, tampas…).
    "listas_ferragens": {},
    # As colunas da janela «As minhas listas» (ordem e escondidas).
    "listas_ferragens_colunas": {},
    # A ordem das colunas que o utilizador arrastou: {tabela: [títulos pela ordem à vista]}.
    "ordem_colunas_tabelas": {},
    # As opções da coluna Tipo_Lacagem (vazio = as do Martelo, TIPOS_LACAGEM).
    "tipos_lacagem": [],
    # Corretor de rasgos de gaveta (era o frmCorrigirRasgo do Excel): Rasgo = Esp do fundo + folga.
    "rasgos_ligado": True,          # ver os rasgos a corrigir depois de «Atualizar do iMos»
    "rasgos_folga": 1,
    "rasgos_fundos": ["Gaveteiro Fundo Gaveta", "Fundo Gaveta"],
    "rasgos_gaveta": ["Gaveteiro Lateral Gaveta", "Lateral Gaveta", "Gaveteiro Fundo Gaveta",
                      "Fundo Gaveta"],
    # Agrupar duplicados do gaveteiro (era o frmAgruparGaveteiro): as descrições que se podem
    # agrupar e o que fazer depois de «Atualizar do iMos»: perguntar / nunca.
    "agrupar_descricoes": ["Gaveteiro Vista", "Gaveteiro Lateral Gaveta"],
    "agrupar_quando": "perguntar",
}


def _limpar_ordem(ordem) -> list[str]:
    limpa: list[str] = []
    for texto in ordem or ():
        texto = str(texto or "").strip()
        if texto and texto not in limpa:
            limpa.append(texto)
    return limpa


def _id_utilizador():
    try:
        from app.core.session import app_session  # noqa: PLC0415

        return getattr(app_session.current_user, "id", None)
    except Exception:  # pragma: no cover - fora da app
        return None


def ler_preferencias(session, user_id=None) -> dict:
    """As preferências de quem está a trabalhar, por cima das de origem."""
    from app.services.system_setting_service import SystemSettingService  # noqa: PLC0415
    from app.services.user_pref_service import UserPrefService  # noqa: PLC0415

    prefs = json.loads(json.dumps(PREFERENCIAS_PADRAO))
    user_id = user_id if user_id is not None else _id_utilizador()
    if user_id is not None:
        try:
            guardadas = json.loads(UserPrefService(session).obter_valor(
                user_id, CHAVE_PREFERENCIAS, "") or "{}")
        except ValueError:
            guardadas = {}
        if isinstance(guardadas, dict):
            prefs.update({k: v for k, v in guardadas.items() if k in prefs})
    if not prefs.get("ordem_pecas"):
        texto = SystemSettingService(session).obter_valor(CHAVE_ORDEM, "") or ""
        try:
            comum = json.loads(texto) if texto else None
        except ValueError:
            comum = None
        prefs["ordem_pecas"] = _limpar_ordem(comum) if isinstance(comum, list) and comum \
            else list(ORDEM_PADRAO)
    return prefs


def gravar_preferencias(session, prefs: dict, user_id=None) -> None:
    from app.services.user_pref_service import UserPrefService  # noqa: PLC0415

    user_id = user_id if user_id is not None else _id_utilizador()
    if user_id is None:
        raise ValueError("Sem utilizador com sessão iniciada.")
    limpas = {k: prefs.get(k, v) for k, v in PREFERENCIAS_PADRAO.items()}
    limpas["ordem_pecas"] = _limpar_ordem(limpas.get("ordem_pecas")) or None
    UserPrefService(session).guardar_valor(
        user_id, CHAVE_PREFERENCIAS, json.dumps(limpas, ensure_ascii=False)
    )


def ler_ordem(session) -> list[str]:
    """A lista da ordem das peças de quem está a trabalhar."""
    return list(ler_preferencias(session)["ordem_pecas"])


def gravar_ordem(session, ordem: list[str]) -> None:
    """Grava a lista da ordem das peças nas preferências de quem está a trabalhar."""
    prefs = ler_preferencias(session)
    prefs["ordem_pecas"] = _limpar_ordem(ordem)
    gravar_preferencias(session, prefs)


def _agora() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def utilizador_atual() -> str:
    try:
        from app.core.session import app_session  # noqa: PLC0415 (sem Qt nos testes)

        user = app_session.current_user
        nome = getattr(user, "nome", None) or getattr(user, "username", None)
        if nome:
            return str(nome)
    except Exception:  # pragma: no cover - fora da app
        pass
    try:
        return getpass.getuser()
    except Exception:  # pragma: no cover
        return "?"


def linhas_editadas(linha: dict) -> list[str]:
    """As colunas do iMos que o utilizador mudou nesta linha."""
    base = linha.get("base", {})
    return [c for c in COLUNAS_IMOS if c in base and linha["v"].get(c, "") != base.get(c, "")]


# ---------------------------------------------------------------------------
# Fusão a 3 (reimportar sem perder o trabalho)
# ---------------------------------------------------------------------------

@dataclass
class Conflito:
    id_linha: int
    coluna: str          # "" = a linha saiu do iMos mas tinha edições
    meu: str
    imos: str
    descricao: str = ""


@dataclass
class ResultadoFusao:
    lista: dict
    atualizadas: list[tuple[int, str, str, str]] = field(default_factory=list)  # id, col, antes, novo
    mantidas: int = 0          # células editadas que ficaram (o iMos não mexeu nelas)
    novas: list[int] = field(default_factory=list)
    saidas: list[int] = field(default_factory=list)
    conflitos: list[Conflito] = field(default_factory=list)
    ignoradas: int = 0         # linhas do iMos que alguém eliminou da lista (não voltam)

    @property
    def sem_mudancas(self) -> bool:
        return not (self.atualizadas or self.novas or self.saidas or self.conflitos)


def _ncnos(chave: str) -> set[str]:
    return set(chave[5:].split(",")) if chave.startswith("ncno:") else set()


def fundir(lista: dict, linhas_imos: list[dict], gravacao_imos: str = "") -> ResultadoFusao:
    """Junta a lista de trabalho com uma leitura nova do iMos (a lista não é alterada).

    Ligação de cada linha nova a uma da lista: 1) a mesma chave; 2) algum NCNO em comum
    (o iMos juntou ou separou peças); 3) a mesma assinatura. Os conflitos ficam com o
    valor do utilizador até serem escolhidos (:func:`aplicar_escolhas`).
    """
    nova = json.loads(json.dumps(lista))
    resultado = ResultadoFusao(lista=nova)
    existentes = [l for l in nova["linhas"] if l.get("estado") != ESTADO_MANUAL]
    por_chave = {l["chave"]: l for l in existentes}
    por_ass = {}
    for l in existentes:
        por_ass.setdefault(assinatura(l["base"]), l)
    ligadas: set[int] = set()
    for l in nova["linhas"]:
        if l.get("estado") == ESTADO_NOVA:
            l["estado"] = ""
        l["do_imos"] = []

    def procurar(linha_imos: dict) -> dict | None:
        alvo = por_chave.get(linha_imos["chave"])
        if alvo is not None and alvo["id"] not in ligadas:
            return alvo
        meus = _ncnos(linha_imos["chave"])
        if meus:
            for l in existentes:
                if l["id"] not in ligadas and meus & _ncnos(l["chave"]):
                    return l
        alvo = por_ass.get(assinatura(linha_imos["v"]))
        if alvo is not None and alvo["id"] not in ligadas:
            return alvo
        return None

    proximo = proximo_id(nova)
    for linha_imos in linhas_imos:
        alvo = procurar(linha_imos)
        if alvo is None and foi_eliminada(nova, linha_imos):
            resultado.ignoradas += 1
            continue
        novo_v = linha_imos["v"]
        if alvo is None:
            v = dict(novo_v)
            v["ID"] = str(proximo)
            nova["linhas"].append({
                "id": proximo, "chave": linha_imos["chave"], "v": v,
                "base": {c: v.get(c, "") for c in COLUNAS_IMOS},
                "estado": ESTADO_NOVA, "apagada": False, "do_imos": [],
            })
            resultado.novas.append(proximo)
            proximo += 1
            continue
        ligadas.add(alvo["id"])
        if alvo.get("estado") == ESTADO_SAIU:
            alvo["estado"] = ""  # voltou ao iMos
        for coluna in COLUNAS_IMOS:
            antes = alvo["base"].get(coluna, "")
            meu = alvo["v"].get(coluna, "")
            novo = novo_v.get(coluna, "")
            if novo == antes:
                if meu != antes:
                    resultado.mantidas += 1
                continue
            if meu == antes:
                alvo["v"][coluna] = novo
                alvo["do_imos"].append(coluna)
                resultado.atualizadas.append((alvo["id"], coluna, antes, novo))
            elif meu != novo:
                resultado.conflitos.append(Conflito(
                    alvo["id"], coluna, meu, novo, alvo["v"].get("Descricao", "")
                ))
            alvo["base"][coluna] = novo
        alvo["chave"] = linha_imos["chave"]
    for linha in existentes:
        if linha["id"] in ligadas or linha.get("apagada") or linha.get("estado") == ESTADO_SAIU:
            continue
        linha["estado"] = ESTADO_SAIU
        resultado.saidas.append(linha["id"])
        if linhas_editadas(linha):
            resultado.conflitos.append(Conflito(
                linha["id"], "", "manter (tinha edições)", "saiu do iMos",
                linha["v"].get("Descricao", ""),
            ))
    if gravacao_imos:
        nova["gravacao_imos"] = gravacao_imos
    nova["importada_em"] = _agora()
    return resultado


def aplicar_escolhas(resultado: ResultadoFusao, escolhas: dict[tuple[int, str], str]) -> dict:
    """Aplica a escolha de cada conflito: ``"meu"`` (defeito) ou ``"imos"``.

    Uma linha que saiu do iMos e tinha edições: «imos» elimina-a da lista.
    """
    lista = resultado.lista
    por_id = {l["id"]: l for l in lista["linhas"]}
    for conflito in resultado.conflitos:
        escolha = escolhas.get((conflito.id_linha, conflito.coluna), "meu")
        linha = por_id.get(conflito.id_linha)
        if linha is None or escolha != "imos":
            continue
        if conflito.coluna:
            linha["v"][conflito.coluna] = conflito.imos
            linha["do_imos"].append(conflito.coluna)
        else:
            eliminar_linhas(lista, [linha["id"]], motivo="saiu do iMos")
    partes = [
        f"{len(resultado.atualizadas)} célula(s) atualizada(s) do iMos",
        f"{len(resultado.novas)} linha(s) nova(s)",
        f"{len(resultado.saidas)} saída(s)",
        f"{len(resultado.conflitos)} conflito(s)",
    ]
    lista.setdefault("historico", []).append(
        {"quando": _agora(), "quem": utilizador_atual(),
         "o_que": "Atualizada do iMos: " + ", ".join(partes)}
    )
    return lista


# ---------------------------------------------------------------------------
# Fórmulas simples nas células de números (20+20, (400-20)/3)
# ---------------------------------------------------------------------------

_OPERADORES = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def avaliar(texto: str) -> str:
    """Resolve uma conta simples; o que não for conta fica como foi escrito."""
    bruto = str(texto or "").strip().lstrip("=").replace(",", ".")
    if not bruto or not re.fullmatch(r"[\d\s.+\-*/()]+", bruto):
        return str(texto or "").strip()

    def calc(no):
        if isinstance(no, ast.Expression):
            return calc(no.body)
        if isinstance(no, ast.Constant) and isinstance(no.value, (int, float)):
            return float(no.value)
        if isinstance(no, ast.BinOp) and type(no.op) in _OPERADORES:
            return _OPERADORES[type(no.op)](calc(no.left), calc(no.right))
        if isinstance(no, ast.UnaryOp) and type(no.op) in _OPERADORES:
            return _OPERADORES[type(no.op)](calc(no.operand))
        raise ValueError(texto)

    try:
        valor = calc(ast.parse(bruto, mode="eval"))
    except (SyntaxError, ValueError, ZeroDivisionError):
        return str(texto or "").strip()
    valor = round(valor, 1)
    return f"{valor:.0f}" if valor == int(valor) else f"{valor:g}"


def ler_numero(texto) -> float | None:
    """Um número escrito numa célula, SEM arredondar: «12,5», «8,62 €», «1.234,50 €», «20+20»,
    «(400-20)/3». None se não for número. Para os preços (o ``avaliar`` arredonda a 1 casa e
    não aceita o «€»: «9,5 €» numa ferragem ficava a 0 — visto a 01-12-2026)."""
    bruto = str(texto or "").replace("€", "").replace(" ", "").replace(" ", "").strip().lstrip("=")
    if "," in bruto and "." in bruto:
        bruto = bruto.replace(".", "")
    bruto = bruto.replace(",", ".")
    if not bruto or not re.fullmatch(r"[\d.+\-*/()]+", bruto):
        return None

    def calc(no):
        if isinstance(no, ast.Expression):
            return calc(no.body)
        if isinstance(no, ast.Constant) and isinstance(no.value, (int, float)):
            return float(no.value)
        if isinstance(no, ast.BinOp) and type(no.op) in _OPERADORES:
            return _OPERADORES[type(no.op)](calc(no.left), calc(no.right))
        if isinstance(no, ast.UnaryOp) and type(no.op) in _OPERADORES:
            return _OPERADORES[type(no.op)](calc(no.operand))
        raise ValueError(texto)

    try:
        return calc(ast.parse(bruto, mode="eval"))
    except (SyntaxError, ValueError, ZeroDivisionError):
        return None


def texto_euros(valor, casas: int | None = None) -> str:
    """«8,62 €» / «0,143 €» (abaixo de 1 € com 3 casas); "" sem valor."""
    numero = _f(valor)
    if not numero:
        return ""
    casas = casas if casas is not None else (3 if abs(numero) < 1 else 2)
    texto = f"{numero:,.{casas}f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return f"{texto} €"


def e_formula(texto) -> bool:
    """«20+20», «=(1000-20)/2», «2*2» são contas; «600», «-5» ou «18,5» não."""
    bruto = str(texto or "").strip().lstrip("=").replace(",", ".")
    return bool(bruto) and bool(re.fullmatch(r"[\d\s.+\-*/()]+", bruto)) \
        and bool(re.search(r"[\d)]\s*[+\-*/]|[()]", bruto))


def chave_celula(ident, coluna: str) -> str:
    return f"{ident}|{coluna}"


def formula_de(lista: dict, ident, coluna: str) -> dict | None:
    """A conta escrita numa célula ({"f": "20+20", "nota": ""}), ou None.

    Só para se ver no ecrã (o «f» no canto da célula): na lista, nas exportações e no
    Cut-Rite fica sempre o valor final."""
    return (lista.get("formulas") or {}).get(chave_celula(ident, coluna))


def definir_formula(lista: dict, ident, coluna: str, texto, nota: str = "") -> None:
    """Guarda a conta (se o texto for uma conta) ou esquece-a (se for um valor)."""
    formulas = lista.setdefault("formulas", {})
    chave = chave_celula(ident, coluna)
    if e_formula(texto):
        formulas[chave] = {"f": str(texto).strip().lstrip("=").strip(), "nota": nota}
    else:
        formulas.pop(chave, None)


def limpar_formulas(lista: dict) -> None:
    """Esquece as contas cujo resultado já não é o valor da célula (ex.: o iMos mudou)."""
    formulas = lista.get("formulas") or {}
    por_id = {l["id"]: l for l in lista.get("linhas", [])}
    for chave in list(formulas):
        ident, _, coluna = chave.partition("|")
        try:
            linha = por_id.get(int(ident))
        except ValueError:
            linha = None
        if linha is None or avaliar(formulas[chave]["f"]) != str(linha["v"].get(coluna, "")):
            formulas.pop(chave, None)


# ---------------------------------------------------------------------------
# IDs 1, 2, 3… pela ordem da lista; depois do Cut-Rite a ordem fica presa
# ---------------------------------------------------------------------------

# O Cut-Rite dá erro com artigos mais compridos (o Paulo, 30-11-2026).
MAX_ARTIGO_CUTRITE = 30


def ids_bloqueados(lista: dict) -> dict | None:
    """Quando e por quem a lista foi enviada para o Cut-Rite (None = ainda não foi).

    Depois disso cada ID está preso à sua peça (etiqueta, peças a repetir): linhas novas
    vão para o fim com o ID seguinte e as apagadas não renumeram as outras."""
    return lista.get("cutrite_enviado") or None


def bloquear_ids(lista: dict) -> None:
    lista["cutrite_enviado"] = {
        "quando": _agora(), "quem": utilizador_atual(),
        "linhas": len(linhas_ativas(lista)),
        "ultimo_id": max((l["id"] for l in lista.get("linhas", [])), default=0),
    }
    lista.setdefault("historico", []).append({
        "quando": _agora(), "quem": utilizador_atual(),
        "o_que": "Enviada para o Cut-Rite: a ordem dos IDs ficou presa",
    })


def desbloquear_ids(lista: dict, motivo: str = "") -> None:
    if lista.pop("cutrite_enviado", None) is not None:
        lista.setdefault("historico", []).append({
            "quando": _agora(), "quem": utilizador_atual(),
            "o_que": "Ordem dos IDs desbloqueada" + (f" ({motivo})" if motivo else ""),
        })


def _mapa_colar(texto: str, mapa: dict[int, int]) -> str:
    """O código Colar com os IDs trocados pelos novos (o que não se lê fica igual)."""
    texto = str(texto or "").strip()
    if not texto:
        return texto
    try:
        codigo = codigo_colar.ler(texto)
    except ValueError:
        return texto
    if all(mapa.get(i, i) == i for i, _q in codigo.pecas):
        return texto
    return codigo_colar.montar(codigo_colar.CodigoColar(
        tuple((mapa.get(i, i), q) for i, q in codigo.pecas), codigo.orlas,
        codigo.cnc_inicio, codigo.cnc_fim))


def renumerar_ids(lista: dict) -> dict[int, int]:
    """IDs 1, 2, 3… pela ordem das linhas ativas (as apagadas/saídas ficam depois). Os
    códigos Colar, as colagens guardadas, as cores e as fórmulas passam para os IDs novos.
    Devolve {id antigo: id novo} dos que mudaram. Não faz nada depois do Cut-Rite."""
    if ids_bloqueados(lista):
        return {}
    linhas = lista.get("linhas", [])
    ativas = [l for l in linhas if not l.get("apagada") and l.get("estado") != ESTADO_SAIU]
    vistas = {id(l) for l in ativas}
    ordem = ativas + [l for l in linhas if id(l) not in vistas]
    mapa = {l["id"]: n for n, l in enumerate(ordem, start=1)}
    mudou = {a: b for a, b in mapa.items() if a != b}
    if not mudou:
        return {}
    for linha in linhas:
        linha["id"] = mapa[linha["id"]]
        linha["v"]["ID"] = str(linha["id"])
        if str(linha["v"].get("Colar", "") or "").strip():
            linha["v"]["Colar"] = _mapa_colar(linha["v"]["Colar"], mapa)
    colagens = {}
    for codigo, dados in (lista.get("colagens") or {}).items():
        base = dados.get("base")
        colagens[_mapa_colar(codigo, mapa)] = {
            "base": mapa.get(base, base),
            "pos": {str(mapa.get(int(i), int(i))): p for i, p in (dados.get("pos") or {}).items()
                    if str(i).isdigit()},
        }
    lista["colagens"] = colagens
    for nome in ("cores", "formulas"):
        novas = {}
        for chave, valor in (lista.get(nome) or {}).items():
            ident, _, coluna = chave.partition("|")
            if ident.isdigit():
                chave = chave_celula(mapa.get(int(ident), int(ident)), coluna)
            novas[chave] = valor
        lista[nome] = novas
    return mudou


def linha_fora_de_ordem(lista: dict, ident: int, ordem) -> bool:
    """A linha tem uma descrição da lista da ordem das peças e não está no sítio dela
    (comparada com a de cima e a de baixo)."""
    posicoes = posicoes_da_ordem(ordem)
    ativas = linhas_ativas(lista)
    indice = next((i for i, l in enumerate(ativas) if l["id"] == ident), None)
    if indice is None:
        return False
    v = ativas[indice]["v"]
    if _norma_descricao(v.get("Descricao", "")) not in posicoes:
        return False
    chave = chave_de_ordem(v, posicoes)
    if indice > 0 and chave_de_ordem(ativas[indice - 1]["v"], posicoes) > chave:
        return True
    return indice + 1 < len(ativas) and chave_de_ordem(ativas[indice + 1]["v"], posicoes) < chave


def nova_linha(lista: dict, *, depois_de: int | None = None, antes_de: int | None = None,
               copia_de: dict | None = None) -> dict:
    """Linha acrescentada à mão. Com a lista enviada ao Cut-Rite vai sempre para o fim."""
    novo_id = proximo_id(lista)
    v = dict(copia_de["v"]) if copia_de else {c: "" for c in COLUNAS if c not in CALCULADAS}
    v["ID"], v["NCNO"] = str(novo_id), ""
    if copia_de:
        v["Colar"] = ""
    linha = {"id": novo_id, "chave": f"manual:{novo_id}", "v": v, "base": {},
             "estado": ESTADO_MANUAL, "apagada": False, "do_imos": []}
    indice = len(lista["linhas"])
    if not ids_bloqueados(lista):
        alvo = depois_de if depois_de is not None else antes_de
        for i, l in enumerate(lista["linhas"]):
            if l["id"] == alvo:
                indice = i + (1 if depois_de is not None else 0)
                break
    lista["linhas"].insert(indice, linha)
    return linha


def proximo_id(lista: dict) -> int:
    """O ID de uma linha nova. Depois do Cut-Rite nunca repete um ID que já foi para lá
    (mesmo que essa linha tenha sido eliminada entretanto)."""
    ids = [l["id"] for l in lista.get("linhas", [])]
    bloqueio = ids_bloqueados(lista)
    if bloqueio:
        ids.append(int(bloqueio.get("ultimo_id", 0) or 0))
    return max(ids, default=0) + 1


def eliminar_linhas(lista: dict, ids, *, motivo: str = "", registar: bool = True) -> int:
    """Tira as linhas da lista de vez (o Paulo, 01-12-2026: nada de linhas riscadas e
    escondidas; os IDs ficam seguidos). Ctrl+Z desfaz enquanto a janela está aberta.

    As linhas que vieram do iMos ficam no registo ``eliminadas`` (chave e NCNO), para não
    voltarem a entrar na próxima «Atualizar do iMos». As que saíram do iMos e as feitas à
    mão não precisam desse registo. ``registar``: escreve a linha no Histórico.
    Devolve quantas saíram. Não renumera (quem chama decide, por causa do Cut-Rite)."""
    alvo = {int(i) for i in ids}
    fora = [l for l in lista.get("linhas", []) if l["id"] in alvo]
    if not fora:
        return 0
    lista["linhas"] = [l for l in lista["linhas"] if l["id"] not in alvo]
    registo = lista.setdefault("eliminadas", [])
    for linha in fora:
        if linha.get("estado") in (ESTADO_MANUAL, ESTADO_SAIU):
            continue
        registo.append({
            "chave": linha.get("chave", ""), "id": linha["id"],
            "assinatura": assinatura(linha.get("base") or linha["v"]),
            "descricao": linha["v"].get("Descricao", ""), "motivo": motivo,
            "quando": _agora(), "quem": utilizador_atual(),
        })
    for nome in ("cores", "formulas"):
        dados = lista.get(nome) or {}
        for chave in list(dados):
            ident = chave.partition("|")[0]
            if ident.isdigit() and int(ident) in alvo:
                dados.pop(chave)
    if registar:
        lista.setdefault("historico", []).append({
            "quando": _agora(), "quem": utilizador_atual(),
            "o_que": f"{len(fora)} linha(s) eliminada(s)" + (f" ({motivo})" if motivo else ""),
        })
    return len(fora)


def foi_eliminada(lista: dict, linha_imos: dict) -> bool:
    """Esta linha lida do iMos foi eliminada da lista por alguém (não volta a entrar)."""
    registo = lista.get("eliminadas") or []
    if not registo:
        return False
    chave = linha_imos["chave"]
    meus = _ncnos(chave)
    ass = assinatura(linha_imos["v"])
    for e in registo:
        if e.get("chave") == chave or (meus and meus & _ncnos(e.get("chave", ""))):
            return True
        if not meus and e.get("assinatura") == ass:
            return True
    return False


# ---------------------------------------------------------------------------
# Histórico: quem criou e quem alterou (o Paulo, 01-12-2026)
# ---------------------------------------------------------------------------

_PARTES_HISTORICO = {
    "cores": "cores", "formulas": "contas", "colagens": "colagens",
    "orlas_aceites": "orlas", "orlas_encomenda": "orlas", "orlas_manuais": "orlas",
    "ferragens_marcas": "ferragens", "ferragens_extra": "ferragens",
    "ferragens_ordem": "ferragens",
    "cabecalho": "cabeçalho", "fases": "fases", "palete": "etiqueta palete",
    "cutrite_enviado": "Cut-Rite", "lacagem": "lacagens", "quebras_artigo": "por artigo",
    "quebras_linhas": "por artigo", "refs_orla_escolhidas": "orlas",
    "sutados_ignorados": "peças sutadas ignoradas", "imagens_material": "placas", "custo": "custo da obra",
}
# O que o Martelo escreve sozinho ao abrir (leitura do iMos), não é uma alteração de alguém.
_FORA_DO_HISTORICO = {"linhas", "historico", "gravada_em", "gravada_por", "importada_em",
                      "versao", "eliminadas", "avisos_cam", "avisos_sutado", "gravacao_imos", "ferragens_imos"}


def _por_chave(linhas: list[dict]) -> dict[str, dict]:
    vistos: dict[str, int] = {}
    resultado = {}
    for linha in linhas:
        chave = linha.get("chave", "")
        n = vistos.get(chave, 0)
        vistos[chave] = n + 1
        resultado[f"{chave}#{n}"] = linha.get("v", {})
    return resultado


def resumo_alteracoes(antes: dict | None, depois: dict) -> str:
    """Uma frase curta com o que mudou entre duas gravações ("" = nada mudou)."""
    if not antes:
        return ""
    partes = []
    a, d = _por_chave(antes.get("linhas", [])), _por_chave(depois.get("linhas", []))
    celulas = sum(
        1 for k in a.keys() & d.keys()
        for c in set(a[k]) | set(d[k])
        if c != "ID" and str(a[k].get(c, "")) != str(d[k].get(c, ""))
    )
    novas, fora = len(d.keys() - a.keys()), len(a.keys() - d.keys())
    if celulas:
        partes.append(f"{celulas} célula(s) nas Peças")
    if novas:
        partes.append(f"{novas} linha(s) nova(s)")
    if fora:
        partes.append(f"{fora} linha(s) eliminada(s)")
    if not (novas or fora) and [k for k in a if k in d] != [k for k in d if k in a]:
        partes.append("ordem das peças")
    outras: list[str] = []
    for chave in sorted((set(antes) | set(depois)) - _FORA_DO_HISTORICO):
        if json.dumps(antes.get(chave), sort_keys=True, default=str) != \
                json.dumps(depois.get(chave), sort_keys=True, default=str):
            nome = _PARTES_HISTORICO.get(chave, "outros dados")
            if nome not in outras:
                outras.append(nome)
    partes.extend(outras)
    # Trocas de ferragens por equivalentes (o Paulo, 19-12-2026): ficam por extenso.
    ja_trocadas = {e.get("chave") for e in antes.get("ferragens_extra") or []
                   if e.get("trocada_de")}
    for extra in depois.get("ferragens_extra") or []:
        origem = extra.get("trocada_de")
        if origem and extra.get("chave") not in ja_trocadas:
            partes.append(f"ferragem trocada: {origem.get('ref_phc') or 'sem Ref'} "
                          f"«{origem.get('descricao', '')}» → {extra.get('ref_phc') or 'sem Ref'} "
                          f"«{extra.get('descricao', '')}»")
    return ", ".join(partes)


def registar_alteracoes(lista: dict, antes: dict | None) -> str:
    """Ao gravar: escreve no Histórico quem gravou e um resumo do que mudou."""
    texto = resumo_alteracoes(antes, lista)
    if texto:
        lista.setdefault("historico", []).append({
            "quando": _agora(), "quem": utilizador_atual(),
            "o_que": f"Alterações gravadas: {texto}",
        })
    return texto


def autores(lista: dict) -> dict:
    """Quem criou a lista, quem gravou por último e todos os que lhe mexeram."""
    historico = lista.get("historico") or []
    primeiro = historico[0] if historico else {}
    todos: list[str] = []
    for h in historico:
        if h.get("quem") and h["quem"] not in todos:
            todos.append(h["quem"])
    return {
        "criada_por": primeiro.get("quem", ""), "criada_em": primeiro.get("quando", ""),
        "gravada_por": lista.get("gravada_por", ""), "gravada_em": lista.get("gravada_em", ""),
        "todos": todos,
    }


def artigos_longos(lista: dict) -> list[tuple[int, str]]:
    return [(l["id"], str(l["v"].get("Artigo", ""))) for l in linhas_ativas(lista)
            if len(str(l["v"].get("Artigo", "") or "").strip()) > MAX_ARTIGO_CUTRITE]


# ---------------------------------------------------------------------------
# Avisos de CAM (peças com forma)
# ---------------------------------------------------------------------------

def _chave_corte(linha) -> str:
    """A chave que a ``LinhaCorte`` tem na lista integrada."""
    return chave_da_linha(list(getattr(linha, "ncnos", [])), {
        c: _num(linha.valor(c)) if c in COLUNAS_NUMERO else linha.valor(c)
        for c in COLUNAS_IMOS
    })


def avisos_cam(linhas_corte, formas: dict | None = None) -> list[dict]:
    """As linhas com forma (ISPEC ≠ 0) que a CNC não vai recortar, com o que falta.

    Mesmas regras de :func:`lista_corte_imos_base_service.pecas_forma_sem_cam`; aqui
    guarda-se também os NCNO (para a imagem do iMos) e o contorno (para o desenhar).
    """
    from app.services.lista_corte_imos_base_service import (  # noqa: PLC0415
        FORMAS_ISPEC, arestas_a_corrigir,
    )

    formas = formas or {}
    avisos = []
    for linha in linhas_corte:
        try:
            ispec = int(float(linha.valor("ISPEC") or 0))
        except ValueError:
            ispec = 0
        if linha.mae or ispec == 0:
            continue
        if linha.valor("CNC_1"):
            falhas = []
        elif linha.so_dummy:
            falhas = ["sem programa CAM numa CNC (só na máquina Dummy)"]
        else:
            falhas = ["sem programa CAM"]
        falhas += list(linha.falhas_forma)
        if not falhas:
            continue
        percurso = []
        arestas_mal = set()
        for id_peca in getattr(linha, "ids_peca", []):
            forma = formas.get(id_peca)
            if forma is not None and forma.percurso:
                percurso = [list(p) for p in forma.percurso]
                arestas_mal = arestas_a_corrigir(forma)
                break
        avisos.append({
            "chave": _chave_corte(linha),
            "descricao": linha.valor("Descricao"),
            "medidas": f"{_num(linha.valor('Comp.'))} x {_num(linha.valor('Larg.'))} x "
                       f"{_num(linha.valor('Esp'))}",
            "material": linha.valor("Material"),
            "artigo": linha.valor("Artigo"),
            "forma": FORMAS_ISPEC.get(ispec, f"forma especial, ISPEC {ispec}"),
            "falhas": falhas,
            "ncnos": list(getattr(linha, "ncnos", [])),
            "percurso": percurso,
            "arestas_mal": sorted(arestas_mal),
        })
    return avisos


# ---------------------------------------------------------------------------
# Corte em ângulo (sutado) com orla na mesma aresta (o Paulo, 24-12-2026)
# ---------------------------------------------------------------------------
# ``lista["avisos_sutado"]``: as peças da última leitura do iMos. ``lista["sutados_ignorados"]``:
# as que alguém decidiu deixar assim, com a definição, a orla e o ângulo desse momento; se
# algum deles mudar, a peça volta a ser perguntada.

def avisos_sutado(linhas_corte, dados) -> list[dict]:
    """As peças com orla numa aresta cortada em ângulo, uma por NCNO. A ``sugestao`` é só o
    nome candidato: quem chama tira as que não existem no iMos."""
    from app.services.lista_corte_imos_base_service import (  # noqa: PLC0415
        definicao_sem_orla, lados_sutados,
    )

    pecas = {str(p.get("ID")): p for p in dados.pecas}
    arestas: dict[str, list[dict]] = {}
    for aresta in dados.orlas:
        arestas.setdefault(str(aresta.get("ID")), []).append(aresta)
    avisos: list[dict] = []
    vistos = set()
    for linha in linhas_corte:
        if linha.mae:
            continue  # a frente em U: a orla é das peças que a compõem
        chave = _chave_corte(linha)
        for id_peca in linha.ids_peca:
            lados = lados_sutados(arestas.get(str(id_peca), []))
            if not lados:
                continue
            peca = pecas[str(id_peca)]
            aviso = {
                "ncno": str(peca.get("NCNO") or "").strip(), "chave": chave,
                "artigo": linha.valor("Artigo"), "descricao": linha.valor("Descricao"),
                "medidas": f"{_num(linha.valor('Comp.'))} x {_num(linha.valor('Larg.'))}",
                "retangular": linha.valor("ISPEC") in ("", "0"),
                "definicao": str(peca.get("KMS") or "").strip(), "lados": lados,
            }
            aviso["sugestao"] = definicao_sem_orla(aviso["definicao"], lados)
            if assinatura_sutado(aviso) not in vistos:
                vistos.add(assinatura_sutado(aviso))
                avisos.append(aviso)
    return avisos


def assinatura_sutado(aviso: dict) -> str:
    """A peça, a definição, a orla e o ângulo: se algo mudar, a decisão já não vale."""
    return json.dumps([
        aviso.get("ncno") or aviso.get("chave", ""), aviso.get("definicao", ""),
        [[l["numero"], l["orla"], l["esp"], l["angulos"]] for l in aviso.get("lados", [])],
    ])


def _sutados_ignorados(lista: dict | None) -> dict[str, dict]:
    return {assinatura_sutado(d): d for d in (lista or {}).get("sutados_ignorados") or []}


def _sutados_com_linha(lista: dict, avisos: list[dict]) -> list[tuple[dict, int | None]]:
    """Cada aviso com o ID da sua linha. As peças que alguém eliminou da lista ficam de fora;
    as agrupadas noutra linha continuam a cortar-se, por isso ficam (sem ID)."""
    ids: dict[str, int] = {}
    for linha in linhas_ativas(lista):
        for nome in (linha["chave"], *_ncnos(linha["chave"])):
            ids.setdefault(nome, linha["id"])
    fora: set[str] = set()
    for e in lista.get("eliminadas") or []:
        if not str(e.get("motivo", "")).startswith("agrupada na linha"):
            fora |= {e.get("chave", ""), *_ncnos(e.get("chave", ""))}
    pares = ((a, ids.get(a["ncno"] or a["chave"])) for a in avisos)
    return [(a, ident) for a, ident in pares
            if ident is not None or (a["ncno"] or a["chave"]) not in fora]


def sutados_por_decidir(lista: dict | None, avisos: list[dict]) -> list[dict]:
    """As peças que ninguém mandou ignorar (ou que mudaram desde então)."""
    ignorados = _sutados_ignorados(lista)
    return [a for a, _ident in _sutados_com_linha(lista or {}, avisos)
            if assinatura_sutado(a) not in ignorados]


def ignorar_sutados(lista: dict, avisos: list[dict]) -> None:
    """Guarda na lista a decisão de deixar estas peças assim: quem e quando."""
    lista.setdefault("sutados_ignorados", []).extend(
        {**{c: a[c] for c in ("ncno", "chave", "definicao", "lados")},
         "quem": utilizador_atual(), "quando": _agora()} for a in avisos)


def _virgula(valor: float, casas: int) -> str:
    return f"{valor:.{casas}f}".replace(".", ",")


def texto_lados_sutado(aviso: dict) -> str:
    """«CIMA: PVC_0.4_LINHO a 45°; …» (os dois ângulos, quando o início e o fim diferem)."""
    partes = []
    for lado in aviso["lados"]:
        angulos = dict.fromkeys(_virgula(abs(a), 1).removesuffix(",0") for a in lado["angulos"])
        partes.append(f"{lado['lado']}: {lado['orla']} a {'/'.join(angulos)}°")
    return "; ".join(partes)


def texto_falta_sutado(aviso: dict) -> str:
    """Quanto a medida de corte fica mais curta: lados 2 e 4 no Comp, 1 e 3 na Larg."""
    if not aviso["retangular"]:
        return f"até {_virgula(max(l['falta'] for l in aviso['lados']), 2)} mm por lado"
    partes = []
    for nome, numeros in (("Comp", (2, 4)), ("Larg", (1, 3))):
        falta = sum(l["falta"] for l in aviso["lados"] if l["numero"] in numeros)
        if falta:
            partes.append(f"{nome} {_virgula(falta, 2) if falta >= 0.005 else 'menos de 0,01'} mm")
    return ", ".join(partes)


def indice_imagens_pecas(pasta_imorder: Path | None, obra: str) -> dict[str, list[Path]]:
    """As imagens que o iMos grava por peça (PxmReport), pelo NCNO.

    O iMos escreve ``<Imorder>\\<obra>\\PXM\\<máquina>\\PxmReport\\<...>\\<NCNO>_01_<prog>.png``
    para cada programa CAM: as peças sem CAM não têm imagem (desenha-se o contorno).
    """
    pasta = Path(pasta_imorder or r"I:\Factory\Imorder") / obra / "PXM"
    indice: dict[str, list[Path]] = {}
    try:
        for png in pasta.glob("*/PxmReport/*/*.png"):
            ncno = png.stem.split("_")[0]
            indice.setdefault(ncno, []).append(png)
    except OSError:
        return {}
    for imagens in indice.values():
        imagens.sort(key=lambda p: ("dummy" in str(p).casefold(), str(p)))
    return indice


def contornos_por_ncno(
    pasta_imorder: Path | None, obra: str, ncnos: set[str] | None = None
) -> dict:
    """O contorno das peças pelo NCNO (``<part barcode>``) no XML do iMos, mesmo que o XML
    seja de uma gravação anterior (o ID muda a cada gravação; o NCNO não). Só para desenhar.
    Sem ``ncnos``, as peças todas da obra.

    Devolve NCNO -> (percurso, arestas a corrigir).
    """
    from app.services.lista_corte_imos_base_service import (  # noqa: PLC0415
        arestas_a_corrigir, forma_do_xml, procurar_xml_pxm,
    )
    import xml.etree.ElementTree as ET  # noqa: PLC0415

    xml = procurar_xml_pxm(Path(pasta_imorder or r"I:\Factory\Imorder"), obra)
    if xml is None:
        return {}
    resultado = {}
    try:
        for parte in ET.parse(xml).getroot().iter("part"):
            ncno = str(parte.get("barcode") or "").strip()
            if not ncno or (ncnos is not None and ncno not in ncnos):
                continue
            forma = forma_do_xml(parte)
            if forma is None or not forma.percurso:
                continue
            mal = arestas_a_corrigir(forma)
            resultado[ncno] = ([list(p) for p in forma.percurso], mal)
    except (OSError, ET.ParseError):
        return {}
    return resultado


# ---------------------------------------------------------------------------
# Avisos de orla (cor da orla vs cor do material)
# ---------------------------------------------------------------------------

# Palavras que não dizem a cor (tipo de placa, acabamento, espessuras...).
_GENERICOS = {
    "AGL", "MLM", "MDF", "MR", "HPL", "CTP", "PVC", "ABS", "PP", "ACR", "MM", "ST", "MA",
    "SC", "SM", "PE", "HG", "TAMPO", "POSTFORMING", "PF", "ORLA", "FOLHA", "CLARO",
    "ESCURO", "HIDRO", "HID", "IGNIFUGO", "FR", "MAT", "BRILHO", "SUPERMATE", "TEXTURADO",
    "LACAR", "LACADO", "LACAGEM", "CRU", "PINTAR", "CONTRAPLACADO", "OSB", "VIDRO", "NTL",
    "TL", "LP", "FLW", "STU",
}
_SEM_COR = {"LACAR", "LACADO", "LACAGEM", "CRU", "PINTAR", "CNC", "FRESAR", "SEM", "REFUGO",
            "SUTAR", "TERMOLAMINADO"}


def _fichas(nome: str) -> set[str]:
    """As palavras e códigos de um nome que podem dizer a cor (sem tipo nem espessura)."""
    from app.domain.cores_materiais import palavras  # noqa: PLC0415

    fichas = set()
    for parte in palavras(nome):
        if parte in _GENERICOS:
            continue
        if re.fullmatch(r"\d+(MM)?", parte) or re.fullmatch(r"ST\d+", parte):
            continue  # espessuras e estruturas (ST19)
        if len(parte) < 3 and not re.search(r"\d", parte):
            continue
        fichas.add(parte)
    return fichas


def _decores() -> dict[str, tuple[str, ...]]:
    """Código do decor -> famílias de cor, pelos catálogos EGGER / Innovus / FINSA."""
    from app.domain.cores_decores_catalogo import DECORES  # noqa: PLC0415

    return {codigo: dados[2] for codigo, dados in DECORES.items() if dados[2]}


def sinonimos_de_codigos(nomes) -> dict[str, set[str]]:
    """Aprende, pelos nomes dos materiais da própria lista, que código de cor é que cor.

    Ex.: «AGL_MR_MLM_CINZA_CLARO_L166/SC_16MM» ensina que L166 = CINZA; depois o
    «AGL_HPL_L166_MA_19MM» (sem a palavra) já combina com a orla PVC_0.4_CINZA.
    Devolve código -> famílias de cor.
    """
    from app.domain.cores_materiais import codigos_do_texto, familias_do_texto  # noqa: PLC0415

    mapa: dict[str, set[str]] = {}
    for nome in nomes:
        familias = familias_do_texto(nome)
        for codigo in codigos_do_texto(nome):
            if familias:
                mapa.setdefault(codigo, set()).update(familias)
    return mapa


def familias_cor(nome: str, sinonimos: dict[str, set[str]] | None = None) -> set[str]:
    """Famílias de cor de um material ou de uma orla (palavras + catálogos + a lista)."""
    from app.domain.cores_materiais import familias_de  # noqa: PLC0415

    return familias_de(nome, _decores(), sinonimos)


def orla_combina(
    material: str, orla: str, sinonimos: dict[str, set[str]] | None = None
) -> bool | None:
    """A orla parece da cor do material? None = não se consegue dizer.

    Compara as famílias de cor (BRANCO, CINZA, BEGE, CARVALHO, NOGUEIRA…), tiradas das
    palavras do nome e do código do decor nos catálogos. Ex.: AGL_MLM_LINHO_CANCUN +
    PVC_1.0_LINHO → True; MDF_MR_MLM_BRANCO_B3002 + PVC_0.4_CARVALHO → False;
    AGL_MLM_NOGUEIRA_H1714 + PVC_1.0_COR → True (orla «da cor»); orla para lacar ou
    perfil de CNC → None.
    """
    from app.domain.cores_materiais import combina_com_tudo, palavras  # noqa: PLC0415

    if not material or not orla:
        return None
    if set(palavras(orla)) & _SEM_COR:
        return None
    if combina_com_tudo(orla):
        return True
    if _fichas(orla) & _fichas(material):
        return True  # o mesmo código ou a mesma palavra (H1714, LINHO, CANCUN)
    da_orla = familias_cor(orla, sinonimos)
    do_material = familias_cor(material, sinonimos)
    if not da_orla or not do_material:
        return None
    return bool(da_orla & do_material)


def avisos_orlas(lista: dict, aprovados: set[tuple[str, str]] | None = None) -> list[dict]:
    """Orlas que não parecem da cor do material, linha a linha.

    A cor manda: um par aprovado no Streamlit (``aprovados``) que é claramente de outra
    cor também avisa (o Paulo, 29-11: B3002 branco com PVC carvalho não é verdade). Os
    pares aceites à mão nesta lista ficam em ``lista["orlas_aceites"]`` e não avisam.
    """
    aceites = {tuple(p) for p in lista.get("orlas_aceites", [])}
    nomes = {l["v"].get("Material", "") for l in lista.get("linhas", [])}
    nomes |= {m for m, _ in (aprovados or set())}
    sinonimos = sinonimos_de_codigos(nomes)
    avisos = []
    for linha in lista.get("linhas", []):
        if linha.get("apagada") or linha.get("estado") == ESTADO_SAIU:
            continue
        v = linha["v"]
        material = v.get("Material", "")
        for coluna in COLUNAS_ORLA:
            orla = v.get(coluna, "")
            if not orla or (material, orla) in aceites:
                continue
            if orla_combina(material, orla, sinonimos) is False:
                avisos.append({
                    "id": linha["id"], "coluna": coluna, "material": material,
                    "orla": orla, "descricao": v.get("Descricao", ""),
                    "editada": orla != linha.get("base", {}).get(coluna, orla),
                    "cor_material": sorted(familias_cor(material, sinonimos)),
                    "cor_orla": sorted(familias_cor(orla, sinonimos)),
                })
    return avisos


def orlas_sugeridas(
    material: str, candidatas, sinonimos: dict[str, set[str]] | None = None
) -> list[str]:
    """Das orlas candidatas (as aprovadas no Streamlit para este material e as que a obra
    já usa), só as que são da cor do material — primeiro as do mesmo código/palavra."""
    boas = [o for o in dict.fromkeys(candidatas) if orla_combina(material, o, sinonimos) is True]
    return sorted(boas, key=lambda o: (not (_fichas(o) & _fichas(material)), o))


# ---------------------------------------------------------------------------
# Resumos para os separadores Orlas, Placas, Por artigo e Lacagens
# ---------------------------------------------------------------------------

def linhas_ativas(lista: dict) -> list[dict]:
    return [
        l for l in lista.get("linhas", [])
        if not l.get("apagada") and l.get("estado") != ESTADO_SAIU
    ]


def largura_fita(esp_peca) -> int:
    """Largura da fita de orla pela espessura da peça (GetLarguraFita do ResumoOrlas, que
    recebe o Esp.Final = a espessura inteira: 19.2 → 19 → fita 22)."""
    esp = int(_f(esp_peca)) if _f(esp_peca) > 0 else 0
    if esp <= 0:
        return 0
    for limite, fita in ((12, 15), (16, 19), (19, 22), (22, 25), (25, 28), (30, 33),
                         (35, 38), (40, 43), (45, 48), (53, 55)):
        if esp <= limite:
            return fita
    return 60


def familia_orla(orla: str) -> str:
    """PVC / FOL / ABS / ORLA_LASER; "" = não é uma orla que se conte (ex.: CNC_FRESAR)."""
    texto = str(orla or "").strip().upper()
    if texto.startswith("ORLA_LASER_"):
        return "ORLA_LASER"
    for prefixo in ("PVC", "FOL", "ABS"):
        if texto.startswith(prefixo + "_") or texto.startswith(prefixo + ":"):
            return prefixo
    return ""


def espessura_orla(orla: str) -> float:
    achado = re.search(r"(\d+(?:[.,]\d+)?)", str(orla or ""))
    return _f(achado.group(1)) if achado else 0.0


def material_do_resumo(material: str, esp_peca) -> str:
    """Como o BuildResumoMaterial: se a peça tem outra espessura, o nome mostra-a
    (ex.: …_19MM com Esp 30.2 → …_30MM)."""
    base = esp_material(material)
    final = esp_final(esp_peca)
    if not base or not final or base == final:
        return material
    return re.sub(r"(\d+(?:[.,]\d+)?)(\s*MM)(?!.*\d+\s*MM)", final + r"\2", material,
                  flags=re.I)


def resumo_orlas(lista: dict, margem: float = 0.08) -> list[dict]:
    """Metros de orla por material + orla + largura da fita, com as regras do ResumoOrlas do
    Excel: ESQ/DIR ao longo do Comp, CIMA/BAIXO da Larg, × Qt, + margem (8 %) e
    arredondado para cima ao metro; fita pela espessura da peça; só PVC/FOL/ABS/LASER.
    ``+Comp``/``+Larg`` (sobremedidas) somam-se à medida."""
    acumulado: dict[tuple[str, str, int, bool], dict] = {}

    def somar(material, material_lista, orla, fita, lados, ml, ident, colagem=""):
        # A orla posta DEPOIS de colar fica numa linha à parte (origem «colagem»): a
        # espessura final mudou e a encomenda tem de a distinguir (o Paulo, 30-11-2026).
        grupo = acumulado.setdefault((material, orla, fita, bool(colagem)), {
            "material": material, "material_lista": material_lista, "orla": orla,
            "fita": fita, "lados": 0, "ml": 0.0, "ids": [], "colagens": [],
            "origem": ORIGEM_COLAGEM if colagem else ORIGEM_PECAS,
        })
        grupo["lados"] += lados
        grupo["ml"] += ml
        if ident not in grupo["ids"]:
            grupo["ids"].append(ident)
        if colagem and colagem not in grupo["colagens"]:
            grupo["colagens"].append(colagem)

    for linha in linhas_ativas(lista):
        v = linha["v"]
        qt = _f(v.get("Qt."))
        comp = _f(v.get("Comp.")) + _f(v.get("+Comp"))
        larg = _f(v.get("Larg.")) + _f(v.get("+Larg"))
        # Peça que se cola: a orla que leva ANTES de colar vai na espessura do material
        # (ex.: 19 mm), não na espessura final do desenho.
        colada = bool(str(v.get("Colar", "") or "").strip())
        esp = esp_material(v.get("Material", "")) if colada else ""
        esp = esp or v.get("Esp")
        fita = largura_fita(esp)
        material = material_do_resumo(v.get("Material", ""), esp)
        for coluna, medida in (("Orla ESQ", comp), ("Orla DIR", comp),
                               ("Orla CIMA", larg), ("Orla BAIXO", larg)):
            orla = str(v.get(coluna, "") or "").strip()
            if not orla or not familia_orla(orla):
                continue
            somar(material, v.get("Material", ""), orla, fita, int(qt) if qt else 0,
                  qt * medida / 1000, linha["id"])
    # Orla DEPOIS de colar: uma vez por conjunto colado, na espessura colada (19+19 = 38 →
    # fita 43), à medida final da peça base (o Paulo, 30-11-2026).
    for conjunto in conjuntos_colagem(lista):
        orla = conjunto.orla_depois
        if not conjunto.orlas or not orla or not familia_orla(orla):
            continue
        n = conjunto.n_conjuntos
        base = conjunto.base
        medidas = {"C1": base.comp, "C2": base.comp, "L1": base.larg, "L2": base.larg}
        lados = [l for l in conjunto.lados_orla if l in medidas]
        if not lados or n <= 0:
            continue
        material_base = base.linha["v"].get("Material", "")
        somar(material_do_resumo(material_base, conjunto.esp_total), material_base, orla,
              largura_fita(conjunto.esp_total), int(round(n * len(lados))),
              n * sum(medidas[l] for l in lados) / 1000, base.id_linha, conjunto.codigo)
    resultado = []
    for grupo in acumulado.values():
        grupo["ml_margem"] = grupo["ml"] * (1 + margem)
        grupo["ml_final"] = math.ceil(grupo["ml_margem"] - 1e-7) if grupo["ml"] > 0 else 0
        esp = espessura_orla(grupo["orla"])
        grupo["larg_x_esp"] = f"{grupo['fita']} x {esp:.1f}" if grupo["fita"] and esp else ""
        resultado.append(grupo)
    return sorted(resultado, key=lambda g: (g["material"], g["orla"], g["fita"],
                                            g["origem"] == ORIGEM_COLAGEM))


ORIGEM_PECAS, ORIGEM_COLAGEM = "peças", "colagem"


def texto_origem_orla(e: dict) -> str:
    """O texto da coluna Origem: «Peças» ou «Colagem (188+188_O4L…)»."""
    if e.get("origem") == ORIGEM_COLAGEM:
        codigos = e.get("colagens") or []
        return "Colagem" + (f" ({', '.join(codigos)})" if codigos else "")
    return "Manual" if e.get("manual") else "Peças"


CAMPOS_ENCOMENDA_ORLA: tuple[str, ...] = ("orla", "larg_x_esp", "ml_final", "ref", "stock", "obs")


def encomenda_orlas(resumo: list[dict], refs: dict | None = None,
                    escolhas: dict | None = None, *, manuais: list[dict] | None = None,
                    lembradas: dict | None = None, mostrar_removidas: bool = False) -> list[dict]:
    """A encomenda de orlas: uma linha por orla + largura de fita (somando os materiais), com
    a Ref PHC do Streamlit (``refs``: (material, orla) → refs) ou a escolhida na lista.

    O utilizador pode mudar qualquer valor (``escolhas[chave][campo]``: fica a amarelo, com
    o calculado na dica), tirar linhas (``removida``) e acrescentar linhas à mão
    (``manuais``). ``lembradas``: «orla|fita» → a Ref PHC escolhida noutras listas."""
    grupos: dict[tuple[str, int, str], dict] = {}
    for g in resumo:
        origem = g.get("origem", ORIGEM_PECAS)
        chave = (g["orla"], g["fita"], origem)
        e = grupos.setdefault(chave, {"orla": g["orla"], "fita": g["fita"],
                                      "larg_x_esp": g["larg_x_esp"], "ml": 0.0,
                                      "ml_final": 0, "materiais": [], "refs": [],
                                      "origem": origem, "colagens": []})
        e["ml"] += g["ml_margem"]
        for codigo in g.get("colagens", []):
            if codigo not in e["colagens"]:
                e["colagens"].append(codigo)
        if g["material"] not in e["materiais"]:
            e["materiais"].append(g["material"])
        for ref in (refs or {}).get((g.get("material_lista", g["material"]), g["orla"]), []):
            if ref and ref not in e["refs"]:
                e["refs"].append(ref)
    resultado = []
    for (orla, fita, origem), e in grupos.items():
        e["ml_final"] = math.ceil(e["ml"] - 1e-7) if e["ml"] > 0 else 0
        e["chave"] = f"{orla}|{fita}" + ("|colagem" if origem == ORIGEM_COLAGEM else "")
        escolha = (escolhas or {}).get(e["chave"], {})
        lembrada = (lembradas or {}).get(f"{orla}|{fita}", "")
        e["ref_sugerida"] = lembrada if lembrada and (lembrada in e["refs"] or not e["refs"]) else ""
        e["ref"] = e["refs"][0] if len(e["refs"]) == 1 else e["ref_sugerida"]
        e["stock"] = e["obs"] = ""
        e["calculado"] = {c: e[c] for c in CAMPOS_ENCOMENDA_ORLA}
        e["editadas"] = []
        for campo in CAMPOS_ENCOMENDA_ORLA:
            if campo in escolha and str(escolha[campo]) != str(e["calculado"][campo]):
                e[campo] = escolha[campo]
                if campo not in ("stock", "obs") and not (campo == "ref" and not e["calculado"]["ref"]):
                    e["editadas"].append(campo)
        e["removida"] = bool(escolha.get("removida"))
        e["manual"] = False
        if e["removida"] and not mostrar_removidas:
            continue
        resultado.append(e)
    resultado.sort(key=lambda e: (e["orla"], e["fita"], e["origem"] == ORIGEM_COLAGEM))
    for m in manuais or []:
        e = {"orla": "", "fita": 0, "larg_x_esp": "", "ml": 0.0, "ml_final": "", "materiais": [],
             "refs": [], "ref": "", "stock": "", "obs": "", "ref_sugerida": "", "editadas": [],
             "calculado": {}, "removida": bool(m.get("removida")), "manual": True,
             "origem": "manual", "colagens": []}
        e.update({k: m[k] for k in CAMPOS_ENCOMENDA_ORLA if k in m})
        e["chave"] = m["chave"]
        if e["removida"] and not mostrar_removidas:
            continue
        resultado.append(e)
    return resultado


def nova_orla_manual(lista: dict, copia_de: dict | None = None) -> dict:
    manuais = lista.setdefault("orlas_manuais", [])
    numero = max((int(m["chave"].split(":")[1]) for m in manuais), default=0) + 1
    linha = {"chave": f"manual:{numero}"}
    if copia_de:
        linha.update({k: copia_de.get(k, "") for k in CAMPOS_ENCOMENDA_ORLA})
    manuais.append(linha)
    return linha


def mudar_orla_encomenda(lista: dict, chave: str, campo: str, valor) -> None:
    """Escreve um valor na encomenda de orlas (linha calculada ou acrescentada à mão)."""
    if campo == "ml_final":
        valor = avaliar(str(valor))
    if chave.startswith("manual:"):
        for m in lista.setdefault("orlas_manuais", []):
            if m["chave"] == chave:
                m[campo] = valor
        return
    lista.setdefault("orlas_encomenda", {}).setdefault(chave, {})[campo] = valor


def repor_orla_encomenda(lista: dict, chave: str, campos=None) -> None:
    dados = (lista.get("orlas_encomenda") or {}).get(chave)
    if dados is None:
        return
    for campo in list(campos or [c for c in CAMPOS_ENCOMENDA_ORLA if c not in ("stock", "obs")]):
        dados.pop(campo, None)


def resumo_placas(lista: dict, desperdicio: float = 0.20) -> list[dict]:
    """m² das peças por material (antigo MP_Placas)."""
    acumulado: dict[str, dict] = {}
    for linha in linhas_ativas(lista):
        v = linha["v"]
        material = v.get("Material", "") or "(sem material)"
        qt = _f(v.get("Qt."))
        grupo = acumulado.setdefault(material, {
            "material": material, "esp": v.get("Esp", ""), "pecas": 0.0, "linhas": 0,
            "m2": 0.0,
        })
        grupo["pecas"] += qt
        grupo["linhas"] += 1
        grupo["m2"] += _f(v.get("Comp.")) * _f(v.get("Larg.")) * qt / 1e6
    resultado = []
    for grupo in acumulado.values():
        grupo["m2_desperdicio"] = grupo["m2"] * (1 + desperdicio)
        resultado.append(grupo)
    return sorted(resultado, key=lambda g: -g["m2"])


def _chave_natural(texto: str) -> list:
    return [int(p) if p.isdigit() else p.casefold() for p in re.split(r"(\d+)", texto or "")]


def e_do_gaveteiro(descricao: str, descricoes) -> bool:
    alvo = _norma_descricao(descricao)
    return any(_norma_descricao(d) == alvo for d in descricoes or ())


def artigo_principal(artigo: str) -> str:
    """O artigo sem o sufixo de bloco: RP_K_40_T3_DUPLEX_(c)_BL1 → RP_K_40 (3 partes)."""
    return "_".join(str(artigo or "").split("_")[:3])


def quebras_automaticas(artigos: list[str]) -> list[str]:
    """Página nova quando muda o artigo principal (o «Inteligente» do Excel)."""
    quebras, anterior = [], None
    for artigo in artigos:
        principal = artigo_principal(artigo)
        if anterior is not None and principal != anterior:
            quebras.append(artigo)
        anterior = principal
    return quebras


def por_artigo(lista: dict, ocultar: list[str] | None = None) -> list[tuple[str, list[dict]]]:
    """As linhas agrupadas por Artigo, por ordem natural (RP_K_42 antes de RP_K_100).
    ``ocultar``: descrições que não aparecem (peças do gaveteiro, se o utilizador quiser)."""
    grupos: dict[str, list[dict]] = {}
    for linha in linhas_ativas(lista):
        if ocultar and e_do_gaveteiro(linha["v"].get("Descricao", ""), ocultar):
            continue
        grupos.setdefault(linha["v"].get("Artigo", "") or "(sem artigo)", []).append(linha)
    return sorted(grupos.items(), key=lambda g: _chave_natural(g[0]))


# As opções da coluna Tipo_Lacagem (as da lista de validação do Excel, o Paulo, 30-11-2026).
# Cada utilizador pode mudá-las nas Preferências › Lacagem («tipos_lacagem»).
TIPOS_LACAGEM: tuple[str, ...] = (
    "", "A-1 Face + Topos", "B-2 Face + Topos", "C-1 Face + Topos + 50mm Contraface",
    "D-1 Face", "E- Outro",
)


def tipos_lacagem(prefs: dict | None = None) -> list[str]:
    """As opções da lacagem do utilizador (com a opção vazia à frente)."""
    proprias = [str(t).strip() for t in (prefs or {}).get("tipos_lacagem") or [] if str(t).strip()]
    return [""] + (proprias or [t for t in TIPOS_LACAGEM if t])


def candidatas_lacagem(lista: dict) -> list[dict]:
    """Peças que parecem ir à lacagem: orla LACAR, «LAC» nas Notas, ou Tipo_Lacagem já
    escolhido."""
    resultado = []
    for linha in linhas_ativas(lista):
        v = linha["v"]
        orlas = " ".join(str(v.get(c, "")) for c in COLUNAS_ORLA).upper()
        if "LACAR" in orlas or re.search(r"LAC", str(v.get("Notas", "")), re.I) \
                or str(v.get("Tipo_Lacagem", "")).strip():
            resultado.append(linha)
    return resultado


# ---------------------------------------------------------------------------
# Revisor: as regras que se verificam sempre que a lista muda
# ---------------------------------------------------------------------------

ERRO, AVISO, INFO = "erro", "aviso", "info"

# Código -> (nome curto, explicação). As preferências podem desligar uma regra.
REGRAS: dict[str, tuple[str, str]] = {
    "medidas": ("Medidas em falta", "Comp, Larg e Qt têm de ser números maiores que zero."),
    "material": ("Material em falta", "Todas as peças precisam de material (o Cut-Rite não corta sem ele)."),
    "espessura": ("Espessura ≠ material",
                  "A Esp do iMos não bate com a espessura no nome do material: pode ser uma "
                  "colagem para chegar à espessura final, ou o material errado no iMos."),
    "orla_cor": ("Orla de outra cor", "A cor da orla não parece a do material."),
    "cam": ("CAM em falta", "Peça com forma que a CNC não vai recortar."),
    "sutado": ("Orla em corte em ângulo",
               "A peça tem orla numa aresta cortada em ângulo: o iMos dá a medida de corte umas "
               "décimas mais curta e a CNC corta recuado do vértice. Pode ser tolerável. Se "
               "possível, use no CAD uma definição de peça sem orla nessa aresta."),
    "maquinas": ("CAM das máquinas", "O CAM da obra não foi gerado (ou está desatualizado) numa "
                 "das máquinas obrigatórias: E-510, ABD, CNC, V310 e H600."),
    "notas": ("Notas por preencher", "As Notas têm «__» por preencher (ex.: «Rasgo__mm»)."),
    "colar": ("Colagem com problemas", "O código Colar não bate certo (IDs, quantidades)."),
    "lacagem": ("Lacar sem tipo", "Peça com orla LACAR sem Tipo_Lacagem escolhido."),
    "saiu": ("Saiu do iMos", "A peça já não está no iMos: apague-a ou recupere-a."),
    "veio": ("Veio sem desenho", "Veio = S num material que no iMos não tem veio."),
    "placa": ("Maior que a placa", "A peça não cabe na placa do material (dimensões do Woodstore)."),
    "woodstore": ("Material fora do Woodstore",
                  "O nome do material não existe igual no Woodstore: o Cut-Rite não o corta."),
    "artigo": ("Artigo comprido",
               f"O Cut-Rite dá erro com artigos de mais de {MAX_ARTIGO_CUTRITE} caracteres."),
    "rasgo": ("Rasgo de gaveta", "O «Rasgo __mm» das notas não bate com a espessura do fundo da "
              "gaveta + folga (Ferramentas › Corretor de rasgos de gaveta)."),
}


@dataclass
class Aviso:
    regra: str
    gravidade: str
    texto: str
    id_linha: int | None = None
    coluna: str = ""

    @property
    def nome(self) -> str:
        return REGRAS.get(self.regra, (self.regra, ""))[0]


# Materiais revestidos: o nome diz o núcleo (ex.: 19 mm) e cada face leva cerca de 0.8 mm
# (folha de madeira, HPL, sanduíche): a placa fica com 20.6 a 21.5 mm, e é essa que o iMos usa.
# Não é erro (o Paulo, 05-12-2026).
PALAVRAS_REVESTIDO = ("FOLH", "HPL", "SANDU", "FOL_", "_FOL", "VENEER")
FOLGA_REVESTIDO_MM = 3.0


def diferenca_espessura(v: dict) -> float | None:
    """Esp do iMos menos a espessura do nome do material (None = não se compara)."""
    mat, final = esp_material(v.get("Material", "")), esp_final(v.get("Esp", ""))
    if not mat or not final or mat == final:
        return None
    return _f(v.get("Esp")) - _f(mat)


def espessura_so_informa(v: dict) -> bool:
    """A diferença é normal: até 1 mm, ou a mais num material revestido (folheado, HPL)."""
    diferenca = diferenca_espessura(v)
    if diferenca is None:
        return True
    if abs(diferenca) <= 1.0:
        return True
    nome = str(v.get("Material", "")).upper()
    return 0 < diferenca <= FOLGA_REVESTIDO_MM and any(p in nome for p in PALAVRAS_REVESTIDO)


def aviso_espessura(v: dict) -> str:
    """Texto do aviso quando a Esp do iMos não é a do nome do material ("" = certo)."""
    mat = esp_material(v.get("Material", ""))
    diferenca = diferenca_espessura(v)
    if diferenca is None:
        return ""
    final = esp_final(v.get("Esp", ""))
    texto = f"Esp {v.get('Esp')} (iMos) ≠ {mat} mm do material «{v.get('Material')}»."
    if espessura_so_informa(v):
        if abs(diferenca) <= 1.0:
            return texto + " Diferença até 1 mm: é a espessura real da placa (só informação)."
        return texto + (" Material revestido (núcleo de " + mat + " mm + revestimento em cada "
                        "face): é a espessura real da placa (só informação).")
    if str(v.get("Colar", "") or "").strip():
        texto += " Tem código Colar: confirme que a colagem dá a espessura final."
    else:
        texto += " Pode precisar de colagem para chegar aos " + final + " mm, ou o material está errado."
    return texto


def rever(
    lista: dict, *, aprovados: set | None = None, materiais: dict | None = None,
    desligadas=(), prefs: dict | None = None,
) -> list[Aviso]:
    """Verifica a lista inteira pelas REGRAS. Rápido: corre a cada alteração."""
    desligadas = set(desligadas or ())
    avisos: list[Aviso] = []

    def juntar(regra, gravidade, texto, id_linha=None, coluna=""):
        if regra not in desligadas:
            avisos.append(Aviso(regra, gravidade, texto, id_linha, coluna))

    materiais = materiais or {}
    ativas = linhas_ativas(lista)
    for linha in lista.get("linhas", []):
        if linha.get("estado") == ESTADO_SAIU and not linha.get("apagada"):
            juntar("saiu", AVISO, f"{linha['v'].get('Descricao', '')}: já não está no iMos.",
                   linha["id"], "Descricao")
    for linha in ativas:
        v, ident = linha["v"], linha["id"]
        desc = v.get("Descricao", "") or f"linha {ident}"
        for coluna in ("Comp.", "Larg.", "Qt."):
            if _f(v.get(coluna)) <= 0:
                juntar("medidas", ERRO, f"{desc}: {TITULOS.get(coluna, coluna)} vazio ou zero.",
                       ident, coluna)
        if not str(v.get("Material", "")).strip():
            juntar("material", ERRO, f"{desc}: sem material.", ident, "Material")
        artigo = str(v.get("Artigo", "") or "").strip()
        if len(artigo) > MAX_ARTIGO_CUTRITE:
            juntar("artigo", ERRO, f"{desc}: o Artigo «{artigo}» tem {len(artigo)} caracteres "
                   f"(o Cut-Rite aceita {MAX_ARTIGO_CUTRITE}).", ident, "Artigo")
        texto = aviso_espessura(v)
        if texto:
            juntar("espessura", INFO if str(v.get("Colar", "")).strip()
                   or espessura_so_informa(v) else AVISO,
                   f"{desc}: {texto}", ident, "Material")
        if "__" in str(v.get("Notas", "")):
            juntar("notas", AVISO, f"{desc}: Notas «{v.get('Notas')}» por preencher.", ident,
                   "Notas")
        orlas = " ".join(str(v.get(c, "")) for c in COLUNAS_ORLA).upper()
        if "LACAR" in orlas and not str(v.get("Tipo_Lacagem", "")).strip():
            juntar("lacagem", INFO, f"{desc}: orla LACAR sem Tipo_Lacagem.", ident, "Tipo_Lacagem")
        info = materiais.get(v.get("Material", ""))
        if info:
            if str(v.get("Veio", "")).upper() == "S" and info.get("veio") is False:
                juntar("veio", INFO, f"{desc}: Veio S, mas o material não tem veio no iMos.",
                       ident, "Veio")
            placa = info.get("placa")
            if placa:
                comp, larg = _f(v.get("Comp.")), _f(v.get("Larg."))
                pc, pl = placa
                cabe = (comp <= pc and larg <= pl) or (
                    str(v.get("Veio", "")).upper() != "S" and comp <= pl and larg <= pc)
                if not cabe:
                    juntar("placa", ERRO, f"{desc}: {comp:g} x {larg:g} não cabe na placa "
                           f"{pc:g} x {pl:g}.", ident, "Comp.")
    vistos: set[str] = set()
    for linha in ativas:
        material = linha["v"].get("Material", "")
        info = materiais.get(material) or {}
        if material and material not in vistos and info.get("woodstore") in ("parecido", "nao"):
            vistos.add(material)
            juntar("woodstore", ERRO if info["woodstore"] == "nao" else AVISO,
                   f"«{material}» " + ("não existe no Woodstore." if info["woodstore"] == "nao"
                                       else f"não está igual no Woodstore (parecido: "
                                            f"{info.get('codigo_woodstore', '')})."),
                   linha["id"], "Material")
    for a in avisos_orlas(lista, aprovados):
        juntar("orla_cor", AVISO, f"{a['descricao']}: orla {a['orla']} ({'/'.join(a['cor_orla'])}) "
               f"no material {a['material']} ({'/'.join(a['cor_material'])}).", a["id"], a["coluna"])
    for texto in lista.get("avisos_maquinas", []):
        juntar("maquinas", AVISO, f"CAM — {texto}")
    cam = {a["chave"]: a for a in lista.get("avisos_cam", [])}
    for linha in ativas:
        a = cam.get(linha["chave"])
        if a:
            juntar("cam", ERRO, f"{a['descricao']} {a['medidas']}: " + "; ".join(a["falhas"]),
                   linha["id"], "Notas")
    ignorados = _sutados_ignorados(lista)
    for a, ident in _sutados_com_linha(lista, lista.get("avisos_sutado") or []):
        decisao = ignorados.get(assinatura_sutado(a))
        juntar("sutado", AVISO,
               f"{a['descricao']} {a['ncno']} ({a['definicao'] or 'sem definição'}): orla em corte "
               f"em ângulo — {texto_lados_sutado(a)}. Medida de corte mais curta: "
               f"{texto_falta_sutado(a)}; a diferença pode ser tolerável."
               + (f" No CAD existe a definição {a['sugestao']}." if a["sugestao"] else "")
               + (f" Ignorada por {decisao['quem']} em {decisao['quando']}." if decisao else ""),
               ident, "Comp.")
    for problema in codigo_colar.problemas_na_listagem(
        [(l["id"], l["v"].get("Colar", "")) for l in ativas]
    ):
        juntar("colar", AVISO, problema, None, "Colar")
    for conjunto in conjuntos_colagem(lista):
        for aviso in conjunto.avisos:
            if aviso.startswith(("A colagem dá", "Faltam peças", "As quantidades dão")):
                juntar("colar", AVISO, f"Colagem {conjunto.codigo}: {aviso}",
                       conjunto.base.id_linha, "Colar")
    if "rasgo" not in desligadas:
        for r in rasgos_a_corrigir(lista, prefs):
            juntar("rasgo", AVISO, f"{r.descricao} (Posição {r.rp or '—'}): «{r.notas}» → "
                   f"Rasgo {r.rasgo}mm ({r.origem.lower()}).", r.id_linha, "Notas")
    ordem = {ERRO: 0, AVISO: 1, INFO: 2}
    return sorted(avisos, key=lambda a: (ordem[a.gravidade], a.regra, a.id_linha or 0))


# ---------------------------------------------------------------------------
# Materiais: imagem e tracejado (iMos) e dimensões da placa (Woodstore)
# ---------------------------------------------------------------------------

PASTA_TEXTURAS = Path(r"I:\Library\IVIS")
PASTA_TRACEJADOS = Path(r"I:\Library\pats")


def _texto_sql(texto: str) -> str:
    return "'" + str(texto).replace("'", "''") + "'"


def materiais_imos(cfg, nomes) -> dict[str, dict]:
    """Do iMos (só SELECT): textura, tracejado, veio de cada material da lista.

    O nome da lista é o ``MAT.TEXT`` (o ``MAT.NAME`` é outro: «AGL_MLM_NOGUEIR_H1714ST19…»).
    """
    from app.services.imos_sql import run_imos_select  # noqa: PLC0415

    nomes = [n for n in dict.fromkeys(nomes) if n]
    if not nomes:
        return {}
    lista_sql = ",".join(_texto_sql(n) for n in nomes)
    sql = (
        "SELECT m.NAME, m.TEXT, m.ORDERID, m.RENDER_PRZ, m.GRAIN, m.MATCAT, m.PRODUCER, "
        "c.HATCH, c.HATCHBACKCOL, c.HATCHBACKCOL_ACTIVE "
        "FROM MAT m LEFT JOIN MATCAT c ON c.NAME = m.MATCAT "
        f"WHERE m.TEXT IN ({lista_sql}) OR m.ORDERID IN ({lista_sql})"
    )
    resultado: dict[str, dict] = {}
    for linha in run_imos_select(cfg, sql):
        for chave in (linha.get("TEXT"), str(linha.get("ORDERID") or "").strip()):
            if chave in nomes and (chave not in resultado or linha.get("TEXT") == chave):
                resultado[chave] = {
                    "imos": linha.get("NAME"), "render": str(linha.get("RENDER_PRZ") or ""),
                    "veio": bool(linha.get("GRAIN")), "categoria": linha.get("MATCAT") or "",
                    "fabricante": linha.get("PRODUCER") or "",
                    "tracejado": str(linha.get("HATCH") or ""),
                    "cor_fundo": int(linha.get("HATCHBACKCOL") or 0)
                    if linha.get("HATCHBACKCOL_ACTIVE") else None,
                }
    return resultado


def indice_texturas(pasta: Path = PASTA_TEXTURAS) -> dict[str, Path]:
    try:
        return {f.stem.upper(): f for f in Path(pasta).iterdir()
                if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp")}
    except OSError:
        return {}


def textura_do_render(render: str, indice: dict[str, Path]) -> Path | None:
    """A imagem do material na biblioteca do iMos: o nome exato, ou o mesmo decor com
    outro acabamento (EG_F425_ST10 -> EG_F425_M.JPG)."""
    render = str(render or "").upper()
    if not render:
        return None
    if render in indice:
        return indice[render]
    partes = render.split("_")
    while len(partes) > 1:
        partes = partes[:-1]
        prefixo = "_".join(partes) + "_"
        achados = sorted(k for k in indice if k.startswith(prefixo))
        if achados:
            return indice[achados[0]]
    return None


def ler_tracejado(nome: str, pasta: Path = PASTA_TRACEJADOS) -> list[tuple[float, float, float, float, float]]:
    """As famílias de linhas de um ficheiro .PAT do iMos/AutoCAD:
    (ângulo, x0, y0, dx, dy). Os traços (dashes) ficam de fora."""
    if not nome:
        return []
    try:
        ficheiros = {f.stem.upper(): f for f in Path(pasta).iterdir() if f.suffix.lower() == ".pat"}
        ficheiro = ficheiros.get(nome.upper())
        if ficheiro is None:
            return []
        linhas = []
        for texto in ficheiro.read_text(encoding="latin-1").splitlines():
            texto = texto.split(";")[0].strip()
            if not texto or texto.startswith("*"):
                continue
            numeros = [float(x) for x in texto.split(",")[:5]]
            if len(numeros) == 5:
                linhas.append(tuple(numeros))
        return linhas
    except (OSError, ValueError):
        return []


def placa_do_woodstore(material: str, catalogo: list[dict]) -> dict | None:
    """A placa inteira do Woodstore para um material: o mesmo código, ou o candidato mais
    parecido com a mesma espessura. Devolve comprimento, largura, código, disponível."""
    if not catalogo:
        return None
    registos = [r for r in catalogo if str(r.get("Codigo") or "").strip() == material]
    origem = "código igual"
    estado = "igual"
    if not registos:
        from app.services.analise_lista_material_service import material_candidates  # noqa

        candidatos = material_candidates(material, catalogo)
        if not candidatos:
            return None
        codigo = candidatos[0]["code"]
        registos = [r for r in catalogo if str(r.get("Codigo") or "").strip() == codigo]
        origem = f"parecido: {codigo}"
        estado = "parecido"
    melhor = max(registos, key=lambda r: _f(r.get("Comprimento")) * _f(r.get("Largura")))
    comp, larg = _f(melhor.get("Comprimento")), _f(melhor.get("Largura"))
    if comp <= 0 or larg <= 0:
        return None
    disponivel = sum(_f(r.get("Disponivel")) for r in registos)
    return {"comp": comp, "larg": larg, "esp": _f(melhor.get("Espessura")),
            "codigo": str(melhor.get("Codigo") or ""), "origem": origem, "estado": estado,
            "disponivel": disponivel, "referencia": str(melhor.get("Referencia") or "")}


def placas_do_woodstore(catalogo: list[dict], material: str = "") -> list[dict]:
    """O catálogo do Woodstore por código (as várias placas/stock de um código juntas), com as
    sugestões para ``material`` primeiro (as do aviso «parecido»), por ordem de parecença."""
    from app.services.analise_lista_material_service import material_candidates  # noqa: PLC0415

    por_codigo: dict[str, list[dict]] = {}
    for r in catalogo or []:
        codigo = str(r.get("Codigo") or "").strip()
        if codigo:
            por_codigo.setdefault(codigo, []).append(r)
    sugestoes = {}
    if material:
        sugestoes = {c["code"]: c for c in material_candidates(material, catalogo or [])}
    placas = []
    for codigo, registos in por_codigo.items():
        melhor = max(registos, key=lambda r: _f(r.get("Comprimento")) * _f(r.get("Largura")))
        sugestao = sugestoes.get(codigo)
        placas.append({
            "codigo": codigo, "decor": str(melhor.get("Material") or "").strip(),
            "esp": _f(melhor.get("Espessura")), "comp": _f(melhor.get("Comprimento")),
            "larg": _f(melhor.get("Largura")),
            "disponivel": sum(_f(r.get("Disponivel")) for r in registos),
            "igual": codigo == material, "parecenca": sugestao["score"] if sugestao else 0.0,
            "motivo": sugestao["reason"] if sugestao else "",
        })
    placas.sort(key=lambda p: (not p["igual"], -p["parecenca"], p["codigo"]))
    return placas


def termo_woodstore(material: str) -> str:
    """O texto para começar a procura de um material no Woodstore: o código da cor (B3822,
    H1714…) quando o nome o tem; senão o nome sem a espessura no fim."""
    from app.domain.cores_materiais import codigos_do_texto  # noqa: PLC0415

    codigos = sorted(codigos_do_texto(material or ""))
    if codigos:
        return codigos[0]
    palavras = [p for p in re.split(r"[_/\s]+", str(material or "").upper())
                if p and p not in _PALAVRAS_TIPO_PLACA and not re.fullmatch(r"[\d.,]+MM", p)]
    return " ".join(palavras)


#: Palavras do tipo de placa (não da cor), que não ajudam a procurar no Woodstore.
_PALAVRAS_TIPO_PLACA = frozenset({
    "AGL", "MDF", "HDF", "MLM", "MR", "STD", "HPL", "CRU", "CTP", "OSB", "HIDRO", "IGNIF",
    "FOLHEADO", "FOL", "LAC", "LACAR", "PLACA",
})


# ---------------------------------------------------------------------------
# Sugestões ao escrever nas Notas das Peças (o Paulo, 20-12-2026): como o Excel, mostra o
# que já foi escrito. SÓ as notas desta lista (desta obra): nada se grava nem se mistura
# com outras obras ou com outros utilizadores.
# ---------------------------------------------------------------------------

_ORLA_DEPOIS_DE_COLAR = re.compile(r"\s*Orla depois de colar:\s*\S+", re.I)


def tipo_de_peca(descricao: str) -> str:
    """A 1.ª palavra da descrição, sem acentos nem plural: «Portas Esq» → «porta»."""
    from app.domain.pesquisa_texto import normalizar, raiz  # noqa: PLC0415

    palavras = normalizar(descricao).split()
    return raiz(palavras[0]) if palavras else ""


def _chave_nota(texto: str) -> str:
    """Duas notas «quase iguais» (maiúsculas, acentos, espaços) dão a mesma chave."""
    from app.domain.pesquisa_texto import normalizar  # noqa: PLC0415

    return normalizar(texto)


def sugestoes_notas(lista: dict, texto: str, descricao: str = "", excluir_id=None,
                    limite: int = 12) -> list[str]:
    """As notas já escritas nesta lista que contêm o que se está a escrever (cada palavra,
    por qualquer ordem, também a meio: «tic» encontra «pux tic-tac»).

    Ordem: primeiro as usadas em peças do mesmo tipo (a 1.ª palavra da Descrição, ex.
    «porta»), depois as que começam pelo texto escrito, depois as mais usadas. Notas quase
    iguais contam como uma só e aparece a forma mais escrita. A parte «Orla depois de
    colar: …» (escrita pelo Martelo) não entra."""
    procurado = _chave_nota(texto)
    palavras = procurado.split()
    if not palavras:
        return []
    tipo = tipo_de_peca(descricao)
    grupos: dict[str, dict] = {}
    for ordem, linha in enumerate(linhas_ativas(lista)):
        if excluir_id is not None and linha.get("id") == excluir_id:
            continue
        v = linha.get("v", {})
        nota = re.sub(r"\s+", " ", _ORLA_DEPOIS_DE_COLAR.sub("", str(v.get("Notas") or ""))).strip()
        chave = _chave_nota(nota)
        if not chave:
            continue
        g = grupos.setdefault(chave, {"formas": {}, "total": 0, "mesmo_tipo": 0, "ordem": ordem})
        g["formas"][nota] = g["formas"].get(nota, 0) + 1
        g["total"] += 1
        if tipo and tipo_de_peca(v.get("Descricao", "")) == tipo:
            g["mesmo_tipo"] += 1
    escolhidas = []
    for chave, g in grupos.items():
        if chave == procurado or any(p not in chave for p in palavras):
            continue
        forma = max(g["formas"].items(), key=lambda par: par[1])[0]
        escolhidas.append(((g["mesmo_tipo"] == 0, not chave.startswith(procurado),
                            -g["mesmo_tipo"], -g["total"], g["ordem"]), forma))
    escolhidas.sort(key=lambda par: par[0])
    return [forma for _ordem, forma in escolhidas[:limite]]


def trocar_material(lista: dict, antigo: str, novo: str, ids=None) -> int:
    """Troca o Material ``antigo`` por ``novo`` nas linhas ativas (só nas ``ids``, se dadas).
    Fica como edição da lista (amarelo) e no Histórico. Devolve quantas linhas mudaram."""
    novo = str(novo or "").strip()
    if not novo or novo == antigo:
        return 0
    escolhidas = set(ids) if ids is not None else None
    n = 0
    for linha in linhas_ativas(lista):
        if linha["v"].get("Material", "") != antigo:
            continue
        if escolhidas is not None and linha["id"] not in escolhidas:
            continue
        linha["v"]["Material"] = novo
        n += 1
    if n:
        imagens = lista.get("imagens_material") or {}
        if antigo in imagens and novo not in imagens and escolhidas is None:
            imagens[novo] = imagens[antigo]
        lista.setdefault("historico", []).append({
            "quando": _agora(), "quem": utilizador_atual(),
            "o_que": f"Material trocado pelo do Woodstore em {n} linha(s): {antigo} → {novo}.",
        })
    return n


def pagina_fabricante(material: str, fabricante: str = "") -> str:
    """Endereço da página do decor no site do fabricante (para ver e guardar a imagem).
    EGGER: página do decor pelo código (H1714_ST19 → H1714_19); outros: pesquisa."""
    from urllib.parse import quote_plus  # noqa: PLC0415

    from app.domain.cores_materiais import codigos_do_texto  # noqa: PLC0415

    codigos = sorted(codigos_do_texto(material))
    fab = (fabricante or "").upper()
    if codigos and (fab.startswith("EG") or re.match(r"^[HFUW]\d{3,4}$", codigos[0])):
        # A pesquisa da EGGER não aceita o termo no endereço: abre-se a pesquisa e o código
        # vai copiado para colar no campo Procurar (o Paulo, 30-11).
        return "https://www.egger.com/pt/search/?country=PT"
    termo = " ".join(codigos) or str(material or "")
    if "FINSA" in fab or "FINSA" in str(material or "").upper():
        return f"https://www.finsa.com/pt/search?q={quote_plus(termo)}"
    if "INNOVUS" in fab or "SONAE" in fab or (codigos and re.match(r"^[BLM]\d{3,4}$", codigos[0])):
        return f"https://www.sonaearauco.com/pt/pesquisa?q={quote_plus(termo)}"
    return f"https://www.google.com/search?tbm=isch&q={quote_plus(termo + ' decor')}"


def placas_estimadas(m2: float, placa: dict | None) -> int | None:
    if not placa or m2 <= 0:
        return None
    import math  # noqa: PLC0415

    return math.ceil(m2 / (placa["comp"] * placa["larg"] / 1e6))


# ---------------------------------------------------------------------------
# Ferragens (base do iMos: IDBPURCH e IDBSPP), só SELECT
# ---------------------------------------------------------------------------

TIPO_FERRAGEM, TIPO_SPP, TIPO_COMPRADO, TIPO_EXTRA = "ferragem", "spp", "comprado", "extra"
NOMES_TIPO = {TIPO_FERRAGEM: "Ferragens", TIPO_SPP: "Perfis e calhas (corte à medida)",
              TIPO_COMPRADO: "Objetos comprados", TIPO_EXTRA: "Extra (não desenhado no iMos)"}


def ler_ferragens_imos(cfg, obra: str) -> tuple[list[dict], list[dict]]:
    """As linhas cruas de ferragens (IDBPURCH) e de perfis (IDBSPP) da obra."""
    from app.services.imos_sql import nome_imos_valido, run_imos_select  # noqa: PLC0415

    if not nome_imos_valido(obra):
        raise ValueError(f"Nome de obra inválido: {obra}")
    o = _texto_sql(obra)
    # Como a lista .rdl (2_Lista_Ferr_Acessorios): nos objetos comprados (CONTYPE 11) sem
    # referências, a Ref fornecedor e a Ref PHC vêm da união com o mesmo nome (CONNDESC).
    purch = run_imos_select(cfg, (
        "SELECT ID, CONID, TEXT_SHORT, TEXT_LONG, ARTICLE_ID, ORDER_ID, SUPPLIER, PICTURE_1, "
        "CONTYPE, CNT, ASSOCPART, BOM_FLAG, COLOR, CONNECTORSETNAME, LENGTH, WIDTH, THK, INFO1, "
        "COST_1, (SELECT TOP 1 c.PHOTO FROM CONNDESC c WHERE c.NAME = IDBPURCH.CONID) AS PHOTO, "
        "(SELECT TOP 1 c.ORDER_ID FROM CONNDESC c WHERE c.NAME = IDBPURCH.CONID) AS CONN_ORDER_ID, "
        "(SELECT TOP 1 c.ARTICLE_ID FROM CONNDESC c WHERE c.NAME = IDBPURCH.CONID) AS CONN_ARTICLE_ID "
        f"FROM IDBPURCH WHERE ORDERID = {o}"))
    spp = run_imos_select(cfg, (
        "SELECT ID, CONID, TEXT_SHORT, TEXT_LONG, ARTICLE_ID, ORDER_ID, SUPPLIER, PICTURE_1, CNT, "
        "LENGTH, CLENG, WIDTH, THK, ASSOCPART, BOM_FLAG, PARTNAME, COLOR, RENDERP, COST_1, "
        "(SELECT TOP 1 c.PHOTO FROM CONNDESC c WHERE c.NAME = IDBSPP.CONID) AS PHOTO "
        f"FROM IDBSPP WHERE ORDERID = {o}"))
    return purch, spp


def _limpo(texto) -> str:
    return re.sub(r"\s+", " ", str(texto or "")).strip()


def ler_artigo_de_topo(cfg, obra: str) -> dict[str, str]:
    """ID de cada elemento da obra → o artigo de topo (IDBGRPS.HIGHARTID), só SELECT. Os
    perfis (SPP) penduram-se em grupos, não em peças: o artigo deles vem do artigo de topo."""
    from app.services.imos_sql import nome_imos_valido, run_imos_select  # noqa: PLC0415

    if not nome_imos_valido(obra):
        raise ValueError(f"Nome de obra inválido: {obra}")
    linhas = run_imos_select(cfg, (
        "SELECT ID, HIGHARTID FROM IDBGRPS "
        f"WHERE ORDERID = {_texto_sql(obra)} AND HIGHARTID IS NOT NULL"))
    return {str(l["ID"]): str(l["HIGHARTID"]) for l in linhas if l.get("HIGHARTID")}


def fatores_de_quantidade(dados) -> dict[str, float]:
    """ID de cada elemento da obra → quantas vezes conta: o produto das quantidades
    («Quantity in BOM», ``IDBINFO.BOMFACTOR``) de todos os artigos acima dele. Ex.: o LAV_02
    (qt 2) dentro da MOB_BASE (qt 4) conta 8 vezes. Só os diferentes de 1.

    É a mesma regra das peças (``lista_corte_imos_base_service``, confirmada contra o .cfg).
    As ferragens e os perfis da IDBPURCH/IDBSPP vêm uma vez por artigo, sem esta conta
    (o Paulo, 30-11-2026: MOB_BASE ×4 com COZ_04_LL ×1, LAV_02 ×2, MOD_INF_TANQUE ×3)."""
    from app.services import lista_corte_imos_base_service as base  # noqa: PLC0415

    acima = base._cadeia_artigos(dados)  # noqa: SLF001
    fatores: dict[str, float] = {}
    for g in getattr(dados, "grupos", None) or []:
        ident = g.get("ID")
        fator = 1.0
        for artigo in acima(base._inteiro(ident)):  # noqa: SLF001
            fator *= artigo["quantidade"]
        if fator != 1.0:
            fatores[str(ident)] = fator
    return fatores


def agrupar_ferragens(purch: list[dict], spp: list[dict],
                      artigo_da_peca: dict[str, str] | None = None,
                      topo_de: dict[str, str] | None = None,
                      fator_de: dict[str, float] | None = None) -> list[dict]:
    """Junta as linhas iguais (Ref PHC + descrição + ref fornecedor): quantidade, artigos,
    jogos de uniões. ``BOM_FLAG = 0`` (cavilhas…) fica marcado «fora da lista».

    ``topo_de`` (ID → artigo de topo do iMos): quando a ferragem não está presa a uma peça da
    lista (os perfis), o artigo é o das peças com o mesmo artigo de topo."""
    artigo_da_peca = artigo_da_peca or {}
    topo_de = topo_de or {}
    contagem_topo: dict[str, dict[str, int]] = {}
    for peca, artigo in artigo_da_peca.items():
        topo = topo_de.get(str(peca))
        if topo and artigo:
            contagem_topo.setdefault(topo, {})
            contagem_topo[topo][artigo] = contagem_topo[topo].get(artigo, 0) + 1
    artigo_do_topo = {t: max(sorted(c), key=lambda a: c[a]) for t, c in contagem_topo.items()}
    grupos: dict[str, dict] = {}

    def juntar(tipo, linha, qt, comprimento=0.0):
        comprado = tipo == TIPO_COMPRADO
        ref = _limpo(linha.get("ARTICLE_ID") or (linha.get("CONN_ARTICLE_ID") if comprado else ""))
        desc = _limpo(linha.get("TEXT_SHORT") or linha.get("INFO1") or linha.get("CONID")
                      or linha.get("PARTNAME"))
        ref_forn = _limpo(linha.get("ORDER_ID") or (linha.get("CONN_ORDER_ID") if comprado else ""))
        if comprado and not desc:
            desc = ref_forn or _limpo(linha.get("CONID"))
        esp = _f(linha.get("THK"))
        if tipo == TIPO_SPP and esp > 0:
            # Rodapé PVC: o iMos escreve «H_XXX»; troca-se pela altura real (como a lista .rdl).
            desc = desc.replace("H_XXX", f"H_{int(round(esp))}")
        medidas = ""
        if comprado:
            # Dimensões do objeto (Comp x Larg x Esp), arredondadas como na lista do Excel.
            valores = [_f(linha.get(c)) for c in ("LENGTH", "WIDTH", "THK")]
            medidas = " x ".join(f"{math.floor(m + 0.5):g}" for m in valores if m)  # como o Excel
        elif tipo == TIPO_SPP:
            secao = [_f(linha.get(c)) for c in ("WIDTH", "THK")]
            medidas = " x ".join(f"{m:g}".replace(".", ",") for m in secao if m)
        fora = str(linha.get("BOM_FLAG", 1)) in ("0", "False")
        chave = "|".join((tipo, ref, desc, ref_forn, "fora" if fora else "")
                         + ((medidas,) if comprado else ()))
        cor = _limpo((linha.get("RENDERP") if tipo == TIPO_SPP else "") or linha.get("COLOR"))
        g = grupos.setdefault(chave, {
            "chave": chave, "tipo": tipo, "ref_phc": ref, "descricao": desc,
            "ref_fornecedor": ref_forn, "fornecedor": _limpo(linha.get("SUPPLIER")),
            # A imagem é a «Preview Image» da união (CONNDESC.PHOTO, em I:\Library\Info\BITMAPS),
            # como na lista .rdl de ferragens; PICTURE_1 da obra vem quase sempre vazio.
            "imagem": _limpo(linha.get("PHOTO") or linha.get("PICTURE_1")), "cor": cor,
            "qt": 0.0, "un": "ml" if tipo == TIPO_SPP else "UN", "artigos": [], "jogos": [],
            "cortes": [], "cortes_det": [], "fora_da_lista": fora, "medidas": medidas,
            "artigos_qt": {}, "preco_imos": 0.0,
            "texto_longo": _limpo(linha.get("TEXT_LONG")),
        })
        g["qt"] += qt
        if _f(linha.get("COST_1")) > 0 and not g["preco_imos"]:
            g["preco_imos"] = _f(linha.get("COST_1"))  # €/UN (perfis: €/m) — provisório
        artigo = artigo_da_peca.get(str(linha.get("ASSOCPART") or ""), "") \
            or artigo_do_topo.get(topo_de.get(str(linha.get("ID") or ""), ""), "")
        if artigo and artigo not in g["artigos"]:
            g["artigos"].append(artigo)
        if artigo:
            g["artigos_qt"][artigo] = round(g["artigos_qt"].get(artigo, 0) + qt, 3)
        jogo = _limpo(linha.get("CONNECTORSETNAME"))
        if jogo and jogo not in g["jogos"]:
            g["jogos"].append(jogo)
        if jogo:
            # Quantas vezes entra em cada jogo: o jogo principal é o de mais vezes (ordenar).
            g.setdefault("jogos_qt", {})
            g["jogos_qt"][jogo] = round(g["jogos_qt"].get(jogo, 0) + qt, 3)
        if comprimento:
            g["cortes"].append(round(comprimento))
            # Cada corte com o artigo onde vai (os perfis cortam-se um a um e marcam-se com o
            # artigo, ex.: os varões), e a secção Larg x Esp (o Paulo, 30-11-2026).
            g["cortes_det"].append({"artigo": artigo, "comp": round(comprimento),
                                    "larg": _f(linha.get("WIDTH")), "esp": esp})

    fator_de = fator_de or {}

    def fator(linha) -> float:
        return fator_de.get(str(linha.get("ID") or ""), 1.0)

    for linha in purch:
        tipo = TIPO_COMPRADO if str(linha.get("CONTYPE")) == "11" else TIPO_FERRAGEM
        qt = (_f(linha.get("CNT")) or 1) * fator(linha)
        if qt:
            juntar(tipo, linha, qt)
    for linha in spp:
        # Cada linha da IDBSPP é UM perfil a cortar, como conta a lista .rdl do iMos
        # (COUNT(IDBSPP.CONID)). O CNT não serve: a calha inferior FLOW vem com CNT 2 em cada
        # uma das duas linhas e dava 6 calhas em vez de 4 (o Paulo, 30-11-2026). Conta sim a
        # quantidade dos artigos acima (um artigo com qt 2 corta os perfis duas vezes).
        comprimento = _f(linha.get("CLENG")) or _f(linha.get("LENGTH"))
        for _ in range(max(0, int(round(fator(linha))))):
            juntar(TIPO_SPP, linha, comprimento / 1000, comprimento)
    ordem = {TIPO_FERRAGEM: 0, TIPO_SPP: 1, TIPO_COMPRADO: 2, TIPO_EXTRA: 3}
    return sorted(grupos.values(), key=lambda g: (ordem[g["tipo"]], g["fora_da_lista"],
                                                  g["ref_phc"] or "~", g["descricao"]))


def avisos_ferragem(g: dict) -> list[str]:
    avisos = []
    ref = g.get("ref_phc", "")
    if g.get("tipo") in (TIPO_FERRAGEM, TIPO_SPP) and not g.get("fora_da_lista"):
        if not ref:
            avisos.append("sem Ref PHC")
        elif re.search(r"phc|\?", ref, re.I) or not re.fullmatch(r"F[A-Z]\d{5}|\d{6,}", ref):
            avisos.append("Ref PHC suspeita")
    return avisos


# Os campos que se podem mudar numa linha de ferragens (por cima do que veio do iMos).
CAMPOS_FERRAGEM: tuple[str, ...] = (
    "ref_phc", "ref_fornecedor", "descricao", "cor", "qt", "un", "fornecedor", "preco", "obs",
    # Texto escrito por cima do calculado (o Paulo, 30-11: Artigo e Cortes/medidas editáveis).
    "artigo", "cortes_texto", "medidas",
)


def cortes_por_artigo(g: dict) -> list[dict]:
    """Os cortes de um perfil (SPP) juntos por artigo e medida: [{artigo, comp, larg, esp,
    qt}], por artigo (ordem natural) e do maior para o mais pequeno. Na fábrica cada perfil
    corta-se à parte e marca-se com o artigo (ex.: os varões)."""
    juntos: dict[tuple, dict] = {}
    detalhe = g.get("cortes_det") or [{"artigo": "", "comp": c, "larg": 0, "esp": 0}
                                      for c in g.get("cortes") or []]
    for corte in detalhe:
        chave = (corte.get("artigo") or "", corte.get("comp"), corte.get("larg"), corte.get("esp"))
        linha = juntos.setdefault(chave, {"artigo": chave[0], "comp": chave[1], "larg": chave[2],
                                          "esp": chave[3], "qt": 0})
        linha["qt"] += 1
    return sorted(juntos.values(), key=lambda c: (_chave_natural(c["artigo"]), -_f(c["comp"])))


def texto_medida(corte: dict) -> str:
    """«850 x 15 x 31» (Comp x Larg x Esp) de um corte de perfil."""
    partes = [corte.get("comp"), corte.get("larg"), corte.get("esp")]
    return " x ".join(f"{_f(p):g}".replace(".", ",") for p in partes if _f(p))


# ---------------------------------------------------------------------------
# Cortes dos perfis: mudar o comprimento e juntar vários cortes num só (o Paulo, 15-12-2026).
# Ex.: o puxador gola «J» de uma cozinha sai do iMos um corte por módulo, mas corta-se uma
# calha só com a soma. O que se muda fica por cima do iMos, na marca da ferragem:
#   cortes_comp   = {id do corte: comprimento novo (mm)}
#   cortes_grupos = [{"membros": [ids dos cortes], "comp": comprimento total escrito à mão}]
# ---------------------------------------------------------------------------

def id_corte(corte: dict) -> str:
    """O nome de um corte dentro do perfil (artigo e medidas do iMos): não muda quando se
    escreve outro comprimento por cima."""
    return "|".join([str(corte.get("artigo") or "")]
                    + [f"{_f(corte.get(c)):g}" for c in ("comp", "larg", "esp")])


def _texto_comp(valor) -> str:
    return f"{_f(valor):g}".replace(".", ",")


def conta_do_grupo(membros: list[dict]) -> str:
    """«1310 + 2×543 + 520»: de onde vem o comprimento de um corte agrupado."""
    return " + ".join((f"{m['qt']}×" if m["qt"] != 1 else "") + _texto_comp(m["comp"])
                      for m in membros)


def cortes_da_ferragem(g: dict) -> list[dict]:
    """Os cortes de um perfil como se mostram e imprimem: os soltos e os agrupados.

    Corte solto: {id, artigo, comp, comp_imos, larg, esp, qt, editado}.
    Corte agrupado: o mesmo, mais {grupo (n.º, a contar de 0), membros (os cortes soltos que
    o formam), comp_soma (soma de comp × qt dos membros), conta («1310 + 2×543»)}; a qt é 1 e
    o comp é a soma, ou o valor escrito à mão por cima dela."""
    escritos = g.get("cortes_comp") or {}
    soltos = []
    for corte in cortes_por_artigo(g):
        ident = id_corte(corte)
        novo = dict(corte, id=ident, comp_imos=corte["comp"], editado=False)
        if ident in escritos and _f(escritos[ident]) > 0 \
                and _f(escritos[ident]) != _f(corte["comp"]):
            novo["comp"], novo["editado"] = _numero_limpo(escritos[ident]), True
        soltos.append(novo)
    por_id = {c["id"]: c for c in soltos}
    grupo_de: dict[str, int] = {}
    grupos: dict[int, dict] = {}
    for n, grupo in enumerate(g.get("cortes_grupos") or []):
        membros = [por_id[i] for i in dict.fromkeys(grupo.get("membros") or [])
                   if i in por_id and i not in grupo_de]
        if len(membros) < 2:
            continue   # os cortes já não existem no iMos: o grupo desfaz-se sozinho
        soma = _numero_limpo(sum(_f(m["comp"]) * m["qt"] for m in membros))
        escrito = _f(grupo.get("comp"))
        editado = escrito > 0 and escrito != _f(soma)
        artigos = list(dict.fromkeys(m["artigo"] for m in membros if m["artigo"]))
        grupos[n] = {"id": f"grupo:{n}", "grupo": n, "membros": membros,
                     "artigo": ", ".join(artigos), "comp": _numero_limpo(escrito) if editado else soma,
                     "comp_soma": soma, "comp_imos": soma, "larg": membros[0]["larg"],
                     "esp": membros[0]["esp"], "qt": 1, "editado": editado,
                     "conta": conta_do_grupo(membros)}
        for m in membros:
            grupo_de[m["id"]] = n
    resultado, postos = [], set()
    for corte in soltos:
        n = grupo_de.get(corte["id"])
        if n is None:
            resultado.append(corte)
        elif n not in postos:   # o grupo fica onde estava o 1.º dos seus cortes
            postos.add(n)
            resultado.append(grupos[n])
    return resultado


def _numero_limpo(valor):
    """1310.0 → 1310; 611.6 fica 611.6."""
    numero = round(_f(valor), 1)
    return int(numero) if numero == int(numero) else numero


def tem_cortes_mudados(g: dict) -> bool:
    return any(c["editado"] or "grupo" in c or any(m["editado"] for m in c.get("membros", []))
               for c in cortes_da_ferragem(g))


def metros_dos_cortes(g: dict) -> float:
    """Os metros do perfil pelos cortes como estão agora (com o que se mudou à mão)."""
    return round(sum(_f(c["comp"]) * c["qt"] for c in cortes_da_ferragem(g)) / 1000, 3)


def mudar_comp_corte(lista: dict, chave: str, ident: str, comp) -> None:
    """Escreve outro comprimento num corte (``comp`` vazio ou 0 = volta ao do iMos). ``ident``:
    o id de um corte solto, ou «grupo:n» para o total de um corte agrupado."""
    dados = _dados_ferragem(lista, chave)
    valor = _f(avaliar(str(comp))) if str(comp or "").strip() else 0.0
    if str(ident).startswith("grupo:"):
        grupos = [dict(gr) for gr in dados.get("cortes_grupos") or []]
        n = int(str(ident).split(":")[1])
        if 0 <= n < len(grupos):
            if valor > 0:
                grupos[n]["comp"] = valor
            else:
                grupos[n].pop("comp", None)
            dados["cortes_grupos"] = grupos
        return
    _marcar_celula(dados, "cortes_comp", ident, valor if valor > 0 else None)


def agrupar_cortes(lista: dict, chave: str, ids) -> bool:
    """Junta os cortes escolhidos (ids de cortes soltos; os de um grupo passam para o novo)
    num corte só. Precisa de dois ou mais. Devolve se agrupou."""
    ids = list(dict.fromkeys(str(i) for i in ids if not str(i).startswith("grupo:")))
    if len(ids) < 2:
        return False
    dados = _dados_ferragem(lista, chave)
    grupos = []
    for grupo in dados.get("cortes_grupos") or []:
        resto = [i for i in grupo.get("membros") or [] if i not in ids]
        if len(resto) >= 2:
            novo = dict(grupo, membros=resto)
            if len(resto) != len(grupo.get("membros") or []):
                novo.pop("comp", None)   # o total escrito à mão já não é o destes cortes
            grupos.append(novo)
    grupos.append({"membros": ids})
    dados["cortes_grupos"] = grupos
    return True


def desagrupar_cortes(lista: dict, chave: str, ids) -> bool:
    """Desfaz os grupos onde está algum destes cortes (ou o próprio «grupo:n»)."""
    dados = _dados_ferragem(lista, chave)
    grupos = list(dados.get("cortes_grupos") or [])
    alvo = {str(i) for i in ids}
    ficam = [gr for n, gr in enumerate(grupos)
             if f"grupo:{n}" not in alvo and not alvo & set(gr.get("membros") or [])]
    if len(ficam) == len(grupos):
        return False
    if ficam:
        dados["cortes_grupos"] = ficam
    else:
        dados.pop("cortes_grupos", None)
    return True


def eliminar_extra(lista: dict, chave: str) -> bool:
    """Tira de vez uma linha acrescentada à mão (as do iMos só se riscam). Ctrl+Z desfaz."""
    extra = lista.get("ferragens_extra", [])
    antes = len(extra)
    lista["ferragens_extra"] = [e for e in extra if e["chave"] != chave]
    return len(lista["ferragens_extra"]) != antes


def ferragens_da_lista(lista: dict, mostrar_fora: bool = False,
                       mostrar_removidas: bool = False) -> list[dict]:
    """As ferragens do iMos (com o que se mudou na lista por cima) e as acrescentadas à mão.

    Cada linha leva ``editadas`` (campos mudados), ``original`` (o valor do iMos),
    ``artigo_principal`` (o artigo onde entra mais vezes) e ``removida``."""
    marcas = lista.get("ferragens_marcas", {})
    resultado = []
    # Uma linha riscada que tem outra encostada (a trocada, ou uma inserida abaixo dela)
    # continua a servir para a encostada ficar no sítio dela; só sai no fim.
    ancoras = {e.get("junto_de") for e in lista.get("ferragens_extra", []) if e.get("junto_de")}
    for g in lista.get("ferragens_imos", []) + lista.get("ferragens_extra", []):
        if g.get("fora_da_lista") and not mostrar_fora:
            continue
        linha = dict(g)
        linha.setdefault("artigos_qt", {})
        linha.setdefault("preco_imos", 0.0)
        marca = marcas.get(g["chave"], {})
        linha["original"] = {c: g.get(c, "") for c in CAMPOS_FERRAGEM}
        linha["editadas"] = [c for c in CAMPOS_FERRAGEM if c in marca and c != "obs"
                             and not e_extra(g)
                             and str(marca[c]) != str(g.get(c, ""))]
        linha.update(marca)
        linha["qt"] = _f(linha.get("qt"))
        if g.get("tipo") == TIPO_SPP and "qt" not in marca \
                and (marca.get("cortes_comp") or marca.get("cortes_grupos")) \
                and tem_cortes_mudados(linha):
            # Cortes com outro comprimento: os metros do perfil acompanham (salvo Qt à mão).
            linha["qt"] = metros_dos_cortes(linha)
        linha["removida"] = bool(marca.get("removida") or g.get("removida"))
        if linha["removida"] and not mostrar_removidas and g["chave"] not in ancoras:
            continue
        linha["artigo_principal"] = str(marca.get("artigo") or g.get("artigo") or "").strip() \
            or artigo_principal_ferragem(linha)
        linha["avisos"] = avisos_ferragem(linha)
        resultado.append(linha)
    todas = {g["chave"]: g for g in lista.get("ferragens_imos", [])
             + lista.get("ferragens_extra", [])}
    for linha in resultado:
        linha["avisos"] = linha["avisos"] + _avisos_de_troca(linha, todas)
    ordenadas = aplicar_ordem_ferragens(encostar_extras(ordenar_ferragens_da_lista(resultado)),
                                        lista.get("ferragens_ordem"))
    return [g for g in ordenadas if mostrar_removidas or not g["removida"]]


def aplicar_ordem_ferragens(ferragens: list[dict], ordem: dict | None) -> list[dict]:
    """A ordem mudada à mão com as setas (o Paulo, 10-12-2026): em cada tipo, as linhas ficam
    pela ordem guardada (``ferragens_ordem[tipo]`` = chaves). Uma linha nova (que ainda não
    está na ordem guardada) fica logo a seguir à que tinha antes dela na ordem automática."""
    if not ordem:
        return ferragens
    resultado = []
    for tipo in dict.fromkeys(g.get("tipo") for g in ferragens):
        grupo = [g for g in ferragens if g.get("tipo") == tipo]
        posicao = {chave: i for i, chave in enumerate(ordem.get(tipo) or [])}
        if not posicao:
            resultado += grupo
            continue
        final = sorted((g for g in grupo if g["chave"] in posicao),
                       key=lambda g: posicao[g["chave"]])
        anterior = None
        for g in grupo:
            if g["chave"] not in posicao:
                onde = next((i + 1 for i, x in enumerate(final) if x is anterior), 0)
                final.insert(onde, g)
            anterior = g
        resultado += final
    return resultado


def mover_ferragens(lista: dict, chaves, sentido: int, mostrar_fora: bool = False,
                    mostrar_removidas: bool = False) -> bool:
    """Sobe (``sentido`` -1) ou desce (+1) as linhas escolhidas uma posição, dentro do grupo
    delas (Ferragens, Perfis, Comprados, Extra). Salta por cima das linhas que não estão à
    vista. Várias linhas seguidas movem-se em bloco. Devolve se alguma coisa mexeu."""
    escolhidas = set(chaves)
    a_vista = {g["chave"] for g in ferragens_da_lista(lista, mostrar_fora, mostrar_removidas)}
    todas = ferragens_da_lista(lista, True, True)
    ordem = dict(lista.get("ferragens_ordem") or {})
    mexeu = False
    for tipo in dict.fromkeys(g.get("tipo") for g in todas):
        seq = [g["chave"] for g in todas if g.get("tipo") == tipo]
        if not escolhidas & set(seq):
            continue
        mudou = False
        indices = range(len(seq)) if sentido < 0 else range(len(seq) - 1, -1, -1)
        for i in indices:
            if seq[i] not in escolhidas:
                continue
            j = i + sentido
            while 0 <= j < len(seq) and seq[j] not in a_vista:
                j += sentido
            if 0 <= j < len(seq) and seq[j] not in escolhidas:
                seq.insert(j, seq.pop(i))
                mudou = True
        if mudou:
            ordem[tipo] = seq
            mexeu = True
    if mexeu:
        lista["ferragens_ordem"] = ordem
    return mexeu


def repor_ordem_ferragens(lista: dict) -> bool:
    """Volta à ordem automática (conjuntos de jogos de uniões). Devolve se havia ordem à mão."""
    return bool(lista.pop("ferragens_ordem", None))


def e_extra(g: dict) -> bool:
    """Linha acrescentada à mão (não veio do iMos), mesmo quando aparece junto das ferragens."""
    return str(g.get("chave", "")).startswith("extra:")


def encostar_extras(ferragens: list[dict]) -> list[dict]:
    """As linhas inseridas «acima/abaixo» de outra (o Paulo, 01-12-2026) aparecem junto dela,
    no mesmo grupo (Ferragens, Perfis…), no ecrã, no PDF e no Excel. As outras acrescentadas
    ficam no grupo Extra, e também as que perderam a linha de referência."""
    soltas = [g for g in ferragens if not (e_extra(g) and g.get("junto_de"))]
    pendentes = [g for g in ferragens if e_extra(g) and g.get("junto_de")]
    mexeu = True
    while pendentes and mexeu:
        mexeu = False
        for g in list(pendentes):
            pos = next((i for i, x in enumerate(soltas) if x["chave"] == g["junto_de"]), None)
            if pos is None:
                continue
            ancora = soltas[pos]
            g["tipo"] = ancora["tipo"]
            g["fora_da_lista"] = ancora.get("fora_da_lista", False)
            if ancora.get("conjunto_n") is not None:
                g["conjunto_n"] = ancora["conjunto_n"]
            soltas.insert(pos if g.get("lado") == "acima" else pos + 1, g)
            pendentes.remove(g)
            mexeu = True
    return soltas + pendentes


def artigo_principal_ferragem(g: dict) -> str:
    """O artigo onde a ferragem entra mais vezes (para a coluna Artigo não ficar enorme)."""
    contagem = g.get("artigos_qt") or {}
    if contagem:
        maior = max(contagem.values())
        return sorted((a for a, q in contagem.items() if q == maior), key=_chave_natural)[0]
    return (g.get("artigos") or [""])[0]


# ---------------------------------------------------------------------------
# Ordem das ferragens pelos jogos de uniões do iMos (o Paulo, 30-11-2026): a dobradiça ao
# lado do calço, o tic-tac (expulsador + base) junto, a TANDEMBOX com as suas peças e os
# parafusos todos seguidos. Sem IA: as regras vêm dos jogos de uniões de cada ferragem.
# ---------------------------------------------------------------------------

# Peças de fixação: entram em quase todos os jogos; ficam num bloco só, no fim.
_RE_FIXACAO = re.compile(r"^\s*(parafuso|cavilha|bucha|anilha|porca|prego|rebite)", re.I)
# Uma ferragem em mais jogos do que isto é «comum» (ex.: o copo de várias dobradiças): não
# junta conjuntos, só se põe ao pé do jogo onde entra mais vezes.
MAX_JOGOS_PARA_JUNTAR = 3
CONJUNTO_FIXACAO = "Parafusos e fixação"


def _palavras(texto: str) -> set[str]:
    import unicodedata  # noqa: PLC0415

    sem = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode()
    return {p for p in re.split(r"[^a-z0-9]+", sem.lower()) if len(p) > 1}


def _jogo_principal(g: dict) -> str:
    contagem = g.get("jogos_qt") or {}
    jogos = list(g.get("jogos") or [])
    if not jogos:
        return ""
    return max(jogos, key=lambda j: (contagem.get(j, 0), -jogos.index(j)))


def ordenar_ferragens_por_conjunto(ferragens: list[dict]) -> list[dict]:
    """As ferragens (do mesmo tipo) por conjuntos: as que partilham um jogo de uniões ficam
    juntas (com o jogo que liga duas ferragens, ex.: a dobradiça que entra no jogo normal e
    no do tic-tac, os dois jogos fazem um conjunto). Em cada conjunto, primeiro a peça cujo
    nome mais se parece com o do jogo (a dobradiça, a corrediça), depois as outras. Os
    conjuntos ficam pelo nome da peça principal; os parafusos e afins num bloco no fim.

    Cada linha leva ``conjunto`` (o nome) e ``conjunto_n`` (0, 1, 2… pela ordem)."""
    fixacao = [g for g in ferragens if _RE_FIXACAO.match(g.get("descricao", ""))]
    resto = [g for g in ferragens if not _RE_FIXACAO.match(g.get("descricao", ""))]
    # Juntar jogos que partilham ferragens (união de conjuntos, como num mapa de ligações).
    pai: dict[str, str] = {}

    def raiz(j):
        while pai.setdefault(j, j) != j:
            pai[j] = pai[pai[j]]
            j = pai[j]
        return j

    for g in resto:
        jogos = list(g.get("jogos") or [])
        for j in jogos:
            raiz(j)
        if 1 < len(jogos) <= MAX_JOGOS_PARA_JUNTAR:
            for j in jogos[1:]:
                pai[raiz(j)] = raiz(jogos[0])
    conjuntos: dict[str, list[dict]] = {}
    for g in resto:
        principal = _jogo_principal(g)
        chave = raiz(principal) if principal else "\x00" + g.get("chave", g.get("descricao", ""))
        conjuntos.setdefault(chave, []).append(g)

    def parecenca(g, membros) -> int:
        jogos = set()
        for m in membros:
            jogos.update(m.get("jogos") or [])
        nomes = set()
        for j in jogos:
            nomes |= _palavras(j.replace("_", " "))
        return len(_palavras(g.get("descricao", "")) & nomes)

    blocos = []
    for chave, membros in conjuntos.items():
        ordenados = sorted(membros, key=lambda g: (-parecenca(g, membros), -_f(g.get("qt")),
                                                   _chave_natural(g.get("descricao", ""))))
        principal = ordenados[0]
        nome = _jogo_principal(principal) if not chave.startswith("\x00") else ""
        blocos.append((_chave_natural(principal.get("descricao", "")), nome, ordenados))
    blocos.sort(key=lambda b: (b[0], b[1]))
    if fixacao:
        blocos.append(([], CONJUNTO_FIXACAO,
                       sorted(fixacao, key=lambda g: _chave_natural(g.get("descricao", "")))))
    resultado = []
    for n, (_k, nome, membros) in enumerate(blocos):
        for g in membros:
            g["conjunto"] = nome
            g["conjunto_n"] = n
            resultado.append(g)
    return resultado


def ordenar_ferragens_da_lista(ferragens: list[dict]) -> list[dict]:
    """A ordem do separador e do PDF: por tipo (ferragens, perfis, comprados, extras); nas
    ferragens, por conjuntos de jogos de uniões; as «fora da lista» no fim de cada tipo."""
    ordem = {TIPO_FERRAGEM: 0, TIPO_SPP: 1, TIPO_COMPRADO: 2, TIPO_EXTRA: 3}
    resultado = []
    for tipo in sorted({g.get("tipo") for g in ferragens}, key=lambda t: ordem.get(t, 9)):
        do_tipo = [g for g in ferragens if g.get("tipo") == tipo]
        for fora in (False, True):
            grupo = [g for g in do_tipo if bool(g.get("fora_da_lista")) == fora]
            if tipo == TIPO_FERRAGEM:
                grupo = ordenar_ferragens_por_conjunto(grupo)
            resultado += grupo
    return resultado


def ferragens_por_artigo(ferragens: list[dict]) -> list[tuple[str, dict, float]]:
    """(artigo, ferragem, quantidade nesse artigo), por artigo (ordem natural)."""
    linhas = []
    for g in ferragens:
        contagem = dict(g.get("artigos_qt") or {})
        if not contagem and g.get("artigos"):
            contagem = {a: 0 for a in g["artigos"]}
        if not contagem:
            contagem = {"(sem artigo)": g.get("qt", 0)}
        for artigo, qt in contagem.items():
            linhas.append((artigo, g, qt))
    return sorted(linhas, key=lambda x: (_chave_natural(x[0]), x[1].get("descricao", "")))


def mudar_ferragem(lista: dict, chave: str, campo: str, valor) -> None:
    """Escreve um valor numa ferragem: nas do iMos fica por cima (``ferragens_marcas``);
    nas acrescentadas à mão muda a própria linha."""
    destino = _dados_ferragem(lista, chave)
    if campo in ("qt", "preco"):
        # A conta fica guardada à parte, só para o «f» no ecrã (o valor é sempre o resultado).
        conta = str(valor).replace("€", "").strip().lstrip("=").strip()
        _marcar_celula(destino, "contas", campo, conta if e_formula(conta) else None)
    if campo == "qt":
        valor = _f(avaliar(str(valor))) if str(valor).strip() else ""
    elif campo == "preco":
        numero = ler_numero(valor)
        valor = numero if numero is not None and str(valor).strip() else ""
    destino[campo] = valor


def _dados_ferragem(lista: dict, chave: str) -> dict:
    """Onde se escreve o que é desta lista: a própria linha acrescentada, ou a marca por cima
    da ferragem do iMos."""
    for extra in lista.get("ferragens_extra", []):
        if extra["chave"] == chave:
            return extra
    return lista.setdefault("ferragens_marcas", {}).setdefault(chave, {})


def _marcar_celula(dados: dict, nome: str, coluna: str, valor) -> None:
    celulas = {k: v for k, v in (dados.get(nome) or {}).items() if k != coluna}
    if valor:
        celulas[coluna] = valor
    if celulas:
        dados[nome] = celulas
    else:
        dados.pop(nome, None)


def pintar_ferragem(lista: dict, chave: str, coluna: str, cor: str | None) -> None:
    """Cor de preenchimento de uma célula das Ferragens (None = sem cor). Fica na lista e
    continua depois de «Atualizar do iMos», como os outros valores mudados."""
    _marcar_celula(_dados_ferragem(lista, chave), "cores_celulas", coluna, cor)
    if not (lista.get("ferragens_marcas") or {}).get(chave, True):
        lista["ferragens_marcas"].pop(chave)


def repor_ferragem(lista: dict, chave: str) -> None:
    """Volta aos valores do iMos (as Obs. ficam)."""
    marca = (lista.get("ferragens_marcas") or {}).get(chave)
    if marca:
        for campo in CAMPOS_FERRAGEM:
            if campo != "obs":
                marca.pop(campo, None)
        marca.pop("contas", None)
        marca.pop("removida", None)
        marca.pop("cortes_comp", None)
        marca.pop("cortes_grupos", None)


def remover_ferragem(lista: dict, chave: str, remover: bool = True) -> None:
    """Tira (ou volta a pôr) uma ferragem da lista. Nada se apaga: fica marcada."""
    for extra in lista.get("ferragens_extra", []):
        if extra["chave"] == chave:
            extra["removida"] = remover
            return
    lista.setdefault("ferragens_marcas", {}).setdefault(chave, {})["removida"] = remover


def preco_ferragem(g: dict, mp_refs: dict | None = None,
                   phc: dict | None = None) -> tuple[float, str]:
    """Preço por unidade e de onde vem: escrito na lista → Matérias-Primas do Martelo →
    PHC (só custo por UN, por cento ou por metro nos perfis) → iMos (provisório).
    (0, "") = sem preço. Só para dentro (custo da obra): não sai nas exportações."""
    if str(g.get("preco", "") or "").strip() not in ("", "0", "0.0"):
        return _f(g["preco"]), "lista"
    ref = str(g.get("ref_phc", "") or "").strip().upper()
    mp = (mp_refs or {}).get(ref) or (mp_refs or {}).get(g.get("ref_phc", ""))
    if mp and _f(mp.get("preco")) > 0:
        return _f(mp["preco"]), "Matérias-Primas"
    artigo = (phc or {}).get(ref)
    if artigo:
        unidade = str(artigo.get("Unidade") or "").strip().upper()
        base = _f(artigo.get("Preco_Custo")) or _f(artigo.get("Preco_Ultimo"))
        por_metro = unidade in ("ML", "M", "MT")
        if base > 0 and unidade in ("", "UN", "UND", "UNI", "%", "ML", "M", "MT") \
                and por_metro == (g.get("un") == "ml"):
            return (base / 100 if unidade == "%" else base), "PHC"
    if _f(g.get("preco_imos")) > 0:
        return _f(g["preco_imos"]), "iMos (provisório)"
    return 0.0, ""


def acrescentar_extra(lista: dict, ref_phc: str, descricao: str, qt: float, un: str = "UN",
                      obs: str = "", imagem: str = "", fornecedor: str = "",
                      junto_de: str = "", lado: str = "abaixo") -> dict:
    """Linha de ferragens acrescentada à mão. ``junto_de`` (a chave de outra linha) e
    ``lado`` («acima»/«abaixo»): aparece encostada a essa linha (:func:`encostar_extras`)."""
    extra = lista.setdefault("ferragens_extra", [])
    numero = max((int(e["chave"].split(":")[1]) for e in extra), default=0) + 1
    linha = {"chave": f"extra:{numero}", "tipo": TIPO_EXTRA, "ref_phc": ref_phc.strip(),
             "descricao": descricao.strip(), "ref_fornecedor": "", "fornecedor": fornecedor,
             "imagem": imagem, "cor": "", "qt": float(qt), "un": un, "artigos": [],
             "jogos": [], "cortes": [], "fora_da_lista": False, "medidas": "", "obs": obs,
             "artigos_qt": {}, "preco_imos": 0.0, "preco": ""}
    if junto_de:
        linha["junto_de"], linha["lado"] = junto_de, ("acima" if lado == "acima" else "abaixo")
    extra.append(linha)
    return linha


# ---------------------------------------------------------------------------
# Matérias-Primas do Martelo: imagem e orla correspondente de cada material
# ---------------------------------------------------------------------------

def materias_primas_info(session, nomes_materiais, refs_phc) -> tuple[dict, dict]:
    """Do Martelo (def_materias_primas): por nome de material (nome iMos ou descrição) e por
    Ref PHC — imagem, link, orlas correspondentes (0,4 e 1,0), descrição, unidade."""
    from sqlalchemy import or_, select  # noqa: PLC0415

    from app.models.def_materia_prima import DefMateriaPrima  # noqa: PLC0415
    from app.services.system_setting_service import SystemSettingService  # noqa: PLC0415

    pasta = (SystemSettingService(session).obter_valor("pasta_imagens_imos", "") or "").strip()
    nomes = [n for n in nomes_materiais if n]
    refs = [r for r in refs_phc if r]
    por_material, por_ref = {}, {}
    if not nomes and not refs:
        return por_material, por_ref
    condicoes = []
    if nomes:
        condicoes += [DefMateriaPrima.nome_imos.in_(nomes), DefMateriaPrima.descricao.in_(nomes)]
    if refs:
        condicoes.append(DefMateriaPrima.ref_phc.in_(refs))
    for mp in session.execute(select(DefMateriaPrima).where(or_(*condicoes))).scalars():
        info = {
            "descricao": mp.descricao, "ref_phc": mp.ref_phc or "", "link": mp.link or "",
            "unidade": mp.unidade or "", "orla_04": mp.coresp_orla_0_4 or "",
            "orla_10": mp.coresp_orla_1_0 or "",
            "imagem": str(Path(pasta) / mp.imagem_ficheiro) if pasta and mp.imagem_ficheiro else "",
            "fabricante": mp.nome_fabricante or "",
            "preco": float(mp.preco_liquido or mp.preco_tabela or 0),
        }
        for nome in (mp.nome_imos, mp.descricao):
            if nome in nomes:
                por_material.setdefault(nome, info)
        if mp.ref_phc and mp.ref_phc in refs:
            por_ref.setdefault(mp.ref_phc, info)
    return por_material, por_ref


_TERMO_SEGURO = re.compile(r"^[A-Za-z0-9À-ÿ .,_/+\-]{2,40}$")


def termo_seguro(termo: str) -> str:
    """O texto de pesquisa só com letras, números e « .,_/+-» (vai para um LIKE no PHC)."""
    termo = re.sub(r"\s+", " ", str(termo or "")).strip()
    return termo if _TERMO_SEGURO.match(termo) else ""


def termos_de_pesquisa(texto: str) -> list[str]:
    """Os pedaços de uma pesquisa separados por «%» (como nas outras pesquisas do Martelo):
    têm de existir TODOS, por qualquer ordem. Só ficam os que são seguros para o PHC."""
    termos = []
    for pedaco in str(texto or "").split("%"):
        limpo = termo_seguro(pedaco)
        if limpo and limpo.lower() not in (t.lower() for t in termos):
            termos.append(limpo)
    return termos[:8]


def sql_catalogo_phc(termos: list[str], limite: int = 60) -> str:
    """O SELECT do catálogo no PHC: cada pedaço tem de estar na Ref ou na descrição, sem
    olhar a acentos nem a maiúsculas (RODAPE = RODAPÉ, CORREDICA = CORREDIÇA)."""
    condicoes = []
    for termo in termos:
        texto = termo.replace("'", "''").replace("[", "[[]").replace("%", "[%]").replace("_", "[_]")
        condicoes.append(f"(ref LIKE '{texto}%' OR design COLLATE Latin1_General_CI_AI "
                         f"LIKE '%{texto}%')")
    # Os mesmos campos que as Matérias-Primas já leem do PHC (phc_materiais_service).
    return (f"SELECT TOP {int(limite)} ref AS Ref, design AS Descricao, unidade AS Unidade, "
            "epcusto AS Preco, forref AS Ref_Fornecedor, fornecedor AS Fornecedor, "
            "u_altura AS Altura, u_largura AS Largura, u_espess AS Espessura "
            "FROM ST WITH (NOLOCK) WHERE inactivo = 0 AND "
            + " AND ".join(condicoes) + " ORDER BY ref")


def procurar_catalogo(session, termo: str, limite: int = 60) -> list[dict]:
    """Ferragens/materiais para acrescentar à mão: Matérias-Primas do Martelo e o PHC (ST, só
    SELECT). Cada resultado: origem, ref_phc, descricao, un, preco. O texto pode ter vários
    pedaços separados por «%» (o Paulo, 19-12-2026): têm de existir todos."""
    from sqlalchemy import and_, or_, select  # noqa: PLC0415

    from app.models.def_materia_prima import DefMateriaPrima  # noqa: PLC0415

    termos = termos_de_pesquisa(termo)
    if not termos:
        return []
    resultado, vistas = [], set()
    consulta = select(DefMateriaPrima).where(and_(*[or_(
        DefMateriaPrima.ref_phc.ilike(f"%{t}%"), DefMateriaPrima.descricao.ilike(f"%{t}%"),
    ) for t in termos])).limit(limite)
    for mp in session.execute(consulta).scalars():
        resultado.append({"origem": "Matérias-Primas", "ref_phc": mp.ref_phc or "",
                          "descricao": mp.descricao or "", "un": mp.unidade or "UN",
                          "preco": float(mp.preco_liquido or mp.preco_tabela or 0),
                          "cor": mp.cor or "", "comp": _medida(mp.comprimento),
                          "larg": _medida(mp.largura), "esp": _medida(mp.espessura),
                          "fornecedor": mp.fornecedor or "",
                          "ref_fornecedor": mp.referencia_fornecedor or "",
                          "link": mp.link or ""})
        vistas.add((mp.ref_phc or "").upper())
    try:
        from app.services.phc_sql import (  # noqa: PLC0415
            assert_select_only, build_connection_string, load_phc_config, run_select,
        )

        sql = sql_catalogo_phc(termos, limite)
        assert_select_only(sql)
        for linha in run_select(build_connection_string(load_phc_config(session)), sql):
            ref = str(linha.get("Ref") or "").strip()
            if ref.upper() in vistas:
                continue
            resultado.append({"origem": "PHC", "ref_phc": ref,
                              "descricao": str(linha.get("Descricao") or "").strip(),
                              "un": str(linha.get("Unidade") or "").strip() or "UN",
                              "preco": _f(linha.get("Preco")),
                              "ref_fornecedor": str(linha.get("Ref_Fornecedor") or "").strip(),
                              "fornecedor": str(linha.get("Fornecedor") or "").strip(),
                              "comp": _medida(linha.get("Altura")),
                              "larg": _medida(linha.get("Largura")),
                              "esp": _medida(linha.get("Espessura"))})
    except Exception:  # sem PHC: só as Matérias-Primas
        pass
    return resultado


def _medida(valor) -> str:
    numero = _f(valor)
    return _num(str(numero)) if numero else ""


# ---------------------------------------------------------------------------
# Trocar uma ferragem por outra equivalente (o Paulo, 19-12-2026). Ex.: do iMos vem o canto
# de rodapé branco e a obra leva o preto: em vez de refazer no iMos, escolhe-se no PHC o
# artigo igual noutra cor. A linha antiga fica riscada (vê-se em «mostrar removidas») e a
# nova entra no lugar dela, com a mesma quantidade, artigo e cortes.
# ---------------------------------------------------------------------------

# Palavras de cor/acabamento: saem da pesquisa (procura-se o mesmo artigo noutra cor).
PALAVRAS_DE_COR = frozenset("""
    branco branca brancos preto preta pretos cinza cinzento cinzenta antracite aluminio alum
    alumin inox cromado cromada niquel nickel nickle niquelado onix onyx dourado dourada ouro
    bronze cobre castanho castanha bege creme silver prata prateado galvanizado zincado zinc
    anodizado anodizada escovado escovada mate brilho lacado lacada natural nat grafite titanio
    champanhe champagne latao verde azul vermelho amarelo transparente fume bl ga cz pr
""".split())
# Palavras que não dizem nada sobre o artigo.
_PALAVRAS_VAZIAS = frozenset("de da do das dos com para por em ao na no mm kg un cor".split())


def _sem_acentos(texto: str) -> str:
    import unicodedata  # noqa: PLC0415

    return unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode()


def palavras_ferragem(texto: str) -> list[str]:
    """As palavras de uma descrição, sem acentos, em minúsculas e pela ordem: «450MM» fica
    «450» e «H_120» fica «h120», para descrições escritas de maneiras diferentes baterem."""
    sem = re.sub(r"(?<=[a-z])_(?=\d)", "", _sem_acentos(re.sub(r"[º°ª]", " ", str(texto or ""))).lower())
    # «SEM ALUMINIO» é uma palavra só (e não é a cor alumínio): distingue artigos diferentes.
    sem = re.sub(r"\bsem[\s_]+(?=[a-z0-9])", "sem", sem)
    palavras = []
    for palavra in re.split(r"[^a-z0-9]+", sem):
        palavra = re.sub(r"^(\d+)(mm|m|kg)$", r"\1", palavra)
        if palavra and palavra not in palavras:
            palavras.append(palavra)
    return palavras


def cor_na_descricao(descricao: str) -> str:
    """As palavras de cor que a descrição traz («CANTO RODAPE 90º PRETO H120» → «PRETO»)."""
    return " ".join(p.upper() for p in palavras_ferragem(descricao) if p in PALAVRAS_DE_COR)


def texto_para_equivalentes(descricao: str, cor: str = "") -> str:
    """O texto com que se abre a pesquisa de equivalentes: a descrição da linha sem a cor
    nem palavras soltas, com os pedaços separados por «%» («canto%rodape%h120»)."""
    fora = PALAVRAS_DE_COR | _PALAVRAS_VAZIAS | set(palavras_ferragem(cor))
    palavras = [p for p in palavras_ferragem(descricao)
                if p not in fora and (len(p) > 1 or p.isdigit())]
    return "%".join(palavras[:7])


def semelhanca_ferragens(alvo: dict, candidato: dict) -> float:
    """De 0 a 1: quanto um artigo do catálogo se parece com a linha (sem contar a cor). As
    medidas (palavras com números) pesam o dobro; palavras a mais no candidato («SEM
    ALUMINIO», «FLEXIVEL») descontam; o mesmo fornecedor ou ref do fornecedor ajudam."""
    cor_alvo = set(palavras_ferragem(alvo.get("cor", "")))
    fora = PALAVRAS_DE_COR | _PALAVRAS_VAZIAS | cor_alvo
    do_alvo = [p for p in palavras_ferragem(alvo.get("descricao", "")) if p not in fora]
    do_candidato = [p for p in palavras_ferragem(candidato.get("descricao", "")) if p not in fora]
    if not do_alvo:
        return 0.0

    def peso(palavra: str) -> float:
        return 2.0 if any(c.isdigit() for c in palavra) else 1.0

    total = sum(peso(p) for p in do_alvo)
    comuns = sum(peso(p) for p in do_alvo if p in do_candidato)
    a_mais = sum(2 if p.startswith("sem") else 1 for p in do_candidato if p not in do_alvo)
    nota = comuns / total - 0.06 * a_mais
    forn_alvo = palavras_ferragem(alvo.get("fornecedor", ""))[:1]
    if forn_alvo and forn_alvo[0] in palavras_ferragem(candidato.get("fornecedor", "")):
        nota += 0.05
    ref_forn = str(alvo.get("ref_fornecedor") or "").strip().upper()
    if ref_forn and ref_forn == str(candidato.get("ref_fornecedor") or "").strip().upper():
        nota += 0.2
    return max(0.0, min(1.0, nota))


def ordenar_equivalentes(alvo: dict, resultados: list[dict],
                         ja_usadas: dict[str, int] | None = None) -> list[dict]:
    """Os resultados do catálogo do mais parecido para o menos. Cada um leva ``semelhanca``
    (0–1), ``cor_lida`` (a cor que a descrição diz), ``atual`` (é a Ref da própria linha) e
    ``usada`` (quantas vezes já foi escolhida como equivalente desta, por qualquer colega):
    as já usadas ficam no cimo."""
    ja_usadas = ja_usadas or {}
    ref_alvo = str(alvo.get("ref_phc") or "").strip().upper()
    ordenados = []
    for r in resultados:
        ref = str(r.get("ref_phc") or "").strip().upper()
        ordenados.append(dict(r, semelhanca=round(semelhanca_ferragens(alvo, r), 3),
                              cor_lida=str(r.get("cor") or "").strip().upper()
                              or cor_na_descricao(r.get("descricao", "")),
                              atual=bool(ref) and ref == ref_alvo,
                              usada=int(ja_usadas.get(ref, 0)) if ref else 0))
    return sorted(ordenados, key=lambda r: (-r["usada"], -r["semelhanca"],
                                            str(r.get("descricao", ""))))


def trocar_ferragem(lista: dict, g: dict, escolhido: dict, qt: float | None = None) -> dict:
    """Troca a linha ``g`` (de :func:`ferragens_da_lista`) pelo artigo ``escolhido`` do
    catálogo. A antiga fica riscada com ``trocada_por``; a nova entra logo abaixo dela (fica
    no mesmo grupo) com a quantidade, o artigo, os cortes e as notas, e guarda em
    ``trocada_de`` o que veio do iMos, quem trocou e quando. Devolve a linha nova."""
    un = g.get("un") or "UN"
    nova = acrescentar_extra(
        lista, str(escolhido.get("ref_phc") or ""), str(escolhido.get("descricao") or ""),
        _f(qt) if qt is not None and _f(qt) > 0 else _f(g.get("qt")) or 1.0, un,
        obs=str(g.get("obs") or ""), fornecedor=str(escolhido.get("fornecedor") or ""),
        junto_de=g["chave"], lado="abaixo")
    nova["cor"] = str(escolhido.get("cor") or "").strip() \
        or cor_na_descricao(escolhido.get("descricao", ""))
    nova["ref_fornecedor"] = str(escolhido.get("ref_fornecedor") or "")
    nova["medidas"] = g.get("medidas", "")
    # A imagem da linha antiga continua (o Paulo, 19-12-2026): mesmo com a cor errada, é
    # melhor uma imagem do que só texto. Se as Matérias-Primas tiverem a do artigo novo, é
    # essa que se vê (quem escolhe é a janela).
    nova["imagem"] = g.get("imagem", "")
    if g.get("imagem_lista"):
        nova["imagem_lista"] = g["imagem_lista"]
    if str(g.get("cortes_texto") or "").strip():
        nova["cortes_texto"] = g["cortes_texto"]
    if g.get("artigo_principal") or g.get("artigo"):
        nova["artigo"] = g.get("artigo") or g.get("artigo_principal")
    # O que a linha tinha do iMos e continua a valer: em que artigos entra, jogos e cortes.
    for campo in ("artigos", "artigos_qt", "jogos", "jogos_qt", "cortes", "cortes_det",
                  "cortes_comp", "cortes_grupos"):
        if g.get(campo):
            nova[campo] = copy.deepcopy(g[campo])
    nova["trocada_de"] = {
        "chave": g["chave"], "ref_phc": g.get("ref_phc", ""), "descricao": g.get("descricao", ""),
        "cor": g.get("cor", ""), "qt": _f(g.get("qt")), "un": un,
        "ref_fornecedor": g.get("ref_fornecedor", ""),
        "un_catalogo": str(escolhido.get("un") or ""),
        "quem": utilizador_atual(), "quando": _agora(),
    }
    antiga = _dados_ferragem(lista, g["chave"])
    antiga["removida"] = True
    antiga["trocada_por"] = nova["chave"]
    return nova


def desfazer_troca(lista: dict, chave_nova: str) -> str:
    """Desfaz uma troca: tira a linha nova e recupera a que estava riscada. Devolve a chave
    da linha recuperada ("" se esta linha não veio de uma troca)."""
    nova = next((e for e in lista.get("ferragens_extra", []) if e["chave"] == chave_nova), None)
    origem = (nova or {}).get("trocada_de") or {}
    if not origem.get("chave"):
        return ""
    eliminar_extra(lista, chave_nova)
    antiga = _dados_ferragem(lista, origem["chave"])
    antiga.pop("removida", None)
    antiga.pop("trocada_por", None)
    if not antiga and origem["chave"] in (lista.get("ferragens_marcas") or {}):
        lista["ferragens_marcas"].pop(origem["chave"])
    return origem["chave"]


def texto_troca(g: dict) -> str:
    """«Trocada por Paulo em …: veio do iMos como FF04035 «Canto…» (ALUMINIO)», ou ""."""
    origem = g.get("trocada_de") or {}
    if not origem:
        return ""
    cor = f" ({origem['cor']})" if origem.get("cor") else ""
    return (f"Trocada por {origem.get('quem') or '?'} em {origem.get('quando') or '?'}: estava "
            f"{origem.get('ref_phc') or 'sem Ref PHC'} «{origem.get('descricao', '')}»{cor}.")


def _avisos_de_troca(linha: dict, todas: dict[str, dict]) -> list[str]:
    """A linha trocada não acompanha sozinha o iMos: avisa quando a original desapareceu
    (alguém a corrigiu no iMos) ou passou a ter outra quantidade."""
    origem = linha.get("trocada_de") or {}
    if not origem:
        return []
    antiga = todas.get(origem.get("chave", ""))
    if antiga is None:
        return ["troca: a linha original já não vem do iMos (confirmar se esta ainda é precisa)"]
    if not e_extra(antiga) and abs(_f(antiga.get("qt")) - _f(origem.get("qt"))) > 1e-6:
        return [f"troca: no iMos a quantidade passou de {_f(origem.get('qt')):g} para "
                f"{_f(antiga.get('qt')):g}"]
    return []


# Equivalências aprendidas: cada troca fica registada num ficheiro de todos (ao lado da lista
# geral), para da vez seguinte os artigos já escolhidos aparecerem no cimo, a qualquer colega.
FICHEIRO_EQUIVALENCIAS = "EQUIVALENCIAS_FERRAGENS.json"


def ficheiro_equivalencias(pasta_imagens: Path | str) -> Path:
    return Path(pasta_imagens) / PASTA_LISTA_GERAL / FICHEIRO_EQUIVALENCIAS


def chave_equivalencia(g: dict) -> str:
    """A Ref PHC (quando é uma Ref a sério) ou, sem ela, a descrição sem cor."""
    ref = str(g.get("ref_phc") or "").strip().upper()
    if ref and not avisos_ferragem({"tipo": TIPO_FERRAGEM, "ref_phc": ref}):
        return ref
    return "desc:" + texto_para_equivalentes(g.get("descricao", ""), g.get("cor", ""))


def ler_equivalencias(caminho: Path) -> list[dict]:
    """[{a, b, desc_a, desc_b, n, quem, quando}]; sem ficheiro (ou estragado), vazia."""
    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return _pares_de(dados)


def _pares_de(dados) -> list[dict]:
    pares = dados.get("pares") if isinstance(dados, dict) else None
    return [p for p in (pares or []) if isinstance(p, dict) and p.get("a") and p.get("b")]


def registar_equivalencia(caminho: Path, de: dict, para: dict) -> bool | None:
    """Regista (ou conta mais uma vez) que ``para`` foi escolhido como equivalente de
    ``de``. Devolve None quando não há o que registar e False quando o ficheiro existe mas
    não se conseguiu ler, ou a pasta não deixa escrever (nesses casos nada é gravado)."""
    a, b = chave_equivalencia(de), str(para.get("ref_phc") or "").strip().upper()
    if not b or a in ("", "desc:") or a == b:
        return None
    caminho = Path(caminho)
    pares = []
    if caminho.exists():
        # Existe mas não se conseguiu ler (rede, antivírus, outro PC a gravar): NÃO é «vazio».
        # Gravar agora apagava as equivalências de todos os colegas.
        try:
            pares = _pares_de(json.loads(caminho.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            return False
    par = next((p for p in pares if {p["a"], p["b"]} == {a, b}), None)
    if par is None:
        par = {"a": a, "b": b, "desc_a": de.get("descricao", ""),
               "desc_b": para.get("descricao", ""), "n": 0}
        pares.append(par)
    par["n"] = int(par.get("n") or 0) + 1
    par["quem"], par["quando"] = utilizador_atual(), _agora()
    try:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        gravar_texto_atomico(caminho, json.dumps({"pares": pares}, ensure_ascii=False, indent=1))
    except OSError:
        return False
    return True


def equivalentes_usadas(pares: list[dict], g: dict) -> dict[str, int]:
    """{Ref PHC: vezes} dos artigos já ligados a esta linha, também por intermédio de outro
    (se A↔B e B↔C, quem tem o A vê o B e o C)."""
    inicio = chave_equivalencia(g)
    vizinhos: dict[str, dict[str, int]] = {}
    for p in pares:
        n = int(p.get("n") or 1)
        vizinhos.setdefault(p["a"], {})[p["b"]] = n
        vizinhos.setdefault(p["b"], {})[p["a"]] = n
    usadas: dict[str, int] = {}
    por_ver, vistos = [inicio], {inicio}
    while por_ver:
        atual = por_ver.pop()
        for outro, n in vizinhos.get(atual, {}).items():
            if outro in vistos:
                continue
            vistos.add(outro)
            por_ver.append(outro)
            if not outro.startswith("desc:"):
                usadas[outro] = max(usadas.get(outro, 0), n)
    return usadas


# ---------------------------------------------------------------------------
# As minhas listas de ferragens (o Paulo, 01-12-2026): mais colunas, PHC, listas dos colegas
# ---------------------------------------------------------------------------

# Campos de uma linha das minhas listas. Só os que a lista de ferragens da obra tem é que
# passam para a obra (ver :func:`extra_da_minha_lista`).
CAMPOS_MINHA_LISTA: tuple[str, ...] = (
    "imagem", "descricao", "ref_phc", "qt", "un", "cor", "comp", "larg", "esp", "material",
    "fornecedor", "ref_fornecedor", "preco", "link", "obs", "origem",
)
# De onde vem uma linha cuja Ref PHC não se pode mudar (a descrição pode).
ORIGENS_COM_REF_FIXA = ("PHC", "Matérias-Primas")


def linha_minha_lista(dados: dict | None = None) -> dict:
    """Uma linha das minhas listas com todos os campos (os que faltam ficam vazios)."""
    dados = dict(dados or {})
    linha = {c: dados.get(c, "") for c in CAMPOS_MINHA_LISTA}
    linha["qt"] = _f(dados.get("qt")) or 1.0
    linha["un"] = str(dados.get("un") or "UN")
    preco = _f(dados.get("preco"))
    linha["preco"] = preco if preco else ""
    if dados.get("origem_lista"):
        linha["origem_lista"] = dados["origem_lista"]
    return linha


def linha_do_catalogo(resultado: dict) -> dict:
    """Um resultado do catálogo (PHC / Matérias-Primas) como linha das minhas listas."""
    linha = linha_minha_lista(resultado)
    if not linha["ref_phc"]:
        linha["origem"] = ""  # sem Ref, nada a proteger
    return linha


def ref_fixa(linha: dict) -> bool:
    """A Ref PHC veio do PHC (ou das Matérias-Primas): não se edita (é ela que conta para o
    PHC); a descrição pode mudar, porque as do PHC nem sempre são claras."""
    return bool(str(linha.get("ref_phc") or "").strip()) \
        and linha.get("origem") in ORIGENS_COM_REF_FIXA


def texto_medidas(linha: dict) -> str:
    partes = [str(linha.get(c) or "").strip() for c in ("comp", "larg", "esp")]
    return " x ".join(p for p in partes if p) if any(partes) else ""


def extra_da_minha_lista(lista: dict, m: dict, junto_de: str = "") -> dict:
    """Põe uma linha das minhas listas na obra. Só passam as colunas que a lista de ferragens
    da obra tem (Ref, descrição, Qt, UN, cor, fornecedor, ref fornecedor, preço, medidas,
    notas); material e endereço web ficam só na minha lista."""
    nova = acrescentar_extra(lista, m.get("ref_phc", ""), m.get("descricao") or "(sem descrição)",
                             _f(m.get("qt")) or 1, m.get("un") or "UN", obs=m.get("obs", ""),
                             fornecedor=m.get("fornecedor", ""), junto_de=junto_de)
    nova["cor"] = m.get("cor", "")
    nova["ref_fornecedor"] = m.get("ref_fornecedor", "")
    nova["medidas"] = texto_medidas(m)
    if _f(m.get("preco")):
        nova["preco"] = _f(m.get("preco"))
    return nova


def listas_ferragens_dos_colegas(session, excepto_user_id=None) -> dict[str, dict[str, list]]:
    """As listas de ferragens de cada utilizador ({nome: {lista: [linhas]}}), para importar
    linhas para as minhas. Só leitura; o próprio fica de fora."""
    from sqlalchemy import select  # noqa: PLC0415

    from app.models.user import User  # noqa: PLC0415
    from app.models.user_pref import UserPref  # noqa: PLC0415

    excepto = excepto_user_id if excepto_user_id is not None else _id_utilizador()
    nomes = {u.id: (u.nome or u.username) for u in session.execute(select(User)).scalars()}
    resultado: dict[str, dict[str, list]] = {}
    for user_id, valor in session.execute(
            select(UserPref.user_id, UserPref.valor).where(UserPref.chave == CHAVE_PREFERENCIAS)):
        if excepto is not None and user_id == excepto:
            continue
        try:
            listas = (json.loads(valor or "{}") or {}).get("listas_ferragens") or {}
        except (ValueError, AttributeError):
            continue
        listas = {n: l for n, l in listas.items() if isinstance(l, list) and l}
        if listas:
            resultado[nomes.get(user_id, f"utilizador {user_id}")] = listas
    return resultado


# ---------------------------------------------------------------------------
# Lista geral de ferragens (o Paulo, 15-12-2026): uma só, de todos. Todos a veem, mudam e
# importam dela para as suas listas ou diretamente para a obra. Fica num ficheiro na pasta
# partilhada das imagens das listas (os utilizadores normais não escrevem nas
# system_settings), com trinco: um a editar de cada vez, os outros só veem e importam.
# ---------------------------------------------------------------------------

PASTA_LISTA_GERAL = "_LISTA_GERAL"
FICHEIRO_LISTA_GERAL = "LISTA_GERAL_FERRAGENS.json"


def ficheiro_lista_geral(pasta_imagens: Path | str) -> Path:
    return Path(pasta_imagens) / PASTA_LISTA_GERAL / FICHEIRO_LISTA_GERAL


def ler_lista_geral(caminho: Path) -> dict:
    """{"listas": {pasta: [linhas]}, "gravada_em", "gravada_por"}; sem ficheiro, vazia."""
    caminho = Path(caminho)
    dados: dict = {}
    if caminho.is_file():
        dados = json.loads(caminho.read_text(encoding="utf-8")) or {}
    _MARCAS[str(caminho)] = _marca(dados)
    listas = dados.get("listas") if isinstance(dados, dict) else None
    limpas = {str(nome): [linha_minha_lista(l) for l in linhas if isinstance(l, dict)]
              for nome, linhas in (listas or {}).items() if isinstance(linhas, list)}
    return {"listas": limpas, "gravada_em": str(dados.get("gravada_em", "") or ""),
            "gravada_por": str(dados.get("gravada_por", "") or "")}


def gravar_lista_geral(caminho: Path, listas: dict) -> Path:
    """Grava a lista geral (num temporário e depois troca). A versão anterior fica em
    ``_ARQUIVO`` (uma cópia por dia: a primeira gravação do dia guarda como estava de manhã).
    Nada é apagado."""
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    _recusar_se_mudou(caminho)
    if caminho.is_file():
        arquivo = caminho.parent / "_ARQUIVO"
        arquivo.mkdir(exist_ok=True)
        copia = arquivo / f"{caminho.stem}_{datetime.now():%Y%m%d}.json"
        if not copia.exists():
            copia.write_bytes(caminho.read_bytes())
    dados = {"listas": listas, "gravada_em": _agora(), "gravada_por": utilizador_atual()}
    gravar_texto_atomico(caminho, json.dumps(dados, ensure_ascii=False, indent=1))
    _depois_de_gravar(caminho, dados)
    return caminho


def artigos_phc(session, refs) -> dict[str, dict]:
    """Descrição, unidade e preço de custo do PHC para estas Ref PHC (só SELECT). Sem PHC: {}."""
    try:
        from app.services.custo_ferragens_service import ler_precos_phc  # noqa: PLC0415

        return ler_precos_phc(session, refs)
    except Exception:
        return {}


# ---------------------------------------------------------------------------
# Lacagem: cabeçalho para o fornecedor (como a folha Lacagem do Excel)
# ---------------------------------------------------------------------------

CAMPOS_LACAGEM: tuple[tuple[str, str], ...] = (
    ("fornecedor", "Fornecedor (acabamento)"), ("tipo", "Tipo (lacado, verniz…)"),
    ("acabamento", "Acabamento (brilho, mate…)"), ("cor", "Cor (ou RAL / Ref.)"),
    ("enc_fornecedor", "Enc. fornecedor"), ("data_envio", "Data de envio ao fornecedor"),
    ("prazo", "Prazo de conclusão do fornecedor"), ("observacoes", "Observações"),
)


def pecas_para_lacar(lista: dict) -> list[dict]:
    """As peças que vão no PDF do fornecedor: as que têm Tipo_Lacagem."""
    return [l for l in candidatas_lacagem(lista) if str(l["v"].get("Tipo_Lacagem", "")).strip()]


# ---------------------------------------------------------------------------
# Linha do tempo das fases (protótipo, doc 39 §4.0)
# ---------------------------------------------------------------------------

FASES: tuple[tuple[str, str], ...] = (
    ("importar", "Importar do iMos"), ("verificar", "Verificar"),
    ("preparar", "Preparar peças"), ("colagens", "Colagens"), ("lacagens", "Lacagens"),
    ("orlas", "Orlas"), ("ferragens", "Ferragens"), ("artigo", "Por artigo"),
    ("cutrite", "Enviar Cut-Rite"), ("exportar", "Exportar"), ("custo", "Custo da obra"),
    ("fechar", "Fechar a lista"),
)
ESTADOS_FASE = {"por": "por fazer", "curso": "em curso", "feita": "feita",
                "saltada": "saltada", "desat": "desatualizada"}


def marcar_fase(lista: dict, fase: str, estado: str, motivo: str = "") -> None:
    fases = lista.setdefault("fases", {})
    fases[fase] = {"estado": estado, "quem": utilizador_atual(), "quando": _agora(),
                   "motivo": motivo}
    nome = dict(FASES).get(fase, fase)
    lista.setdefault("historico", []).append({
        "quando": _agora(), "quem": utilizador_atual(),
        "o_que": f"Fase «{nome}»: {ESTADOS_FASE.get(estado, estado)}"
                 + (f" ({motivo})" if motivo else ""),
    })


def fases_para_marcar_no_cutrite(lista: dict) -> list[tuple[str, str, bool, bool]]:
    """As fases a mostrar depois de enviar para o Cut-Rite: (código, nome, marcada, já feita).

    Uma obra que vai para corte está preparada: as fases até «Enviar Cut-Rite» vêm marcadas.
    «Exportar» fica por marcar; o Custo da obra e «Fechar a lista» só se fecham quando a obra
    está produzida e entregue (arquivada) — o Paulo, 05-12-2026.
    """
    resultado = []
    ate = [codigo for codigo, _nome in FASES].index("cutrite")
    for n, (codigo, nome) in enumerate(FASES):
        if codigo in ("custo", "fechar"):
            continue
        feita = estado_fase(lista, codigo)["estado"] in ("feita", "saltada")
        resultado.append((codigo, nome, feita or n <= ate, feita))
    return resultado


def estado_fase(lista: dict, fase: str) -> dict:
    estado = dict(lista.get("fases", {}).get(fase) or {})
    if fase == "importar" and not estado:
        estado = {"estado": "feita", "quem": "", "quando": lista.get("importada_em", "")}
    estado.setdefault("estado", "por")
    return estado


# ---------------------------------------------------------------------------
# Colagens
# ---------------------------------------------------------------------------

ENCOSTOS = ("C1", "C2", "L1", "L2", "CENTRO")
ENCOSTO_TEXTO = {
    "C1": "encostada ao comprimento C1 (em baixo)",
    "C2": "encostada ao comprimento C2 (em cima)",
    "L1": "encostada à largura L1 (à esquerda)",
    "L2": "encostada à largura L2 (à direita)",
    "CENTRO": "ao centro",
}


@dataclass
class PecaColagem:
    id_linha: int
    descricao: str
    comp: float
    larg: float
    esp: float
    qt_no_conjunto: int
    linha: dict
    base: bool = False
    encosto: str = "C1"
    desvio: float = 0.0
    rodar: bool = False
    # Onde fica no desenho (mm, origem no canto de baixo à esquerda da base).
    x: float = 0.0
    y: float = 0.0
    w: float = 0.0
    h: float = 0.0


@dataclass
class Conjunto:
    codigo: str
    pecas: list[PecaColagem]
    n_conjuntos: float
    avisos: list[str] = field(default_factory=list)
    orlas: tuple[str, ...] = ()       # orlas depois de colar (O4L, OC2, OL1, OR…)
    cnc_inicio: bool = False
    cnc_fim: bool = False

    @property
    def esp_total(self) -> float:
        return sum(p.esp * p.qt_no_conjunto for p in self.pecas)

    @property
    def lados_orla(self) -> set[str]:
        """Os lados da peça base que levam orla depois de colar (C1, C2, L1, L2, R)."""
        lados: set[str] = set()
        for orla in self.orlas:
            lados |= {"O4L": {"C1", "C2", "L1", "L2"}, "OC2": {"C1", "C2"}, "OC1": {"C1"},
                      "OL2": {"L1", "L2"}, "OL1": {"L1"}, "OR": {"R"}}.get(orla, set())
        return lados

    @property
    def orla_depois(self) -> str:
        """A orla que se põe depois de colar: «Orla depois de colar: X» nas Notas, ou a 1.ª
        orla das peças do conjunto (como o ResumoOrlas do Excel)."""
        for p in self.pecas:
            achado = re.search(r"orla depois de colar\s*:\s*(\S+)",
                               str(p.linha["v"].get("Notas", "")), re.I)
            if achado:
                return achado.group(1)
        for p in sorted(self.pecas, key=lambda p: not p.base):
            for coluna in COLUNAS_ORLA:
                orla = str(p.linha["v"].get(coluna, "") or "").strip()
                if orla and familia_orla(orla):
                    return orla
        return ""


    @property
    def base(self) -> PecaColagem:
        return next(p for p in self.pecas if p.base)

    @property
    def iguais(self) -> bool:
        b = self.base
        return all(abs(p.comp - b.comp) < 0.5 and abs(p.larg - b.larg) < 0.5 for p in self.pecas)

NOMES_ORLA_COLAR = {"O4L": "nos 4 lados", "OC2": "nos 2 comprimentos (C1 e C2)",
                    "OC1": "em 1 comprimento (C1)", "OL2": "nas 2 larguras (L1 e L2)",
                    "OL1": "em 1 largura (L1)", "OR": "no raio / meia-lua"}


def passos_colagem(conjunto: "Conjunto") -> list[str]:
    """Os passos para o operador, pela ordem: CNC antes, colar, orla, CNC depois."""
    passos = []
    if conjunto.cnc_inicio:
        passos.append("CNC antes de colar (as peças passam na CNC soltas).")
    ids = " + ".join(f"ID {p.id_linha}" + (f" ×{p.qt_no_conjunto}" if p.qt_no_conjunto > 1 else "")
                     for p in conjunto.pecas)
    espessuras = " + ".join(f"{p.esp:g}" for p in conjunto.pecas for _ in range(p.qt_no_conjunto))
    passos.append(f"Colar {ids}: espessura final {conjunto.esp_total:g} mm ({espessuras}).")
    base = conjunto.base.linha["v"]
    mais_c, mais_l = _f(base.get("+Comp")), _f(base.get("+Larg"))
    if mais_c or mais_l:
        passos.append(f"Corte com sobremedida: +{mais_c:g} no comprimento e +{mais_l:g} na largura "
                      "(a tracejado no desenho); acertar depois de colar.")
    if conjunto.orlas:
        lados = ", ".join(NOMES_ORLA_COLAR.get(o, o) for o in conjunto.orlas)
        orla = conjunto.orla_depois
        passos.append(f"Orla DEPOIS de colar {lados}" + (f": {orla}." if orla else
                                                          " (orla por escolher: escreva nas Notas "
                                                          "«Orla depois de colar: …»)."))
    if conjunto.cnc_fim:
        passos.append("CNC depois de colar (o conjunto colado passa na CNC).")
    return [f"{i}. {p}" for i, p in enumerate(passos, start=1)]



def _f(texto) -> float:
    try:
        return float(str(texto).replace(",", "."))
    except (TypeError, ValueError):
        return 0.0


def encosto_sugerido(base: PecaColagem, peca: PecaColagem) -> tuple[str, bool]:
    """Onde encostar uma peça mais pequena: ao lado da base com a mesma medida."""
    if abs(peca.comp - base.comp) < 0.5:
        return "C1", False
    if abs(peca.larg - base.larg) < 0.5:
        return "L1", False
    if abs(peca.comp - base.larg) < 0.5:
        return "L1", True
    if abs(peca.larg - base.comp) < 0.5:
        return "C1", True
    return "C1", False


def posicionar(base: PecaColagem, peca: PecaColagem) -> None:
    w, h = (peca.larg, peca.comp) if peca.rodar else (peca.comp, peca.larg)
    peca.w, peca.h = w, h
    bc, bl, d = base.comp, base.larg, peca.desvio
    if peca.encosto == "C1":
        peca.x, peca.y = d, 0.0
    elif peca.encosto == "C2":
        peca.x, peca.y = d, bl - h
    elif peca.encosto == "L1":
        peca.x, peca.y = 0.0, d
    elif peca.encosto == "L2":
        peca.x, peca.y = bc - w, d
    else:
        peca.x, peca.y = (bc - w) / 2 + d, (bl - h) / 2


def conjuntos_colagem(lista: dict) -> list[Conjunto]:
    """Os conjuntos da coluna Colar, com a posição de cada peça (guardada ou sugerida)."""
    linhas = [
        l for l in lista.get("linhas", [])
        if not l.get("apagada") and l.get("estado") != ESTADO_SAIU
    ]
    por_id = {l["id"]: l for l in linhas}
    codigos: dict[str, list[dict]] = {}
    for linha in linhas:
        texto = str(linha["v"].get("Colar", "") or "").strip()
        if texto:
            codigos.setdefault(texto, []).append(linha)
    guardadas = lista.get("colagens", {})
    conjuntos = []
    for texto, membros in codigos.items():
        avisos = []
        codigo = None
        try:
            codigo = codigo_colar.ler(texto)
            ids = list(codigo.pecas)
        except ValueError as erro:
            avisos.append(f"Código «{texto}» {erro}.")
            ids = [(l["id"], 1) for l in membros]
        pecas = []
        for ident, quantidade in ids:
            linha = por_id.get(ident)
            if linha is None:
                avisos.append(f"O ID {ident} do código não existe na lista.")
                continue
            v = linha["v"]
            pecas.append(PecaColagem(
                id_linha=ident, descricao=v.get("Descricao", ""), comp=_f(v.get("Comp.")),
                larg=_f(v.get("Larg.")),
                # Cola-se a placa: a espessura é a do material (19), não a do desenho.
                esp=_f(esp_material(v.get("Material", "")) or v.get("Esp")),
                qt_no_conjunto=quantidade, linha=linha,
            ))
        if not pecas:
            continue
        guardado = guardadas.get(texto, {})
        base_id = guardado.get("base")
        base = next((p for p in pecas if p.id_linha == base_id), None)
        if base is None:
            base = max(pecas, key=lambda p: (p.comp * p.larg, -p.id_linha))
        base.base = True
        base.w, base.h = base.comp, base.larg
        for peca in pecas:
            if peca.base:
                continue
            pos = guardado.get("pos", {}).get(str(peca.id_linha))
            if pos:
                peca.encosto = pos.get("encosto", "C1")
                peca.desvio = float(pos.get("desvio", 0) or 0)
                peca.rodar = bool(pos.get("rodar", False))
            else:
                peca.encosto, peca.rodar = encosto_sugerido(base, peca)
            posicionar(base, peca)
            if peca.x < -0.5 or peca.y < -0.5 or peca.x + peca.w > base.comp + 0.5 \
                    or peca.y + peca.h > base.larg + 0.5:
                avisos.append(
                    f"A peça ID {peca.id_linha} sai fora da peça base ID {base.id_linha}."
                )
        qts = [
            _f(p.linha["v"].get("Qt.")) / p.qt_no_conjunto for p in pecas if p.qt_no_conjunto
        ]
        n = min(qts) if qts else 0
        if qts and n < 1 - 1e-6:
            avisos.append(
                "Faltam peças para um conjunto inteiro: "
                + ", ".join(f"ID {p.id_linha} tem Qt {p.linha['v'].get('Qt.')} e o conjunto leva "
                            f"{p.qt_no_conjunto}" for p in pecas
                            if _f(p.linha["v"].get("Qt.")) < p.qt_no_conjunto)
                + "."
            )
        elif qts and abs(n - round(n)) > 0.01:
            avisos.append(f"As quantidades dão {n:.2f} conjuntos (não é um número inteiro).")
        if qts and max(qts) - min(qts) > 0.01:
            avisos.append(
                "As quantidades das linhas não dão conjuntos inteiros iguais: "
                + ", ".join(f"ID {p.id_linha} = {p.linha['v'].get('Qt.')}" for p in pecas)
            )
        for problema in codigo_colar.problemas_na_listagem(
            [(l["id"], l["v"].get("Colar", "")) for l in linhas]
        ):
            if texto in problema and problema not in avisos:
                avisos.append(problema)
        conjunto = Conjunto(
            codigo=texto, pecas=pecas, n_conjuntos=n, avisos=avisos,
            orlas=tuple(codigo.orlas) if codigo else (),
            cnc_inicio=bool(codigo and codigo.cnc_inicio), cnc_fim=bool(codigo and codigo.cnc_fim),
        )
        esp_desenho = _f(conjunto.base.linha["v"].get("Esp"))
        if esp_desenho > conjunto.base.esp + 0.5 and abs(conjunto.esp_total - esp_desenho) > 0.5:
            espessuras = " + ".join(f"{p.esp:g}" for p in pecas for _ in range(p.qt_no_conjunto))
            avisos.append(
                f"A colagem dá {conjunto.esp_total:g} mm ({espessuras}) e o iMos desenhou a peça com "
                f"Esp {esp_desenho:g}: confirme as peças a colar ou a espessura no iMos."
            )
        if conjunto.orlas and not conjunto.orla_depois:
            avisos.append("Tem orla depois de colar mas nenhuma orla escolhida (escreva nas Notas "
                          "«Orla depois de colar: PVC_…»).")
        conjuntos.append(conjunto)
    return conjuntos


def guardar_posicao(lista: dict, conjunto: Conjunto) -> None:
    lista.setdefault("colagens", {})[conjunto.codigo] = {
        "base": conjunto.base.id_linha,
        "pos": {
            str(p.id_linha): {"encosto": p.encosto, "desvio": p.desvio, "rodar": p.rodar}
            for p in conjunto.pecas if not p.base
        },
    }


SOBREMEDIDA_COLAGEM = 20  # mm a mais no corte de uma peça para colar (+Comp / +Larg)


def conjuntos_sugeridos(linhas: list[dict], pecas: list[tuple[int, int]]) -> int:
    """Quantos conjuntos propor no assistente: com código já escrito, os que a Qt dá; peça
    colada a si própria pela 1.ª vez (ex.: 188+188), cada peça do iMos é um conjunto."""
    por_id = {l["id"]: l for l in linhas}
    qts = [(_f(por_id[i]["v"].get("Qt.")), q) for i, q in pecas if i in por_id]
    if not qts:
        return 1
    ja_tem = any(str(por_id[i]["v"].get("Colar", "") or "").strip() for i, _q in pecas if i in por_id)
    if len(pecas) == 1 and not ja_tem:
        return max(int(qts[0][0]), 1)
    return max(int(min(qt / q for qt, q in qts) + 1e-6), 1)


def aplicar_colagem(
    lista: dict, pecas: list[tuple[int, int]], *, conjuntos: int, mais_comp: float = 0,
    mais_larg: float = 0, orlas=(), cnc_inicio: bool = False, cnc_fim: bool = False,
    orla_depois: str = "", limpar_orlas: bool = False, codigo_antigo: str = "",
) -> str:
    """Escreve a colagem nas linhas (o assistente «Colar» das Peças): código Colar, Qt =
    conjuntos × peças por conjunto (com a conta à vista no «f»), +Comp/+Larg, a orla que se
    põe depois de colar (nas Notas) e, se pedido, tira as orlas das peças (não se orlam
    antes de colar). ``ValueError`` se o código não estiver certo."""
    codigo = codigo_colar.CodigoColar(tuple(pecas), tuple(orlas), cnc_inicio, cnc_fim)
    texto = codigo_colar.montar(codigo)
    codigo_colar.ler(texto)
    por_id = {l["id"]: l for l in lista["linhas"]}
    novos = {i for i, _q in pecas}
    if codigo_antigo:
        for linha in lista["linhas"]:
            if linha["id"] not in novos and str(linha["v"].get("Colar", "")).strip() == codigo_antigo:
                linha["v"]["Colar"] = ""
        guardado = (lista.get("colagens") or {}).pop(codigo_antigo, None)
        if guardado:
            lista.setdefault("colagens", {})[texto] = guardado
    for ident, quantidade in pecas:
        linha = por_id.get(ident)
        if linha is None:
            continue
        v = linha["v"]
        v["Colar"] = texto
        v["Qt."] = _num(conjuntos * quantidade)
        definir_formula(lista, ident, "Qt.", f"{conjuntos}*{quantidade}",
                        f"{conjuntos} conjunto(s) × {quantidade} peça(s) por conjunto "
                        f"(Colar {texto})")
        v["+Comp"] = _num(mais_comp) if mais_comp else ""
        v["+Larg"] = _num(mais_larg) if mais_larg else ""
        if limpar_orlas:
            for coluna in COLUNAS_ORLA:
                v[coluna] = ""
        notas = re.sub(r"\s*Orla depois de colar:\s*\S+", "", str(v.get("Notas", "") or ""))
        if orla_depois and orlas:
            notas += f" Orla depois de colar: {orla_depois}"
        v["Notas"] = notas.strip()
    return texto


def retirar_colagem(lista: dict, codigo: str) -> int:
    """Tira o código Colar das linhas desse conjunto (a Qt fica). Devolve quantas."""
    n = 0
    for linha in lista["linhas"]:
        if str(linha["v"].get("Colar", "") or "").strip() == codigo:
            linha["v"]["Colar"] = ""
            linha["v"]["Notas"] = re.sub(r"\s*Orla depois de colar:\s*\S+", "",
                                         str(linha["v"].get("Notas", "") or "")).strip()
            n += 1
    (lista.get("colagens") or {}).pop(codigo, None)
    return n




# ---------------------------------------------------------------------------
# Corretor de rasgos de gaveta (era o frmCorrigirRasgo / VerificarECorrigir_Rasgo_Em_Notas
# do Excel): nas notas das peças da gaveta, «Rasgo __mm» passa a «Rasgo <Esp do fundo +
# folga>mm». O fundo procura-se pela Posição (RP) da peça.
# ---------------------------------------------------------------------------

_RASGO = re.compile(r"Rasgo\s*0*(\d+|__)\s*mm", re.IGNORECASE)


def substituir_rasgo(texto: str, valor: int) -> str:
    """Troca «Rasgo __mm», «Rasgo 09mm» ou «Rasgo 9mm» por «Rasgo <valor>mm» (só o 1.º)."""
    return _RASGO.sub(f"Rasgo {valor}mm", str(texto or ""), count=1)


def _esp_inteira(material: str) -> int:
    esp = esp_material(material)
    try:
        return int(round(float(esp))) if esp else 0
    except ValueError:
        return 0


@dataclass
class RasgoACorrigir:
    """Uma peça com «Rasgo …mm» nas notas que não bate com o fundo da gaveta."""

    id_linha: int
    rp: str
    descricao: str
    notas: str
    notas_nova: str
    rasgo: int
    fundo_id: int | None
    fundo_material: str
    fundo_esp: int
    origem: str


def rasgos_a_corrigir(lista: dict, prefs: dict | None = None) -> list[RasgoACorrigir]:
    """As correções de rasgos a propor, pela regra do Excel: Rasgo = Esp do fundo + folga
    (fundo da mesma Posição/RP; o «Gaveteiro Fundo Gaveta» tem prioridade). Sem fundo na
    mesma posição, usa a espessura do material da própria peça."""
    prefs = prefs or PREFERENCIAS_PADRAO
    folga = int(_f(prefs.get("rasgos_folga", 1)))
    fundos = [d for d in prefs.get("rasgos_fundos") or PREFERENCIAS_PADRAO["rasgos_fundos"] if d]
    gaveta = [d for d in prefs.get("rasgos_gaveta") or PREFERENCIAS_PADRAO["rasgos_gaveta"] if d]
    prioridade = _norma_descricao(fundos[0]) if fundos else ""
    fundo_por_rp: dict[str, tuple[int, str, int, bool]] = {}
    ativas = linhas_ativas(lista)
    for linha in ativas:
        v = linha["v"]
        rp = str(v.get("RP", "") or "").strip()
        if not rp or not e_do_gaveteiro(v.get("Descricao", ""), fundos):
            continue
        esp = _esp_inteira(v.get("Material", ""))
        if esp <= 0:
            continue
        principal = _norma_descricao(v.get("Descricao", "")) == prioridade
        if rp not in fundo_por_rp or (principal and not fundo_por_rp[rp][3]):
            fundo_por_rp[rp] = (esp, v.get("Material", ""), linha["id"], principal)
    resultado = []
    for linha in ativas:
        v = linha["v"]
        notas = str(v.get("Notas", "") or "")
        if "rasgo" not in notas.casefold() or not e_do_gaveteiro(v.get("Descricao", ""), gaveta):
            continue
        rp = str(v.get("RP", "") or "").strip()
        if rp in fundo_por_rp:
            esp, material, fundo_id, _p = fundo_por_rp[rp]
            origem = "Fundo da gaveta (mesma Posição)"
        else:
            esp, material, fundo_id = _esp_inteira(v.get("Material", "")), "", None
            origem = "Material da própria peça (não há fundo na mesma Posição)"
            if esp <= 0:
                continue
        rasgo = esp + folga
        nova = substituir_rasgo(notas, rasgo)
        if nova == notas:
            continue
        resultado.append(RasgoACorrigir(linha["id"], rp, v.get("Descricao", ""), notas, nova,
                                        rasgo, fundo_id, material, esp, origem))
    return resultado


def aplicar_rasgo(lista: dict, correcao: RasgoACorrigir) -> bool:
    for linha in lista.get("linhas", []):
        if linha["id"] == correcao.id_linha:
            linha["v"]["Notas"] = correcao.notas_nova
            return True
    return False


# ---------------------------------------------------------------------------
# Agrupar duplicados do gaveteiro (era o frmAgruparGaveteiro / ResumirDuplicados_* do Excel):
# peças iguais (descrição + material + Comp + Larg, e o CNC_1 quando tem) passam a uma linha
# com a soma das Qt. As outras ficam apagadas (riscadas, «agrupada na linha N»).
# ---------------------------------------------------------------------------

def _chave_duplicado(v: dict) -> str:
    chave = "|".join((_norma_descricao(v.get("Descricao", "")),
                      str(v.get("Material", "") or "").strip().casefold(),
                      _num(str(v.get("Comp.", ""))), _num(str(v.get("Larg.", "")))))
    cnc = str(v.get("CNC_1", "") or "").strip()
    return chave + (f"|{cnc}" if cnc and cnc not in ("0", "-") else "")


def estatisticas_duplicados(lista: dict, descricoes) -> dict[str, tuple[int, int]]:
    """Por descrição: (nº de linhas, nº de linhas que desaparecem se agrupar)."""
    resultado = {}
    for descricao in descricoes or ():
        linhas = [l for l in linhas_ativas(lista)
                  if e_do_gaveteiro(l["v"].get("Descricao", ""), [descricao])]
        chaves = {_chave_duplicado(l["v"]) for l in linhas}
        resultado[descricao] = (len(linhas), len(linhas) - len(chaves))
    return resultado


def agrupar_duplicados(lista: dict, descricoes) -> list[tuple[int, int]]:
    """Agrupa as linhas iguais das descrições escolhidas. Devolve [(id apagado, id que
    ficou)]. As linhas juntas saem da lista (Ctrl+Z desfaz) e ficam no registo das
    eliminadas, para não voltarem na próxima leitura do iMos."""
    feitas = []
    mantidas: dict[str, dict] = {}
    for linha in linhas_ativas(lista):
        v = linha["v"]
        if not any(e_do_gaveteiro(v.get("Descricao", ""), [d]) for d in descricoes or ()):
            continue
        chave = _chave_duplicado(v)
        fica = mantidas.get(chave)
        if fica is None:
            mantidas[chave] = linha
            continue
        soma = _f(fica["v"].get("Qt.")) + _f(v.get("Qt."))
        fica["v"]["Qt."] = _num(f"{soma:g}")
        feitas.append((linha["id"], fica["id"]))
    for ident, fica_id in feitas:
        eliminar_linhas(lista, [ident], motivo=f"agrupada na linha {fica_id}", registar=False)
    if feitas:
        lista.setdefault("historico", []).append({
            "quando": _agora(), "quem": utilizador_atual(),
            "o_que": f"Agrupar duplicados (gaveteiro): {len(feitas)} linha(s) juntas noutras.",
        })
    return feitas


# ---------------------------------------------------------------------------
# Ferramentas que correm sozinhas depois de ler o iMos (o Paulo, 05-12-2026): na 1.ª
# importação oferecem-se logo; o que se escolheu fica em ``lista["ferramentas"]`` e, nas
# atualizações seguintes, volta a aplicar-se sem perguntar. Uma ferramenta nova entra aqui.
# ---------------------------------------------------------------------------

FERRAMENTAS: tuple[tuple[str, str], ...] = (
    ("rasgos", "Corretor de rasgos de gaveta"),
    ("agrupar", "Agrupar duplicados (gaveteiro)"),
)


def ferramentas_usadas(lista: dict) -> dict[str, dict]:
    return dict(lista.get("ferramentas") or {})


def registar_ferramenta(lista: dict, codigo: str, **dados) -> None:
    """Guarda que a ferramenta foi usada e com que escolhas (junta às de antes)."""
    antes = (lista.get("ferramentas") or {}).get(codigo) or {}
    registo = {"quando": _agora(), "quem": utilizador_atual()}
    for chave, valor in dados.items():
        if isinstance(valor, (list, tuple, set)):
            valor = list(dict.fromkeys([*antes.get(chave, []), *valor]))
        registo[chave] = valor
    lista.setdefault("ferramentas", {})[codigo] = registo


def reaplicar_ferramentas(lista: dict, prefs: dict | None = None) -> list[str]:
    """Depois de «Atualizar do iMos»: volta a aplicar as ferramentas já usadas nesta lista,
    com as escolhas de antes (rasgos ignorados ficam ignorados). Devolve o que fez."""
    usadas = ferramentas_usadas(lista)
    feito = []
    if "rasgos" in usadas:
        ignoradas = set(usadas["rasgos"].get("ignoradas") or [])
        n = sum(aplicar_rasgo(lista, r) for r in rasgos_a_corrigir(lista, prefs)
                if r.id_linha not in ignoradas)
        if n:
            feito.append(f"Corretor de rasgos: {n} rasgo(s) corrigido(s)")
    if "agrupar" in usadas:
        juntas = agrupar_duplicados(lista, usadas["agrupar"].get("descricoes") or [])
        if juntas:
            renumerar = not ids_bloqueados(lista)
            if renumerar:
                renumerar_ids(lista)
            feito.append(f"Agrupar duplicados: {len(juntas)} linha(s) juntas")
    if feito:
        lista.setdefault("historico", []).append({
            "quando": _agora(), "quem": utilizador_atual(),
            "o_que": "Ferramentas repetidas depois de ler o iMos: " + "; ".join(feito) + ".",
        })
    return feito


# ---------------------------------------------------------------------------
# Etiqueta de palete (era a folha 5_ETIQUETA_PALETE / o 5_Etiqueta_Palete.rdl)
# ---------------------------------------------------------------------------

CAMPOS_PALETE: tuple[tuple[str, str], ...] = (
    ("titulo", "Título"), ("destaque", "Texto em destaque (topo)"),
    ("processo", "Nº Processo Interno"), ("ref_cliente", "Ref_Cliente"),
    ("volumes", "N.º Volumes"), ("total_volumes", "de (total)"), ("peso", "Peso (kg)"),
    ("linha1", "Linha 1"), ("linha2", "Linha 2"), ("linha3", "Linha 3"),
)


def dados_palete(lista: dict) -> dict:
    """Os campos da etiqueta, com os valores da obra quando ainda não foram escritos."""
    cab = lista.get("cabecalho") or {}
    padrao = {"titulo": "Etiqueta Palete", "destaque": str(cab.get("cliente", "") or ""),
              "processo": lista.get("obra", ""), "ref_cliente": str(cab.get("ref_cliente", "") or ""),
              "volumes": "", "total_volumes": "", "peso": "", "linha1": "", "linha2": "",
              "linha3": "", "imagem": ""}
    padrao.update({k: v for k, v in (lista.get("palete") or {}).items() if v is not None})
    return padrao


# ---------------------------------------------------------------------------
# Por artigo: quebras de página dentro de um artigo (por linha, como no Excel)
# ---------------------------------------------------------------------------

def mudar_quebra_linha(lista: dict, ident: int, quebra: bool) -> None:
    """Marca (ou tira) «página nova antes desta linha» no PDF por artigo."""
    quebras = [int(i) for i in lista.get("quebras_linhas", []) if str(i).isdigit()]
    if quebra and ident not in quebras:
        quebras.append(ident)
    if not quebra:
        quebras = [i for i in quebras if i != ident]
    lista["quebras_linhas"] = sorted(quebras)


# ---------------------------------------------------------------------------
# Ficheiro da lista e trinco de edição
# ---------------------------------------------------------------------------

def pasta_da_lista(pasta_obra: Path) -> Path:
    return Path(pasta_obra) / PASTA_LISTA


def excel_da_lista(pasta_obra: Path, obra: str) -> Path:
    """O Excel exportado, na pasta principal da obra.

    Não começa por «Lista_Material_»: é por aí que o CUT-RITE, a Análise e a Preparação
    procuram o Excel do botão «Lista Material_IMOS», e não podem apanhar este.
    """
    return Path(pasta_obra) / f"LMI_{obra}_LISTA_MATERIAL.xlsx"


def ficheiro_da_lista(pasta_obra: Path, obra: str) -> Path:
    return pasta_da_lista(pasta_obra) / f"LMI_{obra}.json"


def ler_lista(caminho: Path) -> dict | None:
    caminho = Path(caminho)
    if not caminho.is_file():
        _MARCAS[str(caminho)] = ""
        return None
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    _MARCAS[str(caminho)] = _marca(dados)
    return migrar(dados)


class ListaMudou(OSError):
    """Outra pessoa gravou a lista depois de eu a abrir: não se grava por cima."""


# Marca (quem + quando gravou) de cada ficheiro tal como este Martelo o leu ou gravou pela
# última vez. O trinco é «verifica e depois escreve»: dois colegas podem ficar editores ao
# mesmo tempo; é esta marca, conferida ao gravar, que impede um de apagar o trabalho do outro.
_MARCAS: dict[str, str] = {}


def _marca(dados) -> str:
    if not isinstance(dados, dict) or not dados.get("gravada_em"):
        return ""
    return f"{dados.get('gravada_em')}|{dados.get('gravada_por', '')}"


def _recusar_se_mudou(caminho: Path) -> None:
    """Levanta ``ListaMudou`` se o ficheiro já não é o que este Martelo abriu."""
    conhecida = _MARCAS.get(str(caminho))
    if conhecida is None:      # nunca lido por este Martelo: nada com que comparar
        return
    dados: dict = {}
    if caminho.is_file():
        try:
            dados = json.loads(caminho.read_text(encoding="utf-8"))
        except ValueError:     # ficheiro estragado: gravar por cima é o que o conserta
            return
    if _marca(dados) != conhecida:
        quem = (dados.get("gravada_por") if isinstance(dados, dict) else "") or "outra pessoa"
        hora = (dados.get("gravada_em") if isinstance(dados, dict) else "") or "?"
        raise ListaMudou(
            f"A lista foi gravada por {quem} às {hora} depois de a abrir. Não foi gravada "
            "por cima. Feche e volte a abrir a lista para ver essa versão e repetir as suas "
            "alterações.")


def _depois_de_gravar(caminho: Path, dados: dict) -> None:
    _MARCAS[str(caminho)] = _marca(dados)
    try:
        renovar_trinco(caminho)
    except OSError:
        pass   # a lista ficou gravada; o trinco renova-se na gravação seguinte


def gravar_lista(caminho: Path, lista: dict, *, copia_anterior: bool = False) -> Path:
    """Grava a lista (num temporário e depois troca, para não ficar meio escrita).

    ``copia_anterior``: antes de gravar, guarda a versão que estava em ``_ARQUIVO``
    (usa-se antes de cada atualização do iMos). Nada é apagado.
    """
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    _recusar_se_mudou(caminho)
    if copia_anterior and caminho.is_file():
        arquivo = caminho.parent / "_ARQUIVO"
        arquivo.mkdir(exist_ok=True)
        marca = datetime.now().strftime("%Y%m%d_%H%M%S")
        (arquivo / f"{caminho.stem}_{marca}.json").write_bytes(caminho.read_bytes())
    lista["gravada_em"] = _agora()
    lista["gravada_por"] = utilizador_atual()
    gravar_texto_atomico(caminho, json.dumps(lista, ensure_ascii=False, indent=1))
    _depois_de_gravar(caminho, lista)
    return caminho


def _trinco(caminho: Path) -> Path:
    return Path(caminho).with_suffix(".trinco")


def quem_esta_a_editar(caminho: Path, agora: datetime | None = None) -> dict | None:
    """Quem tem a lista aberta para editar (outro utilizador ou outro PC), ou None."""
    try:
        dados = json.loads(_trinco(caminho).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if dados.get("livre"):
        return None
    try:
        desde = datetime.strptime(dados.get("desde", ""), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None
    if (agora or datetime.now()) - desde > TRINCO_VALIDADE:
        return None
    if dados.get("quem") == utilizador_atual() and dados.get("pc") == socket.gethostname():
        return None
    return dados


def trancar(caminho: Path) -> None:
    """Fecha o trinco em meu nome (também serve para «Tomar a edição» a um colega)."""
    trinco = _trinco(caminho)
    trinco.parent.mkdir(parents=True, exist_ok=True)
    trinco.write_text(json.dumps({
        "quem": utilizador_atual(), "pc": socket.gethostname(), "desde": _agora(),
    }), encoding="utf-8")


def renovar_trinco(caminho: Path) -> None:
    """Em cada gravação: põe a hora de agora no trinco, se ele for meu (não se tira a quem
    entretanto tomou a edição). Assim o trinco só caduca a quem deixou de trabalhar."""
    try:
        dados = json.loads(_trinco(caminho).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if (not dados.get("livre") and dados.get("quem") == utilizador_atual()
            and dados.get("pc") == socket.gethostname()):
        trancar(caminho)


def destrancar(caminho: Path) -> None:
    """Abre o trinco para outros. Não apaga o ficheiro: marca-o como livre."""
    trinco = _trinco(caminho)
    if trinco.exists():
        trinco.write_text(json.dumps({"livre": True, "quando": _agora()}), encoding="utf-8")
