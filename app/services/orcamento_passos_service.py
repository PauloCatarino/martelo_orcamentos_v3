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
     "pecas": [{"u": "p1", "mod": "m1", "peca_id": 5 | "ref": "FER0094",
                "qt": 1, "comp": "LM"}],
     "aj": {"m1:4:VARAO": {"qt": 2, "op": "...", "ref": "FER0092",
                           "comp": "LM", "larg": "PM", "fora": True}}}

Um material é sempre a opção do ValueSet (``op``) quando existe, ou então a
referência das Matérias-Primas (``ref``).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy.engine import Engine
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
from app.repositories.def_materia_prima_repository import DefMateriaPrimaRepository
from app.services.orcamento_item_custeio_linha_service import (
    OrcamentoItemCusteioLinhaService,
)
from app.services.orcamento_item_service import (
    CriarOrcamentoItemSimplesData,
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
        """Create one article for real (all or nothing)."""
        return self._em_transacao(orcamento_versao_id, artigo, {}, gravar=True)

    def gravar_valueset_orcamento(
        self, orcamento_versao_id: int, escolhas: dict
    ) -> None:
        """Write the budget-level material choices into the version ValueSet."""
        if not escolhas:
            return
        with self.engine.connect() as ligacao:
            with ligacao.begin():
                with _sessao(ligacao) as session:
                    servico = OrcamentoValuesetLinhaService(session)
                    for chave, escolha in escolhas.items():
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
        self, versao_id: int, artigo: dict, vs_orcamento: dict, *, gravar: bool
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
                    montado = _Montagem(session, versao_id).montar(
                        artigo, vs_orcamento
                    )
                if gravar:
                    transacao.commit()
                return montado
            finally:
                if transacao.is_active:
                    transacao.rollback()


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

        pecas = artigo.get("pecas") or []
        for modulo in artigo.get("mods") or []:
            self._modulo(item_id, modulo)
            for peca in pecas:
                if peca.get("mod") == modulo["u"]:
                    self._peca(item_id, peca)
        blocos = {modulo["u"] for modulo in artigo.get("mods") or []}
        for peca in pecas:
            if peca.get("mod") not in blocos:
                self._peca(item_id, peca)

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

        divisao = next((l for l in novas if l.tipo_linha == DIVISAO_INDEPENDENTE), None)
        if divisao is not None:
            self._medidas(divisao, modulo, descricao=modulo.get("nome"))
        for prefixo, qt in (modulo.get("qts") or {}).items():
            for linha in novas:
                if (linha.codigo or "").startswith(prefixo):
                    self._quantidade(item_id, linha, qt)

    def _peca(self, item_id: int, peca: dict) -> None:
        antes = self._ids(item_id)
        if peca.get("ref"):
            self._materia_prima_solta(item_id, peca["ref"])
        else:
            resultado = self.custeio.adicionar_pecas_da_biblioteca(
                item_id, [int(peca["peca_id"])]
            )
            self.avisos.extend(resultado.avisos)
        novas = self._numerar(item_id, antes, peca["u"])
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

    def _materia_prima_solta(self, item_id: int, ref: str) -> None:
        """One hardware line straight from the raw materials (no library piece)."""
        materia = _materia_por_ref(self.session, ref)
        if (materia.unidade or "").strip().upper().startswith("M2"):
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
        opcoes = [
            opcao
            for opcao in self.custeio.opcoes_valueset_do_item(item_id)
            if linha.chave_valueset
            and normalize_valueset_key(opcao.chave)
            == normalize_valueset_key(linha.chave_valueset)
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
            qt_mod=linha.qt_mod,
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

    def _linhas(self, item_id: int) -> list[dict[str, Any]]:
        linhas = self.custeio.repository.list_active_by_orcamento_item(item_id)
        por_id = {l.id: l for l in linhas}
        saida = []
        for linha in linhas:
            if linha.tipo_linha == SEPARADOR:
                continue
            chave = self.chaves.get(linha.id, "")
            saida.append(
                {
                    "k": chave,
                    "u": chave.split(":")[0],
                    "pai": self.chaves.get(linha.linha_pai_id or 0),
                    "tipo": linha.tipo_linha,
                    "cod": linha.codigo or "",
                    "nome": linha.descricao_livre or linha.descricao or linha.codigo,
                    "vs": linha.chave_valueset,
                    "ref": linha.ref_le,
                    "mat": linha.descricao_no_orcamento,
                    "un": linha.unidade,
                    "preco": _float(linha.preco_liquido),
                    "qu": _float(linha.qt_und),
                    "qt": _float(_quantidade_total(linha, por_id)),
                    "comp": linha.comp,
                    "larg": linha.larg,
                    "c": _float(linha.comp_real),
                    "l": _float(linha.larg_real),
                    "e": _float(linha.esp_real),
                    "custo": 0.0
                    if linha.tipo_linha in _SEM_CUSTO
                    else _float(linha.custo_total),
                    "local": bool(linha.material_editado_localmente),
                    "obs": linha.observacoes,
                }
            )
        return saida


def _quantidade_total(linha, por_id: dict) -> Decimal:
    """Pieces in one item: the line quantity times every parent's."""
    total = Decimal("1")
    while linha is not None:
        total *= (linha.qt_mod or Decimal("1")) * (
            linha.qt_und if linha.qt_und is not None else Decimal("1")
        )
        linha = por_id.get(linha.linha_pai_id)
    return total


def _escolher_material(session, servico, linhas, chave, escolha, criar_dados) -> None:
    """Make one option the first choice of its key (budget or item ValueSet).

    The module lines ask for priority 1, so choosing an option means swapping
    its priority with the current first one. The option keeps its own
    operations (a milled handle still brings its machining).
    """
    chave = normalize_valueset_key(chave)
    opcoes = sorted(
        (l for l in linhas if l.ativo and normalize_valueset_key(l.chave) == chave),
        key=lambda l: (l.prioridade is None, l.prioridade or 0, l.id),
    )
    primeira = opcoes[0] if opcoes else None
    nova = _opcao_escolhida(opcoes, escolha)
    if nova is None:
        materia = _materia_por_ref(session, escolha.get("ref"))
        nova = servico.criar_linha(
            criar_dados(_campos_materia_prima(session, chave, materia, len(opcoes) + 1))
        )
    if primeira is None or nova.id == primeira.id:
        if nova.prioridade != 1:
            servico.repository.update(id=nova.id, prioridade=1, padrao=True)
            session.commit()
        return
    servico.repository.update(
        id=primeira.id, prioridade=nova.prioridade or len(opcoes) + 1, padrao=False
    )
    servico.repository.update(id=nova.id, prioridade=1, padrao=True)
    session.commit()


def _opcao_escolhida(opcoes, escolha: dict):
    """The ValueSet option by its code, or else by its material reference."""
    op, ref = escolha.get("op"), escolha.get("ref")
    return next(
        (o for o in opcoes if op and o.codigo_opcao == op),
        next((o for o in opcoes if ref and o.ref_le == ref), None),
    )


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
        "desperdicio_percentagem": normalize_percentagem_humana(
            materia.desperdicio_percentagem
        ),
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
