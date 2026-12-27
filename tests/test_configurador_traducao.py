"""Testes do tradutor configuração → custeio do configurador 3D (fase B)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.domain.configurador_traducao import (
    CORPO,
    ConfiguracaoInvalida,
    artigo_de_configuracao,
)
from app.models import OrcamentoItem, OrcamentoItemCusteioLinha
from app.services.orcamento_item_custeio_linha_service import (
    OrcamentoItemCusteioLinhaService,
)
from app.services.orcamento_item_service import (
    CriarOrcamentoItemSimplesData,
    OrcamentoItemService,
)
from app.services.orcamento_item_valueset_linha_service import (
    OrcamentoItemValuesetLinhaService,
)
from app.services.orcamento_passos_service import OrcamentoPassosService
from test_orcamento_passos import _contar, base  # noqa: F401 - fixture partilhada


def test_porta_comprada_preco_local(base):
    from app.services.configurador_service import ConfiguradorService
    s = ConfiguradorService(base.engine)
    porta = {"u":"c1","ref":"PORTA_ARO","qt":1,
             "porta_comprada":{"descricao":"V07 preto vidro", "preco":141.54}}
    cfg = _config(base.peca, estrutura=[porta, dict(porta,u="c2")])
    r = s.simular(base.versao, cfg)
    linhas = [l for l in r.linhas if l["ref"] == "PORTA_ARO"]
    assert len(linhas) == 2 and sum(l["custo"] for l in linhas) == pytest.approx(283.08)
    assert all(l["mat"] == "V07 preto vidro" for l in linhas)
    cfg["desenho"] = {"name":"teste porta"}
    criado = s.criar(base.versao, cfg)
    reaberto = s.ler(criado.item_id)
    assert reaberto["estrutura"][1]["porta_comprada"]["preco"] == 141.54
    assert s.simular(base.versao, reaberto).preco_unitario == criado.preco_unitario
    porta["porta_comprada"]["preco"] = 0
    with pytest.raises(ValueError,match="preço"):
        s.criar(base.versao, cfg)


def _config(peca_id: int, **extra) -> dict:
    """Roupeiro 2500 × 1000 × 600 com duas colunas, divisória e 3 prateleiras à esquerda."""
    return {
        "codigo": "R1", "nome": "R1", "qt": 1, "H": 2500, "L": 1000, "P": 600,
        "interior": {"x": 19, "y": 119, "z": 22, "largura": 962, "altura": 2362, "profundidade": 578},
        "espessura_divisor": 19,
        "arvore": {"id": "g", "sentido": "V", "divisao": "1:1", "divisor": "DIVISORIA",
                   "filhos": [{"id": "a"}, {"id": "b"}]},
        "estrutura": [{"u": "e1", "peca_id": peca_id, "qt": 2, "comp": "HM", "larg": "PM"}],
        "divisores": {"g:0": {"peca_id": peca_id}},
        "pecas": [{"u": "p1", "zona": "a", "peca_id": peca_id, "qt": 3, "comp": "LM", "larg": "PM"}],
        **extra,
    }  # fmt: skip


# ---------- tradução (pura) ----------

def test_corpo_zona_com_pecas_e_divisor() -> None:
    artigo = artigo_de_configuracao(_config(5))

    assert (artigo["H"], artigo["L"], artigo["P"]) == (2500, 1000, 600)
    assert artigo["zonas"] == [
        {"u": CORPO, "nome": "Corpo", "comp": "H", "larg": "L", "esp": "P"},
        {"u": "z-a", "nome": "Zona 1", "comp": 2362, "larg": 471.5, "esp": 578},
    ]
    assert artigo["pecas"] == [
        {"u": "e1", "mod": CORPO, "peca_id": 5, "qt": 2, "comp": "HM", "larg": "PM"},
        {"u": "d-g-0", "mod": CORPO, "peca_id": 5, "comp": 2362, "larg": 578},
        {"u": "p1", "mod": "z-a", "peca_id": 5, "qt": 3, "comp": "LM", "larg": "PM"},
    ]


def test_zona_sem_pecas_nao_cria_divisao() -> None:
    artigo = artigo_de_configuracao(_config(5))

    assert "z-b" not in [zona["u"] for zona in artigo["zonas"]]


def test_sem_arvore_o_interior_e_uma_so_zona() -> None:
    config = {"H": 800, "L": 600, "P": 500, "pecas": [{"u": "p1", "zona": "interior", "ref": "FER1"}]}

    artigo = artigo_de_configuracao(config)

    assert artigo["zonas"][1] == {"u": "z-interior", "nome": "Zona 1", "comp": 800, "larg": 600, "esp": 500}
    assert artigo["pecas"] == [{"u": "p1", "mod": "z-interior", "ref": "FER1"}]


def test_materia_prima_solta_na_estrutura_vai_para_o_corpo() -> None:
    """Acessório de gaveta, união de referência livre ou ferragem solta: só referência e quantidade."""
    config = {"H": 800, "L": 600, "P": 500, "estrutura": [{"u": "c1", "ref": "FER0096", "qt": 2}]}

    artigo = artigo_de_configuracao(config)

    assert {"u": "c1", "mod": CORPO, "ref": "FER0096", "qt": 2} in artigo["pecas"]


def test_divisor_horizontal_leva_comprimento_e_profundidade() -> None:
    config = _config(5)
    config["arvore"] = {"id": "g", "sentido": "H", "divisao": "600mm:1", "divisor": "PRATELEIRA_FIXA",
                        "filhos": [{"id": "a"}, {"id": "b"}]}  # fmt: skip

    divisor = artigo_de_configuracao(config)["pecas"][1]

    assert (divisor["comp"], divisor["larg"]) == (962, 578)


def test_divisor_virtual_nao_precisa_de_peca() -> None:
    config = _config(5)
    config["arvore"]["divisor"] = "VIRTUAL"
    config["divisores"] = {}

    artigo = artigo_de_configuracao(config)

    assert [peca["u"] for peca in artigo["pecas"]] == ["e1", "p1"]
    assert artigo["zonas"][1]["larg"] == 481


def test_recuos_da_zona_vao_como_divisoes_virtuais() -> None:
    """3D 12.18c: a página manda os recuos de uma zona como divisões virtuais à volta dela (direita 50, cima 60, trás 30)."""
    config = _config(5)
    largura = {"id": "a_rx", "sentido": "V", "divisao": "1:50mm", "divisor": "VIRTUAL", "filhos": [{"id": "a"}, {"id": "a_rx1"}]}
    altura = {"id": "a_ry", "sentido": "H", "divisao": "1:60mm", "divisor": "VIRTUAL", "filhos": [largura, {"id": "a_ry1"}]}
    config["arvore"]["filhos"][0] = {"id": "a_rz", "sentido": "P", "divisao": "1:30mm", "divisor": "VIRTUAL", "filhos": [altura, {"id": "a_rz1"}]}  # fmt: skip

    artigo = artigo_de_configuracao(config)

    assert artigo["zonas"][1] == {"u": "z-a", "nome": "Zona 1", "comp": 2302, "larg": 421.5, "esp": 548}
    assert artigo["pecas"][1] == {"u": "d-g-0", "mod": CORPO, "peca_id": 5, "comp": 2362, "larg": 578}  # o divisor do grupo não muda


def test_recuos_para_fora_aumentam_a_zona() -> None:
    """3D 12.18d: recuo positivo = a zona cresce para fora («crescer» no nó); a zona vizinha e o divisor não mudam."""
    config = _config(5)
    config["pecas"].append({"u": "p2", "zona": "b", "peca_id": 5})
    config["arvore"]["filhos"][0] = {"id": "a", "crescer": {"x1": 50, "y1": 60, "z0": 30, "x0": -10, "z1": "abc"}}

    artigo = artigo_de_configuracao(config)

    # negativos e valores ilegíveis não contam (os recuos para dentro vão como divisões virtuais)
    assert artigo["zonas"][1] == {"u": "z-a", "nome": "Zona 1", "comp": 2422, "larg": 521.5, "esp": 608}
    assert artigo["zonas"][2] == {"u": "z-b", "nome": "Zona 2", "comp": 2362, "larg": 471.5, "esp": 578}
    assert artigo["pecas"][1] == {"u": "d-g-0", "mod": CORPO, "peca_id": 5, "comp": 2362, "larg": 578}

    # no mesmo eixo: recua 50 à esquerda (divisão virtual) e cresce 50 à direita = a mesma largura
    config["arvore"]["filhos"][0] = {
        "id": "a_rx", "sentido": "V", "divisao": "50mm:1", "divisor": "VIRTUAL",
        "filhos": [{"id": "a_rx0"}, {"id": "a", "crescer": {"x1": 50}}],
    }  # fmt: skip
    assert artigo_de_configuracao(config)["zonas"][1]["larg"] == 471.5


@pytest.mark.parametrize(
    ("mudanca", "mensagem"),
    [
        ({"H": None}, "H"),
        ({"L": 0}, "maior do que zero"),
        ({"divisores": {}}, "divisor"),
        ({"pecas": [{"u": "p9", "zona": "xpto", "peca_id": 5}]}, "zona que não existe"),
        ({"estrutura": [{"u": "e9"}]}, "não tem peça"),
        ({"arvore": {"id": "g", "sentido": "V", "divisao": "abc", "filhos": [{"id": "a"}, {"id": "b"}]}}, "não percebo"),
    ],
)
def test_configuracoes_invalidas(mudanca: dict, mensagem: str) -> None:
    with pytest.raises(ConfiguracaoInvalida, match=mensagem):
        artigo_de_configuracao(_config(5, **mudanca))


# ---------- custeio: configurado = feito à mão ----------

def _linhas(session: Session, item_id: int) -> list[tuple]:
    linhas = OrcamentoItemCusteioLinhaService(session).repository.list_active_by_orcamento_item(item_id)
    return [
        (l.tipo_linha, l.codigo, l.comp_real, l.larg_real, l.esp_real, l.quantidade, l.ref_le, l.custo_total)
        for l in linhas
    ]


def _feito_a_mao(base) -> int:  # noqa: F811
    """O mesmo roupeiro montado com os botões do custeio, sem configurador."""
    with Session(base.engine) as s:
        custeio = OrcamentoItemCusteioLinhaService(s)
        itens = OrcamentoItemService(s)
        item_id = itens.criar_item_simples(
            CriarOrcamentoItemSimplesData(
                orcamento_versao_id=base.versao, codigo="R1", item="R1", descricao=None,
                altura=Decimal("2500"), largura=Decimal("1000"), profundidade=Decimal("600"),
                quantidade=Decimal("1"), unidade="un", preco_unitario=Decimal("0"),
                tipo_item="ROUPEIRO_ABRIR", preco_manual=False,
            )  # fmt: skip
        ).id
        OrcamentoItemValuesetLinhaService(s).criar_a_partir_do_orcamento(item_id)

        def divisao(nome, comp, larg, esp) -> None:
            linha = custeio.inserir_divisao_independente(item_id)
            custeio.atualizar_medidas_linha(
                linha.id, qt_mod=linha.qt_mod, qt_und=linha.qt_und, comp=comp, larg=larg, esp=esp,
                descricao=nome, propagar_item=False,
            )  # fmt: skip

        def peca(qt, comp, larg) -> None:
            antes = {l.id for l in custeio.repository.list_active_by_orcamento_item(item_id)}
            custeio.adicionar_pecas_da_biblioteca(item_id, [base.peca])
            nova = next(l for l in custeio.repository.list_active_by_orcamento_item(item_id) if l.id not in antes)
            custeio.atualizar_medidas_linha(
                nova.id, qt_mod=nova.qt_mod, qt_und=Decimal(qt), comp=comp, larg=larg, esp=nova.esp,
                propagar_item=False,
            )  # fmt: skip

        divisao("Corpo", "H", "L", "P")
        peca("2", "HM", "PM")
        peca("1", "2362", "578")
        divisao("Zona 1", "2362", "471.5", "578")
        peca("3", "LM", "PM")
        custeio.recalcular_item_completo(item_id)
        itens.recalcular_preco_item(item_id)
        s.commit()
        return item_id


def test_artigo_configurado_da_as_mesmas_linhas_e_o_mesmo_preco_que_feito_a_mao(base) -> None:  # noqa: F811
    servico = OrcamentoPassosService(base.engine)
    configurado = servico.criar(base.versao, artigo_de_configuracao(_config(base.peca)))
    a_mao = _feito_a_mao(base)

    with Session(base.engine) as s:
        linhas_configurado = _linhas(s, configurado.item_id)
        assert linhas_configurado == _linhas(s, a_mao)
        assert s.get(OrcamentoItem, configurado.item_id).preco_unitario == s.get(OrcamentoItem, a_mao).preco_unitario
    assert configurado.preco_unitario > 0
    assert [(l[0], l[2], l[3], l[5]) for l in linhas_configurado] == [
        ("DIVISAO_INDEPENDENTE", Decimal("2500"), Decimal("1000"), Decimal("1")),
        ("PECA", Decimal("2500"), Decimal("600"), Decimal("2")),
        ("PECA", Decimal("2362"), Decimal("578"), Decimal("1")),
        ("DIVISAO_INDEPENDENTE", Decimal("2362"), Decimal("471.5"), Decimal("1")),
        ("PECA", Decimal("471.5"), Decimal("578"), Decimal("3")),
    ]


def test_simular_um_artigo_configurado_nao_grava_nada(base) -> None:  # noqa: F811
    montado = OrcamentoPassosService(base.engine).simular(base.versao, artigo_de_configuracao(_config(base.peca)))

    assert montado.preco_unitario > 0
    assert [linha["u"] for linha in montado.linhas] == ["corpo", "e1", "d-g-0", "z-a", "p1"]
    for modelo in (OrcamentoItem, OrcamentoItemCusteioLinha):
        assert _contar(base, modelo) == 0


def test_artigo_sem_zonas_continua_igual_ao_que_era(base) -> None:  # noqa: F811
    artigo = {"codigo": "R1", "nome": "R1", "qt": 1, "H": 2500, "L": 1000, "P": 600,
              "mods": [{"u": "m1", "modulo_id": base.modulo, "comp": "H", "larg": "L", "esp": "P"}]}  # fmt: skip

    montado = OrcamentoPassosService(base.engine).simular(base.versao, artigo)

    assert [linha["tipo"] for linha in montado.linhas] == ["DIVISAO_INDEPENDENTE", "PECA"]


# ---------- blocos dentro de blocos (zonas_extra) ----------

def test_zonas_extra_viram_divisoes_com_as_suas_pecas() -> None:
    config = _config(5)
    config["zonas_extra"] = [
        {"id": "bX", "nome": "Bloco de gavetas", "comp": 610, "larg": 837, "esp": 600},
        {"id": "vazia", "nome": "Sem peças", "comp": 100, "larg": 100, "esp": 100},
    ]
    config["pecas"].append({"u": "g1", "zona": "bX", "peca_id": 5, "qt": 3, "comp": 180, "larg": "LM"})

    artigo = artigo_de_configuracao(config)

    assert artigo["zonas"][-1] == {"u": "x-bX", "nome": "Bloco de gavetas", "comp": 610, "larg": 837, "esp": 600}
    assert "x-vazia" not in [zona["u"] for zona in artigo["zonas"]]
    assert artigo["pecas"][-1] == {"u": "g1", "mod": "x-bX", "peca_id": 5, "qt": 3, "comp": 180, "larg": "LM"}


def test_bloco_dentro_de_bloco_entra_no_custeio(base) -> None:  # noqa: F811
    servico = OrcamentoPassosService(base.engine)
    sem = servico.simular(base.versao, artigo_de_configuracao(_config(base.peca)))
    config = _config(base.peca)
    config["zonas_extra"] = [{"id": "bX", "nome": "Bloco de gavetas", "comp": 610, "larg": 837, "esp": 600}]
    config["pecas"].append({"u": "g1", "zona": "bX", "peca_id": base.peca, "qt": 2, "comp": "HM", "larg": "PM"})

    com = servico.simular(base.versao, artigo_de_configuracao(config))

    bloco = [linha for linha in com.linhas if linha["u"] in ("x-bX", "g1")]
    assert [(l["tipo"], l["c"], l["l"]) for l in bloco] == [("DIVISAO_INDEPENDENTE", 610, 837), ("PECA", 610, 600)]
    assert com.preco_unitario > sem.preco_unitario


# ---------- módulos da Biblioteca de Módulos do Martelo ----------

def test_modulo_do_martelo_entra_com_as_medidas_do_sitio(base) -> None:  # noqa: F811
    config = {"codigo": "R9", "nome": "R9", "H": 2500, "L": 2000, "P": 600,
              "modulos": [{"u": "1", "modulo_id": base.modulo, "nome": "Roupeiro", "comp": 2400, "larg": 900, "esp": 580}]}  # fmt: skip

    artigo = artigo_de_configuracao(config)
    montado = OrcamentoPassosService(base.engine).simular(base.versao, artigo)

    assert artigo["mods"] == [{"u": "m-1", "modulo_id": base.modulo, "comp": 2400, "larg": 900, "esp": 580, "nome": "Roupeiro"}]
    lateral = next(linha for linha in montado.linhas if linha["cod"] == "LATERAL")
    assert (lateral["c"], lateral["l"], lateral["qt"]) == (2400, 580, 2)   # HM × PM do sítio, 2 laterais do módulo
    assert montado.preco_unitario > 0


def test_modulo_leva_as_quantidades_pedidas() -> None:
    """Recorte de pilar: a operação de CNC do módulo conta as peças que o pilar toca."""
    config = {"codigo": "R9", "nome": "R9", "H": 2500, "L": 2000, "P": 600,
              "modulos": [{"u": "1", "modulo_id": 10, "comp": 2400, "larg": 250, "esp": 250, "qts": {"OPERACAO_MANUAL": 4}}]}  # fmt: skip

    assert artigo_de_configuracao(config)["mods"][0]["qts"] == {"OPERACAO_MANUAL": 4}


def test_operacao_manual_fica_na_divisao_da_sua_zona() -> None:
    """Mão de obra, montagem ou CNC: descrição, máquina (código), minutos por unidade e quantidade."""
    config = _config(
        5,
        zonas_extra=[{"id": "bX", "nome": "Bloco de gavetas", "comp": 610, "larg": 837, "esp": 600}],
        pecas=[
            {"u": "p1", "zona": "a", "peca_id": 5, "qt": 3},
            {"u": "p2", "zona": "bX", "peca_id": 5, "qt": 1},
        ],
        operacoes=[
            {"u": "o1", "zona": "bX", "descricao": "MONTAGEM GAVETEIRO", "maquina": "manual", "minutos": 60, "qt": 1},
            {"u": "o2", "zona": "a", "descricao": "MONTAGEM GAVETA", "maquina": "MANUAL", "minutos": 30, "qt": 3},
            {"u": "o3", "descricao": "CORTAR PERFIS", "maquina": "CNC_ABD", "minutos": "7,5"},
            {"u": "o4", "zona": "b", "descricao": "ZONA SEM PECAS", "maquina": "MANUAL", "minutos": 5},
        ],
    )

    ops = {op["u"]: op for op in artigo_de_configuracao(config)["ops"]}

    assert ops["o1"] == {"u": "o1", "mod": "x-bX", "descricao": "MONTAGEM GAVETEIRO", "maquina": "MANUAL", "minutos": 60.0, "qt": 1}
    assert (ops["o2"]["mod"], ops["o2"]["qt"]) == ("z-a", 3)
    assert (ops["o3"]["mod"], ops["o3"]["minutos"], ops["o3"]["qt"]) == (CORPO, 7.5, 1)
    assert ops["o4"]["mod"] == CORPO  # a zona não tem peças, por isso não tem divisão: vai para o corpo


@pytest.mark.parametrize(
    ("operacao", "mensagem"),
    [
        ({"u": "o1", "maquina": "MANUAL", "minutos": 10}, "não tem descrição"),
        ({"u": "o1", "descricao": "X", "maquina": "MANUAL", "minutos": 0}, "maior do que zero"),
        ({"u": "o1", "descricao": "X", "maquina": "MANUAL"}, "minutos"),
    ],
)
def test_operacao_manual_invalida(operacao: dict, mensagem: str) -> None:
    with pytest.raises(ConfiguracaoInvalida, match=mensagem):
        artigo_de_configuracao(_config(5, operacoes=[operacao]))


# ---------- roupeiro sutado (3D 12.17a): as medidas desenhadas mandam e soma-se o corte na CNC de 5 eixos ----------


def _config_sutado(peca_id: int) -> dict:
    """O roupeiro de `_config` com o contorno 2500 → 1000: lateral baixa, divisória recortada e 4,2 m de corte sutado."""
    return _config(
        peca_id,
        estrutura=[
            {"u": "e1", "peca_id": peca_id, "qt": 1, "comp": "HM", "larg": "PM"},  # lateral do lado alto: como sempre
            {"u": "e2", "peca_id": peca_id, "qt": 1, "comp": 1019, "larg": 578},  # lateral do lado baixo: a medida desenhada
        ],
        divisores={"g:0": {"peca_id": peca_id, "comp": 1612, "larg": 578}},
        operacoes=[{"u": "o1", "descricao": "CORTE SUTADO CNC 5 EIXOS · 4,20 m", "maquina": "CNC_5_EIXOS", "minutos": 12.6, "qt": 1}],
        desenho={"contorno": {"vista": "frente", "pts": [[0, 2500], [1000, 1000]]}},
    )  # fmt: skip


def test_sutado_a_medida_desenhada_do_divisor_manda() -> None:
    artigo = artigo_de_configuracao(_config_sutado(5))

    lateral_alta, lateral_baixa, divisoria = artigo["pecas"][:3]
    assert (lateral_alta["comp"], lateral_alta["larg"]) == ("HM", "PM")
    assert (lateral_baixa["comp"], lateral_baixa["larg"]) == (1019, 578)
    assert (divisoria["u"], divisoria["comp"], divisoria["larg"]) == ("d-g-0", 1612, 578)
    assert artigo["ops"] == [
        {"u": "o1", "mod": CORPO, "descricao": "CORTE SUTADO CNC 5 EIXOS · 4,20 m", "maquina": "CNC_5_EIXOS", "minutos": 12.6, "qt": 1}
    ]  # fmt: skip


def test_sem_contorno_o_divisor_continua_com_a_medida_da_zona() -> None:
    """Invariante: sem medidas desenhadas no divisor (artigo sem contorno) a tradução é a de sempre."""
    com, sem = _config_sutado(5), _config(5)
    com["divisores"] = {"g:0": {"peca_id": 5}}

    divisoria = artigo_de_configuracao(com)["pecas"][2]

    assert (divisoria["comp"], divisoria["larg"]) == (2362, 578)
    assert divisoria == artigo_de_configuracao(sem)["pecas"][1]


def test_sutado_no_custeio_medidas_e_minutos_de_corte(base) -> None:  # noqa: F811
    from app.models.def_maquina import DefMaquina

    with Session(base.engine) as s:
        s.add(DefMaquina(codigo="CNC_5_EIXOS", nome="CNC 5 Eixos", tipo="MANUAL", custo_hora=Decimal("60"), ativo=True))
        s.commit()
    servico = OrcamentoPassosService(base.engine)
    direito = servico.criar(base.versao, artigo_de_configuracao(_config(base.peca)))
    sutado = servico.criar(base.versao, artigo_de_configuracao(_config_sutado(base.peca)))

    with Session(base.engine) as s:
        linhas = _linhas(s, sutado.item_id)
        assert [(l[0], l[2], l[3], l[5]) for l in linhas if l[0] == "PECA"] == [
            ("PECA", Decimal("2500"), Decimal("600"), Decimal("1")),
            ("PECA", Decimal("1019"), Decimal("578"), Decimal("1")),
            ("PECA", Decimal("1612"), Decimal("578"), Decimal("1")),
            ("PECA", Decimal("471.5"), Decimal("578"), Decimal("3")),
        ]
        corte = [l for l in OrcamentoItemCusteioLinhaService(s).repository.list_active_by_orcamento_item(sutado.item_id)
                 if l.tipo_linha == "OPERACAO_MANUAL"]  # fmt: skip
        assert len(corte) == 1 and "CORTE SUTADO" in (corte[0].descricao or "")
        assert corte[0].minutos_unitarios == Decimal("12.6")
        assert corte[0].custo_total == Decimal("12.6")  # 12,6 min a 60 €/h da máquina de teste
        # o artigo direito não leva a operação nem as medidas recortadas
        assert not [l for l in _linhas(s, direito.item_id) if l[0] == "OPERACAO_MANUAL"]
    assert not [a for a in sutado.avisos if "CORTE SUTADO" in a]
