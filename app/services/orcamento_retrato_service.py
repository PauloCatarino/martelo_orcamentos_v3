"""Arquivo transacional do custeio. A recuperação cria sempre uma versão nova."""
import hashlib
import json
import zlib
from datetime import datetime, date
from decimal import Decimal

from sqlalchemy import select, inspect
from app import models as M
from app.core.session import app_session
from app.repositories.orcamento_repository import OrcamentoRepository, _copiar_desenho_3d
from app.services.orcamento_historico_service import OrcamentoHistoricoService

V = M.OrcamentoVersao
I = M.OrcamentoItem
L = M.OrcamentoItemCusteioLinha
R = M.OrcamentoRetrato
# Ordem topológica. O segundo campo identifica a relação de pertença.
GRUPOS = (
    (M.OrcamentoValuesetLinha, "orcamento_versao_id"),
    (M.OrcamentoValuesetLinhaOperacao, "orcamento_valueset_linha_id"),
    (M.OrcamentoVersaoPlacaNaoStock, "orcamento_versao_id"),
    (I, "orcamento_versao_id"),
    (M.OrcamentoItemModulo, "orcamento_item_id"),
    (M.OrcamentoItemVariavel, "item_id"),
    (M.OrcamentoItemValuesetLinha, "orcamento_item_id"),
    (M.OrcamentoItemValuesetLinhaOperacao, "orcamento_item_valueset_linha_id"),
    (L, "orcamento_item_id"),
    (M.OrcamentoItemCusteioLinhaOperacao, "linha_id"),
    (M.OrcamentoItemConfiguracao, "orcamento_item_id"),
)


def _destino(coluna):
    return next(f.column.table.name for f in coluna.foreign_keys)


def _dados(db, v, bloquear=False):
    grupos = {}
    for cls, chave in ((V, None), *GRUPOS):
        t = cls.__table__
        filtro = t.c.id == v if not chave else t.c[chave].in_(
            [x["id"] for x in grupos[_destino(t.c[chave])]])
        stmt = select(t).where(filtro).order_by(t.c.id)
        if bloquear:
            stmt = stmt.with_for_update()
        grupos[t.name] = [dict(x) for x in db.execute(stmt).mappings()]
    return grupos


def _json(obj):
    return json.dumps(obj, sort_keys=True, default=str, ensure_ascii=False, separators=(",", ":")).encode()


def disponivel(db):
    return inspect(db.connection()).has_table(R.__tablename__)


def arquivar(db, v):
    if not disponivel(db):
        # Postos atualizados antes da migração continuam a proteger o estado.
        OrcamentoHistoricoService(db).registar(v, "arquivo",
            "Envio sem retrato de custeio. Falta a migração 20261213_124.")
        return False
    conteudo = zlib.compress(_json({"formato": 1, "dados": _dados(db, v, True)}))
    db.add(R(versao_id=v, autor_id=getattr(app_session.current_user, "id", None),
             resumo=hashlib.sha256(conteudo).hexdigest(), conteudo=conteudo))
    db.flush()
    return True


def _ler(db, v, rid):
    reg = db.scalar(select(R).where(R.id == rid, R.versao_id == v))
    if not reg or hashlib.sha256(reg.conteudo).hexdigest() != reg.resumo:
        raise ValueError("Arquivo inexistente ou danificado.")
    obj = json.loads(zlib.decompress(reg.conteudo))
    if obj["formato"] != 1 or obj["dados"][V.__tablename__][0]["id"] != v:
        raise ValueError("Formato ou versão incompatível.")
    return obj["dados"]


def listar(db, v):
    if not disponivel(db):
        raise ValueError("Arquivo indisponível. Falta a migração 20261213_124.")
    return [{"id": rid, "data": str(data), "autor": autor} for rid, data, autor in db.execute(
        select(R.id, R.criado, R.autor_id).where(R.versao_id == v).order_by(R.id.desc()))]


def comparar(db, v, rid):
    antes, agora = _ler(db, v, rid), json.loads(_json(_dados(db, v)))
    saida = []
    nomes = {x["id"]: x["codigo"] or str(x["id"]) for g in (antes, agora) for x in g[I.__tablename__]}
    donos = {}
    for cls, chave in ((V, None), *GRUPOS):
        t = cls.__table__
        a, b = [{x["id"]: x for x in g[t.name]} for g in (antes, agora)]
        for k in sorted(a.keys() | b.keys()):
            x, y = a.get(k, {}), b.get(k, {})
            linha = x or y
            dono = nomes[k] if cls is I else donos.get((_destino(t.c[chave]), linha[chave]), "Orçamento") if chave else "Orçamento"
            donos[t.name, k] = dono
            campos = sorted(c for c in x.keys() | y.keys() if c not in {"updated_at", "updated_by_id"} and x.get(c) != y.get(c))
            if campos or not x or not y:
                def valor(z):
                    if not z:
                        return "Ausente"
                    return " · ".join(f"{c}={str(z.get(c))[:70]}" if not c.endswith("json") else f"{c} alterado" for c in campos) if x and y else "Presente"
                saida.append([dono, t.name + " #" + str(k) + " " + str(linha.get("codigo") or linha.get("chave") or ""), valor(x), valor(y)])
    return saida


def _campos(cls, linha):
    valores = {}
    for c in cls.__table__.columns:
        if c.name in {"id", "created_at", "updated_at"} or c.name not in linha:
            continue
        x = linha[c.name]
        if x is not None:
            tipo = c.type.python_type
            if tipo is Decimal:
                x = Decimal(x)
            elif tipo in (datetime, date):
                x = tipo.fromisoformat(x)
        valores[c.name] = x
    return valores


def recuperar(db, v, rid, autor):
    grupos = _ler(db, v, rid)
    cab = grupos[V.__tablename__][0]
    origem = db.get(V, v, with_for_update=True)
    if origem.orcamento_id != cab["orcamento_id"]:
        raise ValueError("Orçamento incompatível.")
    db.get(M.Orcamento, origem.orcamento_id, with_for_update=True)
    nova = OrcamentoRepository(db).criar_nova_versao(v, autor)
    destino = db.get(V, nova.orcamento_versao_id)
    for k, valor in _campos(V, cab).items():
        if k in {"obra","descricao","localizacao","info_1","info_2","preco_total","tipo_producao_default",
                 "perfil_margens","custos_administrativos_pct"} or k.startswith("margem_"):
            setattr(destino, k, valor)
    destino.preco_origem = destino.preco_total
    mapas = {V.__tablename__: {v: destino.id}}
    pais = []
    for cls, _ in GRUPOS:
        t = cls.__table__
        mapa = mapas[t.name] = {}
        for linha in grupos[t.name]:
            dados = _campos(cls, linha)
            if cls is M.OrcamentoItemConfiguracao:
                itens = mapas[I.__tablename__]
                antigo = linha["orcamento_item_id"]
                _copiar_desenho_3d(db, antigo, itens[antigo], itens,
                    {str(i):str(j) for i,j in mapas[L.__tablename__].items()}, retrato=cls(**dados))
                continue
            pai = dados.pop("linha_pai_id", None)
            for fk in t.foreign_keys:
                campo, alvo = fk.parent.name, fk.column.table.name
                if alvo in mapas and dados.get(campo) is not None:
                    dados[campo] = mapas[alvo][dados[campo]]
            obj = cls(**dados)
            db.add(obj)
            db.flush()
            mapa[linha["id"]] = obj.id
            if pai:
                pais.append((obj, pai))
        for obj, pai in pais:
            obj.linha_pai_id = mapas[L.__tablename__][pai]
        pais.clear()
        db.flush()
    OrcamentoHistoricoService(db).registar(destino.id, "versao",
        f"Recuperada do arquivo #{rid} de {origem.codigo_versao}.")
    db.flush()
    return nova


def verificar_copia(db, itens, linhas):
    """Compara com os valores persistidos, sem reaplicar tarifas ou margens."""
    if not itens:
        return
    db.flush()
    if len(set(itens.values())) != len(itens) or set(itens).intersection(itens.values()):
        raise ValueError("Identificadores de artigos repetidos na cópia.")
    donos = dict(db.execute(select(L.id, L.orcamento_item_id).where(
        L.orcamento_item_id.in_([*itens, *itens.values()]))).all())
    if (len(donos) != 2 * len(linhas)
            or set(donos) != set(linhas).union(linhas.values())
            or any(donos[a] not in itens or itens[donos[a]] != donos[b] for a, b in linhas.items())):
        raise ValueError("Linhas de custeio em falta, repetidas ou no artigo errado. Cópia cancelada.")
    campos_item = ("altura", "largura", "profundidade", "modalidade_custeio", "codigo", "quantidade", "preco_unitario", "preco_total", "ajuste_eur", "preco_manual")
    campos_linha = ("unidade", "descricao", "tipo_linha", "codigo", "ref_le", "quantidade", "comp", "larg", "esp",
                    "codigo_orlas", "coresp_orla_0_4", "coresp_orla_1_0", "preco_orla_0_4_m2",
                    "preco_orla_1_0_m2", "ml_orla_fina", "ml_orla_grossa", "custo_orlas", "excluir_orla",
                    "preco_liquido", "custo_total", "tempo_cnc", "tempo_manual", "ativo")
    for cls, mapa, campos in ((I, itens, campos_item), (L, linhas, campos_linha)):
        if not mapa:
            continue
        t = cls.__table__
        stmt = select(t.c.id, *(t.c[k] for k in campos)).where(
            t.c.id.in_([*mapa, *mapa.values()]))
        valores = {row[0]:row[1:] for row in db.execute(stmt)}
        if any(a not in valores or valores[a] != valores.get(b) for a,b in mapa.items()):
            raise ValueError("A cópia difere do custeio original. Operação cancelada antes de gravar.")

    if linhas:
        # Duas operações iguais também contam duas vezes. IDs técnicos mudam na cópia.
        from collections import Counter, defaultdict
        tabela = M.OrcamentoItemCusteioLinhaOperacao.__table__
        campos_op = [c for c in tabela.c if c.name not in
                     {"id", "linha_id", "created_at", "updated_at"}]
        por_linha = defaultdict(Counter)
        consulta = select(tabela.c.linha_id, *campos_op).where(
            tabela.c.linha_id.in_([*linhas, *linhas.values()]))
        for row in db.execute(consulta):
            por_linha[row[0]][tuple(row[1:])] += 1
        for origem, destino in linhas.items():
            if por_linha[origem] != por_linha[destino]:
                raise ValueError(f"Operações diferentes na linha {origem}. Cópia cancelada.")
        pais = dict(db.execute(select(L.id, L.linha_pai_id).where(
            L.id.in_([*linhas, *linhas.values()]))).all())
        for origem, destino in linhas.items():
            pai = pais[origem]
            if (pai is not None and pai not in linhas) or pais[destino] != linhas.get(pai):
                raise ValueError(f"Composição diferente na linha {origem}. Cópia cancelada.")
