"""Configurador 3D: guardar e ler o desenho de um item, e criar o item a partir dele (fase C).

O desenho (configuração) fica em ``orcamento_item_configuracoes``; as linhas de custeio
e o preço são criados pelo ``OrcamentoPassosService``, com os serviços normais do custeio.

A tabela é nova. Numa base onde a migração ainda não foi aplicada, o Martelo tem de
continuar a trabalhar: aqui, ler devolve ``None`` e guardar devolve ``False``, sem erro.
"""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session

from app.domain.configurador_traducao import artigo_de_configuracao
from app.models.orcamento_item_configuracao import OrcamentoItemConfiguracao
from app.services.orcamento_passos_service import ArtigoMontado, OrcamentoPassosService

#: Formato atual do JSON da configuração. Subir quando o formato mudar e tratar as
#: versões antigas em ``_atualizar_formato``.
VERSAO_FORMATO = 1

_SEM_TABELA = (ProgrammingError, OperationalError)


class ConfiguradorService:
    """Save, read and build budget items from a 3D configuration."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self.passos = OrcamentoPassosService(engine)

    # ---- preço e criação -------------------------------------------------
    def simular(
        self, orcamento_versao_id: int, config: dict, vs_orcamento: dict | None = None
    ) -> ArtigoMontado:
        """Real cost of one configured article; nothing is saved."""
        return self.passos.simular(
            orcamento_versao_id, artigo_de_configuracao(config), vs_orcamento
        )

    def criar(self, orcamento_versao_id: int, config: dict) -> ArtigoMontado:
        """Create the item (all or nothing) and keep its drawing next to it."""
        montado = self.passos.criar(orcamento_versao_id, artigo_de_configuracao(config))
        self.guardar(montado.item_id, config)
        return montado

    # ---- desenho ---------------------------------------------------------
    def guardar(self, orcamento_item_id: int, config: dict) -> bool:
        """Write (or replace) the drawing of one item; False if the table is missing."""
        texto = json.dumps(config, ensure_ascii=False, separators=(",", ":"))
        try:
            with Session(self.engine, future=True) as session:
                linha = session.scalar(
                    select(OrcamentoItemConfiguracao).where(
                        OrcamentoItemConfiguracao.orcamento_item_id == orcamento_item_id
                    )
                )
                if linha is None:
                    session.add(
                        OrcamentoItemConfiguracao(
                            orcamento_item_id=orcamento_item_id,
                            versao_formato=VERSAO_FORMATO,
                            config_json=texto,
                        )
                    )
                else:
                    linha.versao_formato = VERSAO_FORMATO
                    linha.config_json = texto
                session.commit()
            return True
        except _SEM_TABELA:
            return False

    def ler(self, orcamento_item_id: int) -> dict[str, Any] | None:
        """The drawing of one item, already in the current format; None if there is none."""
        try:
            with Session(self.engine, future=True) as session:
                linha = session.scalar(
                    select(OrcamentoItemConfiguracao).where(
                        OrcamentoItemConfiguracao.orcamento_item_id == orcamento_item_id
                    )
                )
                if linha is None:
                    return None
                return _atualizar_formato(json.loads(linha.config_json), linha.versao_formato)
        except _SEM_TABELA:
            return None

    def itens_com_desenho(self, orcamento_item_ids: list[int]) -> set[int]:
        """Which of these items have a saved drawing."""
        if not orcamento_item_ids:
            return set()
        try:
            with Session(self.engine, future=True) as session:
                return set(
                    session.scalars(
                        select(OrcamentoItemConfiguracao.orcamento_item_id).where(
                            OrcamentoItemConfiguracao.orcamento_item_id.in_(orcamento_item_ids)
                        )
                    )
                )
        except _SEM_TABELA:
            return set()


def _atualizar_formato(config: dict, versao: int) -> dict:
    """Bring an older drawing to the current format (nothing to convert yet)."""
    if versao > VERSAO_FORMATO:
        raise ValueError(
            "este desenho foi gravado por uma versão mais recente do Martelo. "
            "Atualize o programa para o abrir."
        )
    return config
