"""Auditoria 26-12-2026, achados 23a e 23b: importações que gravavam lixo.

23a — importador de matérias-primas (``scripts/import_materias_primas_excel``).
23b — ``numero`` dos catálogos de fornecedores inventava preços.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

import pytest
from sqlalchemy.exc import OperationalError

from app.services.catalogos.base import numero
from scripts import import_materias_primas_excel as importer

CABECALHO = ["Ref_LE", "DESCRICAO_no_ORCAMENTO", "PRECO_TABELA", "COMP_MP", "ESP_MP"]


# ----------------------------------------------------------------- 23b


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        ("7,94", Decimal("7.94")),
        ("1.234,56", Decimal("1234.56")),
        ("1,234.56", Decimal("1234.56")),
        ("7.94 €", Decimal("7.94")),
        ("7.94 €/m2", Decimal("7.94")),
        ("1,5 EUR", Decimal("1.5")),
        (" 12 % ", Decimal("12")),
        ("-5", Decimal("-5")),
        (7.94, Decimal("7.94")),
        (3, Decimal("3")),
        (Decimal("0"), Decimal("0")),
    ],
)
def test_numero_continua_a_ler_os_precos_normais(valor, esperado) -> None:
    assert numero(valor) == esperado


@pytest.mark.parametrize(
    "valor",
    [
        "1e3",
        "12mm",
        "0x10",
        "abc",
        "sob consulta",
        "7.94/m2",
        "",
        "-",
        ",",
        float("nan"),
        float("inf"),
        Decimal("NaN"),
        Decimal("Infinity"),
        None,
        True,
    ],
)
def test_numero_nao_inventa_precos(valor) -> None:
    assert numero(valor) is None


# ----------------------------------------------------------------- 23a


@dataclass
class _Existente:
    id: int
    tipo_martelo: str | None = None
    familia_martelo: str | None = None
    ativo: bool = True


class _SessaoFalsa:
    def __init__(self) -> None:
        self.commits = 0
        self.flushes = 0
        self.rollbacks = 0

    def commit(self) -> None:
        self.commits += 1

    def flush(self) -> None:
        self.flushes += 1

    def rollback(self) -> None:
        self.rollbacks += 1


class _ServicoFalso:
    """Como o serviço verdadeiro: faz ``session.commit()`` em cada gravação."""

    def __init__(self, rebenta_na: int | None = None) -> None:
        self.session = _SessaoFalsa()
        self.criadas: list = []
        self.rebenta_na = rebenta_na

    def obter_por_ref_le(self, ref_le: str):
        return None

    def criar_materia_prima(self, data) -> None:
        if self.rebenta_na is not None and len(self.criadas) + 1 == self.rebenta_na:
            raise OperationalError("INSERT", {}, Exception("ligação perdida"))
        self.criadas.append(data)
        self.session.commit()

    def editar_materia_prima(self, id: int, data) -> None:  # pragma: no cover
        self.session.commit()


def test_um_so_commit_no_fim() -> None:
    servico = _ServicoFalso()
    linhas = [(f"PLC000{i}", f"Material {i}", "10", "2800", "19") for i in range(1, 5)]

    resumo = importer.run_import(servico, CABECALHO, linhas, dry_run=False)

    assert resumo.criadas == 4
    assert servico.session.commits == 1
    assert servico.session.rollbacks == 0


def test_erro_da_base_a_meio_nada_fica_gravado() -> None:
    servico = _ServicoFalso(rebenta_na=4)
    linhas = [(f"PLC000{i}", f"Material {i}", "10", "2800", "19") for i in range(1, 7)]

    with pytest.raises(RuntimeError, match="nada foi gravado"):
        importer.run_import(
            servico, CABECALHO, linhas, dry_run=False, numeros_linha=list(range(2, 8))
        )

    assert servico.session.commits == 0
    assert servico.session.rollbacks == 1
    # O commit da sessão volta a ser o verdadeiro depois da importação.
    servico.session.commit()
    assert servico.session.commits == 1


def test_celula_que_nao_e_numero_e_erro_da_linha() -> None:
    servico = _ServicoFalso()
    linhas = [
        ("PLC0001", "Bom", "12,50", "2800", "19"),
        ("PLC0002", "Preço em texto", "abc", "2800", "19"),
        ("PLC0003", "Medida com unidade", "10", "2750mm", "19"),
        ("PLC0004", "Preço negativo", -5, "2800", "19"),
        ("PLC0005", "Comprimento negativo", "10", -100, "19"),
        ("PLC0006", "NaN", float("nan"), "2800", "19"),
        ("PLC0007", "Sem preço (vazio) é permitido", None, "2800", "19"),
    ]

    resumo = importer.run_import(
        servico, CABECALHO, linhas, dry_run=False, numeros_linha=list(range(2, 9))
    )

    assert [m.ref_le for m in servico.criadas] == ["PLC0001", "PLC0007"]
    assert resumo.criadas == 2
    assert resumo.erros == 5
    texto = "\n".join(resumo.avisos)
    assert "linha 3, ref_le PLC0002" in texto
    assert "coluna 3 (preco_tabela)" in texto
    assert "«abc»" in texto
    assert "linha 4, ref_le PLC0003: coluna 4 (comprimento)" in texto
    assert "linha 5, ref_le PLC0004: coluna 3 (preco_tabela): valor negativo" in texto
    assert "linha 6, ref_le PLC0005: coluna 4 (comprimento): valor negativo" in texto
    assert "linha 7, ref_le PLC0006" in texto


def test_referencia_repetida_da_aviso_com_as_linhas() -> None:
    servico = _ServicoFalso()
    linhas = [
        ("PLC0001", "Primeira", "10", None, None),
        ("PLC0002", "Outra", "10", None, None),
        ("plc0001", "Repetida", "11", None, None),
    ]

    resumo = importer.run_import(
        servico, CABECALHO, linhas, dry_run=True, numeros_linha=[2, 3, 4]
    )

    repetidas = [aviso for aviso in resumo.avisos if "repetida" in aviso]
    assert len(repetidas) == 1
    assert "PLC0001" in repetidas[0]
    assert "linha 2, linha 4" in repetidas[0]
    assert resumo.erros == 0


def _gravar_excel(caminho, linhas) -> None:
    from openpyxl import Workbook

    livro = Workbook()
    folha = livro.active
    for linha in linhas:
        folha.append(linha)
    livro.save(caminho)


@pytest.mark.parametrize(
    ("cabecalho", "falta"),
    [
        (["DESCRICAO_no_ORCAMENTO", "PRECO_TABELA", "TIPO"], "Ref_LE"),
        (["Ref_LE", "PRECO_TABELA", "TIPO"], "DESCRICAO_no_ORCAMENTO"),
        (["Ref_LE", "DESCRICAO_no_ORCAMENTO", "TIPO"], "PRECO_TABELA"),
    ],
)
def test_falta_coluna_obrigatoria_para_com_erro_claro(tmp_path, cabecalho, falta) -> None:
    ficheiro = tmp_path / "mp.xlsx"
    _gravar_excel(ficheiro, [cabecalho, ["a", "b", "c"]])

    with pytest.raises(RuntimeError) as info:
        importer.read_rows_numeradas(ficheiro)

    assert falta in str(info.value)
    assert "linhas 1 a 15" in str(info.value)


def test_cabecalho_longe_demais_ou_ficheiro_vazio_tambem_param(tmp_path) -> None:
    longe = tmp_path / "longe.xlsx"
    _gravar_excel(longe, [["nota"]] * 19 + [CABECALHO, ["PLC0001", "x", 1, 2, 3]])
    with pytest.raises(RuntimeError, match="Ref_LE"):
        importer.read_rows_numeradas(longe)

    vazio = tmp_path / "vazio.xlsx"
    _gravar_excel(vazio, [])
    with pytest.raises(RuntimeError, match="Ref_LE"):
        importer.read_rows_numeradas(vazio)


def test_excel_bom_le_se_como_dantes(tmp_path) -> None:
    ficheiro = tmp_path / "mp.xlsx"
    _gravar_excel(ficheiro, [["Tabela"], CABECALHO, ["PLC0001", "x", 1, 2, 3]])

    cabecalho, linhas = importer.read_rows_numeradas(ficheiro)

    assert cabecalho == CABECALHO
    assert linhas == [(3, ("PLC0001", "x", 1, 2, 3))]


def test_ficheiro_que_nao_e_excel_tem_mensagem_clara(tmp_path) -> None:
    texto = tmp_path / "falso.xlsx"
    texto.write_text("isto não é um Excel", encoding="utf-8")
    csv = tmp_path / "dados.csv"
    csv.write_text("a;b;c", encoding="utf-8")

    for ficheiro in (texto, csv):
        with pytest.raises(RuntimeError) as info:
            importer.read_rows_numeradas(ficheiro)
        assert str(info.value) == "O ficheiro não é um Excel válido (.xlsx/.xlsm)."
