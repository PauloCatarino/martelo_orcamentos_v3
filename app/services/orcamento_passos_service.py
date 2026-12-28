"""Orçamento por passos: montar itens a partir das escolhas do utilizador.

A janela «Montar por passos» guarda as escolhas de cada artigo num dicionário
simples (medidas, módulos, peças, materiais, ajustes). Este serviço transforma
essas escolhas num item NORMAL do Martelo, com os mesmos serviços que os botões
do custeio usam — não há aqui nenhuma conta de preços.

A mesma montagem serve para duas coisas:

* ``simular`` — monta o item numa transação que é sempre desfeita no fim. O
  preço mostrado em cada passo é, por isso, o do custeio verdadeiro, e não fica
  nada gravado.
* ``criar`` — igual, mas confirma a transação. Um artigo entra inteiro ou não
  entra: se algo falhar a meio não ficam itens incompletos no orçamento.

Formato de um artigo (tudo o que não vier fica como está na biblioteca)::

    {"codigo": "R1", "nome": "R1", "qt": 1, "H": 2500, "L": 2120, "P": 600,
     "descricao": "...", "preco_manual": None,
     "vs": {"MATERIAL_PORTAS": {"op": "opção do ValueSet", "ref": "PLC0056"}},
     "mods": [{"u": "m1", "modulo_id": 12, "comp": "H", "larg": "L/2",
               "esp": "P", "nome": "Módulo 1", "qts": {"LATERAL_ACABAMENTO": 1}}],
     "zonas": [{"u": "z1", "nome": "Zona 1", "comp": 2462, "larg": 471.5,
                "esp": 578}],
     "pecas": [{"u": "p1", "mod": "m1", "peca_id": 5 | "ref": "FER0094",
                "qt": 1, "comp": "LM"}],
     "aj": {"m1:4:VARAO": {"qt": 2, "op": "...", "ref": "FER0092",
                           "comp": "LM", "larg": "PM", "fora": True}}}

``zonas`` vem do configurador 3D (``app/domain/configurador_traducao.py``): cada
zona é uma divisão independente com as medidas dela, sem módulo da biblioteca; as
peças com ``mod`` igual ao ``u`` da zona ficam dentro dela. Só em artigos novos.

Um material é sempre a opção do ValueSet (``op``) quando existe, ou então a
referência das Matérias-Primas (``ref``).

Um item que já está no orçamento também se abre nos passos (``ler_item``). O que
aparece é o que está na base, com tudo o que foi mudado à mão no Custeio do Item,
e o artigo leva ``item_id``, ``marca`` e só as diferenças: as linhas em que não se
tocou ficam como estavam. Os blocos desse item chamam-se ``d<id da divisão>``
(``rem`` e ``led`` para remates e iluminação) e tirar um bloco é sempre um pedido
escrito (``tirar``), nunca a falta dele na lista.
"""

from __future__ import annotations

import threading
import time
import zlib
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.domain.custeio_linha_types import (
    DIVISAO_INDEPENDENTE,
    FERRAGEM,
    PECA_COMPOSTA,
    SEPARADOR,
)
from app.domain.item_types import ROUPEIRO_ABRIR
from app.domain.materia_prima_snapshot import (
    coresp_orla_0_4,
    coresp_orla_1_0,
    familia_materia_prima,
    precos_orlas_m2,
    tipo_materia_prima,
)
from app.domain.numeros import normalize_percentagem_humana
from app.domain.valueset_types import normalize_valueset_key
from app.models.def_maquina import DefMaquina
from app.repositories.def_materia_prima_repository import DefMateriaPrimaRepository
from app.services.orcamento_item_custeio_linha_service import (
    OrcamentoItemCusteioLinhaService,
)
from app.services.orcamento_item_service import (
    CriarOrcamentoItemSimplesData,
    EditarOrcamentoItemSimplesData,
    OrcamentoItemService,
)
from app.services.orcamento_item_valueset_linha_service import (
    CriarOrcamentoItemValuesetLinhaData,
    OrcamentoItemValuesetLinhaService,
)
from app.services.orcamento_valueset_linha_service import (
    CriarOrcamentoValuesetLinhaData,
    OrcamentoValuesetLinhaService,
)

#: Peças da caixa da gaveta: não seguem o material trocado na gaveta (que é o da frente).
_CHAVES_CAIXA_GAVETA = (
    "MATERIAL_LADOS_GAVETA",
    "MATERIAL_TRASEIRA_GAVETA",
    "MATERIAL_FUNDO_GAVETA",
)

#: Dentro do programa, uma montagem (simular ou criar) de cada vez.
_UMA_DE_CADA_VEZ = threading.Lock()
#: MySQL: 1213 deadlock, 1205 espera por bloqueio esgotada, 1305 savepoint perdido depois de um deadlock.
_ERROS_DE_BLOQUEIO = (1213, 1205, 1305)
_TENTATIVAS = 3

#: Linhas que não levam material nem custo próprio.
_SEM_CUSTO = (DIVISAO_INDEPENDENTE, PECA_COMPOSTA, SEPARADOR)


@dataclass(frozen=True)
class ArtigoMontado:
    """Item já montado e calculado, pronto a mostrar ou a confirmar."""

    item_id: int
    preco_unitario: Decimal
    custo_produzido: Decimal
    linhas: list[dict[str, Any]]
    avisos: list[str]
    revisao: str | None = None
    led: ArtigoMontado | None = None


def origens_seguras(config):
    """Só as ligações gravadas, individuais e sem repetições permitem aplicar alterações."""
    origens = config.get("_origens") if isinstance(config, dict) else None
    if not isinstance(origens, dict) or not origens:
        return False
    if not all(isinstance(i, str) and i.isascii() and i.isdecimal() and not i.startswith("0")
               and isinstance(k, str) and k.strip() for i, k in origens.items()):
        return False
    return len(set(origens.values())) == len(origens)


# Versões já enviadas que o utilizador desbloqueou para corrigir («Desbloquear para corrigir» no 3D).
# Vale só enquanto a janela do configurador dessa versão está aberta, neste Martelo.
DESBLOQUEADAS: set[int] = set()


def bloqueio_3d(session, versao_id, *, escrita=False):
    """Verificar na própria transação, mesmo que a janela tenha aberto antes do envio."""
    from app.domain.orcamento_estados import ESTADOS_POR_ENVIAR
    from app.models import OrcamentoVersao

    versao = session.get(OrcamentoVersao, versao_id, populate_existing=True, with_for_update=escrita)
    if not versao:
        raise ValueError("Versão do orçamento não encontrada.")
    if versao_id in DESBLOQUEADAS or (not versao.is_locked and versao.estado in ESTADOS_POR_ENVIAR):
        return ""
    motivo = (f"Versão {versao.codigo_versao} · {versao.estado}. Gravação bloqueada no 3D. Crie uma nova versão "
              "ou use «Desbloquear para corrigir».")
    if escrita:
        raise ValueError(motivo)
    return motivo


class OrcamentoPassosService:
    """Build real budget items from the step-by-step choices."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    # ---- entradas --------------------------------------------------------
    def simular(
        self, orcamento_versao_id: int, artigo: dict, vs_orcamento: dict | None = None
    ) -> ArtigoMontado:
        """Cost one article with the real pipeline and undo everything."""
        return self._em_transacao(
            orcamento_versao_id, artigo, vs_orcamento or {}, gravar=False
        )

    def criar(self, orcamento_versao_id: int, artigo: dict) -> ArtigoMontado:
        """Create one article (or save an existing one): all or nothing."""
        return self._em_transacao(orcamento_versao_id, artigo, {}, gravar=True)

    def ler_item(self, orcamento_versao_id: int, item_id: int, *, comparar_3d: bool = False) -> dict[str, Any]:
        """One existing item as it is in the database, manual changes included."""
        with Session(self.engine, autoflush=False, future=True) as session:
            motor = _Edicao(session, orcamento_versao_id)
            dados = motor.ler(item_id, comparar_3d=comparar_3d)
            if comparar_3d:
                import json
                from app.models.orcamento_item_configuracao import OrcamentoItemConfiguracao
                texto = session.scalar(select(OrcamentoItemConfiguracao.config_json).where(
                    OrcamentoItemConfiguracao.orcamento_item_id == item_id))
                try:
                    config = json.loads(texto or "{}")
                except ValueError:
                    config = {}
                seguras = origens_seguras(config)
                dados["sem_origens_3d"] = texto is not None and not seguras
                if seguras:
                    origens = config["_origens"]
                    por_chave = {k: origens.get(str(i)) for i, k in motor.chaves.items()}
                    for linha in dados["linhas"]:
                        origem = por_chave.get(linha["k"])
                        if isinstance(origem, str) and origem:
                            linha["origem_3d"] = origem
                    # Linhas que o desenho gerou e que já não existem: foram retiradas à mão no
                    # custeio. Só informa a conferência; nada é reposto nem apagado por isto.
                    atuais = {str(i) for i in motor.chaves}
                    dados["excluidas_3d"] = sorted(
                        k for i, k in origens.items()
                        if str(i) not in atuais and isinstance(k, str) and k
                    )
            return dados

    def aplicar_modelo(self, orcamento_versao_id: int, modelo_id: int) -> None:
        """Bring one ValueSet model into the budget and make it the first choice.

        Nothing already in the budget ValueSet is removed: the other options stay
        in the list, one click away.
        """
        with self.engine.connect() as ligacao, ligacao.begin():
            with _sessao(ligacao) as session:
                bloqueio_3d(session, orcamento_versao_id, escrita=True)
                servico = OrcamentoValuesetLinhaService(session)
                servico.importar_modelo_para_orcamento(orcamento_versao_id, modelo_id)
                primeiras: dict[str, Any] = {}
                for linha in sorted(
                    servico.modelo_linha_repository.list_by_modelo(modelo_id),
                    key=_prioridade,
                ):
                    if linha.ativo:
                        primeiras.setdefault(normalize_valueset_key(linha.chave), linha)
                for chave, linha in primeiras.items():
                    _escolher_material(
                        session,
                        servico,
                        servico.listar_linhas_da_versao(orcamento_versao_id),
                        chave,
                        {"op": linha.codigo_opcao, "ref": linha.ref_le},
                        lambda campos: CriarOrcamentoValuesetLinhaData(
                            orcamento_versao_id=orcamento_versao_id, **campos
                        ),
                    )

    def gravar_valueset_orcamento(
        self, orcamento_versao_id: int, escolhas: dict, base: dict | None = None
    ) -> None:
        """Write the budget-level material choices into the version ValueSet."""
        if not escolhas:
            return
        with self.engine.connect() as ligacao:
            with ligacao.begin():
                with _sessao(ligacao) as session:
                    bloqueio_3d(session, orcamento_versao_id, escrita=True)
                    self.aplicar_escolhas_vs(session, orcamento_versao_id, escolhas, base)

    @staticmethod
    def aplicar_escolhas_vs(session, orcamento_versao_id, escolhas, base):
        """Usar as mesmas regras na prévia reversível e na gravação do ValueSet."""
        servico = OrcamentoValuesetLinhaService(session)
        if base is not None:
            from app.services.orcamento_passos_dados_service import valueset_simples
            atual = valueset_simples(session, orcamento_versao_id)
            if any(atual.get(k) != base.get(k) for k in escolhas):
                raise ValueError("O ValueSet mudou noutro posto. Reabra antes de gravar.")
        for chave, escolha in escolhas.items():
            if chave == "FERRAGEM_UNIOES" and escolha.get("parafuso"):
                # Acrescentar apenas a opção em falta, sem promover P2 a padrão.
                ref = escolha["parafuso"]
                linhas = [l for l in servico.listar_linhas_da_versao(orcamento_versao_id)
                          if l.ativo and normalize_valueset_key(l.chave) == chave]
                if (not any(l.prioridade == 1 and l.ref_le == escolha.get("ref") for l in linhas)
                        or any(l.prioridade == 2 or l.ref_le == ref for l in linhas)):
                    raise ValueError("Reveja as prioridades das uniões. A opção já existe ou a P1 mudou.")
                mp = _materia_por_ref(session, ref)
                if not mp.ativo or not ref.upper().startswith("FER") or not mp.preco_liquido:
                    raise ValueError("Escolha uma ferragem ativa com preço líquido para a prioridade 2.")
                servico.criar_linha(CriarOrcamentoValuesetLinhaData(
                    orcamento_versao_id=orcamento_versao_id,
                    **_campos_materia_prima(session, chave, mp, 2)))
                continue
            _escolher_material(
                session,
                servico,
                servico.listar_linhas_da_versao(orcamento_versao_id),
                chave,
                escolha,
                lambda campos: CriarOrcamentoValuesetLinhaData(
                    orcamento_versao_id=orcamento_versao_id, **campos
                ),
            )

    def _em_transacao(
        self, versao_id: int, artigo: dict, vs_orcamento: dict, *, gravar: bool, executar=None
    ) -> ArtigoMontado:
        """One montage at a time, and again if the database stopped it by a deadlock.

        Visto a 09-12-2026 na base real: a janela pediu dois preços ao mesmo tempo (o da
        barra de baixo e o do botão) e as duas simulações bloquearam-se uma à outra ao
        inserir o item (erro 1213; a seguir o MySQL já tinha desfeito tudo e aparecia o
        1305, «SAVEPOINT does not exist»). Dentro do programa as montagens passam a ir uma
        de cada vez; contra outro computador a fazer o mesmo, repete-se até 3 vezes.
        """
        with _UMA_DE_CADA_VEZ:
            for tentativa in range(_TENTATIVAS):
                try:
                    return self._uma_tentativa(versao_id, artigo, vs_orcamento, gravar=gravar, executar=executar)
                except OperationalError as erro:
                    codigo = getattr(getattr(erro, "orig", None), "args", [None])[0]
                    if codigo not in _ERROS_DE_BLOQUEIO or tentativa == _TENTATIVAS - 1:
                        raise
                    time.sleep(0.15 * (tentativa + 1))
        raise RuntimeError("sem tentativas")  # pragma: no cover

    def _uma_tentativa(
        self, versao_id: int, artigo: dict, vs_orcamento: dict, *, gravar: bool, executar=None
    ) -> ArtigoMontado:
        # Os serviços do custeio fazem muitos ``commit``. Com a sessão presa a
        # uma ligação que já está em transação, cada um deles é só um savepoint:
        # quem decide se alguma coisa fica na base é o ``commit`` daqui.
        with self.engine.connect() as ligacao:
            if self.engine.dialect.name == "mysql":
                ligacao = ligacao.execution_options(isolation_level="READ COMMITTED")
            transacao = ligacao.begin()
            try:
                with _sessao(ligacao) as session:
                    if gravar:
                        bloqueio_3d(session, versao_id, escrita=True)
                    if artigo.get("item_id") and artigo.get("refazer"):
                        montagem = _Refazer
                    else:
                        montagem = _Edicao if artigo.get("item_id") else _Montagem
                    motor = montagem(session, versao_id)
                    montado = executar(motor) if executar else motor.montar(artigo, vs_orcamento)
                if gravar:
                    transacao.commit()
                return montado
            finally:
                if transacao.is_active:
                    try:
                        transacao.rollback()
                    except OperationalError:
                        pass  # depois de um deadlock o MySQL já desfez a transação inteira


def _sessao(ligacao) -> Session:
    return Session(
        bind=ligacao,
        autoflush=False,
        join_transaction_mode="create_savepoint",
        future=True,
    )


class _Montagem:
    """One article being assembled inside an open session."""

    def __init__(self, session: Session, versao_id: int) -> None:
        self.session = session
        self.versao_id = versao_id
        self.custeio = OrcamentoItemCusteioLinhaService(session)
        self.itens = OrcamentoItemService(session)
        self.avisos: list[str] = []
        #: id da linha de custeio -> chave estável (bloco:posição:código).
        self.chaves: dict[int, str] = {}

    def montar(self, artigo: dict, vs_orcamento: dict) -> ArtigoMontado:
        item_id = self._criar_item(artigo)
        self._valueset(item_id, {**vs_orcamento, **(artigo.get("vs") or {})})
        self._montar_blocos(item_id, artigo)
        return self._acabar(item_id, artigo)

    def _montar_blocos(self, item_id: int, artigo: dict) -> None:
        """Modules, zones and pieces of the article, in order, into this item."""
        pecas = artigo.get("pecas") or []
        ops = artigo.get("ops") or []
        for modulo in artigo.get("mods") or []:
            self._modulo(item_id, modulo)
            for peca in pecas:
                if peca.get("mod") == modulo["u"]:
                    self._peca(item_id, peca)
        blocos = {modulo["u"] for modulo in artigo.get("mods") or []}
        # Zonas do configurador 3D: uma divisão com as medidas da zona (sem módulo
        # da biblioteca) e, a seguir, as peças que ficam dentro dela.
        for zona in artigo.get("zonas") or []:
            self._zona(item_id, zona)
            blocos.add(zona["u"])
            for peca in pecas:
                if peca.get("mod") == zona["u"]:
                    self._peca(item_id, peca)
            for operacao in ops:
                if operacao.get("mod") == zona["u"]:
                    self._operacao(item_id, operacao)
        for peca in pecas:
            if peca.get("mod") not in blocos:
                self._peca(item_id, peca)
        for operacao in ops:
            if operacao.get("mod") not in blocos:
                self._operacao(item_id, operacao)

    def _zona(self, item_id: int, zona: dict) -> None:
        """One independent division with the zone measures (HM, LM, PM)."""
        antes = self._ids(item_id)
        self.custeio.inserir_divisao_independente(item_id)
        novas = self._numerar(item_id, antes, zona["u"])
        if novas:
            self._medidas(novas[0], zona, descricao=zona.get("nome"))

    def _acabar(self, item_id: int, artigo: dict) -> ArtigoMontado:
        self._ajustes(item_id, artigo.get("aj") or {})
        self.custeio.recalcular_item_completo(item_id)
        preco = self.itens.recalcular_preco_item(item_id)
        return ArtigoMontado(
            item_id=item_id,
            preco_unitario=preco.preco_unitario or Decimal("0"),
            custo_produzido=preco.custo_produzido,
            linhas=self._linhas(item_id),
            avisos=self.avisos,
        )

    # ---- passos ----------------------------------------------------------
    def _criar_item(self, artigo: dict) -> int:
        preco = _decimal(artigo.get("preco_manual"))
        codigo = (artigo.get("codigo") or "").strip() or None
        resumo = self.itens.criar_item_simples(
            CriarOrcamentoItemSimplesData(
                orcamento_versao_id=self.versao_id,
                codigo=codigo,
                item=(artigo.get("nome") or codigo or "Roupeiro").strip(),
                descricao=artigo.get("descricao") or None,
                altura=_decimal(artigo.get("H")),
                largura=_decimal(artigo.get("L")),
                profundidade=_decimal(artigo.get("P")),
                quantidade=_decimal(artigo.get("qt")) or Decimal("1"),
                unidade="un",
                preco_unitario=preco or Decimal("0"),
                tipo_item=artigo.get("tipo") or ROUPEIRO_ABRIR,
                preco_manual=preco is not None,
            )
        )
        return resumo.id

    def _valueset(self, item_id: int, escolhas: dict) -> None:
        servico = OrcamentoItemValuesetLinhaService(self.session)
        servico.criar_a_partir_do_orcamento(item_id)
        for chave, escolha in escolhas.items():
            _escolher_material(
                self.session,
                servico,
                servico.listar_linhas_ativas_do_item(item_id),
                chave,
                escolha,
                lambda campos: CriarOrcamentoItemValuesetLinhaData(
                    orcamento_item_id=item_id, **campos
                ),
            )

    def _modulo(self, item_id: int, modulo: dict) -> None:
        antes = self._ids(item_id)
        resultado = self.custeio.inserir_modulo_no_item(
            item_id, int(modulo["modulo_id"])
        )
        self.avisos.extend(resultado.avisos)
        novas = self._numerar(item_id, antes, modulo["u"])

        divisoes = [l for l in novas if l.tipo_linha == DIVISAO_INDEPENDENTE]
        for divisao in divisoes:
            medidas = dict(modulo)
            if len(divisoes) > 1:
                # Corpos empilhados (nicho, módulo por cima): a altura de cada um
                # é a da biblioteca; a largura e a profundidade são as do módulo.
                medidas.pop("comp", None)
            self._medidas(divisao, medidas, descricao=modulo.get("nome"))
        for prefixo, qt in (modulo.get("qts") or {}).items():
            for linha in novas:
                if (linha.codigo or "").startswith(prefixo):
                    self._quantidade(item_id, linha, qt)

    def _peca(self, item_id: int, peca: dict) -> None:
        antes = self._ids(item_id)
        if peca.get("porta_comprada") is not None:
            porta = peca["porta_comprada"]
            try:
                preco = Decimal(str(porta.get("preco") or 0))
            except ArithmeticError as exc:
                raise ValueError("Preço de compra inválido para a porta.") from exc
            nome = str(porta.get("descricao") or "").strip()
            if (not nome or not preco.is_finite() or preco <= 0 or preco >= 10**10
                    or peca.get("ref") != "PORTA_ARO" or peca.get("qt") != 1):
                raise ValueError("Porta de alumínio e vidro sem descrição ou preço de compra válido.")
            self.custeio.repository.create_linha(
                orcamento_item_id=item_id, tipo_linha=FERRAGEM, codigo="PORTA_ARO",
                descricao=nome[:240], descricao_no_orcamento=nome[:240], unidade="UND",
                origem_tipo="MANUAL", ref_le="PORTA_ARO", preco_liquido=preco,
                nivel=0, qt_mod=Decimal(1), qt_und=Decimal(1), quantidade=Decimal(1),
                editado_localmente=True, ativo=True)
        elif peca.get("ref"):
            self._materia_prima_solta(item_id, peca["ref"])
        else:
            resultado = self.custeio.adicionar_pecas_da_biblioteca(
                item_id, [int(peca["peca_id"])]
            )
            self.avisos.extend(resultado.avisos)
        novas = self._numerar(item_id, antes, peca["u"])
        self._trocas(item_id, novas, peca.get("trocas"))
        principal = next((l for l in novas if l.linha_pai_id is None), None)
        if principal is None:
            return
        dados = dict(peca)
        # Material vendido ao metro sem comprimento não tem custo: um varão ou
        # um perfil solto ocupa, à partida, a largura do módulo.
        ao_metro = (principal.unidade or "").strip().upper().startswith("ML")
        if ao_metro and not principal.comp and not dados.get("comp"):
            dados["comp"] = "LM" if peca.get("mod") else "L"
        if any(dados.get(campo) not in (None, "") for campo in ("qt", "comp", "larg")):
            self._medidas(principal, dados)
        # O perfil da composição pode trazer L/LM da biblioteca. Uma lateral
        # tem o comprimento do corte, não a largura de todo o móvel.
        if (principal.codigo == "RODAPE_PVC/ALUM+GRAMPAS" and dados.get("comp")
                and principal.tipo_linha == "PECA_COMPOSTA"):
            perfis = [
                l for l in novas if l.linha_pai_id == principal.id
                and (l.unidade or "").strip().upper().startswith("ML")
                and (l.chave_valueset == "FERRAGEM_RODAPE_PVC_ALUM"
                     or l.codigo == "RODAPE_PVC/ALUM")
            ]
            if len(perfis) == 1:
                self._medidas(perfis[0], {"comp": dados["comp"]})
            else:
                self.avisos.append("Confirme o comprimento do perfil de rodapé na composição com grampas.")

    def _operacao(self, item_id: int, operacao: dict) -> None:
        """One manual-operation line (labour, assembly, CNC) from the 3D configurator.

        É a mesma linha do botão «Inserir operação manual» do custeio: máquina pelo
        código, minutos de UMA unidade e quantidade. Uma máquina que não existe não
        pára a montagem: fica o aviso e a linha não entra.
        """
        descricao = str(operacao.get("descricao") or "").strip()
        codigo = str(operacao.get("maquina") or "").strip().upper()
        maquina = self.session.scalar(
            select(DefMaquina).where(DefMaquina.codigo == codigo, DefMaquina.ativo.is_(True))
        )
        if maquina is None:
            self.avisos.append(
                f"Operação «{descricao}»: a máquina «{codigo}» não existe em Configurações → Máquinas"
            )
            return
        antes = self._ids(item_id)
        try:
            self.custeio.inserir_operacao_manual(
                item_id,
                descricao=descricao,
                def_maquina_id=maquina.id,
                tempo_minutos=operacao.get("minutos"),
                quantidade=operacao.get("qt"),
            )
        except ValueError as erro:
            self.avisos.append(f"Operação «{descricao}»: {erro}")
            return
        self._numerar(item_id, antes, operacao["u"])

    def _trocas(self, item_id: int, novas: list, trocas: dict | None) -> None:
        """Material or hardware chosen for this piece only (3D configurator).

        ``{"*MATERIAL": "PLC0020"}`` muda a placa da peça; ``{"FERRAGEM_PUXADOR": "FER0104"}``
        muda as linhas dessa chave do ValueSet que a peça trouxe (dobradiças, puxador, pés…).
        """
        for chave, ref in (trocas or {}).items():
            alvo = normalize_valueset_key(chave) if chave != "*MATERIAL" else chave
            for linha in novas:
                da_linha = normalize_valueset_key(linha.chave_valueset) if linha.chave_valueset else ""
                if alvo == "*MATERIAL":
                    # numa gaveta, o material escolhido é o da frente: lados, traseira e fundo da
                    # caixa continuam a vir do ValueSet (têm outra espessura)
                    serve = (
                        linha.tipo_linha == "PECA"
                        and (da_linha.startswith("MATERIAL") or not da_linha)
                        and da_linha not in _CHAVES_CAIXA_GAVETA
                    )
                else:
                    serve = bool(da_linha) and da_linha == alvo
                if not serve:
                    continue
                try:
                    self._material_da_linha(
                        item_id, self.custeio.repository.get_by_id(linha.id), ref if isinstance(ref, dict) else {"ref": ref}
                    )
                except ValueError as erro:
                    self.avisos.append(f"{linha.codigo or 'peça'}: {erro}")

    def _materia_prima_solta(self, item_id: int, ref: str) -> None:
        """One hardware line straight from the raw materials (no library piece)."""
        materia = _materia_por_ref(self.session, ref)
        if (materia.unidade or "").strip().upper().startswith("M2") and not _e_vidro(materia):
            # Uma placa solta ficava sem corte, orlas e furação: barata de mais.
            raise ValueError(
                f"{materia.ref_le} é uma placa. Junte uma peça da biblioteca e "
                "mude-lhe o material."
            )
        linha = self.custeio.repository.create_linha(
            orcamento_item_id=item_id,
            tipo_linha=FERRAGEM,
            codigo=materia.ref_le,
            descricao=materia.descricao,
            origem_tipo="MATERIA_PRIMA",
            nivel=0,
            qt_mod=Decimal("1"),
            qt_und=Decimal("1"),
            quantidade=Decimal("1"),
            editado_localmente=True,
            ativo=True,
        )
        self.custeio.aplicar_materia_prima_na_linha(linha.id, materia.id)

    def _ajustes(self, item_id: int, ajustes: dict) -> None:
        por_chave = {chave: linha_id for linha_id, chave in self.chaves.items()}
        for chave, ajuste in ajustes.items():
            linha = self.custeio.repository.get_by_id(por_chave.get(chave, 0))
            if linha is None:
                self.avisos.append(
                    f"Uma alteração já não se aplica ({chave.split(':')[-1]}): "
                    "o módulo mudou na biblioteca."
                )
                continue
            if ajuste.get("fora"):
                self._tirar(item_id, linha.id)
                continue
            if ajuste.get("op") or ajuste.get("ref"):
                self._material_da_linha(item_id, linha, ajuste)
            if any(campo in ajuste for campo in ("qt", "comp", "larg")):
                self._medidas(self.custeio.repository.get_by_id(linha.id), ajuste)

    def _material_da_linha(self, item_id: int, linha, escolha: dict) -> None:
        chave = escolha.get("seguir") or linha.chave_valueset
        if escolha.get("seguir") and not str(chave).startswith("MATERIAL_"):
            raise ValueError("Linha de material inválida.")
        opcoes = [
            opcao
            for opcao in self.custeio.opcoes_valueset_do_item(item_id)
            if chave and normalize_valueset_key(opcao.chave) == normalize_valueset_key(chave)
        ]
        opcao = _opcao_escolhida(opcoes, escolha)
        if opcao is not None:
            self.custeio.aplicar_opcao_valueset_na_linha(linha.id, opcao.id)
            return
        materia = _materia_por_ref(self.session, escolha.get("ref"))
        self.custeio.aplicar_materia_prima_na_linha(linha.id, materia.id)

    # ---- apoio -----------------------------------------------------------
    def _medidas(self, linha, dados: dict, descricao: str | None = None) -> None:
        """Write only what was chosen; the rest of the line stays as it is."""

        def valor(campo: str):
            novo = dados.get(campo)
            return str(novo) if novo not in (None, "") else getattr(linha, campo)

        qt = _decimal(dados.get("qt"))
        self.custeio.atualizar_medidas_linha(
            linha.id,
            # Módulos iguais repetidos: é a divisão que diz quantos são.
            qt_mod=_decimal(dados.get("iguais")) or linha.qt_mod,
            qt_und=linha.qt_und if qt is None else qt,
            comp=valor("comp"),
            larg=valor("larg"),
            esp=valor("esp"),
            descricao=descricao,
            propagar_item=False,
        )

    def _quantidade(self, item_id: int, linha, qt) -> None:
        if not _decimal(qt):
            self._tirar(item_id, linha.id)
        else:
            self._medidas(linha, {"qt": qt})

    def _tirar(self, item_id: int, linha_id: int) -> None:
        """Remove one line of THIS new item, with everything below it."""
        linhas = self.custeio.repository.list_active_by_orcamento_item(item_id)
        fora = {linha_id}
        cresceu = True
        while cresceu:
            filhas = {l.id for l in linhas if l.linha_pai_id in fora} - fora
            fora |= filhas
            cresceu = bool(filhas)
        self.custeio.eliminar_linhas(sorted(fora, reverse=True))

    def _ids(self, item_id: int) -> set[int]:
        return {
            l.id for l in self.custeio.repository.list_active_by_orcamento_item(item_id)
        }

    def _numerar(self, item_id: int, antes: set[int], bloco: str) -> list:
        novas = sorted(
            (
                l
                for l in self.custeio.repository.list_active_by_orcamento_item(item_id)
                if l.id not in antes
            ),
            key=lambda l: l.id,
        )
        for posicao, linha in enumerate(novas):
            self.chaves[linha.id] = f"{bloco}:{posicao}:{linha.codigo or ''}"
        return novas

    @staticmethod
    def _orlas_3d(linha):
        from app.domain.orlas import calcular_orlas_linha, digitos_orla
        codigo = linha.codigo_orlas or "0000"
        digitos = digitos_orla(codigo)
        prevista = calcular_orlas_linha(codigo, linha.comp_real, linha.larg_real, linha.quantidade)
        return {
            "codigo": codigo,
            "invalido": not digitos or any(d not in (0,1,2) for d in digitos),
            "excluida": bool(linha.excluir_orla),
            "bandas": [
                {"esp": esp, "ref": ref, "previsto": _float(p), "ml": _float(ml), "custo": _float(custo)}
                for p, (esp, ref, ml, custo) in zip(prevista, [
                    ("0,4",linha.coresp_orla_0_4,linha.ml_orla_fina,linha.custo_orla_fina),
                    ("1,0",linha.coresp_orla_1_0,linha.ml_orla_grossa,linha.custo_orla_grossa)])
                if p is None or p or ml or custo
            ],
        }

    def _linhas(self, item_id: int) -> list[dict[str, Any]]:
        linhas = self.custeio.repository.list_active_by_orcamento_item(item_id)
        from app.models import OrcamentoItemCusteioLinhaOperacao as Op
        from app.models import DefPeca
        compostas = {l.id:l.codigo for l in linhas if l.tipo_linha=="PECA_COMPOSTA"}
        ids = {l.def_peca_id for l in linhas if l.tipo_linha=="PECA" and l.def_peca_id
               and l.linha_pai_id in compostas}
        variantes = {p.id:self.custeio._format_codigo_orlas(p) for p in self.session.scalars(
            select(DefPeca).where(DefPeca.id.in_(ids), DefPeca.ativo.is_(True)))
            if not p.sem_material} if ids else {}
        por_linha, detalhes = {}, {}
        if linhas:
            for op in self.session.scalars(select(Op).where(
                    Op.linha_id.in_([l.id for l in linhas]), Op.ativo.is_(True)).order_by(Op.ordem, Op.id)):
                por_linha.setdefault(op.linha_id, []).append(op.codigo or op.nome)
                detalhes.setdefault(op.linha_id, []).append({
                    k: getattr(op,k) if not isinstance(getattr(op,k), Decimal) else str(getattr(op,k))
                    for k in ("codigo","nome","maquina_id","acao","metodo_calculo","regra_calculo",
                              "quantidade_base","rasgo_qt_comp","rasgo_qt_larg","tempo_setup_minutos",
                              "tempo_por_unidade_minutos","unidade_tempo","obrigatorio")})
        saida = []
        divisao = None
        for linha in linhas:
            if linha.tipo_linha == SEPARADOR:
                continue
            if linha.tipo_linha == DIVISAO_INDEPENDENTE:
                divisao = linha
            chave = self.chaves.get(linha.id, "")
            saida.append(
                {
                    "k": chave,
                    "u": chave.split(":")[0],
                    "div": self.chaves.get(divisao.id) if divisao else None,
                    "pai": self.chaves.get(linha.linha_pai_id or 0),
                    "tipo": linha.tipo_linha,
                    "cod": linha.codigo or "",
                    "nome": linha.descricao_livre or linha.descricao or linha.codigo,
                    "vs": linha.chave_valueset,
                    "prioridade": linha.valueset_prioridade or linha.associado_valueset_prioridade,
                    "ref": linha.ref_le,
                    "mat": linha.descricao_no_orcamento,
                    "un": linha.unidade,
                    "preco": _float(linha.preco_liquido),
                    "qu": _float(linha.qt_und),
                    "total_unidades": _float(linha.quantidade),
                    "minutos": _float(linha.tempo_manual),
                    "cnc_min": _float(linha.tempo_cnc),
                    "ops_ativas": por_linha.get(linha.id, []),
                    "detalhe_ops": detalhes.get(linha.id, []),
                    "orlas": self._orlas_3d(linha) if linha.tipo_linha == "PECA" else None,
                    "composta": compostas.get(linha.linha_pai_id),
                    "orla_variante": variantes.get(linha.def_peca_id),
                    "maquina": linha.maquina,
                    "qt": _float(_quantidade_por_modulo(linha, divisao)),
                    "comp": linha.comp,
                    "larg": linha.larg,
                    "c": _float(linha.comp_real),
                    "l": _float(linha.larg_real),
                    "e": _float(linha.esp_real),
                    "custo": 0.0
                    if linha.tipo_linha in _SEM_CUSTO
                    else _float(linha.custo_total),
                    "mao": _mudado_a_mao(linha),
                    "obs": linha.observacoes,
                }
            )
        return saida


class _Edicao(_Montagem):
    """An item that already exists: read it, or apply only what changed."""

    def ler(self, item_id: int, *, comparar_3d: bool = False) -> dict[str, Any]:
        item = self._item(item_id)
        blocos = self._blocos(item)
        return {
            "item": {
                "id": item.id,
                "codigo": item.codigo or "",
                "nome": item.item,
                "qt": _float(item.quantidade),
                "H": _float(item.altura),
                "L": _float(item.largura),
                "P": _float(item.profundidade),
                "descricao": item.descricao or "",
                "preco": _float(item.preco_unitario) if comparar_3d else (_float(item.preco_unitario) or 0.0),
            },
            "marca": self._marca(item),
            "blocos": blocos,
            "linhas": self._linhas(item_id),
        }

    def montar(self, artigo: dict, vs_orcamento: dict) -> ArtigoMontado:
        item = self._item(int(artigo["item_id"]))
        blocos = {bloco["u"]: bloco for bloco in self._blocos(item)}
        if artigo.get("marca") != self._marca(item):
            raise ValueError(
                "este item foi alterado no Martelo depois de o abrir aqui. Feche a "
                "janela e volte a abrir para ver o que lá está."
            )
        self._dados_do_item(item, artigo)
        for chave, escolha in (artigo.get("vs") or {}).items():
            self._material_do_item(item.id, chave, escolha)
        tirar = artigo.get("tirar") or []
        for bloco in tirar:
            self._tirar_bloco(item.id, bloco)

        ordem = [u for u in blocos if u not in tirar]
        anterior = None
        donos: dict[str, str | None] = {}
        novos = False
        for modulo in artigo.get("mods") or []:
            u = modulo["u"]
            if u in blocos:
                self._medidas_do_bloco(blocos[u], modulo)
            else:
                self._modulo(item.id, modulo)
                onde = ordem.index(anterior) + 1 if anterior in ordem else len(ordem)
                ordem.insert(onde, u)
                novos = True
            anterior = u
        for peca in artigo.get("pecas") or []:
            self._peca(item.id, peca)
            donos[peca["u"]] = peca.get("mod")
        if novos or donos:
            self._arrumar(item.id, ordem, donos)
        return self._acabar(item.id, artigo)

    # ---- leitura ---------------------------------------------------------
    def _item(self, item_id: int):
        item = self.itens.get_item_by_id(item_id)
        if item is None or item.orcamento_versao_id != self.versao_id:
            raise ValueError("este item já não existe no orçamento.")
        return item

    def _blocos(self, item) -> list[dict[str, Any]]:
        """Split the item into modules: one block per division (or per stack)."""
        blocos: list[dict[str, Any]] = []
        for linha in self.custeio.repository.list_active_by_orcamento_item(item.id):
            if linha.tipo_linha == SEPARADOR:
                continue
            if linha.tipo_linha == DIVISAO_INDEPENDENTE:
                if not (blocos and _por_baixo(blocos[-1]["ds"], linha, item)):
                    blocos.append({"u": f"d{linha.id}", "ds": [], "linhas": []})
                blocos[-1]["ds"].append(linha)
            elif not blocos:
                blocos.append({"u": "solto", "ds": [], "linhas": []})
            blocos[-1]["linhas"].append(linha)

        usados: set[str] = set()
        for bloco in blocos:
            papel = _papel([l.codigo or "" for l in bloco["linhas"]])
            if bloco["ds"] and papel and papel not in usados:
                bloco["u"] = papel
                usados.add(papel)
            for linha in bloco["linhas"]:
                self.chaves[linha.id] = f"{bloco['u']}:{linha.id}:{linha.codigo or ''}"
        return [_resumo_bloco(bloco) for bloco in blocos]

    def _marca(self, item) -> int:
        """Fingerprint of the item: changes whenever somebody edits its costing."""
        dados = [item.altura, item.largura, item.profundidade, item.quantidade]
        for l in self.custeio.repository.list_active_by_orcamento_item(item.id):
            dados += [l.id, l.linha_pai_id, l.qt_mod, l.qt_und, l.comp, l.larg, l.esp]
            dados += [l.ref_le, l.preco_liquido]
        texto = "|".join(
            f"{dado.normalize():f}" if isinstance(dado, Decimal) else str(dado)
            for dado in dados
        )
        return zlib.crc32(texto.encode())

    # ---- alterações ------------------------------------------------------
    def _dados_do_item(self, item, artigo: dict) -> None:
        campos = {
            "codigo": (artigo.get("codigo") or "").strip() or item.codigo,
            "item": (artigo.get("nome") or "").strip() or item.item,
            "descricao": artigo.get("descricao") or item.descricao,
            "altura": _decimal(artigo.get("H")) or item.altura,
            "largura": _decimal(artigo.get("L")) or item.largura,
            "profundidade": _decimal(artigo.get("P")) or item.profundidade,
            "quantidade": _decimal(artigo.get("qt")) or item.quantidade,
        }
        if all(getattr(item, campo) == valor for campo, valor in campos.items()):
            return
        self.itens.editar_item_simples(
            item.id,
            EditarOrcamentoItemSimplesData(
                **campos,
                unidade=item.unidade or "un",
                preco_unitario=item.preco_unitario or Decimal("0"),
                tipo_item=item.tipo_item,
                preco_manual=item.preco_manual,
            ),
        )

    def _material_do_item(self, item_id: int, chave: str, escolha: dict) -> None:
        """New first choice of one key, also on the lines that were following it.

        A line whose material somebody changed by hand keeps that material.
        """
        servico = OrcamentoItemValuesetLinhaService(self.session)
        antes, nova = _escolher_material(
            self.session,
            servico,
            servico.listar_linhas_ativas_do_item(item_id),
            chave,
            escolha,
            lambda campos: CriarOrcamentoItemValuesetLinhaData(
                orcamento_item_id=item_id, **campos
            ),
        )
        seguem = [
            linha.id
            for linha in self.custeio.listar_linhas_custeio_por_chave(item_id, chave)
            if not linha.material_editado_localmente
            and (chave != "FERRAGEM_UNIOES" or linha.valueset_prioridade in (None, 1))
            and (antes is None or linha.ref_le in (None, antes.ref_le))
        ]
        self.custeio.aplicar_valueset_item_em_linhas_custeio(nova.id, seguem)

    def _medidas_do_bloco(self, bloco: dict, modulo: dict) -> None:
        campos = ["larg", "esp", "iguais"]
        if len(bloco["ds"]) == 1:
            campos.append("comp")
        mudou = {
            campo: modulo[campo]
            for campo in campos
            if modulo.get(campo) not in (None, "")
            and not _mesma_medida(modulo[campo], bloco.get(campo))
        }
        for divisao_id in bloco["ds"] if mudou else []:
            self._medidas(self.custeio.repository.get_by_id(divisao_id), mudou)

    def _tirar_bloco(self, item_id: int, bloco: str) -> None:
        """Remove one module the user asked to take out, with its own separator."""
        fora: list[int] = []
        separadores: list[int] = []
        for linha in self.custeio.repository.list_active_by_orcamento_item(item_id):
            if linha.tipo_linha == SEPARADOR:
                separadores.append(linha.id)
                continue
            if self.chaves.get(linha.id, "").split(":")[0] == bloco:
                if linha.tipo_linha == DIVISAO_INDEPENDENTE:
                    fora += separadores[-1:]
                fora.append(linha.id)
            separadores = []
        self.custeio.eliminar_linhas(fora)

    def _arrumar(
        self, item_id: int, ordem: list[str], donos: dict[str, str | None]
    ) -> None:
        """Put the new lines inside their module (a division rules what follows)."""
        linhas: dict[str, list[int]] = {}
        #: Separadores que ficam depois de tudo o resto do bloco.
        fecho: dict[str, list[int]] = {}
        separadores: list[int] = []
        atual = "solto"
        for linha in self.custeio.repository.list_active_by_orcamento_item(item_id):
            if linha.tipo_linha == SEPARADOR:
                separadores.append(linha.id)
                continue
            bloco = self.chaves.get(linha.id, "").split(":")[0]
            if bloco in donos:
                dono = donos[bloco]
                fecho.setdefault(atual, []).extend(separadores)
                linhas.setdefault(dono if dono in ordem else ordem[-1], []).append(
                    linha.id
                )
            else:
                linhas.setdefault(bloco, []).extend([*separadores, linha.id])
                atual = bloco
            separadores = []
        fecho.setdefault(atual, []).extend(separadores)
        self.custeio.repository.reordenar_linhas(
            [
                linha_id
                for bloco in dict.fromkeys([*ordem, *linhas, *fecho])
                for linha_id in [*linhas.get(bloco, []), *fecho.get(bloco, [])]
            ]
        )
        self.session.commit()


class _Refazer(_Edicao):
    """An item drawn in the 3D configurator: its lines are rebuilt from the drawing.

    O item é o mesmo (id, posição no orçamento, ValueSet do item). As linhas de custeio
    saem todas e voltam a entrar a partir do desenho. Quem chama é que decide se pode
    (ver ``ConfiguradorService.atualizar``, que avisa quando o item foi mexido no custeio).
    """

    def montar(self, artigo: dict, vs_orcamento: dict) -> ArtigoMontado:
        item = self._item(int(artigo["item_id"]))
        self._dados_do_item(item, artigo)
        for chave, escolha in (artigo.get("vs") or {}).items():
            self._material_do_item(item.id, chave, escolha)
        linhas = self.custeio.repository.list_active_by_orcamento_item(item.id)
        if linhas:
            self.custeio.eliminar_linhas(sorted((l.id for l in linhas), reverse=True))
        self._montar_blocos(item.id, artigo)
        return self._acabar(item.id, artigo)


def _por_baixo(acima: list, linha, item) -> bool:
    """True when this division stands under the previous ones (same column)."""
    if not acima or not item.altura:
        return False
    if (acima[0].larg, acima[0].qt_mod) != (linha.larg, linha.qt_mod):
        return False
    alturas = [divisao.comp_real or item.altura for divisao in [*acima, linha]]
    return max(alturas) < item.altura * Decimal("0.9") and sum(
        alturas
    ) <= item.altura * Decimal("1.02")


def _papel(codigos: list[str]) -> str | None:
    """«rem» for a block of trims, «led» for a lighting one, None for a module."""

    def tem(*inicios: str) -> bool:
        return any(codigo.startswith(inicios) for codigo in codigos)

    if tem("PORTA_", "COSTA", "FUNDO", "TETO", "PRAT_"):
        return None
    if tem("REMATE_V", "RODAPE", "RODATETO", "LATERAL_ACAB"):
        return "rem"
    return "led" if tem("CALHA_LED", "FITA_LED") else None


def _resumo_bloco(bloco: dict) -> dict[str, Any]:
    resumo: dict[str, Any] = {"u": bloco["u"], "ds": [d.id for d in bloco["ds"]]}
    if bloco["ds"]:
        primeira = bloco["ds"][0]
        resumo |= {
            "comp": primeira.comp,
            "larg": primeira.larg,
            "esp": primeira.esp,
            "iguais": _float(primeira.qt_mod) or 1.0,
        }
    return resumo


def _mesma_medida(a, b) -> bool:
    """Same text or same number («600» and «600.0»)."""
    if str(a) == str(b):
        return True
    try:
        return Decimal(str(a)) == Decimal(str(b))
    except InvalidOperation:
        return False


def _mudado_a_mao(linha) -> list[str]:
    """What somebody changed by hand on this line, in the costing table."""
    return [
        nome
        for campo, nome in (
            ("override_manual", "bloqueio manual"),
            ("material_editado_localmente", "material"),
            ("quantidade_editada_localmente", "quantidade"),
            ("acabamento_editado_localmente", "acabamento"),
        )
        if getattr(linha, campo, False)
    ]


def _quantidade_por_modulo(linha, divisao) -> Decimal:
    """Pieces in ONE module: the costing total covers every equal module."""
    total = linha.quantidade if linha.quantidade is not None else Decimal("1")
    if divisao is None or linha.id == divisao.id:
        return total
    return total / (divisao.qt_mod or Decimal("1"))


def _prioridade(linha) -> tuple:
    return (linha.prioridade is None, linha.prioridade or 0, linha.id)


def _importar_alternativas(servico, chave, grupo, criar_dados, existentes):
    """Importa apenas a chave escolhida, sem substituir edições locais ou tocar no modelo."""
    from types import SimpleNamespace
    item = isinstance(servico, OrcamentoItemValuesetLinhaService)
    destino = criar_dados({"chave": chave, "codigo_opcao": "VS", "nome_opcao": "VS"})
    id_destino = destino.orcamento_item_id if item else destino.orcamento_versao_id
    repo = servico.repository
    construir = servico._build_modelo_import_fields if item else servico._build_import_fields
    procurar = repo.get_by_item_chave_opcao if item else repo.get_by_versao_chave_opcao
    usadas = set()
    codigos = set()
    for dados in grupo:
        l = SimpleNamespace(**dados)
        if normalize_valueset_key(l.chave) != chave or not l.ativo:
            raise ValueError("Linha de modelo incompatível com " + chave)
        codigo = l.codigo_opcao or ("MODELO_" + str(l.id))
        if codigo in codigos:
            raise ValueError("Código de opção repetido no modelo de " + chave)
        codigos.add(codigo)
        atual = procurar(id_destino, chave, codigo)
        if atual and atual.editado_localmente:
            if atual.ref_le != l.ref_le or atual.prioridade != l.prioridade or not atual.ativo:
                raise ValueError(f"{chave} · opção {codigo} em conflito com edição local. Cópia cancelada.")
            usadas.add(atual.prioridade)
            continue
        modelo = SimpleNamespace(id=l.def_valueset_modelo_id, codigo=l.modelo_codigo)
        campos = construir(id_destino, modelo, l)
        campos.update(chave=chave, codigo_opcao=codigo,
                      preco_orla_0_4_m2=l.preco_orla_0_4_m2, preco_orla_1_0_m2=l.preco_orla_1_0_m2)
        usadas.add(l.prioridade)
        if atual:
            repo.update(id=atual.id, **campos)
            lid = atual.id
        else:
            lid = repo.create(**campos).id
        servico.operacao_service.copiar_operacoes_de(
            [SimpleNamespace(**op) for op in l.operacoes], lid)
    ultima = max([0] + [p for p in usadas if p] + [l.prioridade or 0 for l in existentes])
    for l in existentes:
        if l.codigo_opcao not in codigos and l.prioridade and l.prioridade in usadas:
            if l.editado_localmente:
                raise ValueError(f"{chave} · prioridade {l.prioridade} editada localmente. Reveja antes de importar.")
            ultima += 1
            repo.update(id=l.id, prioridade=ultima, padrao=False)
    servico.session.flush()
    return (servico.listar_linhas_ativas_do_item(id_destino) if item
            else servico.listar_linhas_da_versao(id_destino))


def _escolher_material(session, servico, linhas, chave, escolha, criar_dados):
    """Make one option the first choice of its key (budget or item ValueSet).

    Returns the previous first choice (or None) and the new one.

    The module lines ask for priority 1, so choosing an option means swapping
    its priority with the current first one. The option keeps its own
    operations (a milled handle still brings its machining).
    """
    chave = normalize_valueset_key(chave)
    opcoes = sorted(
        (l for l in linhas if l.ativo and normalize_valueset_key(l.chave) == chave),
        key=_prioridade,
    )
    primeira = opcoes[0] if opcoes else None
    if escolha.get("grupo"):
        importadas = _importar_alternativas(servico, chave, escolha["grupo"], criar_dados, opcoes)
        opcoes = sorted((l for l in importadas if l.ativo and normalize_valueset_key(l.chave) == chave),
                        key=_prioridade)
        if not escolha.get("ref") or (not escolha.get("local") and
                escolha["ref"] == next((l["ref_le"] for l in escolha["grupo"] if l["ref_le"]), None)):
            session.commit()
            return primeira, opcoes[0]
    nova = _opcao_escolhida(opcoes, escolha)
    if nova is None:
        materia = _materia_por_ref(session, escolha.get("ref"))
        nova = servico.criar_linha(
            criar_dados(_campos_materia_prima(session, chave, materia, len(opcoes) + 1))
        )
    if primeira is not None and primeira.id != nova.id and primeira.padrao:
        servico.repository.update(id=primeira.id, padrao=False)
    # Depois de importar um modelo pode haver várias opções com prioridade 1.
    livres = [nova.prioridade] if (nova.prioridade or 0) > 1 else []
    ultima = max([len(opcoes), *(o.prioridade or 0 for o in opcoes)])
    for opcao in opcoes:
        if opcao.id == nova.id or opcao.prioridade is None or opcao.prioridade > 1:
            continue
        if not livres:
            ultima += 1
            livres.append(ultima)
        servico.repository.update(
            id=opcao.id, prioridade=livres.pop(), padrao=False
        )
    herdada = escolha.get("_herdada")
    if herdada is not None and isinstance(servico, OrcamentoItemValuesetLinhaService):
        campos = servico._build_import_fields(nova.orcamento_item_id, herdada.orcamento_versao_id, herdada)
        for k in ("orcamento_item_id", "chave", "codigo_opcao", "ordem", "padrao", "prioridade"):
            campos.pop(k, None)
        servico.repository.update(id=nova.id, **campos)
    local = escolha.get("local")
    if local:
        if local.get("ref_le") != nova.ref_le:
            raise ValueError("A referência da edição local mudou.")
        campos = {k:local[k] for k in (
            "nome_opcao", "descricao_no_orcamento", "valor_texto", "descricao_materia_prima",
            "tipo_materia_prima", "familia_materia_prima", "coresp_orla_0_4", "coresp_orla_1_0",
            "observacoes", "unidade",
        ) if k in local}
        for k in ("preco_tabela", "preco_liquido", "margem_percentagem", "desconto_percentagem",
                  "desperdicio_percentagem", "preco_orla_0_4_m2", "preco_orla_1_0_m2",
                  "comp_mp", "larg_mp", "esp_mp"):
            if k in local:
                valor = Decimal(str(local[k])) if local[k] is not None else None
                if valor is not None and (not valor.is_finite() or valor < 0):
                    raise ValueError("Valor local inválido em " + k)
                campos[k] = valor
        servico.repository.update(id=nova.id, editado_localmente=True,
                                  origem_dados="EDITADO_LOCALMENTE", **campos)
    servico.repository.update(id=nova.id, prioridade=1, padrao=True)
    session.commit()
    return primeira, nova


def _opcao_escolhida(opcoes, escolha: dict):
    """The ValueSet option by its code, or else by its material reference."""
    op, ref = escolha.get("op"), escolha.get("ref")
    return next(
        (o for o in opcoes if op and o.codigo_opcao == op),
        next((o for o in opcoes if ref and o.ref_le == ref), None),
    )


def _e_vidro(materia) -> bool:
    """Vidro: vende-se ao m² mas não é uma placa de corte (sem orlas nem furação)."""
    tipo = materia.tipo_martelo or materia.tipo_original_excel or ""
    return tipo.strip().upper() == "VIDRO"


def _materia_por_ref(session, ref: str | None):
    materia = DefMateriaPrimaRepository(session).get_by_ref_le(ref) if ref else None
    if materia is None:
        raise ValueError(f"O material {ref or ''} já não existe nas Matérias-Primas.")
    return materia


def _campos_materia_prima(
    session, chave: str, materia, prioridade: int
) -> dict[str, Any]:
    repositorio = DefMateriaPrimaRepository(session)
    orla_fina, orla_grossa = precos_orlas_m2(materia, repositorio.get_by_ref_le)
    return {
        "chave": chave,
        "nome_opcao": materia.descricao,
        "prioridade": prioridade,
        "ordem": prioridade,
        "materia_prima_id": materia.id,
        "ref_materia_prima": materia.ref_le,
        "descricao_materia_prima": materia.descricao,
        "ref_le": materia.ref_le,
        "descricao_no_orcamento": materia.descricao,
        "preco_tabela": materia.preco_tabela,
        "margem_percentagem": normalize_percentagem_humana(materia.margem),
        "desconto_percentagem": normalize_percentagem_humana(materia.desconto),
        "preco_liquido": materia.preco_liquido,
        "unidade": materia.unidade,
        "desperdicio_percentagem": materia.desperdicio_percentagem,
        "tipo_materia_prima": tipo_materia_prima(materia),
        "familia_materia_prima": familia_materia_prima(materia),
        "coresp_orla_0_4": coresp_orla_0_4(materia),
        "coresp_orla_1_0": coresp_orla_1_0(materia),
        "preco_orla_0_4_m2": orla_fina,
        "preco_orla_1_0_m2": orla_grossa,
        "comp_mp": materia.comprimento,
        "larg_mp": materia.largura,
        "esp_mp": materia.espessura,
        "origem_dados": "MATERIA_PRIMA",
        "editado_localmente": True,
    }


def _decimal(valor) -> Decimal | None:
    if valor in (None, ""):
        return None
    try:
        return Decimal(str(valor).replace(",", "."))
    except InvalidOperation as erro:
        raise ValueError(f"Número inválido: {valor}") from erro


def _float(valor) -> float | None:
    return None if valor is None else float(valor)
