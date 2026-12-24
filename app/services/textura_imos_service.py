"""Textura de um decor novo para o iX CAD: a imagem e o DWG que vão no ZIP da placa.

O CAD não lê a imagem diretamente: lê ``IVIS\\MatDWG\\<material>.dwg``, que aponta para
``IVIS\\<material>.jpg``. A imagem TEM de ter o nome do material, senão o Organizer mostra a
paleta. O DWG faz-se a partir de um da Egger que já lá está, na consola do iX CAD deste PC
(testado pelo Paulo a 24-12-2026 com o M6053, o M2106 e o M6054). Aqui nada se grava na biblioteca.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from collections.abc import Collection
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

from app.domain import placas_nomes as pn

PASTA_IVIS = Path(r"I:\Library\IVIS")
PASTA_DWG = PASTA_IVIS / "MatDWG"
MOLDE = "EG_H1180_M"
MAX_NOME = 30
LARGURA_IMAGEM = 1024
#: Como começam os nomes na biblioteca; o primeiro é o que se dá aos materiais novos.
_PREFIXOS = {"EGGER": ("EG",), "SONAE": ("INNOVUS", "IN"), "FINSA": ("FINSA", "FI"),
             "POLYREY": ("POLYREY", "PY")}


@dataclass(frozen=True)
class Textura:
    cor: str
    material: str
    imagem: Path
    #: 90 com o veio ao alto na imagem, 0 com o veio deitado: fica ao comprimento da peça.
    rotacao: int


def _codigo(texto: object) -> str:
    return re.sub(r"[^A-Z0-9]+", "", pn.limpar(texto))


def consola_ix() -> Path | None:
    """O programa do iX CAD que faz o DWG, ou ``None`` se este PC não o tiver."""
    from app.services.imos_cad_service import localizar_instalacao  # noqa: PLC0415

    instalacao = localizar_instalacao()
    consola = instalacao.executavel.with_name("accoreconsole.exe") if instalacao else None
    return consola if consola and consola.is_file() else None


def imagem_do_decor(placa: pn.Placa, indice: dict[str, Path]) -> Path | None:
    """A imagem da biblioteca com a referência deste fabricante; a do mesmo acabamento primeiro."""
    referencia, acabamento = _codigo(placa.referencia), _codigo(placa.acabamento)
    prefixos = _PREFIXOS.get(pn.fabricante_normalizado(placa.fabricante))
    # Sem o fabricante, «008» ou «25V» podem ser de qualquer um: é o utilizador que escolhe.
    if not referencia or not prefixos:
        return None
    padrao = re.compile(rf"(?:{'|'.join(prefixos)})_{referencia}(?:_(.+))?")
    achadas = [(m.group(1) != acabamento, len(nome), nome)
               for nome in indice if (m := padrao.fullmatch(nome))]
    return indice[min(achadas)[2]] if achadas else None


@lru_cache(maxsize=256)
def veio_ao_alto(imagem: Path) -> bool:
    """Palpite: com o veio ao alto a cor muda mais para o lado do que para baixo."""
    with Image.open(imagem) as original:
        original.draft("L", (512, 512))
        cinza = original.convert("L")
    lado = min(cinza.size)
    cinza = cinza.crop((0, 0, lado, lado)).resize((256, 256))

    def muda(x: int, y: int) -> float:
        return ImageStat.Stat(ImageChops.difference(cinza, ImageChops.offset(cinza, x, y))).mean[0]

    return muda(1, 0) >= muda(0, 1)


def nomes_livres(placa: pn.Placa, ocupados: Collection[str]) -> tuple[str, str] | None:
    """``(cor, material)`` que ainda não existem, ou ``None``."""
    fabricante = pn.fabricante_normalizado(placa.fabricante)
    prefixo = _PREFIXOS.get(fabricante, (_codigo(fabricante)[:10] or "LE",))[0]
    base = f"{prefixo}_{_codigo(placa.referencia) or _codigo(placa.cor)}"[:MAX_NOME]
    cor = f"{base}_{_codigo(placa.acabamento)}".rstrip("_")[:MAX_NOME]
    ocupados = {o.upper() for o in ocupados}
    if base.endswith("_") or cor in ocupados:
        return None
    material = next((n for n in (base, cor) if n not in ocupados), None)
    return (cor, material) if material else None


def nomes_da_biblioteca() -> set[str]:
    """Os materiais que já têm DWG (as imagens vêm do índice de texturas)."""
    return {f.stem.upper() for f in PASTA_DWG.iterdir() if f.suffix.lower() == ".dwg"}


def jpg_leve(imagem: Path) -> tuple[bytes, int, int]:
    """A imagem em JPG com 1024 de largura: o iMos recomenda até 1 MB."""
    try:
        with Image.open(imagem) as original:
            copia = original.convert("RGB")
    except Image.DecompressionBombError as erro:
        raise ValueError(f"A imagem é grande demais: {imagem}") from erro
    if copia.width > LARGURA_IMAGEM:
        altura = max(1, round(copia.height * LARGURA_IMAGEM / copia.width))
        copia = copia.resize((LARGURA_IMAGEM, altura))
    memoria = BytesIO()
    copia.save(memoria, "JPEG", quality=88)
    return memoria.getvalue(), copia.width, copia.height


def dxf_do_material(molde: str, material: str, largura: int, altura: int) -> str:
    """Troca no DXF do molde o nome, a imagem e a proporção."""
    linhas = [linha.rstrip("\r") for linha in molde.split("\n")]
    pares = [(linhas[i].strip(), linhas[i + 1]) for i in range(0, len(linhas) - 1, 2)]
    inicios = [i for i, (c, _v) in enumerate(pares) if c == "0"] + [len(pares)]
    entidades = [pares[a:b] for a, b in zip(inicios, inicios[1:])]
    # O FBXASSET guarda uma cópia dos dados do decor da Egger: sai a referência e o registo.
    registos = set()
    for e in entidades:
        if e[0][1] == "DICTIONARY" and ("3", "FBXASSET") in e:
            k = e.index(("3", "FBXASSET"))
            registos.add(e[k + 1][1])
            del e[k:k + 2]
    trocas = {MOLDE: material, f"{MOLDE}.jpg": f"{material}.jpg"}
    saida, mudados = pares[:inicios[0]], 0
    for e in entidades:
        if e[0][1] == "XRECORD" and any(c == "5" and v in registos for c, v in e):
            continue
        if e[0][1] == "MATERIAL" and ("1", MOLDE) in e:
            # A matriz da imagem: o 1.º valor é a escala na largura e o 6.º na altura.
            m = [i for i, (c, _v) in enumerate(e) if c == "43"]
            e[m[5]] = ("43", repr(float(e[m[0]][1]) * largura / altura))
            mudados += 1
        saida += [(c, trocas.get(v, v)) for c, v in e]
    texto = "".join(f"{c:>3}\r\n{v}\r\n" for c, v in saida)
    if mudados != 1 or MOLDE in texto:
        raise ValueError(f"O molde {MOLDE}.dwg não é o esperado: não consigo criar a textura.")
    return texto


def _correr(consola: Path, pasta: Path, comandos: list[str], resultado: str, abrir: str = "") -> None:
    guiao = pasta / f"{resultado}.scr"
    guiao.write_text("\n".join(["_FILEDIA", "0", *comandos, ""]), encoding="mbcs")
    entrada = ["/i", str(pasta / abrir)] if abrir else []
    try:
        subprocess.run(
            [str(consola), *entrada, "/s", str(guiao), "/l", "en-US"], cwd=pasta, timeout=90,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0,
            check=False)
    except subprocess.TimeoutExpired as erro:
        raise ValueError("O iX CAD demorou demasiado a criar a textura.") from erro
    if not (pasta / resultado).is_file():
        raise ValueError("O iX CAD não conseguiu criar a textura.")


def criar_ficheiros(textura: Textura) -> dict[str, bytes]:
    """``{caminho no ZIP: conteúdo}`` com a imagem e o DWG. Demora alguns segundos."""
    consola = consola_ix()
    if consola is None:
        raise ValueError("Para criar a textura este PC precisa do iX CAD instalado.")
    jpg, largura, altura = jpg_leve(textura.imagem)
    material = textura.material
    with tempfile.TemporaryDirectory(prefix="martelo_textura_", ignore_cleanup_errors=True) as nome:
        pasta = Path(nome)
        shutil.copyfile(PASTA_DWG / f"{MOLDE}.dwg", pasta / "molde.dwg")
        _correr(consola, pasta, ["_DXFOUT", str(pasta / "molde.dxf"), "16"], "molde.dxf", "molde.dwg")
        (pasta / "novo.dxf").write_text(
            dxf_do_material((pasta / "molde.dxf").read_text(encoding="utf-8"), material, largura, altura),
            encoding="utf-8", newline="")
        _correr(consola, pasta, ["_DXFIN", str(pasta / "novo.dxf"), "_SAVEAS", "2018",
                                 str(pasta / f"{material}.dwg")], f"{material}.dwg")
        dwg = (pasta / f"{material}.dwg").read_bytes()
        # Volta a ler o que ficou gravado: um DWG vazio só se notava no CAD.
        _correr(consola, pasta, ["_DXFOUT", str(pasta / "volta.dxf"), "16"], "volta.dxf", f"{material}.dwg")
        volta = (pasta / "volta.dxf").read_text(encoding="utf-8", errors="replace").splitlines()
    if material not in volta or f"{material}.jpg" not in volta:
        raise ValueError("O DWG da textura ficou incompleto.")
    return {f"SYS/IVIS/{material}.jpg": jpg, f"SYS/IVIS/MatDWG/{material}.dwg": dwg}
