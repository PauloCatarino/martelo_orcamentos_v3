"""Lista Material Integrada: exportar para PDF e para Excel (4.ª ronda, 29-11-2026).

- PDFs com reportlab: lista de peças e listagem por artigo em A3 horizontal (a por
  artigo com uma cor por artigo, como a LISTAGEM_por_Artigo do Excel), resumos de orlas,
  placas e lacagens em A4.
- Excel (openpyxl): a LISTAGEM_CUT_RITE com as colunas **pela ordem exata do Excel atual**
  (o Cut-Rite lê por essa ordem: o ID fica na coluna S), cabeçalho na linha 2 e dados a
  partir da 3, e as folhas de resumo.

Nada é apagado: um ficheiro que já existe passa para ``_ARQUIVO`` antes de ser escrito.
"""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from app.services import lista_material_integrada_service as lmi

# A ordem da LISTAGEM_CUT_RITE do Excel (chave na lista, título no Excel).
EXCEL_CUTRITE: tuple[tuple[str, str], ...] = (
    ("Descricao", "Descricao"), ("Material", "Material"), ("Comp.", "Comp"),
    ("Larg.", "Larg"), ("Qt.", "Qt"), ("Veio", "Veio"), ("Orla", "Orla"),
    ("Cliente", "Cliente"), ("Ref_Cliente", "Ref_Cliente"), ("Processo", "Processo"),
    ("Artigo", "Artigo"), ("Notas", "Notas"), ("Esp", "Esp"),
    ("Grafico Orlas", "Grafico Orlas"), ("Orla ESQ", "Orla ESQ"), ("Orla DIR", "Orla DIR"),
    ("Orla CIMA", "Orla CIMA"), ("Orla BAIXO", "Orla BAIXO"), ("ID", "ID"),
    ("CNC_1", "CNC_1"), ("CNC_2", "CNC_2"), ("Colar", "Colar"), ("+Comp", "+comp"),
    ("+Larg", "+Larg"), ("Esp.Mat", "Esp.Mat"), ("Esp.Final", "Esp.Final"),
    ("Tipo_Lacagem", "Tipo_Lacagem"),
)
# As colunas da LISTAGEM_por_Artigo do Excel.
POR_ARTIGO: tuple[tuple[str, str], ...] = (
    ("ID", "ID"), ("Artigo", "Artigo"), ("Descricao", "Descricao"), ("Material", "Material"),
    ("Qt.", "QT."), ("Comp.", "COMP"), ("Larg.", "LARG"), ("Cliente", "Cliente"),
    ("Enc_PHC", "Enc_PHC"), ("Ref_Cliente", "Ref_Cliente"), ("Notas", "Notas"),
    ("Orla ESQ", "ORLA ESQ"), ("Orla DIR", "ORLA DIR"), ("Orla CIMA", "ORLA CIMA"),
    ("Orla BAIXO", "ORLA BAIXO"), ("CNC_1", "CNC 1"), ("CNC_2", "CNC 2"),
)
# Uma cor clara por artigo (vai rodando), para os distinguir.
CORES_ARTIGO: tuple[str, ...] = (
    "#FDEBD0", "#D6EAF8", "#D5F5E3", "#FADBD8", "#E8DAEF", "#FCF3CF", "#D1F2EB",
    "#F6DDCC", "#EBDEF0", "#D4E6F1",
)
NUMEROS = {"Comp.", "Larg.", "Qt.", "Esp", "+Comp", "+Larg", "ID", "Esp.Mat", "Esp.Final"}


def valor_celula(lista: dict, linha: dict, coluna: str) -> str:
    if coluna == "Enc_PHC":
        return str((lista.get("cabecalho") or {}).get("enc_phc", ""))
    if coluna == "ID":
        return str(linha["id"])
    return lmi.valor(lista, linha, coluna)


def linhas_por_artigo(lista: dict) -> list[tuple[str, dict]]:
    """(artigo, linha) por artigo (ordem natural) e, dentro do artigo, pela ordem da lista."""
    return [(artigo, linha) for artigo, linhas in lmi.por_artigo(lista) for linha in linhas]


def cor_do_artigo(artigos: list[str], artigo: str) -> str:
    return CORES_ARTIGO[artigos.index(artigo) % len(CORES_ARTIGO)] if artigo in artigos else "#FFFFFF"


def guardar_antigo(destino: Path) -> None:
    """Se já existe, passa para ``_ARQUIVO`` com a data (nada é apagado)."""
    destino = Path(destino)
    if destino.exists():
        arquivo = destino.parent / "_ARQUIVO"
        arquivo.mkdir(parents=True, exist_ok=True)
        marca = datetime.now().strftime("%Y%m%d_%H%M%S")
        shutil.move(str(destino), str(arquivo / f"{destino.stem}_{marca}{destino.suffix}"))


def _numero(texto):
    try:
        valor = float(str(texto).replace(",", "."))
    except (TypeError, ValueError):
        return texto
    return int(valor) if valor == int(valor) else valor


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

def _pdf_tabela(destino: Path, titulo: str, lista: dict, cabecalhos: list[str],
                linhas: list[list[str]], *, a3: bool, fundos: list[str] | None = None,
                larguras: list[float] | None = None, nota: str = "") -> Path:
    from reportlab.lib import colors  # noqa: PLC0415
    from reportlab.lib.pagesizes import A3, A4, landscape  # noqa: PLC0415
    from reportlab.lib.styles import getSampleStyleSheet  # noqa: PLC0415
    from reportlab.lib.units import mm  # noqa: PLC0415
    from reportlab.platypus import (  # noqa: PLC0415
        LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle,
    )

    tamanho = landscape(A3) if a3 else landscape(A4)
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    guardar_antigo(destino)
    estilos = getSampleStyleSheet()
    pequeno = estilos["BodyText"].clone("pequeno", fontSize=7.5 if a3 else 7, leading=9)
    cab = lista.get("cabecalho") or {}
    obra = lista.get("obra", "")

    def rodape(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.drawString(12 * mm, 8 * mm, f"{obra} · {titulo} · Martelo V3 · "
                                           f"{datetime.now():%d-%m-%Y %H:%M}")
        canvas.drawRightString(tamanho[0] - 12 * mm, 8 * mm, f"Página {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(str(destino), pagesize=tamanho, leftMargin=10 * mm,
                            rightMargin=10 * mm, topMargin=10 * mm, bottomMargin=14 * mm,
                            title=f"{titulo} — {obra}", author="Martelo V3")
    historia = [
        Paragraph(f"<b>{titulo}</b> — {obra}", estilos["Heading2"]),
        Paragraph(
            f"Cliente: {cab.get('cliente', '')} · Ref. cliente: {cab.get('ref_cliente', '')} · "
            f"Processo: {cab.get('processo', '')} · Gravação do iMos: "
            f"{lista.get('gravacao_imos', '')}" + (f"<br/>{nota}" if nota else ""),
            pequeno,
        ),
        Spacer(1, 4 * mm),
    ]
    dados = [[Paragraph(f"<b>{c}</b>", pequeno) for c in cabecalhos]]
    dados += [[Paragraph(str(x).replace("&", "&amp;").replace("<", "&lt;"), pequeno)
               for x in linha] for linha in linhas]
    tabela = LongTable(dados, repeatRows=1, colWidths=larguras)
    estilo = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#8C6D4F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#B0A89F")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
    ]
    for i, fundo in enumerate(fundos or [], start=1):
        if fundo:
            estilo.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor(fundo)))
    tabela.setStyle(TableStyle(estilo))
    historia.append(tabela)
    doc.build(historia, onFirstPage=rodape, onLaterPages=rodape)
    return destino


def pdf_pecas(destino: Path, lista: dict, colunas_ocultas=()) -> Path:
    colunas = [c for c in lmi.COLUNAS if c not in set(colunas_ocultas)
               and c not in ("NCNO", "Grafico Orlas", "Cliente", "Ref_Cliente", "Processo")]
    linhas = [[valor_celula(lista, l, c) for c in colunas] for l in lmi.linhas_ativas(lista)]
    return _pdf_tabela(destino, "Lista de peças", lista,
                       [lmi.TITULOS.get(c, c) for c in colunas], linhas, a3=True)


def pdf_por_artigo(destino: Path, lista: dict) -> Path:
    pares = linhas_por_artigo(lista)
    artigos = list(dict.fromkeys(a for a, _ in pares))
    linhas = [[valor_celula(lista, l, c) for c, _ in POR_ARTIGO] for _, l in pares]
    fundos = [cor_do_artigo(artigos, a) for a, _ in pares]
    from reportlab.lib.units import mm  # noqa: PLC0415

    larguras = [9, 40, 36, 62, 9, 14, 13, 16, 13, 16, 42, 25, 25, 25, 25, 15, 15]
    total = sum(larguras)
    disponivel = 420 - 20
    larguras = [w * disponivel / total * mm for w in larguras]
    return _pdf_tabela(destino, "Listagem por artigo", lista, [t for _, t in POR_ARTIGO],
                       linhas, a3=True, fundos=fundos, larguras=larguras,
                       nota=f"{len(artigos)} artigos; cada artigo tem a sua cor.")


def pdf_orlas(destino: Path, lista: dict, refs: dict | None = None, margem: float = 0.10) -> Path:
    resumo = lmi.resumo_orlas(lista, margem)
    linhas = [[g["material"], g["orla"], str(g["lados"]), f"{g['ml']:.1f}",
               f"{g['ml_margem']:.1f}", ", ".join((refs or {}).get((g["material"], g["orla"]), []))]
              for g in resumo]
    return _pdf_tabela(destino, "Resumo de orlas", lista,
                       ["Material", "Orla", "Lados", "ML", f"ML c/ {margem:.0%}", "Ref PHC"],
                       linhas, a3=False)


def pdf_placas(destino: Path, lista: dict, placas: dict | None = None,
               desperdicio: float = 0.20) -> Path:
    linhas = []
    for g in lmi.resumo_placas(lista, desperdicio):
        placa = (placas or {}).get(g["material"])
        n = lmi.placas_estimadas(g["m2_desperdicio"], placa)
        linhas.append([g["material"], g["esp"], f"{g['pecas']:.0f}", f"{g['m2']:.2f}",
                       f"{g['m2_desperdicio']:.2f}",
                       f"{placa['comp']:.0f} x {placa['larg']:.0f}" if placa else "—",
                       str(n) if n else "—"])
    return _pdf_tabela(destino, "Resumo de placas", lista,
                       ["Material", "Esp", "Peças", "m²", f"m² c/ {desperdicio:.0%}",
                        "Placa (mm)", "Nº placas (estim.)"], linhas, a3=False)


def pdf_lacagens(destino: Path, lista: dict) -> Path:
    linhas = []
    for l in lmi.candidatas_lacagem(lista):
        v = l["v"]
        linhas.append([str(l["id"]), v.get("Descricao", ""), v.get("Material", ""),
                       v.get("Comp.", ""), v.get("Larg.", ""), v.get("Qt.", ""),
                       " / ".join(v.get(c, "") for c in lmi.COLUNAS_ORLA if v.get(c, "")),
                       v.get("Notas", ""), v.get("Tipo_Lacagem", "")])
    return _pdf_tabela(destino, "Lacagens", lista,
                       ["ID", "Descrição", "Material", "Comp", "Larg", "Qt", "Orlas", "Notas",
                        "Tipo_Lacagem"], linhas, a3=False)


# ---------------------------------------------------------------------------
# Excel
# ---------------------------------------------------------------------------

def excel(destino: Path, lista: dict, *, margem: float = 0.10, desperdicio: float = 0.20,
          placas: dict | None = None) -> Path:
    from openpyxl import Workbook  # noqa: PLC0415
    from openpyxl.styles import Font, PatternFill  # noqa: PLC0415

    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    guardar_antigo(destino)
    livro = Workbook()
    negrito = Font(bold=True)
    folha = livro.active
    folha.title = "LISTAGEM_CUT_RITE"
    for j, (_c, titulo) in enumerate(EXCEL_CUTRITE, start=1):
        folha.cell(row=2, column=j, value=titulo).font = negrito
    for i, linha in enumerate(lmi.linhas_ativas(lista), start=3):
        for j, (coluna, _t) in enumerate(EXCEL_CUTRITE, start=1):
            texto = valor_celula(lista, linha, coluna)
            folha.cell(row=i, column=j, value=_numero(texto) if coluna in NUMEROS else texto)
    folha.freeze_panes = "A3"

    folha = livro.create_sheet("LISTAGEM_por_Artigo")
    for j, (_c, titulo) in enumerate(POR_ARTIGO, start=1):
        folha.cell(row=4, column=j, value=titulo).font = negrito
    pares = linhas_por_artigo(lista)
    artigos = list(dict.fromkeys(a for a, _ in pares))
    for i, (artigo, linha) in enumerate(pares, start=5):
        fundo = PatternFill("solid", fgColor=cor_do_artigo(artigos, artigo).lstrip("#"))
        for j, (coluna, _t) in enumerate(POR_ARTIGO, start=1):
            texto = valor_celula(lista, linha, coluna)
            celula = folha.cell(row=i, column=j,
                                value=_numero(texto) if coluna in NUMEROS else texto)
            celula.fill = fundo
    folha.page_setup.orientation = "landscape"
    folha.page_setup.paperSize = folha.PAPERSIZE_A3

    folha = livro.create_sheet("ResumoOrlas")
    folha.append(["Material", "Orla", "Lados", "ML", f"ML c/ {margem:.0%}"])
    for g in lmi.resumo_orlas(lista, margem):
        folha.append([g["material"], g["orla"], g["lados"], round(g["ml"], 2),
                      round(g["ml_margem"], 2)])

    folha = livro.create_sheet("MP_Placas")
    folha.append(["Material", "Esp", "Peças", "M2", f"M2 c/ {desperdicio:.0%}", "Placa Comp",
                  "Placa Larg", "Nº placas (estim.)"])
    for g in lmi.resumo_placas(lista, desperdicio):
        placa = (placas or {}).get(g["material"])
        folha.append([g["material"], _numero(g["esp"]), g["pecas"], round(g["m2"], 3),
                      round(g["m2_desperdicio"], 3), placa["comp"] if placa else None,
                      placa["larg"] if placa else None,
                      lmi.placas_estimadas(g["m2_desperdicio"], placa)])

    folha = livro.create_sheet("Lacagem")
    folha.append(["ID", "Descricao", "Material", "Comp", "Larg", "Qt", "Notas", "Tipo_Lacagem"])
    for l in lmi.candidatas_lacagem(lista):
        v = l["v"]
        folha.append([l["id"], v.get("Descricao", ""), v.get("Material", ""),
                      _numero(v.get("Comp.", "")), _numero(v.get("Larg.", "")),
                      _numero(v.get("Qt.", "")), v.get("Notas", ""), v.get("Tipo_Lacagem", "")])
    for folha in livro.worksheets:
        folha.cell(row=1, column=1).font = negrito
    livro.save(destino)
    return destino
