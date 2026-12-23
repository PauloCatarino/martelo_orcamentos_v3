"""Botão «Lista Material_IMOS»: peças da base do iMos, Excel na pasta da obra (03-12-2026)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from app.ui.pages import producao_page
from app.ui.pages.producao_page import ProducaoPage

NOME = "1885_02_26_JF_VIVA"


class _Campo:
    def __init__(self, texto=""):
        self._texto = texto

    def text(self):
        return self._texto

    def setText(self, texto):  # noqa: N802
        self._texto = texto


class _Sessao:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


@pytest.fixture
def cenario(monkeypatch, tmp_path):
    """A página com o Excel, o iMos e as perguntas trocados por imitações."""
    eventos: list[tuple] = []
    perguntas: list[str] = []
    respostas = {"antigo": True, "criar": True}
    sim, nao = (producao_page.QMessageBox.StandardButton.Yes,
                producao_page.QMessageBox.StandardButton.No)
    saida = tmp_path / f"Lista_Material_{NOME}.xlsm"

    def question(_pai, titulo, texto, *_a, **_k):
        perguntas.append(texto)
        if "método antigo" in texto:
            return sim if respostas["antigo"] else nao
        if "Criar agora o Excel" in texto:
            return sim if respostas["criar"] else nao
        return sim

    def gerar(contexto):
        contexto.output_path.write_text("nova")
        eventos.append(("excel", contexto.output_path))
        return contexto.output_path

    trocas = {
        "SessionLocal": _Sessao,
        "load_imos_config": lambda _s: object(),
        "base_da_encomenda": lambda cfg, *_a, **_k: cfg,
        "SystemSettingService": lambda _s: SimpleNamespace(obter_valor=lambda *_a: ""),
        "prepare_lista_material_imos": lambda *_a, **_k: SimpleNamespace(output_path=saida),
        "execute_lista_material_imos": gerar,
        "execute_import_base_imos_macro": lambda livro, csv: eventos.append(("base", livro, csv)),
        "execute_automation_cutrite_macro": lambda livro: eventos.append(("automation", livro)),
        "ListaMaterialAssistantService": lambda _s: SimpleNamespace(
            create_work_snapshot=lambda **_k: None
        ),
    }
    for nome, valor in trocas.items():
        monkeypatch.setattr(producao_page, nome, valor)
    monkeypatch.setattr(producao_page.QMessageBox, "question", staticmethod(question))
    monkeypatch.setattr(
        producao_page, "QApplication",
        SimpleNamespace(setOverrideCursor=lambda *_: None, restoreOverrideCursor=lambda: None,
                        processEvents=lambda: None),
    )
    base = producao_page.lista_base_imos
    monkeypatch.setattr(base, "ler_obra", lambda _cfg, nome: SimpleNamespace(nome=nome))
    monkeypatch.setattr(base, "juntar_formas_pxm", lambda dados, _pasta: dados)
    monkeypatch.setattr(base, "montar_lista", lambda _dados: ["peça"])
    monkeypatch.setattr(base, "procurar_csv_imos", lambda _nome: None)
    monkeypatch.setattr(
        base, "gravar_lista_base",
        lambda pasta, *_a, **_k: SimpleNamespace(csv=Path(pasta) / "apoio.csv", resumo="resumo"),
    )

    class _Pagina:
        status_label = _Campo()
        nome_enc_imos_ix_input = _Campo(NOME)
        escolha = "substituir"

        def _processo_selecionado(self):
            return SimpleNamespace(id=1, codigo_processo="26.1885")

        def _pasta_servidor_da_obra(self, _processo):
            return str(tmp_path)

        def _valores_definicoes_lista_material(self, _nome):
            return {}

        def _juntar_config_assistente(self, _values):
            return object()

        def _escolher_o_que_fazer_a_lista(self, *_):
            return self.escolha

        def _avisar_pecas_forma_sem_cam(self, *_):
            pass

        def _passos_3_e_4_lista_material(self, _processo, livro):
            eventos.append(("passos", livro))

        def _oferecer_fluxo_inicial_lista_material(self, _processo, livro):
            eventos.append(("csv_antigo", livro))

        _por_a_lista_de_lado = staticmethod(ProducaoPage._por_a_lista_de_lado)
        _repor_lista_guardada = staticmethod(ProducaoPage._repor_lista_guardada)
        _ler_lista_base_imos = ProducaoPage._ler_lista_base_imos
        _importar_lista_base_imos = ProducaoPage._importar_lista_base_imos
        _automation_e_passos_finais = ProducaoPage._automation_e_passos_finais

    return SimpleNamespace(
        correr=lambda: ProducaoPage._lista_material_imos(_Pagina(), False),
        eventos=eventos, perguntas=perguntas, respostas=respostas, saida=saida,
        pasta=tmp_path, pagina=_Pagina, base=base,
    )


def test_excel_fica_na_pasta_principal_com_as_pecas_do_imos(cenario) -> None:
    cenario.correr()

    assert cenario.saida.parent == cenario.pasta
    assert cenario.eventos == [
        ("excel", cenario.saida),
        ("base", cenario.saida, cenario.pasta / "apoio.csv"),
        ("automation", cenario.saida),
        ("passos", cenario.saida),
    ]


def test_dizer_que_nao_deixa_a_lista_que_existe_como_estava(cenario) -> None:
    cenario.saida.write_text("trabalho à mão")
    cenario.respostas["criar"] = False
    cenario.correr()

    assert cenario.eventos == []
    assert [p.name for p in cenario.pasta.iterdir()] == [cenario.saida.name]
    assert cenario.saida.read_text() == "trabalho à mão"


def test_substituir_guarda_a_lista_anterior(cenario) -> None:
    cenario.saida.write_text("antiga")
    cenario.correr()

    guardadas = list(cenario.pasta.glob("*_substituida_*.xlsm"))
    assert [p.read_text() for p in guardadas] == ["antiga"]
    assert cenario.saida.read_text() == "nova"


@pytest.mark.parametrize("aceita", [True, False])
def test_sem_pecas_no_imos_oferece_o_metodo_antigo(cenario, monkeypatch, aceita) -> None:
    monkeypatch.setattr(cenario.base, "montar_lista", lambda _dados: [])
    cenario.respostas["antigo"] = aceita
    cenario.correr()

    assert "método antigo" in cenario.perguntas[0]
    esperado = [("excel", cenario.saida), ("csv_antigo", cenario.saida)] if aceita else []
    assert cenario.eventos == esperado
