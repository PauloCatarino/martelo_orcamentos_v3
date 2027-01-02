"""Converter Orçamento na viragem de ano (02-01-2027, orçamento 261287).

O orçamento era de 2026 e a encomenda dele a nº 1 de 2027. A conversão usou o
ano do orçamento: a obra nasceu como 26.0001, com os dados e a pasta da
encomenda nº 1 de 2026, que era de outro cliente (PCTS).
"""

from __future__ import annotations

import inspect
import os
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

import app.models  # noqa: F401  (register all models on Base.metadata)
from app.models import Producao
from app.services import producao_service
from app.services.producao_pastas_service import (
    caminho_versao_para_criar,
    criar_pasta_versao,
    garantir_pasta_servidor,
    pasta_de_outro_cliente,
)
from app.services.producao_service import (
    ano_sugerido_para_obra,
    converter_orcamento,
    dados_encomenda_phc,
    escolher_ano_encomenda,
    levantar_orcamentos_para_conversao,
)
from tests.test_converter_orcamento_lista import _orcamento

# A encomenda nº 1 no PHC: em 2026 é da PCTS (cliente 99), em 2027 do nosso
# cliente de teste (C001 -> só os algarismos contam: 001).
LINHAS_PHC = [
    {"Ano": 2026, "Cliente": "PCTS", "Num_PHC": 99, "Enc_No": 1,
     "Descricao_Artigo": "V/ OBRA: PP25.502", "Data_Encomenda": "05.01.2026",
     "Data_Entrega": "16.01.2026"},
    {"Ano": 2027, "Cliente": "Cliente PHC", "Num_PHC": "001", "Enc_No": 1,
     "Descricao_Artigo": "ROUPEIRO 6 PORTAS", "Data_Encomenda": "02.01.2027",
     "Data_Entrega": "30.01.2027"},
]


@pytest.fixture()
def phc(monkeypatch):
    """PHC a fingir: filtra pelo ano como a consulta verdadeira."""

    def _consulta(_session, *, num_enc_phc, ano=None):
        return [
            linha
            for linha in LINHAS_PHC
            if ano is None or int(linha["Ano"]) == int(ano)
        ]

    monkeypatch.setattr(
        "app.services.encomendas_phc_service.query_phc_encomenda_itens", _consulta
    )


def _obra_pcts_2026(session) -> Producao:
    obra = Producao(
        estado="Produção",
        codigo_processo="26.0001_01_01_PCTS",
        ano="2026",
        num_enc_phc="0001",
        versao_obra="01",
        versao_plano="01",
        nome_cliente="PCTS",
        num_cliente_phc="99",
    )
    session.add(obra)
    session.flush()
    return obra


# ---- o ano vem da encomenda, não do orçamento ------------------------------


def test_ano_e_o_da_encomenda_deste_cliente() -> None:
    assert escolher_ano_encomenda(LINHAS_PHC, "C001") == "2027"
    assert escolher_ano_encomenda(LINHAS_PHC, "99") == "2026"
    # Número que no PHC não é deste cliente: não se adivinha.
    assert escolher_ano_encomenda(LINHAS_PHC, "555") is None


def test_sugere_o_ano_do_phc_e_na_falta_dele_o_ano_atual(session, phc, monkeypatch) -> None:
    assert ano_sugerido_para_obra(
        session, num_enc_phc="0001", num_cliente_phc="C001"
    ) == ("2027", True)

    def _rebenta(*_a, **_k):
        raise RuntimeError("sem ligação ao PHC")

    monkeypatch.setattr(
        "app.services.encomendas_phc_service.query_phc_encomenda_itens", _rebenta
    )
    from datetime import datetime

    assert ano_sugerido_para_obra(
        session, num_enc_phc="0001", num_cliente_phc="C001"
    ) == (str(datetime.now().year), False)


def test_encomenda_de_cliente_final_nao_vai_ao_phc(session, monkeypatch) -> None:
    def _nao_chamar(*_a, **_k):
        raise AssertionError("«_320» não é encomenda do PHC")

    monkeypatch.setattr(
        "app.services.encomendas_phc_service.query_phc_encomenda_itens", _nao_chamar
    )
    assert dados_encomenda_phc(session, ano=2027, num_enc_phc="_320") == {}
    assert producao_service.ano_da_encomenda_phc(
        session, num_enc_phc="_320", num_cliente_phc="C001"
    ) is None


def test_encomenda_do_ano_errado_e_de_outro_cliente_e_trava(session, phc) -> None:
    with pytest.raises(ValueError, match="PCTS"):
        dados_encomenda_phc(
            session, ano=2026, num_enc_phc="0001", num_cliente_phc="C001"
        )

    dados = dados_encomenda_phc(
        session, ano=2027, num_enc_phc="0001", num_cliente_phc="C001"
    )
    assert dados["data_inicio"] == "02.01.2027"
    assert dados["descricao_artigos"] == "ROUPEIRO 6 PORTAS"


# ---- a conversão -----------------------------------------------------------


def test_orcamento_de_2026_com_encomenda_de_2027_da_obra_de_2027(session, phc) -> None:
    pcts = _obra_pcts_2026(session)
    orcamento_id, versao_id = _orcamento(session, encomendas=["0001"], ano=2026)

    # A obra 0001 de 2026 é de outro cliente: o orçamento continua na lista.
    convertiveis, _excluidos = levantar_orcamentos_para_conversao(session)
    assert [item["enc_phc"] for item in convertiveis] == ["0001"]

    ano, _do_phc = ano_sugerido_para_obra(
        session, num_enc_phc="0001", num_cliente_phc="C001"
    )
    processo = converter_orcamento(
        session,
        orcamento_id=orcamento_id,
        versao_id=versao_id,
        created_by_id=None,
        ano=ano,
        dados_encomenda=dados_encomenda_phc(
            session, ano=ano, num_enc_phc="0001", num_cliente_phc="C001"
        ),
    )

    assert processo.ano == "2027"
    assert processo.codigo_processo.startswith("27.0001_01_01_")
    assert processo.data_inicio == "02-01-2027"
    assert processo.descricao_artigos == "ROUPEIRO 6 PORTAS"
    assert "_27_" in producao_service.gerar_nome_enc_imos_ix(
        processo.ano, processo.num_enc_phc, processo.versao_obra,
        nome_cliente_simplex=processo.nome_cliente_simplex,
    )

    # A obra da PCTS ficou como estava.
    session.refresh(pcts)
    assert (pcts.codigo_processo, pcts.nome_cliente) == ("26.0001_01_01_PCTS", "PCTS")

    # E o orçamento sai da lista, apesar de a obra ser de outro ano.
    convertiveis, excluidos = levantar_orcamentos_para_conversao(session)
    assert convertiveis == []
    assert "27.0001_01_01_" in excluidos[0]["motivo"]


def test_nunca_cria_por_cima_da_obra_de_outro_cliente(session) -> None:
    _obra_pcts_2026(session)
    orcamento_id, versao_id = _orcamento(session, encomendas=["1"], ano=2026)

    # Ano errado (2026) e encomenda escrita «1» em vez de «0001»: pára na mesma.
    with pytest.raises(ValueError, match="26.0001_01_01_PCTS"):
        converter_orcamento(
            session,
            orcamento_id=orcamento_id,
            versao_id=versao_id,
            created_by_id=None,
            ano="2026",
        )
    assert session.query(Producao).count() == 1


def test_ano_invalido_nao_cria_obra(session) -> None:
    orcamento_id, versao_id = _orcamento(session, encomendas=["0001"], ano=2026)
    with pytest.raises(ValueError, match="Ano"):
        converter_orcamento(
            session,
            orcamento_id=orcamento_id,
            versao_id=versao_id,
            created_by_id=None,
            ano="27",
        )


def test_novo_processo_nao_repete_a_obra_escrita_com_zeros(session) -> None:
    _obra_pcts_2026(session)  # guardada como «0001»
    dados = {
        "source": "phc",
        "nome_cliente": "PCTS",
        "nome_cliente_simplex": "PCTS",
        "ano": "2026",
        "num_enc_phc": "1",  # como vem do PHC
    }
    with pytest.raises(ValueError, match="26.0001_01_01_PCTS"):
        producao_service.criar_processo_externo(
            session, dados=dados, criar_pasta=False, created_by_id=None
        )
    # A mesma encomenda nº 1 noutro ano é outra obra: cria-se.
    novo = producao_service.criar_processo_externo(
        session, dados={**dados, "ano": "2027"}, criar_pasta=False, created_by_id=None
    )
    assert novo.codigo_processo == "27.0001_01_01_PCTS"


# ---- as pastas no servidor -------------------------------------------------


def _obra_jf(ano: str, pasta_servidor: str | None = None):
    return SimpleNamespace(
        ano=ano,
        tipo_pasta="Encomenda de Cliente",
        num_enc_phc="0001",
        versao_obra="01",
        versao_plano="01",
        nome_cliente_simplex="JF_VIVA",
        nome_cliente="MÓVEIS J.F. VIVA",
        ref_cliente="2610046",
        pasta_servidor=pasta_servidor,
    )


def test_pasta_de_outro_cliente_e_reconhecida() -> None:
    obra = _obra_jf("2026")
    base = r"\\srv\Dep_Producao\2026\Encomenda de Cliente"
    assert (
        pasta_de_outro_cliente(
            base + r"\0001_PCTS\0001_01_PCTS\0001_01_01_PCTS", obra
        )
        == "0001_PCTS"
    )
    # Pasta-mãe alheia, mesmo que as de baixo tivessem o nome certo.
    assert pasta_de_outro_cliente(
        base + r"\0001_PCTS\0001_01_JF_VIVA\0001_01_01_JF_VIVA", obra
    ) == "0001_PCTS"
    # O mesmo cliente com o nome cortado ou com sufixo não é «outro».
    for nome in ("JF_VIVA", "JF_VIVA__LDA", "JF_VI"):
        assert not pasta_de_outro_cliente(
            base + rf"\0001_{nome}\0001_01_{nome}\0001_01_01_{nome}", obra
        )


def test_pasta_do_ano_novo_e_criada_quando_nao_existe(session, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(
        "app.services.producao_pastas_service._resolve_base_dir",
        lambda *_a, **_k: str(tmp_path),
    )
    # Só existe 2026, com a pasta da PCTS.
    pcts = tmp_path / "2026" / "Encomenda de Cliente" / "0001_PCTS"
    pcts.mkdir(parents=True)
    obra = _obra_jf("2027")

    destino = caminho_versao_para_criar(
        session,
        ano=obra.ano,
        tipo_pasta=obra.tipo_pasta,
        num_enc_phc=obra.num_enc_phc,
        versao_obra=obra.versao_obra,
        versao_plano=obra.versao_plano,
        nome_simplex=obra.nome_cliente_simplex,
    )
    assert not pasta_de_outro_cliente(destino, obra)
    criar_pasta_versao(destino)

    esperado = (
        tmp_path / "2027" / "Encomenda de Cliente" / "0001_JF_VIVA"
        / "0001_01_JF_VIVA" / "0001_01_01_JF_VIVA"
    )
    assert Path(destino) == esperado and esperado.is_dir()
    # A pasta da PCTS não levou nada.
    assert list(pcts.iterdir()) == []


def test_pasta_de_outro_cliente_nunca_se_liga_sozinha(tmp_path, monkeypatch) -> None:
    alheia = tmp_path / "0001_PCTS" / "0001_01_PCTS" / "0001_01_01_PCTS"
    alheia.mkdir(parents=True)
    monkeypatch.setattr(
        "app.services.producao_pastas_service.caminho_versao_de_processo_existente",
        lambda *_a, **_k: alheia,
    )
    obra = _obra_jf("2026")

    assert garantir_pasta_servidor(SimpleNamespace(commit=lambda: None), obra) == ""
    assert obra.pasta_servidor is None


def test_pagina_pergunta_o_ano_e_avisa_da_pasta_alheia() -> None:
    from app.ui.pages.producao_page import ProducaoPage

    converter = inspect.getsource(ProducaoPage._converter_orcamento)
    assert "_perguntar_ano_da_obra(" in converter
    assert "ano=ano_obra" in converter
    assert "dialog.selected_ano" not in converter  # o ano do orçamento não serve

    ano = inspect.getsource(ProducaoPage._perguntar_ano_da_obra)
    assert "ano_sugerido_para_obra(" in ano and "QInputDialog.getInt" in ano

    pasta = inspect.getsource(ProducaoPage._perguntar_criar_pasta_obra)
    assert pasta.index("pasta_de_outro_cliente(") < pasta.index(
        "processo.pasta_servidor = str(existente)"
    )
