"""PDF (A3 deitado) e Excel do «Custo da obra» da Lista Material Integrada.

A3 deitado (decisão minha, pedida pelo Paulo a 01-12-2026: «ver se fica melhor na horizontal
ou vertical»): o resumo e o mini painel cabem lado a lado, como no ecrã, e a tabela das linhas
tem 10 colunas que ao alto ficariam apertadas. Só para dentro: não sai para a fábrica.
"""

from __future__ import annotations

from pathlib import Path

from app.services import lista_material_custo_service as c
from app.services.lista_material_integrada_export import (
    MARGEM_BAIXO_MM, MARGEM_CIMA_MM, MARGEM_LADO_MM, cabecalho_obra, canvas_numerado,
    guardar_antigo,
)

CASTANHO, CASTANHO_M, AREIA, BEGE = "#5A3E2B", "#8B6F4E", "#EFE7DA", "#F7F2EA"


def _num(v: float, casas: int = 2) -> str:
    return c._num(v, casas)


def _grafico_barra(largura: float, partes: list[tuple[str, float, str]], titulo: str):
    """Barra empilhada + legenda (reportlab), como o mini painel."""
    from reportlab.graphics.shapes import Drawing, Rect, String  # noqa: PLC0415
    from reportlab.lib.colors import HexColor  # noqa: PLC0415

    total = sum(v for _n, v, _c in partes) or 1
    linhas_legenda = (len(partes) + 2) // 3
    d = Drawing(largura, 46 + 12 * linhas_legenda)
    topo = d.height
    d.add(String(0, topo - 11, titulo, fontName="Helvetica-Bold", fontSize=9, fillColor=HexColor(CASTANHO)))
    x = 0.0
    for _n, v, cor in partes:
        w = largura * v / total
        d.add(Rect(x, topo - 36, max(w - 1, 0), 18, fillColor=HexColor(cor), strokeColor=None))
        x += w
    for i, (nome, v, cor) in enumerate(partes):
        col, lin = i % 3, i // 3
        xx, yy = col * largura / 3, topo - 50 - lin * 12
        d.add(Rect(xx, yy, 7, 7, fillColor=HexColor(cor), strokeColor=None))
        d.add(String(xx + 10, yy, f"{nome} {v / total * 100:.0f} %", fontName="Helvetica", fontSize=7.5))
    return d


def _grafico_linhas(largura: float, dados: list[tuple[str, float, float | None, str]], titulo: str,
                    unidade: str):
    """Barras horizontais (nome, valor, estimado ou None, cor)."""
    from reportlab.graphics.shapes import Drawing, Rect, String  # noqa: PLC0415
    from reportlab.lib.colors import HexColor  # noqa: PLC0415

    altura_linha = 13
    d = Drawing(largura, 20 + altura_linha * max(len(dados), 1))
    topo = d.height
    d.add(String(0, topo - 11, titulo, fontName="Helvetica-Bold", fontSize=9, fillColor=HexColor(CASTANHO)))
    maximo = max([max(v, e or 0) for _n, v, e, _c in dados] or [1]) or 1
    rotulo, barra = 150, largura - 150 - 70
    for i, (nome, v, e, cor) in enumerate(dados):
        y = topo - 26 - i * altura_linha
        d.add(String(rotulo - 4, y + 2, nome[:30], fontName="Helvetica", fontSize=7.5, textAnchor="end"))
        if e:
            d.add(Rect(rotulo, y, barra * e / maximo, 10, fillColor=HexColor("#D9CFC2"), strokeColor=None))
        d.add(Rect(rotulo, y + (3 if e else 0), barra * v / maximo, 4 if e else 10,
                   fillColor=HexColor(cor), strokeColor=None))
        texto = c.eur(v) if unidade == "€" else f"{_num(v, 1)}" + (f"/{_num(e, 1)}" if e else "") + " h"
        d.add(String(rotulo + barra * max(v, e or 0) / maximo + 3, y + 2, texto, fontName="Helvetica",
                     fontSize=7, fillColor=HexColor("#4A4641")))
    return d


def pdf_custo(destino: Path, lista: dict, linhas: list[c.LinhaCusto], resumo: c.Resumo,
              orcamento: dict | None = None) -> Path:
    from reportlab.lib import colors  # noqa: PLC0415
    from reportlab.lib.colors import HexColor  # noqa: PLC0415
    from reportlab.lib.pagesizes import A3, landscape  # noqa: PLC0415
    from reportlab.lib.styles import getSampleStyleSheet  # noqa: PLC0415
    from reportlab.lib.units import mm  # noqa: PLC0415
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle  # noqa: PLC0415

    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    guardar_antigo(destino)
    pagina = landscape(A3)
    doc = SimpleDocTemplate(str(destino), pagesize=pagina, leftMargin=MARGEM_LADO_MM * mm,
                            rightMargin=MARGEM_LADO_MM * mm, topMargin=MARGEM_CIMA_MM * mm,
                            bottomMargin=(MARGEM_BAIXO_MM + 2) * mm,
                            title=f"Custo da obra {lista.get('obra', '')}")
    util = pagina[0] - 2 * MARGEM_LADO_MM * mm
    estilos = getSampleStyleSheet()
    titulo, normal = estilos["Title"], estilos["Normal"]
    titulo.alignment = 0
    titulo.fontSize, titulo.leading = 16, 19
    normal.fontSize, normal.leading = 8.5, 10.5
    historia = [Paragraph(f"Custo da obra — {lista.get('obra', '')}", titulo),
                Paragraph(cabecalho_obra(lista).replace("&", "&amp;"), normal)]
    fixados = (lista.get("custo") or {}).get("precos_fixados")
    historia.append(Paragraph(
        (f"Preços fixados a {fixados['quando']} por {fixados.get('quem', '')}." if fixados
         else "Preços de hoje (não fixados).") + " Documento interno: não sai para a fábrica.", normal))
    historia.append(Spacer(1, 4 * mm))

    orc = orcamento or {}
    preco_orc = float(orc.get("preco") or 0)
    margem = c.margem_real(preco_orc, resumo.custo)
    cartoes = [
        ("CUSTO MATERIAIS", c.eur(resumo.materiais)),
        ("MÃO DE OBRA E EXTRAS", c.eur(resumo.horas_custo)),
        ("CUSTO TOTAL", c.eur(resumo.custo)),
        ("PREÇO SUGERIDO", c.eur(resumo.sugerido)),
        ("PREÇO DO ORÇAMENTO", f"{c.eur(preco_orc)}  (margem real {_num(margem, 1)} %)"
         if preco_orc else "sem orçamento"),
    ]
    tabela = Table([[t for t, _v in cartoes], [v for _t, v in cartoes]], colWidths=[util / 5] * 5)
    tabela.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, 0), "Helvetica", 7.5), ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#4A4641")),
        ("FONT", (0, 1), (-1, 1), "Helvetica-Bold", 14), ("TEXTCOLOR", (0, 1), (-1, 1), HexColor(CASTANHO)),
        ("BOX", (0, 0), (-1, -1), 0.6, HexColor("#D9CFC2")), ("INNERGRID", (0, 0), (-1, -1), 0.6, HexColor("#D9CFC2")),
        ("BACKGROUND", (3, 0), (3, 1), HexColor(AREIA)), ("TOPPADDING", (0, 1), (-1, 1), 4),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 6),
    ]))
    historia.append(tabela)
    if orc.get("partilhado_com"):
        historia.append(Paragraph(
            f"<font color='#8A5A00'>⚠ O orçamento {orc.get('numero', '')} v{orc.get('versao', '')} é "
            f"partilhado com {', '.join(orc['partilhado_com'])}: o preço é de todas as obras "
            "juntas e a margem real desta não se tira dele.</font>", normal))
    historia.append(Spacer(1, 4 * mm))

    # Resumo por categoria (esquerda) + mini painel (direita)
    linhas_resumo = [["Categoria", "Linhas", "Custo", "Margem", "Com margem", "Peso"]]
    for k, nome, _m, _cor in c.CATEGORIAS:
        g = resumo.por_cat[k]
        aviso = []
        if g["sem_preco"]:
            aviso.append(f"{g['sem_preco']} sem preço")
        if g["a_confirmar"]:
            aviso.append(f"{g['a_confirmar']} a confirmar")
        linhas_resumo.append([nome + (f"  ({', '.join(aviso)})" if aviso else ""), str(g["linhas"]),
                              c.eur(g["custo"]), f"{g['margem']:g} %", c.eur(g["com_margem"]),
                              f"{_num(g['custo'] / resumo.custo * 100 if resumo.custo else 0, 1)} %"])
    linhas_resumo.append(["Total", str(len(linhas)), c.eur(resumo.custo),
                          f"{_num((resumo.com_margens / resumo.custo - 1) * 100 if resumo.custo else 0, 1)} %",
                          c.eur(resumo.com_margens), "100 %"])
    linhas_resumo.append(["Coeficiente de segurança", "", "", f"{resumo.coeficiente:g} %",
                          c.eur(resumo.valor_coeficiente), ""])
    linhas_resumo.append(["PREÇO SUGERIDO", "", "", "", c.eur(resumo.sugerido), ""])
    esquerda = util * 0.48
    t_resumo = Table(linhas_resumo, colWidths=[esquerda * f for f in (0.42, 0.08, 0.15, 0.1, 0.15, 0.1)],
                     repeatRows=1)
    n = len(linhas_resumo)
    t_resumo.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Helvetica", 8.5), ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8.5),
        ("BACKGROUND", (0, 0), (-1, 0), HexColor(CASTANHO_M)), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"), ("ROWBACKGROUNDS", (0, 1), (-1, n - 4), [colors.white, HexColor(BEGE)]),
        ("BACKGROUND", (0, n - 3), (-1, n - 3), HexColor(AREIA)), ("FONT", (0, n - 3), (-1, n - 3), "Helvetica-Bold", 8.5),
        ("BACKGROUND", (0, n - 1), (-1, n - 1), HexColor("#E7D6B8")),
        ("FONT", (0, n - 1), (-1, n - 1), "Helvetica-Bold", 10.5),
        ("LINEBELOW", (0, 0), (-1, -1), 0.3, HexColor("#EEE7DC")),
    ]))
    direita = util * 0.5
    cats = sorted(((c.NOME_CATEGORIA[k].split(" (")[0], g["custo"], c.COR_CATEGORIA[k])
                   for k, g in resumo.por_cat.items() if g["custo"] > 0), key=lambda t: -t[1])
    cores_origem = {c.ORIGEM_MP: "#315C35", c.ORIGEM_PHC: "#244A63", c.ORIGEM_STREAMLIT: "#6F8FA6",
                    c.ORIGEM_MEDIDO: "#24544C", c.ORIGEM_IMOS: "#E3B872", c.ORIGEM_FAMILIA: "#D6B98A",
                    c.ORIGEM_ESTIMADO: "#C49A5A", c.ORIGEM_MAO: "#9A9188", c.ORIGEM_LISTA: "#B9A27A",
                    c.ORIGEM_SEM: "#7A231C"}
    origens = sorted(((o, v, cores_origem.get(o, "#999999")) for o, v in c.peso_por_origem(linhas).items()),
                     key=lambda t: -t[1])
    horas = [(l.descricao.split(" — ")[0], l.qt, l.estimadas, "#5A3E2B")
             for l in linhas if l.cat in c.CATEGORIAS_HORAS]
    caras = [(l.descricao, l.custo, None, c.COR_CATEGORIA.get(l.cat, "#999999"))
             for l in c.mais_caras(linhas, 8)]
    painel = Table([[_grafico_barra(direita / 2 - 12, cats, "Para onde vai o custo"),
                     _grafico_barra(direita / 2 - 12, origens, "Origem dos preços (peso no custo)")],
                    [_grafico_linhas(direita / 2 - 12, horas, "Horas por setor: contadas/estimadas", "h"),
                     _grafico_linhas(direita / 2 - 12, caras, "As 8 linhas mais caras", "€")]],
                   colWidths=[direita / 2] * 2)
    painel.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                ("BOX", (0, 0), (-1, -1), 0.6, HexColor("#D9CFC2")),
                                ("INNERGRID", (0, 0), (-1, -1), 0.4, HexColor("#EEE7DC"))]))
    lado = Table([[t_resumo, painel]], colWidths=[esquerda + util * 0.02, direita])
    lado.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    historia += [lado, Spacer(1, 5 * mm)]

    # Todas as linhas, por categoria
    cab = ["Incl.", "Descrição", "Conta / de onde vem", "Estim.", "Qt", "Un", "Preço", "Origem do preço",
           "Ref", "Custo"]
    larguras = [f * util for f in (0.035, 0.22, 0.24, 0.045, 0.06, 0.035, 0.06, 0.13, 0.095, 0.08)]
    dados, estilo = [cab], [
        ("FONT", (0, 0), (-1, -1), "Helvetica", 7.5), ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7.5),
        ("BACKGROUND", (0, 0), (-1, 0), HexColor(CASTANHO_M)), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (3, 0), (4, -1), "RIGHT"), ("ALIGN", (6, 0), (6, -1), "RIGHT"), ("ALIGN", (9, 0), (9, -1), "RIGHT"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, HexColor("#EEE7DC")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]
    pequeno = estilos["Normal"].clone("pequeno", fontSize=7.5, leading=9)
    for k, nome, _m, _cor in c.CATEGORIAS:
        doa = [l for l in linhas if l.cat == k]
        if not doa:
            continue
        g = resumo.por_cat[k]
        r = len(dados)
        dados.append(["", f"{nome} ({len(doa)})", "", "", "", "", f"+{g['margem']:g} %",
                      f"com margem {c.eur(g['com_margem'])}", "", c.eur(g["custo"])])
        estilo += [("BACKGROUND", (0, r), (-1, r), HexColor(AREIA)), ("FONT", (0, r), (-1, r), "Helvetica-Bold", 8)]
        for l in doa:
            r = len(dados)
            casas = 0 if l.un.upper() in ("UN", "UND", "PAR", "%", "VB") else 2
            dados.append(["✓" if l.incluir else "—", Paragraph(l.descricao.replace("&", "&amp;"), pequeno),
                          Paragraph(l.conta.replace("&", "&amp;"), pequeno),
                          _num(l.estimadas, 1) if l.estimadas else "", _num(l.qt, casas), l.un,
                          _num(l.preco, 3 if 0 < l.preco < 1 else 2) if l.preco else "—",
                          l.origem + (" (à mão)" if "preco" in l.editadas else ""),
                          Paragraph(l.ref.replace("&", "&amp;"), pequeno), c.eur(l.custo)])
            if l.sem_preco:
                estilo.append(("BACKGROUND", (6, r), (6, r), HexColor("#E8C7C1")))
            elif l.a_confirmar:
                estilo.append(("BACKGROUND", (6, r), (6, r), HexColor("#F2DEB3")))
            if not l.incluir:
                estilo.append(("TEXTCOLOR", (0, r), (-1, r), HexColor("#A59C90")))
    tabela = Table(dados, colWidths=larguras, repeatRows=1)
    tabela.setStyle(TableStyle(estilo))
    historia.append(tabela)
    doc.build(historia, canvasmaker=canvas_numerado(f"Custo da obra {lista.get('obra', '')} · interno"))
    return destino


def excel_custo(destino: Path, lista: dict, linhas: list[c.LinhaCusto], custo: dict,
                orcamento: dict | None = None) -> Path:
    """Folha «Linhas» (Custo = Qt × Preço × Incluir) e folha «Resumo» com as margens e o
    coeficiente: mudar uma Qt, um preço ou uma margem no Excel acerta os totais."""
    from openpyxl import Workbook  # noqa: PLC0415
    from openpyxl.styles import Font, PatternFill  # noqa: PLC0415
    from openpyxl.utils import get_column_letter  # noqa: PLC0415

    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    guardar_antigo(destino)
    livro = Workbook()
    resumo_f = livro.active
    resumo_f.title = "Resumo"
    folha = livro.create_sheet("Linhas")
    negrito = Font(bold=True)
    cabecalho = PatternFill("solid", fgColor="8B6F4E")
    branco = Font(bold=True, color="FFFFFF")
    entrada = PatternFill("solid", fgColor="FFF2CC")
    cab = ["Categoria", "Incluir (1/0)", "Descrição", "Conta / de onde vem", "Estimadas (h)", "Qt", "Un",
           "Preço", "Origem do preço", "Ref", "Custo"]
    for j, t in enumerate(cab, 1):
        cel = folha.cell(row=1, column=j, value=t)
        cel.font, cel.fill = branco, cabecalho
    for i, l in enumerate(linhas, 2):
        valores = [c.NOME_CATEGORIA.get(l.cat, l.cat), 1 if l.incluir else 0, l.descricao, l.conta,
                   l.estimadas, l.qt, l.un, l.preco, l.origem, l.ref]
        for j, v in enumerate(valores, 1):
            folha.cell(row=i, column=j, value=v)
        folha.cell(row=i, column=11, value=f"=B{i}*F{i}*H{i}").number_format = '#,##0.00 €'
        folha.cell(row=i, column=8).number_format = '#,##0.000'
        for j in (2, 6, 8):
            folha.cell(row=i, column=j).fill = entrada
    ultima = len(linhas) + 1
    folha.freeze_panes = "A2"
    folha.auto_filter.ref = f"A1:K{ultima}"
    for j, largura in enumerate((22, 10, 48, 48, 12, 10, 6, 10, 22, 26, 14), 1):
        folha.column_dimensions[get_column_letter(j)].width = largura

    resumo_f["A1"] = f"Custo da obra — {lista.get('obra', '')}"
    resumo_f["A1"].font = Font(bold=True, size=14)
    resumo_f["A2"] = cabecalho_obra(lista)
    for j, t in enumerate(("Categoria", "Custo", "Margem %", "Com margem"), 1):
        cel = resumo_f.cell(row=4, column=j, value=t)
        cel.font, cel.fill = branco, cabecalho
    margens = c.margens(custo)
    for i, (k, nome, _m, _cor) in enumerate(c.CATEGORIAS, 5):
        resumo_f.cell(row=i, column=1, value=nome)
        resumo_f.cell(row=i, column=2, value=f'=SUMIF(Linhas!$A$2:$A${ultima},A{i},Linhas!$K$2:$K${ultima})')
        resumo_f.cell(row=i, column=3, value=margens[k] / 100).number_format = "0.0%"
        resumo_f.cell(row=i, column=3).fill = entrada
        resumo_f.cell(row=i, column=4, value=f"=B{i}*(1+C{i})")
    fim = 4 + len(c.CATEGORIAS)
    t = fim + 1
    resumo_f.cell(row=t, column=1, value="Total").font = negrito
    resumo_f.cell(row=t, column=2, value=f"=SUM(B5:B{fim})").font = negrito
    resumo_f.cell(row=t, column=4, value=f"=SUM(D5:D{fim})").font = negrito
    resumo_f.cell(row=t + 1, column=1, value="Coeficiente de segurança (sobre o total com margens)")
    resumo_f.cell(row=t + 1, column=3, value=c.coeficiente(custo) / 100).number_format = "0.0%"
    resumo_f.cell(row=t + 1, column=3).fill = entrada
    resumo_f.cell(row=t + 1, column=4, value=f"=D{t}*C{t + 1}")
    resumo_f.cell(row=t + 2, column=1, value="PREÇO SUGERIDO").font = Font(bold=True, size=12)
    resumo_f.cell(row=t + 2, column=4, value=f"=D{t}+D{t + 1}").font = Font(bold=True, size=12)
    preco = float((orcamento or {}).get("preco") or 0)
    if preco:
        resumo_f.cell(row=t + 4, column=1,
                      value=f"Preço do orçamento {orcamento.get('numero', '')} v{orcamento.get('versao', '')}")
        resumo_f.cell(row=t + 4, column=4, value=preco)
        resumo_f.cell(row=t + 5, column=1, value="Margem real (sobre o preço do orçamento)")
        resumo_f.cell(row=t + 5, column=4, value=f"=(D{t + 4}-B{t})/D{t + 4}").number_format = "0.0%"
    for linha in resumo_f.iter_rows(min_row=5, max_row=t + 4, min_col=2, max_col=4):
        for cel in linha:
            if cel.column != 3:
                cel.number_format = '#,##0.00 €'
    for j, largura in enumerate((52, 16, 12, 16), 1):
        resumo_f.column_dimensions[get_column_letter(j)].width = largura
    livro.save(destino)
    return destino
