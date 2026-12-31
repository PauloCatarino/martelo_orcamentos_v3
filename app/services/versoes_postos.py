"""Última versão observada em cada início de sessão, sem histórico de atividade."""
import logging
import platform
import sys
from sqlalchemy import inspect, text
from app.config.versao import VERSAO_APLICACAO
from app.domain.versoes_instalador import ha_versao_mais_recente

BUILD = "20261229-3D12.19j"

# A última migração do alembic que este código conhece. O instalador não leva a pasta
# ``alembic``, por isso fica escrita aqui; ``tests/test_auditoria_versao_base.py`` falha se
# alguém criar uma migração nova e se esquecer de subir este valor.
REVISAO_ESPERADA = "20261228_127"


def _numero(revisao):
    try:
        return int(str(revisao).rsplit("_", 1)[-1])
    except ValueError:
        return None


def aviso_versao(revisao_base, esperada=REVISAO_ESPERADA, versao=VERSAO_APLICACAO):
    """Texto a mostrar no login quando o programa e a base não são da mesma versão; None
    quando são (ou quando não se conseguiu ler a revisão da base: não se assusta ninguém)."""
    if not revisao_base or revisao_base == esperada:
        return None
    base, programa = _numero(revisao_base), _numero(esperada)
    if base is not None and programa is not None and base > programa:
        return (f"Este computador tem uma versão antiga do Martelo ({versao}). "
                "Atualize antes de trabalhar.")
    if base is not None and programa is not None and base < programa:
        return "A base de dados ainda não foi atualizada para esta versão. Fale com o Paulo."
    return ("O Martelo e a base de dados não são da mesma versão "
            f"(programa {esperada}, base {revisao_base}). Fale com o Paulo.")


def revisao_da_base():
    """A revisão do alembic da base ligada, ou None. Nunca levanta: não pode impedir o login."""
    from app.db.session import SessionLocal
    try:
        with SessionLocal() as db:
            return db.execute(text("SELECT version_num FROM alembic_version")).scalar()
    except Exception as erro:
        # Só o tipo e o código do MySQL (1142 = a conta não pode ler a tabela): a mensagem
        # completa leva o nome da conta e do servidor, que não vão para o diário.
        codigo = next(iter(getattr(getattr(erro, "orig", None), "args", ())), "")
        logging.getLogger(__name__).warning(
            "Revisão da base indisponível (%s %s)", type(erro).__name__, codigo)
        return None


def instalada_windows():
    if sys.platform != "win32":
        return None
    import winreg
    chave = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{7C2E9A14-5B3D-4F86-9E2A-1D7B4C8F0A93}_is1"
    for caminho, vista in ((c,v) for c in (chave, chave.replace("}_is1","}}_is1"))
                           for v in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY)):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, caminho, 0, winreg.KEY_READ | vista) as k:
                return str(winreg.QueryValueEx(k, "DisplayVersion")[0])[:64]
        except OSError:
            continue
    return None


def registar(db, uid, posto, executada, instalada, origem, build):
    if not inspect(db.connection()).has_table("versoes_postos"):
        return False
    sql = """INSERT INTO versoes_postos
        (user_id,posto,executada,instalada,origem,build,ultimo_login)
        VALUES (:uid,:posto,:exec,:inst,:origem,:build,CURRENT_TIMESTAMP) """
    sql += ("ON CONFLICT(user_id,posto) DO UPDATE SET " if db.get_bind().dialect.name=="sqlite"
            else "ON DUPLICATE KEY UPDATE ")
    db.execute(text(sql + """executada=:exec, instalada=:inst, origem=:origem,
                  build=:build, ultimo_login=CURRENT_TIMESTAMP"""),
               dict(uid=uid, posto=posto.upper()[:128], exec=executada, inst=instalada,
                    origem=origem, build=build))
    return True


def registar_login(uid):
    from app.db.session import SessionLocal
    try:
        with SessionLocal.begin() as db:
            registar(db, uid, platform.node(), VERSAO_APLICACAO, instalada_windows(),
                     "Instalador" if getattr(sys, "frozen", False) else "Código", BUILD)
    except Exception as erro:
        logging.getLogger(__name__).warning("Registo do posto indisponível (%s)", type(erro).__name__)


def estado(versao, publicada, origem):
    if not versao:
        return "Sem registo"
    if not publicada:
        return "Sem comparação"
    if ha_versao_mais_recente(versao, publicada):
        return "Atualizar"
    if versao != publicada:
        return "Versão diferente"
    return "Código local" if origem == "Código" else "Versão publicada"


def listar(db):
    existe = inspect(db.connection()).has_table("versoes_postos")
    campos = ("p.posto,p.executada,p.instalada,p.origem,p.build,p.ultimo_login"
              if existe else "NULL,NULL,NULL,NULL,NULL,NULL")
    join = "LEFT JOIN versoes_postos p ON p.user_id=u.id" if existe else ""
    linhas = db.execute(text(f"""SELECT u.username,{campos} FROM users u {join}
                         WHERE u.is_active=1 ORDER BY 1,2""")).all()
    return existe, linhas
