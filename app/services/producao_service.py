"""Service helpers for production processes."""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.clientes_simplex import validar_simplex
from app.domain.datas import normalizar_data
from app.services.streamlit_sql_service import query_modelos_versoes
from app.domain import pesquisa_texto
from app.domain.prazos_producao import estado_prazo
from app.models.cliente import Cliente
from app.models.orcamento import Orcamento
from app.models.orcamento_versao import OrcamentoVersao
from app.models.producao import Producao
from app.services.orcamento_encomenda_phc_service import (
    OrcamentoEncomendaPhcService,
    normalizar_numero_encomenda,
)
from app.services.producao_atalho_orcamento_service import criar_atalho_orcamento
from app.services.producao_pastas_service import (
    caminho_versao_de_processo,
    caminho_versao_para_criar,
    criar_pasta_versao,
    encontrar_caminho_versao,
    verificar_acesso_pastas_servidor,
    eliminar_pasta_versao,
    validar_pasta_versao,
    listar_pastas_enc_arvore,
    sugerir_proxima_versao_obra,
    sugerir_proxima_versao_plano,
)

CAMPOS_EDITAVEIS_PRODUCAO = (
    "codigo_processo",
    "ano",
    "num_enc_phc",
    "versao_obra",
    "versao_plano",
    "cliente_id",
    "nome_cliente",
    "nome_cliente_simplex",
    "num_cliente_phc",
    "num_orcamento",
    "versao_orc",
    "preco_total",
    "qt_artigos",
    "estado",
    "responsavel",
    "ref_cliente",
    "obra",
    "localizacao",
    "data_inicio",
    "data_entrega",
    "tipo_pasta",
    "descricao_artigos",
    "materias_usados",
    "descricao_producao",
    "notas1",
    "notas2",
    "notas3",
    "imagem_path",
)

#: Tudo o que não é letra sem acento nem dígito conta como separador.
_PONTUACAO = re.compile(r"[^0-9a-z]+")

#: Campos onde a pesquisa procura — TODOS os do menu Produção.
#:
#: Ficam de fora ``imagem_path`` e ``pasta_servidor``: são caminhos do
#: servidor que repetem «SERVER_LE», «Dep_Producao» e o ano em todas as obras,
#: e cujo conteúdo útil (cliente e nº de encomenda) já está indexado à parte.
#: Fica também de fora ``descricao_orcamento`` (pedido do Paulo, 08-10-2026): é
#: texto do orçamento, não da produção, e não aparece no ecrã — uma obra
#: aparecia em «consola» sem se ver porquê.
_CAMPOS_PESQUISA = (
    # identificação
    "codigo_processo",
    "ano",
    "num_enc_phc",
    "versao_obra",
    "versao_plano",
    # cliente e orçamento
    "nome_cliente",
    "nome_cliente_simplex",
    "num_cliente_phc",
    "ref_cliente",
    "num_orcamento",
    "versao_orc",
    "preco_total",
    "qt_artigos",
    # estado, datas e localização
    "estado",
    "responsavel",
    "obra",
    "localizacao",
    "data_inicio",
    "data_entrega",
    "tipo_pasta",
    # os seis campos de texto: é aqui que está o resumo da obra
    "descricao_artigos",
    "materias_usados",
    "descricao_producao",
    "notas1",
    "notas2",
    "notas3",
)


class ProducaoService:
    """Application service for production workflows."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def listar_processos(self) -> list[Producao]:
        """List production processes ordered for the production page."""
        statement = select(Producao).order_by(
            Producao.created_at.desc(),
            Producao.ano.desc(),
            Producao.num_enc_phc.desc(),
        )
        return list(self.session.scalars(statement).all())

    def obter_processo(self, proc_id: int) -> Producao | None:
        """Return one production process by id."""
        return self.session.get(Producao, proc_id)

    def atualizar_processo(
        self,
        proc_id: int,
        data: dict,
        *,
        updated_by_id: int | None,
    ) -> Producao:
        """Update only editable production fields and commit the change."""
        processo = self.obter_processo(proc_id)
        if processo is None:
            raise ValueError("Processo de producao nao encontrado.")

        editaveis = campos_editaveis(data)
        for campo in ("ano", "num_enc_phc", "versao_obra", "versao_plano"):
            if campo in editaveis and editaveis[campo] is not None:
                editaveis[campo] = str(editaveis[campo]).strip()
        if "versao_obra" in editaveis:
            editaveis["versao_obra"] = _two_digit(editaveis["versao_obra"])
        if "versao_plano" in editaveis:
            editaveis["versao_plano"] = _two_digit(editaveis["versao_plano"])

        for campo, valor in editaveis.items():
            setattr(processo, campo, valor)
        processo.codigo_processo = codigo_processo_com_cliente(
            processo.ano,
            processo.num_enc_phc,
            processo.versao_obra,
            processo.versao_plano,
            nome_simplex=processo.nome_cliente_simplex,
            nome_cliente=processo.nome_cliente,
            ref_cliente=processo.ref_cliente,
        )
        processo.updated_by_id = updated_by_id

        self._validar_identidade_unica(processo)
        self.session.commit()
        self.session.refresh(processo)
        return processo

    def _validar_identidade_unica(self, processo: Producao) -> None:
        with self.session.no_autoflush:
            duplicado_codigo = self.session.scalar(
                select(Producao).where(
                    Producao.id != processo.id,
                    Producao.codigo_processo == processo.codigo_processo,
                )
            )
            if duplicado_codigo is not None:
                raise ValueError(
                    f"Ja existe outro processo com este codigo_processo: "
                    f"{processo.codigo_processo}."
                )

            duplicado_chave = self.session.scalar(
                select(Producao).where(
                    Producao.id != processo.id,
                    Producao.ano == processo.ano,
                    Producao.num_enc_phc == processo.num_enc_phc,
                    Producao.versao_obra == processo.versao_obra,
                    Producao.versao_plano == processo.versao_plano,
                )
            )
            if duplicado_chave is not None:
                raise ValueError(
                    "Ja existe outro processo com a mesma chave "
                    "(ano, encomenda, versao obra e versao CUT-RITE)."
                )


def gerar_codigo_processo(
    ano,
    num_enc_phc,
    versao_obra,
    versao_plano,
) -> str:
    """Build the production process code AA.NNNN_VV_PP."""
    ano_text = re.sub(r"\D+", "", str(ano or ""))
    aa = (ano_text[-2:] if ano_text else "00").zfill(2)
    nnnn = _num_enc_norm(num_enc_phc)
    vv = _format_digits(versao_obra, 2)
    pp = _format_digits(versao_plano, 2)
    return f"{aa}.{nnnn}_{vv}_{pp}"


def codigo_processo_com_cliente(
    ano,
    num_enc_phc,
    versao_obra,
    versao_plano,
    *,
    nome_simplex,
    nome_cliente=None,
    ref_cliente=None,
) -> str:
    """Build the process code including the folder-safe customer suffix."""
    codigo = gerar_codigo_processo(ano, num_enc_phc, versao_obra, versao_plano)
    cliente = _sanitize_cliente_para_pasta(
        nome_simplex or nome_cliente or ref_cliente or "cliente"
    )
    return f"{codigo}_{cliente}"


def gerar_nome_plano_cut_rite(
    ano,
    num_enc_phc,
    versao_obra,
    versao_plano,
    *,
    nome_cliente_simplex=None,
    nome_cliente=None,
    ref_cliente=None,
) -> str:
    """Build the external CUT-RITE plan name for one production process."""
    nnnn = _num_enc_norm(num_enc_phc)
    aa = _ano_two_digits(ano)
    if not nnnn or not aa:
        return ""

    cliente = _sanitize_nome_externo(
        nome_cliente_simplex or nome_cliente or ref_cliente
    )
    return (
        f"{nnnn}_{_two_digit(versao_obra)}_{_two_digit(versao_plano)}"
        f"_{aa}_{cliente}"
    )


def gerar_nome_enc_imos_ix(
    ano,
    num_enc_phc,
    versao_obra,
    *,
    nome_cliente_simplex=None,
    nome_cliente=None,
    ref_cliente=None,
) -> str:
    """Build the external IMOS iX order name for one production process."""
    nnnn = _num_enc_norm(num_enc_phc)
    aa = _ano_two_digits(ano)
    if not nnnn or not aa:
        return ""

    cliente = _sanitize_nome_externo(
        nome_cliente_simplex or nome_cliente or ref_cliente
    )
    return f"{nnnn}_{_two_digit(versao_obra)}_{aa}_{cliente}"


#: Critérios que um orçamento tem de cumprir para aparecer na conversão. É o
#: texto mostrado ao utilizador no diálogo — está aqui para a lista e a
#: explicação nunca poderem discordar uma da outra.
CRITERIOS_CONVERSAO = (
    "Só aparecem aqui os orçamentos que estão **Adjudicados**, que já têm "
    "**Nº Enc PHC** e que **ainda não foram passados para produção**."
)


def _processos_ja_criados(
    session: Session,
) -> dict[tuple[str, str], tuple[str, str]]:
    """(ano, nº enc) -> (código do processo, nº cliente PHC), obras 01/01 criadas.

    Cada obra entra também pela chave (``orc<id do orçamento>``, nº enc): a
    encomenda de um orçamento de dezembro pode ser já do ano seguinte, e aí o
    ano da obra não é o do orçamento (02-01-2027, orçamento 261287).

    Numa consulta só: percorrer a lista de orçamentos a perguntar obra a obra
    dava uma ida à base de dados por cada linha.

    Os números não vêm todos escritos da mesma maneira — as obras trazidas do
    V2 guardam as versões como ``1`` e não ``01``, e a mesma encomenda pode
    estar como ``100`` ou ``0100``. Por isso normaliza-se dos dois lados, como
    já faz a :func:`listar_versoes_processo`: comparar o texto cru deixava
    passar obras que já existem, e o orçamento voltava a aparecer na lista.
    """
    rows = session.execute(
        select(
            Producao.ano,
            Producao.num_enc_phc,
            Producao.versao_obra,
            Producao.versao_plano,
            Producao.codigo_processo,
            Producao.num_cliente_phc,
            Producao.orcamento_id,
        )
    ).all()

    criados: dict[tuple[str, str], tuple[str, str]] = {}
    for ano, num_enc, versao_obra, versao_plano, codigo, cliente, orc_id in rows:
        # Só a obra 01/01 conta: é a que a conversão cria, e é a única que
        # ela recusa criar outra vez.
        if _two_digit(versao_obra) != "01" or _two_digit(versao_plano) != "01":
            continue
        achado = (codigo or "", _so_digitos(cliente))
        for valor in _enc_query_values(num_enc):
            criados.setdefault((str(ano or "").strip(), valor.casefold()), achado)
            if orc_id is not None:
                criados.setdefault((f"orc{orc_id}", valor.casefold()), achado)
    return criados


def _so_digitos(valor) -> str:
    """Nº de cliente PHC só com algarismos ("35", 35 e "35.0" são o mesmo)."""
    return re.sub(r"\D", "", str(valor if valor is not None else "").split(".")[0])


def _codigo_do_processo_criado(
    ja_criados: dict[tuple[str, str], tuple[str, str]],
    ano,
    numero,
    *,
    orcamento_id=None,
    num_cliente_phc=None,
) -> str | None:
    """Código da obra já criada para esta encomenda, ou None.

    Uma obra do mesmo ano e número mas de OUTRO cliente não conta: é a
    encomenda de outro ano com o mesmo número (a nº 1 de cada ano).
    """
    cliente = _so_digitos(num_cliente_phc)
    for valor in _enc_query_values(numero):
        achado = ja_criados.get((f"orc{orcamento_id}", valor.casefold()))
        if achado is not None:
            return achado[0]
        achado = ja_criados.get((str(ano).strip(), valor.casefold()))
        if achado is not None and (not cliente or not achado[1] or achado[1] == cliente):
            return achado[0]
    return None


def levantar_orcamentos_para_conversao(
    session: Session,
) -> tuple[list[dict], list[dict]]:
    """Orçamentos prontos a converter e, à parte, os que ficaram de fora.

    A segunda lista é o que permite responder ao utilizador quando ele procura
    um orçamento que sabe que existe e não lhe aparece nada: em vez de um ecrã
    vazio, diz-se-lhe porquê — não está Adjudicado, não tem Nº Enc PHC, ou já
    foi passado para produção.
    """
    statement = (
        select(Orcamento, OrcamentoVersao, Cliente)
        .join(OrcamentoVersao, OrcamentoVersao.orcamento_id == Orcamento.id)
        .join(Cliente, Cliente.id == Orcamento.cliente_id)
        .order_by(
            Orcamento.ano.asc(),
            Orcamento.num_orcamento.asc(),
            OrcamentoVersao.numero_versao.asc(),
        )
    )

    rows = session.execute(statement).all()
    encomendas_service = OrcamentoEncomendaPhcService(session)
    ja_criados = _processos_ja_criados(session)
    convertiveis: list[dict] = []
    excluidos: list[dict] = []

    for orcamento, versao, cliente in rows:
        identificacao = {
            "ano": orcamento.ano,
            "num_orcamento": orcamento.num_orcamento,
            "numero_versao": versao.numero_versao,
            "cliente_nome": cliente.nome,
        }

        if _normalizar_texto(versao.estado) != "adjudicado":
            estado = str(versao.estado or "").strip() or "sem estado"
            excluidos.append(
                {**identificacao, "motivo": f"está em «{estado}», não Adjudicado"}
            )
            continue

        encomendas = [enc.numero for enc in encomendas_service.listar_encomendas(versao.id)]
        if not encomendas and _tem_texto(versao.enc_phc):
            encomendas = [str(versao.enc_phc).strip()]
        if not encomendas:
            excluidos.append({**identificacao, "motivo": "não tem Nº Enc PHC"})
            continue

        # Cada encomenda PHC dá origem à sua própria obra: a versão só sai da
        # lista quando TODAS já foram passadas para produção.
        por_converter = []
        ja_convertidas = []
        for numero in encomendas:
            codigo = _codigo_do_processo_criado(
                ja_criados,
                orcamento.ano,
                numero,
                orcamento_id=orcamento.id,
                num_cliente_phc=cliente.num_cliente_phc,
            )
            if codigo is None:
                por_converter.append(numero)
            else:
                ja_convertidas.append(codigo or numero)

        if not por_converter:
            excluidos.append(
                {
                    **identificacao,
                    "motivo": "já foi passado para produção "
                    f"({', '.join(ja_convertidas)})",
                }
            )
            continue

        convertiveis.append(
            {
                "orcamento_id": orcamento.id,
                "versao_id": versao.id,
                **identificacao,
                # A encomenda que a conversão vai usar por omissão: a primeira
                # que ainda não tem obra (e não a principal, que pode já ter).
                "enc_phc": por_converter[0],
                # Phase 5: as encomendas PHC da versão que faltam converter.
                "encomendas_phc": por_converter,
                # As que já têm obra, para a coluna avisar que faltam estas.
                "encomendas_convertidas": ja_convertidas,
                "preco_total": versao.preco_total,
                "is_temporary": cliente.is_temporary,
                "source_system": cliente.source_system,
                "num_cliente_phc": cliente.num_cliente_phc,
            }
        )

    return convertiveis, excluidos


def listar_orcamentos_convertiveis(session: Session) -> list[dict]:
    """Return adjudicated budget versions still waiting to become a process."""
    convertiveis, _excluidos = levantar_orcamentos_para_conversao(session)
    return convertiveis


def validar_conversao(
    *,
    estado,
    is_temporary,
    source_system,
    num_cliente_phc,
    enc_phc,
) -> list[str]:
    """Return validation errors for budget-to-production conversion."""
    erros = []
    if _normalizar_texto(estado) != "adjudicado":
        erros.append("O orçamento tem de estar Adjudicado.")
    if is_temporary:
        erros.append("O cliente ainda é temporário.")
    if _normalizar_texto(source_system) != "phc":
        erros.append("O cliente tem de ser do PHC.")
    if not _tem_texto(num_cliente_phc):
        erros.append("O cliente não tem Nº Cliente PHC.")
    if not _tem_texto(enc_phc):
        erros.append("O orçamento não tem Nº Enc PHC.")
    return erros


def extrair_dados_encomenda_phc(linhas) -> dict:
    """Datas e descrições da obra, a partir dos itens de uma encomenda PHC.

    É a MESMA leitura que o «Novo Processo» faz: a data da encomenda passa a
    Data Início, a data de entrega do PHC passa a Data Entrega, e as descrições
    dos artigos (sem repetidos, pela ordem em que vêm) enchem a Descrição
    artigos. Função pura, para se poder testar sem PHC nenhum.
    """
    primeira = next((linha for linha in linhas or [] if isinstance(linha, dict)), None)
    if primeira is None:
        return {}

    vistas: set[str] = set()
    descricoes: list[str] = []
    for linha in linhas:
        if not isinstance(linha, dict):
            continue
        texto = str(linha.get("Descricao_Artigo") or "").strip()
        if not texto or texto in vistas:
            continue
        vistas.add(texto)
        descricoes.append(texto)

    return {
        "data_inicio": str(primeira.get("Data_Encomenda") or "").strip(),
        "data_entrega": str(primeira.get("Data_Entrega") or "").strip(),
        "descricao_artigos": "\n".join(descricoes).strip(),
    }


def _linhas_do_cliente(linhas, num_cliente_phc) -> list[dict]:
    """As linhas da encomenda PHC que são deste cliente (pelo Nº Cliente PHC)."""
    cliente = _so_digitos(num_cliente_phc)
    return [
        linha
        for linha in linhas or []
        if isinstance(linha, dict) and cliente and _so_digitos(linha.get("Num_PHC")) == cliente
    ]


def escolher_ano_encomenda(linhas, num_cliente_phc) -> str | None:
    """Ano (o mais recente) em que este número de encomenda é deste cliente.

    O PHC recomeça a numeração em cada ano: a encomenda nº 1 existe em 2026 e
    em 2027, de clientes diferentes. Função pura, testável sem PHC.
    """
    anos = [
        int(ano)
        for ano in (_so_digitos(l.get("Ano")) for l in _linhas_do_cliente(linhas, num_cliente_phc))
        if ano
    ]
    return str(max(anos)) if anos else None


def ano_da_encomenda_phc(session: Session, *, num_enc_phc, num_cliente_phc) -> str | None:
    """Ano da encomenda no PHC (só SELECT), ou None quando não se sabe.

    None = encomenda de Cliente Final (``_320``, não é do PHC), PHC sem
    resposta, ou número que no PHC não é deste cliente. Quem chama propõe
    então o ano atual e deixa o utilizador corrigir.
    """
    if str(num_enc_phc or "").strip().startswith("_"):
        return None
    from app.services.encomendas_phc_service import query_phc_encomenda_itens

    try:
        linhas = query_phc_encomenda_itens(session, num_enc_phc=num_enc_phc)
    except Exception:  # noqa: BLE001 - PHC/rede/config são externos
        return None
    return escolher_ano_encomenda(linhas, num_cliente_phc)


def ano_sugerido_para_obra(session: Session, *, num_enc_phc, num_cliente_phc) -> tuple[str, bool]:
    """(ano a propor para a obra, veio do PHC?). Na falta do PHC, o ano atual.

    O ano da obra é o da ENCOMENDA, nunca o do orçamento: o orçamento 261287
    é de 2026 e a encomenda dele é a nº 1 de 2027.
    """
    ano = ano_da_encomenda_phc(
        session, num_enc_phc=num_enc_phc, num_cliente_phc=num_cliente_phc
    )
    return (ano, True) if ano else (str(datetime.now().year), False)


def dados_encomenda_phc(
    session: Session, *, ano, num_enc_phc, num_cliente_phc=None
) -> dict:
    """Ler no PHC os dados da encomenda para encher a obra.

    Devolve um dicionário vazio quando o PHC não responde (máquina sem ligação,
    encomenda que lá não existe): a obra é criada na mesma e os campos ficam
    por preencher, como estavam antes.

    Com ``num_cliente_phc``, recusa (``ValueError``) a encomenda que no PHC é
    de outro cliente: é sinal de ano errado, e a obra ia nascer com os dados e
    a pasta de outra pessoa (02-01-2027: a nº 1 de 2026 era da PCTS).
    """
    # ``_320`` é encomenda de Cliente Final: não existe no PHC, e procurar lá
    # o 320 trazia os dados de uma encomenda que não tem nada a ver.
    if str(num_enc_phc or "").strip().startswith("_"):
        return {}
    from app.services.encomendas_phc_service import query_phc_encomenda_itens

    try:
        linhas = query_phc_encomenda_itens(
            session, num_enc_phc=num_enc_phc, ano=ano
        )
    except Exception:  # noqa: BLE001 - PHC/rede/config são externos
        return {}
    com_cliente = [
        l for l in linhas or [] if isinstance(l, dict) and _so_digitos(l.get("Num_PHC"))
    ]
    if (
        _so_digitos(num_cliente_phc)
        and com_cliente
        and not _linhas_do_cliente(linhas, num_cliente_phc)
    ):
        dono = str(com_cliente[0].get("Cliente") or "").strip() or "outro cliente"
        raise ValueError(
            f"No PHC, a encomenda nº {num_enc_phc} de {ano} é de «{dono}», "
            "não do cliente deste orçamento.\n\n"
            "O ano deve estar errado. A obra NÃO foi criada: volte a converter "
            "e escolha o ano da encomenda."
        )
    return extrair_dados_encomenda_phc(linhas)


def converter_orcamento(
    session: Session,
    *,
    orcamento_id: int,
    versao_id: int,
    created_by_id: int | None,
    num_enc_phc: str | None = None,
    responsavel: str | None = None,
    dados_encomenda: dict | None = None,
    ano: str | int | None = None,
) -> Producao:
    """Convert one adjudicated budget version into a production process.

    ``ano`` é o ano da ENCOMENDA (ver :func:`ano_sugerido_para_obra`), que
    pode não ser o do orçamento; None mantém o ano do orçamento.

    ``num_enc_phc`` selects which PHC order of the version becomes the
    process (phase 5); None uses the principal order.

    ``dados_encomenda`` traz o que se lê no PHC sobre a encomenda (Data
    Início, Data Entrega e Descrição artigos), para a obra nascer com os
    mesmos campos preenchidos que nasce pelo «Novo Processo». Vem de fora
    (:func:`dados_encomenda_phc`) para este serviço não depender do PHC.
    """
    statement = (
        select(Orcamento, OrcamentoVersao, Cliente)
        .join(OrcamentoVersao, OrcamentoVersao.orcamento_id == Orcamento.id)
        .join(Cliente, Cliente.id == Orcamento.cliente_id)
        .where(Orcamento.id == orcamento_id, OrcamentoVersao.id == versao_id)
    )
    row = session.execute(statement).one_or_none()
    if row is None:
        raise ValueError("Orçamento não encontrado.")

    orcamento, versao, cliente = row
    encomendas = OrcamentoEncomendaPhcService(session).listar_encomendas(versao.id)
    escolhida = (num_enc_phc or "").strip()
    if escolhida:
        numeros = {
            normalizar_numero_encomenda(enc.numero).casefold() for enc in encomendas
        }
        if normalizar_numero_encomenda(escolhida).casefold() not in numeros:
            raise ValueError(
                f"A encomenda PHC '{escolhida}' não pertence a este orçamento."
            )
    else:
        principal = next(
            (enc.numero for enc in encomendas if enc.is_principal), None
        )
        escolhida = principal or ""

    erros = validar_conversao(
        estado=versao.estado,
        is_temporary=cliente.is_temporary,
        source_system=cliente.source_system,
        num_cliente_phc=cliente.num_cliente_phc,
        enc_phc=escolhida,
    )
    if erros:
        raise ValueError("\n".join(erros))

    ano_obra = str(ano or orcamento.ano).strip()
    if not re.fullmatch(r"(19|20|21)\d\d", ano_obra):
        raise ValueError(f"Ano da obra inválido: «{ano_obra}».")

    versao_obra = "01"
    versao_plano = "01"
    codigo_processo = codigo_processo_com_cliente(
        ano_obra,
        escolhida,
        versao_obra,
        versao_plano,
        nome_simplex=cliente.nome_simplex,
        nome_cliente=cliente.nome,
        ref_cliente=orcamento.ref_cliente,
    )
    duplicado = session.scalar(
        select(Producao).where(
            Producao.ano == ano_obra,
            # ``1`` e ``0001`` são a mesma encomenda.
            Producao.num_enc_phc.in_(_enc_query_values(escolhida)),
            Producao.versao_obra == versao_obra,
            Producao.versao_plano == versao_plano,
        )
    )
    if duplicado is not None:
        raise ValueError(
            f"Já existe o processo {duplicado.codigo_processo} "
            f"(cliente {duplicado.nome_cliente or '—'}) para a encomenda "
            f"{escolhida} de {ano_obra}.\n\nNada foi criado nem alterado. "
            "Se a encomenda é de outro ano, volte a converter e escolha esse ano."
        )

    processo = Producao(
        estado="Desenho",
        # ``_320`` e' encomenda de Cliente Final (Streamlit): gravada como
        # «Encomenda de Cliente», a pasta ia para o sitio errado e o
        # analisador diario lia o estado da encomenda PHC 320 (23-11-2026).
        tipo_pasta=(
            "Encomenda de Cliente Final"
            if str(escolhida or "").strip().startswith("_")
            else "Encomenda de Cliente"
        ),
        versao_obra=versao_obra,
        versao_plano=versao_plano,
        codigo_processo=codigo_processo,
        ano=ano_obra,
        num_enc_phc=escolhida,
        orcamento_id=orcamento.id,
        cliente_id=cliente.id,
        nome_cliente=cliente.nome,
        nome_cliente_simplex=cliente.nome_simplex,
        num_cliente_phc=cliente.num_cliente_phc,
        ref_cliente=orcamento.ref_cliente,
        num_orcamento=orcamento.num_orcamento,
        versao_orc=f"{int(versao.numero_versao):02d}",
        obra=versao.obra,
        localizacao=versao.localizacao,
        descricao_orcamento=versao.descricao,
        preco_total=versao.preco_total,
        responsavel=str(responsavel or "").strip() or None,
        # Os mesmos campos que o «Novo Processo» traz do PHC.
        descricao_artigos=str(
            (dados_encomenda or {}).get("descricao_artigos") or ""
        ).strip()
        or None,
        data_inicio=normalizar_data((dados_encomenda or {}).get("data_inicio")) or None,
        data_entrega=normalizar_data((dados_encomenda or {}).get("data_entrega"))
        or None,
        created_by_id=created_by_id,
    )
    session.add(processo)
    session.commit()
    session.refresh(processo)
    return processo


def criar_processo_externo(
    session,
    *,
    dados: dict,
    responsavel: str | None = None,
    criar_pasta: bool = True,
    created_by_id: int | None,
) -> Producao:
    """Cria uma Producao a partir do resultado do diálogo Novo Processo (PHC/Streamlit).

    Versao 01/01; estado inicial "Desenho". Por defeito cria também a pasta no
    servidor (criar_pasta=True) e guarda em pasta_servidor.
    """
    source = str(dados.get("source") or "").strip().lower()
    if source not in {"phc", "streamlit"}:
        raise ValueError("Origem invalida (PHC ou Streamlit).")

    nome_cliente = str(dados.get("nome_cliente") or "").strip()
    if not nome_cliente:
        raise ValueError("Nome do cliente em falta.")

    ano = str(dados.get("ano") or "").strip()
    num_enc_phc = str(dados.get("num_enc_phc") or "").strip()
    if not ano or not num_enc_phc:
        raise ValueError("Ano e Num Enc em falta.")

    tipo_pasta = (
        "Encomenda de Cliente Final"
        if source == "streamlit"
        else "Encomenda de Cliente"
    )
    versao_obra, versao_plano = "01", "01"
    # O nome abreviado vem do PHC/Streamlit e nunca do nome completo: é ele que
    # dá o nome à pasta, ao plano CUT-RITE e à encomenda iMos.
    nome_simplex = str(dados.get("nome_cliente_simplex") or "").strip()
    erro_simplex = validar_simplex(
        nome_simplex,
        nome_cliente=nome_cliente,
        origem="Streamlit" if source == "streamlit" else "PHC",
    )
    if erro_simplex:
        raise ValueError(erro_simplex)
    ref_cliente = str(dados.get("ref_cliente") or "").strip() or None

    codigo_processo = codigo_processo_com_cliente(
        ano,
        num_enc_phc,
        versao_obra,
        versao_plano,
        nome_simplex=nome_simplex,
        nome_cliente=nome_cliente,
        ref_cliente=ref_cliente,
    )
    duplicado = session.scalar(
        select(Producao).where(
            Producao.ano == ano,
            # O PHC dá ``1`` e o Martelo guarda ``0001``: é a mesma encomenda.
            Producao.num_enc_phc.in_(_enc_query_values(num_enc_phc)),
            Producao.versao_obra == versao_obra,
            Producao.versao_plano == versao_plano,
        )
    )
    if duplicado is not None:
        raise ValueError(
            f"Ja existe o processo {duplicado.codigo_processo}. "
            "Para outra versao use 'Nova Versao'."
        )

    processo = Producao(
        estado="Desenho",
        tipo_pasta=tipo_pasta,
        versao_obra=versao_obra,
        versao_plano=versao_plano,
        codigo_processo=codigo_processo,
        ano=ano,
        num_enc_phc=num_enc_phc,
        nome_cliente=nome_cliente,
        nome_cliente_simplex=nome_simplex,
        num_cliente_phc=str(dados.get("num_cliente_phc") or "").strip() or None,
        ref_cliente=ref_cliente,
        responsavel=str(responsavel or "").strip() or None,
        descricao_artigos=str(dados.get("descricao_artigos") or "").strip() or None,
        data_inicio=normalizar_data(dados.get("data_inicio")) or None,
        data_entrega=normalizar_data(dados.get("data_entrega")) or None,
        created_by_id=created_by_id,
    )

    # Ligar já à ficha do cliente: sem isto o aviso ao cliente não encontrava
    # os emails dele (as obras sem orçamento ficavam todas sem cliente_id).
    if processo.num_cliente_phc:
        processo.cliente_id = session.scalar(
            select(Cliente.id)
            .where(Cliente.num_cliente_phc == processo.num_cliente_phc)
            .limit(1)
        )

    if criar_pasta:
        # Se a encomenda já tem pastas no servidor (criadas por outro sistema
        # ou à mão), a obra entra nelas em vez de abrir uma árvore paralela.
        # Sem acesso ao servidor não se sabe que pastas existem: parar já.
        aviso_pastas = verificar_acesso_pastas_servidor(
            session, ano=processo.ano, tipo_pasta=processo.tipo_pasta
        )
        if aviso_pastas:
            raise ValueError(aviso_pastas)
        caminho = caminho_versao_para_criar(
            session,
            ano=processo.ano,
            tipo_pasta=processo.tipo_pasta,
            num_enc_phc=processo.num_enc_phc,
            versao_obra=processo.versao_obra,
            versao_plano=processo.versao_plano,
            nome_simplex=processo.nome_cliente_simplex,
            nome_cliente=processo.nome_cliente,
            ref_cliente=processo.ref_cliente,
        )
        criar_pasta_versao(caminho)
        processo.pasta_servidor = str(caminho)
        criar_atalho_orcamento(session, processo, caminho)

    session.add(processo)
    session.commit()
    session.refresh(processo)
    return processo


def listar_versoes_processo(
    session: Session,
    *,
    ano,
    num_enc_phc,
) -> set[tuple[str, str]]:
    """Return existing (versao_obra, versao_plano) pairs for an order."""
    enc_values = _enc_query_values(num_enc_phc)
    statement = select(Producao.versao_obra, Producao.versao_plano).where(
        Producao.ano == str(ano),
        Producao.num_enc_phc.in_(enc_values),
    )
    return {
        (_two_digit(versao_obra), _two_digit(versao_plano))
        for versao_obra, versao_plano in session.execute(statement).all()
        if versao_obra is not None and versao_plano is not None
    }


def listar_processos_por_encomenda(
    session: Session,
    *,
    ano,
    num_enc_phc,
) -> list[Producao]:
    """Devolve as obras existentes para uma encomenda (ano + num_enc_phc)."""
    enc_values = _enc_query_values(num_enc_phc)
    if not enc_values:
        return []
    statement = (
        select(Producao)
        .where(
            Producao.ano == str(ano),
            Producao.num_enc_phc.in_(enc_values),
        )
        .order_by(Producao.versao_obra.asc(), Producao.versao_plano.asc())
    )
    return list(session.scalars(statement).all())


def preparar_nova_versao(
    session: Session,
    *,
    processo_id: int,
) -> dict:
    """Collect current process, existing versions and version suggestions."""
    processo = session.get(Producao, processo_id)
    if processo is None:
        raise ValueError("Processo de producao nao encontrado.")

    aviso_pastas = verificar_acesso_pastas_servidor(
        session, ano=processo.ano, tipo_pasta=processo.tipo_pasta
    )
    folder_root, folder_tree = listar_pastas_enc_arvore(
        session,
        ano=processo.ano,
        num_enc_phc=processo.num_enc_phc,
        tipo_pasta=processo.tipo_pasta,
    )
    martelo_keys = set(
        listar_versoes_processo(
            session,
            ano=processo.ano,
            num_enc_phc=processo.num_enc_phc,
        )
    )
    folder_keys = _existing_keys_from_folder_tree(
        processo.num_enc_phc,
        folder_tree,
    )
    streamlit_keys = query_modelos_versoes(
        session, ano=processo.ano, num_enc_phc=processo.num_enc_phc,
    )
    # Tudo o que está ocupado (serve para as sugestões saltarem estes números).
    existing_keys = martelo_keys | folder_keys | streamlit_keys
    # O que NÃO se pode criar: o que já é processo no Martelo e as pastas
    # «órfãs» (sem registo em lado nenhum). Um Modelo/Versão que só existe no
    # Streamlit pode ser criado no Martelo, com ou sem pasta já feita.
    blocked_keys = martelo_keys | (folder_keys - streamlit_keys)

    versao_obra_atual = _two_digit(processo.versao_obra)
    sug_cutrite = (
        versao_obra_atual,
        sugerir_proxima_versao_plano(
            session,
            ano=processo.ano,
            num_enc_phc=processo.num_enc_phc,
            versao_obra=versao_obra_atual,
            tipo_pasta=processo.tipo_pasta,
        ),
    )
    sug_cutrite = (
        sug_cutrite[0],
        _next_plano_from_keys(existing_keys, sug_cutrite[0], start=sug_cutrite[1]),
    )

    sug_obra = (
        sugerir_proxima_versao_obra(
            session,
            ano=processo.ano,
            num_enc_phc=processo.num_enc_phc,
            tipo_pasta=processo.tipo_pasta,
        ),
        "01",
    )
    sug_obra = (
        _next_obra_from_keys(existing_keys, start=sug_obra[0]),
        "01",
    )

    return {
        "processo_atual": processo,
        "existing_keys": existing_keys,
        "blocked_keys": blocked_keys,
        "martelo_keys": martelo_keys,
        "folder_keys": folder_keys,
        "streamlit_keys": streamlit_keys,
        "folder_root": folder_root,
        "folder_tree": folder_tree,
        "aviso_pastas": aviso_pastas,
        "sug_cutrite": sug_cutrite,
        "sug_obra": sug_obra,
    }


def criar_nova_versao(
    session: Session,
    *,
    processo_id: int,
    versao_obra,
    versao_plano,
    criar_pasta: bool = True,
    current_user_id: int | None = None,
) -> Producao:
    """Create a new production process version, optionally creating its folder.

    Um Modelo/Versão que já existe no Streamlit (obra começada lá) pode ser
    criado no Martelo: fica ligado à mesma obra pela chave ano + encomenda +
    modelo + versão, e nada é escrito no Streamlit. Se a pasta já existir no
    servidor é usada tal como está (``novo.pasta_ja_existia`` fica a True).
    """
    origem = session.get(Producao, processo_id)
    if origem is None:
        raise ValueError("Processo de producao nao encontrado.")

    ver_obra = _two_digit(versao_obra)
    ver_plano = _two_digit(versao_plano)
    if not all(str(v).strip().isdigit() and 1 <= int(str(v).strip()) <= 99
               for v in (versao_obra, versao_plano)):
        raise ValueError("Modelo e Versão devem estar entre 01 e 99.")
    if (ver_obra, ver_plano) in listar_versoes_processo(
        session,
        ano=origem.ano,
        num_enc_phc=origem.num_enc_phc,
    ):
        raise ValueError("Ja existe um processo com esta versao.")

    # Se a consulta falhar levanta ValueError: sem saber o que há no Streamlit
    # não se cria nada.
    no_streamlit = (ver_obra, ver_plano) in query_modelos_versoes(
        session, ano=origem.ano, num_enc_phc=origem.num_enc_phc,
    )
    if criar_pasta:
        # Sem acesso ao servidor a lista de pastas vem vazia e a verificação
        # abaixo deixava passar um Modelo/Versão que já tem pasta.
        aviso_pastas = verificar_acesso_pastas_servidor(
            session, ano=origem.ano, tipo_pasta=origem.tipo_pasta
        )
        if aviso_pastas:
            raise ValueError(aviso_pastas)
    _, folder_tree = listar_pastas_enc_arvore(
        session, ano=origem.ano, num_enc_phc=origem.num_enc_phc, tipo_pasta=origem.tipo_pasta,
    )
    if not no_streamlit and (ver_obra, ver_plano) in _existing_keys_from_folder_tree(
        origem.num_enc_phc, folder_tree
    ):
        raise ValueError("O Modelo/Versão já existe nas pastas do servidor.")

    codigo_processo = codigo_processo_com_cliente(
        origem.ano,
        origem.num_enc_phc,
        ver_obra,
        ver_plano,
        nome_simplex=origem.nome_cliente_simplex,
        nome_cliente=origem.nome_cliente,
        ref_cliente=origem.ref_cliente,
    )
    duplicado_codigo = session.scalar(
        select(Producao).where(Producao.codigo_processo == codigo_processo)
    )
    if duplicado_codigo is not None:
        raise ValueError(f"Ja existe o processo {duplicado_codigo.codigo_processo}.")

    novo = Producao(
        estado="Desenho",
        versao_obra=ver_obra,
        versao_plano=ver_plano,
        codigo_processo=codigo_processo,
        ano=origem.ano,
        num_enc_phc=origem.num_enc_phc,
        cliente_id=origem.cliente_id,
        nome_cliente=origem.nome_cliente,
        nome_cliente_simplex=origem.nome_cliente_simplex,
        num_cliente_phc=origem.num_cliente_phc,
        ref_cliente=origem.ref_cliente,
        orcamento_id=origem.orcamento_id,
        num_orcamento=origem.num_orcamento,
        versao_orc=origem.versao_orc,
        obra=origem.obra,
        localizacao=origem.localizacao,
        descricao_orcamento=origem.descricao_orcamento,
        descricao_artigos=origem.descricao_artigos,
        materias_usados=origem.materias_usados,
        descricao_producao=origem.descricao_producao,
        notas1=origem.notas1,
        notas2=origem.notas2,
        notas3=origem.notas3,
        preco_total=origem.preco_total,
        qt_artigos=origem.qt_artigos,
        responsavel=origem.responsavel,
        tipo_pasta=origem.tipo_pasta,
        data_inicio=origem.data_inicio,
        data_entrega=origem.data_entrega,
        created_by_id=current_user_id,
    )

    pasta_ja_existia = False
    if criar_pasta:
        dados_pasta = dict(
            ano=novo.ano,
            tipo_pasta=novo.tipo_pasta,
            num_enc_phc=novo.num_enc_phc,
            versao_obra=novo.versao_obra,
            versao_plano=novo.versao_plano,
            nome_simplex=novo.nome_cliente_simplex,
            nome_cliente=novo.nome_cliente,
            ref_cliente=novo.ref_cliente,
        )
        # Obra começada no Streamlit: a pasta pode já estar feita. Usa-se tal
        # como está, sem a recriar nem tocar no que lá estiver.
        caminho = encontrar_caminho_versao(session, **dados_pasta) if no_streamlit else None
        if caminho is not None:
            pasta_ja_existia = True
        else:
            # Entra na árvore que já existe para esta encomenda (o nome do cliente
            # nas pastas antigas nem sempre é o que está na base de dados).
            caminho = caminho_versao_para_criar(session, **dados_pasta)
            criar_pasta_versao(caminho, exist_ok=False)
        novo.pasta_servidor = str(caminho)
        criar_atalho_orcamento(session, novo, caminho)

    session.add(novo)
    session.commit()
    session.refresh(novo)
    novo.pasta_ja_existia = pasta_ja_existia
    novo.ja_no_streamlit = no_streamlit
    return novo


def eliminar_processo(session: Session, proc_id: int) -> None:
    """Delete one production process record without committing."""
    processo = session.get(Producao, proc_id)
    if processo is None:
        raise ValueError("Processo de producao nao encontrado.")
    session.delete(processo)


class PastaNaoApagadaError(OSError):
    """O registo já foi eliminado, mas a pasta da obra ficou no servidor."""


def eliminar_processo_completo(
    session: Session,
    *,
    processo_id: int,
    apagar_registo: bool,
    apagar_pasta: bool,
) -> None:
    """Delete the selected production process folder and/or database record.

    Primeiro o registo (com commit), só depois a pasta: apagar uma pasta não
    tem volta, por isso só se toca nela quando a base já confirmou. Se a pasta
    não sair, o registo já saiu e levanta-se ``PastaNaoApagadaError``.
    """
    if not apagar_registo and not apagar_pasta:
        raise ValueError("Escolha o registo, a pasta, ou ambos para eliminar.")

    processo = session.get(Producao, processo_id)
    if processo is None:
        raise ValueError("Processo de producao nao encontrado.")

    caminho = caminho_versao_de_processo(session, processo) if apagar_pasta else None
    if caminho is not None:
        # Pasta com nome inesperado, fora da base ou inexistente: sai-se aqui,
        # antes de apagar o registo.
        validar_pasta_versao(session, caminho, nome_esperado=caminho.name)

    if apagar_registo:
        eliminar_processo(session, processo_id)
        session.commit()

    if caminho is not None:
        try:
            eliminar_pasta_versao(session, caminho, nome_esperado=caminho.name)
        except (OSError, ValueError) as erro:
            if not apagar_registo:
                raise
            raise PastaNaoApagadaError(
                "O registo da obra foi eliminado, mas a pasta NÃO foi apagada "
                f"e continua no servidor:\n{caminho}\n\nMotivo: {erro}"
            ) from erro


def campos_editaveis(data: dict) -> dict:
    """Return only fields that are editable in the production detail form."""
    return {
        campo: data[campo]
        for campo in CAMPOS_EDITAVEIS_PRODUCAO
        if campo in data
    }


def _normalizar_texto(valor) -> str:
    texto = "" if valor is None else str(valor).strip().lower()
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(char for char in texto if not unicodedata.combining(char))


def _tem_texto(valor) -> bool:
    return bool(str(valor or "").strip())


def _format_digits(valor, width: int) -> str:
    digits = re.sub(r"\D+", "", str(valor or ""))
    if not digits:
        return "0".zfill(width)
    return str(int(digits)).zfill(width)


def _enc_query_values(valor) -> set[str]:
    raw = str(valor or "").strip()
    norm = _num_enc_norm(raw)
    return {value for value in (raw, norm) if value}


def _num_enc_norm(valor) -> str:
    texto = str(valor or "").strip()
    if not texto:
        return ""
    if texto.startswith("_"):
        digits = re.sub(r"\D+", "", texto[1:])
        return f"_{digits.zfill(3)}" if digits else ""
    digits = re.sub(r"\D+", "", texto)
    return digits.zfill(4) if digits else ""


def _two_digit(valor) -> str:
    return _format_digits(valor, 2)


def _ano_two_digits(valor) -> str:
    digits = re.sub(r"\D+", "", str(valor or ""))
    if not digits:
        return ""
    return digits[-2:].zfill(2)


def _sanitize_nome_externo(valor) -> str:
    texto = str(valor or "").strip() or "CLIENTE"
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(char for char in texto if not unicodedata.combining(char))
    texto = re.sub(r"\s+", "_", texto.upper())
    texto = re.sub(r"[^A-Z0-9_-]+", "_", texto)
    texto = re.sub(r"_+", "_", texto).strip("_")
    return texto or "CLIENTE"


def _sanitize_cliente_para_pasta(valor) -> str:
    texto = re.sub(r"[\\/:*?\"<>|]", "_", str(valor or ""))
    return texto.strip() or "cliente"


def _existing_keys_from_folder_tree(
    num_enc_phc,
    folder_tree: dict[str, dict[str, list[str]]],
) -> set[tuple[str, str]]:
    enc = _num_enc_norm(num_enc_phc)
    if not enc:
        return set()

    pattern = re.compile(
        rf"^{re.escape(enc)}(?:_|-| )(?P<vv>\d{{2}})(?:_|-| )(?P<pp>\d{{2}})(?:_|-| |$)",
        re.IGNORECASE,
    )
    keys: set[tuple[str, str]] = set()
    for versoes_obra in (folder_tree or {}).values():
        for versoes_plano in versoes_obra.values():
            for nome_pasta in versoes_plano:
                match = pattern.match(str(nome_pasta or ""))
                if match:
                    keys.add(
                        (
                            _two_digit(match.group("vv")),
                            _two_digit(match.group("pp")),
                        )
                    )
    return keys


def _next_plano_from_keys(
    keys: set[tuple[str, str]],
    versao_obra,
    *,
    start,
) -> str:
    vv = _two_digit(versao_obra)
    candidate = max(1, _as_positive_int(start))
    used = {pp for key_vv, pp in keys if key_vv == vv}
    while _two_digit(candidate) in used:
        candidate += 1
    return _two_digit(candidate)


def _next_obra_from_keys(keys: set[tuple[str, str]], *, start) -> str:
    candidate = max(1, _as_positive_int(start))
    used = {vv for vv, _pp in keys}
    while _two_digit(candidate) in used:
        candidate += 1
    return _two_digit(candidate)


def _as_positive_int(value) -> int:
    try:
        return max(1, int(str(value).strip()))
    except (TypeError, ValueError):
        return 1


def termos_pesquisa(texto, sinonimos=None) -> list[frozenset[str]]:
    """Split the search text into the roots that satisfy each written word."""
    return pesquisa_texto.expandir_termos(texto, sinonimos)


def indice_pesquisa(processo) -> frozenset[str]:
    """Root index of one process, used to compare quickly."""
    return pesquisa_texto.indexar(
        getattr(processo, campo, None) for campo in _CAMPOS_PESQUISA
    )


#: Nome de cada campo pesquisado, como aparece no ecrã da Produção.
ROTULOS_CAMPOS_PESQUISA = {
    "codigo_processo": "Processo",
    "ano": "Ano",
    "num_enc_phc": "Nº Enc PHC",
    "versao_obra": "Modelo",
    "versao_plano": "Versão",
    "nome_cliente": "Cliente",
    "nome_cliente_simplex": "Cliente simplex",
    "num_cliente_phc": "Nº Cliente PHC",
    "ref_cliente": "Ref Cliente",
    "num_orcamento": "Nº Orçamento",
    "versao_orc": "V. Orç",
    "preco_total": "Preço total",
    "qt_artigos": "Qt artigos",
    "estado": "Estado",
    "responsavel": "Responsável",
    "obra": "Obra",
    "localizacao": "Localização",
    "data_inicio": "Data Início",
    "data_entrega": "Data Entrega",
    "tipo_pasta": "Tipo Pasta",
    "descricao_artigos": "Descrição artigos",
    "materias_usados": "Matérias usados",
    "descricao_producao": "Descrição produção",
    "notas1": "Notas 1",
    "notas2": "Notas 2",
    "notas3": "Notas 3",
}


def campos_encontrados(processo, termos) -> list[str]:
    """Campos da obra onde está cada palavra procurada, pela ordem do ecrã.

    Serve para explicar porque uma obra apareceu: a palavra pode estar só nas
    notas, ou num campo que a coluna da tabela mostra cortado.
    """
    if not termos:
        return []

    encontrados: list[str] = []
    for campo in _CAMPOS_PESQUISA:
        indice = pesquisa_texto.indexar([getattr(processo, campo, None)])
        if not indice:
            continue
        if any(pesquisa_texto.corresponde(indice, [termo]) for termo in termos):
            encontrados.append(campo)
    return encontrados


def vocabulario_pesquisa(processos) -> set[str]:
    """Every root present in a list, for the «quis dizer…» suggestion."""
    vocabulario: set[str] = set()
    for processo in processos or []:
        vocabulario.update(indice_pesquisa(processo))
    return vocabulario


def _partes_enc(valor) -> tuple[bool, str]:
    """Separar um nº de encomenda em (é do Streamlit, dígitos sem zeros à frente).

    ``1449`` -> ``(False, "1449")``; ``0100`` -> ``(False, "100")``;
    ``_182`` -> ``(True, "182")``. O underscore faz parte do número e distingue
    duas obras diferentes, por isso viaja à parte dos dígitos.
    """
    texto = str(valor or "").strip()
    digitos = re.sub(r"\D+", "", texto).lstrip("0")
    return texto.startswith("_"), digitos


def enc_phc_corresponde(valor, procurado) -> bool:
    """True quando o nº de encomenda da obra serve o que foi escrito.

    Compara pelo **início** do número, para a lista ir estreitando à medida que
    se escreve: ``14`` mostra 1449, 1463 e 1494; ``1449`` deixa só uma. Ignora
    os zeros à frente (``0100`` = ``100``) e respeita o underscore: ``182``
    NÃO encontra ``_182``, porque são encomendas diferentes — uma é do PHC e a
    outra do Streamlit.
    """
    procurado_streamlit, procurado_digitos = _partes_enc(procurado)
    if not procurado_digitos:
        return True

    valor_streamlit, valor_digitos = _partes_enc(valor)
    if procurado_streamlit != valor_streamlit:
        return False
    return valor_digitos.startswith(procurado_digitos)


def processo_corresponde(
    processo,
    *,
    termos=(),
    estado=None,
    cliente=None,
    responsavel=None,
    so_atrasadas=False,
    enc_phc=None,
    indice=None,
) -> bool:
    """Return True when one process matches the current search and filters.

    Shared by ``filtrar_processos`` and the production table proxy model, so
    a lista e a tabela usam exatamente as mesmas regras. ``indice`` permite
    reaproveitar as raízes já calculadas para esta obra.
    """
    estado_norm = _normalizar_filtro(estado)
    cliente_norm = _normalizar_filtro(cliente)
    responsavel_norm = _normalizar_filtro(responsavel)

    if estado_norm and _texto(getattr(processo, "estado", None)) != estado_norm:
        return False
    if (
        cliente_norm
        and _texto(getattr(processo, "nome_cliente", None)) != cliente_norm
    ):
        return False
    if (
        responsavel_norm
        and _texto(getattr(processo, "responsavel", None)) != responsavel_norm
    ):
        return False
    if so_atrasadas and not estado_prazo(
        getattr(processo, "data_entrega", None),
        getattr(processo, "estado", None),
    ).atrasada:
        return False
    if not enc_phc_corresponde(getattr(processo, "num_enc_phc", None), enc_phc):
        return False

    if not termos:
        return True

    if indice is None:
        indice = indice_pesquisa(processo)
    return pesquisa_texto.corresponde(indice, termos)


def filtrar_processos(
    todos,
    *,
    texto="",
    estado=None,
    cliente=None,
    responsavel=None,
    so_atrasadas=False,
    sinonimos=None,
) -> list[Producao]:
    """Filter production processes in memory, case-insensitively."""
    termos = termos_pesquisa(texto, sinonimos)
    return [
        processo
        for processo in (todos or [])
        if processo_corresponde(
            processo,
            termos=termos,
            estado=estado,
            cliente=cliente,
            responsavel=responsavel,
            so_atrasadas=so_atrasadas,
        )
    ]


def _normalizar_filtro(valor) -> str | None:
    texto = _texto(valor)
    if not texto or texto == "todos":
        return None
    return texto


def _texto(valor) -> str:
    """Normalise text for searching (delega no motor de pesquisa)."""
    return pesquisa_texto.normalizar(valor)
