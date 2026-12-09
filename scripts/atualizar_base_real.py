"""Aplicar as migracoes pendentes na base REAL do Martelo (``martelo_v3``).

Para o Paulo correr quando ha uma migracao nova (por exemplo, uma tabela nova).
As migracoes que criam tabelas chamam ``martelo_aplicar_grants()``, que precisa da
conta root do MySQL: por isso este script pede a password do root no momento, sem a
mostrar e sem a guardar em lado nenhum.

Nao copia nem apaga dados: corre apenas ``alembic upgrade head`` contra a base real.

Uso (na pasta principal do Martelo):
    .venv\\Scripts\\python.exe scripts\\atualizar_base_real.py --ver
    .venv\\Scripts\\python.exe scripts\\atualizar_base_real.py
"""

from __future__ import annotations

import argparse
import getpass
import os
import subprocess
import sys
from pathlib import Path

import sqlalchemy as sa

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.config.settings import settings  # noqa: E402

BASE_REAL = "martelo_v3"


def _url(utilizador: str, password: str) -> str:
    return sa.engine.URL.create(
        "mysql+pymysql",
        username=utilizador,
        password=password,
        host=settings.db_host,
        port=int(settings.db_port),
        database=BASE_REAL,
        query={"charset": settings.db_charset or "utf8mb4"},
    ).render_as_string(hide_password=False)


def _correr_alembic(url: str, comando: list[str]) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["DATABASE_URL"] = url
    return subprocess.run(
        [sys.executable, "-m", "alembic", *comando],
        cwd=str(PROJECT_ROOT),
        env=env,
        capture_output=True,
        text=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Aplicar as migracoes pendentes na base real do Martelo."
    )
    parser.add_argument(
        "--ver",
        action="store_true",
        help="So mostra em que migracao esta a base real, sem alterar nada.",
    )
    parser.add_argument("--utilizador", default="root", help="Conta do MySQL (por omissao: root).")
    args = parser.parse_args()

    print(f"Base real: {BASE_REAL} em {settings.db_host}")
    password = getpass.getpass(f"Password da conta «{args.utilizador}» do MySQL: ")
    url = _url(args.utilizador, password)

    atual = _correr_alembic(url, ["current"])
    if atual.returncode != 0:
        print(atual.stderr.strip().splitlines()[-1] if atual.stderr.strip() else "erro")
        print("[ERRO] Nao consegui ligar a base real. Nada foi alterado.")
        return 1
    print(f"Versao atual: {(atual.stdout or '').strip() or '(desconhecida)'}")

    if args.ver:
        print("Nada foi alterado (--ver).")
        return 0

    resposta = input("Aplicar as migracoes pendentes na base REAL? Escreva SIM para continuar: ")
    if resposta.strip().upper() != "SIM":
        print("Cancelado. Nada foi alterado.")
        return 0

    res = _correr_alembic(url, ["upgrade", "head"])
    if res.returncode != 0:
        print(res.stdout)
        print(res.stderr, file=sys.stderr)
        print("[ERRO] A atualizacao falhou. Veja a mensagem acima.")
        return 1

    print((res.stdout or "").strip())
    depois = _correr_alembic(url, ["current"])
    print(f"Versao depois da atualizacao: {(depois.stdout or '').strip()}")
    print("Base real atualizada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
