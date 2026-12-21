"""Obras arquivadas com a Lista Material Integrada por fechar (o Paulo, 05-12-2026)."""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox

from app.services import lista_material_arquivadas_service as svc
from app.services import lista_material_integrada_service as lmi
from app.ui.helpers import verificacao_listas_arquivadas as modulo


def _obra(tmp_path, id_=1, estado="Arquivado", responsavel="Paulo", fechar=None, lista=True):
    p = SimpleNamespace(
        id=id_, estado=estado, responsavel=responsavel, pasta_servidor=str(tmp_path / f"o{id_}"),
        ano="2026", num_enc_phc=f"19{id_}0", versao_obra="01", nome_cliente_simplex="JF_VIVA",
        nome_cliente="JF Viva", ref_cliente="")
    if lista:
        v = {c: "" for c in lmi.COLUNAS if c not in lmi.CALCULADAS}
        dados = lmi.nova_lista(svc.nome_da_lista(p), [{"chave": "ncno:1", "v": v}],
                               ordem=lmi.ORDEM_PADRAO)
        if fechar:
            lmi.marcar_fase(dados, "fechar", fechar)
        lmi.gravar_lista(lmi.ficheiro_da_lista(tmp_path / f"o{id_}", svc.nome_da_lista(p)), dados)
    return p


def test_so_as_arquivadas_do_responsavel_com_lista_por_fechar(tmp_path):
    obras = [
        _obra(tmp_path, 1),                                   # entra
        _obra(tmp_path, 2, fechar="feita"),                   # já fechada
        _obra(tmp_path, 3, estado="Produção"),                # ainda não entregue
        _obra(tmp_path, 4, responsavel="Ana"),                # de outra pessoa
        _obra(tmp_path, 5, lista=False),                      # sem Lista Integrada
    ]
    (lista,) = svc.listas_por_fechar(obras, "paulo")
    assert lista.producao_id == 1 and lista.custo == "por" and lista.caminho.is_file()
    assert lista.cliente == "JF_VIVA"
    assert len(svc.listas_por_fechar(obras)) == 2  # sem responsável: todas


def test_texto_do_aviso_apresenta_se_e_diz_o_que_fazer(tmp_path):
    listas = svc.listas_por_fechar([_obra(tmp_path, n) for n in range(1, 15)])
    texto = modulo.texto_do_aviso(listas)
    assert texto.startswith("Sou o aviso diário da Lista Material Integrada")
    assert "Estas 14 obra(s)" in texto and "… e mais 2." in texto
    assert "Fechar a lista" in texto


@pytest.fixture(scope="module")
def _app():
    return QApplication.instance() or QApplication(sys.argv)


def test_aviso_diario_pede_e_mostra(monkeypatch, _app, tmp_path):
    objeto = modulo.VerificadorListasArquivadas(user_id=1, responsavel="Paulo", ativo=True)
    try:
        dias = []
        monkeypatch.setattr(modulo.agenda_diaria_phc, "deve_verificar", lambda *a: True)
        monkeypatch.setattr(objeto, "_ultima_verificacao", lambda: None)
        monkeypatch.setattr(objeto, "_guardar_verificacao", dias.append)
        pedidos = []
        # Sem a procura real em segundo plano: a resposta chegava mais tarde, já sem o
        # «exec» trocado, e abria um aviso modal noutro teste (a bateria ficava parada).
        objeto.pedir_verificacao.disconnect(objeto._trabalho.verificar)
        objeto.pedir_verificacao.connect(lambda: pedidos.append(1))
        objeto.verificar_se_e_hora()
        assert pedidos == [1] and len(dias) == 1
        mostradas = []
        monkeypatch.setattr(QMessageBox, "exec", lambda caixa: mostradas.append(caixa.text()))
        objeto._on_verificado([])
        assert mostradas == []  # nada por fechar: não incomoda
        objeto._on_verificado(svc.listas_por_fechar([_obra(tmp_path)]))
        assert len(mostradas) == 1 and "Arquivado" in mostradas[0]
    finally:
        objeto.parar()


def test_main_window_liga_o_aviso_diario():
    from pathlib import Path

    fonte = Path("app/ui/main_window.py").read_text(encoding="utf-8")
    assert "VerificadorListasArquivadas(" in fonte
