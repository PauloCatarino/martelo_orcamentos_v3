"""Custo da obra: aviso «Pretende fixar os preços?» ao mudar de separador ou fechar a lista
(o Paulo, 21-12-2026). Só pergunta com os preços por fixar e se o utilizador mexeu num
campo ou ficou 30 s seguidos no separador; «Não» cala até à próxima edição."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from app.services import lista_material_integrada_service as lmi  # noqa: E402
from app.ui.widgets import lista_material_custo as mod  # noqa: E402


@pytest.fixture()
def d(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])
    from app.ui.dialogs.lista_material_integrada_dialog import ListaMaterialIntegradaDialog

    janela = ListaMaterialIntegradaDialog(obra="OBRA", pasta_obra=tmp_path, cfg_imos=None,
                                          cabecalho={"cliente": "X", "processo": "1_01_01_26"})
    janela.lista = lmi.nova_lista("OBRA", [], ordem=lmi.ORDEM_PADRAO, cabecalho=janela.cabecalho_obra)
    janela._encher_tudo()
    p = janela.pagina_custo
    # Sem Cut-Rite nem base: o aviso não depende das contas.
    monkeypatch.setattr(p, "_reler", lambda silencioso=False: None)
    monkeypatch.setattr(p, "recalcular", lambda: None)
    monkeypatch.setattr(p, "_calculadas", lambda: [])
    janela.separadores.setCurrentIndex(0)
    yield janela
    janela.alterada = False
    janela.so_ver = True
    janela.close()


def _respostas(monkeypatch, *respostas):
    perguntas = []
    fila = list(respostas)

    def question(*a, **k):
        perguntas.append(a[2])
        return getattr(QMessageBox.StandardButton, fila.pop(0))

    monkeypatch.setattr(QMessageBox, "question", question)
    return perguntas


def _entrar_no_custo(d, segundos=0):
    d.separadores.setCurrentWidget(d.pagina_custo)
    d.pagina_custo._desde -= segundos


def test_ficou_a_validar_e_sim_fixa(d, monkeypatch):
    perguntas = _respostas(monkeypatch, "Yes")
    _entrar_no_custo(d, mod.SEGUNDOS_A_VALIDAR)
    d.separadores.setCurrentIndex(0)
    assert len(perguntas) == 1 and "fixar os preços" in perguntas[0]
    assert d.lista["custo"]["precos_fixados"] and d.alterada
    assert d.separadores.currentIndex() == 0


def test_ja_fixados_ou_passagem_rapida_nao_pergunta(d, monkeypatch):
    perguntas = _respostas(monkeypatch)
    _entrar_no_custo(d, 5)              # passagem rápida, sem editar
    d.separadores.setCurrentIndex(0)
    d.lista.setdefault("custo", {})["precos_fixados"] = {"quando": "21-12-2026 10:00", "precos": {}}
    _entrar_no_custo(d, 120)
    d.pagina_custo._marcar_alterada()
    d.separadores.setCurrentIndex(0)
    d.alterada = False                  # o «Quer gravar?» de sempre não conta aqui
    assert d._pode_fechar()
    assert perguntas == []


def test_cancelar_fica_no_custo(d, monkeypatch):
    perguntas = _respostas(monkeypatch, "Cancel")
    _entrar_no_custo(d)
    d.pagina_custo._marcar_alterada()   # editou: pergunta mesmo antes dos 30 s
    d.separadores.setCurrentIndex(0)
    assert len(perguntas) == 1
    assert d.separadores.currentWidget() is d.pagina_custo
    assert not d.lista.get("custo", {}).get("precos_fixados")


def test_nao_cala_ate_voltar_a_editar(d, monkeypatch):
    perguntas = _respostas(monkeypatch, "No", "No")
    _entrar_no_custo(d)
    d.pagina_custo._marcar_alterada()
    d.separadores.setCurrentIndex(0)
    _entrar_no_custo(d, 60)
    d.separadores.setCurrentIndex(0)
    assert len(perguntas) == 1          # o «Não» calou, mesmo ficando 60 s
    _entrar_no_custo(d)
    d.pagina_custo._marcar_alterada()
    d.separadores.setCurrentIndex(0)
    assert len(perguntas) == 2
    assert not d.lista.get("custo", {}).get("precos_fixados")


def test_fechar_sim_fixa_e_grava_cancelar_nao_fecha(d, monkeypatch):
    gravou = []
    monkeypatch.setattr(d, "_gravar", lambda: gravou.append(1) or setattr(d, "alterada", False))
    perguntas = _respostas(monkeypatch, "Cancel", "Yes")
    _entrar_no_custo(d, mod.SEGUNDOS_A_VALIDAR)
    assert not d._pode_fechar()
    assert d._pode_fechar()
    assert len(perguntas) == 2          # sem o «Quer gravar?» a seguir: já gravou
    assert d.lista["custo"]["precos_fixados"] and gravou == [1]


def test_so_ver_nao_pergunta(d, monkeypatch):
    perguntas = _respostas(monkeypatch)
    d.so_ver = True
    _entrar_no_custo(d, 120)
    d.separadores.setCurrentIndex(0)
    assert perguntas == []
