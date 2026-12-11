"""Dados que a janela «Montar por passos» mostra (tudo leitura).

Catálogos do Martelo prontos a passar ao ecrã, páginas do desenho do cliente e o
rascunho do que ainda não foi criado. O rascunho fica só neste computador: as
pastas dos orçamentos são apenas lidas.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.domain.custeio_linha_types import DIVISAO_INDEPENDENTE, FERRAGEM, PECA
from app.domain.custeio_simplificado import MODALIDADE_CUSTEIO_STANDARD
from app.domain.modulo_categorias import ROUPEIROS
from app.domain.peca_biblioteca import texto_biblioteca_peca
from app.domain.valueset_types import normalize_valueset_key
from app.models import (
    Cliente,
    DefMateriaPrima,
    DefPeca,
    Orcamento,
    OrcamentoItem,
    OrcamentoItemCusteioLinha,
    OrcamentoValuesetLinha,
    OrcamentoVersao,
)
from app.models.def_maquina import DefMaquina
from app.models.def_peca_componente import DefPecaComponente
from app.repositories.def_materia_prima_repository import DefMateriaPrimaRepository
from app.repositories.def_modulo_repository import DefModuloRepository
from app.repositories.def_valueset_chave_repository import DefValuesetChaveRepository
from app.repositories.orcamento_item_valueset_linha_repository import (
    OrcamentoItemValuesetLinhaRepository,
)
from app.repositories.orcamento_valueset_linha_repository import (
    OrcamentoValuesetLinhaRepository,
)
from app.services.def_modulo_service import DefModuloService
from app.services.def_peca_service import DefPecaService
from app.services.def_valueset_modelo_service import DefValuesetModeloService
from app.services.orcamento_export_service import OrcamentoExportService
from app.services.orcamento_item_service import OrcamentoItemService
from app.services.orcamento_service import OrcamentoService

EXTENSOES_IMAGEM = {".jpg", ".jpeg", ".png", ".bmp"}
EXTENSOES_DESENHO = EXTENSOES_IMAGEM | {".pdf"}

#: Ficheiros que o próprio Martelo escreve na pasta do orçamento.
_FICHEIRO_DO_MARTELO = re.compile(
    r"^(\d{6}_\d{2}|Dashboard_|Plano_Corte_|Resumo_Custos_|Email_Enviado_)", re.I
)


def dados_iniciais(
    session: Session, orcamento_versao_id: int, user_id: int | None
) -> dict[str, Any]:
    """Everything the steps need to start, in one go."""
    orcamento = OrcamentoService(session).get_orcamento_by_versao_id(
        orcamento_versao_id
    )
    modulos = _modulos(session, user_id)
    return {
        "orcamento": {
            "codigo": orcamento.codigo_versao if orcamento else "",
            "cliente": orcamento.cliente_nome if orcamento else "",
            "ref": (orcamento.ref_cliente if orcamento else None) or "",
        },
        "vs": _valueset(session, orcamento_versao_id),
        "itens": _itens(session, orcamento_versao_id),
        "modulos": modulos,
        "pecas": _pecas(session),
        "remates": next((m["id"] for m in modulos if m["remates"]), None),
        "led": next((m["id"] for m in modulos if m["led"]), None),
        "modelos": _modelos_valueset(session, orcamento_versao_id, user_id),
    }


def materias_para_configurador(session: Session) -> dict[str, dict[str, Any]]:
    """Active raw materials in the shape the 3D configurator page reads (by ``ref_le``).

    Vão da base para a página quando a janela abre e nunca ficam em ficheiro: os preços
    não podem ir parar ao repositório nem a uma pasta.
    """

    def numero(valor) -> float | None:
        return None if valor is None else round(float(valor), 4)

    saida: dict[str, dict[str, Any]] = {}
    for mp in session.scalars(
        select(DefMateriaPrima).where(
            DefMateriaPrima.ativo.is_(True), DefMateriaPrima.ref_le.is_not(None)
        )
    ):
        ref = (mp.ref_le or "").strip()
        if not ref:
            continue
        desperdicio = numero(mp.desperdicio_percentagem) or 0
        if desperdicio > 1:  # guardado em % (ex.: 15) -> fração
            desperdicio = round(desperdicio / 100, 4)
        preco = mp.preco_liquido if mp.preco_liquido is not None else mp.preco_tabela
        saida[ref] = {
            "d": (mp.descricao or "").strip(),
            "tipo": mp.tipo_martelo or mp.tipo_original_excel,
            "fam": mp.familia_martelo or mp.familia_original_excel,
            "un": (mp.unidade or "").upper(),
            "preco": numero(preco),
            "desp": desperdicio,
            "comp": numero(mp.comprimento),
            "larg": numero(mp.largura),
            "esp": numero(mp.espessura),
            "orla04": mp.coresp_orla_0_4,
            "orla10": mp.coresp_orla_1_0,
            "cor": mp.cor,
            "fab": mp.nome_fabricante,
            "data": mp.data_ultimo_preco.isoformat() if mp.data_ultimo_preco else None,
        }
    return saida


def dados_configurador(session: Session, orcamento_versao_id: int) -> dict[str, Any]:
    """What the 3D configurator page needs to start: the budget and the library codes."""
    versao = session.get(OrcamentoVersao, orcamento_versao_id)
    orcamento = session.get(Orcamento, versao.orcamento_id) if versao else None
    cliente = session.get(Cliente, orcamento.cliente_id) if orcamento else None
    return {
        "codigo": versao.codigo_versao if versao else "",
        "cliente": cliente.nome if cliente else "",
        # código da peça na Biblioteca -> id (é pelo código que o desenho escolhe a variante)
        "pecas": {
            codigo: peca_id
            for codigo, peca_id in session.execute(
                select(DefPeca.codigo, DefPeca.id).where(DefPeca.ativo.is_(True))
            )
        },
        "chaves": chaves_material_das_pecas(session),
        "vs_ops": opcoes_valueset(session, orcamento_versao_id),
    }


def chaves_material_das_pecas(session: Session) -> dict[str, str]:
    """Library piece code -> ValueSet key of its board (``MATERIAL_…``).

    É por esta chave que o custeio escolhe a placa da peça (prioridade 1 do ValueSet do
    item). O configurador 3D usa a mesma, para mostrar o material que o custeio vai usar
    (uma «Lateral_Acabamento» segue ``MATERIAL_LATERAL_ACABAMENTO``, não as laterais do
    corpo). Numa peça composta vale a chave do primeiro componente que é placa; numa
    gaveta vale a da frente (``MATERIAL_FRENTES_GAVETA``), que é a placa que se vê.
    """
    pecas = {
        peca_id: (codigo, normalize_valueset_key(chave) if chave else "")
        for peca_id, codigo, chave in session.execute(
            select(DefPeca.id, DefPeca.codigo, DefPeca.chave_valueset_material).where(
                DefPeca.ativo.is_(True)
            )
        )
    }
    saida = {
        codigo: chave for codigo, chave in pecas.values() if chave.startswith("MATERIAL")
    }
    componentes = session.execute(
        select(DefPecaComponente.def_peca_pai_id, DefPecaComponente.def_peca_componente_id)
        .where(DefPecaComponente.ativo.is_(True))
        .order_by(
            DefPecaComponente.def_peca_pai_id, DefPecaComponente.ordem, DefPecaComponente.id
        )
    )
    filhos: dict[str, list[str]] = {}
    for pai_id, filho_id in componentes:
        pai, filho = pecas.get(pai_id), pecas.get(filho_id)
        if pai and filho:
            filhos.setdefault(pai[0], []).append(filho[0])

    def chave_de(codigo: str, fundo: int = 0) -> str:
        if codigo in saida or fundo > 3:
            return saida.get(codigo, "")
        chaves = [chave for chave in (chave_de(f, fundo + 1) for f in filhos.get(codigo, [])) if chave]
        return next((chave for chave in chaves if "FRENTE" in chave), chaves[0] if chaves else "")

    for codigo in filhos:
        chave = chave_de(codigo)
        if chave:
            saida.setdefault(codigo, chave)
    return saida


def opcoes_valueset(session: Session, orcamento_versao_id: int) -> dict[str, list[dict[str, Any]]]:
    """Every active option of the budget ValueSet, by key, first choice first.

    Serve o configurador 3D: numa peça o utilizador pode trocar a prioridade 1 pela 2 ou
    pela 3 da mesma linha (dobradiças, corrediças, varão, placas…).
    """
    saida: dict[str, list[dict[str, Any]]] = {}
    linhas = sorted(
        (
            linha
            for linha in OrcamentoValuesetLinhaRepository(session).list_by_orcamento_versao(
                orcamento_versao_id
            )
            if linha.ativo and linha.ref_le
        ),
        key=lambda l: (l.prioridade is None, l.prioridade or 0, l.id),
    )
    for linha in linhas:
        opcoes = saida.setdefault(normalize_valueset_key(linha.chave), [])
        if any(opcao["ref"] == linha.ref_le for opcao in opcoes):
            continue
        opcoes.append(
            {
                "ref": linha.ref_le,
                "nome": linha.descricao_no_orcamento or linha.nome_opcao or linha.ref_le,
                "p": linha.prioridade,
            }
        )
    return saida


def valueset_simples_do_item(session: Session, item_id: int) -> dict[str, str]:
    """First choice of each ValueSet key of one item: key -> ``ref_le``."""
    linhas = sorted(
        (
            linha
            for linha in OrcamentoItemValuesetLinhaRepository(
                session
            ).list_active_by_orcamento_item(item_id)
            if linha.ativo and linha.ref_le
        ),
        key=lambda l: (l.prioridade is None, l.prioridade or 0, l.id),
    )
    saida: dict[str, str] = {}
    for linha in linhas:
        saida.setdefault(normalize_valueset_key(linha.chave), linha.ref_le)
    return saida


def maquinas_para_configurador(session: Session) -> list[dict[str, Any]]:
    """Machines a manual operation can use, with the hourly rate (same list as the costing dialog)."""
    return [
        {
            "codigo": maquina.codigo,
            "nome": maquina.nome,
            "custo_hora": None if maquina.custo_hora is None else float(maquina.custo_hora),
        }
        for maquina in session.scalars(
            select(DefMaquina).where(DefMaquina.ativo.is_(True)).order_by(DefMaquina.codigo)
        )
        if (maquina.tipo or "").upper() in ("MANUAL", "MONTAGEM", "EMBALAMENTO", "CNC")
    ]


def itens_para_configurador(session: Session, orcamento_versao_id: int) -> list[dict[str, Any]]:
    """Budget items for the tabs of the 3D configurator (measures and price)."""
    return [
        {
            "id": item.id,
            "nome": item.codigo or item.item,
            "H": _float(item.altura),
            "L": _float(item.largura),
            "P": _float(item.profundidade),
            "qt": _float(item.quantidade),
            "preco": _float(item.preco_unitario) or 0.0,
        }
        for item in OrcamentoItemService(session).list_items_by_versao(orcamento_versao_id)
    ]


def valueset_simples(session: Session, orcamento_versao_id: int) -> dict[str, str]:
    """First choice of each ValueSet key of the budget: key -> ``ref_le``."""
    linhas = sorted(
        (
            linha
            for linha in OrcamentoValuesetLinhaRepository(session).list_by_orcamento_versao(
                orcamento_versao_id
            )
            if linha.ativo and linha.ref_le
        ),
        key=lambda l: (l.prioridade is None, l.prioridade or 0, l.id),
    )
    saida: dict[str, str] = {}
    for linha in linhas:
        saida.setdefault(normalize_valueset_key(linha.chave), linha.ref_le)
    return saida


def pedido_do_rascunho(rascunho: dict | None) -> list[dict[str, Any]]:
    """Wardrobes typed in the «Pedido» screen that are not budget items yet."""
    saida = []
    for artigo in (rascunho or {}).get("a") or []:
        if artigo.get("item") or artigo.get("man") or artigo.get("fora"):
            continue
        try:
            medidas = {k: float(artigo[k]) for k in ("H", "L", "P")}
        except (KeyError, TypeError, ValueError):
            continue
        if min(medidas.values()) <= 0:
            continue
        saida.append(
            {"u": str(artigo.get("u")), "n": artigo.get("n") or "R", "qt": artigo.get("qt") or 1, **medidas}
        )
    return saida


def _modelos_valueset(
    session: Session, versao_id: int, user_id: int | None
) -> list[dict[str, Any]]:
    """ValueSet models to start from; first the one this customer uses the most."""
    proprios, globais = DefValuesetModeloService(
        session
    ).listar_modelos_para_separadores(user_id)
    cliente = (
        select(Orcamento.cliente_id)
        .join(OrcamentoVersao, OrcamentoVersao.orcamento_id == Orcamento.id)
        .where(OrcamentoVersao.id == versao_id)
        .scalar_subquery()
    )
    preferido = session.execute(
        select(OrcamentoValuesetLinha.origem_modelo_id)
        .join(
            OrcamentoVersao,
            OrcamentoVersao.id == OrcamentoValuesetLinha.orcamento_versao_id,
        )
        .join(Orcamento, Orcamento.id == OrcamentoVersao.orcamento_id)
        .where(
            Orcamento.cliente_id == cliente,
            OrcamentoValuesetLinha.origem_modelo_id.in_(
                [modelo.id for modelo in [*proprios, *globais]]
            ),
        )
        .group_by(OrcamentoValuesetLinha.origem_modelo_id)
        .order_by(func.count(distinct(OrcamentoVersao.id)).desc())
        .limit(1)
    ).scalar()
    return sorted(
        (
            {
                "id": modelo.id,
                "nome": f"{modelo.codigo} · {modelo.nome}",
                "codigo": modelo.codigo,
                "titulo": modelo.nome,
                "descricao": modelo.descricao or "",
                "observacoes": modelo.observacoes or "",
                "tipo": modelo.tipo or "",
                "ambito": "Global" if modelo in globais else "Utilizador",
                "preferido": modelo.id == preferido,
            }
            for modelo in [*proprios, *globais]
        ),
        key=lambda m: not m["preferido"],
    )


def _valueset(session: Session, versao_id: int) -> dict[str, Any]:
    return _chaves_valueset(
        session,
        OrcamentoValuesetLinhaRepository(session).list_by_orcamento_versao(versao_id),
    )


def valueset_do_item(session: Session, item_id: int) -> dict[str, Any]:
    """Same shape as the budget ValueSet, for an item already in the budget."""
    return _chaves_valueset(
        session,
        OrcamentoItemValuesetLinhaRepository(session).list_active_by_orcamento_item(
            item_id
        ),
    )


def _itens(session: Session, versao_id: int) -> list[dict[str, Any]]:
    """Items already in the budget; the ones the steps can open say so."""
    com_modulos = set(
        session.execute(
            select(OrcamentoItemCusteioLinha.orcamento_item_id)
            .join(
                OrcamentoItem,
                OrcamentoItem.id == OrcamentoItemCusteioLinha.orcamento_item_id,
            )
            .where(
                OrcamentoItem.orcamento_versao_id == versao_id,
                OrcamentoItemCusteioLinha.tipo_linha == DIVISAO_INDEPENDENTE,
                OrcamentoItemCusteioLinha.ativo.is_(True),
            )
        ).scalars()
    )
    return [
        {
            "id": item.id,
            "nome": item.codigo or item.item,
            "qt": _float(item.quantidade),
            "preco": _float(item.preco_unitario) or 0.0,
            "abre": item.id in com_modulos
            and bool(item.altura and item.largura and item.profundidade)
            and not item.preco_manual
            and item.modalidade_custeio == MODALIDADE_CUSTEIO_STANDARD,
        }
        for item in OrcamentoItemService(session).list_items_by_versao(versao_id)
    ]


def _chaves_valueset(session: Session, opcoes) -> dict[str, Any]:
    nomes = {
        normalize_valueset_key(chave.codigo): chave
        for chave in DefValuesetChaveRepository(session).list_all()
    }
    chaves: dict[str, Any] = {}
    linhas = sorted(
        (linha for linha in opcoes if linha.ativo),
        key=lambda l: (l.prioridade is None, l.prioridade or 0, l.id),
    )
    for linha in linhas:
        codigo = normalize_valueset_key(linha.chave)
        definicao = nomes.get(codigo)
        entrada = chaves.setdefault(
            codigo,
            {
                "nome": definicao.nome if definicao else codigo,
                "tipo": (definicao.tipo if definicao else None) or "",
                "ops": [],
            },
        )
        entrada["ops"].append(
            {
                "op": linha.codigo_opcao,
                "ref": linha.ref_le,
                "nome": linha.descricao_no_orcamento
                or linha.nome_opcao
                or linha.codigo_opcao,
                "preco": _float(linha.preco_liquido),
                "un": linha.unidade,
                "esp": _float(linha.esp_mp),
            }
        )
    return chaves


def modulos_para_configurador(session: Session, user_id: int | None) -> list[dict[str, Any]]:
    """Biblioteca de Módulos (os do utilizador e os globais) para o configurador 3D."""
    return _modulos(session, user_id)


def _modulos(session: Session, user_id: int | None) -> list[dict[str, Any]]:
    repositorio = DefModuloRepository(session)
    proprios, globais = DefModuloService(session).listar_modulos_para_dialogo(user_id)
    saida = []
    nomes = {item.modulo.nome for item in proprios}
    for item in [*proprios, *globais]:
        modulo = item.modulo
        # O mesmo módulo costuma existir nos próprios e nos globais.
        repetido = item in globais and modulo.nome in nomes
        linhas = repositorio.list_linhas(modulo.id)
        codigos = [linha.codigo or "" for linha in linhas]
        saida.append(
            {
                "id": modulo.id,
                "codigo": modulo.codigo,
                "nome": f"{modulo.nome} (global)" if repetido else modulo.nome,
                "grupo": modulo.subcategoria or modulo.categoria,
                "roupeiro": modulo.categoria == ROUPEIROS,
                # Mais de um: módulos empilhados ou com nicho.
                "corpos": sum(l.tipo_linha == DIVISAO_INDEPENDENTE for l in linhas),
                "imagem": bool(modulo.imagem_path),
                "remates": any(c.startswith("REMATE_VERTICAL") for c in codigos)
                and any(c.startswith("RODAPE") for c in codigos)
                and not any(c.startswith("PORTA_") for c in codigos),
                "led": any(c.startswith("CALHA_LED") for c in codigos),
                **resumo_modulo(linhas),
            }
        )
    return saida


def resumo_modulo(linhas) -> dict[str, int]:
    """How many doors, drawers, shelves and rails one module brings."""
    por_ordem = {linha.ordem: linha for linha in linhas}
    totais = {"portas": 0, "gavetas": 0, "prateleiras": 0, "varoes": 0}
    for linha in linhas:
        if linha.tipo_linha not in (PECA, FERRAGEM):
            continue
        codigo = linha.codigo or ""
        campo = (
            "portas"
            if codigo.startswith("PORTA_")
            else "gavetas"
            if codigo.startswith("FRENTE_GAVETA")
            else "prateleiras"
            if codigo.startswith("PRAT_")
            else "varoes"
            if codigo == "VARAO"
            else None
        )
        if campo is None:
            continue
        quantidade, atual = 1.0, linha
        while atual is not None:
            quantidade *= _numero(atual.qt_und) * _numero(atual.qt_mod)
            atual = por_ordem.get(atual.linha_pai_ordem)
        totais[campo] += round(quantidade)
    return totais


def _pecas(session: Session) -> list[dict[str, Any]]:
    return [
        {
            "id": peca.id,
            "grupo": peca.grupo or "OUTROS",
            "sub": peca.subgrupo or "",
            "codigo": peca.codigo,
            "nome": texto_biblioteca_peca(peca),
        }
        for peca in DefPecaService(session).listar_ativas_para_biblioteca()
    ]


def procurar_materias(
    session: Session, termo: str, placas: bool | None = None, limite: int = 40
) -> list[dict[str, Any]]:
    """Raw materials with every word of the search, boards or hardware."""
    palavras = termo.split()
    if not palavras:
        return []
    saida = []
    # A pesquisa do repositório procura o texto seguido; aqui as palavras podem
    # vir por qualquer ordem («blum preto»), por isso filtram-se as outras à mão.
    for materia in DefMateriaPrimaRepository(session).pesquisar(
        max(palavras, key=len), limite=2000
    ):
        texto = f"{materia.ref_le} {materia.descricao}".lower()
        if not all(palavra.lower() in texto for palavra in palavras):
            continue
        if (materia.ref_le or "").startswith("ORL"):
            continue
        em_area = (materia.unidade or "").upper().startswith("M2")
        if placas is not None and em_area != placas:
            continue
        saida.append(
            {
                "ref": materia.ref_le,
                "nome": materia.descricao,
                "preco": _float(materia.preco_liquido),
                "un": materia.unidade,
                "esp": _float(materia.espessura),
            }
        )
        if len(saida) >= limite:
            break
    return saida


# ---- desenho do cliente ---------------------------------------------------
def desenhos(session: Session, orcamento_versao_id: int) -> list[dict[str, Any]]:
    """Client drawings in the budget folder (read only), with page counts."""
    pasta = OrcamentoExportService(session).pasta_orcamento_atual(orcamento_versao_id)
    if pasta is None:
        return []
    ficheiros = []
    for ficheiro in sorted([*pasta.glob("*"), *pasta.glob("*/*")]):
        if ficheiro.suffix.lower() not in EXTENSOES_DESENHO or not ficheiro.is_file():
            continue
        if _FICHEIRO_DO_MARTELO.match(ficheiro.name):
            continue
        try:
            paginas = _paginas(ficheiro)
        except OSError:
            continue
        ficheiros.append(
            {"caminho": str(ficheiro), "nome": ficheiro.name, "paginas": paginas}
        )
    # Os desenhos do iMos (ORC_…) vêm depois do que o cliente enviou.
    ficheiros.sort(key=lambda f: f["nome"].upper().startswith("ORC_"))
    return ficheiros


def _paginas(ficheiro: Path) -> int:
    if ficheiro.suffix.lower() != ".pdf":
        return 1
    from app.services.pdf_imagem_service import documento_pdf

    with documento_pdf(ficheiro) as documento:
        return max(1, documento.pageCount())


def imagem_desenho(caminho: str, pagina: int, largura: int = 1800):
    """One page of a drawing as a QImage (None when it cannot be read)."""
    from PySide6.QtCore import QSize
    from PySide6.QtGui import QImage

    from app.services.pdf_imagem_service import documento_pdf

    ficheiro = Path(caminho)
    if ficheiro.suffix.lower() != ".pdf":
        imagem = QImage(str(ficheiro))
        return None if imagem.isNull() else imagem
    with documento_pdf(ficheiro) as documento:
        tamanho = documento.pagePointSize(pagina)
        if tamanho.width() <= 0:
            return None
        imagem = documento.render(
            pagina,
            QSize(largura, round(largura * tamanho.height() / tamanho.width())),
        )
        return None if imagem.isNull() else imagem


# ---- rascunho -------------------------------------------------------------
def caminho_rascunho(base: str, orcamento_versao_id: int) -> Path:
    """Local draft file (the database name keeps dev and real apart)."""
    raiz = Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir())
    nome = re.sub(r"[^A-Za-z0-9_]+", "_", base or "base")
    return (
        raiz
        / "Martelo_Orcamentos_V3"
        / "passos"
        / f"{nome}_{int(orcamento_versao_id)}.json"
    )


def ler_rascunho(caminho: Path) -> dict | None:
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def guardar_rascunho(caminho: Path, estado: dict) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_suffix(".tmp")
    temporario.write_text(json.dumps(estado, ensure_ascii=False), encoding="utf-8")
    temporario.replace(caminho)


def _numero(valor) -> float:
    try:
        return float(str(valor).replace(",", "."))
    except (TypeError, ValueError):
        return 1.0


def _float(valor) -> float | None:
    return None if valor is None else float(valor)
