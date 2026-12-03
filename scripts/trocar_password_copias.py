"""Troca a password da conta MySQL das copias de seguranca (martelo_backup).

Corre-se a' mao, no PC onde vive a base. Pede a password do root (nao aparece no
ecra nem fica guardada), inventa uma password nova para a conta das copias,
confirma que ela entra e escreve-a na linha BACKUP_DB_PASSWORD do .env.

    .venv\\Scripts\\python.exe scripts\\trocar_password_copias.py
"""

from __future__ import annotations

import getpass
import os
import re
import secrets
import sys
from pathlib import Path

import pymysql

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.config.settings import settings  # noqa: E402

CONTA = "martelo_backup"


def trocar_linha(texto: str, password: str) -> str:
    """O texto do .env com a linha BACKUP_DB_PASSWORD trocada; o resto fica igual."""
    novo, quantas = re.subn(
        r"(?m)^BACKUP_DB_PASSWORD=[^\r\n]*", f"BACKUP_DB_PASSWORD={password}", texto
    )
    if quantas != 1:
        raise SystemExit(f"[ERRO] esperava 1 linha BACKUP_DB_PASSWORD no .env e ha' {quantas}.")
    return novo


def entrar_como_root(ligar: dict):
    """Pede a password do root ate' entrar (ou ate' a pessoa desistir).

    O MySQL pode ter dois root, um para "este PC" e outro para a rede, com passwords
    diferentes: o Workbench entra pelo endereco de rede. Experimentam-se os dois.
    """
    hosts = dict.fromkeys([ligar["host"], os.getenv("V2_DB_HOST") or ligar["host"]])
    while True:
        root = getpass.getpass(
            "Password do root do MySQL (nao aparece ao escrever; vazio = desistir): "
        )
        if not root:
            raise SystemExit("Desistiu: nada mudou.")
        for host in hosts:
            try:
                return pymysql.connect(user="root", password=root, **{**ligar, "host": host})
            except pymysql.MySQLError as erro:
                print(f"  {host}: nao entrou (erro {erro.args[0]})")
        print("Password errada. Nada mudou; tente outra vez.")


def main() -> int:
    ficheiro = PROJECT_ROOT / ".env"
    with ficheiro.open(encoding="utf-8", newline="") as entrada:
        texto = entrada.read()
    nova = secrets.token_urlsafe(24)
    novo_texto = trocar_linha(texto, nova)  # antes de mexer na base: se falhar, nada mudou

    ligar = {"host": settings.DB_HOST, "port": int(settings.DB_PORT), "connect_timeout": 6}
    print(f"Vou trocar a password da conta {CONTA} e grava-la no .env.")
    ligacao = entrar_como_root(ligar)
    with ligacao.cursor() as cursor:
        cursor.execute(f"ALTER USER '{CONTA}'@'localhost' IDENTIFIED BY %s", (nova,))
    ligacao.close()

    with ficheiro.open("w", encoding="utf-8", newline="") as saida:
        saida.write(novo_texto)
    pymysql.connect(user=CONTA, password=nova, **ligar).close()
    print("Feito: a password antiga deixou de servir e a nova esta' no .env.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
