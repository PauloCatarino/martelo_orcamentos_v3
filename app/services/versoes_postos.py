"""Última versão observada em cada início de sessão, sem histórico de atividade."""
import logging
import platform
import sys
from sqlalchemy import inspect, text
from app.config.versao import VERSAO_APLICACAO
from app.domain.versoes_instalador import ha_versao_mais_recente

BUILD = "20261216-3D12.14t"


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
