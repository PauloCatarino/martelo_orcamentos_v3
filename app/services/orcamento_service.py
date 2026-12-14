"""Service for budget read workflows."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from sqlalchemy.orm import Session

from app.domain.clientes_simplex import erro_simplex_orcamento
from app.domain.margens_padrao_types import (
    AMBITO_CLIENTE,
    AMBITO_CLIENTE_FINAL,
    AMBITO_STANDARD,
    AMBITO_UTILIZADOR,
    normalizar_perfil_margens,
    normalize_ambito,
)
from app.domain.orcamento_estados import (
    ESTADO_ADJUDICADO,
    ESTADOS_ORCAMENTO,
    estado_apos_envio,
)
from app.domain.precos import MargensOrcamento
from app.domain.ref_cliente_semelhanca import (
    Semelhanca,
    chave_ref,
    comparar as comparar_ref_cliente,
)
from app.models.cliente import Cliente
from app.models.orcamento import Orcamento
from app.models.orcamento_versao import OrcamentoVersao
from app.repositories.def_margem_padrao_repository import DefMargemPadraoRepository
from app.repositories.orcamento_repository import (
    ClienteResumo,
    OrcamentoCriado,
    OrcamentoRepository,
    OrcamentoResumo,
    OrcamentoVersaoCriada,
)
from app.services.orcamento_encomenda_phc_service import (
    EncomendaPhcInput,
    OrcamentoEncomendaPhcService,
)
from app.services.orcamento_historico_service import OrcamentoHistoricoService


@dataclass(frozen=True)
class CriarOrcamentoSimplesData:
    """Input data for creating a simple budget."""

    cliente_id: int
    obra: str
    descricao: str | None
    localizacao: str | None
    ref_cliente: str | None
    created_by_id: int | None = None
    enc_phc: str | None = None
    info_1: str | None = None
    info_2: str | None = None
    ano: int | None = None
    # Registo manual (orçamentos antigos): número indicado pelo utilizador e
    # pasta de servidor já existente; None mantém a numeração sequencial.
    num_orcamento: str | None = None
    pasta_manual: str | None = None
    # Versão com que um orçamento antigo entra no V3 (o V2 pode já ter as
    # 01 a 05 no servidor). Indicada com ``pasta_manual``, essa pasta passa a
    # ser a pasta-mãe e cada versão grava na sua subpasta (``…/06``).
    numero_versao: int | None = None
    # Nº da proposta no PHC, quando o orçamento foi registado primeiro no PHC.
    proposta_phc: str | None = None
    # Initial-margins choice: 'STANDARD' / 'CLIENTE' / 'UTILIZADOR' (phase 8T.1).
    margens_escolha: str = AMBITO_STANDARD


@dataclass(frozen=True)
class EditarOrcamentoData:
    """Input data for editing a budget's general data (phase 9.0)."""

    descricao: str | None
    obra: str
    localizacao: str | None
    ref_cliente: str | None
    estado: str
    enc_phc: str | None = None
    info_1: str | None = None
    info_2: str | None = None
    utilizador_id: int | None = None
    cliente_id: int | None = None
    # Phase 5: full set of PHC orders for the version. None keeps the legacy
    # behaviour of treating ``enc_phc`` as the single (principal) order.
    encomendas_phc: tuple[EncomendaPhcInput, ...] | None = None


@dataclass(frozen=True)
class CorrespondenciaRefCliente:
    """Um orcamento existente que pode ser o mesmo que se esta a criar."""

    orcamento: OrcamentoResumo
    semelhanca: Semelhanca


class OrcamentoService:
    """Application service for Orcamento workflows."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = OrcamentoRepository(session)
        self.margens_repository = DefMargemPadraoRepository(session)

    def list_orcamentos(self) -> list[OrcamentoResumo]:
        """List available budget versions."""
        return self.repository.list_orcamentos()

    def get_orcamento_by_versao_id(self, orcamento_versao_id: int) -> OrcamentoResumo | None:
        """Return one budget version by id."""
        return self.repository.get_orcamento_by_versao_id(orcamento_versao_id)

    def find_orcamentos_por_ref_cliente(
        self, ref_cliente: str
    ) -> list[OrcamentoResumo]:
        """Find budget versions with the same customer reference."""
        return self.repository.find_by_ref_cliente(ref_cliente)

    def find_orcamentos_ref_cliente_semelhante(
        self,
        ref_cliente: str,
        cliente_id: int | None = None,
    ) -> list[CorrespondenciaRefCliente]:
        """Orcamentos com a Ref. Cliente igual ou parecida com ``ref_cliente``.

        A referencia IGUAL (depois de ignorar maiusculas, acentos, pontuacao e
        plurais) conta em qualquer cliente, como sempre contou. A referencia
        apenas PARECIDA so conta dentro do mesmo cliente: e ai que o mesmo
        orcamento e criado duas vezes com a referencia escrita de outra
        maneira, e comparar com os outros clientes so traria ruido.
        """
        if not chave_ref(ref_cliente):
            return []

        correspondencias: list[CorrespondenciaRefCliente] = []
        for orcamento in self.repository.list_com_ref_cliente():
            semelhanca = comparar_ref_cliente(ref_cliente, orcamento.ref_cliente)
            if semelhanca is None:
                continue
            if not semelhanca.e_igual and (
                cliente_id is None or orcamento.cliente_id != cliente_id
            ):
                continue
            correspondencias.append(
                CorrespondenciaRefCliente(orcamento=orcamento, semelhanca=semelhanca)
            )

        # Iguais primeiro e, dentro de cada grau, as mais parecidas no topo;
        # a ordenacao do repositorio (ano/numero desc) desempata.
        correspondencias.sort(
            key=lambda item: (
                0 if item.semelhanca.e_igual else 1,
                -item.semelhanca.pontuacao,
            )
        )
        return correspondencias

    def _exigir_simplex(
        self, cliente_id: int | None, *, orcamento_id: int | None = None
    ) -> None:
        """Recusar um cliente sem nome abreviado: é ele que dá o nome à pasta.

        Ao editar só conta se o cliente muda — um orçamento que já tinha este
        cliente não fica preso por isto.
        """
        if cliente_id is None:
            return
        if orcamento_id is not None:
            orcamento = self.session.get(Orcamento, orcamento_id)
            if orcamento is not None and orcamento.cliente_id == cliente_id:
                return
        cliente = self.session.get(Cliente, cliente_id)
        if cliente is None:
            return  # o repositório dá o seu próprio erro
        erro = erro_simplex_orcamento(
            cliente.nome_simplex,
            nome_cliente=cliente.nome,
            temporario=bool(cliente.is_temporary),
        )
        if erro:
            raise ValueError(erro)

    def get_cliente_da_versao(
        self, orcamento_versao_id: int
    ) -> ClienteResumo | None:
        """Return the customer details of a budget version (for the report)."""
        return self.repository.get_cliente_da_versao(orcamento_versao_id)

    def criar_orcamento_simples(self, data: CriarOrcamentoSimplesData) -> OrcamentoCriado:
        """Create a simple budget with version 01 (or the legacy one given)."""
        obra = (data.obra or "").strip()

        if data.cliente_id is None:
            raise ValueError("cliente_id is required")
        self._exigir_simplex(data.cliente_id)

        ano = data.ano or date.today().year
        num_manual = (data.num_orcamento or "").strip()
        if num_manual:
            if self.repository.num_orcamento_existe(ano, num_manual):
                raise ValueError(
                    f"Já existe o orçamento {num_manual} no ano {ano}."
                )
            num_orcamento = num_manual
        else:
            num_orcamento = self.repository.get_next_num_orcamento(ano)

        pasta_manual = (data.pasta_manual or "").strip() or None
        numero_versao = data.numero_versao or 1
        if not 1 <= numero_versao <= 99:
            raise ValueError("A versão tem de estar entre 01 e 99.")

        result = self.repository.create_orcamento_com_versao_01(
            ano=ano,
            num_orcamento=num_orcamento,
            cliente_id=data.cliente_id,
            obra=obra,
            descricao=data.descricao,
            localizacao=data.localizacao,
            ref_cliente=data.ref_cliente,
            created_by_id=data.created_by_id,
            enc_phc=data.enc_phc,
            info_1=data.info_1,
            info_2=data.info_2,
            pasta_manual=pasta_manual,
            pasta_manual_por_versao=(
                pasta_manual is not None and data.numero_versao is not None
            ),
            numero_versao=numero_versao,
            proposta_phc=(data.proposta_phc or "").strip() or None,
            margens=self._resolver_margens_iniciais(data),
            perfil_margens=normalizar_perfil_margens(data.margens_escolha),
        )
        enc_phc = (data.enc_phc or "").strip()
        if enc_phc and result.orcamento_versao_id is not None:
            OrcamentoEncomendaPhcService(self.session).substituir_encomendas(
                result.orcamento_versao_id,
                [EncomendaPhcInput(numero=enc_phc, is_principal=True)],
            )
        self.session.commit()

        return result

    def editar_orcamento(
        self,
        orcamento_id: int,
        data: EditarOrcamentoData,
        updated_by_id: int | None = None,
        *,
        orcamento_versao_id: int,
    ) -> bool:
        """Edit a budget's general data."""
        obra = (data.obra or "").strip()

        if data.estado not in ESTADOS_ORCAMENTO:
            raise ValueError("Estado inv\u00e1lido.")

        versao_atual = self.session.get(OrcamentoVersao, orcamento_versao_id)
        estado_anterior = versao_atual.estado if versao_atual is not None else None
        self._exigir_simplex(data.cliente_id, orcamento_id=orcamento_id)

        result = self.repository.update_orcamento(
            orcamento_id,
            ref_cliente=data.ref_cliente,
            updated_by_id=updated_by_id,
        )
        # obra/descricao/localizacao/info_1/info_2 belong to the version, so
        # editing this version must not touch the others.
        dados_versao_result = self.repository.update_versao_dados(
            orcamento_versao_id,
            obra=obra,
            descricao=data.descricao,
            localizacao=data.localizacao,
            info_1=data.info_1,
            info_2=data.info_2,
            updated_by_id=updated_by_id,
        )
        if versao_atual is None:
            enc_phc_result = False
        else:
            if data.encomendas_phc is not None:
                encomendas = list(data.encomendas_phc)
            elif data.enc_phc and data.enc_phc.strip():
                encomendas = [
                    EncomendaPhcInput(numero=data.enc_phc, is_principal=True)
                ]
            else:
                encomendas = []
            OrcamentoEncomendaPhcService(self.session).substituir_encomendas(
                orcamento_versao_id,
                encomendas,
            )
            enc_phc_result = True
        estado_result = self.repository.update_estado(
            orcamento_versao_id,
            data.estado,
        )
        utilizador_result = self.repository.update_utilizador(
            orcamento_versao_id,
            data.utilizador_id,
        )
        cliente_result = True
        if data.cliente_id is not None:
            cliente_result = self.repository.update_cliente(
                orcamento_id,
                data.cliente_id,
            )
        if estado_anterior is not None and estado_anterior != data.estado:
            OrcamentoHistoricoService(self.session).registar(
                orcamento_versao_id,
                "estado",
                f"Estado: {estado_anterior} \u2192 {data.estado}",
            )
        self.session.commit()

        return (
            result
            and dados_versao_result
            and enc_phc_result
            and estado_result
            and utilizador_result
            and cliente_result
        )

    def alterar_estado(self, orcamento_versao_id: int, novo_estado: str) -> bool:
        """Mudar só o estado, a partir do seletor da lista de Orçamentos.

        Fica no histórico como qualquer outra mudança. **Adjudicado não passa
        por aqui**: precisa do nº da encomenda PHC, e isso escreve-se no
        Editar Orçamento -- a lista abre-o em vez de chamar este método.
        """
        if novo_estado not in ESTADOS_ORCAMENTO:
            raise ValueError("Estado inválido.")
        if novo_estado == ESTADO_ADJUDICADO:
            raise ValueError(
                "Para adjudicar é preciso o nº da encomenda PHC: use o "
                "Editar Orçamento."
            )
        versao = self.session.get(OrcamentoVersao, orcamento_versao_id)
        if versao is None:
            return False
        anterior = versao.estado
        if anterior == novo_estado:
            return False
        self.repository.update_estado(orcamento_versao_id, novo_estado)
        OrcamentoHistoricoService(self.session).registar(
            orcamento_versao_id,
            "estado",
            f"Estado: {anterior} → {novo_estado} (lista de orçamentos)",
        )
        self.session.commit()
        return True

    def marcar_como_enviado(self, orcamento_versao_id: int) -> str | None:
        """Passar o orçamento a "Enviado" depois de seguir para o cliente.

        Devolve o estado novo, ou ``None`` se não havia nada a mudar. A regra
        de quando muda está em
        :func:`app.domain.orcamento_estados.estado_apos_envio`: só sobe de
        "por enviar"; um orçamento já Adjudicado não recua.
        """
        versao = self.session.get(OrcamentoVersao, orcamento_versao_id)
        if versao is None:
            return None

        anterior = versao.estado
        novo = estado_apos_envio(anterior)
        if novo is None:
            from app.services.orcamento_retrato_service import arquivar
            arquivar(self.session, orcamento_versao_id)
            self.session.commit()
            return None

        if not self.repository.update_estado(orcamento_versao_id, novo):
            return None
        OrcamentoHistoricoService(self.session).registar(
            orcamento_versao_id,
            "estado",
            f"Estado: {anterior} → {novo} (email para o cliente)",
        )
        self.session.commit()
        return novo

    def get_proxima_versao(self, orcamento_versao_id: int) -> int:
        """Return the next version number for this budget."""
        return self.repository.proxima_versao_por_versao(orcamento_versao_id)

    def duplicar_versao(
        self, orcamento_versao_id: int, created_by_id: int | None = None
    ) -> OrcamentoVersaoCriada:
        """Create the next version of a budget, inheriting the source margins."""
        result = self.repository.duplicar_versao_profunda(
            orcamento_versao_id, created_by_id=created_by_id
        )
        OrcamentoHistoricoService(self.session).registar(
            result.orcamento_versao_id,
            "versao",
            f"Vers\u00e3o {result.codigo_versao} criada (duplicada)",
        )
        self.session.commit()

        return result

    def duplicar_versao_com_dados(
        self,
        orcamento_versao_id: int,
        data: EditarOrcamentoData,
        created_by_id: int | None = None,
    ) -> OrcamentoVersaoCriada:
        """Duplicate the whole budget into the next version ("Gravar como\u2026").

        Deep-copies every item, ValueSet and costing row into a new version of
        the SAME budget, then applies the header fields shown/edited in the
        dialog to the NEW version (obra/descri\u00e7\u00e3o/localiza\u00e7\u00e3o/info, user and
        the shared ref./customer). The source version is left untouched; the
        new version starts at the initial status and without PHC orders.
        """
        origem = self.session.get(OrcamentoVersao, orcamento_versao_id)
        self._exigir_simplex(
            data.cliente_id,
            orcamento_id=origem.orcamento_id if origem is not None else None,
        )
        result = self.repository.duplicar_versao_profunda(
            orcamento_versao_id, created_by_id=created_by_id
        )
        self.repository.update_versao_dados(
            result.orcamento_versao_id,
            obra=(data.obra or "").strip(),
            descricao=data.descricao,
            localizacao=data.localizacao,
            info_1=data.info_1,
            info_2=data.info_2,
            updated_by_id=created_by_id,
        )
        if data.utilizador_id is not None:
            self.repository.update_utilizador(
                result.orcamento_versao_id, data.utilizador_id
            )
        self.repository.update_orcamento(
            result.orcamento_id,
            ref_cliente=data.ref_cliente,
            updated_by_id=created_by_id,
        )
        if data.cliente_id is not None:
            self.repository.update_cliente(result.orcamento_id, data.cliente_id)
        OrcamentoHistoricoService(self.session).registar(
            result.orcamento_versao_id,
            "versao",
            f"Vers\u00e3o {result.codigo_versao} criada (duplicada)",
        )
        self.session.commit()

        return result

    def get_cliente_id_by_versao(self, orcamento_versao_id: int) -> int | None:
        """Return the customer id of one budget version (or None)."""
        return self.repository.get_cliente_id_by_versao(orcamento_versao_id)

    def _resolver_margens_iniciais(
        self, data: CriarOrcamentoSimplesData
    ) -> MargensOrcamento | None:
        """Resolve the initial margins for the chosen set.

        Returns None (column defaults = zeros) when the chosen set has no
        applicable active record.
        """
        escolha = normalize_ambito(data.margens_escolha) or AMBITO_STANDARD

        if escolha == AMBITO_CLIENTE:
            if data.cliente_id is None:
                return None
            return self.margens_repository.get_margens_ativas_por_cliente(
                data.cliente_id
            )

        if escolha == AMBITO_CLIENTE_FINAL:
            return self.margens_repository.get_margens_ativas_cliente_final()

        if escolha == AMBITO_UTILIZADOR:
            if data.created_by_id is None:
                return None
            return self.margens_repository.get_margens_ativas_por_user(
                data.created_by_id
            )

        return self.margens_repository.get_margens_ativas_standard()
