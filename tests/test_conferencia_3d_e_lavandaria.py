"""Conferência 3D ↔ custeio (exclusões manuais, desenhos antigos) e lavandaria no motor.

SQLite temporário e referências FICTÍCIAS: não valida preços nem medidas de fabrico.
"""
import json
from decimal import Decimal

import pytest
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import DefMateriaPrima, OrcamentoItemConfiguracao, OrcamentoItemCusteioLinha
from app.services.configurador_service import ConfiguradorService
from app.services.orcamento_passos_service import OrcamentoPassosService
from test_configurador_traducao import _config
from test_orcamento_passos import base  # noqa: F401


def _desenho(base, item_id):  # noqa: F811
    with Session(base.engine) as s:
        return json.loads(s.scalar(select(OrcamentoItemConfiguracao.config_json).where(
            OrcamentoItemConfiguracao.orcamento_item_id == item_id)))


def test_linha_retirada_a_mao_fica_identificada_na_conferencia(base):  # noqa: F811
    item = ConfiguradorService(base.engine).criar(base.versao, _config(base.peca, desenho={"name": "R1"})).item_id
    consulta = OrcamentoPassosService(base.engine)
    antes = consulta.ler_item(base.versao, item, comparar_3d=True)
    assert antes["excluidas_3d"] == [] and not antes["sem_origens_3d"]
    origens = _desenho(base, item)["_origens"]
    # alguém apaga no custeio a linha das 3 prateleiras (p1)
    linha_id, chave = next((int(i), k) for i, k in origens.items() if k.startswith("p1:"))
    with Session(base.engine) as s:
        s.execute(delete(OrcamentoItemCusteioLinha).where(OrcamentoItemCusteioLinha.id == linha_id))
        s.commit()

    depois = consulta.ler_item(base.versao, item, comparar_3d=True)

    assert depois["excluidas_3d"] == [chave]
    assert chave not in {l.get("origem_3d") for l in depois["linhas"]}
    # a leitura normal não muda de formato, e ler não repõe a linha
    assert "excluidas_3d" not in consulta.ler_item(base.versao, item)
    with Session(base.engine) as s:
        assert s.get(OrcamentoItemCusteioLinha, linha_id) is None


def test_desenho_antigo_sem_origens_so_serve_para_conferir(base):  # noqa: F811
    servico = ConfiguradorService(base.engine)
    criado = servico.criar(base.versao, _config(base.peca, desenho={"name": "R1"}))
    with Session(base.engine) as s:
        registo = s.scalar(select(OrcamentoItemConfiguracao).where(
            OrcamentoItemConfiguracao.orcamento_item_id == criado.item_id))
        antigo = json.loads(registo.config_json)
        antigo.pop("_origens")
        registo.config_json = json.dumps(antigo)
        s.commit()

    lido = OrcamentoPassosService(base.engine).ler_item(base.versao, criado.item_id, comparar_3d=True)

    assert lido["sem_origens_3d"]
    assert not any("origem_3d" in l for l in lido["linhas"]) and "excluidas_3d" not in lido
    # sem origens não há aplicação automática de preços nem de componentes
    config = {**_config(base.peca, desenho={"name": "R1"}), "item_base": criado.item_id}
    for componentes in (False, True):
        with pytest.raises(ValueError, match="sem ligação segura"):
            servico.precos_linhas(base.versao, criado.item_id, config, antigo.get("_revisao") or criado.revisao,
                                  componentes=componentes)


def test_lavandaria_com_referencias_ficticias_chega_ao_motor(base):  # noqa: F811
    """Duas barras ao metro pelo vão, quatro suportes, um tanque e um resguardo.

    A unidade de compra verdadeira da barra (metro, barra inteira ou conjunto) está por
    confirmar com o Paulo: aqui só se prova que o percurso chega ao custeio sem duplicar.
    """
    with Session(base.engine) as s:
        for ref, nome, preco, un in (("BAR", "BARRA FICTICIA", "5", "ML"), ("SUP", "SUPORTE FICTICIO", "2", "UND"),
                                     ("SAN", "TANQUE FICTICIO", "80", "UND"), ("RES6", "RESGUARDO MOD 600", "30", "UND"),
                                     ("RES8", "RESGUARDO MOD 800", "40", "UND")):
            s.add(DefMateriaPrima(ref_le=ref, descricao=nome, preco_tabela=Decimal(preco),
                                  preco_liquido=Decimal(preco), unidade=un))
        s.commit()
    servico = ConfiguradorService(base.engine)

    def lavandaria(largura, resguardo):
        vao = largura - 38
        return _config(base.peca, L=largura, estrutura=[
            {"u": "c1", "peca_id": base.peca, "qt": 2, "comp": "HM", "larg": "PM"},
            {"u": "c2", "ref": "BAR", "qt": 2, "comp": vao}, {"u": "c3", "ref": "SUP", "qt": 4},
            {"u": "c4", "ref": "SAN", "qt": 1}, {"u": "c5", "ref": resguardo, "qt": 1}])

    def ferragens(resultado):
        return {l["ref"]: l for l in resultado.linhas if l["tipo"] == "FERRAGEM"}

    r600 = servico.simular(base.versao, lavandaria(600, "RES6"))
    f = ferragens(r600)
    assert [l["ref"] for l in r600.linhas if l["tipo"] == "FERRAGEM"] == ["BAR", "SUP", "SAN", "RES6"]
    assert (f["BAR"]["total_unidades"], f["BAR"]["c"], f["BAR"]["custo"]) == (2, 562, pytest.approx(2 * 0.562 * 5))
    assert (f["SUP"]["total_unidades"], f["SUP"]["custo"]) == (4, 8)
    assert (f["SAN"]["total_unidades"], f["RES6"]["total_unidades"]) == (1, 1)

    # largura mudada: as barras acompanham o vão, o resguardo é o novo e nada fica a dobrar
    criado = servico.criar(base.versao, {**lavandaria(600, "RES6"), "desenho": {"name": "Lavandaria"}})
    mudado = servico.atualizar(base.versao, criado.item_id, {**lavandaria(800, "RES8"), "desenho": {"name": "Lavandaria"}},
                               revisao=criado.revisao)
    f = ferragens(mudado)
    assert sorted(f) == ["BAR", "RES8", "SAN", "SUP"] and len([l for l in mudado.linhas if l["tipo"] == "FERRAGEM"]) == 4
    assert (f["BAR"]["c"], f["BAR"]["custo"]) == (762, pytest.approx(2 * 0.762 * 5))
    assert f["SUP"]["total_unidades"] == 4


def test_calha_led_passa_do_movel_para_o_item_led_sem_duplicar(base):  # noqa: F811
    """O artigo tinha a calha no custeio do móvel; ao regravar com o LED em item separado, a calha fica só no item LED."""
    servico = ConfiguradorService(base.engine)
    calha = {"u": "c9", "ref": "FER1", "qt": 2}
    cfg = _config(base.peca, desenho={"name": "RP"})
    cfg["estrutura"] = cfg["estrutura"] + [calha]
    antigo = servico.criar(base.versao, cfg)
    assert any(l["ref"] == "FER1" for l in antigo.linhas) and antigo.led is None

    novo_cfg = _config(base.peca, desenho={"name": "RP"}, led_separado={
        "nome": "LED RP", "codigo": "LED-RP", "H": 2500, "L": 1000, "P": 600, "estrutura": [calha]})
    novo = servico.atualizar(base.versao, antigo.item_id, novo_cfg, revisao=antigo.revisao)

    assert not any(l["ref"] == "FER1" for l in novo.linhas)
    assert [l["qt"] for l in novo.led.linhas if l["ref"] == "FER1"] == [2]
    with Session(base.engine) as s:
        refs = s.scalars(select(OrcamentoItemCusteioLinha.orcamento_item_id).where(
            OrcamentoItemCusteioLinha.ref_le == "FER1")).all()
    assert refs == [novo.led.item_id]


def test_vidro_ao_m2_entra_solto_com_medidas_e_placa_continua_recusada(base):  # noqa: F811
    """Caso RP_05 do 261244_01: o vidro do tampo vende-se ao m2 mas nao e placa de corte."""
    with Session(base.engine) as s:
        s.add(DefMateriaPrima(ref_le="VID", descricao="VIDRO FICTICIO", tipo_original_excel="VIDRO", unidade="M2",
                              preco_tabela=Decimal("50"), preco_liquido=Decimal("50"),
                              desperdicio_percentagem=Decimal("0")))
        s.add(DefMateriaPrima(ref_le="PLCX", descricao="PLACA FICTICIA", tipo_original_excel="PLACAS", unidade="M2",
                              preco_tabela=Decimal("10"), preco_liquido=Decimal("10")))
        s.commit()
    servico = ConfiguradorService(base.engine)
    cfg = _config(base.peca)
    cfg["estrutura"] = cfg["estrutura"] + [{"u": "c8", "ref": "VID", "qt": 1, "comp": 620, "larg": 450},
                                           {"u": "c9", "ref": "VID", "qt": 1, "comp": 620, "larg": 450}]
    vidros = [l for l in servico.simular(base.versao, cfg).linhas if l["ref"] == "VID"]
    assert len(vidros) == 2
    assert all(l["un"] == "M2" and l["custo"] == pytest.approx(0.62 * 0.45 * 50, abs=0.01) for l in vidros)

    cfg_placa = _config(base.peca)
    cfg_placa["estrutura"] = cfg_placa["estrutura"] + [{"u": "c8", "ref": "PLCX", "qt": 1}]
    with pytest.raises(ValueError, match="placa"):
        servico.simular(base.versao, cfg_placa)

@pytest.mark.parametrize("mapa", [None, {}, {"1": "a", "2": "a"}, {"inválido": "a"}, {"1": None}])
def test_origens_inseguras_apenas_conferencia(base, monkeypatch, tmp_path, mapa):
    from app.services.configurador_service import ItemAlteradoNoCusteio
    from test_configurador_service import _pedidos

    p = _pedidos(base, monkeypatch, tmp_path)
    cfg = _config(base.peca, desenho={"name": "Teste"})
    item = p.configurador.criar(base.versao, cfg)
    with Session(base.engine) as db:
        reg = db.scalar(select(OrcamentoItemConfiguracao).filter_by(orcamento_item_id=item.item_id))
        dados = json.loads(reg.config_json)
        dados["_origens"] = mapa
        reg.config_json = json.dumps(dados)
        db.commit()
    inicio = p.responder("cfg_inicio", {})["itens"][0]
    assert inicio["sem_origens_3d"] and "só para conferência" in inicio["protegido"]
    consulta = p.servico.ler_item(base.versao, item.item_id, comparar_3d=True)
    assert consulta["sem_origens_3d"] and "excluidas_3d" not in consulta
    proposta = dict(cfg, item_base=item.item_id)
    args = base.versao, item.item_id, proposta, item.revisao
    with pytest.raises(ValueError, match="sem ligação segura"):
        p.configurador.precos_linhas(*args)
    with pytest.raises(ValueError, match="sem ligação segura"):
        p.configurador.seletiva(*args)
    with pytest.raises(ItemAlteradoNoCusteio):
        p.configurador.atualizar(base.versao, item.item_id, proposta, revisao=item.revisao)
    assert consulta == p.servico.ler_item(base.versao, item.item_id, comparar_3d=True)
    assert _desenho(base, item.item_id) == dados
    # «Refazer custeio pelo desenho»: o pedido expresso passa por cima da protecao e o item deixa de estar protegido
    novo = p.configurador.atualizar(base.versao, item.item_id, proposta, revisao=item.revisao, substituir=True)
    assert novo.item_id == item.item_id and novo.revisao != item.revisao
    assert not p.responder("cfg_inicio", {})["itens"][0].get("protegido")


def test_leitura_distingue_preco_em_falta_zero_e_custo_por_calcular(base):
    from app.models import OrcamentoItem
    s = ConfiguradorService(base.engine)
    item = s.criar(base.versao, _config(base.peca, desenho={"name": "Teste"}))
    with Session(base.engine) as db:
        pecas = db.scalars(select(OrcamentoItemCusteioLinha).filter_by(
            orcamento_item_id=item.item_id, tipo_linha="PECA")).all()
        db.get(OrcamentoItem, item.item_id).preco_unitario = None
        pecas[0].preco_liquido = None
        pecas[0].custo_total = None
        pecas[1].preco_liquido = Decimal(0)
        pecas[1].custo_total = Decimal(0)
        pecas[1].override_manual = True
        db.commit()
    consulta = s.passos.ler_item(base.versao, item.item_id, comparar_3d=True)
    assert consulta["item"]["preco"] is None
    assert s.passos.ler_item(base.versao, item.item_id)["item"]["preco"] == 0
    assert any(l["preco"] is None and l["custo"] is None for l in consulta["linhas"])
    assert any(l["preco"] == l["custo"] == 0 and "bloqueio manual" in l["mao"] for l in consulta["linhas"])
