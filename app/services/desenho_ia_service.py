"""Leitura do desenho do cliente por IA (Claude), para a janela «Montar por passos».

A leitura no próprio computador, sem chave, está em ``desenho_local_service``.

Só saem deste computador as imagens das páginas que o utilizador escolheu: nem
preços, nem materiais do Martelo, nem dados do orçamento. A resposta é uma
proposta; o emparelhamento com os módulos e os materiais do Martelo faz-se aqui e
quem decide é o utilizador.

A chave de acesso é de cada pessoa e fica no Gestor de Credenciais do Windows,
como o login (ver ``app/core/login_memorizado.py``). Sem chave, ou sem o
componente ``anthropic`` instalado, o resto da janela funciona na mesma.
"""

from __future__ import annotations

import base64
from importlib.util import find_spec
from typing import Literal

from pydantic import BaseModel, Field

from app.services import ollama_local

MODELO = "claude-opus-5-5"
ALVO_CHAVE = "Martelo Orcamentos V3 (leitura de desenhos)"

INSTRUCOES = """\
És orçamentista numa carpintaria portuguesa de mobiliário por medida. As imagens são \
páginas de um pedido desenhado à mão, quase sempre de roupeiros de portas de abrir. \
Lê o que está desenhado e escrito. Não inventes: o que não estiver no desenho fica \
vazio e o que não tiveres a certeza vai para as dúvidas, em português de Portugal, \
numa frase curta.

Como estes desenhos costumam ser:
- As medidas vêm em centímetros (264 ou 173,2). Devolve-as sempre em milímetros.
- Cada roupeiro tem, em geral, uma vista fechada, um corte de lado (altura e \
profundidade) e uma vista por dentro. É um só artigo, não são três.
- «Parede» ou «P» num dos lados: encosta à parede. «Vista» ou «V»: lateral à vista.
- Um «2» pequeno junto a um lado é a folga ou o remate, não é quantidade.
- Conta as portas na vista fechada. Na vista por dentro, conta por cada divisão as \
gavetas, as prateleiras e os varões. Varão «extraível» ou «trombone» é à parte.
- As larguras das divisões só se preenchem se estiverem escritas.
- Um vão aberto, sem porta, no meio do móvel é um nicho.
- Quantidade é 1, a não ser que esteja escrito que há mais iguais.
- Materiais e ferragens: copia as palavras do cliente, sem as interpretar.
- A letra é difícil. As palavras costumam ser estas: linho (interior), lacado (frentes), \
DTC (corrediça), tic-tac, puxador fresado, puxador de aplicar (puxador), LED. Códigos como \
H1176 ou B116 são a cor das frentes. «ORÇ» e um número é só a referência do pedido.
- Às vezes vêm na folha impressa «Pedido de roupeiros»: as cruzes e os campos escritos \
mandam; se não baterem certo com o desenho, diz nas dúvidas. Um quadro por preencher não \
é um roupeiro. «Fundo» é a profundidade.
"""


class Divisao(BaseModel):
    largura: int | None = Field(description="Largura em mm, só se estiver escrita")
    portas: int
    gavetas: int
    prateleiras: int
    varoes: int
    varoes_extraiveis: int
    nicho: bool


class Roupeiro(BaseModel):
    nome: str = Field(description="Nome ou número no desenho, por exemplo R1")
    pagina: int = Field(description="Número da imagem, a começar em 1")
    quantidade: int
    altura: int | None
    largura: int | None
    profundidade: int | None
    lado_esquerdo: Literal["parede", "vista", "não se vê"]
    lado_direito: Literal["parede", "vista", "não se vê"]
    divisoes: list[Divisao] = Field(description="Da esquerda para a direita")
    led: bool
    de_correr: bool
    duvidas: list[str]


class Material(BaseModel):
    onde: Literal["interior", "frentes", "puxador", "dobradiça", "corrediça"]
    texto: str = Field(description="Palavras do cliente, por exemplo «linho»")


class LeituraDesenho(BaseModel):
    roupeiros: list[Roupeiro]
    materiais: list[Material]
    notas: list[str] = Field(description="Outros pedidos escritos no desenho")


def estado() -> dict[str, bool | str | None]:
    """What is missing before a drawing can be read."""
    modelos = ollama_local.modelos_com_visao()
    return {
        "local": modelos[0] if modelos else None,
        "componente": find_spec("anthropic") is not None,
        "chave": _ler_chave() is not None,
    }


def guardar_chave(chave: str) -> None:
    """Keep the user's own key in the Windows Credential Manager."""
    chave = chave.strip()
    if not chave.startswith("sk-ant-"):
        raise ValueError("Essa não parece ser uma chave da Anthropic (sk-ant-…).")
    import win32cred

    win32cred.CredWrite(
        {
            "Type": win32cred.CRED_TYPE_GENERIC,
            "TargetName": ALVO_CHAVE,
            "UserName": "anthropic",
            "CredentialBlob": chave,
            "Persist": win32cred.CRED_PERSIST_LOCAL_MACHINE,
            "Comment": "Chave para o Martelo ler desenhos de clientes",
        },
        0,
    )


def _ler_chave() -> str | None:
    try:
        import win32cred

        credencial = win32cred.CredRead(ALVO_CHAVE, win32cred.CRED_TYPE_GENERIC)
        return credencial["CredentialBlob"].decode("utf-16-le") or None
    except Exception:  # noqa: BLE001 -- sem chave guardada é o caso normal
        return None


def ler_desenho(paginas: list[bytes]) -> LeituraDesenho:
    """Read the drawing pages (JPEG) and return the proposal."""
    chave = _ler_chave()
    if chave is None:
        raise ValueError("Falta a chave de acesso para ler desenhos.")
    try:
        import anthropic
    except ImportError as erro:
        raise ValueError("Falta instalar o componente de leitura.") from erro

    conteudo: list[dict] = []
    for numero, pagina in enumerate(paginas, start=1):
        conteudo += [
            {"type": "text", "text": f"Imagem {numero}:"},
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/jpeg",
                    "data": base64.standard_b64encode(pagina).decode(),
                },
            },
        ]
    conteudo.append({"type": "text", "text": "Lê este pedido."})
    try:
        resposta = anthropic.Anthropic(api_key=chave, timeout=300.0).messages.parse(
            model=MODELO,
            max_tokens=16000,
            system=INSTRUCOES,
            messages=[{"role": "user", "content": conteudo}],
            output_format=LeituraDesenho,
        )
    except anthropic.AuthenticationError as erro:
        raise ValueError("A chave de acesso não foi aceite.") from erro
    except anthropic.RateLimitError as erro:
        raise ValueError("Há demasiados pedidos agora. Tente daqui a pouco.") from erro
    except anthropic.APIStatusError as erro:
        if "credit" in str(erro).lower():
            raise ValueError("A conta da chave não tem saldo.") from erro
        raise ValueError(
            f"O serviço de leitura respondeu com um erro ({erro.status_code})."
        ) from erro
    except anthropic.APIConnectionError as erro:
        raise ValueError("Sem ligação ao serviço de leitura.") from erro
    if resposta.parsed_output is None:
        raise ValueError("Não foi possível ler este desenho.")
    return resposta.parsed_output
