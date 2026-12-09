"""OrcamentoItemConfiguracao SQLAlchemy model."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, Text, func
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class OrcamentoItemConfiguracao(Base):
    """Desenho de um item feito no configurador 3D (uma configuração por item).

    Guarda só o desenho (volume, árvore de zonas, peças, posições) em JSON. As linhas
    de custeio e o preço continuam nas tabelas de sempre. ``versao_formato`` diz em que
    formato o JSON foi escrito, para o configurador poder mudar sem perder os desenhos
    antigos. Se o item for apagado, a configuração vai com ele (``ON DELETE CASCADE``).
    """

    __tablename__ = "orcamento_item_configuracoes"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    orcamento_item_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("orcamento_items.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    versao_formato: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    config_json: Mapped[str] = mapped_column(
        Text().with_variant(LONGTEXT(), "mysql"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
