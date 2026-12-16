"""Comparação dos padrões do orçamento, mantendo os itens gravados intactos."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select

from app.models import OrcamentoItem, OrcamentoVersao, OrcamentoValuesetLinha
from app.models.orcamento_item_configuracao import OrcamentoItemConfiguracao
from app.models.orcamento_valueset_linha_operacao import OrcamentoValuesetLinhaOperacao
from app.services.configurador_service import _atualizar_formato, estado_custeio
from app.services.orcamento_passos_dados_service import (
    itens_para_configurador, opcoes_valueset, valueset_simples, valueset_simples_do_item,
)
from app.services.orcamento_passos_service import _Edicao, bloqueio_3d, origens_seguras


def _validar_versao(db, versao_id):
    motivo = bloqueio_3d(db, versao_id)
    if motivo:
        raise ValueError(motivo)
    v = db.get(OrcamentoVersao, versao_id)
    if v.codigo_versao in {f"{n}_01" for n in range(261239, 261247)}:
        raise ValueError("Orçamento reservado. A comparação não está disponível.")
    if db.scalar(select(OrcamentoVersao.id).where(
            OrcamentoVersao.orcamento_id == v.orcamento_id,
            OrcamentoVersao.numero_versao > v.numero_versao).limit(1)):
        raise ValueError("Versão anterior. Abra a versão em trabalho.")


def _retrato(db, versao_id, escolhas):
    """Incluir prioridades secundárias e operações, mesmo com P1 inalterada."""
    vs = OrcamentoValuesetLinha
    op = OrcamentoValuesetLinhaOperacao
    reg = OrcamentoItemConfiguracao
    consulta = select(vs.id).where(vs.orcamento_versao_id == versao_id)
    dados = [versao_id, escolhas]
    for tabela, condicao in (
        (vs, vs.orcamento_versao_id == versao_id),
        (op, op.orcamento_valueset_linha_id.in_(consulta)),
    ):
        dados.append([tuple(l) for l in db.execute(select(tabela.__table__).where(
            condicao).order_by(tabela.id))])
    itens = {i["id"]: i for i in itens_para_configurador(db, versao_id)}
    desenhos = {}
    editor = _Edicao(db, versao_id)
    dados.append(editor.itens.get_margens_versao(versao_id))
    for r in db.scalars(select(reg).where(reg.orcamento_item_id.in_(itens)).order_by(reg.id)):
        cfg = _atualizar_formato(json.loads(r.config_json), r.versao_formato)
        chave = r.orcamento_item_id
        desenhos[chave] = cfg
        led = cfg.get("_item_led")
        estado = None
        if not led or (led in itens and led != chave and itens[led]["editavel"]):
            estado = estado_custeio(editor, chave, led)
        dados.append((chave, r.config_json, estado))
        if not origens_seguras(cfg) or not estado or estado != cfg.get("_estado") or cfg.get("_preservar"):
            itens[chave]["motivo"] = "Custeio protegido ou ligação por rever"
    dados.append(itens)
    token = hashlib.sha256(json.dumps(dados, sort_keys=True, default=str).encode()).hexdigest()
    return itens, desenhos, token


def _referencias(linhas):
    refs = {}
    for linha in linhas:
        if not linha["vs"]:
            continue
        chave = f"{linha['vs']} P{linha['prioridade'] or 1}"
        refs.setdefault(chave, set()).add(linha["ref"] or "sem referência")
    return {k: ", ".join(sorted(v)) for k, v in refs.items()}


def _medir(servico, db, versao_id, cfg, chave):
    # Cada montagem tem o seu savepoint. Os commits internos não passam deste limite.
    from app.services.orcamento_passos_service import _sessao
    ligacao = db.connection()
    ponto = ligacao.begin_nested()
    try:
        with _sessao(ligacao) as ensaio:
            resultado = servico._montar(versao_id, cfg, item_id=chave, gravar=False, ensaio=ensaio)
            valores = {}
            for tipo, parte in (("movel", resultado), ("led", resultado.led)):
                if parte:
                    item = ensaio.get(OrcamentoItem, parte.item_id, populate_existing=True)
                    custo = (parte.custo_produzido * item.quantidade).quantize(
                        Decimal("0.01"), rounding=ROUND_HALF_UP)
                    sem_preco = [l["ref"] for l in parte.linhas if l["ref"] and l["preco"] is None
                                 and l["tipo"] in ("PECA", "FERRAGEM", "ACESSORIO")]
                    valores[tipo] = dict(custo=custo, preco=item.preco_total, avisos=parte.avisos,
                                         refs=_referencias(parte.linhas), sem_preco=sem_preco)
            return valores
    finally:
        ponto.rollback()


def impacto_valueset(servico, versao_id, escolhas, base, *, confirmar=None):
    """Simular nos desenhos gravados ou confirmar apenas os padrões da versão."""
    if not escolhas:
        raise ValueError("Escolha pelo menos uma alteração ao ValueSet.")

    def executar(motor):
        db = motor.session
        _validar_versao(db, versao_id)
        atual = valueset_simples(db, versao_id)
        if any(atual.get(k) != base.get(k) for k in escolhas):
            raise ValueError("O ValueSet mudou noutro posto. Reabra antes de gravar.")
        itens, desenhos, token = _retrato(db, versao_id, escolhas)
        if confirmar is not None:
            if confirmar != token:
                raise ValueError("O orçamento ou as escolhas mudaram. Volte a simular a diferença.")
            servico.passos.aplicar_escolhas_vs(db, versao_id, escolhas, base)
            return

        linhas = {k: dict(id=k, nome=i["nome"], qt=i["qt"], motivo="Sem desenho 3D")
                  for k, i in itens.items()}
        for k, i in itens.items():
            if not i["editavel"]:
                linhas[k]["motivo"] = "Preço manual ou custeio especial"
        anteriores = opcoes_valueset(db, versao_id, todas=True)
        propostas = {}
        leds = Counter(c["_item_led"] for c in desenhos.values() if c.get("_item_led"))
        for k, cfg in desenhos.items():
            led = cfg.get("_item_led")
            ids = [k] + ([led] if led in itens and led != k else [])
            motivo = itens[k].get("motivo")
            if not itens[k]["editavel"]:
                motivo = linhas[k]["motivo"]
            if (bool(led) != bool(cfg.get("led_separado")) or led in desenhos
                    or leds[led] > 1 or k in leds):
                motivo = "Ligação LED por rever"
            if not cfg.get("desenho"):
                motivo = "Sem desenho 3D"
            if motivo:
                for i in ids:
                    linhas[i]["motivo"] = motivo
                continue
            proprias = cfg.get("vs") or {}
            refs = valueset_simples_do_item(db, k)
            herdar = [ch for ch in escolhas if ch not in proprias and
                      (ch not in refs or refs[ch] == atual.get(ch))]
            # A P2 das uniões pode vir da versão mesmo quando a P1 é própria.
            if not herdar and "FERRAGEM_UNIOES" not in escolhas:
                for i in ids:
                    linhas[i]["motivo"] = "Escolhas próprias do artigo"
                continue
            # Manter as restantes linhas do item. Comparar apenas as prioridades em análise.
            proposta = dict(cfg, herdar=[ch for ch in herdar if ch in atual], base_vs=atual)
            try:
                antes = _medir(servico, db, versao_id, proposta, k)
            except ValueError as erro:
                for i in ids:
                    linhas[i]["motivo"] = "Por verificar · " + str(erro)
                continue
            propostas[k] = (ids, proposta, antes, herdar)

        servico.passos.aplicar_escolhas_vs(db, versao_id, escolhas, base)
        db.expire_all()
        novo = valueset_simples(db, versao_id)
        totais = [Decimal(0)] * 4
        for k, (ids, proposta, antes, herdar) in propostas.items():
            proposta["base_vs"] = novo
            proposta["herdar"] = [ch for ch in herdar if ch in novo]
            try:
                depois = _medir(servico, db, versao_id, proposta, k)
            except ValueError as erro:
                for i in ids:
                    linhas[i]["motivo"] = "Por verificar · " + str(erro)
                continue
            for i in ids:
                tipo = "movel" if i == k else "led"
                a, b = antes[tipo], depois[tipo]
                sem_preco = sorted(set(a["sem_preco"] + b["sem_preco"]))
                if sem_preco or a["preco"] is None or b["preco"] is None:
                    linhas[i]["motivo"] = "Preço por verificar · " + ", ".join(sem_preco)
                    continue
                alteradas = []
                for ch in sorted(a["refs"].keys() | b["refs"].keys()):
                    x, y = a["refs"].get(ch, "—"), b["refs"].get(ch, "—")
                    if x != y:
                        alteradas.append(f"{ch.replace('_', ' ')} · {x} → {y}")
                valores = [a["custo"], b["custo"], a["preco"], b["preco"]]
                totais = [x + y for x, y in zip(totais, valores)]
                linhas[i].update(motivo="", artigo=k, led=i != k, valores=list(map(float, valores)),
                                 referencias=alteradas, avisos=list(dict.fromkeys(a["avisos"] + b["avisos"])))
        novas = opcoes_valueset(db, versao_id, todas=True)

        def resumo(opcoes, chave):
            return " / ".join(f"P{l['p'] or '—'} {l['ref']}" for l in opcoes.get(chave, [])) or "—"

        alteracoes = [dict(chave=ch, antes=resumo(anteriores, ch), depois=resumo(novas, ch),
                           local=bool(escolhas[ch].get("local")))
                      for ch in escolhas]
        return dict(token=token, linhas=list(linhas.values()), totais=list(map(float, totais)),
                    alteracoes=alteracoes)

    return servico.passos._em_transacao(versao_id, {}, {}, gravar=confirmar is not None, executar=executar)
