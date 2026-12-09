"""Configurador 3D: guardar o desenho de cada item (fase C).

Tabela nova ``orcamento_item_configuracoes``: uma linha por item configurado, com o
desenho em JSON e a versão do formato. É só um acrescento: nenhuma tabela existente
muda. Sem esta tabela o Martelo funciona como sempre; só não guarda o desenho.

Revision ID: 20261209_123
Revises: 20261130_122
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision: str = "20261209_123"
down_revision: str | Sequence[str] | None = "20261130_122"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "orcamento_item_configuracoes",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("orcamento_item_id", sa.BigInteger(), nullable=False),
        sa.Column("versao_formato", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "config_json",
            sa.Text().with_variant(mysql.LONGTEXT(), "mysql"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(
            ["orcamento_item_id"], ["orcamento_items.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "orcamento_item_id", name="uq_orcamento_item_configuracoes_item"
        ),
    )

    # Permissões dos utilizadores do Martelo na tabela nova (só existe no MySQL real).
    ligacao = op.get_bind()
    if ligacao.dialect.name != "mysql":
        return
    existe = ligacao.execute(
        sa.text(
            "SELECT COUNT(*) FROM information_schema.routines "
            "WHERE routine_schema = DATABASE() "
            "AND routine_name = 'martelo_aplicar_grants' "
            "AND routine_type = 'PROCEDURE'"
        )
    ).scalar_one()
    if existe:
        resultado = ligacao.execute(sa.text("CALL martelo_aplicar_grants()"))
        resultado.close()


def downgrade() -> None:
    # Migração aditiva: os desenhos guardados são trabalho do orçamentista e não
    # devem ser apagados por um downgrade automático.
    pass
