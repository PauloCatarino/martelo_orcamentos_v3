"""Gravar ficheiros de texto em pastas partilhadas sem os deixar meio escritos."""
from __future__ import annotations

import os
import socket
from pathlib import Path


def gravar_texto_atomico(caminho: Path | str, texto: str) -> Path:
    """Escreve num temporário e troca pelo ficheiro (``os.replace``).

    O temporário leva o nome do PC e o número do processo: dois PCs a gravar o mesmo
    ficheiro ao mesmo tempo não escrevem um por cima do temporário do outro.
    """
    caminho = Path(caminho)
    temporario = caminho.with_name(f"{caminho.name}.{socket.gethostname()}.{os.getpid()}.tmp")
    temporario.write_text(texto, encoding="utf-8")
    os.replace(temporario, caminho)
    return caminho
