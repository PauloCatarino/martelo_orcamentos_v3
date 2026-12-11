"""Testes do serviço do configurador 3D: guardar o desenho de um item (fase C)."""

from __future__ import annotations

import pytest
from sqlalchemy import text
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

    forcado = servico.atualizar(base.versao, criado.item_id, _config(base.peca), forcar=True)
    assert forcado.preco_unitario == criado.preco_unitario
    assert Decimal("9") not in [l[3] for l in _linhas_do_item(base, criado.item_id)]
    # depois de forçar, o item volta a estar «como o configurador o deixou»
    servico.atualizar(base.versao, criado.item_id, _config(base.peca))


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

    # prioridade 1 primeiro; a mesma placa nao se repete; a opcao inativa nao entra
    assert inicio["vs_ops"] == {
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
    # guardar não escreve nada e o resto é recusado
    assert so_leitura.responder("cfg_guardar", {"projeto": {"title": "outro"}}) is True
    assert pedidos.responder("cfg_inicio", {})["rascunho"]["projeto"]["title"] == "rascunho"
    for acao in ("cfg_criar", "cfg_atualizar", "cfg_simular", "criar", "valueset"):
        with pytest.raises(ValueError, match="só lê"):
            so_leitura.responder(acao, {"config": _config(base.peca), "item_id": item_id})
    assert _contar(base, OrcamentoItem) == 1
