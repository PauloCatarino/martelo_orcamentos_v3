"""O email do orçamento leva os desenhos do cliente (nome começado pela «Ref. Cliente»).

Nada é enviado: o diálogo é de mentira e fecha-se em «Cancelar».
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.services.email_resposta_service import desenhos_do_cliente


def _pasta(tmp_path: Path) -> tuple[Path, Path]:
    orcamento = tmp_path / "261292_CLIENTE"
    versao = orcamento / "01"
    (versao / "sub").mkdir(parents=True)
    for nome in (
        "2607053_planta.pdf",
        "2607053 Alçado.PNG",
        "2607053_notas.txt",       # não é desenho
        "outro_cliente.pdf",       # não começa pela referência
        "261292_01.pdf",           # PDF do orçamento (do Martelo)
        "sub/2607053_escondido.pdf",  # subpasta: fica de fora
    ):
        (versao / nome).write_bytes(b"x")
    for nome in ("2607053_PLANTA.pdf", "2607053_foto.jpg", "Dashboard_261292_01.pdf"):
        (orcamento / nome).write_bytes(b"x")
    (orcamento / "2607053_pasta.pdf").mkdir()  # uma pasta com nome de ficheiro
    return versao, orcamento


def test_desenhos_do_cliente_pela_referencia(tmp_path) -> None:
    versao, orcamento = _pasta(tmp_path)

    nomes = [f.name for f in desenhos_do_cliente("  2607053 ", versao, orcamento)]

    # só o nível de cima, só desenhos; o mesmo nome nas duas pastas entra uma vez
    assert nomes == ["2607053 Alçado.PNG", "2607053_planta.pdf", "2607053_foto.jpg"]


def test_desenhos_do_cliente_casos_sem_nada(tmp_path) -> None:
    versao, orcamento = _pasta(tmp_path)

    assert desenhos_do_cliente("", versao, orcamento) == ()
    assert desenhos_do_cliente(None, versao, orcamento) == ()
    assert desenhos_do_cliente("9999", versao, orcamento) == ()
    assert desenhos_do_cliente("2607053", None, tmp_path / "nao_existe") == ()
    # maiúsculas não contam; o que já vai nos anexos não se repete
    ja = [str(versao / "2607053_planta.pdf")]
    (versao / "REF-A_corte.jpeg").write_bytes(b"x")
    assert [f.name for f in desenhos_do_cliente("ref-a", versao)] == ["REF-A_corte.jpeg"]
    assert [f.name for f in desenhos_do_cliente("2607053", versao, excluir=ja)] == ["2607053 Alçado.PNG"]


@pytest.fixture(scope="module")
def _app():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication(sys.argv)


class _Sessao:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def _abrir_email(_app, monkeypatch, tmp_path, ref_cliente):
    """Corre «Enviar Orçamento por Email» até ao diálogo e devolve (página, anexos mostrados)."""
    from app.ui.pages import orcamento_relatorios_page as modulo

    versao, orcamento = _pasta(tmp_path)
    pdf = versao / "261292_01.pdf"
    pagina = modulo.OrcamentoRelatoriosPage(orcamento_versao_id=1)
    dados = SimpleNamespace(ref_cliente=ref_cliente, preco_total=None, num_orcamento="261292", numero_versao=1)
    servico = SimpleNamespace(
        orcamento_service=SimpleNamespace(
            get_orcamento_by_versao_id=lambda _v: dados,
            get_cliente_da_versao=lambda _v: SimpleNamespace(nome="Cliente"),
        ),
        exportar_pdf_orcamento=lambda _v: pdf,
        resolver_pasta_versao=lambda _v, criar=False: versao,
        pasta_orcamento_atual=lambda _v: orcamento,
    )
    mostrados: list[list[str]] = []

    class _Dialogo:
        def __init__(self, _parent, **kw):
            mostrados.append(list(kw["anexos"]))

        def exec(self):
            return False  # «Cancelar»: nada é enviado

    def _proibido(*_a, **_k):
        raise AssertionError("o teste não pode enviar emails")

    monkeypatch.setattr(pagina, "_confirmar_supervisor", lambda _acao: True)
    monkeypatch.setattr(modulo, "SessionLocal", lambda: _Sessao())
    monkeypatch.setattr(modulo, "OrcamentoExportService", lambda _s: servico)
    monkeypatch.setattr(modulo, "carregar_email_config", lambda _s: SimpleNamespace(metodo="smtp", tamanho_max_mb=20))
    monkeypatch.setattr(modulo, "emails_envio_orcamentos", lambda _c: "")
    monkeypatch.setattr(modulo, "construir_assunto_email", lambda _o: "Assunto")
    monkeypatch.setattr(modulo, "construir_corpo_email", lambda *_a, **_k: "Corpo")
    monkeypatch.setattr(modulo, "EmailOrcamentoDialog", _Dialogo)
    monkeypatch.setattr(modulo, "enviar_email", _proibido)

    pagina._enviar_email()

    (anexos,) = mostrados
    return pagina, [Path(a).name for a in anexos]


def test_email_do_orcamento_mostra_os_desenhos_do_cliente_nos_anexos(_app, monkeypatch, tmp_path) -> None:
    pagina, anexos = _abrir_email(_app, monkeypatch, tmp_path, "2607053")

    assert anexos == ["261292_01.pdf", "2607053 Alçado.PNG", "2607053_planta.pdf", "2607053_foto.jpg"]
    assert "3 desenho(s) do cliente" in pagina.status_label.text()
    assert "Ref. Cliente" in pagina.enviar_email_button.toolTip()


def test_email_do_orcamento_sem_ref_cliente_leva_so_o_pdf(_app, monkeypatch, tmp_path) -> None:
    pagina, anexos = _abrir_email(_app, monkeypatch, tmp_path, None)

    assert anexos == ["261292_01.pdf"]
    assert "desenho(s) do cliente" not in pagina.status_label.text()
