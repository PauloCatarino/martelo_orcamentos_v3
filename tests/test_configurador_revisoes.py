"""Casos de regressão do 3D em SQLite temporário."""
import pytest
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from app.models import OrcamentoItem, OrcamentoItemConfiguracao
from app.repositories.orcamento_repository import OrcamentoRepository
from app.services.configurador_service import ConfiguradorService
from test_configurador_service import _pedidos
from test_configurador_traducao import _config
from test_orcamento_passos import _contar, base  # noqa: F401


def test_falha_desenho_anula_custeio(base):
    def falha(*args):
        raise RuntimeError("falha simulada")
    event.listen(OrcamentoItemConfiguracao, "before_insert", falha)
    try:
        with pytest.raises(RuntimeError, match="simulada"):
            ConfiguradorService(base.engine).criar(base.versao, _config(base.peca))
    finally:
        event.remove(OrcamentoItemConfiguracao, "before_insert", falha)
    assert _contar(base, OrcamentoItem) == 0


def test_revisao_antiga_nao_substitui_nova(base):
    s = ConfiguradorService(base.engine)
    a = s.criar(base.versao, _config(base.peca))
    b = s.atualizar(base.versao, a.item_id, _config(base.peca, nome="Novo"), revisao=a.revisao)
    assert b.revisao != a.revisao
    with pytest.raises(ValueError, match="noutro posto"):
        s.atualizar(base.versao, a.item_id, _config(base.peca), forcar=True, revisao=a.revisao)
    assert s.ler(a.item_id)["nome"] == "Novo"


def test_repor_heranca(base):
    s = ConfiguradorService(base.engine)
    a = s.criar(base.versao, _config(base.peca, vs={"MATERIAL_LATERAIS":{"ref":"PLC2"}}))
    cfg = _config(base.peca, herdar=["MATERIAL_LATERAIS"])
    b = s.atualizar(base.versao, a.item_id, cfg)
    assert a.preco_unitario > b.preco_unitario == s.simular(base.versao, cfg).preco_unitario
    assert "PLC2" not in {x["ref"] for x in b.linhas}


def test_escolher_orcamento(base, monkeypatch, tmp_path):
    p = _pedidos(base, monkeypatch, tmp_path)
    pedido = {"base":{"MATERIAL_LATERAIS":"PLC1"}, "escolhas":{"MATERIAL_LATERAIS":{"ref":"PLC2"}}}
    pedido["token"] = p.responder("cfg_impacto_valueset", pedido)["token"]
    assert p.responder("cfg_valueset", pedido)["vs"]["MATERIAL_LATERAIS"] == "PLC2"
    with pytest.raises(ValueError, match="noutro posto"):
        p.responder("cfg_valueset", pedido)


def test_opcao_led_e_versao(base):
    s = ConfiguradorService(base.engine)
    cfg = _config(base.peca, desenho={"name":"Móvel"}, led_separado={
        "nome":"Opção LED", "codigo":"LED1", "H":2500, "L":1000, "P":600,
        "estrutura":[{"u":"c1","ref":"FER1","qt":2}]})
    sim = s.simular(base.versao, cfg)
    assert _contar(base, OrcamentoItem) == 0
    a = s.criar(base.versao, cfg)
    assert sim.led.preco_unitario == a.led.preco_unitario > 0
    assert a.preco_unitario == s.simular(base.versao, _config(base.peca)).preco_unitario
    b = s.atualizar(base.versao, a.item_id, cfg, revisao=a.revisao)
    assert b.led.item_id == a.led.item_id
    assert _contar(base, OrcamentoItem) == 2
    with Session(base.engine) as db:
        v = OrcamentoRepository(db).duplicar_versao_profunda(base.versao).orcamento_versao_id
        db.commit()
        novo = db.scalar(select(OrcamentoItem.id).where(
            OrcamentoItem.orcamento_versao_id == v, OrcamentoItem.codigo == "R1"))
    c = s.atualizar(v, novo, cfg)
    assert c.led.item_id != b.led.item_id
    assert _contar(base, OrcamentoItem) == 4


def test_precos_divergentes_anulam_ambos(base):
    s = ConfiguradorService(base.engine)
    cfg = _config(base.peca, _previsto={"led":99999}, led_separado={
        "nome":"Opção LED", "codigo":"LED1", "H":2500, "L":1000, "P":600,
        "estrutura":[{"u":"c1","ref":"FER1","qt":2}]})
    with pytest.raises(ValueError, match="mudou desde"):
        s.criar(base.versao, cfg)
    assert _contar(base, OrcamentoItem) == 0


def test_mudanca_de_composicao_sem_mudar_preco_anula_ambos(base):
    from app.services.configurador_service import assinatura_custeio
    s = ConfiguradorService(base.engine)
    cfg = _config(base.peca, led_separado={
        "nome":"Opção LED", "codigo":"LED1", "H":2500, "L":1000, "P":600,
        "estrutura":[{"u":"c1","ref":"FER1","qt":2}]})
    sim = s.simular(base.versao, cfg)
    cfg["_previsto"] = {"movel":float(sim.preco_unitario), "led":float(sim.led.preco_unitario)}
    cfg["_composicao"] = {"movel":assinatura_custeio(sim), "led":assinatura_custeio(sim.led)}
    cfg["led_separado"]["estrutura"] = [{"u":u,"ref":"FER1","qt":1} for u in ("c1","c2")]
    assert s.simular(base.versao, cfg).led.preco_unitario == sim.led.preco_unitario
    with pytest.raises(ValueError, match="composição"):
        s.criar(base.versao, cfg)
    assert _contar(base, OrcamentoItem) == 0
    cfg["led_separado"]["estrutura"] = [{"u":"c1","ref":"FER1","qt":2}]
    criado = s.criar(base.versao, cfg)
    assert _contar(base, OrcamentoItem) == 2
    assert "_composicao" not in s.ler(criado.item_id)
    s.atualizar(base.versao, criado.item_id, cfg, revisao=criado.revisao)
    assert _contar(base, OrcamentoItem) == 2


def test_led_ml_cnc_e_sensores(base):
    from app.models.def_materia_prima import DefMateriaPrima
    from test_configurador_service import _maquina
    _maquina(base, "CNC", "60")
    with Session(base.engine) as db:
        db.add(DefMateriaPrima(ref_le="LED", descricao="Calha", unidade="ML",
                               preco_tabela=10, preco_liquido=10, ativo=True))
        db.commit()
    s = ConfiguradorService(base.engine)
    cfg = _config(base.peca, led_separado={
        "nome":"LED", "codigo":"LED1", "H":2500, "L":1000, "P":600,
        "estrutura":[{"u":"c1","ref":"LED","qt":1,"comp":1500},
                     {"u":"c2","ref":"FER1","qt":2}],
        "operacoes":[{"u":"o1","maquina":"CNC","descricao":"Cavidades","minutos":3,"qt":2}]})
    led = s.simular(base.versao, cfg).led
    assert not led.avisos
    assert float(led.custo_produzido) == pytest.approx(15 + 40 + 6, abs=0.01)


def test_pedido_conserva_interiores():
    from app.services.orcamento_passos_dados_service import pedido_do_rascunho
    dados = {"divisoes":[{"gavetas":3}], "led":True}
    [a] = pedido_do_rascunho({"a":[{"H":2500,"L":1100,"P":600,"proposta3d":dados,"duv":["Confirmar"]}]})
    assert a["proposta3d"] == dados and a["duvidas"] == ["Confirmar"]


def test_textura_pelo_catalogo(base, monkeypatch, tmp_path):
    from PySide6.QtGui import QImage
    from app.models.def_materia_prima import DefMateriaPrima
    from app.services.system_setting_service import SystemSettingService

    pedidos = _pedidos(base, monkeypatch, tmp_path)
    monkeypatch.setattr(SystemSettingService, "obter_valor", lambda *args: str(tmp_path))
    img = QImage(8, 8, QImage.Format.Format_RGB32)
    img.fill(0xffaa99)
    assert img.save(str(tmp_path / "placa.png"))
    with Session(base.engine) as db:
        mp = db.scalar(select(DefMateriaPrima).where(DefMateriaPrima.ref_le == "PLC1"))
        mp.imagem_ficheiro = "placa.png"
        db.commit()
        assert pedidos.responder("cfg_textura", {"ref":"PLC1"}).startswith("data:image/jpeg;base64,")
        original = pedidos.responder("cfg_textura", {"ref":"PLC1"})
        img.fill(0x123456)
        assert img.save(str(tmp_path / "EG_H1307_ST12.jpg"))
        local = pedidos.responder("cfg_textura", {"ref":"PLC1","descricao":"Nogueira (H1307/ST19)"})
        assert local and local != original
        assert pedidos.responder("cfg_textura", {"ref":"PLC1"}) == original
        mp.imagem_ficheiro = "../placa.png"
        db.commit()
        assert pedidos.responder("cfg_textura", {"ref":"PLC1"}) is None


def test_valueset_desatualizado(base):
    s = ConfiguradorService(base.engine)
    with pytest.raises(ValueError, match="mudou"):
        s.criar(base.versao, _config(base.peca, base_vs={"MATERIAL_LATERAIS":"PLC2"}))
    assert _contar(base, OrcamentoItem) == 0


def test_imos_usa_acabamento_exato(base, monkeypatch, tmp_path):
    from PySide6.QtGui import QImage
    from app.models.def_materia_prima import DefMateriaPrima
    from app.services.system_setting_service import SystemSettingService

    pedidos = _pedidos(base, monkeypatch, tmp_path)
    pasta = tmp_path / "Library" / "Info" / "BITMAPS"
    pasta.mkdir(parents=True)
    ivis = tmp_path / "Library" / "IVIS"
    ivis.mkdir()
    monkeypatch.setattr(SystemSettingService, "obter_valor", lambda *args: str(pasta))
    img = QImage(8, 8, QImage.Format.Format_RGB32)
    img.fill(0xffaa99)
    with Session(base.engine) as db:
        mp = db.scalar(select(DefMateriaPrima).where(DefMateriaPrima.ref_le == "PLC1"))
        mp.descricao = "AGL MLM CARVALHO H3395/ST12 19MM"
        db.commit()
    assert img.save(str(ivis / "EG_H33950_ST9.jpg"))
    assert pedidos.responder("cfg_textura", {"ref":"PLC1"}) is None
    assert img.save(str(ivis / "EG_H3395_ST9.jpg"))
    alternativa = pedidos.responder("cfg_textura", {"ref":"PLC1"})
    assert alternativa.startswith("data:image/jpeg;base64,")
    img.fill(0x0000ff)
    assert img.save(str(ivis / "EG_H3395_ST12.jpg"))
    assert pedidos.responder("cfg_textura", {"ref":"PLC1"}) != alternativa
    assert pedidos.responder("cfg_textura", {"ref":"PLC1"}).startswith("data:image/jpeg;base64,")


def test_bibliotecas_separadas_e_copia(base, monkeypatch, tmp_path):
    from app.ui.dialogs.orcamento_passos_dialog import PedidosPassos, PontePassos, QFileDialog
    a = _pedidos(base, monkeypatch, tmp_path)
    b = PedidosPassos(base.engine, base.versao, 8)
    modelo = {"n":"Exemplo","cat":"Roupeiros","m":{"estrutura":[],"root":{}}}
    a.responder("cfg_guardar", {"biblioteca":[modelo]})
    assert b.responder("cfg_inicio", {})["biblioteca"] is None
    alvo = str(tmp_path / "teste.martelo3d")
    monkeypatch.setattr(QFileDialog,"getSaveFileName",lambda *a:(alvo,""))
    monkeypatch.setattr(QFileDialog,"getOpenFileName",lambda *a:(alvo,""))
    assert PontePassos(a)._transferir("modelo_exportar", {"modelo":modelo})
    assert PontePassos(b)._transferir("modelo_importar", {}) == [modelo]
    assert a.responder("cfg_inicio", {})["biblioteca"] == [modelo]


def test_modelo_3d_le_primeira_ativa_sem_gravar(base, monkeypatch, tmp_path):
    from app.models import DefValuesetModelo, DefValuesetModeloLinha

    pedidos = _pedidos(base, monkeypatch, tmp_path)
    antes = pedidos.responder("cfg_inicio", {})["vs"]
    with Session(base.engine) as db:
        modelo = DefValuesetModelo(codigo="TESTE3D", nome="Carvalho", ambito="GLOBAL")
        db.add(modelo)
        db.flush()
        for i, ref in enumerate(["PLC1", "PLC2", "PLC1"]):
            db.add(DefValuesetModeloLinha(
                def_valueset_modelo_id=modelo.id, chave="MATERIAL_LATERAIS",
                codigo_opcao=str(i), nome_opcao=ref, prioridade=i+1,
                ordem=i+1, ref_le=ref, unidade="M2", ativo=i>0,
            ))
        from app.models import DefMaquina, DefOperacao, DefValuesetModeloLinhaOperacao
        maquina = DefMaquina(codigo="CNC_VS", nome="CNC teste")
        db.add(maquina)
        db.flush()
        operacao = DefOperacao(codigo="OP_VS", nome="Operação teste", maquina_id=maquina.id)
        db.add(operacao)
        db.flush()
        terceira = db.scalar(select(DefValuesetModeloLinha).where(
            DefValuesetModeloLinha.def_valueset_modelo_id == modelo.id,
            DefValuesetModeloLinha.prioridade == 3))
        db.add(DefValuesetModeloLinhaOperacao(def_valueset_modelo_linha_id=terceira.id,
            def_operacao_id=operacao.id, ordem=1, acao="ADICIONAR", metodo_calculo="TEMPO",
            regra_calculo="POR_PECA", quantidade_base=1, tempo_por_unidade_minutos=0.5,
            unidade_tempo="PECA", obrigatorio=True, ativo=True))
        db.commit()
        mid = modelo.id
    assert pedidos.responder("cfg_modelo_vs", {"id":mid})["refs"] == {"MATERIAL_LATERAIS":"PLC2"}
    assert pedidos.responder("cfg_inicio", {})["vs"] == antes
    chave = "MATERIAL_LATERAIS"
    grupo = pedidos.responder("cfg_modelo_vs", {"id":mid})["grupos"][chave]
    assert [l["p"] for l in grupo] == [2,3]
    from app.models import OrcamentoItemValuesetLinha
    from test_configurador_traducao import _config
    cfg = _config(base.peca, vs={chave:{"ref":"PLC2", "grupo":grupo}}, desenho={"name":"teste"})
    servico = ConfiguradorService(base.engine)
    resultado = servico.criar(base.versao, cfg)
    with Session(base.engine) as db:
        opcoes = db.scalars(select(OrcamentoItemValuesetLinha).where(
            OrcamentoItemValuesetLinha.orcamento_item_id == resultado.item_id)).all()
        assert {(l.prioridade,l.ref_le) for l in opcoes} >= {(2,"PLC2"), (3,"PLC1")}
        from app.models import OrcamentoItemValuesetLinhaOperacao as Op
        terceira = next(l for l in opcoes if l.chave == chave and l.prioridade == 3)
        operacoes = db.scalars(select(Op).where(Op.orcamento_item_valueset_linha_id == terceira.id)).all()
        assert len(operacoes) == 1 and operacoes[0].tempo_por_unidade_minutos == 0.5
    assert pedidos.responder("cfg_inicio", {})["vs"] == antes
    for _ in range(2):
        pedido = {"escolhas": {chave: {"ref": "PLC2", "grupo": grupo}},
                  "base": pedidos.responder("cfg_inicio", {})["vs"]}
        pedido["token"] = pedidos.responder("cfg_impacto_valueset", pedido)["token"]
        resposta = pedidos.responder("cfg_valueset", pedido)
        assert {(l["p"], l["ref"]) for l in resposta["vs_prioridades"][chave]} >= {(2,"PLC2"),(3,"PLC1")}
    with pytest.raises(ValueError, match="indisponível"):
        pedidos.responder("cfg_modelo_vs", {"id":-1})

    # O seletor Qt usa a mesma sessão SQLite. Executar a leitura nesta thread
    # evita criar outra ligação à base em memória.
    import json
    from types import SimpleNamespace
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication
    from app.ui.dialogs import importar_valueset_modelo_dialog as seletor
    from app.ui.dialogs import orcamento_passos_dialog as janela

    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(seletor, "SessionLocal", janela.SessionLocal)
    ponte = janela.PontePassos(pedidos)
    ponte._fila = SimpleNamespace(start=lambda tarefa: tarefa.run())
    respostas = []
    ponte.resposta.connect(lambda _, texto: respostas.append(json.loads(texto)))

    def escolher():
        dlg = app.activeModalWidget()
        try:
            dlg.tabs.setCurrentIndex(1)
            dlg._selecionar_da_aba("global", 0)
        finally:
            if dlg.isVisible():
                dlg.reject()

    QTimer.singleShot(0, escolher)
    ponte.pedir(1, "cfg_escolher_vs", "{}")
    assert respostas[0]["ok"]["refs"] == {"MATERIAL_LATERAIS": "PLC2"}
    QTimer.singleShot(0, lambda: app.activeModalWidget().reject())
    ponte.pedir(2, "cfg_escolher_vs", "{}")
    assert respostas[1] == {"ok": None}
    assert pedidos.responder("cfg_inicio", {})["vs"] == antes


def test_continuar_pedido_sem_duplicar(base, monkeypatch, tmp_path):
    p = _pedidos(base, monkeypatch, tmp_path)
    with Session(base.engine) as db:
        item = OrcamentoItem(orcamento_versao_id=base.versao, ordem=1, codigo="RP_01",
                             item="Piso 1", tipo_item="OUTRO", altura=2500, largura=1000,
                             profundidade=600, quantidade=1, preco_unitario=0, unidade="un")
        db.add(item)
        db.commit()
        mid = item.id
    assert p.responder("inicio", {})["artigos3d"][0]["id"] == mid
    it = p.responder("cfg_inicio", {})["itens"][0]
    assert it["editavel"] and it["revisao"].startswith("pedido-")
    cfg = _config(base.peca, item_base=mid, descricao="Sugerida", desenho={"name":"RP_01"})
    antes = p.responder("cfg_simular", {"config":cfg})
    cfg["_composicao"] = {"movel": antes["composicao"]}
    assert _contar(base, OrcamentoItemConfiguracao) == 0
    assert _contar(base, OrcamentoItem) == 1
    r = p.responder("cfg_atualizar", {"item_id":mid, "config":cfg, "revisao":it["revisao"]})
    assert r["preco"] == antes["preco"] > 0
    assert _contar(base, OrcamentoItem) == 1
    with Session(base.engine) as db:
        item = db.get(OrcamentoItem,mid)
        assert (item.codigo,item.item,item.tipo_item,item.descricao)==("RP_01","Piso 1","OUTRO","Sugerida")
    with pytest.raises(ValueError):
        p.responder("cfg_atualizar", {"item_id":mid, "config":cfg, "revisao":it["revisao"]})


def test_edicao_local_isolada(base,monkeypatch,tmp_path):
    from app.models import DefMateriaPrima
    from app.ui.dialogs import orcamento_passos_dialog as janela
    from app.ui.helpers import valueset_combo_helper
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QTimer
    from decimal import Decimal
    app = QApplication.instance() or QApplication([])
    p = _pedidos(base,monkeypatch,tmp_path)
    monkeypatch.setattr(valueset_combo_helper, "_opcoes_da_base", lambda t:[])
    ponte=janela.PontePassos(p)
    QTimer.singleShot(0,lambda:app.activeModalWidget().accept())
    local=ponte._linha_local({"chave":"MATERIAL_LATERAIS","ref":"PLC2","destino":"Teste"})
    import json
    local=json.loads(json.dumps(local,default=str))
    local.update(preco_tabela="33",preco_liquido="33",descricao_no_orcamento="Especial")
    s=ConfiguradorService(base.engine)
    cfg=_config(base.peca,vs={"MATERIAL_LATERAIS":{"ref":"PLC2","local":local}})
    sim=s.simular(base.versao,cfg)
    criado=s.criar(base.versao,cfg)
    assert criado.preco_unitario==sim.preco_unitario
    assert any(l["ref"]=="PLC2" and l["preco"]==33 for l in criado.linhas)
    with Session(base.engine) as db:
        assert db.scalar(select(DefMateriaPrima.preco_liquido).where(DefMateriaPrima.ref_le=="PLC2"))==Decimal("12")
    assert p.responder("cfg_inicio",{})["vs"]["MATERIAL_LATERAIS"]=="PLC1"
    alteracao = {"ref":"PLC1", "local":{"ref_le":"PLC1","preco_liquido":"17","preco_tabela":"17"}}
    pedido = {"base": {"MATERIAL_LATERAIS": "PLC1"}, "escolhas": {"MATERIAL_LATERAIS": alteracao}}
    pedido["token"] = p.responder("cfg_impacto_valueset", pedido)["token"]
    p.responder("cfg_valueset", pedido)
    herdar = _config(base.peca,item_base=criado.item_id,herdar=["MATERIAL_LATERAIS"])
    sim = s.simular(base.versao,herdar)
    assert any(l["ref"]=="PLC1" and l["preco"]==17 for l in sim.linhas)
    gravado = s.atualizar(base.versao,criado.item_id,herdar,revisao=criado.revisao)
    assert gravado.preco_unitario==sim.preco_unitario


def test_identificar_decorativos_por_marca():
    from types import SimpleNamespace
    from app.services.orcamento_passos_dados_service import texturas_imos
    for desc,nome in [("B3002/MA","IN_B3002"),("FINSA 01Q","FI_01Q"),("Polyrey M143","PY_M143"),
                      ("Polyrey 5208","PY_5208"),("Polyrey ZE2A","PY_ZE2A"),
                      ("SONAE F2318","IN_F2318"),("H3395/ST12","EG_H3395_ST12")]:
        assert texturas_imos(SimpleNamespace(descricao=desc,nome_imos=""))==[nome]


def test_remover_so_pedido_sem_custeio(base, monkeypatch, tmp_path):
    p=_pedidos(base,monkeypatch,tmp_path)
    with Session(base.engine) as db:
        item=OrcamentoItem(orcamento_versao_id=base.versao,ordem=1,codigo="R0",
                           item="Teste",quantidade=1,preco_unitario=0)
        db.add(item)
        db.commit()
        mid=item.id
    assert p.responder("cfg_remover_pedido", {"id":mid})
    assert _contar(base,OrcamentoItem)==0
    a=ConfiguradorService(base.engine).criar(base.versao,_config(base.peca))
    with pytest.raises(ValueError):
        p.responder("cfg_remover_pedido", {"id":a.item_id})
    assert _contar(base,OrcamentoItem)==1


def test_protecao_manual_apos_copia_e_confirmacao_desatualizada(base, monkeypatch, tmp_path):
    from app.services.configurador_service import ItemAlteradoNoCusteio
    from app.models.orcamento_item_custeio_linha import OrcamentoItemCusteioLinha as Linha
    from app.models.orcamento_item_valueset_linha import OrcamentoItemValuesetLinha as VS
    servico = ConfiguradorService(base.engine)
    cfg = _config(base.peca, desenho={"name":"RP_01"})
    a = servico.criar(base.versao, cfg)
    ponte = _pedidos(base, monkeypatch, tmp_path)
    assert not ponte.responder("cfg_inicio", {})["itens"][0]["protegido"]
    nome = "AGL MLM POLYREY CINZA G077/SILK_19MM"
    with Session(base.engine) as db:
        material = db.scalar(select(VS).where(VS.orcamento_item_id == a.item_id))
        material.nome_opcao = material.descricao_no_orcamento = nome
        material.origem_dados = "EDITADO_LOCALMENTE"
        db.commit()
    assert ponte.responder("cfg_inicio", {})["itens"][0]["protegido"]
    dados = {"config":cfg, "item_id":a.item_id, "revisao":a.revisao}
    resposta = ponte.responder("cfg_atualizar", dados)
    assert resposta["alterado"] and resposta["estado"]
    with Session(base.engine) as db:
        p = db.scalar(select(Linha).where(Linha.orcamento_item_id == a.item_id, Linha.tipo_linha=="PECA"))
        p.excluir_mp = True
        db.commit()
        v = OrcamentoRepository(db).duplicar_versao_profunda(base.versao).orcamento_versao_id
        db.commit()
        novo = db.scalar(select(OrcamentoItem).where(OrcamentoItem.orcamento_versao_id == v))
        novo_id = novo.id
        assert novo.preco_unitario == db.get(OrcamentoItem, a.item_id).preco_unitario
        assert db.scalar(select(VS.nome_opcao).where(VS.orcamento_item_id == novo_id)) == nome
        assert db.scalar(select(Linha.id).where(Linha.orcamento_item_id == novo_id, Linha.excluir_mp.is_(True)))
    with pytest.raises(ItemAlteradoNoCusteio):
        servico.atualizar(v, novo_id, cfg)
    dados["forcar"] = True
    cfg["_confirmado"] = resposta["estado"]
    with pytest.raises(ValueError, match="mudou"):
        ponte.responder("cfg_atualizar", dados)
    cfg["_confirmado"] = ponte.responder("cfg_atualizar", {**dados,"forcar":False})["estado"]
    assert ponte.responder("cfg_atualizar", dados)["alterado"]
    with Session(base.engine) as db:
        assert db.scalar(select(Linha.id).where(Linha.orcamento_item_id == a.item_id, Linha.excluir_mp.is_(True)))


def test_editar_descricao_atualiza_opcao_sem_mudar_referencia(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from PySide6.QtTest import QTest
    from app.ui.dialogs.orcamento_valueset_linha_dialog import OrcamentoValuesetLinhaDialog
    from app.ui.dialogs.orcamento_item_valueset_linha_dialog import OrcamentoItemValuesetLinhaDialog
    app = QApplication.instance() or QApplication([])
    for classe in (OrcamentoValuesetLinhaDialog, OrcamentoItemValuesetLinhaDialog):
        dlg = classe()
        dlg.ref_le_input.setText("PLC1")
        dlg.nome_opcao_input.setText("EGGER")
        QTest.keyClicks(dlg.descricao_no_orcamento_input, "POLYREY CINZA G077/SILK_19MM")
        assert dlg.nome_opcao_input.text() == "POLYREY CINZA G077/SILK_19MM"
        assert dlg.ref_le_input.text() == "PLC1"
        dlg.deleteLater()
    app.processEvents()


def test_legado_sem_assinatura_e_led_editado_protegidos(base, monkeypatch, tmp_path):
    import json
    from app.models.orcamento_item_custeio_linha import OrcamentoItemCusteioLinha as Linha
    from app.services.configurador_service import ItemAlteradoNoCusteio
    servico = ConfiguradorService(base.engine)
    cfg = _config(base.peca, desenho={"name":"RP"}, led_separado={
        "nome":"Opção LED", "codigo":"LED1", "H":2500, "L":1000, "P":600,
        "estrutura":[{"u":"c1","ref":"FER1","qt":2}]})
    a = servico.criar(base.versao, cfg)
    ponte = _pedidos(base, monkeypatch, tmp_path)
    with Session(base.engine) as db:
        linha = db.scalar(select(Linha).where(Linha.orcamento_item_id == a.led.item_id,
                                               Linha.ref_le=="FER1"))
        linha.observacoes = "Linha revista"
        db.commit()
    with pytest.raises(ItemAlteradoNoCusteio):
        servico.atualizar(base.versao, a.item_id, cfg, revisao=a.revisao)
    with Session(base.engine) as db:
        reg = db.scalar(select(OrcamentoItemConfiguracao).where(
            OrcamentoItemConfiguracao.orcamento_item_id == a.item_id))
        dados = json.loads(reg.config_json)
        dados.pop("_estado")
        reg.config_json = json.dumps(dados)
        db.commit()
    itens = ponte.responder("cfg_inicio", {})["itens"]
    assert "anterior" in next(i for i in itens if i["id"] == a.item_id)["protegido"]
    with pytest.raises(ItemAlteradoNoCusteio):
        servico.atualizar(base.versao, a.item_id, cfg, revisao=a.revisao)


def test_seletiva_preserva_ferragem_operacao_e_versao(base):
    from app.services.configurador_service import ItemAlteradoNoCusteio
    from app.services.orcamento_passos_service import _Montagem
    from test_configurador_service import _maquina
    _maquina(base)
    s = ConfiguradorService(base.engine)
    cfg = _config(base.peca, desenho={"name":"teste"})
    a = s.criar(base.versao, cfg)
    with Session(base.engine) as db:
        motor = _Montagem(db,base.versao)
        motor._peca(a.item_id, {"ref":"FER1","u":"manual","qt":2})
        motor._operacao(a.item_id, {"u":"o1","descricao":"Extra","maquina":"MANUAL","minutos":20,"qt":1})
        motor._acabar(a.item_id,{})
        db.commit()
    cfg["item_base"]=a.item_id
    cfg["estrutura"][0]["comp"]=1100
    sim, plano, n = s.seletiva(base.versao,a.item_id,cfg,a.revisao)
    assert n==1 and s.ler(a.item_id)["estrutura"][0]["comp"]=="HM"
    assert any(l["ref"]=="FER1" and l["qt"]==2 for l in sim.linhas)
    assert any(l["minutos"]==20 for l in sim.linhas)
    b,_,_ = s.seletiva(base.versao,a.item_id,cfg,a.revisao,confirmar=plano)
    assert b.preco_unitario==sim.preco_unitario
    assert any(l["u"]=="e1" and l["c"]==1100 for l in b.linhas)
    with pytest.raises(ItemAlteradoNoCusteio):
        s.atualizar(base.versao,a.item_id,cfg,revisao=b.revisao)
    with Session(base.engine) as db:
        v=OrcamentoRepository(db).duplicar_versao_profunda(base.versao).orcamento_versao_id
        db.commit()
        novo=db.scalar(select(OrcamentoItem.id).where(OrcamentoItem.orcamento_versao_id==v))
    cfg["item_base"]=novo
    cfg["estrutura"][0]["comp"]=1200
    sim,plano,n=s.seletiva(v,novo,cfg,b.revisao)
    assert n==1
    s.seletiva(v,novo,cfg,b.revisao,confirmar=plano)
    assert s.ler(a.item_id)["estrutura"][0]["comp"]==1100
    assert s.ler(novo)["estrutura"][0]["comp"]==1200
    cfg["estrutura"].clear()
    with pytest.raises(ValueError,match="removidas"):
        s.seletiva(v,novo,cfg,s.ler(novo,com_marca=True)["_revisao"])


def test_duplicar_por_configurador_mantem_janela(base,monkeypatch,tmp_path):
    p=_pedidos(base,monkeypatch,tmp_path)
    ConfiguradorService(base.engine).criar(base.versao,_config(base.peca))
    nova=p.responder("cfg_duplicar_versao",{})
    assert nova["id"]!=p.versao_id==base.versao
    assert nova["codigo"].endswith("_02")
    assert _contar(base,OrcamentoItem)==2


def test_seletiva_recusa_troca_de_pecas_e_edicao_concorrente(base):
    from app.models.orcamento_item_custeio_linha import OrcamentoItemCusteioLinha as Linha

    s = ConfiguradorService(base.engine)
    cfg = _config(base.peca, desenho={"estrutura": [{"id": "p1"}, {"id": "p2"}]})
    a = s.criar(base.versao, cfg)
    cfg["item_base"] = a.item_id
    cfg["estrutura"][0]["comp"] = 1100
    cfg["desenho"]["estrutura"].reverse()
    with pytest.raises(ValueError, match="identidade"):
        s.seletiva(base.versao, a.item_id, cfg, a.revisao)
    cfg["desenho"]["estrutura"].reverse()
    _, plano, _ = s.seletiva(base.versao, a.item_id, cfg, a.revisao)
    with Session(base.engine) as db:
        linha = db.scalar(select(Linha).where(Linha.orcamento_item_id == a.item_id,
                                                Linha.linha_pai_id.is_(None), Linha.comp == "HM"))
        linha.comp = "1105"
        db.commit()
    with pytest.raises(ValueError, match="custeio mudou"):
        s.seletiva(base.versao, a.item_id, cfg, a.revisao, confirmar=plano)
    with pytest.raises(ValueError, match="editada manualmente"):
        s.seletiva(base.versao, a.item_id, cfg, a.revisao)
    assert s.ler(a.item_id)["estrutura"][0]["comp"] == "HM"


@pytest.mark.parametrize("estado", ["Enviado", "Adjudicado", "Concluído", "Cancelado"])
def test_estado_bloqueia_3d_mesmo_apos_abrir(base, monkeypatch, tmp_path, estado):
    from app.models import OrcamentoVersao
    s = ConfiguradorService(base.engine)
    cfg = _config(base.peca, desenho={"name": "RP_07"})
    a = s.criar(base.versao, cfg)
    ponte = _pedidos(base, monkeypatch, tmp_path)
    assert not ponte.responder("cfg_inicio", {})["bloqueio"]
    with Session(base.engine) as db:
        db.get(OrcamentoVersao, base.versao).estado = estado
        db.commit()
    dados = ponte.responder("cfg_inicio", {})
    assert estado in dados["bloqueio"]
    assert all(i["protegido"] for i in dados["itens"])
    antes = s.ler(a.item_id, com_marca=True)
    s.simular(base.versao, cfg)
    for gravar in (
        lambda: s.criar(base.versao, cfg),
        lambda: s.atualizar(base.versao, a.item_id, cfg, revisao=a.revisao, forcar=True),
        lambda: s.seletiva(base.versao, a.item_id, cfg, a.revisao, confirmar={"estado":"x"}),
        lambda: s.guardar(a.item_id, {}),
        lambda: s.passos.gravar_valueset_orcamento(base.versao, {"X": {}}),
        lambda: ponte.responder("cfg_remover_pedido", {"id": a.item_id}),
    ):
        with pytest.raises(ValueError, match="Gravação bloqueada"):
            gravar()
    assert s.ler(a.item_id, com_marca=True) == antes
    assert len(ponte.responder("cfg_inicio", {})["itens"]) == 1
    # «Desbloquear para corrigir»: a mesma janela passa a poder gravar nesta versao, sem mudar o estado
    from app.services import orcamento_passos_service
    from app.models import Orcamento, User
    with Session(base.engine) as db:  # outro utilizador criou o orcamento: nao desbloqueia
        outro = User(username="outro", nome="Outro", email="o@x.pt", password_hash="x", role="user")
        db.add(outro); db.flush()
        orc = db.get(OrcamentoVersao, base.versao).orcamento
        dono_antes, orc.created_by_id = orc.created_by_id, outro.id
        db.commit()
    with pytest.raises(ValueError, match="Outro"):
        ponte.responder("cfg_desbloquear", {})
    assert base.versao not in orcamento_passos_service.DESBLOQUEADAS
    with Session(base.engine) as db:
        db.get(OrcamentoVersao, base.versao).orcamento.created_by_id = dono_antes
        db.commit()
    try:
        assert ponte.responder("cfg_desbloquear", {}) == {"bloqueio": ""}
        assert not ponte.responder("cfg_inicio", {})["bloqueio"]
        with pytest.raises(ValueError, match="O custeio mudou"):  # ja nao e o bloqueio que trava
            s.atualizar(base.versao, a.item_id, cfg, revisao=a.revisao, forcar=True)
    finally:
        orcamento_passos_service.DESBLOQUEADAS.discard(base.versao)
    assert estado in ponte.responder("cfg_inicio", {})["bloqueio"]

@pytest.mark.parametrize("alvo", ["móvel", "LED", "manual LED", "marca LED", "bloqueio", "enviada"])
@pytest.mark.parametrize("modo", ["seletiva", "completa", "preços"])
def test_conflito_entre_previa_e_confirmacao_preserva_conjunto(base, alvo, modo):
    from app.models import DefPeca, OrcamentoVersao, OrcamentoValuesetLinha, OrcamentoItemCusteioLinha as Linha

    servico = ConfiguradorService(base.engine)
    cfg = _config(base.peca, desenho={"name": "Teste"}, led_separado={
        "nome": "LED teste", "codigo": "LED1", "H": 2500, "L": 1000, "P": 600,
        "estrutura": [{"u": "c1", "ref": "FER1", "qt": 2}]})
    if modo == "preços":
        with Session(base.engine) as db:
            vs = db.scalar(select(OrcamentoValuesetLinha))
            vs.coresp_orla_0_4 = "ORL1"
            vs.preco_orla_0_4_m2 = 1
            db.commit()
    a = servico.criar(base.versao, cfg)
    cfg["item_base"] = a.item_id
    args = (base.versao, a.item_id, cfg, a.revisao)
    if modo == "preços":
        with Session(base.engine) as db:
            db.get(DefPeca, base.peca).orla_c1 = 1
            db.commit()
        chave = servico.precos_linhas(*args, componentes=True)["linhas"][0]["chave"]
        plano = servico.precos_linhas(*args, [chave], componentes=True)
    else:
        cfg["estrutura"][0]["comp"] = 1100
        if modo == "seletiva":
            _, plano, _ = servico.seletiva(*args)
        else:
            servico.simular(base.versao, cfg)

    # Segundo posto, com uma ligação própria, enquanto a prévia continua aberta.
    with Session(base.engine) as outro:
        if alvo == "bloqueio":
            outro.get(OrcamentoVersao, base.versao).is_locked = True
        elif alvo == "enviada":
            outro.get(OrcamentoVersao, base.versao).estado = "Enviado"
        elif alvo == "manual LED":
            outro.get(OrcamentoItem, a.led.item_id).preco_manual = True
        else:
            item = a.item_id if alvo == "móvel" else a.led.item_id
            linha = outro.scalar(select(Linha).where(Linha.orcamento_item_id == item,
                                                      Linha.ativo.is_(True)))
            if alvo == "marca LED":
                linha.override_manual = True
            else:
                linha.observacoes = "Revisto no segundo posto"
        outro.commit()

    def retrato():
        with Session(base.engine) as db:
            return [db.execute(select(t.__table__).order_by(t.id)).all()
                    for t in (OrcamentoItem, Linha, OrcamentoItemConfiguracao)]

    antes = retrato()
    with pytest.raises(ValueError, match="bloqueada|mudou|alterado no custeio"):
        if modo == "seletiva":
            servico.seletiva(*args, confirmar=plano)
        elif modo == "preços":
            servico.precos_linhas(*args, [chave], plano, componentes=True)
        else:
            servico.atualizar(*args[:3], revisao=a.revisao)
    assert retrato() == antes


def test_simular_material_atual_do_item_sem_alterar_desenho_nem_orcamento(base, monkeypatch, tmp_path):
    from app.services.orcamento_passos_service import _Edicao

    servico = ConfiguradorService(base.engine)
    ponte = _pedidos(base, monkeypatch, tmp_path)
    cfg = _config(base.peca, desenho={"name": "Teste", "vsChaves": {}})
    a = servico.criar(base.versao, cfg)
    b = servico.criar(base.versao, dict(cfg, codigo="R2", nome="R2"))
    chave = "MATERIAL_LATERAIS"
    with Session(base.engine) as db:
        _Edicao(db, base.versao)._material_do_item(a.item_id, chave, {"ref": "PLC2"})
        db.commit()

    inicio = ponte.responder("cfg_inicio", {})
    itens = {i["id"]: i for i in inicio["itens"]}
    assert itens[a.item_id]["vs"][chave] == "PLC2"
    assert itens[a.item_id]["protegido"]
    assert inicio["vs"][chave] == "PLC1" and chave not in itens[b.item_id]["vs"]
    for item, esperado in ((a, "PLC2"), (b, "PLC1")):
        vs = {k: {"ref": ref} for k, ref in itens[item.item_id]["vs"].items()}
        proposta = dict(cfg, item_base=item.item_id, vs=vs, base_vs=inicio["vs"],
                        herdar=[k for k in inicio["vs"] if k not in vs])
        sim = ponte.responder("cfg_simular", {"config": proposta})
        assert {l["ref"] for l in sim["linhas"] if l["tipo"] == "PECA"} == {esperado}
    depois = ponte.responder("cfg_inicio", {})
    assert depois["vs"] == inicio["vs"]
    assert depois["itens"] == inicio["itens"]
    assert servico.ler(a.item_id)["desenho"]["vsChaves"] == {}

def test_impacto_valueset_orcamento_completo(base, monkeypatch, tmp_path):
    from app.models import (OrcamentoItemCusteioLinha, OrcamentoItemValuesetLinha,
                            OrcamentoValuesetLinha, OrcamentoVersao)
    from test_orcamento_passos import _artigo
    p = _pedidos(base, monkeypatch, tmp_path)
    s = p.configurador
    ch = "MATERIAL_LATERAIS"
    cfg = _config(base.peca, desenho={"name": "Artigo"}, qt=3, herdar=[ch])
    a = s.criar(base.versao, dict(cfg, led_separado={
        "nome": "LED teste", "codigo": "LED1", "H": 2500, "L": 1000, "P": 600,
        "estrutura": [{"u": "c1", "ref": "FER1", "qt": 2}]}))
    b = s.criar(base.versao, dict(cfg, nome="B", codigo="B", herdar=[], vs={ch: {"ref": "PLC1"}}))
    c = s.criar(base.versao, dict(cfg, nome="C", codigo="C"))
    d = p.servico.criar(base.versao, dict(_artigo(base), codigo="D"))
    with Session(base.engine) as db:
        db.scalar(select(OrcamentoItemCusteioLinha).filter_by(orcamento_item_id=c.item_id)).observacoes = "Manual"
        db.commit()

    def retrato(incluir_vs=True):
        tabelas = [OrcamentoItem, OrcamentoItemConfiguracao, OrcamentoItemCusteioLinha,
                   OrcamentoItemValuesetLinha, OrcamentoVersao]
        if incluir_vs:
            tabelas.append(OrcamentoValuesetLinha)
        with Session(base.engine) as db:
            return [db.execute(select(t.__table__).order_by(t.id)).all() for t in tabelas]

    pedido = {"base": {ch: "PLC1"}, "escolhas": {ch: {"ref": "PLC2"}}}
    inicial = retrato()
    with pytest.raises(ValueError, match="Simule"):
        p.responder("cfg_valueset", pedido)
    previa = p.responder("cfg_impacto_valueset", pedido)
    assert retrato() == inicial
    linhas = {l["id"]: l for l in previa["linhas"]}
    assert len(linhas) == len(previa["linhas"]) == 5
    assert "próprias" in linhas[b.item_id]["motivo"]
    assert "protegido" in linhas[c.item_id]["motivo"]
    assert "Sem desenho" in linhas[d.item_id]["motivo"]
    led = linhas[a.led.item_id]["valores"]
    assert led[0] == led[1] and led[2] == led[3]
    assert any("PLC1 → PLC2" in r for r in linhas[a.item_id]["referencias"])
    movel = linhas[a.item_id]["valores"]
    assert movel[0] == pytest.approx(float(a.custo_produzido * 3), abs=0.0051)
    assert movel[1] != movel[0] and movel[2] != movel[3]
    assert previa["totais"] == pytest.approx([x+y for x, y in zip(led, movel)])
    pedido["token"] = previa["token"]
    with pytest.raises(ValueError, match="mudaram"):
        p.responder("cfg_valueset", dict(pedido, escolhas={ch: {"ref": "PLC1"}}))
    with Session(base.engine) as db:
        db.scalar(select(OrcamentoItemCusteioLinha).filter_by(orcamento_item_id=c.item_id)).observacoes = "Outra edição"
        db.commit()
    with pytest.raises(ValueError, match="mudaram"):
        p.responder("cfg_valueset", pedido)
    antes = retrato(False)
    pedido["token"] = p.responder("cfg_impacto_valueset", pedido)["token"]
    assert p.responder("cfg_valueset", pedido)["vs"][ch] == "PLC2"
    assert retrato(False) == antes


@pytest.mark.parametrize("estado", ["Enviado", "bloqueado", "anterior", "reservado"])
def test_impacto_valueset_recusa_versoes_fora_de_trabalho(base, monkeypatch, tmp_path, estado):
    from app.models import OrcamentoVersao
    p = _pedidos(base, monkeypatch, tmp_path)
    with Session(base.engine) as db:
        v = db.get(OrcamentoVersao, base.versao)
        if estado == "anterior":
            OrcamentoRepository(db).duplicar_versao_profunda(base.versao)
        elif estado == "bloqueado":
            v.is_locked = True
        elif estado == "reservado":
            v.codigo_versao = "261239_01"
        else:
            v.estado = estado
        db.commit()
    with pytest.raises(ValueError, match="bloqueada|anterior|reservado"):
        p.responder("cfg_impacto_valueset", {"base": {"MATERIAL_LATERAIS": "PLC1"},
                    "escolhas": {"MATERIAL_LATERAIS": {"ref": "PLC2"}}})

def test_impacto_prioridade_secundaria_sem_mudar_p1(base, monkeypatch, tmp_path):
    from app.models import OrcamentoValuesetLinha
    p = _pedidos(base, monkeypatch, tmp_path)
    chave = "FERRAGEM_UNIOES"
    with Session(base.engine) as db:
        db.add(OrcamentoValuesetLinha(orcamento_versao_id=base.versao, chave=chave,
            codigo_opcao="CAV", nome_opcao="Cavilha", prioridade=1, ordem=1,
            padrao=True, ref_le="FER145", ativo=True))
        db.commit()
    pedido = {"base": {chave: "FER145"}, "escolhas": {chave: {"ref": "FER145", "parafuso": "FER1"}}}
    previa = p.responder("cfg_impacto_valueset", pedido)
    assert previa["linhas"] == []
    assert previa["alteracoes"] == [{"chave": chave, "antes": "P1 FER145", "depois": "P1 FER145 / P2 FER1", "local": False}]
    with Session(base.engine) as db:
        assert not db.scalar(select(OrcamentoValuesetLinha).filter_by(chave=chave, prioridade=2))
    resposta = p.responder("cfg_valueset", dict(pedido, token=previa["token"]))
    assert resposta["vs"][chave] == "FER145"
    assert resposta["vs_prioridades"][chave][1]["ref"] == "FER1"

def test_impacto_edicao_local_mesma_referencia_e_conflito_p2(base, monkeypatch, tmp_path):
    from app.models import OrcamentoValuesetLinha
    p = _pedidos(base, monkeypatch, tmp_path)
    chave = "MATERIAL_LATERAIS"
    p.configurador.criar(base.versao, _config(base.peca, desenho={"name": "Teste"}, herdar=[chave]))
    with Session(base.engine) as db:
        linha = db.scalar(select(OrcamentoValuesetLinha).filter_by(chave=chave))
        novo = str(linha.preco_liquido * 2)
    pedido = {"base": {chave: "PLC1"}, "escolhas": {chave: {"ref": "PLC1", "local": {
        "ref_le": "PLC1", "preco_tabela": novo, "preco_liquido": novo}}}}
    previa = p.responder("cfg_impacto_valueset", pedido)
    assert previa["alteracoes"][0]["local"] is True
    assert previa["totais"][1] > previa["totais"][0]
    assert previa["linhas"][0]["referencias"] == []
    with Session(base.engine) as db:
        db.add(OrcamentoValuesetLinha(orcamento_versao_id=base.versao, chave=chave,
            codigo_opcao="OUTRA", nome_opcao="Outra", prioridade=2, ordem=2,
            padrao=False, ref_le="PLC2", ativo=True))
        db.commit()
    with pytest.raises(ValueError, match="mudaram"):
        p.responder("cfg_valueset", dict(pedido, token=previa["token"]))
    with Session(base.engine) as db:
        linha = db.scalar(select(OrcamentoValuesetLinha).filter_by(chave=chave, prioridade=1))
        assert str(linha.preco_liquido) != novo


def test_impacto_falha_parcial_nao_conta_como_zero(base, monkeypatch, tmp_path):
    p = _pedidos(base, monkeypatch, tmp_path)
    chave = "MATERIAL_LATERAIS"
    cfg = _config(base.peca, desenho={"name": "Teste"}, herdar=[chave])
    primeiro = p.configurador.criar(base.versao, cfg)
    segundo = p.configurador.criar(base.versao, dict(cfg, codigo="R2", nome="R2"))
    original = p.configurador._montar

    def falhar(versao, config, **kwargs):
        if kwargs["item_id"] == primeiro.item_id and config["base_vs"][chave] == "PLC2":
            raise ValueError("Referência indisponível")
        return original(versao, config, **kwargs)

    monkeypatch.setattr(p.configurador, "_montar", falhar)
    pedido = {"base": {chave: "PLC1"}, "escolhas": {chave: {"ref": "PLC2"}}}
    previa = p.responder("cfg_impacto_valueset", pedido)
    linhas = {l["id"]: l for l in previa["linhas"]}
    assert "Referência indisponível" in linhas[primeiro.item_id]["motivo"]
    assert "valores" not in linhas[primeiro.item_id]
    assert previa["totais"] == linhas[segundo.item_id]["valores"]
    assert p.responder("cfg_inicio", {})["vs"][chave] == "PLC1"


def test_comprimento_perfil_rodape_na_composicao_sem_alterar_grampas():
    from types import SimpleNamespace
    from unittest.mock import Mock
    from app.services.orcamento_passos_service import _Montagem

    motor = Mock()
    motor.avisos = []
    motor.custeio.adicionar_pecas_da_biblioteca.return_value.avisos = []
    pai = SimpleNamespace(id=1, codigo="RODAPE_PVC/ALUM+GRAMPAS", tipo_linha="PECA_COMPOSTA",
                          linha_pai_id=None, unidade="UN")
    perfil = SimpleNamespace(id=2, codigo="RODAPE_PVC/ALUM", unidade="ML",
                             linha_pai_id=1, chave_valueset="FERRAGEM_RODAPE_PVC_ALUM")
    grampas = SimpleNamespace(id=3, codigo="GRAMPAS", unidade="UND", linha_pai_id=1)
    motor._numerar.return_value = [pai, perfil, grampas]
    dados = {"peca_id": 41, "u": "c1", "comp": 576, "qt": 1}
    _Montagem._peca(motor, 1, dados)
    assert motor._medidas.call_count == 2
    motor._medidas.assert_called_with(perfil, {"comp": 576})
    motor._medidas.reset_mock()
    motor._numerar.return_value = [pai, perfil, grampas, perfil]
    _Montagem._peca(motor, 1, dados)
    motor._medidas.assert_called_once_with(pai, dados)
    assert any("perfil" in aviso for aviso in motor.avisos)


def test_fechar_o_configurador_usa_um_atributo_que_existe():
    # 29-12: o done() lia self.versao_id, que so existe na ponte; a janela nao fechava.
    import inspect
    from app.ui.dialogs.orcamento_passos_dialog import OrcamentoPassosDialog

    fonte = inspect.getsource(OrcamentoPassosDialog.done)
    assert "self.orcamento_versao_id" in fonte and "self.versao_id" not in fonte
