"""Repository for budget reads."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import exists, func, select
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.orm import Session

from app.domain.orcamento_estados import ESTADO_INICIAL
from app.domain.orcamento_numeracao import chave_numero_minimo, primeiro_numero_do_ano
from app.domain.precos import MargensOrcamento
from app.models import (
    Cliente,
    Orcamento,
    OrcamentoItem,
    OrcamentoItemCusteioLinha,
    OrcamentoItemCusteioLinhaOperacao,
    OrcamentoItemModulo,
    OrcamentoItemValuesetLinha,
    OrcamentoItemValuesetLinhaOperacao,
    OrcamentoItemVariavel,
    OrcamentoTempoAtividade,
    OrcamentoValuesetLinha,
    OrcamentoValuesetLinhaOperacao,
    OrcamentoVersao,
    OrcamentoVersaoEncomendaPhc,
    OrcamentoVersaoPlacaNaoStock,
    SystemSetting,
    User,
)


@dataclass(frozen=True)
class OrcamentoResumo:
    """Read model for listing budget versions in the UI."""

    orcamento_id: int
    orcamento_versao_id: int
    ano: int
    num_orcamento: str
    numero_versao: int
    codigo_versao: str
    cliente_nome: str
    obra: str | None
    descricao: str | None
    localizacao: str | None
    ref_cliente: str | None
    estado: str
    preco_total: Decimal | None
    created_at: datetime
    enc_phc: str | None = None
    # All PHC order numbers of the version (principal + extras), joined for
    # searching; None for legacy versions without child rows.
    enc_phc_todos: str | None = None
    info_1: str | None = None
    info_2: str | None = None
    utilizador: str | None = None
    utilizador_id: int | None = None
    cliente_id: int | None = None
    tem_preco_manual: bool = False
    # Phase 5: how many PHC orders the version has (enc_phc holds the
    # principal one; legacy versions without child rows count as 1).
    encomendas_phc_total: int = 0
    # Pasta escolhida manualmente (orçamentos antigos, pré-V3).
    pasta_manual: str | None = None
    # True: ``pasta_manual`` é a pasta-mãe e cada versão grava na subpasta
    # dela (``…/06``); False: grava diretamente na pasta escolhida.
    pasta_manual_por_versao: bool = False
    # Soma dos segundos ativos de todos os utilizadores nesta versão.
    tempo_ativo_segundos: int = 0


@dataclass(frozen=True)
class ClienteResumo:
    """Read model for the customer block of a budget report (phase 8W.1)."""

    id: int
    nome: str
    nome_simplex: str | None
    morada: str | None
    email: str | None
    telefone: str | None
    num_cliente: str | None
    # Escolhidos no menu Clientes; sem eles o envio do orçamento caía sempre
    # no email geral do PHC (ver app/domain/clientes_emails.py).
    email_orcamentos: str | None = None
    email_projeto_producao: str | None = None


@dataclass(frozen=True)
class OrcamentoCriado:
    """Result of creating a simple budget."""

    ano: int
    num_orcamento: str
    numero_versao: int
    codigo_versao: str
    cliente_nome: str
    orcamento_versao_id: int | None = None
    orcamento_id: int | None = None


@dataclass(frozen=True)
class OrcamentoVersaoCriada:
    """Result of duplicating a budget version."""

    orcamento_id: int
    orcamento_versao_id: int
    numero_versao: int
    codigo_versao: str


class OrcamentoRepository:
    """Repository for Orcamento read operations."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def list_orcamentos(self) -> list[OrcamentoResumo]:
        """List budget versions with customer and budget data."""
        statement = (
            self._select_orcamento_resumo()
            .order_by(
                Orcamento.ano.desc(),
                Orcamento.num_orcamento.desc(),
                OrcamentoVersao.numero_versao.desc(),
            )
        )

        rows = self.session.execute(statement).mappings().all()

        return [self._row_to_orcamento_resumo(row) for row in rows]

    def find_by_ref_cliente(self, ref_cliente: str) -> list[OrcamentoResumo]:
        """Find budget versions with the same customer reference."""
        ref = (ref_cliente or "").strip()
        if not ref:
            return []

        statement = (
            self._select_orcamento_resumo()
            .where(func.lower(func.trim(Orcamento.ref_cliente)) == ref.lower())
            .order_by(
                Orcamento.ano.desc(),
                Orcamento.num_orcamento.desc(),
                OrcamentoVersao.numero_versao.desc(),
            )
        )

        rows = self.session.execute(statement).mappings().all()

        return [self._row_to_orcamento_resumo(row) for row in rows]

    def list_com_ref_cliente(self) -> list[OrcamentoResumo]:
        """List budget versions that have a customer reference filled in.

        Used by the "reference already exists" check, which compares the new
        reference in Python (accents, punctuation, plurals and typos) instead
        of relying on SQL equality.
        """
        statement = (
            self._select_orcamento_resumo()
            .where(
                Orcamento.ref_cliente.is_not(None),
                func.trim(Orcamento.ref_cliente) != "",
            )
            .order_by(
                Orcamento.ano.desc(),
                Orcamento.num_orcamento.desc(),
                OrcamentoVersao.numero_versao.desc(),
            )
        )

        rows = self.session.execute(statement).mappings().all()

        return [self._row_to_orcamento_resumo(row) for row in rows]

    def get_orcamento_by_versao_id(self, orcamento_versao_id: int) -> OrcamentoResumo | None:
        """Return one budget version summary by version id."""
        statement = self._select_orcamento_resumo().where(OrcamentoVersao.id == orcamento_versao_id)
        row = self.session.execute(statement).mappings().one_or_none()

        if row is None:
            return None

        return self._row_to_orcamento_resumo(row)

    def get_next_num_orcamento(self, ano: int) -> str:
        """Return the next budget number for a year.

        Normalmente e' o maior numero ja' usado nesse ano mais um. Mas o Martelo
        V3 herdou um ano a meio: em 2026 os orcamentos 260001..260867 sao do
        Martelo V2, e as pastas deles estao no servidor com trabalho real la'
        dentro. Como o V3 arranca com a tabela vazia, sem mais nada comecava no
        260001 e ia escrevendo por cima das pastas dos clientes, uma a uma.

        Por isso ha' um PISO por ano, guardado nas configuracoes
        (``orcamento_numero_minimo_<ano>``): o numero devolvido nunca fica
        abaixo dele. Em 2027, com o ano a comecar do zero no V3, o piso deixa
        de fazer falta e a chave simplesmente nao existe.
        """
        statement = select(Orcamento.num_orcamento).where(Orcamento.ano == ano)
        existing_numbers = self.session.execute(statement).scalars().all()

        numeric_numbers = [
            int(str(value))
            for value in existing_numbers
            if str(value).isdigit()
        ]

        if numeric_numbers:
            proximo = max(numeric_numbers) + 1
        else:
            proximo = primeiro_numero_do_ano(ano)

        return str(max(proximo, self._numero_minimo(ano)))

    def _numero_minimo(self, ano: int) -> int:
        """Piso da numeracao deste ano, ou 0 se nao houver nenhum definido."""
        chave = chave_numero_minimo(ano)
        valor = self.session.execute(
            select(SystemSetting.valor).where(
                SystemSetting.chave == chave,
                SystemSetting.ativo.is_(True),
            )
        ).scalar_one_or_none()

        texto = str(valor or "").strip()
        return int(texto) if texto.isdigit() else 0

    def num_orcamento_existe(self, ano: int, num_orcamento: str) -> bool:
        """Return whether a budget with this year/number already exists."""
        return (
            self.session.scalar(
                select(func.count())
                .select_from(Orcamento)
                .where(
                    Orcamento.ano == ano,
                    Orcamento.num_orcamento == num_orcamento,
                )
            )
            or 0
        ) > 0

    def create_orcamento_com_versao_01(
        self,
        *,
        ano: int,
        num_orcamento: str,
        cliente_id: int,
        obra: str,
        descricao: str | None,
        localizacao: str | None,
        ref_cliente: str | None,
        created_by_id: int | None,
        enc_phc: str | None = None,
        info_1: str | None = None,
        info_2: str | None = None,
        pasta_manual: str | None = None,
        pasta_manual_por_versao: bool = False,
        numero_versao: int = 1,
        proposta_phc: str | None = None,
        margens: MargensOrcamento | None = None,
        perfil_margens: str = "STANDARD",
    ) -> OrcamentoCriado:
        """Create a simple budget with its first version (normally 01).

        ``margens`` are the initial margin values copied into the version;
        None keeps the column defaults (zeros).

        ``proposta_phc`` is the PHC proposal number when the budget was
        registered in PHC first.

        ``numero_versao`` só muda nos orçamentos antigos: um orçamento do V2
        que já tem as versões 01 a 05 no servidor entra no V3 como 06.
        """
        cliente = self.session.get(Cliente, cliente_id)
        if cliente is None:
            raise ValueError("Cliente n\u00e3o encontrado.")

        orcamento = Orcamento(
            ano=ano,
            num_orcamento=num_orcamento,
            cliente_id=cliente.id,
            descricao=descricao,
            obra=obra,
            localizacao=localizacao,
            ref_cliente=ref_cliente,
            info_1=info_1,
            info_2=info_2,
            pasta_manual=pasta_manual,
            pasta_manual_por_versao=pasta_manual_por_versao,
            proposta_phc=proposta_phc,
            created_by_id=created_by_id,
            updated_by_id=created_by_id,
        )
        self.session.add(orcamento)
        self.session.flush()

        codigo_versao = self._format_codigo_versao(num_orcamento, numero_versao)
        versao = OrcamentoVersao(
            orcamento_id=orcamento.id,
            numero_versao=numero_versao,
            codigo_versao=codigo_versao,
            estado=ESTADO_INICIAL,
            enc_phc=enc_phc,
            obra=obra,
            descricao=descricao,
            localizacao=localizacao,
            info_1=info_1,
            info_2=info_2,
            preco_total=Decimal("0"),
            preco_origem=Decimal("0"),
            perfil_margens=perfil_margens,
            is_locked=False,
            created_by_id=created_by_id,
            updated_by_id=created_by_id,
        )
        if margens is not None:
            self._aplicar_margens_versao(versao, margens)
        self.session.add(versao)
        self.session.flush()

        return OrcamentoCriado(
            ano=ano,
            num_orcamento=num_orcamento,
            numero_versao=versao.numero_versao,
            codigo_versao=codigo_versao,
            cliente_nome=cliente.nome,
            orcamento_versao_id=versao.id,
            orcamento_id=orcamento.id,
        )

    def proxima_versao_por_versao(self, orcamento_versao_id: int) -> int:
        """Return the next version number for the budget of a given version."""
        origem = self.session.get(OrcamentoVersao, orcamento_versao_id)
        if origem is None:
            return 1

        maximo = self.session.execute(
            select(func.coalesce(func.max(OrcamentoVersao.numero_versao), 0)).where(
                OrcamentoVersao.orcamento_id == origem.orcamento_id
            )
        ).scalar_one()
        return maximo + 1

    def criar_nova_versao(
        self,
        orcamento_versao_id: int,
        created_by_id: int | None = None,
    ) -> OrcamentoVersaoCriada:
        """Duplicate a budget version header into the next version number.

        The new version starts with the initial status and zero total (items
        are not copied here) and INHERITS the source version's margins and
        production default; preco_origem records the source version's total.
        """
        origem = self.session.get(OrcamentoVersao, orcamento_versao_id)
        if origem is None:
            raise ValueError("orcamento_versao not found")

        proximo_numero = self.session.execute(
            select(func.coalesce(func.max(OrcamentoVersao.numero_versao), 0)).where(
                OrcamentoVersao.orcamento_id == origem.orcamento_id
            )
        ).scalar_one() + 1

        orcamento = self.session.get(Orcamento, origem.orcamento_id)
        codigo_versao = self._format_codigo_versao(
            orcamento.num_orcamento, proximo_numero
        )
        versao = OrcamentoVersao(
            orcamento_id=origem.orcamento_id,
            numero_versao=proximo_numero,
            codigo_versao=codigo_versao,
            estado=ESTADO_INICIAL,
            obra=origem.obra,
            descricao=origem.descricao,
            localizacao=origem.localizacao,
            info_1=origem.info_1,
            info_2=origem.info_2,
            preco_total=Decimal("0"),
            preco_origem=origem.preco_total,
            tipo_producao_default=origem.tipo_producao_default,
            perfil_margens=origem.perfil_margens,
            is_locked=False,
            created_by_id=created_by_id,
            updated_by_id=created_by_id,
        )
        self._aplicar_margens_versao(
            versao,
            MargensOrcamento(
                margem_lucro_pct=origem.margem_lucro_pct,
                margem_mp_pct=origem.margem_mp_pct,
                margem_mao_obra_pct=origem.margem_mao_obra_pct,
                margem_acabamentos_pct=origem.margem_acabamentos_pct,
                custos_administrativos_pct=origem.custos_administrativos_pct,
            ),
        )
        self.session.add(versao)
        self.session.flush()

        return OrcamentoVersaoCriada(
            orcamento_id=versao.orcamento_id,
            orcamento_versao_id=versao.id,
            numero_versao=versao.numero_versao,
            codigo_versao=versao.codigo_versao,
        )

    def duplicar_versao_profunda(
        self,
        orcamento_versao_id: int,
        created_by_id: int | None = None,
    ) -> OrcamentoVersaoCriada:
        """Duplicate a budget version and all version/item-owned children."""
        origem = self.session.get(OrcamentoVersao, orcamento_versao_id)
        if origem is None:
            raise ValueError("orcamento_versao not found")

        proximo_numero = self.session.execute(
            select(func.coalesce(func.max(OrcamentoVersao.numero_versao), 0)).where(
                OrcamentoVersao.orcamento_id == origem.orcamento_id
            )
        ).scalar_one() + 1

        orcamento = self.session.get(Orcamento, origem.orcamento_id)
        if orcamento is None:
            raise ValueError("orcamento not found")

        codigo_versao = self._format_codigo_versao(
            orcamento.num_orcamento,
            proximo_numero,
        )
        nova_versao = OrcamentoVersao(
            orcamento_id=origem.orcamento_id,
            numero_versao=proximo_numero,
            codigo_versao=codigo_versao,
            estado=ESTADO_INICIAL,
            obra=origem.obra,
            descricao=origem.descricao,
            localizacao=origem.localizacao,
            info_1=origem.info_1,
            info_2=origem.info_2,
            preco_total=origem.preco_total,
            preco_origem=origem.preco_total,
            margem_lucro_pct=origem.margem_lucro_pct,
            margem_mp_pct=origem.margem_mp_pct,
            margem_mao_obra_pct=origem.margem_mao_obra_pct,
            margem_acabamentos_pct=origem.margem_acabamentos_pct,
            custos_administrativos_pct=origem.custos_administrativos_pct,
            tipo_producao_default=origem.tipo_producao_default,
            perfil_margens=origem.perfil_margens,
            is_locked=False,
            locked_at=None,
            created_by_id=created_by_id,
            updated_by_id=created_by_id,
        )
        self.session.add(nova_versao)
        self.session.flush()
        nova_versao_id = nova_versao.id

        map_vsl_versao: dict[int, int] = {}
        valueset_versao = self.session.execute(
            select(OrcamentoValuesetLinha)
            .where(OrcamentoValuesetLinha.orcamento_versao_id == origem.id)
            .order_by(OrcamentoValuesetLinha.ordem.asc(), OrcamentoValuesetLinha.id.asc())
        ).scalars().all()
        for linha in valueset_versao:
            dados = self._valores_para_copia(
                linha,
                exclui={"orcamento_versao_id"},
            )
            copia = OrcamentoValuesetLinha(
                **dados,
                orcamento_versao_id=nova_versao_id,
            )
            self.session.add(copia)
            self.session.flush()
            map_vsl_versao[linha.id] = copia.id
            # Sem isto a nova versão nasce com o ValueSet do orçamento vazio de
            # operações. Quando o item herda esse ValueSet, a herança apaga as
            # operações que o item trazia e não repõe nenhuma: as ferragens
            # ficam sem montagem/CNC e a versão duplicada sai MAIS BARATA do que
            # a original (visto no 260877_02, 113 operações -> 0).
            self._copiar_operacoes_valueset_linha_versao(linha.id, copia.id)

        placas_nao_stock = self.session.execute(
            select(OrcamentoVersaoPlacaNaoStock)
            .where(OrcamentoVersaoPlacaNaoStock.orcamento_versao_id == origem.id)
            .order_by(OrcamentoVersaoPlacaNaoStock.id.asc())
        ).scalars().all()
        for placa in placas_nao_stock:
            dados = self._valores_para_copia(
                placa,
                exclui={"orcamento_versao_id"},
            )
            self.session.add(
                OrcamentoVersaoPlacaNaoStock(
                    **dados,
                    orcamento_versao_id=nova_versao_id,
                )
            )
        self.session.flush()

        map_item: dict[int, int] = {}
        ids_linhas_3d = {}
        itens = self.session.execute(
            select(OrcamentoItem)
            .where(OrcamentoItem.orcamento_versao_id == origem.id)
            .order_by(OrcamentoItem.ordem.asc(), OrcamentoItem.id.asc())
        ).scalars().all()

        for item in itens:
            dados_item = self._valores_para_copia(
                item,
                exclui={"orcamento_versao_id"},
            )
            novo_item = OrcamentoItem(
                **dados_item,
                orcamento_versao_id=nova_versao_id,
            )
            self.session.add(novo_item)
            self.session.flush()
            map_item[item.id] = novo_item.id


            variaveis = self.session.execute(
                select(OrcamentoItemVariavel)
                .where(OrcamentoItemVariavel.item_id == item.id)
                .order_by(OrcamentoItemVariavel.ordem.asc(), OrcamentoItemVariavel.id.asc())
            ).scalars().all()
            for variavel in variaveis:
                dados = self._valores_para_copia(variavel, exclui={"item_id"})
                self.session.add(OrcamentoItemVariavel(**dados, item_id=novo_item.id))

            map_modulo: dict[int, int] = {}
            modulos = self.session.execute(
                select(OrcamentoItemModulo)
                .where(OrcamentoItemModulo.orcamento_item_id == item.id)
                .order_by(OrcamentoItemModulo.ordem.asc(), OrcamentoItemModulo.id.asc())
            ).scalars().all()
            for modulo in modulos:
                dados = self._valores_para_copia(
                    modulo,
                    exclui={"orcamento_item_id"},
                )
                novo_modulo = OrcamentoItemModulo(
                    **dados,
                    orcamento_item_id=novo_item.id,
                )
                self.session.add(novo_modulo)
                self.session.flush()
                map_modulo[modulo.id] = novo_modulo.id

            valuesets_item = self.session.execute(
                select(OrcamentoItemValuesetLinha)
                .where(OrcamentoItemValuesetLinha.orcamento_item_id == item.id)
                .order_by(
                    OrcamentoItemValuesetLinha.ordem.asc(),
                    OrcamentoItemValuesetLinha.id.asc(),
                )
            ).scalars().all()
            for linha in valuesets_item:
                origem_vsl_id = linha.origem_orcamento_valueset_linha_id
                origem_versao_id = linha.origem_orcamento_versao_id
                dados = self._valores_para_copia(
                    linha,
                    exclui={
                        "orcamento_item_id",
                        "origem_orcamento_valueset_linha_id",
                        "origem_orcamento_versao_id",
                    },
                )
                nova_item_vsl = OrcamentoItemValuesetLinha(
                    **dados,
                    orcamento_item_id=novo_item.id,
                    origem_orcamento_valueset_linha_id=map_vsl_versao.get(
                        origem_vsl_id
                    ),
                    origem_orcamento_versao_id=(
                        nova_versao_id
                        if origem_versao_id == origem.id
                        else origem_versao_id
                    ),
                )
                self.session.add(nova_item_vsl)
                self.session.flush()
                self._copiar_operacoes_valueset_linha(linha.id, nova_item_vsl.id)

            linhas_custeio = self.session.execute(
                select(OrcamentoItemCusteioLinha)
                .where(OrcamentoItemCusteioLinha.orcamento_item_id == item.id)
                .order_by(OrcamentoItemCusteioLinha.id.asc())
            ).scalars().all()
            map_linha: dict[int, OrcamentoItemCusteioLinha] = {}
            linha_pai_original: dict[int, int | None] = {}
            for linha in linhas_custeio:
                dados = self._valores_para_copia(
                    linha,
                    exclui={
                        "orcamento_item_id",
                        "orcamento_item_modulo_id",
                        "linha_pai_id",
                    },
                )
                nova_linha = OrcamentoItemCusteioLinha(
                    **dados,
                    orcamento_item_id=novo_item.id,
                    orcamento_item_modulo_id=map_modulo.get(
                        linha.orcamento_item_modulo_id
                    ),
                    linha_pai_id=None,
                )
                self.session.add(nova_linha)
                self.session.flush()
                map_linha[linha.id] = nova_linha
                linha_pai_original[linha.id] = linha.linha_pai_id
                self._copiar_operacoes_custeio_linha(linha.id, nova_linha.id)

            for old_linha_id, old_linha_pai_id in linha_pai_original.items():
                if old_linha_pai_id is None:
                    continue
                nova_linha = map_linha[old_linha_id]
                novo_pai = map_linha.get(old_linha_pai_id)
                if novo_pai is not None:
                    nova_linha.linha_pai_id = novo_pai.id
            self.session.flush()
            ids_linhas_3d.update({str(i):str(l.id) for i,l in map_linha.items()})

        from app.services.orcamento_retrato_service import verificar_copia
        verificar_copia(self.session, map_item, {int(k):int(v) for k,v in ids_linhas_3d.items()})
        for antigo, novo in map_item.items():
            _copiar_desenho_3d(self.session, antigo, novo, map_item, ids_linhas_3d)

        return OrcamentoVersaoCriada(
            orcamento_id=nova_versao.orcamento_id,
            orcamento_versao_id=nova_versao.id,
            numero_versao=nova_versao.numero_versao,
            codigo_versao=nova_versao.codigo_versao,
        )

    def update_orcamento(
        self,
        orcamento_id: int,
        *,
        ref_cliente: str | None,
        updated_by_id: int | None = None,
    ) -> bool:
        """Update the parent-level data shared by all versions (ref_cliente)."""
        orcamento = self.session.get(Orcamento, orcamento_id)
        if orcamento is None:
            return False

        orcamento.ref_cliente = ref_cliente
        if updated_by_id is not None:
            orcamento.updated_by_id = updated_by_id
        self.session.flush()

        return True

    def update_versao_dados(
        self,
        orcamento_versao_id: int,
        *,
        obra: str,
        descricao: str | None,
        localizacao: str | None,
        info_1: str | None,
        info_2: str | None,
        updated_by_id: int | None = None,
    ) -> bool:
        """Update the general data owned by one budget version.

        These fields belong to the version so editing one does not change the
        others; ``ref_cliente`` stays on the parent (see :meth:`update_orcamento`).
        """
        versao = self.session.get(OrcamentoVersao, orcamento_versao_id)
        if versao is None:
            return False

        versao.obra = obra
        versao.descricao = descricao
        versao.localizacao = localizacao
        versao.info_1 = info_1
        versao.info_2 = info_2
        if updated_by_id is not None:
            versao.updated_by_id = updated_by_id
        self.session.flush()

        return True

    def update_enc_phc(self, orcamento_versao_id: int, enc_phc: str | None) -> bool:
        """Update the PHC order number for one budget version."""
        versao = self.session.get(OrcamentoVersao, orcamento_versao_id)
        if versao is None:
            return False

        versao.enc_phc = enc_phc
        self.session.flush()

        return True

    def update_estado(self, orcamento_versao_id: int, estado: str) -> bool:
        """Update the status for one budget version."""
        versao = self.session.get(OrcamentoVersao, orcamento_versao_id)
        if versao is None:
            return False

        from app.domain.orcamento_estados import ESTADO_ENVIADO
        if estado == ESTADO_ENVIADO:
            from app.services.orcamento_retrato_service import arquivar
            self.session.refresh(versao, with_for_update=True)
            if versao.estado != estado:
                versao.estado = estado
                self.session.flush()
                arquivar(self.session, versao.id)
        else:
            versao.estado = estado
        self.session.flush()

        return True

    def update_utilizador(
        self, orcamento_versao_id: int, utilizador_id: int | None
    ) -> bool:
        """Update the creator user shown for one budget version."""
        versao = self.session.get(OrcamentoVersao, orcamento_versao_id)
        if versao is None:
            return False

        versao.created_by_id = utilizador_id
        self.session.flush()

        return True

    def update_cliente(self, orcamento_id: int, cliente_id: int) -> bool:
        """Reassign a budget to another customer; False when it does not exist."""
        orcamento = self.session.get(Orcamento, orcamento_id)
        if orcamento is None:
            return False

        cliente = self.session.get(Cliente, cliente_id)
        if cliente is None:
            raise ValueError("Cliente n\u00e3o encontrado.")

        orcamento.cliente_id = cliente.id
        self.session.flush()

        return True

    def get_cliente_id_by_versao(self, orcamento_versao_id: int) -> int | None:
        """Return the customer id of one budget version (or None)."""
        statement = (
            select(Orcamento.cliente_id)
            .join(OrcamentoVersao, OrcamentoVersao.orcamento_id == Orcamento.id)
            .where(OrcamentoVersao.id == orcamento_versao_id)
        )
        return self.session.execute(statement).scalars().first()

    def get_cliente_da_versao(self, orcamento_versao_id: int) -> ClienteResumo | None:
        """Return the customer details of one budget version (for the report)."""
        statement = (
            select(Cliente)
            .join(Orcamento, Orcamento.cliente_id == Cliente.id)
            .join(OrcamentoVersao, OrcamentoVersao.orcamento_id == Orcamento.id)
            .where(OrcamentoVersao.id == orcamento_versao_id)
        )
        cliente = self.session.execute(statement).scalars().first()
        if cliente is None:
            return None

        return ClienteResumo(
            id=cliente.id,
            nome=cliente.nome,
            nome_simplex=cliente.nome_simplex,
            morada=cliente.morada,
            email=cliente.email,
            telefone=cliente.telefone or cliente.telemovel,
            num_cliente=cliente.num_cliente_phc,
            email_orcamentos=cliente.email_orcamentos,
            email_projeto_producao=cliente.email_projeto_producao,
        )

    def _copiar_operacoes_valueset_linha_versao(
        self, origem_linha_id: int, nova_linha_id: int
    ) -> None:
        """Clone the variant operations of one budget-version ValueSet line.

        Twin of :meth:`_copiar_operacoes_valueset_linha`, one level up. The
        version ValueSet is what an item inherits from, so operations lost here
        are lost in every item of the new version.
        """
        operacoes = self.session.execute(
            select(OrcamentoValuesetLinhaOperacao)
            .where(
                OrcamentoValuesetLinhaOperacao.orcamento_valueset_linha_id
                == origem_linha_id
            )
            .order_by(
                OrcamentoValuesetLinhaOperacao.ordem.asc(),
                OrcamentoValuesetLinhaOperacao.id.asc(),
            )
        ).scalars().all()
        for operacao in operacoes:
            dados = self._valores_para_copia(
                operacao, exclui={"orcamento_valueset_linha_id"}
            )
            self.session.add(
                OrcamentoValuesetLinhaOperacao(
                    **dados, orcamento_valueset_linha_id=nova_linha_id
                )
            )

    def _copiar_operacoes_valueset_linha(
        self, origem_linha_id: int, nova_linha_id: int
    ) -> None:
        """Clone the variant operations of one item ValueSet line.

        These carry the ferragem mounting / CNC times of the variant; without
        them a later re-costing drops those production costs.
        """
        operacoes = self.session.execute(
            select(OrcamentoItemValuesetLinhaOperacao)
            .where(
                OrcamentoItemValuesetLinhaOperacao.orcamento_item_valueset_linha_id
                == origem_linha_id
            )
            .order_by(
                OrcamentoItemValuesetLinhaOperacao.ordem.asc(),
                OrcamentoItemValuesetLinhaOperacao.id.asc(),
            )
        ).scalars().all()
        for operacao in operacoes:
            dados = self._valores_para_copia(
                operacao, exclui={"orcamento_item_valueset_linha_id"}
            )
            self.session.add(
                OrcamentoItemValuesetLinhaOperacao(
                    **dados, orcamento_item_valueset_linha_id=nova_linha_id
                )
            )

    def _copiar_operacoes_custeio_linha(
        self, origem_linha_id: int, nova_linha_id: int
    ) -> None:
        """Clone the locally edited per-line operations of one costing line."""
        operacoes = self.session.execute(
            select(OrcamentoItemCusteioLinhaOperacao)
            .where(OrcamentoItemCusteioLinhaOperacao.linha_id == origem_linha_id)
            .order_by(
                OrcamentoItemCusteioLinhaOperacao.ordem.asc(),
                OrcamentoItemCusteioLinhaOperacao.id.asc(),
            )
        ).scalars().all()
        for operacao in operacoes:
            dados = self._valores_para_copia(operacao, exclui={"linha_id"})
            self.session.add(
                OrcamentoItemCusteioLinhaOperacao(**dados, linha_id=nova_linha_id)
            )

    def _valores_para_copia(self, origem, *, exclui: set[str]) -> dict[str, Any]:
        """Return mapped column values for cloning an ORM object."""
        excluidos = {"id", "created_at", "updated_at"} | exclui
        mapper = sa_inspect(type(origem))
        return {
            attr.key: getattr(origem, attr.key)
            for attr in mapper.column_attrs
            if attr.key not in excluidos
        }

    @staticmethod
    def _aplicar_margens_versao(
        versao: OrcamentoVersao, margens: MargensOrcamento
    ) -> None:
        """Copy margin values into a budget version."""
        versao.margem_lucro_pct = margens.margem_lucro_pct
        versao.margem_mp_pct = margens.margem_mp_pct
        versao.margem_mao_obra_pct = margens.margem_mao_obra_pct
        versao.margem_acabamentos_pct = margens.margem_acabamentos_pct
        versao.custos_administrativos_pct = margens.custos_administrativos_pct

    def _format_codigo_versao(self, num_orcamento: str, numero_versao: int) -> str:
        """Format a budget version code."""
        return f"{num_orcamento}_{numero_versao:02d}"

    def _select_orcamento_resumo(self):
        """Build the base summary select used by listings and detail refresh."""
        return (
            select(
                Orcamento.id.label("orcamento_id"),
                OrcamentoVersao.id.label("orcamento_versao_id"),
                Orcamento.ano.label("ano"),
                Orcamento.num_orcamento.label("num_orcamento"),
                OrcamentoVersao.numero_versao.label("numero_versao"),
                OrcamentoVersao.codigo_versao.label("codigo_versao"),
                Orcamento.cliente_id.label("cliente_id"),
                Cliente.nome.label("cliente_nome"),
                OrcamentoVersao.obra.label("obra"),
                OrcamentoVersao.descricao.label("descricao"),
                OrcamentoVersao.localizacao.label("localizacao"),
                Orcamento.ref_cliente.label("ref_cliente"),
                OrcamentoVersao.enc_phc.label("enc_phc"),
                OrcamentoVersao.info_1.label("info_1"),
                OrcamentoVersao.info_2.label("info_2"),
                Orcamento.pasta_manual.label("pasta_manual"),
                Orcamento.pasta_manual_por_versao.label("pasta_manual_por_versao"),
                OrcamentoVersao.estado.label("estado"),
                OrcamentoVersao.preco_total.label("preco_total"),
                OrcamentoVersao.created_at.label("created_at"),
                OrcamentoVersao.created_by_id.label("utilizador_id"),
                User.username.label("utilizador"),
                exists()
                .where(
                    OrcamentoItem.orcamento_versao_id == OrcamentoVersao.id,
                    OrcamentoItem.preco_manual.is_(True),
                )
                .label("tem_preco_manual"),
                select(func.count(OrcamentoVersaoEncomendaPhc.id))
                .where(
                    OrcamentoVersaoEncomendaPhc.orcamento_versao_id
                    == OrcamentoVersao.id
                )
                .correlate(OrcamentoVersao)
                .scalar_subquery()
                .label("encomendas_phc_total"),
                select(func.group_concat(OrcamentoVersaoEncomendaPhc.numero))
                .where(
                    OrcamentoVersaoEncomendaPhc.orcamento_versao_id
                    == OrcamentoVersao.id
                )
                .correlate(OrcamentoVersao)
                .scalar_subquery()
                .label("enc_phc_todos"),
                select(
                    func.coalesce(
                        func.sum(OrcamentoTempoAtividade.segundos_ativos), 0
                    )
                )
                .where(
                    OrcamentoTempoAtividade.orcamento_versao_id
                    == OrcamentoVersao.id
                )
                .correlate(OrcamentoVersao)
                .scalar_subquery()
                .label("tempo_ativo_segundos"),
            )
            .join(Orcamento, OrcamentoVersao.orcamento_id == Orcamento.id)
            .join(Cliente, Orcamento.cliente_id == Cliente.id)
            .outerjoin(User, OrcamentoVersao.created_by_id == User.id)
        )

    def _row_to_orcamento_resumo(self, row: Mapping[str, Any]) -> OrcamentoResumo:
        """Convert a database row mapping into the UI read model."""
        encomendas_total = int(row["encomendas_phc_total"] or 0)
        if encomendas_total == 0 and (row["enc_phc"] or "").strip():
            # Legacy version saved before the child table existed.
            encomendas_total = 1
        return OrcamentoResumo(
            orcamento_id=row["orcamento_id"],
            orcamento_versao_id=row["orcamento_versao_id"],
            ano=row["ano"],
            num_orcamento=row["num_orcamento"],
            numero_versao=row["numero_versao"],
            codigo_versao=row["codigo_versao"],
            cliente_id=row["cliente_id"],
            cliente_nome=row["cliente_nome"],
            obra=row["obra"],
            descricao=row["descricao"],
            localizacao=row["localizacao"],
            ref_cliente=row["ref_cliente"],
            estado=row["estado"],
            preco_total=row["preco_total"],
            created_at=row["created_at"],
            enc_phc=row["enc_phc"],
            enc_phc_todos=row["enc_phc_todos"],
            info_1=row["info_1"],
            info_2=row["info_2"],
            utilizador=row["utilizador"],
            utilizador_id=row["utilizador_id"],
            tem_preco_manual=bool(row["tem_preco_manual"]),
            encomendas_phc_total=encomendas_total,
            pasta_manual=row["pasta_manual"],
            pasta_manual_por_versao=bool(row["pasta_manual_por_versao"]),
            tempo_ativo_segundos=int(row["tempo_ativo_segundos"] or 0),
        )


def _copiar_desenho_3d(session: Session, item_id: int, novo_item_id: int, mapa=None, ids_linhas=None, *, retrato=None) -> None:
    """Copy the 3D configurator drawing of one item to its copy.

    Sem isto, a versão nova (ou o item duplicado) ficava com o custeio mas sem o desenho
    do «Configurar 3D» (visto no 261226_02, a 10-12-2026). Bases sem a tabela: não faz nada.
    """
    from sqlalchemy import inspect as inspecionar

    from app.models import OrcamentoItemConfiguracao

    if not inspecionar(session.connection()).has_table(OrcamentoItemConfiguracao.__tablename__):
        return
    desenho = retrato or session.execute(
        select(OrcamentoItemConfiguracao).where(
            OrcamentoItemConfiguracao.orcamento_item_id == item_id
        )
    ).scalar_one_or_none()
    if desenho is not None:
        import json
        from app.services.orcamento_passos_service import _Edicao

        texto = desenho.config_json
        dados = json.loads(texto)
        if isinstance(dados, dict) and ("_marca" in dados or "_item_led" in dados):
            versao = session.get(OrcamentoItem, novo_item_id).orcamento_versao_id
            editor = _Edicao(session, versao)
            for campo in ("_origens", "_medidas"):
                if campo in dados:
                    dados[campo] = {ids_linhas[k]: v for k,v in dados[campo].items()
                                    if ids_linhas and k in ids_linhas}
            if "_marca" in dados:
                dados["_marca"] = editor.ler(novo_item_id)["marca"]
            if "_item_led" in dados:
                associado = (mapa or {}).get(dados.pop("_item_led"))
                dados.pop("_marca_led", None)
                if associado:
                    dados["_item_led"] = associado
                    dados["_marca_led"] = editor.ler(associado)["marca"]
            texto = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
        session.add(
            OrcamentoItemConfiguracao(
                orcamento_item_id=novo_item_id,
                versao_formato=desenho.versao_formato,
                config_json=texto,
            )
        )
