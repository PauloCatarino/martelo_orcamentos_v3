"""PDF «Desenhos 3D» do orçamento: as imagens dos itens feitos no configurador 3D.

Uma página A4 ao baixo por item, com duas imagens em perspetiva lado a lado: portas
fechadas e portas abertas. Serve para o cliente ver o móvel ao lado do orçamento.
Não leva preços nem logótipo. As imagens chegam já tiradas (PNG) pela página do
configurador; aqui só se aparam, põem em fundo branco e paginam.
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

#: Margem (px) que fica à volta do desenho depois de aparado.
MARGEM_APARAR = 60
#: Diferença para o branco a partir da qual um ponto conta como desenho (as linhas
#: do chão são muito claras e não contam).
LIMIAR_DESENHO = 28

_CASTANHO = HexColor("#3b2f26")
_CINZA = HexColor("#6d5f52")
_CLARO = HexColor("#e6ddd0")


@dataclass(frozen=True)
class PaginaDesenho3D:
    """One budget item with its two pictures (PNG bytes; either may be missing)."""

    numero: int
    codigo: str
    titulo: str
    altura: float | None
    largura: float | None
    profundidade: float | None
    quantidade: float | None = 1
    fechado: bytes | None = None
    aberto: bytes | None = None


def preparar_imagem(png: bytes) -> Image.Image:
    """White background and cropped to the drawing, with a small margin."""
    original = Image.open(io.BytesIO(png)).convert("RGBA")
    fundo = Image.new("RGBA", original.size, (255, 255, 255, 255))
    fundo.alpha_composite(original)
    imagem = fundo.convert("RGB")
    branco = Image.new("RGB", imagem.size, (255, 255, 255))
    diferenca = ImageChops.difference(imagem, branco).convert("L")
    caixa = diferenca.point(lambda v: 255 if v > LIMIAR_DESENHO else 0).getbbox()
    if caixa is None:
        return imagem
    return imagem.crop(
        (
            max(0, caixa[0] - MARGEM_APARAR),
            max(0, caixa[1] - MARGEM_APARAR),
            min(imagem.width, caixa[2] + MARGEM_APARAR),
            min(imagem.height, caixa[3] + MARGEM_APARAR),
        )
    )


def _leitor(imagem: Image.Image) -> ImageReader:
    memoria = io.BytesIO()
    imagem.save(memoria, "JPEG", quality=88)
    memoria.seek(0)
    return ImageReader(memoria)


def _medida(valor) -> str:
    try:
        return str(round(float(valor)))
    except (TypeError, ValueError):
        return "?"


def gerar_pdf_desenhos_3d(
    output: Path,
    *,
    num_versao: str,
    cliente: str = "",
    ref_cliente: str = "",
    paginas: list[PaginaDesenho3D],
) -> Path:
    """Write the PDF; raises ``ValueError`` when there is no picture at all."""
    paginas = [p for p in paginas if p.fechado or p.aberto]
    if not paginas:
        raise ValueError("Não há nenhum desenho 3D para exportar.")
    largura, altura = landscape(A4)
    margem = 14 * mm
    pdf = canvas.Canvas(str(output), pagesize=(largura, altura))
    pdf.setTitle(f"Desenhos 3D - Orçamento {num_versao}")
    for indice, pagina in enumerate(paginas, start=1):
        pdf.setFillColor(_CASTANHO)
        pdf.setFont("Helvetica-Bold", 15)
        pdf.drawString(margem, altura - 15 * mm, f"Desenhos 3D  ·  Orçamento {num_versao}")
        pdf.setFont("Helvetica", 10)
        pdf.setFillColor(_CINZA)
        direita = cliente + (f"  ·  Ref. cliente {ref_cliente}" if ref_cliente else "")
        pdf.drawRightString(largura - margem, altura - 15 * mm, direita)
        pdf.setStrokeColor(_CLARO)
        pdf.setLineWidth(1)
        pdf.line(margem, altura - 18.5 * mm, largura - margem, altura - 18.5 * mm)

        pdf.setFillColor(_CASTANHO)
        pdf.setFont("Helvetica-Bold", 12.5)
        pdf.drawString(margem, altura - 26 * mm, f"Item {pagina.numero}  ·  {pagina.codigo}")
        pdf.setFont("Helvetica", 10.5)
        pdf.drawString(margem, altura - 31.5 * mm, (pagina.titulo or "")[:120])
        pdf.setFillColor(_CINZA)
        pdf.setFont("Helvetica", 10)
        pdf.drawRightString(
            largura - margem,
            altura - 26 * mm,
            "Altura × Largura × Profundidade:  "
            f"{_medida(pagina.altura)} × {_medida(pagina.largura)} × {_medida(pagina.profundidade)} mm",
        )
        if pagina.quantidade not in (None, 1) and float(pagina.quantidade) != 1:
            pdf.drawRightString(
                largura - margem, altura - 31.5 * mm, f"Quantidade: {_medida(pagina.quantidade)}"
            )

        topo, base, intervalo = altura - 37 * mm, 17 * mm, 6 * mm
        caixa_l = (largura - 2 * margem - intervalo) / 2
        for coluna, (png, legenda) in enumerate(
            ((pagina.fechado, "Portas fechadas"), (pagina.aberto, "Portas abertas"))
        ):
            x0 = margem + coluna * (caixa_l + intervalo)
            pdf.setStrokeColor(_CLARO)
            pdf.roundRect(x0, base, caixa_l, topo - base, 3 * mm, stroke=1, fill=0)
            if png:
                imagem = preparar_imagem(png)
                util_l, util_a = caixa_l - 6 * mm, topo - base - 13 * mm
                escala = min(util_l / imagem.width, util_a / imagem.height)
                pdf.drawImage(
                    _leitor(imagem),
                    x0 + (caixa_l - imagem.width * escala) / 2,
                    base + 10 * mm + (util_a - imagem.height * escala) / 2,
                    imagem.width * escala,
                    imagem.height * escala,
                )
            pdf.setFillColor(_CINZA)
            pdf.setFont("Helvetica", 9.5)
            pdf.drawCentredString(x0 + caixa_l / 2, base + 3.5 * mm, legenda)

        pdf.setFont("Helvetica", 8)
        pdf.setFillColor(_CINZA)
        pdf.drawString(
            margem,
            9 * mm,
            "Imagens 3D ilustrativas, geradas a partir do orçamento. Cores e proporções "
            "aproximadas; não substituem o desenho de fabrico.",
        )
        pdf.drawRightString(largura - margem, 9 * mm, f"Página {indice} de {len(paginas)}")
        pdf.showPage()
    pdf.save()
    return output
