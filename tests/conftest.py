"""Shared pytest configuration and fixtures.

The shared ``session`` fixture hands each test a SQLAlchemy ``Session`` on a
fresh in-memory SQLite database and — crucially — **disposes the engine** on
teardown. Test modules used to inline this boilerplate but never disposed the
engine, leaking native connections that the cyclic garbage collector then
finalized at an arbitrary later moment; on Windows that occasionally fired
mid-test and aborted the whole run with a native "access violation". With every
engine now disposed deterministically (here and in the few modules that keep a
bespoke fixture), that crash no longer happens and no GC workaround is needed.

Modules can still define their own ``session`` fixture when they need something
different (it overrides this one).
"""

from __future__ import annotations

import os

# Tem de vir antes de qualquer módulo de teste: o Qt fixa a plataforma na primeira
# QApplication, e há ficheiros que a criam logo ao serem lidos. Sem isto a suite
# inteira corria no Windows a sério e usava a área de transferência de quem está
# ao PC: os testes de copiar e colar falhavam, e só na suite inteira.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# O `six`/`dateutil` TÊM de ser carregados antes do PySide6, senão o gancho do
# shiboken rebenta a importar o `matplotlib.figure` com
# "'_SixMetaPathImporter' object has no attribute '_path'" -- é a mesma
# armadilha que o `deploy/rthook_dateutil.py` resolve dentro do executável e o
# `app/main.py` em desenvolvimento. Aqui é preciso porque quase todos os
# módulos de teste importam PySide6, e sem isto qualquer teste que desenhe um
# gráfico passava sozinho e falhava na suite inteira.
try:  # pragma: no cover - só ordem de importação
    import six  # noqa: F401
    import dateutil.rrule  # noqa: F401
    import dateutil.tz  # noqa: F401
except Exception:  # noqa: BLE001
    pass

import gc

import pytest
from sqlalchemy import BigInteger, create_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import Session

from app.db.base import Base
import app.models  # noqa: F401  (register all models on Base.metadata)


@compiles(BigInteger, "sqlite")
def _bigint_as_integer_on_sqlite(type_, compiler, **kw):  # noqa: ANN001
    """Map ``BigInteger`` autoincrement PKs to SQLite's ``INTEGER``."""
    return "INTEGER"


@pytest.fixture()
def session():
    """A Session on a throwaway in-memory SQLite DB; engine disposed on teardown."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            yield db
    finally:
        engine.dispose()


@pytest.fixture(autouse=True, scope="module")
def _limpeza_de_memoria_a_horas_certas():
    """A limpeza de memória do Python (garbage collector) só corre no fim de cada ficheiro.

    Deixada em automático, dispara a meio de um teste qualquer e, ao apanhar widgets
    do Qt deixados por testes anteriores, rebentava o processo inteiro (access
    violation aos 82% da bateria, 29-12-2026). O sítio mudava com a pasta e com
    qualquer teste acrescentado, por isso não se conseguia reproduzir. Com hora
    certa, a bateria dá o mesmo resultado em todas as pastas e em todas as corridas.
    """
    if gc.isenabled():
        gc.disable()
        # O que já existe ao arrancar (módulos, modelos: mais de 2 milhões de objetos)
        # nunca é lixo; posto de parte, cada limpeza só revê o que os testes criaram.
        gc.freeze()
    yield
    gc.collect()


@pytest.fixture(autouse=True)
def _corretor_ortografico_desligado():
    """Os diálogos ligam o corretor do Windows e leem o dicionário da base.

    Nos testes isso seria lento e dependia do PC; cada teste do corretor
    instala o seu próprio (``definir_corretor``).
    """
    from app.services.corretor_ortografico_service import Corretor, definir_corretor

    definir_corretor(Corretor(None, carregar_dicionario=list))
    yield
    definir_corretor(None)
