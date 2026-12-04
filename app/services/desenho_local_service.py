"""Leitura do desenho do cliente com o Ollama deste PC (nada sai do computador).

Medido a 04-12-2026 com o qwen3.5:9b em 7 pedidos (19 roupeiros): lê bem as medidas e
os materiais, mas conta mal portas, gavetas e prateleiras, mesmo com o desenho
ampliado. Por isso não se lhe pede o interior: os módulos são os que a janela sugere
pela largura. A segunda leitura, ao recorte de cada roupeiro, confirma a largura e
lê os lados; o que não se percebe fica por confirmar.
"""

from __future__ import annotations

import base64
import json
import re
from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel, ValidationError
from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QImage

from app.services import ollama_local
from app.services.desenho_ia_service import (
    INSTRUCOES,
    LeituraDesenho,
    Material,
    Roupeiro,
)

#: Segundos que se espera por cada resposta do modelo.
ESPERA = 600

PEDIDO_PAGINA = """\
Lê esta página. Para cada roupeiro dá também a «caixa» [x1, y1, x2, y2], de 0 a 1000, \
que apanha os desenhos dele todos (fechado, corte de lado e aberto) e o que está escrito \
à volta. Os materiais escritos no fundo da página valem para todos."""

PEDIDO_LADOS = """\
Desenho à mão de um roupeiro fechado. Ao lado do roupeiro, na vertical ou inclinado, está \
escrito «Parede» (ou só «P») ou «vista». O que está escrito à esquerda do roupeiro? E à \
direita? Por baixo está a largura em centímetros."""


class _RoupeiroNaPagina(BaseModel):
    nome: str
    quantidade: int
    altura: int | None
    largura: int | None
    profundidade: int | None
    led: bool
    portas: Literal["de abrir", "de correr (com setas)"]
    caixa: list[int]


class _Pagina(BaseModel):
    roupeiros: list[_RoupeiroNaPagina]
    materiais: list[Material]


class _Lados(BaseModel):
    escrito_a_esquerda: str
    escrito_a_direita: str
    largura_cm: float


def modelo_com_visao() -> str | None:
    """The first installed Ollama model that can read images."""
    return next(iter(ollama_local.modelos_com_visao()), None)


def ler_desenho(
    paginas: list[bytes],
    progresso: Callable[[str], None] = lambda _texto: None,
    parar: Callable[[], bool] = lambda: False,
) -> LeituraDesenho:
    """Read the pages (JPEG) on this computer and return the proposal."""
    modelo = modelo_com_visao()
    if modelo is None:
        raise ValueError(
            "Este computador não tem o Ollama a correr com um modelo que leia imagens."
        )
    roupeiros: list[Roupeiro] = []
    materiais: list[Material] = []
    for numero, dados in enumerate(paginas, start=1):
        imagem = QImage.fromData(dados)
        progresso(f"A ler a página {numero} de {len(paginas)} neste computador…")
        pagina = _perguntar(modelo, PEDIDO_PAGINA, imagem, 2000, _Pagina, INSTRUCOES)
        for material in pagina.materiais:
            # A primeira leitura de cada coisa é a boa; as seguintes são ruído.
            if material.onde not in {m.onde for m in materiais}:
                materiais.append(material)
        for i, lido in enumerate(pagina.roupeiros, start=1):
            if parar():
                raise ValueError("A leitura foi interrompida.")
            progresso(
                f"Página {numero}: a confirmar o roupeiro {i} de "
                f"{len(pagina.roupeiros)}…"
            )
            recorte = _recortar(imagem, lido.caixa)
            lados = (
                _perguntar(modelo, PEDIDO_LADOS, recorte, 1200, _Lados)
                if recorte is not None
                else None
            )
            nome = re.search(r"\bR ?\d+\b", lido.nome)
            lido.nome = nome[0] if nome else f"R{len(roupeiros) + 1}"
            roupeiros.append(_roupeiro(lido, lados, numero))
    return LeituraDesenho(roupeiros=roupeiros, materiais=materiais, notas=[])


def _roupeiro(
    lido: _RoupeiroNaPagina, lados: _Lados | None, pagina: int
) -> Roupeiro:
    duvidas = ["Interior por ler: confirmar os módulos pelo desenho"]
    if lados and lido.largura and abs(lados.largura_cm * 10 - lido.largura) > 1:
        duvidas.append(f"Largura: {lido.largura} ou {lados.largura_cm * 10:.0f} mm?")
    if lido.largura and lido.profundidade and (
        lido.profundidade > lido.largura or lido.profundidade < 200
    ):
        duvidas.append("Largura e profundidade podem estar trocadas")
    if lido.led:
        duvidas.append("Confirmar se leva LED")
    return Roupeiro(
        **lido.model_dump(exclude={"caixa", "portas", "led"}),
        led=False,
        de_correr=lido.portas != "de abrir",
        lado_esquerdo=_lado(lados.escrito_a_esquerda if lados else ""),
        lado_direito=_lado(lados.escrito_a_direita if lados else ""),
        pagina=pagina,
        divisoes=[],
        duvidas=duvidas,
    )


def _lado(escrito: str) -> Literal["parede", "vista", "não se vê"]:
    texto = escrito.strip().lower()
    if texto == "p" or texto.startswith("pared"):
        return "parede"
    return "vista" if texto == "v" or texto.startswith("vist") else "não se vê"


def _recortar(imagem: QImage, caixa: list[int]) -> QImage | None:
    """The closed view of one wardrobe (left part of its box), with its notes."""
    if len(caixa) != 4:
        return None
    x1, y1, x2, y2 = (max(0, min(1000, v)) for v in caixa)
    if x2 - x1 < 50 or y2 - y1 < 30:
        return None
    largura, altura = imagem.width(), imagem.height()
    x, y = max(0, x1 - 48) * largura // 1000, max(0, y1 - 10) * altura // 1000
    direita = x1 + (x2 - x1) * 47 // 100
    baixo = min(1000, y2 + 10)
    return imagem.copy(x, y, direita * largura // 1000 - x, baixo * altura // 1000 - y)


def _perguntar(modelo, texto, imagem: QImage, lado: int, formato, sistema=None):
    """One question about one picture, answered in the given format."""
    if max(imagem.width(), imagem.height()) > lado:
        imagem = imagem.scaled(
            lado,
            lado,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
    memoria = QBuffer()
    memoria.open(QIODevice.OpenModeFlag.WriteOnly)
    imagem.save(memoria, "JPG", 90)
    mensagens = [{"role": "system", "content": sistema}] if sistema else []
    mensagens.append(
        {
            "role": "user",
            "content": texto,
            "images": [base64.b64encode(bytes(memoria.data())).decode()],
        }
    )
    pedido = ollama_local.pedido_chat(
        {
            "model": modelo,
            "messages": mensagens,
            "stream": False,
            "think": False,
            "format": formato.model_json_schema(),
            "keep_alive": ollama_local.MANTER_CARREGADO,
            "options": {
                "temperature": 0,
                "seed": 42,
                "num_ctx": 8192,
                "num_predict": 2500,
            },
        }
    )
    try:
        with ollama_local.abrir(pedido, timeout=ESPERA, modelo=modelo) as resposta:
            corpo = json.loads(resposta.read().decode("utf-8"))
        return formato.model_validate_json(corpo["message"]["content"])
    except ValidationError as erro:
        raise ValueError("O modelo local não conseguiu ler este desenho.") from erro
    except (RuntimeError, OSError) as erro:
        # As mensagens do ollama_local já dizem a causa e o passo seguinte.
        raise ValueError(str(erro)) from erro
