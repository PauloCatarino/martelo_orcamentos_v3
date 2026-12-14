import pytest
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models as M
from app.services import orcamento_retrato_service as arquivo
from app.services.configurador_service import ConfiguradorService
from app.repositories.orcamento_repository import OrcamentoRepository
from test_configurador_traducao import _config
from test_orcamento_passos import base  # noqa: F401


def test_retrato_recupera_copia_sem_tocar_no_original(base):
    s = ConfiguradorService(base.engine)
    a = s.criar(base.versao, _config(base.peca, desenho={"name":"RP_07"}))
    with Session(base.engine) as db:
        repo = OrcamentoRepository(db)
        repo.update_estado(base.versao, "Enviado")
        repo.update_estado(base.versao, "Enviado")
        db.commit()
        reg, = arquivo.listar(db, base.versao)
        rid = reg["id"]
        assert not arquivo.comparar(db, base.versao, rid)
        item = db.get(M.OrcamentoItem, a.item_id)
        preco = item.preco_unitario
        item.preco_unitario += Decimal("35.62")
        db.commit()
        assert "preco_unitario" in str(arquivo.comparar(db, base.versao, rid))
        nova = arquivo.recuperar(db, base.versao, rid, None)
        db.commit()
        assert item.preco_unitario != preco
        v = nova.orcamento_versao_id
        copia = db.scalar(select(M.OrcamentoItem).where(M.OrcamentoItem.orcamento_versao_id == v))
        assert copia.preco_unitario == preco
        assert db.get(M.OrcamentoVersao, v).estado == "Falta Orçamentar"
        assert db.get(M.OrcamentoVersao, base.versao).estado == "Enviado"
        mid = copia.id
        with pytest.raises(ValueError):
            arquivo.recuperar(db, v, rid, None)
        db.get(M.OrcamentoRetrato, rid).conteudo = b"erro"
        db.flush()
        with pytest.raises(ValueError):
            arquivo.recuperar(db, base.versao, rid, None)
        db.rollback()
    assert s.ler(mid)["desenho"]["name"] == "RP_07"


def test_retrato_rollback_e_cadeado(base):
    with Session(base.engine) as db:
        OrcamentoRepository(db).update_estado(base.versao, "Enviado")
        db.rollback()
        assert not arquivo.listar(db, base.versao)
        db.get(M.OrcamentoVersao, base.versao).is_locked = True
        db.commit()
    with pytest.raises(ValueError, match="bloqueada"):
        ConfiguradorService(base.engine).criar(base.versao, _config(base.peca))


def test_reenvio_led_e_origens(base):
    from app.services.orcamento_service import OrcamentoService
    s = ConfiguradorService(base.engine)
    cfg = _config(base.peca, desenho={"name": "Teste"}, led_separado={
        "nome":"Opção LED", "codigo":"LED1", "H":2500, "L":1000, "P":600,
        "estrutura":[{"u":"c1","ref":"FER1","qt":2}]})
    a = s.criar(base.versao, cfg)
    with Session(base.engine) as db:
        servico = OrcamentoService(db)
        assert servico.marcar_como_enviado(base.versao) == "Enviado"
        assert servico.marcar_como_enviado(base.versao) is None
        segundo, primeiro = arquivo.listar(db, base.versao)
        assert segundo["id"] > primeiro["id"]
        nova = arquivo.recuperar(db, base.versao, primeiro["id"], None)
        db.commit()
        v = nova.orcamento_versao_id
        ids = {x.codigo:x.id for x in db.scalars(select(M.OrcamentoItem).where(M.OrcamentoItem.orcamento_versao_id == v))}
        assert ids["LED1"] != a.led.item_id
        linhas = set(db.scalars(select(M.OrcamentoItemCusteioLinha.id).where(
            M.OrcamentoItemCusteioLinha.orcamento_item_id == ids["R1"])))
    copia = s.ler(ids["R1"], com_marca=True)
    assert copia["_item_led"] == ids["LED1"]
    assert copia["_origens"] and set(map(int, copia["_origens"])) <= linhas


def test_base_anterior_mantem_cadeado_sem_inventar_arquivo(base):
    M.OrcamentoRetrato.__table__.drop(base.engine)
    with Session(base.engine) as db:
        OrcamentoRepository(db).update_estado(base.versao, "Enviado")
        db.commit()
        assert db.get(M.OrcamentoVersao, base.versao).estado == "Enviado"
        assert db.scalar(select(M.OrcamentoVersaoEvento).where(M.OrcamentoVersaoEvento.tipo=="arquivo"))
        with pytest.raises(ValueError, match="migração"):
            arquivo.listar(db, base.versao)


def test_operacao_adicionada_apos_previsao_exige_nova_confirmacao(base):
    s = ConfiguradorService(base.engine)
    cfg = _config(base.peca, desenho={"name": "Teste"})
    a = s.criar(base.versao, cfg)
    cfg["item_base"] = a.item_id
    cfg["estrutura"][0]["comp"] = 1100
    _, plano, _ = s.seletiva(base.versao, a.item_id, cfg, a.revisao)
    assert plano["alteracoes"] and "1100" in plano["alteracoes"][0]
    with Session(base.engine) as db:
        linha = db.scalar(select(M.OrcamentoItemCusteioLinha).where(
            M.OrcamentoItemCusteioLinha.orcamento_item_id == a.item_id,
            M.OrcamentoItemCusteioLinha.comp == "HM"))
        db.add(M.OrcamentoItemCusteioLinhaOperacao(linha_id=linha.id, codigo="OP1", nome="Extra"))
        db.commit()
    with pytest.raises(ValueError, match="custeio mudou"):
        s.seletiva(base.versao, a.item_id, cfg, a.revisao, confirmar=plano)
    assert s.ler(a.item_id)["estrutura"][0]["comp"] == "HM"


def test_migracao_arquivo_base_isolada(base):
    import importlib.util
    from pathlib import Path
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    path = Path(__file__).parents[1] / "alembic/versions/20261213_124_orcamento_retratos.py"
    spec = importlib.util.spec_from_file_location("mig_retrato", path)
    mig = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mig)
    M.OrcamentoRetrato.__table__.drop(base.engine)
    with base.engine.begin() as conn:
        mig.op = Operations(MigrationContext.configure(conn))
        mig.upgrade()
        mig.downgrade()
        mig.upgrade()
    with Session(base.engine) as db:
        OrcamentoRepository(db).update_estado(base.versao, "Enviado")
        db.commit()
    with base.engine.begin() as conn:
        mig.op = Operations(MigrationContext.configure(conn))
        with pytest.raises(RuntimeError, match="arquivo"):
            mig.downgrade()


def test_copia_confere_operacoes_mesmo_com_preco_igual(base, monkeypatch):
    s = ConfiguradorService(base.engine)
    a = s.criar(base.versao, _config(base.peca, desenho={"name": "RP_07"}))
    with Session(base.engine) as db:
        linha = db.scalar(select(M.OrcamentoItemCusteioLinha).where(
            M.OrcamentoItemCusteioLinha.orcamento_item_id == a.item_id))
        db.add(M.OrcamentoItemCusteioLinhaOperacao(linha_id=linha.id, codigo="OP1", nome="Extra"))
        db.commit()
        repo = OrcamentoRepository(db)
        copia = repo.duplicar_versao_profunda(base.versao)
        novo = db.scalar(select(M.OrcamentoItem.id).where(
            M.OrcamentoItem.orcamento_versao_id == copia.orcamento_versao_id))
        with pytest.raises(ValueError, match="Linhas de custeio em falta"):
            arquivo.verificar_copia(db, {a.item_id: novo}, {})
        db.rollback()
        monkeypatch.setattr(OrcamentoRepository, "_copiar_operacoes_custeio_linha", lambda *args: None)
        with pytest.raises(ValueError, match="Operações diferentes"):
            repo.duplicar_versao_profunda(base.versao)
        db.rollback()
        assert db.get(M.OrcamentoItem, a.item_id) is not None


def test_precos_3d_decisao_por_linha(base):
    from copy import deepcopy
    s = ConfiguradorService(base.engine)
    cfg = _config(base.peca, desenho={"name":"RP_01"})
    for n in range(2):
        cfg["estrutura"].append({"u":f"pvidro{n}","ref":"PORTA_ARO","qt":1,
            "porta_comprada":{"descricao":"V07 preto","preco":100}})
    a = s.criar(base.versao, cfg)
    proposta = deepcopy(cfg)
    proposta["item_base"] = a.item_id
    for porta in proposta["estrutura"][1:]:
        porta["porta_comprada"]["preco"] = 120
    with Session(base.engine) as db:
        portas = db.scalars(select(M.OrcamentoItemCusteioLinha).where(
            M.OrcamentoItemCusteioLinha.ref_le=="PORTA_ARO").order_by(M.OrcamentoItemCusteioLinha.id)).all()
        primeira, segunda = [l.id for l in portas]
        portas[1].observacoes = "manual"
        db.add(M.OrcamentoItemCusteioLinhaOperacao(linha_id=primeira,codigo="EXTRA",nome="Manual"))
        db.commit()
    def precos():
        with Session(base.engine) as db:
            return [(l.preco_liquido,l.custo_total,l.observacoes) for l in
                    [db.get(M.OrcamentoItemCusteioLinha,i) for i in [primeira,segunda]]]
    original = precos()
    args = (base.versao,a.item_id,proposta,a.revisao)
    opcoes = s.precos_linhas(*args)
    assert len(opcoes["linhas"]) == 2
    assert Decimal(opcoes["linhas"][0]["impacto"]) == 20
    aceitar = [opcoes["linhas"][0]["chave"]]
    plano = s.precos_linhas(*args,aceitar)
    assert precos() == original and Decimal(plano["depois"]) > Decimal(plano["antes"])
    with pytest.raises(ValueError):
        s.precos_linhas(*args, ["desconhecida"], plano)
    with pytest.raises(ValueError):
        s.precos_linhas(*args,aceitar,dict(plano,depois="0"))
    assert precos() == original
    with Session(base.engine) as db:
        db.get(M.OrcamentoItemCusteioLinha,segunda).observacoes = "manual após prévia"
        db.commit()
    with pytest.raises(ValueError,match="mudou"):
        s.precos_linhas(*args,aceitar,plano)
    assert precos()[0] == original[0] and precos()[1][2] == "manual após prévia"
    original = precos()
    plano = s.precos_linhas(*args,aceitar)
    novo = s.precos_linhas(*args,aceitar,plano)
    assert novo["revisao"] != a.revisao
    assert precos()[0][:2] == (120,120) and precos()[1] == original[1]
    with Session(base.engine) as db:
        assert db.scalar(select(M.OrcamentoItemCusteioLinhaOperacao.codigo).where(
            M.OrcamentoItemCusteioLinhaOperacao.linha_id==primeira))=="EXTRA"
    assert s.ler(a.item_id,com_marca=True)["_preservar"]
    with pytest.raises(ValueError):
        s.precos_linhas(*args,aceitar,plano)
