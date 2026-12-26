"""Auditoria de 26-12-2026: erros de contas no custeio (achados 1 a 5, 15 e 18)."""

from __future__ import annotations

from decimal import Decimal

import pytest

import app.models  # noqa: F401  (regista os modelos todos na Base.metadata)
from app.domain.colar_excel import parse_bloco_medidas_excel
from app.domain.custo_producao import (
    calcular_custo_furacao,
    calcular_custo_rasgo_cnc,
    calcular_custo_revestimento_faces,
)
from app.domain.custos import calcular_custo_mp, fator_desperdicio
from app.domain.medidas import normalizar_numero
from app.domain.numeros import (
    mensagem_milhar_ambiguo,
    milhar_ambiguo,
    parse_decimal_humano,
)
from app.models import OrcamentoItem, OrcamentoVersao
from app.repositories.orcamento_item_custeio_linha_repository import (
    OrcamentoItemCusteioLinhaRepository,
)
from app.services.orcamento_item_custeio_linha_service import (
    NAO_MEXER,
    OrcamentoItemCusteioLinhaService,
)
from app.services.relatorio_consumos_service import RelatorioConsumosService

PLACA = ("LE01", "AGL", Decimal("19"))


def _versao_com_item(session, *, altura="1000", profundidade="1000") -> tuple[int, int]:
    versao = OrcamentoVersao(
        orcamento_id=1, numero_versao=1, codigo_versao="V1", estado="ATIVO",
        margem_lucro_pct=Decimal("0"),
    )
    session.add(versao)
    session.flush()
    item = OrcamentoItem(
        orcamento_versao_id=versao.id, ordem=1, tipo_item="OUTRO", item="Item 1",
        quantidade=Decimal("1"), altura=Decimal(altura), largura=Decimal("1000"),
        profundidade=Decimal(profundidade),
    )
    session.add(item)
    session.flush()
    return versao.id, item.id


def _linha_placa(session, item_id, **kw):
    """Peça de placa 2800×2070 (5,796 m²) com medidas H × P do item."""
    base = dict(
        orcamento_item_id=item_id, tipo_linha="PECA", descricao="Lateral",
        unidade="m2", quantidade=Decimal("1"), comp="H", larg="P",
        comp_mp=Decimal("2800"), larg_mp=Decimal("2070"), esp_mp=Decimal("19"),
        preco_liquido=Decimal("10"), desperdicio_percentagem=Decimal("0"),
        ref_le="LE01", descricao_no_orcamento="AGL", nivel=0, ativo=True,
    )
    base.update(kw)
    return OrcamentoItemCusteioLinhaRepository(session).create_linha(**base)


def _ler(session, linha_id):
    return OrcamentoItemCusteioLinhaRepository(session).get_by_id(linha_id)


def _marcar_nao_stock(service, versao_id, ligado=True) -> None:
    service.guardar_nao_stock(versao_id, [(*PLACA, ligado)])


# ----- 1. QT 0 não cobra 1 unidade -----


def test_qt_zero_nao_cobra_furacao_rasgo_nem_revestimento() -> None:
    assert calcular_custo_furacao(8, 0, Decimal("0.15")) == (Decimal("0"), None)
    assert calcular_custo_rasgo_cnc(2000, 500, 0, 1, 0, Decimal("1.2")) == (
        Decimal("0"), None,
    )
    assert calcular_custo_revestimento_faces(Decimal("1.5"), 2, 0, 4) == (
        Decimal("0"), None,
    )


def test_qt_em_falta_continua_a_contar_como_uma_unidade() -> None:
    assert calcular_custo_furacao(8, None, Decimal("0.15"))[0] == Decimal("1.20")
    assert calcular_custo_rasgo_cnc(2000, 500, None, 1, 0, Decimal("1.2"))[0] == (
        Decimal("2.4")
    )
    assert calcular_custo_revestimento_faces(Decimal("1.5"), 2, None, 4)[0] == (
        Decimal("12.0")
    )


def test_qt_zero_nao_cobra_operacao_manual(session) -> None:
    _, item_id = _versao_com_item(session)
    linha = OrcamentoItemCusteioLinhaRepository(session).create_linha(
        orcamento_item_id=item_id, tipo_linha="OPERACAO_MANUAL", descricao="Montar",
        quantidade=Decimal("0"), minutos_unitarios=Decimal("30"),
        tempo_manual=Decimal("30"), nivel=0, ativo=True,
    )
    session.commit()

    OrcamentoItemCusteioLinhaService(session)._recalcular_operacao_manual(
        _ler(session, linha.id), tipo_efetivo="STD"
    )

    assert _ler(session, linha.id).tempo_manual == Decimal("0")


# ----- 2 e 3. Placa Não-Stock: desperdício abaixo de 1 % e peça pequena -----


def test_desperdicio_e_sempre_percentagem() -> None:
    """Decisão do Paulo (26-12-2026): 0,5 = 0,5 %, nunca 50 %."""
    assert fator_desperdicio(0.5) == Decimal("1.005")
    assert fator_desperdicio(0.99) == Decimal("1.0099")
    assert fator_desperdicio(1) == Decimal("1.01")
    assert fator_desperdicio(10) == Decimal("1.1")
    assert fator_desperdicio(None) == Decimal("1")
    custo, _ = calcular_custo_mp(Decimal("5.76"), 1, 10, Decimal("0.625"), "M2")
    assert custo == Decimal("57.96")


def test_linha_com_desperdicio_de_meio_por_cento(session) -> None:
    """Área 1 m² × 10 €/m² × 1,005 = 10,05 € (e não 15 €)."""
    _, item_id = _versao_com_item(session)
    linha = _linha_placa(session, item_id, desperdicio_percentagem=Decimal("0.5"))
    session.commit()

    OrcamentoItemCusteioLinhaService(session).recalcular_item_completo(item_id)

    gravada = _ler(session, linha.id)
    assert gravada.desperdicio_percentagem == Decimal("0.5")
    assert gravada.custo_mp == Decimal("10.05")


def test_nao_stock_com_pecas_quase_a_encher_a_placa(session) -> None:
    """Placa 5,796 m², peças 5,76 m², 10 €/m²: 57,96 € (e não 93,60 €)."""
    versao_id, item_id = _versao_com_item(session, altura="2400", profundidade="2400")
    linha = _linha_placa(session, item_id)
    session.commit()
    service = RelatorioConsumosService(session)
    _marcar_nao_stock(service, versao_id)

    service.recalcular_versao(versao_id)
    assert _ler(session, linha.id).desperdicio_percentagem == Decimal("0.625")
    assert _ler(session, linha.id).custo_mp == Decimal("57.96")

    # O «Atualizar» do item (sem passar pela versão) lê o 0,625 guardado.
    OrcamentoItemCusteioLinhaService(session).recalcular_item_completo(item_id)
    assert _ler(session, linha.id).custo_mp == Decimal("57.96")

    service.recalcular_versao(versao_id)
    assert _ler(session, linha.id).custo_mp == Decimal("57.96")


def test_nao_stock_com_peca_pequena_da_a_placa_inteira(session) -> None:
    """Placa 2800×2070 numa só peça de 200×250, a 30 €/m²: 173,88 €."""
    versao_id, item_id = _versao_com_item(session, altura="200", profundidade="250")
    linha = _linha_placa(session, item_id, preco_liquido=Decimal("30"))
    session.commit()
    service = RelatorioConsumosService(session)
    _marcar_nao_stock(service, versao_id)

    service.recalcular_versao(versao_id)

    gravada = _ler(session, linha.id)
    assert gravada.desperdicio_percentagem == Decimal("11492")  # acima de 9999,9999
    assert gravada.custo_mp == Decimal("173.88")


def test_colunas_do_desperdicio_aguentam_a_placa_inteira() -> None:
    from app.models import OrcamentoItemCusteioLinha

    for coluna in ("desperdicio_percentagem", "desperdicio_percentagem_original"):
        tipo = OrcamentoItemCusteioLinha.__table__.c[coluna].type
        assert (tipo.precision, tipo.scale) == (12, 4)


# ----- 4. Trocar o material de uma linha Não-Stock -----


def test_trocar_material_nao_repoe_desperdicio_do_material_antigo(session) -> None:
    versao_id, item_id = _versao_com_item(session)
    linha = _linha_placa(session, item_id, desperdicio_percentagem=Decimal("10"))
    session.commit()
    service = RelatorioConsumosService(session)
    _marcar_nao_stock(service, versao_id)
    service.recalcular_versao(versao_id)
    assert _ler(session, linha.id).desperdicio_percentagem_original == Decimal("10")

    # Troca para a placa B (15 %), que não é Não-Stock.
    OrcamentoItemCusteioLinhaService(session).atualizar_material_local_linha(
        linha.id,
        {
            "ref_le": "LE02", "descricao_no_orcamento": "MDF", "unidade": "m2",
            "preco_liquido": Decimal("10"), "desperdicio_percentagem": Decimal("15"),
        },
    )
    service.recalcular_versao(versao_id)

    gravada = _ler(session, linha.id)
    assert gravada.desperdicio_percentagem == Decimal("15")
    assert gravada.desperdicio_percentagem_original is None
    assert gravada.custo_mp == Decimal("11.5")  # 1 m² × 10 € × 1,15


def test_mudar_so_o_preco_mantem_o_desperdicio_guardado(session) -> None:
    """O diálogo devolve a % da placa inteira sem lhe mexer: o guardado fica."""
    versao_id, item_id = _versao_com_item(session)
    linha = _linha_placa(session, item_id, desperdicio_percentagem=Decimal("10"))
    session.commit()
    service = RelatorioConsumosService(session)
    _marcar_nao_stock(service, versao_id)
    service.recalcular_versao(versao_id)
    da_placa_inteira = _ler(session, linha.id).desperdicio_percentagem

    OrcamentoItemCusteioLinhaService(session).atualizar_material_local_linha(
        linha.id,
        {"preco_liquido": Decimal("12"), "desperdicio_percentagem": da_placa_inteira},
    )

    assert _ler(session, linha.id).desperdicio_percentagem_original == Decimal("10")


def test_material_vindo_do_valueset_ou_limpo_esquece_o_desperdicio_guardado(
    session,
) -> None:
    from types import SimpleNamespace

    service = OrcamentoItemCusteioLinhaService(session)
    vs = SimpleNamespace(
        codigo_opcao="A", nome_opcao="A", prioridade=1, ref_le="LE02",
        descricao_no_orcamento="MDF", unidade="m2", preco_liquido=Decimal("10"),
        desperdicio_percentagem=Decimal("15"), tipo_materia_prima=None,
        familia_materia_prima=None, coresp_orla_0_4=None, coresp_orla_1_0=None,
        comp_mp=None, larg_mp=None, esp_mp=None, materia_prima_id=None,
        ref_materia_prima=None, descricao_materia_prima=None,
    )
    campos = service._build_valueset_material_fields(vs)
    assert campos["desperdicio_percentagem_original"] is None

    _, item_id = _versao_com_item(session)
    linha = _linha_placa(
        session, item_id, desperdicio_percentagem=Decimal("150"),
        desperdicio_percentagem_original=Decimal("10"),
    )
    session.commit()
    service.limpar_material_linha(linha.id)
    assert _ler(session, linha.id).desperdicio_percentagem_original is None


# ----- 5. Editar uma célula só grava essa célula -----


def test_editar_a_largura_nao_regrava_o_comprimento(session) -> None:
    _, item_id = _versao_com_item(session)
    linha = _linha_placa(
        session, item_id, comp="2400", larg="600", esp="19",
        qt_mod=Decimal("1"), qt_und=Decimal("3"),
    )
    session.commit()

    resumo = OrcamentoItemCusteioLinhaService(session).atualizar_medidas_linha(
        linha.id, qt_mod=NAO_MEXER, qt_und=NAO_MEXER, comp=NAO_MEXER, larg="500",
        esp=NAO_MEXER, propagar_item=False,
    )

    assert (resumo.comp, resumo.larg, resumo.esp) == ("2400", "500", "19")
    assert (resumo.qt_mod, resumo.qt_und) == (Decimal("1"), Decimal("3"))
    assert resumo.area_m2 == Decimal("1.2")


def test_pagina_do_custeio_so_manda_o_campo_editado() -> None:
    import inspect

    from app.ui.pages.orcamento_item_custeio_page import OrcamentoItemCusteioPage

    for metodo in (
        OrcamentoItemCusteioPage._on_cell_changed,
        OrcamentoItemCusteioPage._colar_medidas_do_excel,
    ):
        fonte = inspect.getsource(metodo)
        assert "NAO_MEXER" in fonte
        for velho in ("linha.qt_mod", "linha.qt_und", "linha.comp", "linha.esp"):
            assert velho not in fonte


# ----- 15. «2.400» não é lido como 2,4 -----


def test_ponto_e_virgula_os_pontos_sao_de_milhares() -> None:
    assert parse_decimal_humano("2.484,55") == Decimal("2484.55")
    assert parse_decimal_humano("-1.000,50 €") == Decimal("-1000.50")
    assert normalizar_numero("2.484,55") == Decimal("2484.55")
    assert normalizar_numero("1.234.567,8") == Decimal("1234567.8")


@pytest.mark.parametrize("texto", ["2.400", "1.234", "-1.000", "12.500 €", " 2.400 "])
def test_milhar_ambiguo_e_reconhecido(texto) -> None:
    assert milhar_ambiguo(texto) is True


@pytest.mark.parametrize(
    "texto", ["12.5", "0.4", "0.400", "12,5", "2400", "2.484,55", "1.25", "", "H/2"]
)
def test_numeros_claros_nao_sao_ambiguos(texto) -> None:
    assert milhar_ambiguo(texto) is False


def test_numeros_com_ponto_decimal_continuam_a_funcionar() -> None:
    assert parse_decimal_humano("12.5") == Decimal("12.5")
    assert parse_decimal_humano("0.4") == Decimal("0.4")
    assert parse_decimal_humano("12,5") == Decimal("12.5")
    # Os diálogos mostram os preços com ponto (6.105): o parser não os recusa.
    assert parse_decimal_humano("6.105") == Decimal("6.105")
    assert normalizar_numero("6.105") == Decimal("6.105")


def test_mensagem_do_milhar_ambiguo_diz_o_que_escrever() -> None:
    assert "Escreva 2400 ou 2,4" in mensagem_milhar_ambiguo("2.400")
    assert "Escreva -1000 ou -1" in mensagem_milhar_ambiguo("-1.000")


def test_custeio_recusa_a_medida_ambigua_escrita_ou_colada() -> None:
    """A recusa está na página (o que o utilizador escreve), antes de gravar."""
    import inspect

    from app.ui.pages.orcamento_item_custeio_page import OrcamentoItemCusteioPage

    for metodo in (
        OrcamentoItemCusteioPage._on_cell_changed,
        OrcamentoItemCusteioPage._colar_medidas_do_excel,
    ):
        fonte = inspect.getsource(metodo)
        assert fonte.index("milhar_ambiguo(") < fonte.index("atualizar_medidas_linha(")
        assert "mensagem_milhar_ambiguo(" in fonte


def test_servico_aceita_medidas_com_tres_casas_do_configurador(session) -> None:
    """O configurador 3D manda «366.667» a sério: o serviço não o recusa."""
    _, item_id = _versao_com_item(session)
    linha = _linha_placa(session, item_id, comp="2000", larg="600", esp="19")
    session.commit()

    OrcamentoItemCusteioLinhaService(session).atualizar_medidas_linha(
        linha.id, qt_mod=NAO_MEXER, qt_und=NAO_MEXER, comp="366.667",
        larg=NAO_MEXER, esp=NAO_MEXER, propagar_item=False,
    )

    assert _ler(session, linha.id).comp_real == Decimal("366.667")


def test_colar_do_excel_tira_os_pontos_de_milhares() -> None:
    assert parse_bloco_medidas_excel("2.484,5\t1.234,25") == [("2484.5", "1234.25")]
    assert parse_bloco_medidas_excel("12,5\t600") == [("12.5", "600")]
    # O ambíguo segue como está: quem o recusa é o serviço, com a mensagem.
    assert parse_bloco_medidas_excel("2.400") == [("2.400",)]


def test_ajuste_da_lista_de_itens_recusa_o_milhar_ambiguo() -> None:
    import inspect

    from app.ui.pages.orcamento_items_page import OrcamentoItemsPage

    fonte = inspect.getsource(OrcamentoItemsPage._on_cell_changed)
    assert "milhar_ambiguo(texto)" in fonte
    assert fonte.index("milhar_ambiguo(texto)") < fonte.index("parse_decimal_humano")


# ----- 18. «Atualizar Custos»: um commit por item -----


def test_recalcular_item_completo_faz_um_so_commit(session, monkeypatch) -> None:
    _, item_id = _versao_com_item(session)
    _linha_placa(session, item_id)
    session.commit()
    commits = []
    commit_real = session.commit
    monkeypatch.setattr(session, "commit", lambda: (commits.append(1), commit_real()))

    OrcamentoItemCusteioLinhaService(session).recalcular_item_completo(item_id)

    assert len(commits) == 1


def test_falha_a_meio_do_item_nao_deixa_nada_gravado(session, monkeypatch) -> None:
    _, item_id = _versao_com_item(session)
    linha = _linha_placa(session, item_id)
    session.commit()
    service = OrcamentoItemCusteioLinhaService(session)

    def _rebenta(_item_id):
        raise RuntimeError("ligação caiu")

    monkeypatch.setattr(service, "recalcular_custo_total_do_item", _rebenta)

    with pytest.raises(RuntimeError):
        service.recalcular_item_completo(item_id)

    gravada = _ler(session, linha.id)
    assert gravada.comp_real is None and gravada.custo_mp is None
    assert service._commits_adiados is False
