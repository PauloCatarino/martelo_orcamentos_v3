"""Peça nova na Biblioteca: «Enchimento Guarnição[2200]» (orla nos 2 comprimentos).

É a aba para trás da guarnição em «L» do configurador 3D (3D 12.18d). Copia a
peça «Enchimento Guarnição[2000]» tal como está na base (grupo, chave do
ValueSet, fórmulas, operações, componentes e as bibliotecas pessoais onde ela
aparece) e muda só o código, o nome e as orlas: C1 = 2, C2 = 2, L1 = 0, L2 = 0.

Só insere e é idempotente: se a [2200] já existir, ou se a [2000] não existir,
não faz nada. Não cria tabelas (não precisa de ``martelo_aplicar_grants``).

Revision ID: 20261228_127
Revises: 20261226_126
"""

from __future__ import annotations

from collections.abc import Sequence
from uuid import uuid4

from alembic import op
import sqlalchemy as sa


revision: str = "20261228_127"
down_revision: str | Sequence[str] | None = "20261226_126"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ORIGEM = "ENCHIMENTO_GUARNICAO_2000"
NOVA = "ENCHIMENTO_GUARNICAO_2200"
NOME = "Enchimento Guarnição[2200]"
# tabelas que dependem da peça: (tabela, coluna que aponta para a peça)
FILHAS = (
    ("def_peca_operacoes", "def_peca_id"),
    ("def_peca_componentes", "def_peca_pai_id"),
    ("def_peca_user_prefs", "def_peca_id"),
)
_DATAS = ("created_at", "updated_at")  # ficam com a data de hoje


def criar_enchimento_2200(bind) -> bool:
    """Copia a [2000] para a [2200]. Devolve True se criou a peça."""
    existentes = set(sa.inspect(bind).get_table_names())
    if "def_pecas" not in existentes:
        return False
    meta = sa.MetaData()
    pecas = sa.Table("def_pecas", meta, autoload_with=bind)
    origem = bind.execute(sa.select(pecas).where(pecas.c.codigo == ORIGEM)).mappings().first()
    if origem is None or bind.execute(sa.select(pecas.c.id).where(pecas.c.codigo == NOVA)).first():
        return False

    def troca(texto):
        return texto.replace("2000", "2200") if isinstance(texto, str) else texto

    nova = {k: (sa.func.now() if k in _DATAS else v) for k, v in origem.items() if k != "id"}
    nova.update(codigo=NOVA, nome=NOME, orla_c1=2, orla_c2=2, orla_l1=0, orla_l2=0)
    for campo in ("nome_biblioteca", "descricao"):
        if campo in nova:
            nova[campo] = troca(nova[campo])
    # peça nova = série de revisões nova, na revisão 1
    for campo, valor in (("revisao_serie", str(uuid4())), ("revisao_numero", 1), ("revisao_anterior_id", None)):
        if campo in nova:
            nova[campo] = valor
    nova_id = bind.execute(sa.insert(pecas).values(**nova)).inserted_primary_key[0]

    for nome, coluna in FILHAS:
        if nome not in existentes:
            continue
        tabela = sa.Table(nome, meta, autoload_with=bind)
        for linha in bind.execute(sa.select(tabela).where(tabela.c[coluna] == origem["id"])).mappings().all():
            copia = {k: (sa.func.now() if k in _DATAS else v) for k, v in linha.items() if k != "id"}
            copia[coluna] = nova_id
            bind.execute(sa.insert(tabela).values(**copia))
    return True


def upgrade() -> None:
    criar_enchimento_2200(op.get_bind())


def downgrade() -> None:
    """Não apaga a peça: pode já estar em orçamentos. Para a esconder, desativa-se na Biblioteca de peças."""
