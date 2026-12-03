"""Copia de seguranca da base de dados do Martelo V3.

PORQUE E' QUE ISTO EXISTE
-------------------------
A base vive num PC. A partir do momento em que dez pessoas gravam orcamentos
reais la' dentro, um disco que morra leva o trabalho de todos com ele. Este
script faz a copia, confirma que ela presta, guarda-a em dois sitios e deita
fora as antigas -- sozinho, todos os dias, sem ninguem se lembrar dele.

O QUE FAZ, POR ESTA ORDEM
-------------------------
  1. mysqldump da base (estrutura + dados + PROCEDIMENTOS)
  2. comprime para .sql.gz
  3. VERIFICA a copia: tem o carimbo de fim, tem as tabelas todas, abre
  4. copia para o segundo sitio: o servidor, em \\\\SERVER_LE\\Backup\\Backup_Martelo_V3
  5. deita fora as copias com mais de 14 dias (decisao do Paulo, 03-12-2026)
  6. guarda tambem a MEMORIA DO CLAUDE (um .zip na subpasta Memoria_Claude dos
     dois sitios, com a mesma regra de rotacao)
  7. guarda as OUTRAS BASES: catalogos de fornecedores e Martelo V2
  8. guarda o CODIGO todo (subpasta Codigo): um ficheiro .bundle do git com o
     historico inteiro, e um .zip com o que ainda nao foi gravado no git
  9. guarda os FICHEIROS do Martelo (subpasta Ficheiros): listas de material das
     obras, imagens, modelos Excel, listas do iMos, notas e regras do Claude;
     e, noutro .zip, a pasta da configuracao das ferragens do iMos
 10. guarda o INSTALADOR da ultima versao (subpasta Instalador do servidor); a
     versao anterior sai quando a nova la' estiver e conferida

Como repor tudo num PC novo: docs\\40_repor_o_martelo_num_pc_novo.md (vai uma
copia para o servidor, ao lado das copias).

Se qualquer um dos passos 1-3 falhar, nao apaga nada e devolve erro. Os passos 6
a 10 nunca deitam a copia abaixo: se falharem, fica um AVISO no registo e no
ultima_copia.txt. O .env do Martelo vai (decisao do Paulo, 03-12-2026); outros
ficheiros com passwords nunca entram.

A memoria do Claude e' o que o Claude Code aprendeu a trabalhar neste projeto
(regras do Paulo, armadilhas, decisoes). Vive so' neste PC, fora do
repositorio, e NUNCA pode ir para o GitHub: o repositorio e' publico e a
memoria tem nomes de contas e a analise de seguranca.

COMO SE USA
-----------
    .venv\\Scripts\\python.exe scripts\\backup_martelo.py
    .venv\\Scripts\\python.exe scripts\\backup_martelo.py --base martelo_v3
    .venv\\Scripts\\python.exe scripts\\backup_martelo.py --copia "\\\\outro\\sitio"
    .venv\\Scripts\\python.exe scripts\\backup_martelo.py --sem-copia
    .venv\\Scripts\\python.exe scripts\\backup_martelo.py --sem-memoria
    .venv\\Scripts\\python.exe scripts\\backup_martelo.py --sem-extras
    .venv\\Scripts\\python.exe scripts\\backup_martelo.py --listar
    .venv\\Scripts\\python.exe scripts\\backup_martelo.py --testar-restauro

Para o correr todos os dias sozinho:
    powershell -ExecutionPolicy Bypass -File scripts\\instalar_backup_agendado.ps1

A PASSWORD NUNCA VAI NA LINHA DE COMANDOS. O `mysqldump` recebe-a por um
ficheiro temporario de opcoes, que e' apagado no fim -- caso contrario ficava
a` vista de qualquer pessoa que abrisse o Gestor de Tarefas.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.config.settings import settings  # noqa: E402

#: Sitios habituais do mysqldump no Windows, por ordem de preferencia.
MYSQLDUMP_CANDIDATOS = (
    Path(r"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqldump.exe"),
    Path(r"C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqldump.exe"),
    Path(r"C:\Program Files (x86)\MySQL\MySQL Server 8.0\bin\mysqldump.exe"),
    Path(r"C:\xampp\mysql\bin\mysqldump.exe"),
)

#: Segundo sitio das copias: a pasta de backups do servidor, ao lado das do
#: iMos, do Streamlit e dos PCs. E' esta que salva de um disco morto no PC
#: onde vive a base. (Ate' 04-10-2026 era dentro de Base_Dados_Orcamento.)
PASTA_SERVIDOR = Path(r"\\SERVER_LE\Backup\Backup_Martelo_V3")

#: Quantos dias de copias se guardam; as mais antigas saem sozinhas.
DIAS_A_GUARDAR = 14

#: Rede de seguranca: nunca deixar a pasta com menos do que isto.
MINIMO_A_GUARDAR = 3

#: Carimbo que o mysqldump poe na ultima linha quando correu ate' ao fim.
CARIMBO_FIM = "Dump completed"

PADRAO_NOME = re.compile(
    r"^(?P<base>.+)_(?P<data>\d{4}-\d{2}-\d{2})_(?P<hora>\d{4})\.sql\.gz$"
)

#: Subpasta (nos dois sitios) onde ficam os .zip da memoria do Claude.
SUBPASTA_MEMORIA = "Memoria_Claude"

PADRAO_MEMORIA = re.compile(
    r"^memoria_claude_(?P<data>\d{4}-\d{2}-\d{2})_(?P<hora>\d{4})\.zip$"
)


# ---------------------------------------------------------------------------
# Sitios
# ---------------------------------------------------------------------------

def pasta_local_por_omissao() -> Path:
    """Pasta local das copias (a rapida e sempre disponivel)."""
    raiz = (os.getenv("LOCALAPPDATA") or "").strip()
    base = Path(raiz) if raiz else Path.home()
    return base / "Martelo Orcamentos V3" / "backups"


def raiz_principal(raiz: Path) -> Path:
    """A pasta principal do projeto, mesmo quando o script corre num worktree.

    Os worktrees do Claude vivem em ``<projeto>\\.claude\\worktrees\\<nome>``, mas
    a memoria e' uma so', a da pasta principal.
    """
    if raiz.parent.name == "worktrees" and raiz.parent.parent.name == ".claude":
        return raiz.parents[2]
    return raiz


def pasta_memoria_por_omissao(raiz: Path = PROJECT_ROOT) -> Path:
    """Onde o Claude Code guarda a memoria deste projeto.

    O nome da pasta e' o caminho do projeto com tudo o que nao e' letra ou
    algarismo trocado por '-': ``C:\\Users\\Utilizador\\Documents\\Martelo_Orcamentos_V3``
    da' ``C--Users-Utilizador-Documents-Martelo-Orcamentos-V3``.
    """
    nome = re.sub(r"[^A-Za-z0-9]", "-", str(raiz_principal(raiz)))
    return Path.home() / ".claude" / "projects" / nome / "memory"


def encontrar_mysqldump() -> Path:
    """Devolve o mysqldump.exe, ou explica onde e' que ele devia estar."""
    do_path = shutil.which("mysqldump")
    if do_path:
        return Path(do_path)

    for candidato in MYSQLDUMP_CANDIDATOS:
        if candidato.exists():
            return candidato

    raise SystemExit(
        "[ERRO] nao encontrei o mysqldump.exe.\n"
        "       Costuma estar em C:\\Program Files\\MySQL\\MySQL Server 8.0\\bin\\.\n"
        "       Indique-o com --mysqldump C:\\caminho\\para\\mysqldump.exe"
    )


# ---------------------------------------------------------------------------
# A copia
# ---------------------------------------------------------------------------

def credenciais_da_copia() -> tuple[str, str, bool]:
    """A conta com que a copia se liga: ``(utilizador, password, e_a_propria)``.

    Prefere a conta so' das copias (``BACKUP_DB_USER`` / ``BACKUP_DB_PASSWORD``
    no ``.env``), que le tudo e nao escreve nada -- ver
    ``deploy/mysql_conta_copias.sql``. So' se ela nao estiver configurada e' que
    usa a conta de manutencao, e nesse caso avisa: e' a conta de manutencao que
    nao consegue ler os procedimentos, e uma copia sem eles nao serve.
    """
    utilizador = (os.getenv("BACKUP_DB_USER") or "").strip()
    password = os.getenv("BACKUP_DB_PASSWORD") or ""
    if utilizador:
        return utilizador, password, True

    return settings.DB_USER, settings.DB_PASSWORD, False


def credenciais_de_manutencao() -> tuple[str, str]:
    """A conta do ``.env``, para o que precisa de ESCRITA (restaurar um teste).

    A conta das copias nao serve aqui: nao escreve nada, de proposito.
    """
    return settings.DB_USER, settings.DB_PASSWORD


def _ficheiro_de_opcoes(
    pasta: Path,
    credenciais: tuple[str, str] | None = None,
    servidor: tuple[str, int] | None = None,
) -> Path:
    """Ficheiro temporario com a password, para ela nao ir na linha de comandos."""
    utilizador, password = credenciais or credenciais_da_copia()[:2]
    host, porta = servidor or (settings.DB_HOST, settings.DB_PORT)
    caminho = pasta / "my.cnf"
    caminho.write_text(
        "[client]\n"
        f"user={utilizador}\n"
        f"password={password}\n"
        f"host={host}\n"
        f"port={porta}\n",
        encoding="utf-8",
    )
    return caminho


#: O que dizer quando a conta nao consegue ler os procedimentos.
AVISO_SHOW_ROUTINE = """
[ERRO] a conta '{conta}' nao consegue ler os procedimentos da base.

       Isto NAO e' um pormenor: e' em `martelo_aplicar_grants` que vive o que
       da' acesso as tabelas a`s contas dos colegas. Uma copia sem ele restaura
       uma base onde ninguem consegue trabalhar -- e so' se descobre no dia em
       que for precisa.

       Porque acontece: os procedimentos foram criados pelo root, e no MySQL 8
       ver o corpo de um procedimento alheio exige o privilegio SHOW_ROUTINE.

       Como resolver (uma vez, com a conta root):

           GRANT SHOW_ROUTINE ON *.* TO '{conta}'@'localhost';
           FLUSH PRIVILEGES;

       Melhor ainda: dar as copias uma conta so' delas, que le tudo e nao
       escreve nada -- ver deploy\\mysql_conta_copias.sql.
"""


def fazer_dump(
    base: str,
    destino: Path,
    mysqldump: Path,
    *,
    procedimentos: bool = True,
    credenciais: tuple[str, str] | None = None,
    servidor: tuple[str, int] | None = None,
) -> None:
    """Corre o mysqldump da base para ``destino`` (.sql.gz)."""
    destino.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="martelo_bk_") as temporaria:
        opcoes = _ficheiro_de_opcoes(Path(temporaria), credenciais, servidor)
        comando = [
            str(mysqldump),
            f"--defaults-file={opcoes}",
            # Copia coerente sem trancar a base: quem estiver a trabalhar nao da'
            # por nada.
            "--single-transaction",
            "--triggers",
            "--events",
            # Sem isto o mysqldump 8.0 exige o privilegio PROCESS, que a conta de
            # manutencao nao tem: falhava com "Access denied ... PROCESS".
            "--no-tablespaces",
            "--default-character-set=utf8mb4",
            "--hex-blob",
        ]
        if procedimentos:
            # Os PROCEDIMENTOS sao a parte que toda a gente se esquece de copiar
            # -- e' la' que vive o martelo_aplicar_grants, sem o qual as contas
            # dos colegas ficam sem acesso as tabelas.
            comando.append("--routines")
        comando.append(base)

        # Escreve direto para o .gz: a base nunca chega a existir em claro no disco.
        with gzip.open(destino, "wb") as saida:
            processo = subprocess.Popen(
                comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
            assert processo.stdout is not None
            for bloco in iter(lambda: processo.stdout.read(1 << 16), b""):
                saida.write(bloco)
            _, erro = processo.communicate()

    if processo.returncode != 0:
        if destino.exists():
            destino.unlink()
        texto = (erro or b"").decode("utf-8", errors="replace").strip()
        if "SHOW CREATE PROCEDURE" in texto or "SHOW_ROUTINE" in texto:
            raise SystemExit(
                AVISO_SHOW_ROUTINE.format(conta=credenciais_da_copia()[0])
            )
        raise SystemExit(f"[ERRO] o mysqldump falhou (codigo {processo.returncode}):\n{texto}")


def verificar(
    copia: Path, tabelas_esperadas: int, *, procedimentos_esperados: int = 0
) -> tuple[int, int]:
    """Confirma que a copia presta. Devolve (tabelas, procedimentos) encontrados.

    Uma copia que nao se le nao e' copia nenhuma. Isto abre mesmo o ficheiro,
    conta as tabelas e os procedimentos, e procura o carimbo que o mysqldump so'
    escreve quando chegou ao fim -- um dump cortado a meio (disco cheio, rede a
    cair) nao o tem.
    """
    if not copia.exists() or copia.stat().st_size == 0:
        raise SystemExit(f"[ERRO] a copia ficou vazia: {copia}")

    tabelas = 0
    rotinas = 0
    ultimas: list[str] = []
    try:
        with gzip.open(copia, "rt", encoding="utf-8", errors="replace") as ficheiro:
            for linha in ficheiro:
                if linha.startswith("CREATE TABLE"):
                    tabelas += 1
                elif "PROCEDURE" in linha and "CREATE" in linha:
                    rotinas += 1
                ultimas.append(linha)
                if len(ultimas) > 5:
                    ultimas.pop(0)
    except OSError as erro:
        raise SystemExit(f"[ERRO] a copia nao abre ({erro}): {copia}")

    fim = "".join(ultimas)
    if CARIMBO_FIM not in fim:
        raise SystemExit(
            f"[ERRO] a copia esta' cortada a meio (sem '{CARIMBO_FIM}'): {copia}\n"
            "       Espaco em disco? A base caiu a meio da copia?"
        )

    if tabelas_esperadas and tabelas < tabelas_esperadas:
        raise SystemExit(
            f"[ERRO] a copia so' tem {tabelas} tabelas, e a base tem "
            f"{tabelas_esperadas}: {copia}"
        )

    if procedimentos_esperados and rotinas < procedimentos_esperados:
        raise SystemExit(
            f"[ERRO] a copia so' tem {rotinas} procedimentos, e a base tem "
            f"{procedimentos_esperados}.\n"
            "       Sem eles, a base restaurada fica sem o martelo_aplicar_grants\n"
            f"       e ninguem consegue trabalhar nela: {copia}"
        )

    return tabelas, rotinas


def contar_na_base(
    base: str,
    credenciais: tuple[str, str] | None = None,
    servidor: tuple[str, int] | None = None,
) -> tuple[int, int]:
    """Quantas tabelas e procedimentos a base tem agora (para conferir a copia)."""
    utilizador, password = credenciais or credenciais_da_copia()[:2]
    host, porta = servidor or (settings.DB_HOST, settings.DB_PORT)
    try:
        import pymysql

        ligacao = pymysql.connect(
            host=host,
            port=int(porta),
            user=utilizador,
            password=password,
            connect_timeout=6,
        )
        with ligacao.cursor() as cursor:
            cursor.execute(
                "SELECT COUNT(*) FROM information_schema.tables "
                "WHERE table_schema = %s AND table_type = 'BASE TABLE'",
                (base,),
            )
            tabelas = int(cursor.fetchone()[0])
            cursor.execute(
                "SELECT COUNT(*) FROM information_schema.routines "
                "WHERE routine_schema = %s AND routine_type = 'PROCEDURE'",
                (base,),
            )
            rotinas = int(cursor.fetchone()[0])
        ligacao.close()
        return tabelas, rotinas
    except Exception:  # noqa: BLE001 -- sem isto a copia faz-se na mesma
        return 0, 0


# ---------------------------------------------------------------------------
# Segunda copia e limpeza
# ---------------------------------------------------------------------------

def _impressao(caminho: Path) -> str:
    """SHA-256 do ficheiro: se for igual nos dois lados, a copia e' igual."""
    soma = hashlib.sha256()
    with caminho.open("rb") as ficheiro:
        for bloco in iter(lambda: ficheiro.read(1 << 20), b""):
            soma.update(bloco)
    return soma.hexdigest()


def copiar_para(copia: Path, pasta: Path) -> bool:
    """Leva a copia para o segundo sitio e confere-a la'. Devolve se conseguiu."""
    try:
        pasta.mkdir(parents=True, exist_ok=True)
        destino = pasta / copia.name
        shutil.copy2(copia, destino)
        if _impressao(destino) != _impressao(copia):
            print(f"      AVISO: a copia chegou diferente a {pasta}")
            return False
        return True
    except OSError as erro:
        print(f"      AVISO: nao consegui copiar para {pasta}: {erro}")
        return False


def _data_do_nome(caminho: Path, base: str | None = None) -> datetime | None:
    """Data de uma copia, ou ``None`` se o ficheiro nao for uma copia desta base.

    Com ``base``, o nome tem de ser EXATAMENTE o desta base. Nao chega comecar
    por ela: `martelo_v3_dev_2026-08-14_0300.sql.gz` comeca por `martelo_v3_`,
    e sem esta verificacao copiar a producao deitava fora as copias do
    desenvolvimento.
    """
    encontrado = PADRAO_NOME.match(caminho.name)
    if not encontrado:
        return None
    if base is not None and encontrado.group("base") != base:
        return None
    try:
        return datetime.strptime(
            f"{encontrado.group('data')} {encontrado.group('hora')}", "%Y-%m-%d %H%M"
        )
    except ValueError:
        return None


def copias_da_base(pasta: Path, base: str) -> list[tuple[datetime, Path]]:
    """As copias desta base que estao nesta pasta, das mais recentes para tras."""
    encontradas = []
    for caminho in pasta.glob(f"{base}_*.sql.gz"):
        data = _data_do_nome(caminho, base)
        if data is not None:
            encontradas.append((data, caminho))
    encontradas.sort(key=lambda par: par[0], reverse=True)
    return encontradas


def escolher_a_guardar(copias: list[tuple[datetime, Path]], agora: datetime) -> set[Path]:
    """Decide quais ficam: as dos ultimos 14 dias."""
    limite = agora - timedelta(days=DIAS_A_GUARDAR)
    return {caminho for data, caminho in copias if data >= limite}


def limpar_antigas(pasta: Path, base: str, agora: datetime) -> list[Path]:
    """Deita fora as copias que ja' nao sao precisas. Devolve as que tirou.

    Duas redes de seguranca: so' mexe em ficheiros com o nome exato que este
    script gera (nunca em mais nada que esteja na pasta), e nunca deixa a pasta
    com menos de tres copias, aconteca o que acontecer.
    """
    return _retirar_as_que_sobram(copias_da_base(pasta, base), agora)


def _retirar_as_que_sobram(
    copias: list[tuple[datetime, Path]], agora: datetime
) -> list[Path]:
    """A regra de rotacao, comum as copias da base e da memoria."""
    if len(copias) <= MINIMO_A_GUARDAR:
        return []

    guardar = escolher_a_guardar(copias, agora)

    # Mesmo que a regra diga para tirar quase tudo, as mais recentes ficam.
    guardar.update(caminho for _, caminho in copias[:MINIMO_A_GUARDAR])

    retiradas = []
    for _, caminho in copias:
        if caminho not in guardar:
            caminho.unlink()
            retiradas.append(caminho)
    return retiradas


# ---------------------------------------------------------------------------
# Memoria do Claude
# ---------------------------------------------------------------------------

def copias_da_memoria(pasta: Path) -> list[tuple[datetime, Path]]:
    """Os .zip da memoria nesta pasta, dos mais recentes para tras.

    So' conta ficheiros com o nome exato que este script gera: uma copia feita a
    mao (por exemplo a pasta ``memoria_2026-10-04``) nunca entra na rotacao.
    """
    encontradas = []
    for caminho in pasta.glob("memoria_claude_*.zip"):
        encontrado = PADRAO_MEMORIA.match(caminho.name)
        if not encontrado:
            continue
        try:
            data = datetime.strptime(
                f"{encontrado.group('data')} {encontrado.group('hora')}", "%Y-%m-%d %H%M"
            )
        except ValueError:
            continue
        encontradas.append((data, caminho))
    encontradas.sort(key=lambda par: par[0], reverse=True)
    return encontradas


def limpar_memorias_antigas(pasta: Path, agora: datetime) -> list[Path]:
    """Mesma regra e mesmas redes de seguranca que as copias da base."""
    return _retirar_as_que_sobram(copias_da_memoria(pasta), agora)


def comprimir_memoria(origem: Path, pasta: Path, agora: datetime) -> tuple[Path, int]:
    """Comprime a memoria para um .zip em ``pasta`` e confere-o.

    Devolve ``(zip, numero_de_ficheiros)``. Tal como na base, um zip que nao se
    confere nao conta como copia: se faltar um ficheiro ou algum vier estragado,
    o zip sai e o erro sobe.
    """
    ficheiros = sorted(p for p in origem.rglob("*") if p.is_file())
    if not ficheiros:
        raise OSError(f"a pasta da memoria esta' vazia: {origem}")

    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"memoria_claude_{agora:%Y-%m-%d_%H%M}.zip"
    esperados = {p.relative_to(origem).as_posix() for p in ficheiros}
    try:
        with zipfile.ZipFile(destino, "w", compression=zipfile.ZIP_DEFLATED) as saida:
            for caminho in ficheiros:
                saida.write(caminho, caminho.relative_to(origem).as_posix())
        with zipfile.ZipFile(destino) as entrada:
            estragado = entrada.testzip()
            dentro = set(entrada.namelist())
        if estragado is not None:
            raise OSError(f"o zip da memoria tem um ficheiro estragado: {estragado}")
        if dentro != esperados:
            raise OSError(
                f"o zip da memoria tem {len(dentro)} ficheiros e a pasta tem {len(esperados)}"
            )
    except (OSError, zipfile.BadZipFile):
        destino.unlink(missing_ok=True)
        raise
    return destino, len(ficheiros)


def guardar_memoria(
    origem: Path | None,
    pastas: list[Path],
    agora: datetime,
    log,
    *,
    limpar: bool = True,
) -> bool:
    """Passo 5: a memoria do Claude vai para a subpasta Memoria_Claude dos sitios.

    ``pastas[0]`` e' a pasta local (onde o zip nasce e se confere); as outras
    recebem uma copia dele. Devolve se correu tudo bem. NUNCA levanta erro: a
    copia da base e' o que importa, e uma falha aqui fica so' como AVISO.
    """
    log("[5/10] memoria do Claude")
    if origem is None:
        log("      saltado (--sem-memoria)")
        return True
    if not origem.is_dir():
        log(f"      AVISO: nao encontrei a memoria em {origem}")
        return False

    try:
        zip_local, quantos = comprimir_memoria(origem, pastas[0] / SUBPASTA_MEMORIA, agora)
    except (OSError, zipfile.BadZipFile) as erro:
        log(f"      AVISO: a copia da memoria falhou: {erro}")
        return False
    kb = zip_local.stat().st_size / 1024
    log(f"      OK -> {zip_local}  ({quantos} ficheiros, {kb:.0f} KB, conferido)")

    tudo_bem = True
    for pasta in pastas[1:]:
        alvo = pasta / SUBPASTA_MEMORIA
        if copiar_para(zip_local, alvo):
            log(f"      OK -> {alvo / zip_local.name}")
        else:
            log(f"      AVISO: nao consegui copiar a memoria para {alvo}")
            tudo_bem = False

    if limpar:
        for pasta in pastas:
            alvo = pasta / SUBPASTA_MEMORIA
            try:
                retiradas = limpar_memorias_antigas(alvo, agora)
            except OSError as erro:
                log(f"      AVISO: nao consegui arrumar {alvo}: {erro}")
                continue
            if retiradas:
                log(f"      {alvo}: tirei {len(retiradas)}")
                for caminho in retiradas:
                    log(f"        - {caminho.name}")

    return tudo_bem


# ---------------------------------------------------------------------------
# O resto do Martelo: outras bases, codigo, ficheiros e instalador
# ---------------------------------------------------------------------------
#
# Serve para o dia em que o disco deste PC avarie: com o que aqui se guarda
# volta-se a ter o Martelo a funcionar e o codigo para continuar a desenvolver.

SUBPASTA_CODIGO = "Codigo"
SUBPASTA_FICHEIROS = "Ficheiros"
SUBPASTA_INSTALADOR = "Instalador"

#: O guia de reposicao vai para o servidor: e' la' que se vai a' procura dele.
GUIA_REPOR = Path("docs") / "40_repor_o_martelo_num_pc_novo.md"

PADRAO_INSTALADOR = re.compile(r"^Setup_Martelo_V3_(\d+)\.(\d+)\.(\d+)\.exe$")

#: Ficheiros com passwords: nunca entram nas copias...
NOMES_PROIBIDOS = re.compile(
    r"^\.env($|\.)|^\.?credentials|password|^settings\.local\.json$", re.IGNORECASE
)

#: ...menos estes (nome dentro do zip), sem os quais o Martelo nao arranca num PC
#: novo. Decisao do Paulo a 03-12-2026.
AUTORIZADOS = {"Projeto/.env", "Projeto/deploy/.env.producao"}

#: Pastas que se saltam: o que se volta a gerar, o que e' lixo e o que e' pessoal.
PASTAS_FORA = {
    "__pycache__", ".git", ".venv", "node_modules", "build", "dist", "worktrees",
    "_A_ELIMINAR", "_ARQUIVO", "_OBSOLETO", "09_PESSOAL_DIVERSOS",
}


def copias_datadas(pasta: Path, nome: str, extensao: str) -> list[tuple[datetime, Path]]:
    """Os ``<nome>_AAAA-MM-DD_HHMM.<extensao>`` desta pasta, do mais recente para tras.

    So' conta o nome EXATO que este script gera; o resto da pasta nao e' com ele.
    """
    padrao = re.compile(
        rf"^{re.escape(nome)}_(\d{{4}}-\d{{2}}-\d{{2}}_\d{{4}})\.{re.escape(extensao)}$"
    )
    encontradas = []
    for caminho in pasta.glob(f"{nome}_*.{extensao}"):
        encontrado = padrao.match(caminho.name)
        if not encontrado:
            continue
        try:
            data = datetime.strptime(encontrado.group(1), "%Y-%m-%d_%H%M")
        except ValueError:
            continue
        encontradas.append((data, caminho))
    encontradas.sort(key=lambda par: par[0], reverse=True)
    return encontradas


def _levar_e_arrumar(
    copia: Path, pasta_servidor: Path | None, listar_copias, agora: datetime, log,
    *, limpar: bool,
) -> bool:
    """Leva ``copia`` ao servidor (conferida) e tira as antigas dos dois sitios.

    ``listar_copias(pasta)`` diz quais sao as copias deste tipo. Se a copia nao
    chegou ao servidor, la' nao se tira nada.
    """
    log(f"      OK -> {copia}  ({copia.stat().st_size / 1024 / 1024:.1f} MB)")
    chegou = True
    if pasta_servidor is not None:
        chegou = copiar_para(copia, pasta_servidor)
        if chegou:
            log(f"      OK -> {pasta_servidor / copia.name}  (conferida)")
        else:
            log(f"      AVISO: nao consegui copiar para {pasta_servidor}")
    if limpar:
        sitios = [copia.parent] + ([pasta_servidor] if pasta_servidor and chegou else [])
        for sitio in sitios:
            retiradas = _retirar_as_que_sobram(listar_copias(sitio), agora)
            if retiradas:
                log(f"      {sitio}: tirei {len(retiradas)} com mais de {DIAS_A_GUARDAR} dias")
    return chegou


# --- outras bases ------------------------------------------------------------

def outras_bases() -> list[tuple[str, tuple[str, str], tuple[str, int]]]:
    """As outras bases a copiar: ``(base, (conta, password), (host, porta))``.

    A conta das copias so' ve a base dos orcamentos. Nestas duas usa-se a conta
    com que o Martelo ja' as le, e so' para LER (mysqldump). Nenhuma delas tem
    procedimentos.
    """
    bases = [(
        settings.DB_CATALOGOS_NAME,
        credenciais_de_manutencao(),
        (settings.DB_HOST, int(settings.DB_PORT)),
    )]
    v2 = (os.getenv("V2_DB_NAME") or "").strip()
    if v2:
        bases.append((
            v2,
            (os.getenv("V2_DB_USER") or "", os.getenv("V2_DB_PASSWORD") or ""),
            (os.getenv("V2_DB_HOST") or "127.0.0.1", int(os.getenv("V2_DB_PORT") or 3306)),
        ))
    return bases


def guardar_outras_bases(pasta, servidor, mysqldump, agora, log, *, limpar) -> bool:
    tudo_bem = True
    for base, credenciais, ligacao in outras_bases():
        destino = pasta / f"{base}_{agora:%Y-%m-%d_%H%M}.sql.gz"
        try:
            tabelas, _ = contar_na_base(base, credenciais, ligacao)
            fazer_dump(
                base, destino, mysqldump, procedimentos=False,
                credenciais=credenciais, servidor=ligacao,
            )
            encontradas, _ = verificar(destino, tabelas)
        except SystemExit as erro:
            log(f"      AVISO: a copia de {base} falhou: {erro}")
            tudo_bem = False
            continue
        log(f"      {base}: {encontradas} tabelas, com o carimbo de fim")
        tudo_bem &= _levar_e_arrumar(
            destino, servidor, lambda sitio, b=base: copias_da_base(sitio, b),
            agora, log, limpar=limpar,
        )
    return tudo_bem


# --- codigo ------------------------------------------------------------------

def encontrar_git() -> str:
    for candidato in (shutil.which("git"), r"C:\Program Files\Git\cmd\git.exe"):
        if candidato and Path(candidato).exists():
            return candidato
    raise OSError("nao encontrei o git.exe")


def _git(raiz: Path, *argumentos: str) -> str:
    processo = subprocess.run(
        [encontrar_git(), "-C", str(raiz), *argumentos],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if processo.returncode != 0:
        raise OSError(f"git {argumentos[0]}: {processo.stderr.strip()[:300]}")
    return processo.stdout


def por_gravar_no_git(raiz: Path) -> list[tuple[Path, str]]:
    """Ficheiros alterados ou novos, ainda sem commit, em todas as copias de trabalho."""
    encontrados = []
    for linha in _git(raiz, "worktree", "list", "--porcelain").splitlines():
        if not linha.startswith("worktree "):
            continue
        arvore = Path(linha[len("worktree "):])
        if not arvore.is_dir():
            continue
        nomes = _git(arvore, "ls-files", "-z", "--modified", "--others", "--exclude-standard")
        for nome in sorted(set(filter(None, nomes.split("\0")))):
            caminho = arvore / nome
            if caminho.is_file():
                encontrados.append((caminho, f"{arvore.name}/{nome}"))
    return encontrados


def guardar_codigo(pasta, servidor, agora, log, *, limpar, raiz: Path | None = None) -> bool:
    raiz = raiz or raiz_principal(PROJECT_ROOT)
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"martelo_codigo_{agora:%Y-%m-%d_%H%M}.bundle"
    _git(raiz, "bundle", "create", str(destino), "--all")
    _git(raiz, "bundle", "verify", str(destino))
    tudo_bem = _levar_e_arrumar(
        destino, servidor, lambda s: copias_datadas(s, "martelo_codigo", "bundle"),
        agora, log, limpar=limpar,
    )

    soltos = por_gravar_no_git(raiz)
    if soltos:
        destino = pasta / f"martelo_por_gravar_{agora:%Y-%m-%d_%H%M}.zip"
        quantos, falhados = comprimir(soltos, destino)
        log(f"      {quantos} ficheiros ainda sem commit")
        tudo_bem &= not falhados
        tudo_bem &= _levar_e_arrumar(
            destino, servidor, lambda s: copias_datadas(s, "martelo_por_gravar", "zip"),
            agora, log, limpar=limpar,
        )
    return tudo_bem


# --- ficheiros ---------------------------------------------------------------

def comprimir(ficheiros: list[tuple[Path, str]], destino: Path) -> tuple[int, list[str]]:
    """Mete ``(caminho, nome no zip)`` num .zip conferido. Devolve (quantos, falhados).

    Um ficheiro aberto por alguem no servidor nao estraga a copia dos outros:
    fica na lista dos falhados.
    """
    destino.parent.mkdir(parents=True, exist_ok=True)
    falhados: list[str] = []
    dentro: set[str] = set()
    try:
        with zipfile.ZipFile(
            destino, "w", compression=zipfile.ZIP_DEFLATED, strict_timestamps=False
        ) as saida:
            for caminho, nome in ficheiros:
                if nome in dentro:
                    continue
                if NOMES_PROIBIDOS.search(caminho.name) and nome not in AUTORIZADOS:
                    continue
                try:
                    conteudo = caminho.read_bytes()
                except OSError as erro:
                    falhados.append(f"{caminho}: {erro.strerror or erro}")
                    continue
                saida.writestr(nome, conteudo)
                dentro.add(nome)
        with zipfile.ZipFile(destino) as entrada:
            estragado = entrada.testzip()
            if estragado is not None or len(entrada.namelist()) != len(dentro):
                raise OSError(f"o zip nao se confere: {destino.name}")
    except (OSError, zipfile.BadZipFile):
        destino.unlink(missing_ok=True)
        raise
    return len(dentro), falhados


def ficheiros_da_pasta(
    origem: Path, prefixo: str, *, so: tuple[str, ...] = (), fora: frozenset[str] = frozenset()
) -> list[tuple[Path, str]]:
    """Os ficheiros de ``origem`` (com subpastas), prontos a meter no zip."""
    encontrados = []
    for atual, subpastas, nomes in os.walk(origem):
        subpastas[:] = [s for s in subpastas if s not in PASTAS_FORA and s not in fora]
        for nome in nomes:
            if so and not nome.lower().endswith(so):
                continue
            caminho = Path(atual) / nome
            encontrados.append((caminho, f"{prefixo}/{caminho.relative_to(origem).as_posix()}"))
    return encontrados


def _ler_do_martelo(consulta: str) -> list[tuple]:
    """Uma consulta so' de leitura a' base dos orcamentos de producao."""
    import pymysql

    utilizador, password, _ = credenciais_da_copia()
    ligacao = pymysql.connect(
        host=settings.DB_HOST, port=int(settings.DB_PORT), user=utilizador,
        password=password, database="martelo_v3", charset="utf8mb4", connect_timeout=6,
    )
    try:
        with ligacao.cursor() as cursor:
            cursor.execute(consulta)
            return list(cursor.fetchall())
    finally:
        ligacao.close()


def listas_das_obras(pastas_obras: list[str]) -> list[tuple[Path, str]]:
    """As Listas de Material Integradas e as analises que vivem na pasta de cada obra."""
    encontrados = []
    for texto in pastas_obras:
        obra = Path(texto)
        # Sem a letra/servidor: o caminho dentro do zip diz de que obra e'.
        nome_obra = "/".join(obra.parts[1:])
        for subpasta, so in (
            ("Lista_Material_Integrada", ()),
            ("Analise_Lista_Material", (".json",)),
        ):
            origem = obra / subpasta
            if not origem.is_dir():
                continue
            # Aqui o _ARQUIVO interessa: sao as versoes anteriores da lista.
            for atual, _, nomes in os.walk(origem):
                for nome in nomes:
                    if so and not nome.lower().endswith(so):
                        continue
                    caminho = Path(atual) / nome
                    encontrados.append((
                        caminho,
                        f"Listas_Obras/{nome_obra}/{subpasta}/"
                        f"{caminho.relative_to(origem).as_posix()}",
                    ))
    return encontrados


def juntar_ficheiros(log) -> tuple[list[tuple[Path, str]], bool]:
    """Tudo o que vai no .zip dos ficheiros. Devolve ``(ficheiros, encontrou tudo)``."""
    caminhos = dict(_ler_do_martelo("SELECT chave, valor FROM system_settings"))
    obras = [r[0] for r in _ler_do_martelo(
        "SELECT DISTINCT pasta_servidor FROM producao "
        "WHERE pasta_servidor IS NOT NULL AND pasta_servidor <> ''"
    )]
    raiz = raiz_principal(PROJECT_ROOT)
    claude = Path.home() / ".claude"
    dados = Path(caminhos.get("pasta_base_dados_orcamento") or "")

    origens = [
        # O indice da Pesquisa IA (500 MB) volta a gerar-se.
        (dados, "Base_Dados_Orcamento", (), frozenset({"Pesquisa_IA_Martelo"})),
        (Path(caminhos.get("pasta_listas_imos_rdl") or ""), "Listas_iMos_rdl", (), frozenset()),
        (raiz / "Excel_Listas", "Projeto/Excel_Listas", (), frozenset()),
        (raiz / "docs" / "guias", "Projeto/docs/guias", (), frozenset()),
        (Path.home() / "Documents" / "LE_CLAUDE", "LE_CLAUDE", (".md",), frozenset()),
        # "synced" vem da Anthropic; "data" tem os titulos das conversas pessoais.
        (claude / "skills", "Claude/skills", (), frozenset({"synced"})),
        (claude / "mods", "Claude/mods", (), frozenset({"data"})),
        (claude / "hooks", "Claude/hooks", (), frozenset()),
        (claude / "scheduled-tasks", "Claude/scheduled-tasks", (), frozenset()),
    ]
    ficheiros: list[tuple[Path, str]] = []
    encontrou_tudo = True
    for origem, prefixo, so, fora in origens:
        # Path("") e' a pasta atual: um caminho por preencher nunca pode la' ir parar.
        if not origem.is_absolute() or not origem.is_dir():
            log(f"      AVISO: nao encontrei {prefixo} ({origem})")
            encontrou_tudo = False
            continue
        ficheiros += ficheiros_da_pasta(origem, prefixo, so=so, fora=fora)
    for solto in (*raiz.glob("*.xls*"), claude / "CLAUDE.md"):
        if solto.is_file():
            ficheiros.append((solto, f"Projeto/{solto.name}"))
    for nome in (".env", "deploy/.env.producao"):
        if (raiz / nome).is_file():
            ficheiros.append((raiz / nome, f"Projeto/{nome}"))
    listas = listas_das_obras(obras)
    log(f"      {len(listas)} ficheiros de listas de material das obras")
    return ficheiros + listas, encontrou_tudo


def guardar_ficheiros(pasta, servidor, agora, log, *, limpar) -> bool:
    ficheiros, tudo_bem = juntar_ficheiros(log)
    destino = pasta / f"martelo_ficheiros_{agora:%Y-%m-%d_%H%M}.zip"
    quantos, falhados = comprimir(ficheiros, destino)
    log(f"      {quantos} ficheiros no zip, conferido")
    for falha in falhados[:20]:
        log(f"      AVISO: ficou de fora {falha}")
    return _levar_e_arrumar(
        destino, servidor, lambda s: copias_datadas(s, "martelo_ficheiros", "zip"),
        agora, log, limpar=limpar,
    ) and tudo_bem and not falhados


def guardar_ferragens_imos(
    pasta, servidor, agora, log, *, limpar, origem: Path | None = None
) -> bool:
    """A pasta da configuracao das ferragens do iMos, inteira, num .zip so' dela."""
    origem = origem or Path.home() / "Documents" / "CONFIGURACAO_FERRAGENS_IMOX_IX"
    ficheiros = [
        (p, p.relative_to(origem).as_posix())
        for p in sorted(origem.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    ]
    if not ficheiros:
        log(f"      AVISO: nao encontrei ficheiros em {origem}")
        return False
    destino = pasta / f"imos_ferragens_{agora:%Y-%m-%d_%H%M}.zip"
    quantos, falhados = comprimir(ficheiros, destino)
    log(f"      ferragens do iMos: {quantos} ficheiros no zip, conferido")
    for falha in falhados[:20]:
        log(f"      AVISO: ficou de fora {falha}")
    return _levar_e_arrumar(
        destino, servidor, lambda s: copias_datadas(s, "imos_ferragens", "zip"),
        agora, log, limpar=limpar,
    ) and not falhados


# --- instalador --------------------------------------------------------------

def instaladores(pasta: Path) -> list[tuple[tuple[int, ...], Path]]:
    """Os instaladores do V3 desta pasta, da versao mais nova para a mais velha."""
    encontrados = []
    for caminho in pasta.glob("Setup_Martelo_V3_*.exe"):
        encontrado = PADRAO_INSTALADOR.match(caminho.name)
        if encontrado:
            encontrados.append((tuple(int(n) for n in encontrado.groups()), caminho))
    return sorted(encontrados, reverse=True)


def guardar_instalador(origem: Path, destino: Path | None, log, *, limpar: bool) -> bool:
    """Leva o instalador da ultima versao e tira de ``destino`` os anteriores.

    Regra do Paulo (03-12-2026): no backup fica so' o da ultima versao. O antigo
    so' sai depois de o novo la' estar e conferido. A pasta de origem e a pasta
    dos instaladores dos colegas nunca sao tocadas.
    """
    if destino is None:
        log("      saltado (sem segunda copia)")
        return True
    disponiveis = instaladores(origem)
    if not disponiveis:
        log(f"      AVISO: nao ha' instaladores em {origem}")
        return False
    versao, novo = disponiveis[0]
    alvo = destino / novo.name
    if alvo.exists() and _impressao(alvo) == _impressao(novo):
        log(f"      {novo.name} ja' la' estava, igual")
    elif copiar_para(novo, destino):
        log(f"      OK -> {alvo}  (conferido)")
    else:
        log(f"      AVISO: nao consegui copiar {novo.name}")
        return False
    if limpar:
        for outra, caminho in instaladores(destino):
            if outra < versao:
                caminho.unlink()
                log(f"      tirei a versao anterior: {caminho.name}")
    return True


def guardar_extras(
    pasta: Path, copia: Path | None, mysqldump: Path, agora: datetime, log, *, limpar: bool
) -> list[str]:
    """Passos 6 a 10. Devolve o que falhou; NUNCA levanta erro.

    Cada passo e' independente: um que falhe nao impede os outros.
    """
    def em(subpasta: str) -> Path | None:
        return copia / subpasta if copia else None

    raiz = raiz_principal(PROJECT_ROOT)
    passos = (
        ("[6/10] outras bases (catalogos e Martelo V2)", "outras bases",
         lambda: guardar_outras_bases(pasta, copia, mysqldump, agora, log, limpar=limpar)),
        ("[7/10] codigo do Martelo", "codigo",
         lambda: guardar_codigo(
             pasta / SUBPASTA_CODIGO, em(SUBPASTA_CODIGO), agora, log, limpar=limpar)),
        ("[8/10] ficheiros do Martelo", "ficheiros",
         lambda: guardar_ficheiros(
             pasta / SUBPASTA_FICHEIROS, em(SUBPASTA_FICHEIROS), agora, log, limpar=limpar)),
        ("[9/10] ferragens do iMos", "ferragens do iMos",
         lambda: guardar_ferragens_imos(
             pasta / SUBPASTA_FICHEIROS, em(SUBPASTA_FICHEIROS), agora, log, limpar=limpar)),
        ("[10/10] instalador da ultima versao", "instalador",
         lambda: guardar_instalador(
             raiz / "installer" / "Output", em(SUBPASTA_INSTALADOR), log, limpar=limpar)),
    )
    falhas = []
    for titulo, nome, passo in passos:
        log(titulo)
        try:
            correu_bem = passo()
        except Exception as erro:  # noqa: BLE001 -- a copia da base ja' esta' feita
            log(f"      AVISO: {nome} falhou: {erro}")
            correu_bem = False
        if not correu_bem:
            falhas.append(nome)

    guia = PROJECT_ROOT / GUIA_REPOR
    if copia and guia.is_file():
        copiar_para(guia, copia)
    return falhas


# ---------------------------------------------------------------------------
# Comandos
# ---------------------------------------------------------------------------

def listar(pasta: Path, base: str) -> None:
    copias = copias_da_base(pasta, base)
    if not copias:
        print(f"Nao ha' copias de {base} em {pasta}")
        return

    print(f"Copias de {base} em {pasta}\n")
    total = 0
    for data, caminho in copias:
        tamanho = caminho.stat().st_size
        total += tamanho
        print(f"  {data:%Y-%m-%d %H:%M}   {tamanho/1024/1024:6.2f} MB   {caminho.name}")
    print(f"\n  {len(copias)} copias, {total/1024/1024:.1f} MB no total")
    print(f"  Mais recente: ha' {datetime.now() - copias[0][0]}")


def testar_restauro(copia: Path, mysqldump: Path) -> None:
    """Restaura a copia para uma base descartavel e conta o que la' ficou.

    E' o unico teste que conta: uma copia que nunca se experimentou restaurar
    e' uma copia que ainda nao se sabe se serve. Cria uma base
    ``martelo_restauro_teste``, enche-a, conta as tabelas e deixa-a la' para o
    Paulo confirmar e apagar quando quiser.
    """
    import pymysql

    nome = "martelo_restauro_teste"
    mysql = mysqldump.parent / "mysql.exe"
    if not mysql.exists():
        raise SystemExit(f"[ERRO] nao encontrei o mysql.exe ao lado de {mysqldump}")

    print(f"[1/3] criar a base de teste {nome}")
    # Restaurar cria uma base e escreve nela: a conta das copias nao serve
    # (nao escreve nada, de proposito). Aqui vai a de manutencao.
    manutencao = credenciais_de_manutencao()
    ligacao = pymysql.connect(
        host=settings.DB_HOST, port=int(settings.DB_PORT),
        user=manutencao[0], password=manutencao[1], connect_timeout=6,
    )
    with ligacao.cursor() as cursor:
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{nome}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
    ligacao.commit()

    print(f"[2/3] restaurar {copia.name}")
    with tempfile.TemporaryDirectory(prefix="martelo_rst_") as temporaria:
        opcoes = _ficheiro_de_opcoes(Path(temporaria), manutencao)
        with gzip.open(copia, "rb") as entrada:
            processo = subprocess.Popen(
                [str(mysql), f"--defaults-file={opcoes}", nome],
                stdin=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            assert processo.stdin is not None
            shutil.copyfileobj(entrada, processo.stdin)
            processo.stdin.close()
            _, erro = processo.communicate()

    if processo.returncode != 0:
        texto = (erro or b"").decode("utf-8", errors="replace").strip()
        raise SystemExit(f"[ERRO] o restauro falhou:\n{texto}")

    print("[3/3] conferir")
    with ligacao.cursor() as cursor:
        cursor.execute(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema = %s AND table_type = 'BASE TABLE'", (nome,)
        )
        tabelas = int(cursor.fetchone()[0])
        cursor.execute(
            "SELECT COUNT(*) FROM information_schema.routines WHERE routine_schema = %s",
            (nome,),
        )
        procedimentos = int(cursor.fetchone()[0])
        try:
            cursor.execute(f"SELECT version_num FROM `{nome}`.alembic_version")
            migracao = cursor.fetchone()[0]
        except Exception:  # noqa: BLE001
            migracao = "?"
    ligacao.close()

    print(f"\n      OK: {tabelas} tabelas, {procedimentos} procedimentos, migracao {migracao}")
    print(f"      A base de teste `{nome}` ficou na base de dados.")
    print("      Confirme-a no Workbench e apague-a quando quiser.")


class Registo:
    """Escreve no ecra e no ficheiro ao mesmo tempo.

    A copia corre de madrugada, sozinha. Sem isto ninguem sabe se correu, e
    descobre-se no pior dia possivel que ha' seis meses que falha.
    """

    def __init__(self, caminho: Path) -> None:
        self.caminho = caminho
        self.linhas: list[str] = []

    def __call__(self, texto: str = "") -> None:
        print(texto)
        self.linhas.append(texto)

    def fechar(self, resultado: str) -> None:
        carimbo = f"{datetime.now():%Y-%m-%d %H:%M:%S}"
        try:
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
            with self.caminho.open("a", encoding="utf-8") as ficheiro:
                ficheiro.write(f"\n===== {carimbo} — {resultado} =====\n")
                ficheiro.write("\n".join(self.linhas) + "\n")
        except OSError:
            pass


def escrever_estado(pasta: Path, texto: str) -> None:
    """Uma linha, num ficheiro, a dizer como correu a ultima copia.

    E' o sitio para onde olhar (ou apontar um alerta) sem ter de ler o registo
    todo: `ultima_copia.txt`, na pasta das copias.
    """
    try:
        (pasta / "ultima_copia.txt").write_text(
            f"{datetime.now():%Y-%m-%d %H:%M:%S}  {texto}\n", encoding="utf-8"
        )
    except OSError:
        pass


def ler_argumentos(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Copia de seguranca do Martelo V3")
    ap.add_argument("--base", default=settings.DB_NAME, help="base a copiar")
    ap.add_argument("--pasta", type=Path, default=None, help="pasta local das copias")
    ap.add_argument("--copia", type=Path, default=PASTA_SERVIDOR,
                    help="segunda pasta (servidor) -- e' esta que salva de um disco "
                         f"morto. Por omissao: {PASTA_SERVIDOR}")
    ap.add_argument("--sem-copia", action="store_true",
                    help="nao levar a copia ao servidor (fica so' no PC)")
    ap.add_argument("--mysqldump", type=Path, default=None)
    ap.add_argument("--listar", action="store_true", help="mostrar as copias e sair")
    ap.add_argument("--testar-restauro", action="store_true",
                    help="restaurar a copia mais recente para uma base descartavel")
    ap.add_argument("--sem-limpeza", action="store_true",
                    help="nao deitar fora nenhuma copia antiga")
    ap.add_argument("--sem-procedimentos", action="store_true",
                    help="copia SEM os procedimentos (so' para emergencia -- a base "
                         "restaurada fica sem o martelo_aplicar_grants)")
    ap.add_argument("--memoria", type=Path, default=None,
                    help="pasta da memoria do Claude (por omissao, a deste projeto "
                         "em ~/.claude/projects)")
    ap.add_argument("--sem-memoria", action="store_true",
                    help="nao guardar a memoria do Claude")
    ap.add_argument("--sem-extras", action="store_true",
                    help="so' a base e a memoria: sem as outras bases, o codigo, os "
                         "ficheiros e o instalador")
    args = ap.parse_args(argv)
    if args.sem_copia:
        args.copia = None
    if args.sem_memoria:
        args.memoria = None
    elif args.memoria is None:
        args.memoria = pasta_memoria_por_omissao()
    return args


def main() -> int:
    args = ler_argumentos()

    pasta = args.pasta or pasta_local_por_omissao()
    pasta.mkdir(parents=True, exist_ok=True)

    if args.listar:
        listar(pasta, args.base)
        return 0

    mysqldump = args.mysqldump or encontrar_mysqldump()

    if args.testar_restauro:
        copias = copias_da_base(pasta, args.base)
        if not copias:
            raise SystemExit(f"[ERRO] nao ha' nenhuma copia de {args.base} em {pasta}")
        testar_restauro(copias[0][1], mysqldump)
        return 0

    agora = datetime.now()
    nome = f"{args.base}_{agora:%Y-%m-%d_%H%M}.sql.gz"
    destino = pasta / nome
    log = Registo(pasta / "backup.log")

    log(f"Martelo V3 — copia de seguranca de {args.base}")
    log(f"  {agora:%Y-%m-%d %H:%M:%S}")
    conta, _, conta_propria = credenciais_da_copia()
    log(f"  conta: {conta}" + ("" if conta_propria else "   <-- ver aviso"))
    if not conta_propria:
        log("      AVISO: nao ha' conta so' das copias configurada. Esta a usar")
        log("             a conta de MANUTENCAO, que costuma nao conseguir ler")
        log("             os procedimentos -- e uma copia sem eles nao serve.")
        log("             Ponha BACKUP_DB_USER e BACKUP_DB_PASSWORD no .env")
        log("             (a conta do deploy\\mysql_conta_copias.sql).")
    log()

    try:
        com_procedimentos = not args.sem_procedimentos
        tabelas_na_base, rotinas_na_base = contar_na_base(args.base)
        log(f"[1/10] mysqldump ({tabelas_na_base or '?'} tabelas, "
            f"{rotinas_na_base or '?'} procedimentos)")
        if not com_procedimentos:
            log("      AVISO: --sem-procedimentos. Esta copia NAO serve para")
            log("             restaurar a base a serio; e' so' para os dados.")
        fazer_dump(args.base, destino, mysqldump, procedimentos=com_procedimentos)
        megabytes = destino.stat().st_size / 1024 / 1024
        log(f"      OK -> {destino}  ({megabytes:.2f} MB)")

        log("[2/10] verificar a copia")
        tabelas, rotinas = verificar(
            destino,
            tabelas_na_base,
            procedimentos_esperados=rotinas_na_base if com_procedimentos else 0,
        )
        log(f"      OK: {tabelas} tabelas, {rotinas} procedimentos, com o carimbo de fim")

        log("[3/10] segunda copia")
        segunda = False
        if args.copia:
            segunda = copiar_para(destino, args.copia)
            if segunda:
                log(f"      OK -> {args.copia / nome}")
            else:
                log(f"      AVISO: nao consegui copiar para {args.copia}")
        else:
            log("      AVISO: sem segundo sitio (--sem-copia).")
            log("             Uma copia que vive no mesmo disco que a base nao")
            log("             protege de nada quando e' o disco que morre.")

        log("[4/10] arrumar as antigas")
        if args.sem_limpeza:
            log("      saltado (--sem-limpeza)")
        else:
            for pasta_alvo in filter(None, (pasta, args.copia)):
                try:
                    retiradas = limpar_antigas(Path(pasta_alvo), args.base, agora)
                except OSError as erro:
                    log(f"      AVISO: nao consegui arrumar {pasta_alvo}: {erro}")
                    continue
                if retiradas:
                    log(f"      {pasta_alvo}: tirei {len(retiradas)}")
                    for caminho in retiradas:
                        log(f"        - {caminho.name}")
                else:
                    log(f"      {pasta_alvo}: nada a tirar")

    except SystemExit as erro:
        # A copia falhou. Fica escrito no registo e no ficheiro de estado, para
        # a falha nao passar despercebida ate' ao dia em que a copia e' precisa.
        log(str(erro))
        log()
        # A memoria nao depende da base: guarda-se na mesma.
        guardar_memoria(
            args.memoria, [pasta, *filter(None, [args.copia])], agora, log, limpar=False
        )
        if not args.sem_extras:
            guardar_extras(pasta, args.copia, mysqldump, agora, log, limpar=False)
        log()
        log("FALHOU.")
        log.fechar("FALHOU")
        for sitio in filter(None, (pasta, args.copia)):
            escrever_estado(
                Path(sitio), f"FALHOU a copia de {args.base} — ver backup.log"
            )
        raise

    # Depois do try de proposito: a memoria nunca deita abaixo a copia da base.
    memoria_ok = guardar_memoria(
        args.memoria,
        [pasta, *filter(None, [args.copia])],
        agora,
        log,
        limpar=not args.sem_limpeza,
    )

    aviso = "" if (args.copia and segunda) else "  (SEM segunda copia)"
    if not memoria_ok:
        aviso += "  (memoria do Claude NAO copiada -- ver backup.log)"
    if not args.sem_extras:
        falhas = guardar_extras(
            pasta, args.copia, mysqldump, agora, log, limpar=not args.sem_limpeza
        )
        if falhas:
            aviso += f"  (COM AVISOS em: {', '.join(falhas)} -- ver backup.log)"
    log()
    log("Concluido.")
    log.fechar("OK")
    for sitio in filter(None, (pasta, args.copia)):
        escrever_estado(Path(sitio), f"OK — {args.base}, {megabytes:.2f} MB{aviso}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
