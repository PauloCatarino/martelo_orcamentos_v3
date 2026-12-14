"""Arquivo de custeio por envio."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.mysql import LONGBLOB

revision = "20261213_124"
down_revision = "20261209_123"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("orcamento_retratos",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer, "sqlite"), primary_key=True),
        sa.Column("versao_id", sa.BigInteger, sa.ForeignKey("orcamento_versoes.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("criado", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column("autor_id", sa.BigInteger),
        sa.Column("resumo", sa.String(64), nullable=False),
        sa.Column("conteudo", sa.LargeBinary().with_variant(LONGBLOB(), "mysql"), nullable=False))
    op.create_index("ix_orcamento_retratos_versao_id", "orcamento_retratos", ["versao_id"])


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT COUNT(*) FROM orcamento_retratos")):
        raise RuntimeError("Existem retratos de envio. O arquivo não pode ser eliminado.")
    op.drop_table("orcamento_retratos")
