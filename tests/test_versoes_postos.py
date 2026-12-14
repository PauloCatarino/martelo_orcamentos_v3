import importlib
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from app.services.versoes_postos import estado, listar, registar
import pytest


def migracao():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("mig",Path(__file__).parents[1]/"alembic/versions/20261213_125_versoes_postos.py")
    mig = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mig)
    return mig


def test_painel_sem_registo_e_login_por_posto():
    mig = migracao()
    with Session(create_engine("sqlite://")) as db:
        db.execute(text("create table users(id integer, username text, is_active int)"))
        db.execute(text("insert into users values (1,'A',1),(2,'B',1),(3,'C',0)"))
        assert not registar(db,1,"PC","1.0.40",None,"Código","dev")
        assert listar(db)[0] is False
        mig.op = Operations(MigrationContext.configure(db.connection()))
        mig.upgrade()
        mig.downgrade()
        mig.upgrade()
        for pc, v in [("pc","1.0.40"),("PC","1.0.41"),("PC2","1.0.39")]:
            assert registar(db,1,pc,v,"1.0.34","Código","dev")
        existe, rows = listar(db)
        assert existe and len(rows)==3
        assert rows[0][1:5]==("PC","1.0.41","1.0.34","Código")
        assert [estado(r[2],"1.0.41",r[4]) for r in rows]==["Código local","Atualizar","Sem registo"]
        with pytest.raises(ValueError):
            mig.downgrade()


def test_painel_admin_com_doze_utilizadores(monkeypatch):
    from types import SimpleNamespace
    from sqlalchemy.orm import sessionmaker
    from PySide6.QtWidgets import QApplication, QWidget, QDialog, QTableWidget, QLineEdit, QLabel
    from app.ui.pages import user_management_page as pg
    from app.core.session import app_session
    from app.services.atualizacao_service import AtualizacaoService

    app = QApplication.instance() or QApplication([])
    engine = create_engine("sqlite://")
    factory = sessionmaker(engine)
    monkeypatch.setattr(pg, "SessionLocal", factory)
    monkeypatch.setattr(app_session, "current_user", SimpleNamespace(role="admin"))
    monkeypatch.setattr(AtualizacaoService, "estado", lambda self: SimpleNamespace(disponivel="1.0.41"))
    with factory.begin() as db:
        db.execute(text("create table users(id integer, username text, is_active int)"))
        db.execute(text("insert into users values (:n,:nome,1)"),
                   [{"n": n, "nome": f"Teste{n:02}"} for n in range(12)])
    def conferir(dlg):
        tabela = dlg.findChild(QTableWidget)
        assert tabela.rowCount() == 12
        assert "Recolha ainda inativa" in dlg.findChild(QLabel).text()
        with factory.begin() as db:
            mig = migracao()
            mig.op = Operations(MigrationContext.configure(db.connection()))
            mig.upgrade()
            for n in range(12):
                assert registar(db, n, f"PC{n:02}", "1.0.41", "1.0.34", "Código", "dev")
        dlg.findChild(pg.QPushButton).click()
        assert "12 de 12" in dlg.findChild(QLabel).text()
        assert tabela.item(0, 7).text() == "Código local"
        assert tabela.item(0, 8).text() == "Atualizar"
        filtro = dlg.findChild(QLineEdit)
        filtro.setText("teste07")
        assert [tabela.item(i, 0).text() for i in range(12) if not tabela.isRowHidden(i)] == ["Teste07"]
        return 0
    monkeypatch.setattr(QDialog, "exec", conferir)
    try:
        pg.UserManagementPage._versoes_postos(QWidget())
    finally:
        engine.dispose()


def test_temas_contraste_sem_gravar():
    from PySide6.QtWidgets import QApplication, QTableWidget, QMenu
    from PySide6.QtGui import QPalette
    from app.ui import tema
    app=QApplication.instance() or QApplication([])
    pal,css,estado=app.palette(),app.styleSheet(),app.property("marteloEscuro")
    def brilho(c):
        return sum(k*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4)
                   for k,v in zip((.2126,.7152,.0722),c.getRgbF()[:3]))
    try:
        for modo in (True,False):
            tema.aplicar_aparencia(app,modo)
            for w in (QTableWidget(),QMenu()):
                w.ensurePolished()
                for a,b in (("Text","Base"),("HighlightedText","Highlight")):
                    x,y=sorted(brilho(w.palette().color(getattr(QPalette.ColorRole,k))) for k in (a,b))
                    assert (y+.05)/(x+.05)>=4.5
    finally:
        app.setStyleSheet(css)
        app.setPalette(pal)
        app.setProperty("marteloEscuro",estado)
