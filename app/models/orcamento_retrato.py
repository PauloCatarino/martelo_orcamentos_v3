"""Arquivo de versões enviadas, independente do desenho e do rascunho."""
from sqlalchemy import BigInteger, Column, DateTime, ForeignKey, Integer, LargeBinary, String, func
from sqlalchemy.dialects.mysql import LONGBLOB
from app.db.base import Base


class OrcamentoRetrato(Base):
    __tablename__ = "orcamento_retratos"
    id = Column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True)
    versao_id = Column(BigInteger, ForeignKey("orcamento_versoes.id", ondelete="RESTRICT"), nullable=False, index=True)
    criado = Column(DateTime, nullable=False, server_default=func.now())
    autor_id = Column(BigInteger, nullable=True)
    resumo = Column(String(64), nullable=False)
    conteudo = Column(LargeBinary().with_variant(LONGBLOB(), "mysql"), nullable=False)
