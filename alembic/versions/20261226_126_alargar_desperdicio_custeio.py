"""Alargar o desperdício das linhas de custeio (placa Não-Stock com peça pequena).

Numa placa Não-Stock o desperdício da linha passa a ser o da placa inteira:
uma placa de 2800×2070 usada numa só peça de 200×250 dá 11 492 %, que não cabe
em ``Numeric(8,4)`` (máximo 9999,9999). Com ``Numeric(12,4)`` cabe.

Só alarga o tipo: não apaga nem altera dados.

Revision ID: 20261226_126
Revises: 20261213_125
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20261226_126"
down_revision: str | Sequence[str] | None = "20261213_125"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABELA = "orcamento_item_custeio_linhas"
COLUNAS = ("desperdicio_percentagem", "desperdicio_percentagem_original")


def upgrade() -> None:
    for coluna in COLUNAS:
        op.alter_column(
            TABELA, coluna,
            existing_type=sa.Numeric(8, 4), type_=sa.Numeric(12, 4),
            existing_nullable=True,
        )


def downgrade() -> None:
    # Voltar a estreitar a coluna cortava os valores acima de 9999,9999.
    ligacao = op.get_bind()
    for coluna in COLUNAS:
        if ligacao.scalar(
            sa.text(f"SELECT COUNT(*) FROM {TABELA} WHERE {coluna} > 9999.9999")
        ):
            raise ValueError(
                f"Há linhas de custeio com {coluna} acima de 9999,9999: "
                "não se pode voltar a estreitar a coluna sem as perder."
            )
    for coluna in COLUNAS:
        op.alter_column(
            TABELA, coluna,
            existing_type=sa.Numeric(12, 4), type_=sa.Numeric(8, 4),
            existing_nullable=True,
        )
