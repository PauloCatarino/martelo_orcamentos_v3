"""Testes do serviço do configurador 3D: guardar o desenho de um item (fase C)."""

from __future__ import annotations

import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models import OrcamentoItem, OrcamentoItemConfiguracao
from app.services.configurador_service import VERSAO_FORMATO, ConfiguradorService
from test_configurador_traducao import _config
from test_orcamento_passos import _contar, base  # noqa: F401 - fixture partilhada


def test_criar_grava_o_item_e_o_desenho(base) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)
    config = _config(base.peca)

    montado = servico.criar(base.versao, config)

    assert montado.preco_unitario > 0
    assert servico.ler(montado.item_id) == config
    from app.services.orcamento_passos_service import OrcamentoPassosService
    consulta = OrcamentoPassosService(base.engine)
    antes = consulta.ler_item(base.versao, montado.item_id)
    detalhe = consulta.ler_item(base.versao, montado.item_id, comparar_3d=True)
    assert any(l.get("origem_3d") for l in detalhe["linhas"])
    assert consulta.ler_item(base.versao, montado.item_id) == antes
    with Session(base.engine) as s:
        linha = s.query(OrcamentoItemConfiguracao).one()
        assert (linha.orcamento_item_id, linha.versao_formato) == (montado.item_id, VERSAO_FORMATO)


def test_simular_nao_grava_item_nem_desenho(base) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)

    simulado = servico.simular(base.versao, _config(base.peca))

    assert simulado.preco_unitario > 0
    assert _contar(base, OrcamentoItem) == 0
    assert _contar(base, OrcamentoItemConfiguracao) == 0


def test_guardar_outra_vez_substitui_o_desenho(base) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)
    item_id = servico.criar(base.versao, _config(base.peca)).item_id
    novo = _config(base.peca, nome="R1 alterado")

    assert servico.guardar(item_id, novo) is True

    assert servico.ler(item_id)["nome"] == "R1 alterado"
    assert _contar(base, OrcamentoItemConfiguracao) == 1


def test_item_sem_desenho(base) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)

    assert servico.ler(999) is None
    assert servico.itens_com_desenho([999]) == set()
    assert servico.itens_com_desenho([]) == set()


def test_itens_com_desenho(base) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)
    item_id = servico.criar(base.versao, _config(base.peca)).item_id

    assert servico.itens_com_desenho([item_id, 999]) == {item_id}


def test_base_sem_a_tabela_nova_nao_da_erro(base) -> None:  # noqa: F811
    """Antes de a migração ser aplicada, o Martelo trabalha como sempre."""
    with base.engine.begin() as ligacao:
        ligacao.execute(text("DROP TABLE orcamento_item_configuracoes"))
    servico = ConfiguradorService(base.engine)

    montado = servico.criar(base.versao, _config(base.peca))

    assert montado.preco_unitario > 0
    assert _contar(base, OrcamentoItem) == 1
    assert servico.ler(montado.item_id) is None
    assert servico.guardar(montado.item_id, {"H": 1}) is False
    assert servico.itens_com_desenho([montado.item_id]) == set()


def test_desenho_de_uma_versao_mais_recente_nao_abre(base) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)
    item_id = servico.criar(base.versao, _config(base.peca)).item_id
    with Session(base.engine) as s:
        s.query(OrcamentoItemConfiguracao).update({"versao_formato": VERSAO_FORMATO + 1})
        s.commit()

    with pytest.raises(ValueError, match="mais recente"):
        servico.ler(item_id)


# ---------- pedidos da página 3D (janela «Configurar 3D») ----------

def _pedidos(base, monkeypatch, tmp_path):  # noqa: F811
    from sqlalchemy.orm import sessionmaker

    from app.ui.dialogs import orcamento_passos_dialog as janela

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(janela, "SessionLocal", sessionmaker(bind=base.engine, future=True))
    return janela.PedidosPassos(base.engine, base.versao, 7)


def test_pagina_3d_arranca_com_os_codigos_da_biblioteca(base, monkeypatch, tmp_path) -> None:  # noqa: F811
    pedidos = _pedidos(base, monkeypatch, tmp_path)

    inicio = pedidos.responder("cfg_inicio", {})

    assert inicio["codigo"] == "269999_01"
    assert inicio["cliente"] == "Cliente de teste"
    assert inicio["pecas"] == {"LATERAL": base.peca}
    assert inicio["rascunho"] is None


def test_pagina_3d_simula_cria_e_guarda_o_rascunho(base, monkeypatch, tmp_path) -> None:  # noqa: F811
    from app.ui.dialogs.orcamento_passos_dialog import _ACOES_QUE_GRAVAM, PAGINA_3D

    pedidos = _pedidos(base, monkeypatch, tmp_path)
    config = _config(base.peca)

    simulado = pedidos.responder("cfg_simular", {"config": config})
    assert simulado["preco"] > 0
    assert _contar(base, OrcamentoItem) == 0

    criado = pedidos.responder("cfg_criar", {"config": config})
    assert criado["preco"] == simulado["preco"]
    assert criado["desenho_guardado"] is True
    assert _contar(base, OrcamentoItem) == 1
    assert "cfg_criar" in _ACOES_QUE_GRAVAM

    assert pedidos.responder("cfg_guardar", {"projeto": {"modules": [], "title": "x"}}) is True
    assert pedidos.responder("cfg_inicio", {})["rascunho"]["projeto"]["title"] == "x"
    assert pedidos.rascunho_3d != pedidos.rascunho
    assert PAGINA_3D.exists()


def test_materias_primas_para_a_pagina_3d(base) -> None:  # noqa: F811
    from app.services.orcamento_passos_dados_service import materias_para_configurador

    with Session(base.engine) as s:
        materias = materias_para_configurador(s)

    assert set(materias) == {"PLC1", "PLC2", "FER1"}
    assert materias["PLC1"]["preco"] == 6.0
    assert (materias["PLC1"]["un"], materias["PLC1"]["esp"]) == ("M2", 19.0)


def test_os_ficheiros_da_pagina_3d_nao_levam_precos() -> None:
    """O repositório é público: preços e tarifas só chegam à página vindos da base."""
    from app.ui.dialogs.orcamento_passos_dialog import PAGINA_3D

    pasta = PAGINA_3D.parent
    assert "window.MATERIAS_PRIMAS || {}" in (pasta / "materias_primas.js").read_text(encoding="utf-8")
    assert '"preco"' not in (pasta / "materias_primas.js").read_text(encoding="utf-8")
    assert "materials: {}" in (pasta / "catalogo.js").read_text(encoding="utf-8")


def test_pagina_3d_recebe_os_itens_do_orcamento_e_o_pedido(base, monkeypatch, tmp_path) -> None:  # noqa: F811
    from app.services import orcamento_passos_dados_service as dados

    pedidos = _pedidos(base, monkeypatch, tmp_path)
    criado = pedidos.responder("cfg_criar", {"config": {**_config(base.peca), "desenho": {"name": "R1", "w": 1000}}})
    dados.guardar_rascunho(
        pedidos.rascunho,
        {"a": [
            {"u": "a1", "n": "R7", "H": 2500, "L": 1200, "P": 600, "qt": 2},
            {"u": "a2", "n": "R8", "H": 2500, "L": None, "P": 600},      # sem largura: ainda não entra
            {"u": "a3", "n": "R1", "H": 2500, "L": 1000, "P": 600, "item": criado["item_id"]},  # já está no Martelo
            {"u": "a4", "man": True, "n": "Porta de passagem", "pm": 150},  # preço à mão: não é um roupeiro
        ]},
    )

    inicio = pedidos.responder("cfg_inicio", {})

    assert [(i["id"], i["nome"], i["H"], i["L"], i["P"]) for i in inicio["itens"]] == [(criado["item_id"], "R1", 2500.0, 1000.0, 600.0)]
    assert inicio["itens"][0]["desenho"] == {"name": "R1", "w": 1000}
    assert inicio["itens"][0]["preco"] == criado["preco"]
    assert inicio["pedido"] == [{"u": "a1", "n": "R7", "qt": 2, "H": 2500.0, "L": 1200.0, "P": 600.0}]


def test_pedido_do_rascunho_vazio() -> None:
    from app.services.orcamento_passos_dados_service import pedido_do_rascunho

    assert pedido_do_rascunho(None) == []
    assert pedido_do_rascunho({}) == []


# ---------- alterar um item já criado ----------

def _linhas_do_item(base, item_id):  # noqa: F811
    from app.models import OrcamentoItemCusteioLinha

    with Session(base.engine) as s:
        return [
            (l.tipo_linha, l.comp_real, l.larg_real, l.quantidade)
            for l in s.query(OrcamentoItemCusteioLinha)
            .filter_by(orcamento_item_id=item_id, ativo=True)
            .order_by(OrcamentoItemCusteioLinha.id)
        ]


def test_atualizar_refaz_as_linhas_do_mesmo_item(base) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)
    criado = servico.criar(base.versao, _config(base.peca))
    maior = _config(base.peca, L=1400, interior={"x": 19, "y": 119, "z": 22, "largura": 1362, "altura": 2362, "profundidade": 578})

    atualizado = servico.atualizar(base.versao, criado.item_id, maior)

    assert atualizado.item_id == criado.item_id
    assert atualizado.preco_unitario > criado.preco_unitario
    assert _contar(base, OrcamentoItem) == 1
    assert servico.ler(criado.item_id)["L"] == 1400
    with Session(base.engine) as s:
        assert s.get(OrcamentoItem, criado.item_id).largura == 1400
    # as linhas são as do desenho novo, sem sobras das antigas
    assert len(_linhas_do_item(base, criado.item_id)) == 5


def test_atualizar_avisa_se_o_item_foi_mexido_no_custeio(base) -> None:  # noqa: F811
    from decimal import Decimal

    from app.services.configurador_service import ItemAlteradoNoCusteio
    from app.services.orcamento_item_custeio_linha_service import OrcamentoItemCusteioLinhaService

    servico = ConfiguradorService(base.engine)
    criado = servico.criar(base.versao, _config(base.peca))
    with Session(base.engine) as s:
        custeio = OrcamentoItemCusteioLinhaService(s)
        linha = next(l for l in custeio.repository.list_active_by_orcamento_item(criado.item_id) if l.tipo_linha == "PECA")
        custeio.atualizar_medidas_linha(linha.id, qt_mod=linha.qt_mod, qt_und=Decimal("9"), comp=linha.comp, larg=linha.larg, esp=linha.esp, propagar_item=False)

    with pytest.raises(ItemAlteradoNoCusteio, match="alterado no custeio"):
        servico.atualizar(base.versao, criado.item_id, _config(base.peca))
    assert (Decimal("9") in [l[3] for l in _linhas_do_item(base, criado.item_id)])  # nada foi substituído

    with pytest.raises(ItemAlteradoNoCusteio):
        servico.atualizar(base.versao, criado.item_id, _config(base.peca), forcar=True)
    assert Decimal("9") in [l[3] for l in _linhas_do_item(base, criado.item_id)]


def test_pagina_3d_atualiza_e_devolve_o_aviso(base, monkeypatch, tmp_path) -> None:  # noqa: F811
    pedidos = _pedidos(base, monkeypatch, tmp_path)
    criado = pedidos.responder("cfg_criar", {"config": _config(base.peca)})

    igual = pedidos.responder("cfg_atualizar", {"item_id": criado["item_id"], "config": _config(base.peca)})
    assert igual["item_id"] == criado["item_id"] and igual["preco"] == criado["preco"]

    inicio = pedidos.responder("cfg_inicio", {})
    assert inicio["vs"] == {"MATERIAL_LATERAIS": "PLC1"}
    assert inicio["biblioteca"] is None
    pedidos.responder("cfg_guardar", {"biblioteca": [{"id": "L1", "n": "Meu módulo"}]})
    assert pedidos.responder("cfg_inicio", {})["biblioteca"] == [{"id": "L1", "n": "Meu módulo"}]


# ---------- material ou ferragem escolhidos só para uma peça ----------

def test_troca_de_material_numa_so_peca(base) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)
    config = _config(base.peca)
    config["estrutura"][0]["trocas"] = {"*MATERIAL": "PLC2"}

    normal = servico.simular(base.versao, _config(base.peca))
    trocado = servico.simular(base.versao, config)

    por_u = {linha["u"]: linha["ref"] for linha in trocado.linhas if linha["tipo"] == "PECA"}
    assert por_u["e1"] == "PLC2"          # só a peça escolhida muda
    assert por_u["p1"] == "PLC1" and por_u["d-g-0"] == "PLC1"
    assert trocado.preco_unitario > normal.preco_unitario  # o PLC2 é mais caro


def test_troca_com_referencia_que_nao_existe_avisa(base) -> None:  # noqa: F811
    config = _config(base.peca)
    config["estrutura"][0]["trocas"] = {"*MATERIAL": "NAO_EXISTE"}

    montado = ConfiguradorService(base.engine).simular(base.versao, config)

    assert any("LATERAL" in aviso for aviso in montado.avisos)


# ---------- vários pedidos de preço ao mesmo tempo ----------

def test_bloqueio_na_base_repete_em_vez_de_dar_erro(base, monkeypatch) -> None:  # noqa: F811
    """Um deadlock do MySQL (1213, e o 1305 que vem atrás) não chega ao utilizador: tenta-se outra vez."""
    from sqlalchemy.exc import OperationalError

    from app.services import orcamento_passos_service as passos

    servico = passos.OrcamentoPassosService(base.engine)
    verdadeira = servico._uma_tentativa
    falhas = [1213, 1305]

    def com_falhas(*args, **kwargs):
        if falhas:
            raise OperationalError("INSERT", {}, Exception(falhas.pop(0), "Deadlock found"))
        return verdadeira(*args, **kwargs)

    monkeypatch.setattr(servico, "_uma_tentativa", com_falhas)
    monkeypatch.setattr(passos.time, "sleep", lambda _s: None)
    from app.domain.configurador_traducao import artigo_de_configuracao

    montado = servico.simular(base.versao, artigo_de_configuracao(_config(base.peca)))

    assert montado.preco_unitario > 0 and falhas == []


def test_bloqueio_que_nao_passa_acaba_por_dar_erro(base, monkeypatch) -> None:  # noqa: F811
    from sqlalchemy.exc import OperationalError

    from app.services import orcamento_passos_service as passos

    servico = passos.OrcamentoPassosService(base.engine)
    monkeypatch.setattr(servico, "_uma_tentativa", lambda *a, **k: (_ for _ in ()).throw(OperationalError("INSERT", {}, Exception(1213, "Deadlock"))))
    monkeypatch.setattr(passos.time, "sleep", lambda _s: None)

    with pytest.raises(OperationalError):
        servico.simular(base.versao, {"H": 1, "L": 1, "P": 1})


def test_pedidos_em_simultaneo_nao_se_atropelam(base) -> None:  # noqa: F811
    import threading

    servico = ConfiguradorService(base.engine)
    precos, erros = [], []

    def pedir() -> None:
        try:
            precos.append(servico.simular(base.versao, _config(base.peca)).preco_unitario)
        except Exception as erro:  # noqa: BLE001
            erros.append(erro)

    fios = [threading.Thread(target=pedir) for _ in range(4)]
    [f.start() for f in fios]
    [f.join() for f in fios]

    assert erros == [] and len(set(precos)) == 1 and len(precos) == 4
    assert _contar(base, OrcamentoItem) == 0


def test_material_trocado_numa_gaveta_nao_muda_a_caixa(base) -> None:  # noqa: F811
    """O material escolhido numa gaveta é o da frente: lados, traseira e fundo continuam no ValueSet."""
    from types import SimpleNamespace as Linha

    from app.services.orcamento_passos_service import _Montagem

    linhas = [
        Linha(id=1, tipo_linha="PECA_COMPOSTA", chave_valueset=None, codigo="GAVETA_CAIXA_MADEIRA"),
        Linha(id=2, tipo_linha="PECA", chave_valueset="MATERIAL_LADOS_GAVETA", codigo="LADO_GAVETA"),
        Linha(id=3, tipo_linha="PECA", chave_valueset="MATERIAL_TRASEIRA_GAVETA", codigo="TRASEIRA_GAVETA"),
        Linha(id=4, tipo_linha="PECA", chave_valueset="MATERIAL_FUNDO_GAVETA", codigo="FUNDO_GAVETA"),
        Linha(id=5, tipo_linha="PECA", chave_valueset="MATERIAL_FRENTES_GAVETA", codigo="FRENTE_GAVETA"),
        Linha(id=6, tipo_linha="FERRAGEM", chave_valueset="FERRAGEM_CORREDICA", codigo="CORREDICA"),
    ]
    with Session(base.engine) as s:
        montagem = _Montagem(s, base.versao)
        mudadas = []
        montagem.custeio.repository.get_by_id = lambda linha_id: linha_id
        montagem._material_da_linha = lambda _item, linha_id, escolha: mudadas.append((linha_id, escolha["ref"]))

        montagem._trocas(1, linhas, {"*MATERIAL": "PLC2", "FERRAGEM_CORREDICA": "FER9"})

    assert mudadas == [(5, "PLC2"), (6, "FER9")]


def _maquina(base, codigo="MANUAL", custo_hora="20"):  # noqa: F811
    from decimal import Decimal

    from app.models.def_maquina import DefMaquina

    with Session(base.engine) as s:
        s.add(DefMaquina(codigo=codigo, nome=codigo.title(), tipo="MANUAL", custo_hora=Decimal(custo_hora), ativo=True))
        s.commit()


def _operacoes_do_item(base, item_id):  # noqa: F811
    from app.models import OrcamentoItemCusteioLinha

    with Session(base.engine) as s:
        return [
            (l.descricao, l.maquina, float(l.quantidade), float(l.tempo_manual), float(l.custo_producao))
            for l in s.query(OrcamentoItemCusteioLinha)
            .filter_by(orcamento_item_id=item_id, ativo=True, tipo_linha="OPERACAO_MANUAL")
            .order_by(OrcamentoItemCusteioLinha.id)
        ]


def test_operacoes_manuais_do_desenho_entram_no_custeio(base) -> None:  # noqa: F811
    """Montagem de gaveteiro (60 min) e de 3 gavetas (30 min cada) a 20 €/h = 20 € + 30 €."""
    _maquina(base)
    servico = ConfiguradorService(base.engine)
    sem = servico.simular(base.versao, _config(base.peca))
    config = _config(
        base.peca,
        operacoes=[
            {"u": "o1", "zona": "a", "descricao": "MONTAGEM GAVETEIRO", "maquina": "MANUAL", "minutos": 60, "qt": 1},
            {"u": "o2", "zona": "a", "descricao": "MONTAGEM GAVETA", "maquina": "MANUAL", "minutos": 30, "qt": 3},
        ],
    )

    montado = servico.criar(base.versao, config)

    assert _operacoes_do_item(base, montado.item_id) == [
        ("MONTAGEM GAVETEIRO", "MANUAL", 1.0, 60.0, 20.0),
        ("MONTAGEM GAVETA", "MANUAL", 3.0, 90.0, 30.0),
    ]
    for resultado in (montado, servico.simular(base.versao, config)):
        ops = {l["u"]: l for l in resultado.linhas if l["tipo"] == "OPERACAO_MANUAL"}
        assert set(ops) == {"o1", "o2"}
        assert ops["o2"]["minutos"] == 90
        assert ops["o2"]["maquina"] == "MANUAL"
        assert ops["o2"]["total_unidades"] == 3
        assert ops["o2"]["custo"] == 30
    assert montado.custo_produzido - sem.custo_produzido == 50
    assert montado.avisos == []
    # refazer o item a partir do desenho não duplica as operações
    servico.atualizar(base.versao, montado.item_id, config)
    assert len(_operacoes_do_item(base, montado.item_id)) == 2


def test_operacao_com_maquina_que_nao_existe_avisa_e_nao_para(base) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)
    config = _config(
        base.peca,
        operacoes=[{"u": "o1", "descricao": "AFINAR", "maquina": "NAO_HA", "minutos": 10, "qt": 1}],
    )

    simulado = servico.simular(base.versao, config)

    assert simulado.preco_unitario > 0
    assert any("NAO_HA" in aviso for aviso in simulado.avisos)


def test_pagina_3d_recebe_as_maquinas_das_operacoes(base, monkeypatch, tmp_path) -> None:  # noqa: F811
    _maquina(base, "MONTAGEM", "40")
    pedidos = _pedidos(base, monkeypatch, tmp_path)

    inicio = pedidos.responder("cfg_inicio", {})

    assert inicio["maquinas"] == [{"codigo": "MONTAGEM", "nome": "Montagem", "custo_hora": 40.0}]


# ---------- regras do ValueSet no 3D: a linha de cada peca, as prioridades e o ValueSet do item ----------

def test_pagina_3d_recebe_a_linha_do_valueset_de_cada_peca(base, monkeypatch, tmp_path) -> None:  # noqa: F811
    from app.models.def_peca_componente import DefPecaComponente
    from app.repositories.def_peca_repository import DefPecaRepository

    with Session(base.engine) as s:
        pecas = DefPecaRepository(s)
        acabamento = pecas.create_def_peca(
            codigo="LATERAL_ACABAMENTO_2222", nome="Lateral_Acabamento", descricao=None,
            grupo="LATERAIS", tipo_peca="SIMPLES",
            chave_valueset_material="material_lateral_acabamento",
        )
        puxador = pecas.create_def_peca(
            codigo="PUXADOR", nome="Puxador", descricao=None, grupo="FERRAGENS",
            tipo_peca="SIMPLES", chave_valueset_material="FERRAGEM_PUXADOR",
        )
        composta = pecas.create_def_peca(
            codigo="LATERAL+PUXADOR", nome="Lateral com puxador", descricao=None,
            grupo="LATERAIS", tipo_peca="COMPOSTA",
        )
        s.flush()
        # a ferragem vem primeiro: a chave da composta tem de ser a da primeira PLACA
        s.add(DefPecaComponente(def_peca_pai_id=composta.id, def_peca_componente_id=puxador.id, ordem=1))
        s.add(DefPecaComponente(def_peca_pai_id=composta.id, def_peca_componente_id=acabamento.id, ordem=2))
        s.add(DefPecaComponente(def_peca_pai_id=composta.id, def_peca_componente_id=base.peca, ordem=3))
        # gaveta: os lados vem primeiro, mas a placa que se ve e a da frente; e uma composta dentro de outra
        lado = pecas.create_def_peca(
            codigo="LADO_GAVETA", nome="Lado", descricao=None, grupo="GAVETAS",
            tipo_peca="SIMPLES", chave_valueset_material="MATERIAL_LADOS_GAVETA",
        )
        frente = pecas.create_def_peca(
            codigo="FRENTE_GAVETA", nome="Frente", descricao=None, grupo="GAVETAS",
            tipo_peca="SIMPLES", chave_valueset_material="MATERIAL_FRENTES_GAVETA",
        )
        gaveta = pecas.create_def_peca(
            codigo="GAVETA", nome="Gaveta", descricao=None, grupo="GAVETAS", tipo_peca="COMPOSTA"
        )
        dupla = pecas.create_def_peca(
            codigo="GAVETA_DUPLA", nome="Gaveta dupla", descricao=None, grupo="GAVETAS",
            tipo_peca="COMPOSTA",
        )
        s.flush()
        s.add(DefPecaComponente(def_peca_pai_id=gaveta.id, def_peca_componente_id=lado.id, ordem=1))
        s.add(DefPecaComponente(def_peca_pai_id=gaveta.id, def_peca_componente_id=frente.id, ordem=2))
        s.add(DefPecaComponente(def_peca_pai_id=dupla.id, def_peca_componente_id=gaveta.id, ordem=1))
        s.commit()
    pedidos = _pedidos(base, monkeypatch, tmp_path)

    chaves = pedidos.responder("cfg_inicio", {})["chaves"]

    assert chaves == {
        "LATERAL": "MATERIAL_LATERAIS",
        "LATERAL_ACABAMENTO_2222": "MATERIAL_LATERAL_ACABAMENTO",
        "LATERAL+PUXADOR": "MATERIAL_LATERAL_ACABAMENTO",
        "LADO_GAVETA": "MATERIAL_LADOS_GAVETA",
        "FRENTE_GAVETA": "MATERIAL_FRENTES_GAVETA",
        "GAVETA": "MATERIAL_FRENTES_GAVETA",
        "GAVETA_DUPLA": "MATERIAL_FRENTES_GAVETA",
    }


def test_pagina_3d_recebe_as_prioridades_do_valueset(base, monkeypatch, tmp_path) -> None:  # noqa: F811
    from decimal import Decimal

    from app.models import OrcamentoValuesetLinha

    with Session(base.engine) as s:
        for prioridade, ref, ativo in ((3, "PLC1", True), (2, "PLC2", True), (4, "FER1", False)):
            s.add(
                OrcamentoValuesetLinha(
                    orcamento_versao_id=base.versao, chave="MATERIAL_LATERAIS",
                    codigo_opcao=f"OP{prioridade}", nome_opcao=f"Opcao {prioridade}", padrao=False,
                    prioridade=prioridade, ordem=prioridade, ref_le=ref,
                    preco_liquido=Decimal("12"), unidade="M2", ativo=ativo,
                )
            )
        s.commit()
    pedidos = _pedidos(base, monkeypatch, tmp_path)

    inicio = pedidos.responder("cfg_inicio", {})

    opcao = inicio["vs_prioridades"]["MATERIAL_LATERAIS"][-1]
    assert (opcao["ref"], opcao["nome"], opcao["p"]) == ("PLC1", "Opcao 3", 3)
    assert Decimal(opcao["material"]["preco_liquido"]) == Decimal(opcao["preco_liquido"]) == 12
    assert opcao["unidade"] == "M2" and "id" not in opcao["material"]
    # prioridade 1 primeiro; a mesma placa nao se repete; a opcao inativa nao entra
    assert {k: [{f: x[f] for f in ("ref", "nome", "p")} for x in v] for k,v in inicio["vs_ops"].items()} == {
        "MATERIAL_LATERAIS": [
            {"ref": "PLC1", "nome": "AGL BRANCO 19MM", "p": 1},
            {"ref": "PLC2", "nome": "Opcao 2", "p": 2},
        ]
    }
    assert inicio["vs"] == {"MATERIAL_LATERAIS": "PLC1"}


def test_pagina_3d_recebe_so_o_que_o_valueset_do_item_tem_de_diferente(base, monkeypatch, tmp_path) -> None:  # noqa: F811
    servico = ConfiguradorService(base.engine)
    igual = servico.criar(base.versao, _config(base.peca)).item_id
    outro = servico.criar(
        base.versao, _config(base.peca, nome="R2", vs={"MATERIAL_LATERAIS": {"ref": "PLC2"}})
    ).item_id
    pedidos = _pedidos(base, monkeypatch, tmp_path)

    itens = {item["id"]: item["vs"] for item in pedidos.responder("cfg_inicio", {})["itens"]}

    assert itens == {igual: {}, outro: {"MATERIAL_LATERAIS": "PLC2"}}


# ---------- PDF «Desenhos 3D» (Relatórios): serviço e página escondida que só lê ----------

def test_exportar_desenhos_3d_so_leva_os_itens_com_imagens(base, monkeypatch, tmp_path) -> None:  # noqa: F811
    from pypdf import PdfReader

    from app.services.orcamento_export_service import OrcamentoExportService
    from test_desenhos_3d_pdf_export import _png

    servico = ConfiguradorService(base.engine)
    sem_3d = servico.criar(base.versao, _config(base.peca)).item_id
    com_3d = servico.criar(base.versao, _config(base.peca, nome="R2", codigo="R2")).item_id
    monkeypatch.setattr(
        OrcamentoExportService, "resolver_pasta_versao", lambda self, _versao, criar=False: tmp_path
    )

    with Session(base.engine) as s:
        caminho = OrcamentoExportService(s).exportar_desenhos_3d(
            base.versao, {com_3d: {"fechado": _png(), "aberto": _png()}}
        )
        assert _contar(base, OrcamentoItem) == 2  # nada muda no orçamento

    assert caminho == tmp_path / "Desenhos_3D_269999_01.pdf"
    paginas = PdfReader(str(caminho)).pages
    assert len(paginas) == 1
    texto = paginas[0].extract_text()
    # o item 1 não tem imagens: fica de fora e o outro mantém o número do orçamento
    assert "Item 2" in texto and "R2" in texto and "Cliente de teste" in texto
    assert sem_3d != com_3d

    with Session(base.engine) as s, pytest.raises(ValueError, match="desenho 3D"):
        OrcamentoExportService(s).exportar_desenhos_3d(base.versao, {})


def test_pagina_dos_desenhos_3d_so_le(base, monkeypatch, tmp_path) -> None:  # noqa: F811
    from sqlalchemy.orm import sessionmaker

    from app.ui.dialogs import desenhos_3d_captura as captura
    from app.ui.dialogs import orcamento_passos_dialog as janela

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(janela, "SessionLocal", sessionmaker(bind=base.engine, future=True))
    desenhado = _config(base.peca, desenho={"name": "R1"})
    item_id = ConfiguradorService(base.engine).criar(base.versao, desenhado).item_id
    # um rascunho de quem está a montar: não pode entrar nas imagens
    pedidos = janela.PedidosPassos(base.engine, base.versao, 7)
    pedidos.responder("cfg_guardar", {"projeto": {"title": "rascunho"}, "biblioteca": [{"id": "L1"}]})
    so_leitura = captura.PedidosSoLeitura(base.engine, base.versao, None)

    inicio = so_leitura.responder("cfg_inicio", {})

    assert inicio["rascunho"] is None and inicio["biblioteca"] == [] and inicio["pedido"] == []
    assert [item["id"] for item in inicio["itens"]] == [item_id]
    assert inicio["itens"][0]["desenho"] is not None
    monkeypatch.setattr(so_leitura, "_cfg_textura", lambda dados: dados["descricao"])
    assert so_leitura.responder("cfg_textura", {"ref":"PLC1", "descricao":"SONAE_M6342"}) == "SONAE_M6342"
    # guardar não escreve nada e o resto é recusado
    assert so_leitura.responder("cfg_guardar", {"projeto": {"title": "outro"}}) is True
    assert pedidos.responder("cfg_inicio", {})["rascunho"]["projeto"]["title"] == "rascunho"
    for acao in ("cfg_criar", "cfg_atualizar", "cfg_simular", "criar", "valueset"):
        with pytest.raises(ValueError, match="só lê"):
            so_leitura.responder(acao, {"config": _config(base.peca), "item_id": item_id})
    assert _contar(base, OrcamentoItem) == 1


def test_grupos_gavetas_preservam_origem_e_quantidades(base):
    from app.models.def_peca_componente import DefPecaComponente
    from app.repositories.def_peca_repository import DefPecaRepository

    with Session(base.engine) as s:
        repo = DefPecaRepository(s)
        pai = repo.create_def_peca(codigo="GAVETA_CAIXA_MADEIRA", nome="Gaveta",
                                   descricao=None, grupo="GAVETAS", tipo_peca="COMPOSTA")
        s.flush()
        pid = pai.id
        componentes = {"LADO_GAVETA": 2, "FUNDO_GAVETA_0000": 1,
                       "TRASEIRA_GAVETA": 1, "FRENTE_GAVETA": 1}
        for ordem, (cod, qt) in enumerate(componentes.items(), 1):
            p = repo.create_def_peca(codigo=cod, nome=cod, descricao=None, grupo="GAVETAS",
                                     tipo_peca="SIMPLES", chave_valueset_material="MATERIAL_LATERAIS")
            s.flush()
            s.add(DefPecaComponente(def_peca_pai_id=pid, def_peca_componente_id=p.id,
                                    ordem=ordem, quantidade=qt, formula_comp="450", formula_larg="120"))
        s.commit()
    config = _config(base.peca, estrutura=[
        {"u": "c1", "peca_id": pid, "qt": 1, "comp": 160, "larg": 540},
        {"u": "c2", "peca_id": pid, "qt": 2, "comp": 220, "larg": 540},
    ])
    servico = ConfiguradorService(base.engine)
    sim = servico.simular(base.versao, config)
    gravado = servico.criar(base.versao, config)
    reaberto = servico.simular(base.versao, servico.ler(gravado.item_id))
    for resultado in (sim, gravado, reaberto):
        assert resultado.preco_unitario == gravado.preco_unitario
        for u, n in (("c1", 1), ("c2", 2)):
            linhas = [l for l in resultado.linhas if l["u"] == u and l["tipo"] == "PECA"]
            assert all(l["composta"] == "GAVETA_CAIXA_MADEIRA" and
                       l["orla_variante"] is not None for l in linhas)
            assert {l["cod"]: l["total_unidades"] for l in linhas} == {
                cod: qt*n for cod, qt in componentes.items()
            }
            assert all(l["custo"] > 0 for l in linhas)


def test_caixa_da_gaveta_com_a_profundidade_da_corredica(base):
    """A profundidade enviada na gaveta (a da corrediça aplicada) manda nos lados e no fundo."""
    from app.models.def_peca_componente import DefPecaComponente
    from app.repositories.def_peca_repository import DefPecaRepository

    with Session(base.engine) as s:
        repo = DefPecaRepository(s)
        pai = repo.create_def_peca(codigo="GAVETA_CAIXA_MADEIRA", nome="Gaveta",
                                   descricao=None, grupo="GAVETAS", tipo_peca="COMPOSTA")
        s.flush()
        pid = pai.id
        formulas = {"LADO_GAVETA": ("PAI_ESP", "PAI_COMP"), "FUNDO_GAVETA_0000": ("PAI_ESP", "PAI_LARG"),
                    "FRENTE_GAVETA": ("PAI_COMP", "PAI_LARG")}
        for ordem, (cod, (fc, fl)) in enumerate(formulas.items(), 1):
            p = repo.create_def_peca(codigo=cod, nome=cod, descricao=None, grupo="GAVETAS",
                                     tipo_peca="SIMPLES", chave_valueset_material="MATERIAL_LATERAIS")
            s.flush()
            s.add(DefPecaComponente(def_peca_pai_id=pid, def_peca_componente_id=p.id,
                                    ordem=ordem, quantidade=1, formula_comp=fc, formula_larg=fl))
        s.commit()
    config = _config(base.peca, estrutura=[
        {"u": "c1", "peca_id": pid, "qt": 1, "comp": 160, "larg": 540, "esp": 450},
    ])
    sim = ConfiguradorService(base.engine).simular(base.versao, config)
    medidas = {l["cod"]: (float(l["c"]), float(l["l"])) for l in sim.linhas if l["u"] == "c1" and l["tipo"] == "PECA"}
    assert medidas["LADO_GAVETA"] == (450, 160)
    assert medidas["FUNDO_GAVETA_0000"] == (450, 540)
    assert medidas["FRENTE_GAVETA"] == (160, 540)


def test_componentes_seletivos(base):
    from copy import deepcopy
    from decimal import Decimal
    _maquina(base)
    servico = ConfiguradorService(base.engine)
    cfg = _config(base.peca, desenho={"name":"Móvel"}, operacoes=[
        dict(u="o1",zona="a",descricao="Furação",maquina="MANUAL",minutos=60,qt=1),
        dict(u="o2",zona="a",descricao="Acerto",maquina="MANUAL",minutos=30,qt=1)])
    cfg["estrutura"].append(dict(u="f1",ref="FER1",qt=2))
    item = servico.criar(base.versao,cfg)
    proposta = deepcopy(cfg)
    proposta["item_base"] = item.item_id
    proposta["estrutura"][-1]["qt"] = 4
    for op in proposta["operacoes"]:
        op["minutos"] = 90
    def verificar(*args):
        return servico.precos_linhas(base.versao,item.item_id,proposta,item.revisao,*args,componentes=True)
    linhas = verificar()["linhas"]
    assert len(linhas)==3, linhas
    aceites = [x["chave"] for x in linhas if "o2:" not in x["chave"]]
    plano = verificar(aceites)
    assert Decimal(plano["depois"])>Decimal(plano["antes"])
    assert _operacoes_do_item(base,item.item_id)[0][3]==60
    verificar(aceites,plano)
    assert [l[3] for l in _operacoes_do_item(base,item.item_id)]==[90,30]
    from app.models import OrcamentoItemCusteioLinha as Linha
    with Session(base.engine) as db:
        assert db.query(Linha).filter_by(orcamento_item_id=item.item_id,ref_le="FER1",ativo=True).one().quantidade==4


def test_seguir_material_nicho(base):
    from app.models import OrcamentoValuesetLinha
    from decimal import Decimal
    with Session(base.engine) as db:
        db.add(OrcamentoValuesetLinha(
            orcamento_versao_id=base.versao, chave="MATERIAL_PAINEL_ACABAMENTO",
            codigo_opcao="NICHO", nome_opcao="Nicho local", padrao=True, prioridade=1,
            ordem=2, ref_le="PLC1", descricao_no_orcamento="Nicho local",
            preco_liquido=Decimal("12.34"), unidade="M2", esp_mp=Decimal(19),
            editado_localmente=True, ativo=True))
        db.commit()
    cfg = _config(base.peca)
    cfg["estrutura"] = [dict(cfg["estrutura"][0],u=f"nicho{i}",qt=1,
        trocas={"*MATERIAL":{"ref":"PLC1","seguir":"MATERIAL_PAINEL_ACABAMENTO"}})
        for i in range(4)]
    r=ConfiguradorService(base.engine).simular(base.versao,cfg)
    paineis=[l for l in r.linhas if l["u"].startswith("nicho")]
    assert len(paineis)==4
    assert all(l["preco"]==12.34 and l["mat"]=="Nicho local" and l["custo"]>0 for l in paineis)
    assert any(l["u"]=="p1" and l["preco"]==6 for l in r.linhas)


def test_orla_seletiva_e_desistencia(base):
    from app.models import DefPeca, OrcamentoValuesetLinha, OrcamentoItemCusteioLinha as Linha
    from decimal import Decimal
    servico = ConfiguradorService(base.engine)
    cfg = _config(base.peca,desenho={"name":"Orlas"})
    with Session(base.engine) as db:
        vs = db.query(OrcamentoValuesetLinha).filter_by(orcamento_versao_id=base.versao).first()
        vs.coresp_orla_0_4="ORL1"
        vs.preco_orla_0_4_m2=Decimal("17")
        db.commit()
    item = servico.criar(base.versao,cfg)
    with Session(base.engine) as db:
        db.get(DefPeca,base.peca).orla_c1=1
        db.commit()
    def sim(*args):
        return servico.precos_linhas(base.versao,item.item_id,dict(cfg,item_base=item.item_id),
                                      item.revisao,*args,componentes=True)
    propostas=sim()["linhas"]
    assert len(propostas)>=2 and propostas[0]["chave"].startswith("Orlas")
    aceites=[propostas[0]["chave"]]
    plano=sim(aceites)
    assert sim()["linhas"]==propostas
    sim(aceites,plano)
    with Session(base.engine) as db:
        placas=db.query(Linha).filter_by(orcamento_item_id=item.item_id,tipo_linha="PECA",ativo=True).all()
        assert sum(bool(l.custo_orlas) for l in placas)==1


def test_pes_referencia_sem_peca_e_textura_local(base):
    from app.models.def_peca_componente import DefPecaComponente
    from app.models.def_regra_quantidade import DefRegraQuantidade
    from app.services.orcamento_passos_dados_service import regras_pes, texturas_imos
    from types import SimpleNamespace
    with Session(base.engine) as db:
        regra = DefRegraQuantidade(codigo="PES", nome="Pés", expressao="4 if COMP < 650 else 6")
        db.add(regra)
        db.flush()
        db.add(DefPecaComponente(def_peca_pai_id=base.peca, tipo_componente="FERRAGEM",
            referencia_componente="PES", def_regra_quantidade_id=regra.id, ordem=1))
        db.flush()
        assert regra.expressao in regras_pes(db).values()
    placa = SimpleNamespace(nome_imos="", descricao="AGL_MLM_SONAE_CARVALHO_M6342_19MM")
    assert texturas_imos(placa)[0] == "IN_M6342"


def test_unioes_p2_do_orcamento_so_na_falta_da_opcao_do_item(base):
    from app.models import OrcamentoValuesetLinha, OrcamentoItemValuesetLinha
    from app.services.orcamento_item_custeio_linha_service import OrcamentoItemCusteioLinhaService
    from decimal import Decimal
    item = ConfiguradorService(base.engine).criar(base.versao, _config(base.peca)).item_id
    with Session(base.engine) as db:
        servico = OrcamentoItemCusteioLinhaService(db)
        chave = "FERRAGEM_UNIOES"
        def linha(cls, p, ref, **destino):
            db.add(cls(**destino, chave=chave, codigo_opcao=ref, nome_opcao=ref,
                padrao=p==1, prioridade=p, ordem=p, ref_le=ref,
                preco_liquido=Decimal("0.0125"), unidade="UND", ativo=True))
            db.flush()
        linha(OrcamentoItemValuesetLinha, 1, "CAVILHA", orcamento_item_id=item)
        assert servico._resolver_valueset_por_chave(item, chave, 2) is None
        linha(OrcamentoValuesetLinha, 2, "PARAFUSO", orcamento_versao_id=base.versao)
        assert servico._resolver_valueset_por_chave(item, chave, 2).ref_le == "PARAFUSO"
        linha(OrcamentoItemValuesetLinha, 2, "LOCAL", orcamento_item_id=item)
        assert servico._resolver_valueset_por_chave(item, chave, 2).ref_le == "LOCAL"
        assert servico._resolver_valueset_por_chave(item, chave, 1).ref_le == "CAVILHA"


def test_acrescentar_p2_sem_alterar_cavilha(base):
    from app.models import OrcamentoValuesetLinha
    from app.services.orcamento_passos_service import OrcamentoPassosService
    from app.services.orcamento_passos_dados_service import opcoes_valueset
    chave = "FERRAGEM_UNIOES"
    with Session(base.engine) as db:
        db.add(OrcamentoValuesetLinha(orcamento_versao_id=base.versao, chave=chave,
            codigo_opcao="CAV", nome_opcao="Cavilha", prioridade=1, ordem=1,
            padrao=True, ref_le="FER145", ativo=True))
        db.commit()
    servico = OrcamentoPassosService(base.engine)
    escolha = {chave: {"ref":"FER145", "parafuso":"FER1"}}
    servico.gravar_valueset_orcamento(base.versao, escolha, {chave:"FER145"})
    with Session(base.engine) as db:
        unioes = opcoes_valueset(db, base.versao, todas=True)[chave]
        assert [(x["p"], x["ref"]) for x in unioes] == [(1, "FER145"), (2, "FER1")]
        assert float(unioes[1]["preco_liquido"]) == 20
    import pytest
    with pytest.raises(ValueError, match="prioridades"):
        servico.gravar_valueset_orcamento(base.versao, escolha, {chave:"FER145"})


def test_descricao_local_diferente_protege_placa_na_selecao(base):
    from app.models import OrcamentoItemCusteioLinha as Linha
    from decimal import Decimal
    import pytest
    servico = ConfiguradorService(base.engine)
    cfg = _config(base.peca, desenho={"name":"Nicho"})
    item = servico.criar(base.versao, cfg)
    with Session(base.engine) as db:
        placa = db.scalar(select(Linha).where(Linha.orcamento_item_id==item.item_id,
                                               Linha.tipo_linha=="PECA", Linha.ref_le=="PLC1"))
        placa.descricao_no_orcamento = "SONAE_M6342"
        placa.preco_liquido = Decimal("14.50")
        placa.material_editado_localmente = True
        db.commit()
        ident = placa.id
    args = base.versao, item.item_id, dict(cfg,item_base=item.item_id), item.revisao
    for componentes in (False, True):
        plano = servico.precos_linhas(*args,componentes=componentes)
        alerta = next(x for x in plano["divergencias"] if "SONAE_M6342" in x)
        with pytest.raises(ValueError,match="seleção"):
            servico.precos_linhas(*args,[alerta.split(" · ")[0]],componentes=componentes)
    with Session(base.engine) as db:
        placa = db.get(Linha,ident)
        assert placa.preco_liquido == Decimal("14.50") and placa.descricao_no_orcamento=="SONAE_M6342"


@pytest.mark.parametrize("campo,motivo", [
    ("override_manual", "bloqueio manual"),
    ("quantidade_editada_localmente", "quantidade manual"),
    ("material_editado_localmente", "preço ou descrição manual"),
])
def test_protecao_apos_previsao_ferragem(base, campo, motivo):
    from app.models import OrcamentoItemCusteioLinha as Linha
    from decimal import Decimal
    servico = ConfiguradorService(base.engine)
    cfg = _config(base.peca, desenho={"name":"Móvel"})
    cfg["estrutura"].append(dict(u="f1",ref="FER1",qt=2))
    item = servico.criar(base.versao, cfg)
    proposta = dict(cfg, item_base=item.item_id)
    proposta["estrutura"][-1]["qt"] = 4

    def comparar(*args):
        return servico.precos_linhas(base.versao, item.item_id, proposta, item.revisao,
                                      *args, componentes=True)

    def ferragem(db):
        return db.query(Linha).filter_by(orcamento_item_id=item.item_id,ref_le="FER1",ativo=True).one()

    linha = comparar()["linhas"][0]
    assert Decimal(linha["impacto"]) == Decimal(linha["novo"]) - Decimal(linha["anterior"]) > 0
    selecao = [linha["chave"]]
    plano = comparar(selecao)
    with Session(base.engine) as db:
        reg = ferragem(db)
        setattr(reg, campo, True)
        if campo == "material_editado_localmente":
            reg.preco_liquido = Decimal("123")
        db.commit()
    with pytest.raises(ValueError):
        comparar(selecao, plano)
    nova = comparar()
    assert not nova["linhas"] and motivo in nova["protegidas"][0]
    with Session(base.engine) as db:
        reg = ferragem(db)
        assert reg.quantidade == 2 and getattr(reg, campo)
        if campo == "material_editado_localmente":
            assert reg.preco_liquido == 123


def test_impacto_da_orla_inclui_maquina_sem_duplicar_cnc():
    from types import SimpleNamespace
    from decimal import Decimal
    from app.services.configurador_service import _custo_componente
    linha = SimpleNamespace(custo_orlas=Decimal("1.50"), custo_orlagem=Decimal("0.70"), custo_cnc=3)
    assert _custo_componente(linha, "Orlas", "custo_orlas") == Decimal("2.20")
    assert _custo_componente(linha, "CNC", "custo_cnc") == 3


def test_portas_de_correr_no_custeio_so_fora_do_instalador(monkeypatch) -> None:
    import sys

    from app.services.orcamento_passos_dados_service import ensaios_configurador

    monkeypatch.delattr(sys, "frozen", raising=False)
    assert ensaios_configurador() == {"portas_correr": True}
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert ensaios_configurador() == {"portas_correr": False}


def test_montagem_3d_resolve_associados_e_orlas_por_variante(base):
    from app.models.def_peca import DefPeca
    from app.models.def_peca_componente import DefPecaComponente
    from app.models.def_regra_quantidade import DefRegraQuantidade
    from app.services.orcamento_passos_dados_service import regras_montagem

    with Session(base.engine) as db:
        def peca(cod, chave=None):
            p = DefPeca(codigo=cod, nome=cod, grupo="LATERAIS", tipo_peca="SIMPLES",
                        chave_valueset_material=chave)
            db.add(p)
            db.flush()
            return p

        def ligar(pai, filho=None, ref=None, regra=None, ordem=1):
            db.add(DefPecaComponente(
                def_peca_pai_id=pai.id, def_peca_componente_id=filho.id if filho else None,
                tipo_componente="PECA" if filho else "FERRAGEM", referencia_componente=ref,
                def_regra_quantidade_id=regra and regra.id, ordem=ordem,
                modo_quantidade="POR_TOPO", numero_topos=2, dimensao_referencia="LARG"))

        r = DefRegraQuantidade(codigo="APOIOS", nome="Apoios", expressao="3 if MEDIDA_TOPO > 400 else 2")
        db.add(r)
        porta = peca("PORTA_TESTE")
        folha = peca("FOLHA_TESTE")
        ligar(porta, folha)
        ligar(folha, peca("DOB_TESTE", "FERRAGEM_DOBRADICA"), regra=r)
        ligar(peca("PRAT_TESTE"), ref="SUP_PRAT", regra=r)
        ligar(peca("FUNDO_TESTE"), ref="PES", regra=r)
        for i in (0, 2):
            lado = peca(f"LADO_GAVETA_{i}")
            lado.orla_l2 = i
            ligar(peca(f"GAVETA_TESTE_{i}"), lado)
        db.flush()
        dados = regras_montagem(db)
        for cod, grupo in (("PORTA", "dobradica"), ("PRAT", "suporte"), ("FUNDO", "pe")):
            assert dados[cod+"_TESTE"][grupo] == {
                "expr": r.expressao, "dim": "LARG", "topos": 2, "porTopo": True}
        assert dados["GAVETA_TESTE_0"]["lateral"] == "0000"
        assert dados["GAVETA_TESTE_2"]["lateral"] == "0002"
        r.ativo = False
        db.flush()
        fixa = regras_montagem(db)["PRAT_TESTE"]["suporte"]
        assert float(fixa["expr"]) == 1 and fixa["porTopo"]


def test_desenhos_3d_perguntam_pelos_lembretes_do_desenho() -> None:
    from PySide6.QtCore import QObject

    from app.ui.dialogs import desenhos_3d_captura as captura

    def correr(texto, resposta):
        passos, vistos = [], []
        c = captura.Captura3D.__new__(captura.Captura3D)
        QObject.__init__(c)
        c._acabou = False
        c._confirmar = lambda faltas: vistos.append(faltas) or resposta
        c._fechar = lambda: passos.append("fechar")
        c._seguinte = passos.append
        c.cancelou.connect(lambda: passos.append("cancelou"))
        c._recebeu_faltas(texto)
        return passos, vistos

    assert correr("[]", False) == ([0], [])  # sem lembretes: nem pergunta
    assert correr("lixo", False) == ([0], [])
    assert correr('["RP_01: 1 porta sem puxador"]', True) == ([0], [["RP_01: 1 porta sem puxador"]])
    assert correr('["RP_01: 1 porta sem puxador"]', False)[0] == ["fechar", "cancelou"]
