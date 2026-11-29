"""Gera ``app/domain/cores_decores_catalogo.py``: a família de cor de cada decor dos
catálogos de placas que estão no Martelo (EGGER, Innovus/Sonae, FINSA).

Só lê a base dos catálogos (``martelo_catalogos``). Correr de novo quando entrar um
catálogo novo:

    .venv\\Scripts\\python.exe scripts\\gerar_cores_decores.py
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from sqlalchemy import distinct, select  # noqa: E402

from app.db.session import SessionLocal  # noqa: E402
from app.domain.cores_materiais import familias_do_texto, palavras  # noqa: E402
from app.models.catalogos.forn_artigo import FornArtigo  # noqa: E402

FABRICANTES = ("EGGER", "Innovus", "FINSA")
DESTINO = RAIZ / "app" / "domain" / "cores_decores_catalogo.py"


def main() -> None:
    decores: dict[str, tuple[str, set[str], str]] = {}
    with SessionLocal() as session:
        for fabricante in FABRICANTES:
            linhas = session.execute(
                select(distinct(FornArtigo.referencia), FornArtigo.nome_design)
                .where(FornArtigo.fabricante == fabricante)
                .where(FornArtigo.nome_design.isnot(None))
            ).all()
            for referencia, nome in linhas:
                partes = palavras(referencia)
                if not partes:
                    continue
                codigo = partes[0]  # «B3002 MA» -> B3002
                familias = familias_do_texto(nome)
                if codigo in decores:
                    familias |= decores[codigo][1]
                decores[codigo] = (fabricante, familias, decores.get(codigo, ("", set(), nome))[2])
    linhas_py = [
        '"""GERADO por ``scripts/gerar_cores_decores.py`` a partir dos catálogos de placas',
        "(EGGER, Innovus, FINSA) da base ``martelo_catalogos``. Não editar à mão.",
        "",
        "Código do decor -> (fabricante, nome no catálogo, famílias de cor).",
        '"""',
        "",
        "DECORES: dict[str, tuple[str, str, tuple[str, ...]]] = {",
    ]
    for codigo in sorted(decores):
        fabricante, familias, nome = decores[codigo]
        linhas_py.append(
            f"    {codigo!r}: ({fabricante!r}, {nome!r}, {tuple(sorted(familias))!r}),"
        )
    linhas_py += ["}", ""]
    DESTINO.write_text("\n".join(linhas_py), encoding="utf-8")
    com_cor = sum(1 for d in decores.values() if d[1])
    print(f"{len(decores)} decores ({com_cor} com família de cor) -> {DESTINO}")


if __name__ == "__main__":
    main()
