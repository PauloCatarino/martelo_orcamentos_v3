"""Testes do PDF «Desenhos 3D» (imagens dos itens feitos no configurador 3D)."""

from __future__ import annotations

import io

import pytest
from PIL import Image
from pypdf import PdfReader

from app.services.desenhos_3d_pdf_export import (
    MARGEM_APARAR,
    PaginaDesenho3D,
    gerar_pdf_desenhos_3d,
    preparar_imagem,
)


def _png(largura=800, altura=600, caixa=(300, 200, 500, 400), cor=(120, 90, 60, 255)) -> bytes:
    """Fundo transparente com um retângulo (o «móvel») e uma linha muito clara (o chão)."""
    imagem = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    for x in range(largura):
        imagem.putpixel((x, altura - 5), (240, 238, 234, 255))
    for x in range(caixa[0], caixa[2]):
        for y in range(caixa[1], caixa[3]):
            imagem.putpixel((x, y), cor)
    memoria = io.BytesIO()
    imagem.save(memoria, "PNG")
    return memoria.getvalue()


def _pagina(numero=1, **campos) -> PaginaDesenho3D:
    dados = dict(
        numero=numero, codigo=f"RP_0{numero}", titulo="ROUPEIRO 4 PORTAS ABRIR",
        altura=2500, largura=1930, profundidade=580, quantidade=1,
        fechado=_png(), aberto=_png(cor=(200, 180, 150, 255)),  # (iguais contavam como uma só no PDF)
    )  # fmt: skip
    dados.update(campos)
    return PaginaDesenho3D(**dados)


def test_imagem_fica_em_fundo_branco_e_aparada_ao_desenho() -> None:
    imagem = preparar_imagem(_png())

    assert imagem.mode == "RGB"
    # o retângulo tem 200 × 200; fica com a margem de cada lado (a linha clara do chão não conta)
    assert imagem.size == (200 + 2 * MARGEM_APARAR, 200 + 2 * MARGEM_APARAR)
    assert imagem.getpixel((0, 0)) == (255, 255, 255)
    assert imagem.getpixel((imagem.width // 2, imagem.height // 2)) == (120, 90, 60)


def test_imagem_sem_desenho_fica_inteira() -> None:
    vazio = io.BytesIO()
    Image.new("RGBA", (300, 200), (0, 0, 0, 0)).save(vazio, "PNG")

    assert preparar_imagem(vazio.getvalue()).size == (300, 200)


def test_pdf_tem_uma_pagina_por_item_sem_precos(tmp_path) -> None:
    saida = gerar_pdf_desenhos_3d(
        tmp_path / "Desenhos_3D_269999_01.pdf",
        num_versao="269999_01",
        cliente="Cliente de teste",
        ref_cliente="REF-7",
        paginas=[_pagina(1), _pagina(3, codigo="RP_03", quantidade=2)],
    )

    leitor = PdfReader(str(saida))
    assert len(leitor.pages) == 2
    primeira, segunda = (pagina.extract_text() for pagina in leitor.pages)
    assert "Desenhos 3D" in primeira and "269999_01" in primeira
    assert "Cliente de teste" in primeira and "REF-7" in primeira
    assert "Item 1" in primeira and "RP_01" in primeira
    assert "2500 × 1930 × 580 mm" in primeira
    assert "Portas fechadas" in primeira and "Portas abertas" in primeira
    assert "Página 1 de 2" in primeira and "Página 2 de 2" in segunda
    # o número do item é o do orçamento (o item 2 não tinha desenho 3D)
    assert "Item 3" in segunda and "Quantidade: 2" in segunda
    assert "€" not in primeira + segunda
    # as duas imagens de cada página estão lá
    assert all(len(pagina.images) == 2 for pagina in leitor.pages)


def test_item_so_com_uma_imagem_entra_na_mesma(tmp_path) -> None:
    saida = gerar_pdf_desenhos_3d(
        tmp_path / "d.pdf", num_versao="269999_01", paginas=[_pagina(1, aberto=None)]
    )

    leitor = PdfReader(str(saida))
    assert len(leitor.pages) == 1
    assert len(leitor.pages[0].images) == 1


def test_sem_imagens_nao_ha_pdf(tmp_path) -> None:
    saida = tmp_path / "d.pdf"

    with pytest.raises(ValueError, match="desenho 3D"):
        gerar_pdf_desenhos_3d(
            saida, num_versao="269999_01", paginas=[_pagina(1, fechado=None, aberto=None)]
        )

    assert not saida.exists()
