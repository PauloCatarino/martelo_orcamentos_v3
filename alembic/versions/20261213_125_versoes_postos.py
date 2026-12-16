"""Último arranque por conta e computador."""
import sqlalchemy as sa
from alembic import op

revision = "20261213_125"
down_revision = "20261213_124"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "versoes_postos",
        sa.Column("user_id", sa.Integer, primary_key=True),
        sa.Column("posto", sa.String(128), primary_key=True),
        sa.Column("executada", sa.String(64), nullable=False),
        sa.Column("instalada", sa.String(64)),
        sa.Column("origem", sa.String(16), nullable=False),
        sa.Column("build", sa.String(32), nullable=False),
        sa.Column("ultimo_login", sa.DateTime, nullable=False),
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


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT COUNT(*) FROM versoes_postos")):
        raise ValueError("Preserve os registos dos postos antes de reverter.")
    op.drop_table("versoes_postos")
