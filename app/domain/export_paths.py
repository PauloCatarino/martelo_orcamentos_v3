"""Regras (puras) dos nomes de pasta da exportação de orçamentos (fase 8W.4.0).

Sem DB nem Qt — apenas ``str``/``pathlib`` — para ser testável sem GUI nem
base de dados. Reproduz a convenção do Martelo V2:

    base / str(ano) / f"{num_orcamento}_{SIMPLEX}" / versao2dig

onde ``SIMPLEX`` vem do ``nome_simplex`` (senão ``nome``, senão ``"CLIENTE"``)
em maiúsculas e com os espaços trocados por ``_``. Ao escolher a pasta do
orçamento reutiliza-se uma subpasta existente que já comece por
``f"{num_orcamento}_"`` (mesmo que o SIMPLEX difira), tal como no V2.
"""

from __future__ import annotations

import re
from pathlib import Path

_CLIENTE_FALLBACK = "CLIENTE"
#: Caracteres que o Windows recusa num nome de pasta, mais espaços em branco.
_PROIBIDOS_NA_PASTA = re.compile(r'[\\/:*?"<>|\s\x00-\x1f]')


def simplificar_cliente(nome_simplex: str | None, nome: str | None) -> str:
    """Devolve o nome simplificado do cliente para o nome da pasta.

    Usa ``nome_simplex`` se preenchido, senão ``nome``, senão ``"CLIENTE"``;
    o resultado vem em maiúsculas e com os espaços trocados por ``_``.

    O que o Windows não aceita num nome de pasta (``\\ / : * ? " < > |``, tabs,
    quebras de linha) também passa a ``_`` — a mesma limpeza das pastas da
    Produção (``producao_pastas_service._sanitize_folder_name``) — e as pontas
    ficam sem pontos nem ``_``: senão ``a/b`` criava pasta dentro de pasta e
    ``..\\..\\fora`` saía do sítio.
    """
    bruto = (nome_simplex or "").strip() or (nome or "").strip() or _CLIENTE_FALLBACK
    limpo = _PROIBIDOS_NA_PASTA.sub("_", bruto.upper()).strip("._")
    return limpo or _CLIENTE_FALLBACK


def nome_pasta_orcamento(
    num_orcamento: str, nome_simplex: str | None, nome: str | None
) -> str:
    """Constrói o nome da pasta do orçamento: ``{num}_{SIMPLEX}``."""
    return f"{num_orcamento}_{simplificar_cliente(nome_simplex, nome)}"


def subpasta_versao(numero_versao: int) -> str:
    """Devolve o nome da subpasta da versão com 2 dígitos (1 -> ``"01"``)."""
    return f"{int(numero_versao):02d}"


def numero_subpasta_versao(nome: str) -> int | None:
    """``"06"`` -> 6; None quando o nome não é de uma subpasta de versão."""
    texto = (nome or "").strip()
    if len(texto) == 2 and texto.isdigit() and int(texto) > 0:
        return int(texto)
    return None


def versoes_nas_subpastas(nomes: list[str]) -> list[int]:
    """Números das subpastas de versão (``01``…``99``) da pasta-mãe, por ordem."""
    return sorted(
        {
            numero
            for numero in (numero_subpasta_versao(nome) for nome in nomes)
            if numero is not None
        }
    )


def proxima_versao_livre(nomes: list[str]) -> int:
    """Versão a seguir à mais alta que já tem pasta (01…05 -> 6; nenhuma -> 1)."""
    versoes = versoes_nas_subpastas(nomes)
    return versoes[-1] + 1 if versoes else 1


def separar_pasta_versao(pasta: Path) -> tuple[Path, int | None]:
    """(pasta-mãe, versão) de uma pasta escolhida para um orçamento antigo.

    Quem escolhe ``…/260186_INNERE/05`` está a apontar para a pasta de uma
    versão: a pasta do orçamento é a de cima. Qualquer outra pasta já é a
    pasta-mãe e devolve-se tal e qual, sem versão.
    """
    numero = numero_subpasta_versao(pasta.name)
    if numero is None:
        return pasta, None
    return pasta.parent, numero


def numero_no_nome_da_pasta(nome_pasta: str) -> str | None:
    """Número do orçamento no início do nome: ``260446_JF_VIVA`` -> ``"260446"``."""
    prefixo = (nome_pasta or "").split("_", 1)[0].strip()
    return prefixo if prefixo.isdigit() else None


def escolher_nome_pasta(
    existentes: list[str],
    num_orcamento: str,
    nome_simplex: str | None,
    nome: str | None,
) -> str:
    """Escolhe o nome da pasta do orçamento.

    Reutiliza o 1.º nome de ``existentes`` que comece por ``f"{num_orcamento}_"``
    (pasta já criada manualmente); senão constrói o nome padrão.
    """
    prefixo = f"{num_orcamento}_"
    for existente in existentes:
        if existente.startswith(prefixo):
            return existente

    return nome_pasta_orcamento(num_orcamento, nome_simplex, nome)


def encontrar_pasta_orcamento(ano_dir: Path, num_orcamento: str) -> Path | None:
    """Return the first subfolder of ``ano_dir`` starting with ``f"{num}_"``."""
    if not ano_dir.exists():
        return None

    prefixo = f"{num_orcamento}_"
    for sub in sorted(p for p in ano_dir.iterdir() if p.is_dir()):
        if sub.name.startswith(prefixo):
            return sub

    return None


def renomear_pasta_orcamento(
    ano_dir: Path, num_orcamento: str, nome_simplex: str | None, nome: str | None
) -> tuple[Path, Path] | None:
    """Rename the ``{num}_*`` budget folder to the customer's intended SIMPLEX."""
    atual = encontrar_pasta_orcamento(ano_dir, num_orcamento)
    if atual is None:
        return None

    novo_nome = nome_pasta_orcamento(num_orcamento, nome_simplex, nome)
    if atual.name == novo_nome:
        return None

    destino = ano_dir / novo_nome
    if destino.exists():
        raise FileExistsError(novo_nome)

    atual.rename(destino)
    return atual, destino
