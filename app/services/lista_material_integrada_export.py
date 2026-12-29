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
# Na listagem por artigo só as 2 primeiras colunas (ID e Artigo) levam a cor do artigo; as
# outras ficam sem preenchimento (o Paulo, 30-11-2026).
COLUNAS_COM_COR_ARTIGO = 2


def valor_celula(lista: dict, linha: dict, coluna: str) -> str:
    if coluna == "Enc_PHC":
        return str((lista.get("cabecalho") or {}).get("enc_phc", ""))
    if coluna == "ID":
        return str(linha["id"])
    return lmi.valor(lista, linha, coluna)


def valor_para_cutrite(lista: dict, linha: dict, coluna: str) -> str:
    """O valor que vai para o Cut-Rite: o resultado (nunca a conta) e sem vírgulas (o
    Cut-Rite não as aceita: «18,5» → «18.5»)."""
    return valor_celula(lista, linha, coluna).replace(",", ".")


def texto_para_colar_no_cutrite(lista: dict, linhas: list[dict]) -> str:
    """As linhas prontas a colar à mão na lista de peças do Cut-Rite, a partir da 1.ª coluna
    (Descrição): mesmas colunas e mesmos valores do envio automático (``EXCEL_CUTRITE``),
    separadas por tabulações, sem títulos."""
    # Uma tabulação ou mudança de linha dentro de um valor desalinhava a colagem.
    return "\r\n".join(
        "\t".join(" ".join(valor_para_cutrite(lista, linha, coluna).split())
                  for coluna, _t in EXCEL_CUTRITE)
        for linha in linhas)


def linhas_por_artigo(lista: dict, ocultar: list[str] | None = None) -> list[tuple[str, dict]]:
    """(artigo, linha) por artigo (ordem natural) e, dentro do artigo, pela ordem da lista.
    ``ocultar``: descrições escondidas (peças do gaveteiro)."""
    return [(artigo, linha) for artigo, linhas in lmi.por_artigo(lista, ocultar)
            for linha in linhas]


def cor_do_artigo(artigos: list[str], artigo: str) -> str:
    return CORES_ARTIGO[artigos.index(artigo) % len(CORES_ARTIGO)] if artigo in artigos else "#FFFFFF"


def guardar_antigo(destino: Path) -> None:
    """Se já existe, passa para ``_ARQUIVO`` com a data (nada é apagado).

    Na pasta principal da obra, o ``_ARQUIVO`` é o da subpasta da Lista Integrada."""
    destino = Path(destino)
    if destino.exists():
        subpasta = destino.parent / lmi.PASTA_LISTA
        arquivo = (subpasta if subpasta.is_dir() else destino.parent) / "_ARQUIVO"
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

def _paragrafo(texto, estilo):
    from reportlab.platypus import Paragraph  # noqa: PLC0415

    return Paragraph(str(texto).replace("&", "&amp;").replace("<", "&lt;")
                     .replace("\n", "<br/>"), estilo)


# Margens das folhas (pontos; 1 mm = 2,835 pt): as mínimas que as impressoras aceitam, para
# caber mais em cada página (o Paulo, 30-11-2026). O rodapé «pag: 1/3» fica dentro da de baixo.
MARGEM_LADO_MM, MARGEM_CIMA_MM, MARGEM_BAIXO_MM = 5, 5, 8
RODAPE_Y_PT = 3.2 * 2.835


def canvas_numerado(texto_esquerda: str = ""):
    """Canvas do reportlab que escreve «pag: 1/3» no canto de baixo de cada página (só sabe
    o total no fim, por isso guarda as páginas e escreve-as todas no save)."""
    from reportlab.pdfgen import canvas as rl_canvas  # noqa: PLC0415

    class CanvasNumerado(rl_canvas.Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._paginas = []

        def showPage(self):  # noqa: N802
            self._paginas.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self._paginas)
            for estado in self._paginas:
                self.__dict__.update(estado)
                self.saveState()
                self.setFont("Helvetica", 7)
                largura = self._pagesize[0]
                x = MARGEM_LADO_MM * 2.835
                if texto_esquerda:
                    self.drawString(x, RODAPE_Y_PT, texto_esquerda)
                self.drawRightString(largura - x, RODAPE_Y_PT, f"pag: {self._pageNumber}/{total}")
                self.restoreState()
                super().showPage()
            super().save()

    return CanvasNumerado


def cabecalho_obra(lista: dict) -> str:
    """A linha da obra no topo dos PDFs, SEM a palavra «Cliente» (o Paulo, 30-11: somos
    produção intermédia, o cliente final é outro)."""
    cab = lista.get("cabecalho") or {}
    partes = [str(cab.get("cliente", "") or "").strip()]
    if cab.get("ref_cliente"):
        partes.append(f"Ref. {cab['ref_cliente']}")
    if cab.get("processo"):
        partes.append(f"Processo: {cab['processo']}")
    if lista.get("gravacao_imos"):
        partes.append(f"Gravação do iMos: {lista['gravacao_imos']}")
    return " · ".join(p for p in partes if p)


def _pdf_documento(destino: Path, titulo: str, lista: dict, secoes: list[dict], *,
                   a3: bool, nota: str = "", retrato: bool = False,
                   registo: list | None = None, folga: float | None = None,
                   destacar_titulos: bool = False, mais_letra: float = 0.0) -> Path:
    """PDF com secções; cada secção = {titulo, cabecalhos, linhas, larguras (mm), fundos,
    quebras (índices das linhas que começam página nova), antes (flowables), nova_pagina,
    zebra (linha sim, linha não a cinzento claro), folga_linhas (pontos por cima e por baixo
    do texto de cada linha; por omissão 1,5)}.
    As células podem ser texto ou flowables (ex.: imagens).

    ``destacar_titulos``: os títulos das colunas em MAIÚSCULAS, a negrito e a branco.
    ``mais_letra``: pontos a somar à letra das tabelas (o Paulo, 15-12-2026)."""
    from reportlab.lib import colors  # noqa: PLC0415
    from reportlab.lib.pagesizes import A3, A4, landscape  # noqa: PLC0415
    from reportlab.lib.styles import getSampleStyleSheet  # noqa: PLC0415
    from reportlab.lib.units import mm  # noqa: PLC0415
    from reportlab.platypus import (  # noqa: PLC0415
        Flowable, LongTable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, TableStyle,
    )

    folha = A3 if a3 else A4
    tamanho = folha if retrato else landscape(folha)
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    guardar_antigo(destino)
    estilos = getSampleStyleSheet()
    letra = (7.5 if a3 else 7) + mais_letra
    pequeno = estilos["BodyText"].clone("pequeno", fontSize=letra, leading=9 + mais_letra)
    titulo_coluna = pequeno
    if destacar_titulos:
        from reportlab.lib import colors as _cores  # noqa: PLC0415

        titulo_coluna = pequeno.clone("titulo_coluna", fontName="Helvetica-Bold",
                                      textColor=_cores.white)
    cab = lista.get("cabecalho") or {}
    obra = lista.get("obra", "")

    lado = MARGEM_LADO_MM * mm
    doc = SimpleDocTemplate(str(destino), pagesize=tamanho, leftMargin=lado,
                            rightMargin=lado, topMargin=MARGEM_CIMA_MM * mm,
                            bottomMargin=MARGEM_BAIXO_MM * mm,
                            title=f"{titulo} — {obra}", author="Martelo V3")
    # Títulos sem o espaço grande do estilo de origem (mais linhas por página).
    titulo_estilo = estilos["Heading2"].clone("titulo_lmi", spaceBefore=0, spaceAfter=2)
    secao_estilo = estilos["Heading4"].clone("secao_lmi", spaceBefore=3, spaceAfter=2)
    historia = [
        Paragraph(f"<b>{titulo}</b> — {obra}", titulo_estilo),
        Paragraph(cabecalho_obra(lista) + (f"<br/>{nota}" if nota else ""), pequeno),
        Spacer(1, 2 * mm),
    ]
    util = tamanho[0] - 2 * lado
    linha_da_celula: dict[int, int] = {}  # id(1.ª célula) -> índice da linha (para o registo)
    for n, secao in enumerate(secoes):
        if secao.get("nova_pagina") and n:
            historia.append(PageBreak())
        historia += list(secao.get("antes", []))
        if secao.get("titulo"):
            historia.append(Paragraph(f"<b>{secao['titulo']}</b>", secao_estilo))
        linhas = secao.get("linhas", [])
        if not linhas:
            historia.append(Paragraph("(nada)", pequeno))
            continue
        larguras = secao.get("larguras")
        if larguras:
            total = sum(larguras)
            larguras = [w * util / total for w in larguras]
        quebras = sorted(set(secao.get("quebras", [])) - {0})
        cortes = [0] + quebras + [len(linhas)]
        fundos = secao.get("fundos") or []
        for k in range(len(cortes) - 1):
            ini, fim = cortes[k], cortes[k + 1]
            if k:
                historia.append(PageBreak())
            dados = [[_paragrafo(f"{c}".upper() if destacar_titulos else f"{c}", titulo_coluna)
                      for c in secao["cabecalhos"]]]
            for k_linha, linha in enumerate(linhas[ini:fim]):
                dados.append([c if isinstance(c, Flowable) else _paragrafo(c, pequeno)
                              for c in linha])
                linha_da_celula[id(dados[-1][0])] = ini + k_linha
            tabela = LongTable(dados, repeatRows=1, colWidths=larguras)
            folga_linhas = float(secao.get("folga_linhas") or 1.5)
            estilo = [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#8C6D4F")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#B0A89F")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), folga_linhas),
                ("BOTTOMPADDING", (0, 0), (-1, -1), folga_linhas),
            ]
            if folga is not None:  # menos margem dos lados do texto: cabe mais por coluna
                estilo += [("LEFTPADDING", (0, 0), (-1, -1), folga),
                           ("RIGHTPADDING", (0, 0), (-1, -1), folga)]
            if secao.get("zebra"):   # linha sim, linha não, como na listagem por artigo
                estilo += [("BACKGROUND", (0, i), (-1, i), colors.HexColor(COR_LINHA_ALTERNADA))
                           for i in range(2, fim - ini + 1, 2)]
            ate = secao.get("fundo_ate_coluna", -1)  # só até esta coluna (ex.: ID e Artigo)
            for i, fundo in enumerate(fundos[ini:fim], start=1):
                if fundo:
                    estilo.append(("BACKGROUND", (0, i), (ate, i), colors.HexColor(fundo)))
            tabela.setStyle(TableStyle(estilo))
            historia.append(tabela)
        historia.append(Spacer(1, 2 * mm))
    if registo is not None:
        # Que linha começa cada página (a 1.ª célula da 1.ª linha de dados de cada pedaço da
        # tabela): a pré-visualização desenha as quebras automáticas com isto.
        from reportlab.platypus import Table  # noqa: PLC0415

        def depois(flowable):
            if isinstance(flowable, Table) and len(flowable._cellvalues) > 1:
                celula = flowable._cellvalues[1][0]
                while isinstance(celula, (tuple, list)) and celula:  # o reportlab embrulha
                    celula = celula[0]                                # as células ao partir
                indice = linha_da_celula.get(id(celula))
                if indice is not None:
                    registo.append((doc.page, indice))

        doc.afterFlowable = depois
    doc.build(historia, canvasmaker=canvas_numerado(
        f"{obra} · {titulo} · Martelo V3 · {datetime.now():%d-%m-%Y %H:%M}"))
    return destino


def _pdf_tabela(destino: Path, titulo: str, lista: dict, cabecalhos: list[str],
                linhas: list[list[str]], *, a3: bool, fundos: list[str] | None = None,
                larguras: list[float] | None = None, nota: str = "",
                quebras: list[int] | None = None) -> Path:
    return _pdf_documento(destino, titulo, lista, [{
        "cabecalhos": cabecalhos, "linhas": linhas, "fundos": fundos, "larguras": larguras,
        "quebras": quebras or [],
    }], a3=a3, nota=nota)


def pdf_pecas(destino: Path, lista: dict, colunas_ocultas=()) -> Path:
    colunas = [c for c in lmi.COLUNAS if c not in set(colunas_ocultas)
               and c not in ("NCNO", "Grafico Orlas", "Cliente", "Ref_Cliente", "Processo")]
    linhas = [[valor_celula(lista, l, c) for c in colunas] for l in lmi.linhas_ativas(lista)]
    return _pdf_tabela(destino, "Lista de peças", lista,
                       [lmi.TITULOS.get(c, c) for c in colunas], linhas, a3=True)


# Tamanhos de letra da listagem por artigo (o Paulo, 10-12-2026): tudo a 12, menos o ID, a 16
# e a negrito; os títulos das colunas a 12, a negrito. São os tamanhos quando há espaço: numa
# página cheia descem o mínimo para as linhas caberem no A3.
# 15-12-2026 (o Paulo): tudo um ponto acima, e os títulos das colunas em MAIÚSCULAS.
LETRA_POR_ARTIGO = 13
LETRAS_POR_ARTIGO = {"ID": 17}
NEGRITO_POR_ARTIGO = {"ID"}
LETRA_TITULOS_POR_ARTIGO = 13
MAIUSCULAS_POR_ARTIGO = {"Descricao"}
# Linha sim, linha não com um cinzento claro (o Paulo, 10-12-2026), para o olho não saltar de
# linha no A3. As colunas com a cor do artigo (ID e Artigo) ficam com a cor delas.
COR_LINHA_ALTERNADA = "#EFEFEF"
ALTURA_MIN_LINHA, ALTURA_MAX_LINHA = 12.0, 30.0   # pontos
ALTURA_TITULO_POR_ARTIGO = 22.0                   # a linha da obra, só na 1.ª página
FOLGA_CELULA = 3.5                                # à esquerda e à direita do texto
LARGURA_MAX_NOTAS = 170.0                         # notas compridas partem em 2 ou 3 linhas


def repartir_paginas(total: int, obrigatorios, inicios_artigo, cabem: int,
                     cabem_1a: int | None = None) -> list[tuple[int, int]]:
    """As páginas da listagem por artigo: [(início, fim)] das linhas.

    ``obrigatorios``: as quebras escolhidas. Quando um pedaço não cabe numa página, reparte-se
    por páginas parecidas (e não uma cheia e outra quase vazia), de preferência onde começa
    um artigo. Nunca usa mais páginas do que as necessárias."""
    cortes = sorted({0, total} | {i for i in obrigatorios if 0 < i < total})
    inicios = sorted(set(inicios_artigo))
    paginas: list[tuple[int, int]] = []
    for ini, fim in zip(cortes, cortes[1:]):
        while ini < fim:
            nesta = cabem_1a if not paginas and cabem_1a else cabem
            resto = fim - ini
            if resto <= nesta:
                paginas.append((ini, fim))
                break
            n = 1 + -(-(resto - nesta) // cabem)            # páginas precisas
            minimo, ideal = max(1, resto - (n - 1) * cabem), resto / n
            alvo = min(max(round(ideal), minimo), nesta)
            artigos = [i - ini for i in inicios if minimo <= i - ini <= nesta
                       and abs(i - ini - ideal) <= ideal * 0.3]
            if artigos:
                alvo = min(artigos, key=lambda x: abs(x - ideal))
            paginas.append((ini, ini + alvo))
            ini += alvo
    return paginas


def _ajustar_texto(texto: str, fonte: str, letra: float, largura: float,
                   altura: float) -> tuple[list[str], float]:
    """(linhas, letra) para o texto caber todo na célula: parte em linhas e, se preciso,
    desce a letra. Nunca corta."""
    from reportlab.lib.utils import simpleSplit  # noqa: PLC0415
    from reportlab.pdfbase.pdfmetrics import stringWidth  # noqa: PLC0415

    while True:
        linhas = [texto] if stringWidth(texto, fonte, letra) <= largura \
            else simpleSplit(texto, fonte, letra, largura)
        cabe = len(linhas) * letra * 1.1 <= altura or len(linhas) == 1
        if (cabe and all(stringWidth(l, fonte, letra) <= largura + 0.01 for l in linhas)) \
                or letra <= 2:
            return linhas, letra
        letra -= 0.25


def _larguras_por_artigo(colunas, linhas, util: float) -> tuple[list[float], float]:
    """(largura de cada coluna, escala da letra) pelo texto que lá está: a escala só desce de 1
    quando as colunas todas (ex.: com as 4 orlas à vista) não cabem na folha."""
    from reportlab.pdfbase.pdfmetrics import stringWidth  # noqa: PLC0415

    textos, notas_todas = [], 0.0
    for c, (coluna, titulo) in enumerate(colunas):
        fonte = "Helvetica-Bold" if coluna in NEGRITO_POR_ARTIGO else "Helvetica"
        letra = LETRAS_POR_ARTIGO.get(coluna, LETRA_POR_ARTIGO)
        maior = max([stringWidth(l[c], fonte, letra) for l in linhas] or [0])
        cabecalho = stringWidth(titulo.upper(), "Helvetica-Bold", LETRA_TITULOS_POR_ARTIGO)
        if coluna == "Notas" and maior > LARGURA_MAX_NOTAS:
            notas_todas = maior - LARGURA_MAX_NOTAS
            maior = LARGURA_MAX_NOTAS
        textos.append(max(maior, cabecalho))
    margens = 2 * FOLGA_CELULA * len(colunas)
    escala = min(1.0, (util - margens) / sum(textos))
    larguras = [t * escala + 2 * FOLGA_CELULA for t in textos]
    sobra = util - sum(larguras)
    for c, (coluna, _t) in enumerate(colunas):
        if coluna == "Notas" and notas_todas:   # o que sobra vai primeiro para as notas
            extra = min(sobra, notas_todas)
            larguras[c] += extra
            sobra -= extra
    return [w + sobra / len(colunas) for w in larguras], escala


def pdf_por_artigo(destino: Path, lista: dict, ocultar: list[str] | None = None,
                   quebras: list[str] | None = None, *, colunas_ocultas=(),
                   quebras_linhas=None, registo: list | None = None) -> Path:
    """A3 horizontal, uma cor por artigo; ``quebras`` = artigos que começam página nova;
    ``quebras_linhas`` = IDs de linhas que começam página nova (dentro de um artigo grande);
    ``colunas_ocultas`` = títulos das colunas escondidas no separador (o PDF sai igual).

    Cada página aproveita o A3: a altura das linhas (e a letra) cresce quando há poucas e
    encolhe quando são muitas (o Paulo, 04-12-2026). ``registo``: recebe (página, índice da
    1.ª linha), para a pré-visualização."""
    from reportlab.lib import colors  # noqa: PLC0415
    from reportlab.lib.pagesizes import A3, landscape  # noqa: PLC0415

    pares = linhas_por_artigo(lista, ocultar)
    artigos = list(dict.fromkeys(a for a, _ in pares))
    escondidas = set(colunas_ocultas or ())
    visiveis = [k for k, (_c, titulo) in enumerate(POR_ARTIGO) if titulo not in escondidas] \
        or list(range(len(POR_ARTIGO)))
    colunas = [POR_ARTIGO[k] for k in visiveis]
    com_cor = sum(1 for k in visiveis if k < COLUNAS_COM_COR_ARTIGO) or 1
    linhas = [[" ".join(valor_celula(lista, l, c).split()) for c, _ in colunas] for _, l in pares]
    # Só no papel: a Descrição sai sempre em maiúsculas (o Paulo, 10-12-2026). Na lista fica como está.
    for k, (coluna, _t) in enumerate(colunas):
        if coluna in MAIUSCULAS_POR_ARTIGO:
            for linha in linhas:
                linha[k] = linha[k].upper()
    quebras = set(quebras or ())
    por_linha = {int(i) for i in quebras_linhas or () if str(i).isdigit()}
    obrigatorios, inicios, anterior = [], [], None
    for i, (artigo, linha) in enumerate(pares):
        if artigo != anterior:
            inicios.append(i)
        if (artigo != anterior and artigo in quebras) or linha["id"] in por_linha:
            obrigatorios.append(i)
        anterior = artigo

    mm = 2.835
    largura_folha, altura_folha = landscape(A3)
    esquerda = MARGEM_LADO_MM * mm
    util = largura_folha - 2 * esquerda
    topo = altura_folha - MARGEM_CIMA_MM * mm
    altura_util = topo - MARGEM_BAIXO_MM * mm
    cabem = int(altura_util // ALTURA_MIN_LINHA) - 1          # menos a linha dos títulos
    cabem_1a = int((altura_util - ALTURA_TITULO_POR_ARTIGO) // ALTURA_MIN_LINHA) - 1
    paginas = repartir_paginas(len(pares), obrigatorios, inicios, cabem, cabem_1a) or [(0, 0)]
    larguras, escala = _larguras_por_artigo(colunas, linhas, util)
    xs = [esquerda]
    for w in larguras:
        xs.append(xs[-1] + w)

    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    guardar_antigo(destino)
    obra, titulo = lista.get("obra", ""), "Listagem por artigo"
    tela = canvas_numerado(f"{obra} · {titulo} · Martelo V3 · {datetime.now():%d-%m-%Y %H:%M}")(
        str(destino), pagesize=(largura_folha, altura_folha))
    tela.setTitle(f"{titulo} — {obra}")
    tela.setAuthor("Martelo V3")

    def escrever(texto, coluna, base, altura, fonte, letra):
        if not texto:
            return
        partes, letra = _ajustar_texto(texto, fonte, letra,
                                       larguras[coluna] - 2 * FOLGA_CELULA, altura - 1)
        tela.setFont(fonte, letra)
        passo = letra * 1.1
        # A altura das maiúsculas é ~0,72 da letra: fica centrado na linha.
        y = base + altura / 2 + (len(partes) - 1) * passo / 2 - letra * 0.36
        for parte in partes:
            tela.drawString(xs[coluna] + FOLGA_CELULA, y, parte)
            y -= passo

    for n, (ini, fim) in enumerate(paginas, start=1):
        y = topo
        if n == 1:
            nota = f"{len(artigos)} artigos; cada artigo tem a sua cor."
            if ocultar:
                nota += " Sem as peças do gaveteiro."
            tela.setFillColor(colors.black)
            tela.setFont("Helvetica-Bold", 14)
            texto = f"{titulo} — {obra}"
            tela.drawString(esquerda, y - 14, texto)
            x = esquerda + tela.stringWidth(texto, "Helvetica-Bold", 14) + 14
            tela.setFont("Helvetica", 8)
            tela.drawString(x, y - 14, f"{cabecalho_obra(lista)} · {nota}")
            y -= ALTURA_TITULO_POR_ARTIGO
        if registo is not None and fim > ini:
            registo.append((n, ini))
        altura = min((y - MARGEM_BAIXO_MM * mm) / (fim - ini + 1), ALTURA_MAX_LINHA)
        cima = y
        y -= altura
        tela.setFillColor(colors.HexColor("#8C6D4F"))
        tela.rect(esquerda, y, util, altura, stroke=0, fill=1)
        tela.setFillColor(colors.white)
        for c, (_coluna, texto) in enumerate(colunas):
            escrever(texto.upper(), c, y, altura, "Helvetica-Bold",
                     min(LETRA_TITULOS_POR_ARTIGO * escala, altura * 0.66))
        for i in range(ini, fim):
            y -= altura
            tela.setFillColor(colors.HexColor(cor_do_artigo(artigos, pares[i][0])))
            tela.rect(esquerda, y, xs[com_cor] - esquerda, altura, stroke=0, fill=1)
            if (i - ini) % 2 and com_cor < len(colunas):
                tela.setFillColor(colors.HexColor(COR_LINHA_ALTERNADA))
                tela.rect(xs[com_cor], y, xs[-1] - xs[com_cor], altura, stroke=0, fill=1)
            tela.setFillColor(colors.black)
            for c, (coluna, _t) in enumerate(colunas):
                destaque = coluna in LETRAS_POR_ARTIGO
                letra = min(LETRAS_POR_ARTIGO.get(coluna, LETRA_POR_ARTIGO) * escala,
                            altura * (0.78 if destaque else 0.68))
                escrever(linhas[i][c], c, y, altura,
                         "Helvetica-Bold" if coluna in NEGRITO_POR_ARTIGO else "Helvetica", letra)
        tela.setStrokeColor(colors.HexColor("#B0A89F"))
        tela.setLineWidth(0.25)
        tela.grid(xs, [cima - k * altura for k in range(fim - ini + 2)])
        tela.showPage()
    tela.save()
    return destino


def encomenda_da_lista(lista: dict, resumo: list[dict], refs: dict | None = None,
                       lembradas: dict | None = None) -> list[dict]:
    """A encomenda de orlas como está no ecrã (valores mudados, linhas à mão, sem as removidas)."""
    return lmi.encomenda_orlas(resumo, refs, lista.get("orlas_encomenda", {}),
                               manuais=lista.get("orlas_manuais", []), lembradas=lembradas)


# As colunas do PDF das orlas, sempre por esta ordem (o Paulo, 15-12-2026), seja qual for a
# ordem e as colunas à vista no ecrã. A «Origem» não vai para o papel, nem a «Descrição da
# orla (PHC)» (o Paulo, 15-12-2026, 2.º pedido).
COLUNAS_PDF_ORLAS: tuple[tuple[str, float], ...] = (
    ("Materiais", 80), ("Orla", 40), ("Larg x Esp", 20), ("Ref PHC", 26),
    ("ML", 14), ("Stock / enc.", 26), ("Notas", 57),
)
# A lista de orlas é curta (quase sempre uma página): linhas mais altas, para se lerem bem.
FOLGA_LINHAS_PDF_ORLAS = 6.0


def linhas_pdf_orlas(encomenda: list[dict], descricoes=None) -> list[list[str]]:
    """Uma linha por orla a encomendar. ``descricoes`` já não se usa (a descrição do PHC
    deixou de ir para o papel); fica para quem ainda o passa."""
    linhas = []
    for e in encomenda:
        ref = e["ref"] or ", ".join(e["refs"])
        linhas.append([", ".join(e["materiais"]), e["orla"], e["larg_x_esp"], ref,
                       str(e["ml_final"]), e["stock"], e["obs"]])
    return linhas


def pdf_orlas(destino: Path, lista: dict, refs: dict | None = None, margem: float = 0.08,
              lembradas: dict | None = None, descricoes=None) -> Path:
    """Só a encomenda por orla (o Paulo, 01-12-2026: o resumo por material fica no ecrã,
    não vai para o PDF)."""
    resumo = lmi.resumo_orlas(lista, margem)
    encomenda = encomenda_da_lista(lista, resumo, refs, lembradas)
    return _pdf_documento(destino, "Orlas", lista, [
        {"titulo": "Encomenda de orlas (por orla e largura de fita; as das colagens à parte)",
         "cabecalhos": [t for t, _w in COLUNAS_PDF_ORLAS],
         "linhas": linhas_pdf_orlas(encomenda, descricoes),
         "larguras": [w for _t, w in COLUNAS_PDF_ORLAS], "zebra": True,
         "folga_linhas": FOLGA_LINHAS_PDF_ORLAS},
    ], a3=False, destacar_titulos=True, mais_letra=1)


NOMES_FOLHAS_FERRAGENS = {
    lmi.TIPO_FERRAGEM: "FERRAGENS", lmi.TIPO_SPP: "PERFIS & CALHAS (SPP)",
    lmi.TIPO_COMPRADO: "OBJETOS COMPRADOS", lmi.TIPO_EXTRA: "EXTRAS (inseridos à mão)",
}


COR_CONJUNTO_PDF = "#F3EEE7"  # fundo alternado dos conjuntos de ferragens (jogos de uniões)


def _qt(g) -> str:
    return f"{g['qt']:.2f}" if g.get("un") == "ml" else f"{g['qt']:g}"


def _qt_com_unidade(g) -> str:
    """A Qt com a unidade quando não é «UN» (ex.: «2.50 ml»). Já não se usa no PDF do armazém
    (o Paulo, 15-12-2026: na coluna Qt sai só o valor); fica para outras listas."""
    unidade = str(g.get("un") or "").strip()
    return _qt(g) + (f" {unidade}" if unidade and unidade.upper() != "UN" else "")


# Colunas de visto do PDF do armazém (o Paulo, 15-12-2026): «Enc» (era «Receb») e «Env» (era
# «Envia», 19-12-2026: as duas com o mesmo tamanho e a mesma largura mínima — só levam um visto).
VISTOS_PDF = ["Enc", "Env"]
LARGURAS_VISTOS = [8, 8]
# Coluna «Cortes / medidas» das ferragens e das extra (o Paulo, 19-12-2026): só aparece no PDF
# quando alguém a preencheu (ex.: fita LED «5 x 4.5»); as do iMos não a têm.
TITULO_MEDIDAS_PDF = "Cortes / medidas"


def medidas_ferragem(g: dict) -> str:
    """O que se vê na coluna «Cortes / medidas» de uma ferragem que não é perfil: o texto
    escrito à mão ou as medidas."""
    return str(g.get("cortes_texto") or g.get("medidas") or "").strip()
# Altura mínima de cada linha do PDF do armazém, em mm (o Paulo, 15-12-2026): as ferragens sem
# imagem saíam numa linha muito baixa, difícil de ler e de marcar no armazém.
ALTURA_MINIMA_LINHA_FERRAGENS_MM = 10.0


def _linhas_cortes_pdf(g: dict, imagem) -> list[list]:
    """As linhas de um perfil na folha de corte: um corte por linha, do comprimento maior
    para o menor. Um corte agrupado sai numa linha só, com o comprimento total e, por baixo,
    a conta dos cortes que o formam («= 1310 + 2×543 + 520»)."""
    cortes = lmi.cortes_da_ferragem(g)
    cortes.sort(key=lambda c: (-lmi._f(c["comp"]), lmi._chave_natural(c["artigo"])))
    linhas = []
    for k, corte in enumerate(cortes):
        secao_pf = " x ".join(f"{lmi._f(x):g}".replace(".", ",")
                             for x in (corte["larg"], corte["esp"]) if lmi._f(x))
        comp = f"{lmi._f(corte['comp']):g}"
        if "grupo" in corte:
            comp += f"\n= {corte['conta']}"
        # A imagem em todas as linhas: cada corte vai para um sítio diferente.
        linhas.append([imagem(g), g["ref_phc"], g["ref_fornecedor"], g["descricao"],
                       g.get("cor", ""), str(corte["qt"]), comp,
                       secao_pf or g.get("medidas", ""), corte["artigo"] or "(sem artigo)",
                       # as Notas, ou o texto longo do iMos (ex.: «Cortar Para: 611,6»)
                       (g.get("obs") or g.get("texto_longo", "")) if k == 0 else "",
                       "", ""])
    return linhas


def _artigo_curto(g) -> str:
    artigo = g.get("artigo_principal") or lmi.artigo_principal_ferragem(g)
    n_artigos = len(g.get("artigos_qt") or g.get("artigos") or [])
    return artigo + (f" (+{n_artigos - 1})" if n_artigos > 1 else "")


def linhas_pdf_ferragens(ferragens: list[dict], imagem=lambda g: "") -> list[dict]:
    """As folhas do PDF do armazém: FERRAGENS | PERFIS & CALHAS (SPP) | OBJETOS COMPRADOS |
    EXTRAS, cada uma com as suas colunas (o Paulo, 30-11-2026). Os perfis saem um corte por
    linha com o artigo, porque se cortam um a um e se marcam com o artigo (ex.: varões)."""
    secoes = []
    for tipo in (lmi.TIPO_FERRAGEM, lmi.TIPO_SPP, lmi.TIPO_COMPRADO, lmi.TIPO_EXTRA):
        grupo = [g for g in ferragens if g["tipo"] == tipo]
        if not grupo:
            continue
        linhas = []
        if tipo == lmi.TIPO_FERRAGEM:
            com_medidas = any(medidas_ferragem(g) for g in grupo)
            if com_medidas:
                cabecalhos = ["Img", "Ref PHC", "Ref Fornecedor", "Descrição", "Cor", "Qt",
                              TITULO_MEDIDAS_PDF, "Artigo", "Notas", *VISTOS_PDF]
                larguras = [13, 20, 22, 40, 14, 11, 20, 22, 22, *LARGURAS_VISTOS]
            else:
                cabecalhos = ["Img", "Ref PHC", "Ref Fornecedor", "Descrição", "Cor", "Qt",
                              "Artigo", "Notas", *VISTOS_PDF]
                larguras = [13, 20, 22, 55, 14, 11, 25, 24, *LARGURAS_VISTOS]
            for g in grupo:
                linhas.append([imagem(g), g["ref_phc"], g["ref_fornecedor"], g["descricao"],
                               g.get("cor", ""), _qt(g),
                               *([medidas_ferragem(g)] if com_medidas else []),
                               _artigo_curto(g), g.get("obs", ""), "", ""])
        elif tipo == lmi.TIPO_SPP:
            cabecalhos = ["Img", "Ref PHC", "Ref Fornecedor", "Descrição", "Cor", "Qt",
                          "Comp (mm)", "Larg x Esp", "Artigo", "Notas", *VISTOS_PDF]
            larguras = [13, 18, 24, 34, 12, 8, 24, 15, 21, 15, *LARGURAS_VISTOS]
            for g in grupo:
                if g.get("cortes_texto") or not lmi.cortes_da_ferragem(g):
                    # Texto escrito à mão por cima dos cortes: sai numa linha só, como está.
                    linhas.append([imagem(g), g["ref_phc"], g["ref_fornecedor"], g["descricao"],
                                   g.get("cor", ""), _qt(g), g.get("cortes_texto", ""),
                                   g.get("medidas", ""), _artigo_curto(g), g.get("obs", ""),
                                   "", ""])
                else:
                    linhas += _linhas_cortes_pdf(g, imagem)
        elif tipo == lmi.TIPO_COMPRADO:
            cabecalhos = ["Img", "Ref PHC", "Ref Fornecedor / Acessório", "Descrição",
                          "Dimensões (C x L x E)", "Qt", "Artigo", "Notas", *VISTOS_PDF]
            larguras = [13, 18, 30, 43, 26, 10, 24, 20, *LARGURAS_VISTOS]
            for g in grupo:
                linhas.append([imagem(g), g["ref_phc"], g["ref_fornecedor"], g["descricao"],
                               g.get("medidas", ""), _qt(g), _artigo_curto(g), g.get("obs", ""),
                               "", ""])
        else:
            com_medidas = any(medidas_ferragem(g) for g in grupo)
            if com_medidas:
                cabecalhos = ["Img", "Ref PHC", "Descrição", "Qt", TITULO_MEDIDAS_PDF, "Artigo",
                              "Notas", *VISTOS_PDF]
                larguras = [13, 20, 56, 13, 25, 27, 30, *LARGURAS_VISTOS]
            else:
                cabecalhos = ["Img", "Ref PHC", "Descrição", "Qt", "Artigo", "Notas", *VISTOS_PDF]
                larguras = [13, 20, 71, 13, 30, 37, *LARGURAS_VISTOS]
            for g in grupo:
                linhas.append([imagem(g), g["ref_phc"], g["descricao"], _qt(g),
                               *([medidas_ferragem(g)] if com_medidas else []),
                               g.get("artigo_principal", ""), g.get("obs", ""), "", ""])
        # Linha sim, linha não a cinzento claro, como na listagem por artigo (15-12-2026).
        secoes.append({"titulo": f"{NOMES_FOLHAS_FERRAGENS[tipo]} ({len(grupo)})",
                       "cabecalhos": cabecalhos, "linhas": linhas, "larguras": larguras,
                       "zebra": True, "nova_pagina": True})
    return secoes


def _ImagemComAlturaMinima(figura, altura: float):  # noqa: N802 -- devolve um flowable
    """A imagem dentro de uma caixa com a altura mínima da linha, centrada na vertical."""
    from reportlab.platypus import Flowable  # noqa: PLC0415

    class _Caixa(Flowable):
        def __init__(self):
            super().__init__()
            self.figura = figura
            self.width = figura.drawWidth
            self.height = max(altura, figura.drawHeight)

        def wrap(self, _largura, _altura):
            return self.width, self.height

        def draw(self):
            self.figura.drawOn(self.canv, 0, (self.height - self.figura.drawHeight) / 2)

    return _Caixa()


def pdf_ferragens(destino: Path, ferragens: list[dict], lista: dict,
                  imagens: dict[str, str] | None = None) -> Path:
    """O PDF do armazém, uma folha por tipo (FERRAGENS | PERFIS & CALHAS (SPP) | OBJETOS
    COMPRADOS | EXTRAS), sem preços; Enc e Env em branco para marcar no papel.
    ``imagens``: chave da linha (``g["chave"]``) → caminho da imagem."""
    from reportlab.lib.units import mm  # noqa: PLC0415
    from reportlab.platypus import Image, Spacer  # noqa: PLC0415

    def sem_imagem():
        # Um espaço em branco com a altura mínima: a linha nunca fica mais baixa do que isto.
        return Spacer(1, ALTURA_MINIMA_LINHA_FERRAGENS_MM * mm)

    def imagem(g):
        caminho = (imagens or {}).get(g.get("chave", "")) or ""
        if caminho and Path(caminho).is_file():
            try:
                figura = Image(caminho, width=12 * mm, height=12 * mm, kind="proportional")
            except Exception:  # imagem estragada
                return sem_imagem()
            if figura.drawHeight < ALTURA_MINIMA_LINHA_FERRAGENS_MM * mm:
                # Imagem larga e baixa (ex.: um cabo ou um interruptor): a célula guarda na
                # mesma a altura mínima, com a imagem ao centro.
                return _ImagemComAlturaMinima(figura, ALTURA_MINIMA_LINHA_FERRAGENS_MM * mm)
            return figura
        return sem_imagem()

    return _pdf_documento(destino, "Ferragens (armazém)", lista,
                          linhas_pdf_ferragens(ferragens, imagem), a3=False, retrato=True,
                          folga=2.5, destacar_titulos=True, mais_letra=1)


def pdf_ferragens_por_artigo(destino: Path, linhas: list[tuple[str, dict, float]],
                             lista: dict, titulo: str = "Ferragens por artigo") -> Path:
    """Cada ferragem com o artigo onde entra e a quantidade nesse artigo (pedido da
    produção: ex. 50 corrediças de 450 mm repartidas por muitos artigos)."""
    artigos = list(dict.fromkeys(a for a, _g, _q in linhas))
    dados, fundos, quebras = [], [], []
    for artigo, g, qt in linhas:
        dados.append([artigo, g.get("ref_phc", ""), g.get("descricao", ""), g.get("cor", ""),
                      f"{qt:g}" if qt else "", g.get("un", ""), ""])
        fundos.append(cor_do_artigo(artigos, artigo))
    return _pdf_documento(destino, titulo, lista, [{
        "cabecalhos": ["Artigo", "Ref PHC", "Descrição", "Cor", "Qt", "UN", "Visto"],
        "linhas": dados, "fundos": fundos, "fundo_ate_coluna": 0, "quebras": quebras,
        "larguras": [46, 20, 90, 18, 12, 9, 12],
    }], a3=False, retrato=True, destacar_titulos=True, mais_letra=1)


def pdf_lacagem(destino: Path, lista: dict, copias=("CÓPIA p/ FORNECEDOR", "CÓPIA p/ CLIENTE")) -> Path:
    """Como a folha Lacagem do Excel: cabeçalho para o fornecedor e as peças com
    Tipo_Lacagem; uma página por cópia."""
    from reportlab.lib.styles import getSampleStyleSheet  # noqa: PLC0415
    from reportlab.platypus import Paragraph, Table, TableStyle  # noqa: PLC0415
    from reportlab.lib import colors  # noqa: PLC0415

    dados = lista.get("lacagem", {}) or {}
    cab = lista.get("cabecalho") or {}
    estilo = getSampleStyleSheet()["BodyText"].clone("lac", fontSize=8, leading=10)
    pecas = lmi.pecas_para_lacar(lista)
    linhas = [[l["v"].get("Descricao", ""), l["v"].get("Material", ""), l["v"].get("Comp.", ""),
               l["v"].get("Larg.", ""), l["v"].get("Qt.", ""), l["v"].get("Tipo_Lacagem", ""),
               l["v"].get("Notas", ""), l["v"].get("RP", ""), str(l["id"])] for l in pecas]
    secoes = []
    for n, copia in enumerate(copias):
        campos = [("Enc. cliente LE", f"Processo {cab.get('processo', '')} · Enc PHC "
                                      f"{cab.get('enc_phc', '')}")]
        campos += [(nome, dados.get(chave, "")) for chave, nome in lmi.CAMPOS_LACAGEM]
        tabela = Table([[Paragraph(f"<b>{a}</b>", estilo), Paragraph(str(b), estilo)]
                        for a, b in campos], colWidths=[180, 500])
        tabela.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#B0A89F")),
                                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F2EDE6"))]))
        secoes.append({
            "nova_pagina": n > 0,
            "antes": [Paragraph(f"<b>{copia}</b>", estilo), tabela],
            "titulo": f"Peças para lacar ({len(pecas)})",
            "cabecalhos": ["Descrição", "Material", "Comp", "Larg", "Quant", "Legenda (tipo)",
                           "Observações", "Posicao", "ID"],
            "linhas": linhas, "larguras": [40, 60, 14, 14, 12, 28, 60, 14, 10],
        })
    return _pdf_documento(destino, "Lacagem", lista, secoes, a3=False)


def pdf_placas(destino: Path, lista: dict, placas: dict | None = None,
               desperdicio: float = 0.20) -> Path:
    linhas = []
    for g in lmi.resumo_placas(lista, desperdicio):
        placa = (placas or {}).get(g["material"])
        n = lmi.placas_estimadas(g["m2_desperdicio"], placa)
        linhas.append([g["material"], placa["codigo"] if placa else "—",
                       f"{placa['comp']:.0f}" if placa else "—",
                       f"{placa['larg']:.0f}" if placa else "—", g["esp"], f"{g['pecas']:.0f}",
                       f"{g['m2']:.2f}", f"{g['m2_desperdicio']:.2f}", str(n) if n else "—"])
    return _pdf_tabela(destino, "Resumo de placas", lista,
                       ["Material", "Código Woodstore", "Comprimento", "Largura", "Esp", "Peças",
                        "m²", f"m² c/ {desperdicio:.0%}", "Nº placas (estim.)"], linhas, a3=False,
                       larguras=[60, 60, 16, 14, 10, 10, 14, 16, 16])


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

def excel(destino: Path, lista: dict, *, margem: float = 0.08, desperdicio: float = 0.20,
          placas: dict | None = None, ferragens: list[dict] | None = None,
          ocultar: list[str] | None = None, quebras: list[str] | None = None,
          refs: dict | None = None, lembradas: dict | None = None) -> Path:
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
            texto = valor_para_cutrite(lista, linha, coluna)
            folha.cell(row=i, column=j, value=_numero(texto) if coluna in NUMEROS else texto)
    folha.freeze_panes = "A3"

    folha = livro.create_sheet("LISTAGEM_por_Artigo")
    for j, (_c, titulo) in enumerate(POR_ARTIGO, start=1):
        folha.cell(row=4, column=j, value=titulo).font = negrito
    from openpyxl.worksheet.pagebreak import Break  # noqa: PLC0415

    pares = linhas_por_artigo(lista, ocultar)
    artigos = list(dict.fromkeys(a for a, _ in pares))
    anterior = None
    for i, (artigo, linha) in enumerate(pares, start=5):
        if artigo != anterior and artigo in set(quebras or ()) and i > 5:
            folha.row_breaks.append(Break(id=i - 1))
        anterior = artigo
        fundo = PatternFill("solid", fgColor=cor_do_artigo(artigos, artigo).lstrip("#"))
        for j, (coluna, _t) in enumerate(POR_ARTIGO, start=1):
            texto = valor_celula(lista, linha, coluna)
            celula = folha.cell(row=i, column=j,
                                value=_numero(texto) if coluna in NUMEROS else texto)
            if j <= COLUNAS_COM_COR_ARTIGO:
                celula.fill = fundo
    folha.page_setup.orientation = "landscape"
    folha.page_setup.paperSize = folha.PAPERSIZE_A3

    folha = livro.create_sheet("ResumoOrlas")
    folha.append(["Material", "Nome_Orlas", "ML_QT", "stock/enc", "Marca / Ref.", "Larg X Esp",
                  "ML", "Obs."])
    resumo = lmi.resumo_orlas(lista, margem)
    for g in resumo:
        refs_g = ", ".join((refs or {}).get((g.get("material_lista", g["material"]), g["orla"]), []))
        folha.append([g["material"], g["orla"], round(g["ml"], 2), "", refs_g, g["larg_x_esp"],
                      g["ml_final"], ""])
    folha = livro.create_sheet("Encomenda_Orlas")
    folha.append(["Orla", "Larg X Esp", "ML", "Origem", "Ref PHC", "stock/enc", "Notas",
                  "Materiais"])
    for e in encomenda_da_lista(lista, resumo, refs, lembradas):
        folha.append([e["orla"], e["larg_x_esp"], e["ml_final"], lmi.texto_origem_orla(e),
                      e["ref"] or ", ".join(e["refs"]), e["stock"], e["obs"],
                      ", ".join(e["materiais"])])

    folha = livro.create_sheet("MP_Placas")
    folha.append(["Material", "Código Woodstore", "Comprimento", "Largura", "Esp", "Peças", "M2",
                  f"M2 c/ {desperdicio:.0%}", "Nº placas (estim.)"])
    for g in lmi.resumo_placas(lista, desperdicio):
        placa = (placas or {}).get(g["material"])
        folha.append([g["material"], placa["codigo"] if placa else None,
                      placa["comp"] if placa else None, placa["larg"] if placa else None,
                      _numero(g["esp"]), g["pecas"], round(g["m2"], 3),
                      round(g["m2_desperdicio"], 3),
                      lmi.placas_estimadas(g["m2_desperdicio"], placa)])

    folha = livro.create_sheet("Lacagem")
    folha.append(["ID", "Descricao", "Material", "Comp", "Larg", "Qt", "Notas", "Tipo_Lacagem"])
    for l in lmi.candidatas_lacagem(lista):
        v = l["v"]
        folha.append([l["id"], v.get("Descricao", ""), v.get("Material", ""),
                      _numero(v.get("Comp.", "")), _numero(v.get("Larg.", "")),
                      _numero(v.get("Qt.", "")), v.get("Notas", ""), v.get("Tipo_Lacagem", "")])
    nomes = {lmi.TIPO_FERRAGEM: "1_FERRAGENS", lmi.TIPO_COMPRADO: "2_PURCH",
             lmi.TIPO_SPP: "3_SPP", lmi.TIPO_EXTRA: "4_EXTRA"}
    for tipo, nome in nomes.items():
        grupo = [g for g in ferragens or [] if g["tipo"] == tipo]
        if not grupo:
            continue
        folha = livro.create_sheet(nome)
        if tipo == lmi.TIPO_SPP:
            folha.append(["Ref PHC", "Ref Fornecedor", "Descrição", "Cor", "Qt", "Comp (mm)",
                          "Larg x Esp", "Artigo", "Notas", "Receb", "Envia"])
            for g in grupo:
                for corte in lmi.cortes_da_ferragem(g):
                    secao_pf = " x ".join(f"{lmi._f(x):g}" for x in (corte["larg"], corte["esp"])
                                         if lmi._f(x))
                    notas = g.get("obs", "")
                    if "grupo" in corte:   # corte agrupado: a conta fica nas Notas
                        notas = f"Agrupado = {corte['conta']}" + (f" · {notas}" if notas else "")
                    folha.append([g["ref_phc"], g["ref_fornecedor"], g["descricao"],
                                  g.get("cor", ""), corte["qt"], _numero(str(corte["comp"])),
                                  secao_pf or g.get("medidas", ""), corte["artigo"],
                                  notas, "", ""])
            continue
        folha.append(["Ref PHC", "Ref Fornecedor", "Descrição", "Cor",
                      "Dimensões (C x L x E)" if tipo == lmi.TIPO_COMPRADO else "Medidas",
                      "Qt", "UN", "Artigos", "Notas", "Receb", "Envia"])
        for g in grupo:
            folha.append([g["ref_phc"], g["ref_fornecedor"], g["descricao"], g.get("cor", ""),
                          g.get("medidas", ""), round(g["qt"], 3), g["un"],
                          ", ".join(g.get("artigos") or []) or g.get("artigo_principal", ""),
                          g.get("obs", ""), "", ""])
    for folha in livro.worksheets:
        folha.cell(row=1, column=1).font = negrito
    livro.save(destino)
    return destino


def pdf_palete(destino: Path, lista: dict, imagem: Path | str | None = None,
               copias: int = 1) -> Path:
    """A etiqueta para pôr nas paletes (era a folha 5_ETIQUETA_PALETE do Excel): A4 ao alto,
    título, texto em destaque, Nº Processo Interno, Ref_Cliente (a vermelho), a imagem da
    obra, N.º Volumes, Peso e três linhas livres. ``copias``: páginas iguais (uma por palete)."""
    from reportlab.lib import colors  # noqa: PLC0415
    from reportlab.lib.pagesizes import A4  # noqa: PLC0415
    from reportlab.lib.units import mm  # noqa: PLC0415
    from reportlab.lib.utils import ImageReader  # noqa: PLC0415
    from reportlab.pdfgen import canvas as rl_canvas  # noqa: PLC0415

    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    guardar_antigo(destino)
    d = lmi.dados_palete(lista)
    largura, altura = A4
    margem = 8 * mm  # margens mínimas: imagem maior (o Paulo, 30-11)
    util = largura - 2 * margem
    tela = rl_canvas.Canvas(str(destino), pagesize=A4)
    tela.setTitle(f"Etiqueta palete — {lista.get('obra', '')}")
    tela.setAuthor("Martelo V3")
    vermelho = colors.HexColor("#E00000")
    cinza = colors.HexColor("#7F8C8D")

    def caixa(x, y, w, h):
        tela.setStrokeColor(cinza)
        tela.setLineWidth(0.6)
        tela.rect(x, y, w, h)

    def texto_cabido(texto, fonte, tamanho, w):
        """Diminui a letra até o texto caber na largura."""
        while tamanho > 8 and tela.stringWidth(texto, fonte, tamanho) > w:
            tamanho -= 1
        return tamanho

    for _ in range(max(1, int(copias))):
        y = altura - margem
        tela.setFillColor(colors.black)
        tela.setFont("Helvetica-Bold", 20)
        tela.drawCentredString(largura / 2, y - 18, d["titulo"] or "Etiqueta Palete")
        tela.setLineWidth(1)
        tela.line(margem, y - 26, largura - margem, y - 26)
        y -= 34
        # Texto em destaque
        caixa(margem, y - 26 * mm / 2.2, util, 26 * mm / 2.2)
        if d["destaque"]:
            tamanho = texto_cabido(d["destaque"], "Helvetica-Bold", 22, util - 10)
            tela.setFont("Helvetica-Bold", tamanho)
            tela.drawCentredString(largura / 2, y - 26 * mm / 2.2 + 8, d["destaque"])
        y -= 26 * mm / 2.2 + 6
        # Nº Processo Interno | Ref_Cliente
        metade = (util - 6) / 2
        alto = 24 * mm
        for x, titulo, valor, cor, fonte in (
            (margem, "Nº Processo Interno", d["processo"], colors.black, "Helvetica-BoldOblique"),
            (margem + metade + 6, "Ref_Cliente:", d["ref_cliente"], vermelho, "Helvetica-Bold"),
        ):
            caixa(x, y - alto, metade, alto)
            tela.setFillColor(colors.black)
            tela.setFont("Helvetica", 9)
            tela.drawString(x + 4, y - 11, titulo)
            tela.setStrokeColor(cinza)
            tela.line(x, y - 15, x + metade, y - 15)
            tela.setFillColor(cor)
            tamanho = texto_cabido(str(valor or ""), fonte, 26, metade - 10)
            tela.setFont(fonte, tamanho)
            if cor is vermelho:
                tela.drawCentredString(x + metade / 2, y - alto + 10, str(valor or ""))
            else:
                tela.drawString(x + 6, y - alto + 10, str(valor or ""))
        y -= alto + 6
        # Imagem da obra
        alto_img = 138 * mm
        caixa_img = (margem, y - alto_img, util, alto_img)
        caminho = Path(imagem) if imagem else None
        if caminho and caminho.is_file():
            try:
                leitor = ImageReader(str(caminho))
                iw, ih = leitor.getSize()
                escala = min(util / iw, alto_img / ih)
                w, h = iw * escala, ih * escala
                tela.drawImage(leitor, margem + (util - w) / 2, y - alto_img + (alto_img - h) / 2,
                               w, h, preserveAspectRatio=True, mask="auto")
            except Exception:  # imagem estragada: fica o espaço em branco
                pass
        else:
            caixa(*caixa_img)
        y -= alto_img + 10
        # N.º Volumes e Peso
        tela.setFillColor(colors.black)
        tela.setFont("Helvetica", 11)
        tela.drawString(margem, y - 22, "N.º Volumes:")
        tela.setStrokeColor(colors.black)
        tela.line(margem + 75, y - 24, margem + 190, y - 24)
        tela.drawString(margem + 196, y - 22, "/")
        tela.line(margem + 206, y - 24, margem + 330, y - 24)
        tela.setFont("Helvetica-Bold", 16)
        tela.drawCentredString(margem + 132, y - 21, str(d["volumes"] or ""))
        tela.drawCentredString(margem + 268, y - 21, str(d["total_volumes"] or ""))
        px, pw, ph = largura - margem - 44 * mm, 44 * mm, 24 * mm
        caixa(px, y - ph + 14, pw, ph)
        tela.setFont("Helvetica", 9)
        tela.setFillColor(colors.black)
        tela.drawCentredString(px + pw / 2, y + 14 - 11, "Peso")
        tela.setFillColor(vermelho)
        tela.setFont("Helvetica-Bold", 20)
        tela.drawRightString(px + pw - 6, y - ph + 22, f"{d['peso']} kg" if d["peso"] else "kg")
        y -= ph + 8
        # Linhas livres
        tela.setFillColor(colors.black)
        for chave in ("linha1", "linha2", "linha3"):
            y -= 26
            tela.setStrokeColor(colors.black)
            tela.line(margem, y, largura - margem, y)
            if d[chave]:
                tela.setFont("Helvetica", 13)
                tela.drawString(margem + 4, y + 5, d[chave])
        tela.setFont("Helvetica", 7)
        tela.setFillColor(cinza)
        tela.drawString(margem, 4 * mm, f"{lista.get('obra', '')} · Etiqueta palete · Martelo V3 · "
                                         f"{datetime.now():%d-%m-%Y %H:%M}")
        tela.showPage()
    tela.save()
    return destino
