"""Import / synchronise raw materials from the Excel file into def_materias_primas.

LEGADO. O Excel deixou de ser a fonte das materias-primas: o catalogo e agora
editado dentro do V3 (Orcamentos > Materias-Primas). Este script fica para o
carregamento inicial e para casos pontuais de carga em massa — correr uma
importacao sobre um catalogo ja editado escreveria por cima desse trabalho, e
por isso o script recusa-se a faze-lo sem ``--forcar``.

The Excel file was, until August 2026, the external source of raw materials. This script
reads ``TAB_MATERIAS_PRIMAS.xlsm`` and creates or updates rows in the internal
``def_materias_primas`` table, using ``ref_le`` as the synchronisation key.

It supports a ``--dry-run`` mode that analyses the file without writing.

openpyxl and the database session/settings are imported lazily, so the pure
helper functions (and this module) can be imported and unit tested without
openpyxl, without the real Excel file and without a database.

Usage:
    python scripts/import_materias_primas_excel.py --dry-run
    python scripts/import_materias_primas_excel.py
    python scripts/import_materias_primas_excel.py --excel-path "C:/path/TAB_MATERIAS_PRIMAS.xlsm"
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy.exc import SQLAlchemyError  # noqa: E402

from app.services.def_materia_prima_service import (  # noqa: E402
    CriarDefMateriaPrimaData,
    DefMateriaPrimaService,
    EditarDefMateriaPrimaData,
)

DEFAULT_FILENAME = "TAB_MATERIAS_PRIMAS.xlsm"
SYSTEM_SETTING_PASTA_MATERIAS_PRIMAS = "pasta_materias_primas"
PATH_SOURCE_MANUAL = "argumento manual"
PATH_SOURCE_SYSTEM_SETTING = "configuracao do sistema"
PATH_SOURCE_FALLBACK = "fallback"
HEADER_SCAN_LIMIT = 15
HEADER_MIN_NONEMPTY = 3
ORIGEM_DADOS = "EXCEL"
# A price or a board size below zero is always a typing mistake.
CAMPOS_NAO_NEGATIVOS = (
    "preco_tabela",
    "preco_liquido",
    "comprimento",
    "largura",
    "espessura",
)
# Without these columns the import would save materials with no key or no price.
COLUNAS_OBRIGATORIAS = {
    "ref_le": "Ref_LE",
    "descricao": "DESCRICAO_no_ORCAMENTO (ou DESCRICAO_do_PHC)",
    "preco_tabela": "PRECO_TABELA",
}

# Each model field maps to one or more normalized Excel header names, in order
# of preference. Header names come from docs/06_fase_6_analise_excel_materias_primas.md.
COLUMN_ALIASES = {
    "ref_le": ("refle",),
    "referencia_fornecedor": ("reffornecedor", "referenciafornecedor"),
    "descricao": ("descricaonoorcamento", "descricao"),
    "descricao_phc": ("descricaodophc",),
    "tipo_original_excel": ("tipo",),
    "familia_original_excel": ("familia",),
    # CORESP_ORLA_0_4 / CORESP_ORLA_1_0 (also accept the short CORESP_ORLA_0 / _1).
    "coresp_orla_0_4": ("coresporla04", "coresporla0"),
    "coresp_orla_1_0": ("coresporla10", "coresporla1"),
    "unidade": ("und", "unidade", "un"),
    "preco_tabela": ("precotabela", "preco"),
    "desconto": ("desc2", "desconto", "desc"),
    "margem": ("mrg", "margem"),
    "desperdicio_percentagem": ("desp", "desperdicio", "desperdiciopercentagem"),
    "preco_liquido": ("pliq", "precoliquido"),
    "comprimento": ("compmp", "comprimento", "comp"),
    "largura": ("largmp", "largura", "larg"),
    "espessura": ("espmp", "espessura", "esp"),
    "fornecedor": ("nomefornecedor", "fornecedor"),
    # Optional columns: older copies of the workbook do not have them yet, so
    # everything below must keep working when the column is missing.
    "tipo_preco": ("tipopreco",),
    "ativo": ("ativo", "activo"),
    "data_ultimo_preco": ("dataultimopreco",),
    "cor": ("cor",),
    "stock": ("stock",),
    "nome_fabricante": ("nomefabricante", "fabricante"),
    "ref_phc": ("refphc",),
}


@dataclass
class ImportSummary:
    """Counters for one import / sync run."""

    total: int = 0
    criadas: int = 0
    atualizadas: int = 0
    ignoradas_sem_ref_le: int = 0
    erros: int = 0
    avisos: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ExcelPathResolution:
    """Selected Excel path and the source that provided it."""

    path: Path
    source: str


def normalize_header(name: object) -> str:
    """Normalize a header name to an accent-free, alphanumeric-only key."""
    if name is None:
        return ""

    text = unicodedata.normalize("NFKD", str(name))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]", "", text.lower())


def to_text(value: object) -> str | None:
    """Return a trimmed string, or None when empty."""
    if value is None:
        return None

    text = str(value).strip()
    return text or None


def to_decimal(value: object) -> Decimal | None:
    """Convert a cell value into a Decimal, or None when not parseable."""
    if value is None or isinstance(value, bool):
        return None

    if isinstance(value, (int, float, Decimal)):
        try:
            return _finito(Decimal(str(value)))
        except InvalidOperation:
            return None

    text = str(value).strip()
    if not text:
        return None

    text = text.replace(" ", "").replace("\u20ac", "").replace("%", "")
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    else:
        text = text.replace(",", ".")

    try:
        return _finito(Decimal(text))
    except InvalidOperation:
        return None


def _finito(valor: Decimal) -> Decimal | None:
    """NaN and infinity are not numbers we can store."""
    return valor if valor.is_finite() else None


def to_date(value: object) -> date | None:
    """Convert a cell value into a date, or None when not parseable."""
    if value is None or isinstance(value, bool):
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    text = str(value).strip()
    if not text:
        return None

    for formato in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d", "%m-%d-%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(text, formato).date()
        except ValueError:
            continue

    return None


def to_bool_sim_nao(value: object) -> bool | None:
    """Read a SIM/NAO (or 1/0, TRUE/FALSE) cell, or None when empty/unknown."""
    if value is None:
        return None

    if isinstance(value, bool):
        return value

    text = to_text(value)
    if text is None:
        return None

    normalized = unicodedata.normalize("NFKD", text.upper())
    normalized = "".join(c for c in normalized if not unicodedata.combining(c))

    if normalized in ("SIM", "S", "1", "TRUE", "VERDADEIRO", "X"):
        return True
    if normalized in ("NAO", "N", "0", "FALSE", "FALSO"):
        return False

    return None


def detect_header_row(rows: list, min_nonempty: int = HEADER_MIN_NONEMPTY) -> int:
    """Return the index of the first row that looks like a header."""
    fallback_index: int | None = None
    ref_aliases = set(COLUMN_ALIASES["ref_le"])
    description_aliases = set(COLUMN_ALIASES["descricao"]) | set(COLUMN_ALIASES["descricao_phc"])

    for index, row in enumerate(rows):
        nonempty = sum(1 for cell in row if to_text(cell))
        normalized = {normalize_header(cell) for cell in row if to_text(cell)}

        if ref_aliases & normalized and description_aliases & normalized:
            return index

        if nonempty >= min_nonempty:
            fallback_index = index if fallback_index is None else fallback_index

    return fallback_index or 0


def build_column_map(headers: list) -> dict:
    """Map each model field to the index of its Excel column (or None)."""
    normalized = [normalize_header(header) for header in headers]
    column_map: dict[str, int | None] = {}

    for field_name, aliases in COLUMN_ALIASES.items():
        index = None
        for alias in aliases:
            if alias in normalized:
                index = normalized.index(alias)
                break
        column_map[field_name] = index

    return column_map


def extract_row(row: tuple, column_map: dict) -> dict:
    """Extract the mapped values from one Excel data row."""

    def cell(field_name: str) -> object:
        index = column_map.get(field_name)
        if index is None or index >= len(row):
            return None
        return row[index]

    erros: list[str] = []

    def numero(field_name: str) -> Decimal | None:
        # A filled cell that is not a number is an ERROR of the line, not an
        # empty value: silently saving "no price" hid typos and swapped columns.
        bruto = cell(field_name)
        valor = to_decimal(bruto)
        coluna = (column_map.get(field_name) or 0) + 1
        if valor is None and to_text(bruto) is not None:
            erros.append(
                f"coluna {coluna} ({field_name}): \u00ab{to_text(bruto)}\u00bb nao e um numero"
            )
        elif valor is not None and valor < 0 and field_name in CAMPOS_NAO_NEGATIVOS:
            erros.append(f"coluna {coluna} ({field_name}): valor negativo ({valor})")
        return valor

    descricao = to_text(cell("descricao")) or to_text(cell("descricao_phc"))

    return {
        "_erros": erros,
        "ref_le": to_text(cell("ref_le")),
        "referencia_fornecedor": to_text(cell("referencia_fornecedor")),
        "descricao": descricao,
        "tipo_original_excel": to_text(cell("tipo_original_excel")),
        "familia_original_excel": to_text(cell("familia_original_excel")),
        "coresp_orla_0_4": to_text(cell("coresp_orla_0_4")),
        "coresp_orla_1_0": to_text(cell("coresp_orla_1_0")),
        "unidade": to_text(cell("unidade")),
        "preco_tabela": numero("preco_tabela"),
        "desconto": numero("desconto"),
        "margem": numero("margem"),
        "desperdicio_percentagem": numero("desperdicio_percentagem"),
        "preco_liquido": numero("preco_liquido"),
        "comprimento": numero("comprimento"),
        "largura": numero("largura"),
        "espessura": numero("espessura"),
        "fornecedor": to_text(cell("fornecedor")),
        # Optional columns (absent in older copies of the workbook).
        "tipo_preco": to_text(cell("tipo_preco")),
        "ativo": to_bool_sim_nao(cell("ativo")),
        "data_ultimo_preco": to_date(cell("data_ultimo_preco")),
        "cor": to_text(cell("cor")),
        "stock": to_bool_sim_nao(cell("stock")),
        "nome_fabricante": to_text(cell("nome_fabricante")),
        "ref_phc": to_text(cell("ref_phc")),
    }


def build_linhas_excel(headers: list, linhas_numeradas: list) -> list:
    """Build the LinhaExcel objects the validation rules work on.

    ``linhas_numeradas`` holds ``(numero_da_linha_no_excel, row)`` pairs, so
    every finding can point the user at the exact line to fix.
    """
    from app.domain.materias_primas_validacao import LinhaExcel

    column_map = build_column_map(headers)
    linhas = []

    for numero, row in linhas_numeradas:
        values = extract_row(row, column_map)
        linhas.append(
            LinhaExcel(
                numero=numero,
                ref_le=values["ref_le"],
                descricao=values["descricao"],
                familia=values["familia_original_excel"],
                tipo=values["tipo_original_excel"],
                unidade=values["unidade"],
                preco_tabela=values["preco_tabela"],
                preco_liquido=values["preco_liquido"],
                espessura=values["espessura"],
                coresp_orla_0_4=values["coresp_orla_0_4"],
                coresp_orla_1_0=values["coresp_orla_1_0"],
                tipo_preco=values["tipo_preco"],
                ativo=values["ativo"],
                data_ultimo_preco=values["data_ultimo_preco"],
            )
        )

    return linhas


def colunas_obrigatorias_em_falta(headers: list) -> list[str]:
    """Names of the mandatory columns that the header line does not have."""
    column_map = build_column_map(headers)
    em_falta = []
    for campo, nome in COLUNAS_OBRIGATORIAS.items():
        tem = column_map.get(campo) is not None
        if campo == "descricao":
            tem = tem or column_map.get("descricao_phc") is not None
        if not tem:
            em_falta.append(nome)
    return em_falta


def run_import(
    service,
    headers: list,
    data_rows: list,
    dry_run: bool,
    numeros_linha: list | None = None,
) -> ImportSummary:
    """Create or update raw materials from the rows, using ref_le as key.

    tipo_martelo and familia_martelo are intentionally left empty in this phase,
    for a later cleanup/mapping phase.

    ``numeros_linha`` are the real Excel line numbers of ``data_rows`` (from
    ``read_rows_numeradas``), so each error can point at the line to fix.

    Everything is saved with ONE commit at the end: if the import breaks half
    way (database error or any exception), nothing stays saved. Lines with
    errors are skipped and reported; the good ones are saved.
    """
    summary = ImportSummary()
    column_map = build_column_map(headers)
    linhas_por_ref: dict[str, list[str]] = {}

    # shortcut: o servico faz commit em cada criar/editar; aqui troca-se esse
    # commit por flush e faz-se um so no fim. Se o servico ganhar ``commit=False``,
    # usar isso em vez desta troca.
    session = getattr(service, "session", None)
    commit_real = getattr(session, "commit", None)
    adiar_commit = not dry_run and commit_real is not None
    if adiar_commit:
        session.commit = session.flush

    try:
        for posicao, row in enumerate(data_rows):
            summary.total += 1
            values = extract_row(row, column_map)
            ref_le = values["ref_le"]
            if numeros_linha is not None:
                linha = f"linha {numeros_linha[posicao]}"
            else:
                linha = f"linha de dados {posicao + 1}"

            if not ref_le:
                summary.ignoradas_sem_ref_le += 1
                continue

            linhas_por_ref.setdefault(ref_le.strip().upper(), []).append(linha)

            if not values["descricao"]:
                summary.erros += 1
                summary.avisos.append(
                    f"{linha}, ref_le {ref_le}: sem descricao, linha ignorada"
                )
                continue

            if values["_erros"]:
                summary.erros += 1
                summary.avisos.append(
                    f"{linha}, ref_le {ref_le}: "
                    + "; ".join(values["_erros"])
                    + " - linha ignorada"
                )
                continue

            try:
                existing = service.obter_por_ref_le(ref_le)

                if dry_run:
                    if existing is not None:
                        summary.atualizadas += 1
                    else:
                        summary.criadas += 1
                    continue

                if existing is not None:
                    service.editar_materia_prima(
                        existing.id, _editar_data(values, existing)
                    )
                    summary.atualizadas += 1
                else:
                    service.criar_materia_prima(_criar_data(values))
                    summary.criadas += 1
            except ValueError as error:
                summary.erros += 1
                summary.avisos.append(f"{linha}, ref_le {ref_le}: {error}")
            except SQLAlchemyError as error:
                raise RuntimeError(
                    f"Importacao cancelada na {linha} (ref_le {ref_le}): "
                    f"nada foi gravado. Motivo: {error}"
                ) from error

        if adiar_commit:
            commit_real()
    except BaseException:
        if adiar_commit:
            session.rollback()
        raise
    finally:
        if adiar_commit:
            session.commit = commit_real

    for ref, linhas in linhas_por_ref.items():
        if len(linhas) > 1:
            summary.avisos.append(
                f"AVISO: ref_le {ref} repetida no ficheiro ({', '.join(linhas)}); "
                "ficou a valer a ultima"
            )

    return summary


def get_default_excel_path(session) -> Path:
    """Return the configured Excel path, or the current-directory fallback."""
    return get_default_excel_path_resolution(session).path


def get_default_excel_path_resolution(session) -> ExcelPathResolution:
    """Return the default Excel path and its source."""
    from app.services.system_setting_service import SystemSettingService

    configured_folder = SystemSettingService(session).obter_valor(
        SYSTEM_SETTING_PASTA_MATERIAS_PRIMAS,
        default=None,
    )
    configured_folder = (configured_folder or "").strip()

    if configured_folder:
        return ExcelPathResolution(
            path=Path(configured_folder) / DEFAULT_FILENAME,
            source=PATH_SOURCE_SYSTEM_SETTING,
        )

    return ExcelPathResolution(
        path=Path.cwd() / DEFAULT_FILENAME,
        source=PATH_SOURCE_FALLBACK,
    )


def resolve_excel_path(
    session=None,
    override: str | Path | None = None,
) -> ExcelPathResolution | None:
    """Return the selected existing Excel path, or None when it is missing."""
    if override:
        resolution = ExcelPathResolution(path=Path(override), source=PATH_SOURCE_MANUAL)
    elif session is not None:
        resolution = get_default_excel_path_resolution(session)
    else:
        resolution = ExcelPathResolution(
            path=Path.cwd() / DEFAULT_FILENAME,
            source=PATH_SOURCE_FALLBACK,
        )

    if resolution.path.is_file():
        return resolution

    return None


def read_rows(path: str | Path) -> tuple[list, list]:
    """Read the workbook and return (headers, data_rows)."""
    headers, linhas_numeradas = read_rows_numeradas(path)
    return headers, [row for _, row in linhas_numeradas]


def read_rows_numeradas(path: str | Path) -> tuple[list, list]:
    """Read the workbook and return (headers, [(numero_no_excel, row), ...]).

    The row number is the real Excel line, which is what the user sees when the
    verification report asks to fix "linha 93".
    """
    openpyxl = _require_openpyxl()
    from zipfile import BadZipFile

    from openpyxl.utils.exceptions import InvalidFileException

    try:
        workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    except (BadZipFile, InvalidFileException) as error:
        raise RuntimeError(
            "O ficheiro n\u00e3o \u00e9 um Excel v\u00e1lido (.xlsx/.xlsm)."
        ) from error
    try:
        worksheet = workbook.worksheets[0]
        all_rows = [tuple(row) for row in worksheet.iter_rows(values_only=True)]
    finally:
        workbook.close()

    header_index = detect_header_row(all_rows[:HEADER_SCAN_LIMIT])
    headers = (
        [to_text(cell) or "" for cell in all_rows[header_index]] if all_rows else []
    )
    em_falta = colunas_obrigatorias_em_falta(headers)
    if em_falta:
        raise RuntimeError(
            "O Excel n\u00e3o tem a(s) coluna(s) obrigat\u00f3ria(s): "
            + ", ".join(em_falta)
            + f". O cabe\u00e7alho foi procurado nas linhas 1 a {HEADER_SCAN_LIMIT} "
            f"(usada a linha {header_index + 1}). Nada foi importado."
        )
    linhas_numeradas = [
        # +1 because Excel lines are 1-based and the header is itself a line.
        (index + 1, row)
        for index, row in enumerate(all_rows)
        if index > header_index and any(to_text(cell) for cell in row)
    ]
    return headers, linhas_numeradas


def importar_materias_primas(session, override: str | Path | None = None) -> ImportSummary:
    """Resolve the configured Excel, read it and import/sync raw materials.

    Reuses the same logic as the CLI (upsert by ref_le, no duplicates). Raises
    FileNotFoundError when the Excel is missing and RuntimeError when openpyxl is
    unavailable, so the caller (CLI or UI) can show a friendly message.
    """
    resolution = resolve_excel_path(session=session, override=override)
    if resolution is None:
        expected = (
            ExcelPathResolution(path=Path(override), source=PATH_SOURCE_MANUAL)
            if override
            else get_default_excel_path_resolution(session)
        )
        raise FileNotFoundError(str(expected.path))

    headers, data_rows = read_rows(resolution.path)
    service = DefMateriaPrimaService(session)
    return run_import(service, headers, data_rows, dry_run=False)


def analisar_materias_primas(session, override: str | Path | None = None):
    """Verify the configured Excel without writing anything to the database.

    Returns ``(caminho, relatorio)``. Raises FileNotFoundError when the Excel is
    missing and RuntimeError when openpyxl is unavailable, exactly like
    ``importar_materias_primas``, so the caller can show the same messages.
    """
    from app.domain.materias_primas_validacao import validar_linhas

    resolution = resolve_excel_path(session=session, override=override)
    if resolution is None:
        expected = (
            ExcelPathResolution(path=Path(override), source=PATH_SOURCE_MANUAL)
            if override
            else get_default_excel_path_resolution(session)
        )
        raise FileNotFoundError(str(expected.path))

    headers, linhas_numeradas = read_rows_numeradas(resolution.path)
    linhas = build_linhas_excel(headers, linhas_numeradas)
    existentes = DefMateriaPrimaService(session).listar_materias_primas()

    return resolution.path, validar_linhas(linhas, existentes)


def print_summary(summary: ImportSummary, dry_run: bool) -> None:
    """Print the final user-facing import summary."""
    modo = "DRY-RUN (sem gravar)" if dry_run else "IMPORTACAO REAL"
    print(f"Modo: {modo}")
    print(f"Total de linhas lidas: {summary.total}")
    print(f"Criadas: {summary.criadas}")
    print(f"Atualizadas: {summary.atualizadas}")
    print(f"Ignoradas (sem ref_le): {summary.ignoradas_sem_ref_le}")
    print(f"Erros/avisos: {summary.erros}")
    for aviso in summary.avisos[:20]:
        print(f"  - {aviso}")
    if len(summary.avisos) > 20:
        print(f"  ... e mais {len(summary.avisos) - 20} avisos")


def parse_args(argv: list | None = None) -> argparse.Namespace:
    """Parse command-line arguments for the import script."""
    parser = argparse.ArgumentParser(
        description="Importar materias-primas do Excel para def_materias_primas.",
    )
    parser.add_argument(
        "legacy_excel_path",
        nargs="?",
        help="Caminho manual do Excel, mantido por compatibilidade.",
    )
    parser.add_argument(
        "--excel-path",
        dest="excel_path",
        help="Caminho manual do ficheiro TAB_MATERIAS_PRIMAS.xlsm.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Analisa o ficheiro sem gravar na base de dados.",
    )
    parser.add_argument(
        "--forcar",
        action="store_true",
        help=(
            "Importar mesmo que o catalogo ja tenha sido editado no V3 "
            "(escreve por cima desse trabalho)."
        ),
    )
    return parser.parse_args(sys.argv[1:] if argv is None else argv)


def contar_editadas_no_v3(service) -> int:
    """Quantas materias-primas ja foram editadas dentro do V3.

    E o sinal de que o Excel deixou de ser a fonte: importar por cima delas
    perderia o que la foi feito.
    """
    from app.services.def_materia_prima_service import ORIGEM_DADOS_V3

    return sum(
        1
        for materia in service.listar_materias_primas()
        if materia.origem_dados == ORIGEM_DADOS_V3
    )


def main(argv: list | None = None) -> int:
    """Resolve the Excel file, read it and import / sync the rows."""
    args = parse_args(argv)
    override = args.excel_path or args.legacy_excel_path

    from app.config.settings import settings
    from app.db.session import SessionLocal

    _ = settings.database_url

    with SessionLocal() as session:
        resolution = resolve_excel_path(session=session, override=override)
        expected = (
            ExcelPathResolution(path=Path(override), source=PATH_SOURCE_MANUAL)
            if override
            else get_default_excel_path_resolution(session)
        )

        print(f"Origem do caminho Excel: {expected.source}")
        print(f"Caminho usado para procurar o Excel: {expected.path}")

        if resolution is None:
            print("Ficheiro Excel de materias-primas nao encontrado.")
            print(f"Procurado em: {expected.path}")
            print("Indique o caminho como argumento, por exemplo:")
            print(
                '  python scripts/import_materias_primas_excel.py '
                '--excel-path "C:/caminho/TAB_MATERIAS_PRIMAS.xlsm" --dry-run'
            )
            return 1

        try:
            headers, linhas_numeradas = read_rows_numeradas(resolution.path)
        except RuntimeError as error:
            print(str(error))
            return 1

        service = DefMateriaPrimaService(session)

        editadas = contar_editadas_no_v3(service)
        if editadas and not args.dry_run and not args.forcar:
            print(
                f"RECUSADO: {editadas} materias-primas ja foram editadas dentro do "
                "V3.\nO Excel deixou de ser a fonte do catalogo; importar agora "
                "escreveria por cima desse trabalho.\nSe e mesmo isso que quer, "
                "repita com --forcar (ou use --dry-run para so ver)."
            )
            return 1

        try:
            summary = run_import(
                service,
                headers,
                [row for _, row in linhas_numeradas],
                args.dry_run,
                numeros_linha=[numero for numero, _ in linhas_numeradas],
            )
        except RuntimeError as error:
            print(str(error))
            return 1

    print(f"Ficheiro: {resolution.path}")
    print_summary(summary, args.dry_run)
    return 0


def _percentagem(valor: Decimal | None) -> Decimal | None:
    """Guardar percentagens humanas (20), não fracções (0,2).

    No Excel as colunas estão formatadas como percentagem, por isso a célula
    traz 0,2 para 20%. A base de dados passou a guardar percentagem humana.
    """
    from app.domain.numeros import normalize_percentagem_humana

    return normalize_percentagem_humana(valor)


def _tipo_preco(valor: str | None) -> str:
    """TIPO_PRECO do Excel, ou TABELA quando a coluna não existe / vem vazia."""
    from app.domain.materia_prima_types import (
        TIPO_PRECO_TABELA,
        TIPOS_PRECO_VALIDOS,
    )

    normalizado = (valor or "").strip().upper()
    return normalizado if normalizado in TIPOS_PRECO_VALIDOS else TIPO_PRECO_TABELA


def _criar_data(values: dict) -> CriarDefMateriaPrimaData:
    return CriarDefMateriaPrimaData(
        descricao=values["descricao"],
        ref_le=values["ref_le"],
        referencia_fornecedor=values["referencia_fornecedor"],
        tipo_original_excel=values["tipo_original_excel"],
        familia_original_excel=values["familia_original_excel"],
        coresp_orla_0_4=values["coresp_orla_0_4"],
        coresp_orla_1_0=values["coresp_orla_1_0"],
        desperdicio_percentagem=_percentagem(values["desperdicio_percentagem"]),
        unidade=values["unidade"],
        preco_tabela=values["preco_tabela"],
        desconto=_percentagem(values["desconto"]),
        margem=_percentagem(values["margem"]),
        preco_liquido=values["preco_liquido"],
        tipo_preco=_tipo_preco(values["tipo_preco"]),
        data_ultimo_preco=values["data_ultimo_preco"],
        stock=values["stock"],
        cor=values["cor"],
        nome_fabricante=values["nome_fabricante"],
        ref_phc=values["ref_phc"],
        comprimento=values["comprimento"],
        largura=values["largura"],
        espessura=values["espessura"],
        fornecedor=values["fornecedor"],
        origem_dados=ORIGEM_DADOS,
        # The ATIVO column is optional: without it, a new material is active.
        ativo=True if values["ativo"] is None else values["ativo"],
    )


def _editar_data(values: dict, existing) -> EditarDefMateriaPrimaData:
    return EditarDefMateriaPrimaData(
        descricao=values["descricao"],
        ref_le=values["ref_le"],
        referencia_fornecedor=values["referencia_fornecedor"],
        tipo_original_excel=values["tipo_original_excel"],
        familia_original_excel=values["familia_original_excel"],
        tipo_martelo=existing.tipo_martelo,
        familia_martelo=existing.familia_martelo,
        coresp_orla_0_4=values["coresp_orla_0_4"],
        coresp_orla_1_0=values["coresp_orla_1_0"],
        desperdicio_percentagem=_percentagem(values["desperdicio_percentagem"]),
        unidade=values["unidade"],
        preco_tabela=values["preco_tabela"],
        desconto=_percentagem(values["desconto"]),
        margem=_percentagem(values["margem"]),
        preco_liquido=values["preco_liquido"],
        tipo_preco=_tipo_preco(values["tipo_preco"]),
        data_ultimo_preco=values["data_ultimo_preco"],
        stock=values["stock"],
        cor=values["cor"],
        nome_fabricante=values["nome_fabricante"],
        ref_phc=values["ref_phc"],
        comprimento=values["comprimento"],
        largura=values["largura"],
        espessura=values["espessura"],
        fornecedor=values["fornecedor"],
        origem_dados=ORIGEM_DADOS,
        # Without the ATIVO column the state kept in the Martelo wins, so an
        # older copy of the workbook never reactivates what was disabled here.
        ativo=existing.ativo if values["ativo"] is None else values["ativo"],
    )


def _require_openpyxl():
    try:
        import openpyxl
    except ImportError as error:
        raise RuntimeError(
            "openpyxl nao esta instalado. Instale com: pip install openpyxl"
        ) from error

    return openpyxl


if __name__ == "__main__":
    raise SystemExit(main())
