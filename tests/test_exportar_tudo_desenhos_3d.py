"""«Exportar TUDO» (Relatórios) leva também o PDF dos «Desenhos 3D».

Sem base de dados nem navegador: o serviço, os itens e a captura são de mentira.
"""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from app.ui.pages import orcamento_relatorios_page as modulo
from app.ui.pages.orcamento_relatorios_page import OrcamentoRelatoriosPage


@pytest.fixture(scope="module")
def _app():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication(sys.argv)


class _Sessao:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class _SessionLocal:
    kw = {"bind": None}

    def __call__(self):
        return _Sessao()


class _CapturaFalsa:
    """Fica com o que recebeu; o teste decide o que acontece a seguir."""

    criadas: list["_CapturaFalsa"] = []

    def __init__(self, versao, itens, parent=None, confirmar=None):
        self.itens, self.confirmar, self.comecou = itens, confirmar, False
        sinal = lambda: SimpleNamespace(connect=lambda _f: None)  # noqa: E731
        self.progresso, self.terminou, self.falhou, self.cancelou = (
            sinal(), sinal(), sinal(), sinal(),
        )
        _CapturaFalsa.criadas.append(self)

    def comecar(self):
        self.comecou = True

    def deleteLater(self):
        pass


@pytest.fixture
def pagina(_app, monkeypatch, tmp_path):
    pagina = OrcamentoRelatoriosPage(orcamento_versao_id=1)
    caixas: list[str] = []
    monkeypatch.setattr(modulo, "SessionLocal", _SessionLocal())
    monkeypatch.setattr(pagina, "_avisar_custeio_desatualizado", lambda _acao: True)
    monkeypatch.setattr(
        modulo,
        "OrcamentoExportService",
        lambda _s: SimpleNamespace(
            **{m: (lambda _v, m=m: tmp_path / f"{m}.pdf") for _n, m in pagina.EXPORTACOES_TODAS},
            exportar_desenhos_3d=lambda _v, _imagens: tmp_path / "Desenhos_3D.pdf",
        ),
    )
    monkeypatch.setattr(
        modulo,
        "OrcamentoItemService",
        lambda _s: SimpleNamespace(
            list_items_by_versao=lambda _v: [
                SimpleNamespace(id=7, codigo="RP_01", item="1"),
                SimpleNamespace(id=8, codigo="RP_02", item="2"),
            ]
        ),
    )
    for nome in ("information", "warning", "critical"):
        monkeypatch.setattr(
            modulo.QMessageBox, nome, lambda _p, _t, texto, *_a, **_k: caixas.append(texto)
        )
    monkeypatch.setattr(modulo, "REPORTLAB_DISPONIVEL", True)
    import app.ui.dialogs.desenhos_3d_captura as captura

    _CapturaFalsa.criadas = []
    monkeypatch.setattr(captura, "Captura3D", _CapturaFalsa)
    pagina._caixas = caixas
    return pagina


def _com_desenho(monkeypatch, ids):
    monkeypatch.setattr(
        modulo, "ConfiguradorService", lambda _bind: SimpleNamespace(itens_com_desenho=lambda _i: set(ids))
    )


def test_exportar_tudo_sem_itens_3d_salta_e_diz_na_linha_de_estado(pagina, monkeypatch) -> None:
    _com_desenho(monkeypatch, [])

    pagina._exportar_tudo()

    assert len(pagina._caixas) == 1  # só o resumo: nenhuma caixa por causa do 3D
    assert "Ficaram gravados 6 ficheiros" in pagina._caixas[0]
    assert "Desenhos 3D" in pagina._caixas[0]
    assert not _CapturaFalsa.criadas
    assert "sem itens feitos no «Configurar 3D»" in pagina.status_label.text()


def test_exportar_tudo_gera_os_desenhos_3d_sem_perguntar(pagina, monkeypatch) -> None:
    _com_desenho(monkeypatch, [8])

    pagina._exportar_tudo()

    (captura,) = _CapturaFalsa.criadas
    assert captura.comecou and captura.itens == [(8, "RP_02")]
    # «Falta alguma coisa?»: no «Exportar TUDO» não se pergunta; o PDF sai e conta-se
    assert captura.confirmar(["RP_02: falta o puxador", "RP_02: falta o rodapé"]) is True
    pagina._desenhos_3d_prontos({8: {}})
    assert "PDF criado com 1 item(ns)" in pagina.status_label.text()
    assert "2 lembrete(s)" in pagina.status_label.text()
    assert pagina._captura_3d is None
    assert "Desenhos 3D" in pagina.exportar_tudo_button.toolTip()


def test_botao_desenhos_3d_continua_a_perguntar(pagina, monkeypatch) -> None:
    _com_desenho(monkeypatch, [7])

    pagina._exportar_desenhos_3d()

    (captura,) = _CapturaFalsa.criadas
    assert captura.confirmar == pagina._confirmar_faltas_3d
    pagina._fim_captura_3d()
