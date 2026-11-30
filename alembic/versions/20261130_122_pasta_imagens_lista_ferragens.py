"""Pasta das imagens das «minhas listas» de ferragens (Lista Material Integrada).

``pasta_imagens_lista_ferragens``: dentro dela cada utilizador tem a sua pasta, e dentro
dessa uma pasta por lista, com as imagens dos acessórios. Por omissão a pasta que o Paulo
criou a 30-11-2026 no servidor. Só acrescenta a linha (não cria tabelas).
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20261130_122"
down_revision: str | Sequence[str] | None = "20261028_121"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


CONFIGURACOES = (
    (
        "pasta_imagens_lista_ferragens",
        r"\\SERVER_LE\_Lanca_Encanto\LancaEncanto\Dep._Orcamentos\Base_Dados_Orcamento"
        r"\Minhas_Imagens_Lista_Ferragens",
        "Pasta das imagens das listas de ferragens de cada utilizador (Lista Material Integrada)",
    ),
)


def upgrade() -> None:
    """Criar a configuração apenas quando ainda não existe."""
    system_settings = sa.table(
        "system_settings",
        sa.column("chave", sa.String),
        sa.column("valor", sa.Text),
        sa.column("descricao", sa.Text),
        sa.column("tipo", sa.String),
        sa.column("grupo", sa.String),
        sa.column("ativo", sa.Boolean),
    )
    connection = op.get_bind()
    for chave, valor, descricao in CONFIGURACOES:
        existe = connection.execute(
            sa.select(system_settings.c.chave).where(system_settings.c.chave == chave)
        ).first()
        if existe is None:
            connection.execute(
                system_settings.insert().values(
                    chave=chave,
                    valor=valor,
                    descricao=descricao,
                    tipo="pasta",
                    grupo="PRODUCAO",
                    ativo=True,
                )
            )


def downgrade() -> None:
    # Configuração potencialmente personalizada: preservar em downgrade.
    pass
