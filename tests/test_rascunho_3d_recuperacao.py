"""Recuperação do rascunho local do configurador 3D («Gravar dados e 3D»).

Tudo em SQLite temporário e numa pasta de ensaio: nenhum rascunho verdadeiro é tocado.
"""
import json
import os

import pytest

from app.models import OrcamentoItem, OrcamentoItemCusteioLinha
from app.services import orcamento_passos_dados_service as dados
from test_configurador_service import _pedidos
from test_configurador_traducao import _config
from test_orcamento_passos import _contar, base  # noqa: F401

PROJETO = {"title": "Orçamento de ensaio", "modules": [{"id": "m1", "name": "RP_01", "estrutura": []}]}


def test_rascunho_incompleto_fecha_e_reabre_sem_tocar_no_custeio(base, monkeypatch, tmp_path):  # noqa: F811
    """Desenho ainda sem referências: guarda-se, reabre igual e não cria itens nem linhas."""
    incompleto = {"title": "Por acabar", "modules": [
        {"id": "m1", "name": "Lavandaria", "lavandaria": {"tanque": ""}, "pendente3d": True, "estrutura": []}]}
    pedidos = _pedidos(base, monkeypatch, tmp_path)
    assert pedidos.responder("cfg_guardar", {"projeto": incompleto}) is True

    # «fechar e reabrir»: outra janela, a ler do disco
    reaberto = _pedidos(base, monkeypatch, tmp_path).responder("cfg_inicio", {})

    assert reaberto["rascunho"]["projeto"] == incompleto
    assert reaberto["recuperado"] == []
    assert _contar(base, OrcamentoItem) == 0 and _contar(base, OrcamentoItemCusteioLinha) == 0


def test_cada_gravacao_guarda_a_copia_anterior(tmp_path):
    caminho = tmp_path / "base_1_3d.json"
    dados.guardar_rascunho(caminho, {"projeto": {"n": 1}})
    assert not dados.copia_anterior(caminho).exists()
    dados.guardar_rascunho(caminho, {"projeto": {"n": 2}})

    assert dados.ler_rascunho(caminho) == {"projeto": {"n": 2}}
    assert json.loads(dados.copia_anterior(caminho).read_text(encoding="utf-8")) == {"projeto": {"n": 1}}
    assert not caminho.with_suffix(".tmp").exists()


def test_falha_de_escrita_preserva_a_ultima_copia_valida(base, monkeypatch, tmp_path):  # noqa: F811
    pedidos = _pedidos(base, monkeypatch, tmp_path)
    pedidos.responder("cfg_guardar", {"projeto": PROJETO})

    def disco_cheio(_descritor):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(os, "fsync", disco_cheio)
    with pytest.raises(ValueError, match="não ficou guardado"):
        pedidos.responder("cfg_guardar", {"projeto": {"title": "novo", "modules": []}})
    assert pedidos.falha_rascunho
    monkeypatch.undo()

    # a cópia boa continua lá e é a que abre; a falha não passa por sucesso
    reaberto = _pedidos(base, monkeypatch, tmp_path)
    inicio = reaberto.responder("cfg_inicio", {})
    assert inicio["rascunho"]["projeto"] == PROJETO and inicio["recuperado"] == []

    # depois de uma gravação boa, o aviso de falha desaparece
    assert pedidos.responder("cfg_guardar", {"projeto": PROJETO}) is True
    assert pedidos.falha_rascunho is None


def test_falha_na_troca_do_ficheiro_tambem_nao_perde_nada(base, monkeypatch, tmp_path):  # noqa: F811
    pedidos = _pedidos(base, monkeypatch, tmp_path)
    pedidos.responder("cfg_guardar", {"projeto": PROJETO})
    verdadeiro = os.replace

    def bloqueado(origem, destino):
        if str(origem).endswith(".tmp"):
            raise PermissionError(13, "ficheiro em uso")
        return verdadeiro(origem, destino)

    monkeypatch.setattr(os, "replace", bloqueado)
    with pytest.raises(ValueError, match="não ficou guardado"):
        pedidos.responder("cfg_guardar", {"projeto": {"title": "novo", "modules": []}})
    monkeypatch.setattr(os, "replace", verdadeiro)

    # o principal já tinha passado a «anterior»: a leitura vai buscá-lo e avisa
    inicio = pedidos.responder("cfg_inicio", {})
    assert inicio["rascunho"]["projeto"] == PROJETO
    assert inicio["recuperado"] == ["rascunho"]


def test_ficheiro_ilegivel_abre_a_copia_anterior_e_nao_e_apagado(base, monkeypatch, tmp_path):  # noqa: F811
    pedidos = _pedidos(base, monkeypatch, tmp_path)
    pedidos.responder("cfg_guardar", {"projeto": PROJETO, "biblioteca": [{"id": "L1"}]})
    segundo = {**PROJETO, "title": "segunda gravação"}
    pedidos.responder("cfg_guardar", {"projeto": segundo, "biblioteca": [{"id": "L1"}, {"id": "L2"}]})
    # corte de energia a meio: os dois ficheiros ficam truncados
    pedidos.rascunho_3d.write_text('{"projeto": {"title": "seg', encoding="utf-8")
    pedidos.biblioteca_3d.write_text("", encoding="utf-8")

    inicio = pedidos.responder("cfg_inicio", {})

    assert inicio["rascunho"]["projeto"] == PROJETO
    assert inicio["biblioteca"] == [{"id": "L1"}]
    assert inicio["recuperado"] == ["rascunho", "biblioteca"]

    # a gravação seguinte não esmaga a cópia boa com o ficheiro estragado, e guarda-o à parte
    pedidos.responder("cfg_guardar", {"projeto": segundo})
    pasta = pedidos.rascunho_3d.parent
    assert json.loads(dados.copia_anterior(pedidos.rascunho_3d).read_text(encoding="utf-8"))["projeto"] == PROJETO
    assert len(list(pasta.glob(pedidos.rascunho_3d.name + ".ilegivel_*"))) == 1
    assert pedidos.responder("cfg_inicio", {})["recuperado"] == ["biblioteca"]


def test_gravar_sem_dados_nao_indica_sucesso(base, monkeypatch, tmp_path):  # noqa: F811
    pedidos = _pedidos(base, monkeypatch, tmp_path)
    pedidos.responder("cfg_guardar", {"projeto": PROJETO})
    for vazio in ({}, {"projeto": None}, {"projeto": {}}, {"projeto": "x", "biblioteca": "y"}):
        with pytest.raises(ValueError, match="nada para guardar"):
            pedidos.responder("cfg_guardar", vazio)
    assert pedidos.responder("cfg_inicio", {})["rascunho"]["projeto"] == PROJETO


def test_rascunho_com_placa_livre_m6342_nao_altera_o_item_gravado(base, monkeypatch, tmp_path):  # noqa: F811
    """Caso M6342 (placa livre com descrição local): o rascunho guarda a descrição e a
    textura; o item já gravado, o preço e as linhas de custeio ficam como estavam."""
    pedidos = _pedidos(base, monkeypatch, tmp_path)
    criado = pedidos.responder("cfg_criar", {"config": _config(base.peca, desenho={"name": "RP_08"})})
    antes = pedidos.servico.ler_item(base.versao, criado["item_id"])
    descricao = "AGL_MLM_SONAE_CARVALHO_M6342_19MM"
    nicho = {"id": "m8", "name": "RP_08", "martelo": {"item_id": criado["item_id"]}, "estrutura": [],
             "vsChaves": {"MATERIAL_PAINEL_ACABAMENTO": "PLC1"},
             "vsLocal": {"MATERIAL_PAINEL_ACABAMENTO": {"ref_le": "PLC1", "descricao_no_orcamento": descricao}},
             "texturas3d": {"MATERIAL_PAINEL_ACABAMENTO|PLC1|1": descricao}}
    pedidos.responder("cfg_guardar", {"projeto": {"title": "x", "modules": [nicho]}})

    reaberto = _pedidos(base, monkeypatch, tmp_path)
    modulo = reaberto.responder("cfg_inicio", {})["rascunho"]["projeto"]["modules"][0]
    depois = reaberto.servico.ler_item(base.versao, criado["item_id"])

    assert modulo["vsLocal"]["MATERIAL_PAINEL_ACABAMENTO"]["descricao_no_orcamento"] == descricao
    assert modulo["texturas3d"] == nicho["texturas3d"]
    assert depois["marca"] == antes["marca"] and depois["linhas"] == antes["linhas"]
    assert depois["item"] == antes["item"]
