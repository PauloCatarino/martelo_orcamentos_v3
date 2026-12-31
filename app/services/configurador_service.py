"""Configurador 3D: guardar e ler o desenho de um item, e criar o item a partir dele (fase C).

O desenho (configuração) fica em ``orcamento_item_configuracoes``; as linhas de custeio
e o preço são criados pelo ``OrcamentoPassosService``, com os serviços normais do custeio.

A tabela é nova. Numa base onde a migração ainda não foi aplicada, o Martelo tem de
continuar a trabalhar: aqui, ler devolve ``None`` e guardar devolve ``False``, sem erro.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from decimal import Decimal
from typing import Any
from uuid import uuid4

from sqlalchemy import inspect, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session

from app.domain.configurador_traducao import artigo_de_configuracao
from app.models.orcamento_item_configuracao import OrcamentoItemConfiguracao
from app.services.orcamento_passos_service import ArtigoMontado, OrcamentoPassosService, _Edicao, _Montagem, _Refazer, origens_seguras

#: Formato atual do JSON da configuração. Subir quando o formato mudar e tratar as
#: versões antigas em ``_atualizar_formato``.
VERSAO_FORMATO = 1

_SEM_TABELA = (ProgrammingError, OperationalError)
#: Impressão digital das linhas de custeio no momento em que o configurador as gravou.
_MARCA = "_marca"


def assinatura_custeio(resultado: ArtigoMontado) -> str:
    """Compare the simulated breakdown without temporary database IDs or row order."""
    campos = ("u", "tipo", "cod", "vs", "ref", "un", "total_unidades",
              "c", "l", "e", "preco", "custo", "minutos", "cnc_min", "maquina", "ops_ativas", "detalhe_ops", "orlas")
    linhas = sorted(json.dumps([linha.get(k) for k in campos], default=str)
                    for linha in resultado.linhas)
    return hashlib.sha256("\n".join(linhas).encode()).hexdigest()


def _identidades_desenho(desenho):
    """Ordem das peças que originam as chaves posicionais do custeio."""
    def percorrer(no):
        if not isinstance(no, dict):
            return
        for campo in ("estrutura", "items", "kids"):
            for obj in no.get(campo) or []:
                yield campo, obj.get("id"), obj.get("tipo")
                yield from percorrer(obj)
        for campo in ("root", "sub"):
            yield from percorrer(no.get(campo))
    return list(percorrer(desenho))


def _medidas_originais(linha):
    return {"comp":linha.comp, "larg":linha.larg, "esp":linha.esp,
            "qt":str(Decimal(str(linha.qt_und or 0)).normalize())}


def _proteger_custeio(db, versao_id, item_id, led_id):
    """Manter o móvel, a opção e as respetivas linhas estáveis até ao fim da transação."""
    from app.models import (OrcamentoItem, OrcamentoItemCusteioLinha, OrcamentoItemCusteioLinhaOperacao,
                            OrcamentoItemValuesetLinha, OrcamentoItemValuesetLinhaOperacao)
    from app.services.orcamento_passos_dados_service import MODALIDADE_CUSTEIO_STANDARD

    ids = [item_id]
    if led_id:
        led = db.get(OrcamentoItem, led_id, with_for_update=True)
        if (not led or led_id == item_id or led.orcamento_versao_id != versao_id
                or led.preco_manual or led.modalidade_custeio != MODALIDADE_CUSTEIO_STANDARD):
            raise ValueError("A opção LED mudou ou está indisponível. Reabra e compare o artigo.")
        ids.append(led_id)
    for linha, operacao, fk in (
        (OrcamentoItemCusteioLinha, OrcamentoItemCusteioLinhaOperacao, "linha_id"),
        (OrcamentoItemValuesetLinha, OrcamentoItemValuesetLinhaOperacao, "orcamento_item_valueset_linha_id"),
    ):
        pais = db.scalars(select(linha.id).where(linha.orcamento_item_id.in_(ids))
                          .order_by(linha.id).with_for_update()).all()
        if pais:
            db.scalars(select(operacao.id).where(getattr(operacao, fk).in_(pais))
                       .order_by(operacao.id).with_for_update()).all()


def estado_custeio(editor, item_id, led_id=None):
    """Fingerprint independent of item/line IDs, including manual exclusions and local options."""
    from app.repositories.orcamento_item_valueset_linha_repository import OrcamentoItemValuesetLinhaRepository
    from app.services.orcamento_item_valueset_linha_service import SNAPSHOT_FIELDS

    def valores(obj, campos):
        def normalizar(v):
            return f"{v.normalize():f}" if isinstance(v, Decimal) else v
        return [normalizar(getattr(obj, campo)) for campo in campos]

    def resumo(chave):
        item = editor._item(chave)
        dados = valores(item, "codigo item descricao altura largura profundidade quantidade preco_unitario ajuste_eur".split())
        linhas = editor.custeio.repository.list_active_by_orcamento_item(chave)
        campos = ("tipo_linha codigo descricao descricao_livre chave_valueset ref_le descricao_no_orcamento "
                  "unidade preco_liquido qt_mod qt_und quantidade comp larg esp comp_real larg_real esp_real "
                  "codigo_orlas coresp_orla_0_4 coresp_orla_1_0 preco_orla_0_4_m2 preco_orla_1_0_m2 "
                  "ml_orla_fina ml_orla_grossa custo_orla_fina custo_orla_grossa "
                  "custo_total excluir_mp excluir_orla excluir_ferragem excluir_producao excluir_acabamento "
                  "excluir_mo maquina operacoes minutos_unitarios tempo_manual tempo_cnc tempo_corte tempo_orlagem "
                  "tempo_montagem tempo_setup acabamento_face_sup acabamento_face_inf observacoes").split()
        vs = OrcamentoItemValuesetLinhaRepository(editor.session).list_active_by_orcamento_item(chave)
        colunas = ("chave", "codigo_opcao", "nome_opcao", "prioridade", "padrao", *SNAPSHOT_FIELDS)
        from app.models import OrcamentoItemCusteioLinhaOperacao, OrcamentoItemValuesetLinhaOperacao

        def operacoes(cls, fk, pais):
            ids = {p.id: i for i, p in enumerate(pais)}
            if not ids:
                return []
            campos_op = [c.name for c in cls.__table__.columns
                         if c.name not in {"id", fk, "created_at", "updated_at"}]
            ops = editor.session.scalars(select(cls).where(getattr(cls, fk).in_(ids)))
            return sorted(json.dumps([ids[getattr(op, fk)], valores(op, campos_op)], default=str)
                          for op in ops)

        res = [dados, [valores(l, campos) for l in linhas],
               sorted(json.dumps(valores(v, colunas), default=str) for v in vs)]
        ops = operacoes(OrcamentoItemCusteioLinhaOperacao, "linha_id", linhas)
        ops_vs = operacoes(OrcamentoItemValuesetLinhaOperacao, "orcamento_item_valueset_linha_id", vs)
        if ops or ops_vs:
            res.extend([ops, ops_vs])
        # Um bloqueio manual pode não alterar o total. Sem marcas, conservar a assinatura antiga.
        manuais = [(i, marcas, valores(l, ("fator_serie",)))
                   for i, l in enumerate(linhas)
                   if (marcas := _protecoes_linha(l)) or l.fator_serie is not None]
        if manuais:
            res.append({"manuais": manuais})
        return res

    dados = [resumo(item_id), resumo(led_id) if led_id else None]
    return hashlib.sha256(json.dumps(dados, default=str).encode()).hexdigest()


class ItemAlteradoNoCusteio(ValueError):
    """The item was edited in the costing table after the configurator saved it."""

    def __init__(self, mensagem, estado=None):
        super().__init__(mensagem)
        self.estado = estado


def _protecoes_linha(linha):
    """Incluir no plano de confirmação sem invalidar as assinaturas de desenhos antigos."""
    return [campo for campo in (
        "override_manual", "material_editado_localmente", "quantidade_editada_localmente",
        "acabamento_editado_localmente", "editado_localmente",
    ) if getattr(linha, campo, False)]


def _custo_componente(linha, categoria, campo):
    total = getattr(linha, campo) or Decimal(0)
    if categoria == "Orlas":
        total += linha.custo_orlagem or Decimal(0)
    return total


def _alteracoes_componentes(l, b):
    """Só compara origens únicas e campos da categoria escolhida."""
    if (l.tipo_linha != b.tipo_linha or l.codigo != b.codigo or
            l.chave_valueset != b.chave_valueset or l.unidade != b.unidade or
            l.qt_mod != b.qt_mod or l.override_manual or l.fator_serie != b.fator_serie):
        return
    if l.tipo_linha in ("FERRAGEM", "ACESSORIO"):
        if (l.excluir_ferragem or not b.ref_le or b.ref_le=="PORTA_ARO" or
                not b.custo_ferragem or b.custo_ferragem<=0 or not b.quantidade or
                l.desperdicio_percentagem != b.desperdicio_percentagem or
                l.custo_producao or l.custo_mp or l.custo_acabamento or l.custo_orlas):
            return
        if l.ref_le==b.ref_le and l.quantidade==b.quantidade:
            return
        yield ("Ferragem", "materia_prima_id ref_materia_prima descricao_materia_prima ref_le "
               "descricao_no_orcamento preco_liquido familia_materia_prima tipo_materia_prima "
               "qt_und quantidade consumo_ml_unitario consumo_ml_total custo_ferragem",
               "custo_ferragem", lambda x:f"{x.ref_le} · {x.descricao_no_orcamento or x.descricao} × {x.quantidade}")
        return
    if l.excluir_producao or l.excluir_mo:
        return
    if l.tipo_linha=="OPERACAO_MANUAL":
        if (l.descricao==b.descricao and b.custo_producao and b.custo_producao>0 and
                b.tempo_manual and b.tempo_manual>0):
            yield ("Operação", "def_maquina_id maquina minutos_unitarios tempo_manual tempo_calculado "
                   "qt_und quantidade custo_montagem_manual custo_cnc tempo_cnc custo_producao",
                   "custo_producao", lambda x:f"{x.maquina} · {x.tempo_manual} min ({x.quantidade} un.)")
        return
    if (l.tipo_linha!="PECA" or not l.ref_le or l.ref_le!=b.ref_le or
            (l.comp_real,l.larg_real,l.esp_real,l.quantidade)!=(b.comp_real,b.larg_real,b.esp_real,b.quantidade)):
        return
    from app.domain.orlas import digitos_orla
    digitos = digitos_orla(b.codigo_orlas or "0000")
    valida = (digitos and all(d in (0,1,2) for d in digitos)
              and (1 not in digitos or (b.coresp_orla_0_4 and (b.custo_orla_fina or 0)>0))
              and (2 not in digitos or (b.coresp_orla_1_0 and (b.custo_orla_grossa or 0)>0)))
    if valida and not l.excluir_orla and b.custo_orlas and b.custo_orlas>0:
        yield ("Orlas", "codigo_orlas coresp_orla_0_4 coresp_orla_1_0 preco_orla_0_4_m2 "
               "preco_orla_1_0_m2 ml_orla_fina ml_orla_grossa custo_orla_fina custo_orla_grossa "
               "custo_orlas tempo_orlagem custo_orlagem", "custo_orlas",
               lambda x:f"{x.codigo_orlas} · {x.coresp_orla_0_4 or '—'} / {x.coresp_orla_1_0 or '—'}")
    if b.custo_cnc and b.custo_cnc>0 and b.tempo_cnc and b.tempo_cnc>0 and l.maquina==b.maquina:
        yield ("CNC", "tempo_cnc custo_cnc", "custo_cnc", lambda x:f"{x.tempo_cnc or 0} min")


class ConfiguradorService:
    """Save, read and build budget items from a 3D configuration."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self.passos = OrcamentoPassosService(engine)

    # ---- preço e criação -------------------------------------------------
    def simular(
        self, orcamento_versao_id: int, config: dict, vs_orcamento: dict | None = None
    ) -> ArtigoMontado:
        return self._montar(orcamento_versao_id, config, gravar=False, vs=vs_orcamento,
                            item_id=config.get("item_base"))

    def criar(self, orcamento_versao_id: int, config: dict) -> ArtigoMontado:
        return self._montar(orcamento_versao_id, config, gravar=True)

    def atualizar(
        self, orcamento_versao_id: int, orcamento_item_id: int, config: dict,
        forcar: bool = False, revisao: str | None = None, substituir: bool = False,
    ) -> ArtigoMontado:
        """``substituir``: o utilizador pediu para deitar fora as linhas do custeio (manuais incluidas) e refazer pelo desenho."""
        return self._montar(orcamento_versao_id, config, gravar=True,
                            item_id=orcamento_item_id, forcar=forcar, revisao=revisao, substituir=substituir)

    def precos_linhas(self, versao_id, item_id, config, revisao, aceites=(), confirmar=None, *, componentes=False):
        """A simulação é descartada antes de abrir a transação de preços."""
        from app.models import OrcamentoItem, OrcamentoItemCusteioLinha as Linha
        from app.services.orcamento_passos_dados_service import MODALIDADE_CUSTEIO_STANDARD
        from app.services.orcamento_historico_service import OrcamentoHistoricoService
        from app.domain.custos import calcular_custo_ferragem, calcular_custo_ml, calcular_custo_mp
        from collections import Counter

        if config.get("item_base") != item_id:
            raise ValueError("Selecione o artigo associado ao desenho.")
        amostra = {}
        simulado = self._montar(versao_id, config, gravar=False, item_id=item_id,
                                amostra=amostra if componentes else None)
        sugestoes = {l["k"]:l for l in simulado.linhas if l.get("k")}
        frequencias = Counter(l["k"] for l in simulado.linhas)
        selecao = set(aceites)

        def executar(motor):
            db = motor.session
            item = db.get(OrcamentoItem, item_id, with_for_update=True)
            if (not item or item.orcamento_versao_id != versao_id or item.preco_manual
                    or item.modalidade_custeio != MODALIDADE_CUSTEIO_STANDARD):
                raise ValueError("O artigo não admite atualização de preços pelo 3D.")
            reg = db.scalar(select(OrcamentoItemConfiguracao).where(
                OrcamentoItemConfiguracao.orcamento_item_id == item_id).with_for_update())
            antigo = json.loads(reg.config_json) if reg else {}
            if not origens_seguras(antigo) or not revisao or antigo.get("_revisao") != revisao:
                raise ValueError("Desenho sem ligação segura ou revisão diferente. Reabra o artigo.")
            if _identidades_desenho(antigo.get("desenho")) != _identidades_desenho(config.get("desenho")):
                raise ValueError("A composição do desenho mudou. Compare numa nova versão.")
            if confirmar is not None:
                _proteger_custeio(db, versao_id, item_id, antigo.get("_item_led"))
            motor.chaves = {int(i): k for i,k in antigo["_origens"].items()}
            contagem = Counter(motor.chaves.values())
            linhas = db.scalars(select(Linha).where(Linha.orcamento_item_id == item_id,
                Linha.ativo.is_(True)).order_by(Linha.id).with_for_update()).all()
            estado = estado_custeio(motor,item_id,antigo.get("_item_led"))
            if confirmar is not None and confirmar.get("estado") != estado:
                raise ValueError("O custeio mudou. Volte a comparar.")
            antes = str(item.preco_unitario)
            propostas, historico, divergencias, protegidas = [], [], [], []
            for l in linhas:
                chave = motor.chaves.get(l.id)
                b = sugestoes.get(chave)
                if not b or frequencias[chave]!=1 or contagem[chave]!=1:
                    continue
                protecoes = _protecoes_linha(l)
                rotulo = f"{chave} · {l.codigo or l.descricao} · {l.ref_le or 'sem referência'}"
                if l.override_manual:
                    protegidas.append(f"{rotulo} · bloqueio manual")
                    continue
                # A mesma placa livre pode identificar acabamentos diferentes em dois ValueSets.
                if (l.tipo_linha == "PECA" and l.ref_le and l.ref_le == b["ref"]
                        and (l.descricao_no_orcamento or "").strip().casefold()
                        != (b["mat"] or "").strip().casefold()):
                    divergencias.append(f"{chave} · {l.ref_le} · {l.descricao_no_orcamento or 'sem descrição'}"
                                        f" → {b['mat'] or 'sem descrição'}")
                    continue
                if componentes:
                    alvo = amostra.get(chave)
                    if alvo is None:
                        continue
                    if l.tipo_linha in ("FERRAGEM", "ACESSORIO", "OPERACAO_MANUAL"):
                        if l.quantidade_editada_localmente and (l.qt_und, l.quantidade) != (alvo.qt_und, alvo.quantidade):
                            protegidas.append(f"{rotulo} · quantidade manual {l.quantidade} (proposta {alvo.quantidade})")
                            continue
                        if l.material_editado_localmente and l.ref_le != alvo.ref_le:
                            protegidas.append(f"{rotulo} · referência manual (proposta {alvo.ref_le})")
                            continue
                    for categoria, campos, custo, resumo in _alteracoes_componentes(l,alvo):
                        if categoria == "Ferragem" and l.material_editado_localmente and (
                                l.preco_liquido != alvo.preco_liquido or
                                l.descricao_no_orcamento != alvo.descricao_no_orcamento):
                            protegidas.append(f"{rotulo} · preço ou descrição manual")
                            continue
                        valores = {k:getattr(alvo,k) for k in campos.split()}
                        if all(getattr(l,k)==v for k,v in valores.items()):
                            continue
                        k = categoria+" · "+chave
                        nome = f"{l.codigo or l.descricao} · {resumo(l)} → {resumo(alvo)}"
                        anterior = _custo_componente(l, categoria, custo)
                        novo = _custo_componente(alvo, categoria, custo)
                        propostas.append(dict(chave=k,nome=nome,medidas=[],qt=str(l.quantidade),
                            qt_nova=str(alvo.quantidade), unidade=l.unidade or "",anterior=str(anterior),
                            novo=str(novo), impacto=str(novo-anterior), manual=bool(protecoes), protecoes=protecoes,
                            assinatura=hashlib.sha256(json.dumps(valores,default=str,sort_keys=True).encode()).hexdigest()))
                        if k not in selecao:
                            continue
                        historico.append(f"{k} · {nome} · {anterior} → {novo} €")
                        if categoria in ("Orlas","CNC"):
                            parcial = "custo_orlagem" if categoria=="Orlas" else "custo_cnc"
                            total = (l.custo_producao or 0)-(getattr(l,parcial) or 0)+(getattr(alvo,parcial) or 0)
                            if total < 0:
                                raise ValueError("Custo de produção em conflito. Reveja o custeio.")
                            l.custo_producao = total
                        if categoria=="Ferragem":
                            l.material_editado_localmente = True
                            l.quantidade_editada_localmente = True
                        for campo,valor in valores.items():
                            setattr(l,campo,valor)
                        l.editado_localmente = True
                        l.custo_total = motor.custeio._custo_total_da_linha(l)
                    continue
                if (l.tipo_linha not in ("PECA","FERRAGEM","ACESSORIO") or not l.ref_le
                        or (l.tipo_linha,l.codigo or "",l.ref_le,l.unidade,l.chave_valueset) !=
                           (b["tipo"],b["cod"],b["ref"],b["un"],b["vs"])
                        or (l.ref_le == "PORTA_ARO" and l.descricao_no_orcamento != b["mat"])
                        or not b["preco"] or b["preco"] <= 0):
                    continue
                novo = Decimal(str(b["preco"]))
                if novo == l.preco_liquido:
                    continue
                args = (l.quantidade,novo,l.desperdicio_percentagem)
                mp,_ = calcular_custo_mp(l.area_m2,*args,l.unidade)
                if mp is not None:
                    campo,custo,excluido = "custo_mp",mp,l.excluir_mp
                else:
                    custo,_ = calcular_custo_ferragem(*args,l.unidade)
                    if custo is None:
                        _,_,_,custo,_ = calcular_custo_ml(l.unidade,l.consumo_ml_unitario,
                            l.comp_real,l.larg_real,*args)
                    campo,excluido = "custo_ferragem",l.excluir_ferragem
                if excluido or custo is None or custo <= 0:
                    continue
                nome = " · ".join(filter(None,[l.codigo,l.ref_le,l.descricao_no_orcamento or l.descricao]))
                propostas.append(dict(chave=chave, nome=nome, unidade=l.unidade, qt=str(l.quantidade),
                    medidas=[str(x) for x in (l.comp_real,l.larg_real) if x is not None],
                    anterior=str(l.preco_liquido) if l.preco_liquido is not None else None,
                    novo=str(novo), manual=bool(protecoes), protecoes=protecoes,
                    impacto=str(custo-(getattr(l,campo) or Decimal(0)))))
                if chave in selecao:
                    historico.append(f"{chave} {nome} · {l.preco_liquido} → {novo} €/{l.unidade}")
                    l.preco_liquido = novo
                    setattr(l,campo,custo)
                    l.material_editado_localmente = True
                    l.editado_localmente = True
                    db.flush()
                    db.refresh(l)
                    l.custo_total = motor.custeio._custo_total_da_linha(l)
            if len(historico)!=len(selecao):
                raise ValueError("A seleção deixou de corresponder ao custeio. Volte a comparar.")
            if not selecao:
                if confirmar is not None:
                    raise ValueError("Nenhum preço selecionado.")
                return {"linhas":propostas,"antes":antes,"divergencias":divergencias,"protegidas":protegidas}
            db.flush()
            preco = motor.itens.recalcular_preco_item(item_id)
            db.expire_all()
            plano = dict(estado=estado, revisao=revisao, aceites=sorted(selecao), linhas=propostas, divergencias=divergencias, protegidas=protegidas,
                         antes=antes, depois=str(preco.preco_unitario),
                         resultado=estado_custeio(motor,item_id,antigo.get("_item_led")))
            if confirmar is None:
                return plano
            if confirmar != plano:
                raise ValueError("O custeio ou a proposta mudou. Volte a comparar.")
            antigo.update(_estado=plano["resultado"],_marca=motor.ler(item_id)["marca"],
                          _preservar=True,_revisao=uuid4().hex)
            reg.config_json = json.dumps(antigo,ensure_ascii=False)
            for linha in historico:
                OrcamentoHistoricoService(db).registar(versao_id,"custeio_3d",
                    f"Alteração 3D · {item.codigo} · {linha}")
            db.commit()
            return {"preco":float(preco.preco_unitario),"revisao":antigo["_revisao"]}

        return self.passos._em_transacao(versao_id,{"item_id":item_id},{},
            gravar=confirmar is not None,executar=executar)

    def seletiva(self, versao_id, item_id, config, revisao, *, confirmar=None):
        """Apply only unambiguous measure deltas to existing rows. Preview always rolls back."""
        from app.models import OrcamentoItem
        from app.services.orcamento_passos_dados_service import MODALIDADE_CUSTEIO_STANDARD

        def executar(motor):
            db = motor.session
            item = db.get(OrcamentoItem, item_id, with_for_update=True)
            if (not item or item.orcamento_versao_id != versao_id or item.preco_manual
                    or item.modalidade_custeio != MODALIDADE_CUSTEIO_STANDARD):
                raise ValueError("Item indisponível para atualização seletiva.")
            reg = db.scalar(select(OrcamentoItemConfiguracao).where(
                OrcamentoItemConfiguracao.orcamento_item_id == item_id).with_for_update())
            preco_antes = item.preco_unitario
            antigo = json.loads(reg.config_json) if reg else {}
            if not origens_seguras(antigo):
                raise ValueError("Desenho sem ligação segura às linhas. Mantenha o custeio ou teste numa nova versão.")
            if revisao != antigo.get("_revisao") or config.get("item_base") != item_id:
                raise ValueError("Artigo ou revisão diferente. Reabra o desenho.")
            led = antigo.get("_item_led")
            if confirmar is not None:
                _proteger_custeio(db, versao_id, item_id, antigo.get("_item_led"))
            estado = estado_custeio(motor, item_id, led)
            if confirmar is not None and confirmar.get("estado") != estado:
                raise ValueError("O custeio mudou. Volte a comparar.")
            antes, depois = map(artigo_de_configuracao, (antigo, config))
            if _identidades_desenho(antigo.get("desenho")) != _identidades_desenho(config.get("desenho")):
                raise ValueError("A ordem ou a identidade das peças mudou. Custeio mantido.")
            for chave in ("led_separado", "vs", "herdar", "base_vs"):
                if antigo.get(chave) != config.get(chave):
                    raise ValueError("Alteração de LED ou ValueSet. Reveja numa versão separada.")
            if antes.get("mods") != depois.get("mods") or antes.get("ops") != depois.get("ops"):
                raise ValueError("Módulos ou operações diferentes. Compare a substituição completa.")
            motor.chaves = {int(i): k for i,k in antigo["_origens"].items()}
            linhas = motor.custeio.repository.list_active_by_orcamento_item(item_id)
            principais = {}
            for linha in linhas:
                if linha.id in motor.chaves and not linha.linha_pai_id:
                    u = motor.chaves[linha.id].split(":")[0]
                    principais.setdefault(u, []).append(linha)
            mudancas = []
            for grupo in ("zonas", "pecas"):
                velhas, novas = antes[grupo], depois[grupo]
                if len(velhas) != len(novas):
                    raise ValueError("Há peças ou zonas novas ou removidas. Preserve o original e compare numa cópia.")
                for a,b in zip(velhas, novas):
                    if a == b:
                        continue
                    delta = {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}
                    if not delta <= {"comp","larg","esp","qt"} or any(b.get(k) in ("",None) for k in delta):
                        raise ValueError("A composição ou a referência da peça mudou. Atualização seletiva indisponível.")
                    candidatos = principais.get(a["u"], [])
                    if len(candidatos) != 1:
                        raise ValueError("Linha ausente ou ambígua. Custeio mantido.")
                    l = candidatos[0]
                    if l.override_manual or ("qt" in delta and l.quantidade_editada_localmente):
                        raise ValueError(f"{l.codigo or a['u']} tem uma proteção manual. Custeio mantido.")
                    anterior = antigo["_medidas"].get(str(l.id))
                    if not anterior or any(anterior[k] != _medidas_originais(l)[k] for k in delta):
                        raise ValueError(f"{l.codigo or a['u']} tem uma medida editada manualmente. Custeio mantido.")
                    mudancas.append((l, {k:b[k] for k in delta}))
            dimensoes = {}
            for k, campo in (("H","altura"),("L","largura"),("P","profundidade"),("qt","quantidade")):
                if antes[k] != depois[k]:
                    if led or Decimal(str(antes[k])) != getattr(item,campo):
                        raise ValueError("Medidas do item em conflito ou LED associado. Reveja numa cópia.")
                    dimensoes[k] = depois[k]
            if not mudancas and not dimensoes:
                raise ValueError("Sem alterações de medidas ou quantidades a aplicar.")
            alteracoes = [f"Artigo · {k} · {antes[k]} → {valor}" for k, valor in dimensoes.items()]
            for l, delta in mudancas:
                medidas = _medidas_originais(l)
                for k, valor in sorted(delta.items()):
                    alteracoes.append(f"{l.codigo or l.descricao} · {l.ref_le or ''} · {k} · {medidas[k]} → {valor}")
            if dimensoes:
                motor._dados_do_item(item, dimensoes)
            for l, delta in mudancas:
                motor._medidas(l, delta)
            resultado = motor._acabar(item_id, {})
            assinatura = assinatura_custeio(resultado)
            plano = {"alteracoes": alteracoes, "estado":estado, "composicao":assinatura, "preco":str(resultado.preco_unitario),
                     "desenho":hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest()}
            if confirmar is not None:
                if confirmar != plano:
                    raise ValueError("Proposta alterada. Volte a comparar antes de gravar.")
                db.expire_all()
                info = {**antigo, **{k:v for k,v in config.items() if not k.startswith("_") and k!="item_base"}}
                info["_revisao"] = uuid4().hex
                info["_marca"] = motor.ler(item_id)["marca"]
                # Uma alteração seletiva nunca torna seguro refazer as linhas manuais.
                info["_preservar"] = bool(antigo.get("_preservar") or antigo.get("_estado") != estado)
                info["_estado"] = estado_custeio(motor, item_id, led)
                for l, delta in mudancas:
                    for k in delta:
                        info["_medidas"][str(l.id)][k] = _medidas_originais(motor.custeio.repository.get_by_id(l.id))[k]
                from app.services.orcamento_historico_service import OrcamentoHistoricoService
                OrcamentoHistoricoService(db).registar(versao_id, "custeio_3d",
                    f"3D seletivo · {item.codigo} · {preco_antes} → {resultado.preco_unitario} €/un. " +
                    " | ".join(alteracoes)[:6000])
                reg.config_json = json.dumps(info,ensure_ascii=False)
                db.commit()
                resultado = replace(resultado,revisao=info["_revisao"])
            return resultado, plano, len(mudancas)

        return self.passos._em_transacao(versao_id, {"item_id":item_id}, {},
                                         gravar=confirmar is not None, executar=executar)

    def _montar(self, versao_id, config, *, gravar, item_id=None, forcar=False,
                revisao=None, vs=None, amostra=None, ensaio=None, substituir=False):
        from app.services.orcamento_passos_dados_service import valueset_simples, valueset_simples_do_item

        artigo = artigo_de_configuracao(config)
        opcao = config.get("led_separado")
        led = artigo_de_configuracao(opcao) if opcao else None
        if item_id:
            artigo.update(item_id=item_id, refazer=True)

        def executar(motor):
            session = motor.session
            dados = dict(artigo)
            estado = None
            preco_antes = None
            if item_id:
                from app.models import OrcamentoItem
                from app.services.orcamento_passos_dados_service import MODALIDADE_CUSTEIO_STANDARD
                original = session.get(OrcamentoItem, item_id, with_for_update=gravar)
                if original is None or original.orcamento_versao_id != versao_id:
                    raise ValueError("Item indisponível neste orçamento.")
                preco_antes = original.preco_unitario
                if original.preco_manual or original.modalidade_custeio != MODALIDADE_CUSTEIO_STANDARD:
                    raise ValueError("Este item não admite custeio 3D standard.")
                dados.update(codigo=original.codigo, nome=original.item)
                if not valueset_simples_do_item(session, item_id):
                    from app.services.orcamento_item_valueset_linha_service import OrcamentoItemValuesetLinhaService
                    OrcamentoItemValuesetLinhaService(session).criar_a_partir_do_orcamento(item_id)
            escolhas = dict(dados.get("vs") or {})
            herdar = config.get("herdar") or []
            if herdar or "base_vs" in config:
                orc = valueset_simples(session, versao_id)
                if config.get("base_vs", orc) != orc:
                    raise ValueError("O ValueSet do orçamento mudou. Reabra para obter as referências atuais.")
                anteriores = valueset_simples_do_item(session, item_id) if item_id else orc
                if item_id and herdar:
                    from app.services.orcamento_passos_service import _prioridade, normalize_valueset_key
                    from app.repositories.orcamento_valueset_linha_repository import OrcamentoValuesetLinhaRepository
                    from app.repositories.orcamento_item_valueset_linha_repository import OrcamentoItemValuesetLinhaRepository
                    linhas = OrcamentoValuesetLinhaRepository(session).list_by_orcamento_versao(versao_id)
                    itens = OrcamentoItemValuesetLinhaRepository(session).list_active_by_orcamento_item(item_id)
                    atuais = {}
                    for l in sorted(itens, key=_prioridade):
                        if l.ativo and l.ref_le:
                            atuais.setdefault(normalize_valueset_key(l.chave), l)
                    for l in sorted(linhas, key=_prioridade):
                        chave = normalize_valueset_key(l.chave)
                        if chave not in herdar or not l.ativo or not l.ref_le or orc.get(chave) != l.ref_le:
                            continue
                        atual = atuais.get(chave)
                        if l.origem_dados == "EDITADO_LOCALMENTE" or (
                            atual and atual.origem_dados == "EDITADO_LOCALMENTE"
                        ):
                            escolhas.setdefault(chave, {"ref": l.ref_le, "_herdada": l})
                for chave in herdar:
                    if chave not in orc:
                        raise ValueError(f"ValueSet sem referência para {chave}")
                    if anteriores.get(chave) != orc[chave]:
                        escolhas.setdefault(chave, {"ref": orc[chave]})
            dados["vs"] = escolhas
            if not gravar:
                principal = motor.montar(dados, vs or {})
                if amostra is not None:
                    from types import SimpleNamespace
                    from app.models import OrcamentoItemCusteioLinha as Linha
                    session.flush()
                    session.expire_all()
                    for l in session.scalars(select(Linha).where(Linha.orcamento_item_id==principal.item_id, Linha.ativo.is_(True))):
                        if l.id in motor.chaves:
                            amostra[motor.chaves[l.id]] = SimpleNamespace(**{
                                col.key:getattr(l,col.key) for col in l.__table__.columns})
                if led:
                    return replace(principal, led=_Montagem(session, versao_id).montar(led, {}))
                return principal

            tabela = inspect(session.connection()).has_table(OrcamentoItemConfiguracao.__tablename__)
            if not tabela:
                if item_id or "desenho" in config:
                    raise ValueError("Não existe tabela para guardar o desenho 3D. Aplique a migração.")
                return motor.montar(dados, {})  # compatibilidade com artigos antigos sem desenho
            editor = _Edicao(session, versao_id)
            linha = None
            anterior = {}
            if item_id:
                linha = session.scalar(select(OrcamentoItemConfiguracao).where(
                    OrcamentoItemConfiguracao.orcamento_item_id == item_id
                ).with_for_update())
                if linha is None:
                    _proteger_custeio(session, versao_id, item_id, None)
                    estado = estado_custeio(editor, item_id)
                    atual = editor.ler(item_id)
                    token = "pedido-" + str(atual["marca"])
                    if revisao != token:
                        raise ValueError("O item mudou ou perdeu o desenho. Reabra o orçamento.")
                    if forcar and revisao is not None and config.get("_confirmado") != estado:
                        raise ValueError("O custeio mudou. Volte a comparar.")
                    if atual["linhas"] and not substituir:
                        raise ItemAlteradoNoCusteio(
                            "Este item já tem custeio. As linhas existentes foram mantidas.", estado
                        )
                    anterior = {"_revisao": token}
                else:
                    anterior = _atualizar_formato(json.loads(linha.config_json), linha.versao_formato)
                if revisao is not None and revisao != anterior.get("_revisao", "inicial"):
                    raise ValueError("O desenho foi atualizado noutro posto. Reabra e compare o rascunho.")
                marca = anterior.get(_MARCA)
            id_led = anterior.get("_item_led")
            if id_led and not led:
                raise ValueError("Já existe uma opção LED separada. Reveja o item antes de mudar de modalidade.")
            if linha is not None:
                _proteger_custeio(session, versao_id, item_id, id_led)
                estado = estado_custeio(editor, item_id, id_led)
                if forcar and revisao is not None and config.get("_confirmado") != estado:
                    raise ValueError("O custeio mudou. Volte a comparar.")
                if not substituir and (
                        not origens_seguras(anterior) or anterior.get("_preservar") or anterior.get("_estado") != estado or
                        marca != editor.ler(item_id)["marca"] or
                        (id_led and editor.ler(id_led)["marca"] != anterior.get("_marca_led"))):
                    raise ItemAlteradoNoCusteio(
                        "Custeio protegido. O item foi alterado no custeio ou é de uma versão anterior "
                        "sem conferência completa. Mantiveram-se o móvel e a opção LED.",
                        estado,
                    )
            montado = motor.montar(dados, {})
            info = {k: v for k, v in config.items() if not k.startswith("_") and k != "item_base"}
            if led:
                if id_led:
                    iluminacao = _Refazer(session, versao_id).montar(dict(led, item_id=id_led), {})
                else:
                    iluminacao = _Montagem(session, versao_id).montar(led, {})
                session.expire_all()
                info["_item_led"] = iluminacao.item_id
                info["_marca_led"] = editor.ler(iluminacao.item_id)["marca"]
                montado = replace(montado, led=iluminacao)
            session.expire_all()
            for nome, resultado in (("movel", montado), ("led", montado.led)):
                previsto = (config.get("_previsto") or {}).get(nome)
                if previsto is not None and (
                    resultado is None or
                    abs(resultado.preco_unitario - Decimal(str(previsto))) >= Decimal("0.005")
                ):
                    raise ValueError(f"O preço de {nome} mudou desde a simulação. Nada gravado. Volte a simular.")
                assinaturas = config.get("_composicao")
                if assinaturas is not None:
                    atual = assinatura_custeio(resultado) if resultado else None
                    if assinaturas.get(nome) != atual:
                        raise ValueError(f"A composição do custeio de {nome} mudou desde a simulação. "
                                         "Nada gravado. Volte a simular.")
            info["_origens"] = {str(i):k for i,k in motor.chaves.items()}
            info["_medidas"] = {str(l.id):_medidas_originais(l) for l in
                                motor.custeio.repository.list_active_by_orcamento_item(montado.item_id)
                                if l.id in motor.chaves and not l.linha_pai_id}
            info["_estado"] = estado_custeio(editor, montado.item_id, montado.led.item_id if montado.led else None)
            nova = uuid4().hex
            marca = editor.ler(montado.item_id)["marca"]
            if linha is None:
                linha = OrcamentoItemConfiguracao(orcamento_item_id=montado.item_id)
                session.add(linha)
            linha.versao_formato = VERSAO_FORMATO
            linha.config_json = json.dumps({**info, _MARCA: marca, "_revisao": nova},
                                           ensure_ascii=False, separators=(",", ":"))
            from app.services.orcamento_historico_service import OrcamentoHistoricoService
            acao = ("Custeio substituído pelo desenho" if substituir else "Atualização") if item_id else "Criação"
            OrcamentoHistoricoService(session).registar(versao_id, "custeio_3d",
                f"3D · {acao} · {montado.item_id} · {config.get('nome', '')} · "
                f"{preco_antes if preco_antes is not None else 'novo'} → {montado.preco_unitario} €/un.")
            session.commit()  # liberta o savepoint, a transação exterior confirma tudo
            return replace(montado, revisao=nova)

        if ensaio is not None:
            if gravar or not item_id:
                raise ValueError("A prévia do orçamento só admite simular itens existentes.")
            return executar(_Refazer(ensaio, versao_id))
        return self.passos._em_transacao(versao_id, artigo, {}, gravar=gravar, executar=executar)

    # ---- desenho ---------------------------------------------------------
    def guardar(self, orcamento_item_id: int, config: dict) -> bool:
        """Write (or replace) the drawing of one item; False if the table is missing."""
        texto = json.dumps(config, ensure_ascii=False, separators=(",", ":"))
        try:
            with Session(self.engine, future=True) as session:
                from app.models import OrcamentoItem
                from app.services.orcamento_passos_service import bloqueio_3d
                item = session.get(OrcamentoItem, orcamento_item_id)
                if not item:
                    raise ValueError("Item inexistente.")
                bloqueio_3d(session, item.orcamento_versao_id, escrita=True)
                linha = session.scalar(
                    select(OrcamentoItemConfiguracao).where(
                        OrcamentoItemConfiguracao.orcamento_item_id == orcamento_item_id
                    )
                )
                if linha is None:
                    session.add(
                        OrcamentoItemConfiguracao(
                            orcamento_item_id=orcamento_item_id,
                            versao_formato=VERSAO_FORMATO,
                            config_json=texto,
                        )
                    )
                else:
                    linha.versao_formato = VERSAO_FORMATO
                    linha.config_json = texto
                session.commit()
            return True
        except _SEM_TABELA:
            return False

    def ler(self, orcamento_item_id: int, com_marca: bool = False) -> dict[str, Any] | None:
        """The drawing of one item, already in the current format; None if there is none."""
        try:
            with Session(self.engine, future=True) as session:
                linha = session.scalar(
                    select(OrcamentoItemConfiguracao).where(
                        OrcamentoItemConfiguracao.orcamento_item_id == orcamento_item_id
                    )
                )
                if linha is None:
                    return None
                config = _atualizar_formato(json.loads(linha.config_json), linha.versao_formato)
                if not com_marca:
                    for campo in ("_estado","_preservar","_origens","_medidas"):
                        config.pop(campo,None)
                    config.pop(_MARCA, None)
                    config.pop("_revisao", None)
                    config.pop("_item_led", None)
                    config.pop("_marca_led", None)
                return config
        except _SEM_TABELA:
            if inspect(self.engine).has_table(OrcamentoItemConfiguracao.__tablename__):
                raise
            return None

    def itens_com_desenho(self, orcamento_item_ids: list[int]) -> set[int]:
        """Which of these items have a saved drawing."""
        if not orcamento_item_ids:
            return set()
        try:
            with Session(self.engine, future=True) as session:
                return set(
                    session.scalars(
                        select(OrcamentoItemConfiguracao.orcamento_item_id).where(
                            OrcamentoItemConfiguracao.orcamento_item_id.in_(orcamento_item_ids)
                        )
                    )
                )
        except _SEM_TABELA:
            return set()


def _atualizar_formato(config: dict, versao: int) -> dict:
    """Bring an older drawing to the current format (nothing to convert yet)."""
    if versao > VERSAO_FORMATO:
        raise ValueError(
            "este desenho foi gravado por uma versão mais recente do Martelo. "
            "Atualize o programa para o abrir."
        )
    return config
