"""«LED por baixo» da prateleira (3D 12.15g): passagem para o custeio e proteção do custeio manual.

SQLite temporário e referências FICTÍCIAS: não valida preços nem medidas de fabrico.
O desenho e a contagem das calhas são ensaiados no ecrã verdadeiro em ``ensaio_configurador_qt.py``.
"""
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import DefMateriaPrima, OrcamentoItem, OrcamentoItemCusteioLinha
from app.services.configurador_service import ConfiguradorService, ItemAlteradoNoCusteio
from test_configurador_service import _maquina
from test_configurador_traducao import _config
from test_orcamento_passos import _contar, base  # noqa: F401


def _desenho(led="S", varao="N", parcial=False):
    """O que o ecrã grava: a opção vive nos parâmetros da própria prateleira (``p.led``)."""
    prateleira = {"id": "p1", "tipo": "prateleira", "y": 1500, "p": {"varao": varao, "led": led}}
    if parcial:
        prateleira["parcial"] = True
    fixa = {"0": {"p": {"varao": "N", "led": led}}}
    return {"name": "RP_02", "root": {"id": "v1", "dir": "h", "sizes": [1000, None], "sx": fixa,
                                      "kids": [{"id": "v2", "items": [prateleira]}, {"id": "v3", "items": []}]}}


def _sistema_led(*comprimentos):
    """O plano que o ``planoLed`` do ecrã devolve: uma calha ao comprimento por prateleira e os acessórios por artigo."""
    calhas = [{"u": f"led{i}", "ref": "LED", "qt": 1, "comp": mm} for i, mm in enumerate(comprimentos)]
    return {"nome": "LED RP_02", "codigo": "LED-RP_02", "H": 2500, "L": 1000, "P": 600,
            "estrutura": calhas + [{"u": f"led{len(calhas)}", "ref": "FER1", "qt": 1}],
            "operacoes": [{"u": "cnc0", "maquina": "CNC", "descricao": "Rasgo LED", "minutos": 2, "qt": 1}]}


@pytest.fixture
def calha(base):  # noqa: F811
    _maquina(base, "CNC", "60")
    with Session(base.engine) as db:
        db.add(DefMateriaPrima(ref_le="LED", descricao="Calha", unidade="ML",
                               preco_tabela=10, preco_liquido=10, ativo=True))
        db.commit()
    return base


@pytest.mark.parametrize("varao,parcial,comprimentos", [
    ("N", False, (860, 880)),   # prateleira amovível + prateleira fixa
    ("S", False, (860, 880)),   # em conjunto com o varão
    ("N", True, (420, 880)),    # meia prateleira: a calha acompanha a meia largura
])
def test_led_por_baixo_sai_no_item_led_e_reabre(calha, varao, parcial, comprimentos):
    servico = ConfiguradorService(calha.engine)
    cfg = _config(calha.peca, desenho=_desenho(varao=varao, parcial=parcial), led_separado=_sistema_led(*comprimentos))
    criado = servico.criar(calha.versao, cfg)

    linhas = [l for l in criado.led.linhas if l["ref"] == "LED"]
    assert sorted(l["u"] for l in linhas) == ["led0", "led1"]  # origem identificável na conferência 3D ↔ custeio
    assert not any(l["ref"] == "LED" for l in criado.linhas)  # nunca em duplicado no móvel
    assert not criado.led.avisos

    gravado = servico.ler(criado.item_id)["desenho"]["root"]
    assert gravado["kids"][0]["items"][0]["p"] == {"varao": varao, "led": "S"}
    assert gravado["kids"][0]["items"][0].get("parcial", False) is parcial
    assert gravado["sx"]["0"]["p"]["led"] == "S"


def test_desenho_antigo_sem_o_campo_nao_ganha_led(calha):
    servico = ConfiguradorService(calha.engine)
    desenho = _desenho()
    del desenho["root"]["kids"][0]["items"][0]["p"]["led"]
    del desenho["root"]["sx"]["0"]["p"]["led"]
    criado = servico.criar(calha.versao, _config(calha.peca, desenho=desenho))
    assert criado.led is None and _contar(calha, OrcamentoItem) == 1
    assert "led" not in servico.ler(criado.item_id)["desenho"]["root"]["kids"][0]["items"][0]["p"]


def test_ligar_o_led_nao_toca_no_custeio_mexido_a_mao(calha):
    servico = ConfiguradorService(calha.engine)
    criado = servico.criar(calha.versao, _config(calha.peca, desenho=_desenho(led="N")))
    with Session(calha.engine) as db:
        linha = db.scalar(select(OrcamentoItemCusteioLinha).where(
            OrcamentoItemCusteioLinha.orcamento_item_id == criado.item_id))
        linha.observacoes = "Linha revista à mão"
        linha_id = linha.id
        db.commit()

    com_led = _config(calha.peca, desenho=_desenho(), led_separado=_sistema_led(860, 880))
    with pytest.raises(ItemAlteradoNoCusteio):
        servico.atualizar(calha.versao, criado.item_id, com_led, revisao=criado.revisao)

    with Session(calha.engine) as db:
        assert db.get(OrcamentoItemCusteioLinha, linha_id).observacoes == "Linha revista à mão"
        assert not db.scalars(select(OrcamentoItemCusteioLinha).where(OrcamentoItemCusteioLinha.ref_le == "LED")).all()
    assert _contar(calha, OrcamentoItem) == 1  # o item LED não chegou a ser criado
    assert servico.ler(criado.item_id)["desenho"]["root"]["kids"][0]["items"][0]["p"]["led"] == "N"
