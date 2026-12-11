"""Serviço de resolução das pastas da exportação de orçamentos (fase 8W.4.0).

Liga as regras puras de :mod:`app.domain.export_paths` aos caminhos
configurados (``SystemSettingService``) e aos dados do orçamento/cliente
(``OrcamentoService``), devolvendo a pasta de destino no disco.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from sqlalchemy.orm import Session

from app.domain import export_paths
from app.domain.relatorio_totais import calcular_totais_relatorio
from app.services.dashboard_pdf_service import gerar_pdf_dashboard
from app.repositories.orcamento_item_custeio_linha_repository import (
    OrcamentoItemCusteioLinhaRepository,
)
from app.repositories.orcamento_item_repository import OrcamentoItemRepository
from app.services.orcamento_excel_export import gerar_excel_orcamento
from app.services.orcamento_item_service import OrcamentoItemService
from app.services.orcamento_pdf_export import gerar_pdf_orcamento
from app.services.orcamento_phc_excel_export import gerar_excel_phc
from app.services.plano_corte_pdf_export import gerar_pdf_plano_corte
from app.services.plano_corte_service import PlanoCorteService
from app.services.orcamento_service import OrcamentoService
from app.services.relatorio_consumos_service import RelatorioConsumosService
from app.services.resumo_custos_excel_export import (
    construir_linhas_geral,
    gerar_excel_resumo_custos,
)
from app.services.system_setting_service import SystemSettingService

_LOGO_MODELO = "LE_Logotipo.png"
_MODELO_RESUMO_CUSTOS = ("MODELO_Resumo_Custos.xlsx", "MODELO_Resumo_Custos_V2.xlsx")


class OrcamentoExportService:
    """Application service para as pastas de exportação de orçamentos."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.orcamento_service = OrcamentoService(session)
        self.settings_service = SystemSettingService(session)

    def pasta_modelos(self) -> Path | None:
        """Devolve a pasta de modelos (``Base_Dados_Orcamento``) ou None.

        None quando a chave ``pasta_base_dados_orcamento`` não está preenchida.
        """
        valor = self.settings_service.obter_valor("pasta_base_dados_orcamento")
        if not valor:
            return None

        return Path(valor)

    def resolver_pasta_versao(
        self, orcamento_versao_id: int, criar: bool = True
    ) -> Path | None:
        """Resolve (e opcionalmente cria) a pasta de destino de uma versão.

        Convenção: ``base / ano / {num}_{SIMPLEX} / versao2dig``. Reutiliza uma
        subpasta do ano que já comece por ``f"{num}_"``. Devolve None quando a
        pasta base não está configurada ou o orçamento/cliente não existe.

        Orçamentos antigos com ``pasta_manual``: os registados a partir de
        19-10-2026 (``pasta_manual_por_versao``) gravam na subpasta da versão
        dentro dessa pasta-mãe (``…/260186_INNERE/06``); os de antes gravam
        diretamente nela — os ficheiros incluem a versão no nome.
        """
        orcamento = self.orcamento_service.get_orcamento_by_versao_id(orcamento_versao_id)
        if orcamento is not None and orcamento.pasta_manual:
            destino = Path(orcamento.pasta_manual)
            if orcamento.pasta_manual_por_versao:
                destino = destino / export_paths.subpasta_versao(
                    orcamento.numero_versao
                )
            if criar:
                destino.mkdir(parents=True, exist_ok=True)
            return destino

        base = self.settings_service.obter_valor("pasta_base_orcamentos")
        if not base:
            return None

        cliente = self.orcamento_service.get_cliente_da_versao(orcamento_versao_id)
        if orcamento is None or cliente is None:
            return None

        ano_dir = Path(base) / str(orcamento.ano)
        if ano_dir.exists():
            existentes = [p.name for p in ano_dir.iterdir() if p.is_dir()]
        else:
            existentes = []

        nome = export_paths.escolher_nome_pasta(
            existentes,
            orcamento.num_orcamento,
            cliente.nome_simplex,
            cliente.nome,
        )
        destino = ano_dir / nome / export_paths.subpasta_versao(orcamento.numero_versao)

        if criar:
            destino.mkdir(parents=True, exist_ok=True)

        return destino

    def pasta_orcamento_atual(self, orcamento_versao_id: int) -> Path | None:
        """Existing budget parent folder (``{num}_*``), or None."""
        orcamento = self.orcamento_service.get_orcamento_by_versao_id(
            orcamento_versao_id
        )
        if orcamento is None:
            return None

        if orcamento.pasta_manual:
            pasta = Path(orcamento.pasta_manual)
            return pasta if pasta.exists() else None

        base = self.settings_service.obter_valor("pasta_base_orcamentos")
        if not base:
            return None

        ano_dir = Path(base) / str(orcamento.ano)
        return export_paths.encontrar_pasta_orcamento(
            ano_dir, orcamento.num_orcamento
        )

    def pasta_a_eliminar(
        self, orcamento_versao_id: int, *, remove_orcamento: bool
    ) -> Path | None:
        """Pasta que «Eliminar» apaga com a versão.

        Normalmente é a da versão, ou a do orçamento inteiro quando se elimina
        a última versão. Num orçamento antigo com pasta-mãe
        (``pasta_manual_por_versao``) é sempre só a subpasta da versão: a
        pasta-mãe guarda as versões do V2, que o V3 não pode levar consigo.
        """
        orcamento = self.orcamento_service.get_orcamento_by_versao_id(
            orcamento_versao_id
        )
        if remove_orcamento and not (
            orcamento is not None and orcamento.pasta_manual_por_versao
        ):
            return self.pasta_orcamento_atual(orcamento_versao_id)
        return self.resolver_pasta_versao(orcamento_versao_id, criar=False)

    def nome_pasta_orcamento_pretendido(
        self, orcamento_versao_id: int
    ) -> str | None:
        """Folder name matching the budget's current customer.

        None para orçamentos com pasta manual (o nome é livre; não renomear).
        """
        orcamento = self.orcamento_service.get_orcamento_by_versao_id(
            orcamento_versao_id
        )
        cliente = self.orcamento_service.get_cliente_da_versao(orcamento_versao_id)
        if orcamento is None or cliente is None or orcamento.pasta_manual:
            return None

        return export_paths.nome_pasta_orcamento(
            orcamento.num_orcamento,
            cliente.nome_simplex,
            cliente.nome,
        )

    def renomear_pasta_para_cliente(
        self, orcamento_versao_id: int
    ) -> tuple[Path, Path] | None:
        """Rename the budget parent folder to the current customer's SIMPLEX."""
        base = self.settings_service.obter_valor("pasta_base_orcamentos")
        if not base:
            return None

        orcamento = self.orcamento_service.get_orcamento_by_versao_id(
            orcamento_versao_id
        )
        cliente = self.orcamento_service.get_cliente_da_versao(orcamento_versao_id)
        if orcamento is None or cliente is None or orcamento.pasta_manual:
            return None

        ano_dir = Path(base) / str(orcamento.ano)
        return export_paths.renomear_pasta_orcamento(
            ano_dir,
            orcamento.num_orcamento,
            cliente.nome_simplex,
            cliente.nome,
        )

    def exportar_pdf_orcamento(self, orcamento_versao_id: int) -> Path:
        """Exporta o PDF do orçamento a partir do custeio GRAVADO.

        Não recalcula nada: quem atualiza os custos é o botão "Atualizar Custos"
        do orçamento. Os Relatórios avisam à cara do utilizador quando o custeio
        mexeu depois do último recálculo (ver
        ``RelatorioConsumosService.custeio_desatualizado``). Levanta
        ``ValueError`` quando a pasta base não está configurada ou faltam dados
        da versão.
        """
        orcamento = self.orcamento_service.get_orcamento_by_versao_id(orcamento_versao_id)
        cliente = self.orcamento_service.get_cliente_da_versao(orcamento_versao_id)
        item_service = OrcamentoItemService(self.session)
        items = item_service.list_items_com_suplementos_by_versao(
            orcamento_versao_id
        )
        if orcamento is None or cliente is None:
            raise ValueError("Orçamento ou cliente não encontrado para esta versão.")

        totais = calcular_totais_relatorio(items)

        pasta = self.resolver_pasta_versao(orcamento_versao_id, criar=True)
        if pasta is None:
            raise ValueError(
                "Defina a 'Pasta base dos Orcamentos' em Configurações → Caminhos."
            )

        logo = None
        modelos = self.pasta_modelos()
        if modelos is not None:
            candidato = modelos / _LOGO_MODELO
            if candidato.exists():
                logo = candidato

        output = pasta / (
            f"{orcamento.num_orcamento}_"
            f"{export_paths.subpasta_versao(orcamento.numero_versao)}.pdf"
        )
        gerar_pdf_orcamento(
            output,
            cliente=cliente,
            orcamento=orcamento,
            items=items,
            totais=totais,
            logo_path=logo,
        )

        return output

    def exportar_resumo_custos(self, orcamento_versao_id: int) -> Path:
        """Exporta o Excel interno de Resumo de Custos a partir do custeio gravado."""
        relatorio = RelatorioConsumosService(self.session)

        orcamento = self.orcamento_service.get_orcamento_by_versao_id(
            orcamento_versao_id
        )
        if orcamento is None:
            raise ValueError("Orçamento não encontrado para esta versão.")

        resumo = relatorio.resumo_da_versao(orcamento_versao_id)
        itens = OrcamentoItemRepository(self.session).list_items_by_versao(
            orcamento_versao_id
        )
        item_qt = {item.id: (item.quantidade or Decimal("1")) for item in itens}
        linhas = OrcamentoItemCusteioLinhaRepository(
            self.session
        ).list_by_orcamento_versao(orcamento_versao_id)
        linhas_geral = construir_linhas_geral(
            [linha for linha in linhas if linha.ativo],
            item_qt,
        )

        modelos = self.pasta_modelos()
        if modelos is None:
            raise ValueError(
                "Defina a 'Pasta Base de Dados Orçamento' em Configurações → Caminhos."
            )

        modelo = next(
            (
                modelos / nome
                for nome in _MODELO_RESUMO_CUSTOS
                if (modelos / nome).exists()
            ),
            None,
        )
        if modelo is None:
            raise ValueError(
                "Modelo não encontrado: MODELO_Resumo_Custos.xlsx na pasta de modelos."
            )

        pasta = self.resolver_pasta_versao(orcamento_versao_id, criar=True)
        if pasta is None:
            raise ValueError(
                "Defina a 'Pasta base dos Orcamentos' em Configurações → Caminhos."
            )

        output = pasta / (
            f"Resumo_Custos_{orcamento.num_orcamento}_"
            f"{export_paths.subpasta_versao(orcamento.numero_versao)}.xlsx"
        )
        gerar_excel_resumo_custos(
            output,
            modelo,
            resumo=resumo,
            linhas_geral=linhas_geral,
        )

        return output

    def exportar_excel_orcamento(self, orcamento_versao_id: int) -> Path:
        """Exporta o Excel do orçamento a partir do custeio GRAVADO.

        À semelhança de :meth:`exportar_pdf_orcamento`, mas grava ``.xlsx``.
        Levanta ``ValueError`` quando a pasta base não está configurada ou
        faltam dados da versão.
        """
        orcamento = self.orcamento_service.get_orcamento_by_versao_id(orcamento_versao_id)
        cliente = self.orcamento_service.get_cliente_da_versao(orcamento_versao_id)
        item_service = OrcamentoItemService(self.session)
        items = item_service.list_items_com_suplementos_by_versao(
            orcamento_versao_id
        )
        if orcamento is None or cliente is None:
            raise ValueError("Orçamento ou cliente não encontrado para esta versão.")

        totais = calcular_totais_relatorio(items)

        pasta = self.resolver_pasta_versao(orcamento_versao_id, criar=True)
        if pasta is None:
            raise ValueError(
                "Defina a 'Pasta base dos Orcamentos' em Configurações → Caminhos."
            )

        output = pasta / (
            f"{orcamento.num_orcamento}_"
            f"{export_paths.subpasta_versao(orcamento.numero_versao)}.xlsx"
        )
        gerar_excel_orcamento(
            output,
            cliente=cliente,
            orcamento=orcamento,
            items=items,
            totais=totais,
        )

        return output

    def exportar_excel_phc(self, orcamento_versao_id: int) -> Path:
        """Exporta o Excel no formato PHC (folha "PHC") a partir do custeio gravado.

        Grava ``{num}_{vv}_PHC.xls`` na pasta da versão. É ``.xls`` (e não
        ``.xlsx``) porque é esse o formato que o PHC importa sem reclamar.
        Levanta ``ValueError`` quando a pasta base não está configurada ou faltam
        dados da versão.
        """
        orcamento = self.orcamento_service.get_orcamento_by_versao_id(
            orcamento_versao_id
        )
        items = OrcamentoItemService(self.session).list_items_by_versao(
            orcamento_versao_id
        )
        if orcamento is None:
            raise ValueError("Orçamento não encontrado para esta versão.")

        pasta = self.resolver_pasta_versao(orcamento_versao_id, criar=True)
        if pasta is None:
            raise ValueError(
                "Defina a 'Pasta base dos Orcamentos' em Configurações → Caminhos."
            )

        output = pasta / (
            f"{orcamento.num_orcamento}_"
            f"{export_paths.subpasta_versao(orcamento.numero_versao)}_PHC.xls"
        )
        gerar_excel_phc(output, orcamento=orcamento, items=items)

        return output

    def exportar_dashboard_pdf(self, orcamento_versao_id: int) -> Path:
        """Grava o PDF do dashboard (um gráfico por página) na pasta da versão."""
        orcamento = self.orcamento_service.get_orcamento_by_versao_id(
            orcamento_versao_id
        )
        if orcamento is None:
            raise ValueError("Orçamento não encontrado para esta versão.")

        pasta = self.resolver_pasta_versao(orcamento_versao_id, criar=True)
        if pasta is None:
            raise ValueError(
                "Defina a 'Pasta base dos Orcamentos' em Configurações → Caminhos."
            )

        resumo = RelatorioConsumosService(self.session).resumo_da_versao(
            orcamento_versao_id
        )
        num_versao = (
            f"{orcamento.num_orcamento}_"
            f"{export_paths.subpasta_versao(orcamento.numero_versao)}"
        )
        cliente = (orcamento.cliente_nome or "").strip()
        obra = (orcamento.obra or "").strip()

        output = pasta / f"Dashboard_{num_versao}.pdf"
        gerar_pdf_dashboard(
            output,
            resumo,
            titulo=f"Dashboard do orçamento {num_versao}",
            subtitulo=" · ".join(parte for parte in (cliente, obra) if parte),
        )

        return output

    def exportar_plano_corte(self, orcamento_versao_id: int) -> Path:
        """Gera o PDF do plano de corte (otimizado) na pasta da versão.

        Junta os dados (C3.2), o otimizador (C3.1, ``rotacao=True``) e o PDF
        (C3.3). Levanta ``ValueError`` quando a pasta base não está configurada
        ou faltam dados da versão.
        """
        grupos = PlanoCorteService(self.session).dados_plano_corte(
            orcamento_versao_id
        )
        orcamento = self.orcamento_service.get_orcamento_by_versao_id(
            orcamento_versao_id
        )
        if orcamento is None:
            raise ValueError("Orçamento não encontrado para esta versão.")

        pasta = self.resolver_pasta_versao(orcamento_versao_id, criar=True)
        if pasta is None:
            raise ValueError(
                "Defina a 'Pasta base dos Orcamentos' em Configurações → Caminhos."
            )

        num_versao = (
            f"{orcamento.num_orcamento}_"
            f"{export_paths.subpasta_versao(orcamento.numero_versao)}"
        )
        output = pasta / f"Plano_Corte_{num_versao}.pdf"
        gerar_pdf_plano_corte(
            output, grupos=grupos, num_versao=num_versao, kerf=3.0, rotacao=True
        )

        return output

    def exportar_desenhos_3d(
        self, orcamento_versao_id: int, imagens: dict[int, dict[str, bytes]]
    ) -> Path:
        """PDF «Desenhos 3D» na pasta da versão, só com os itens que têm imagens.

        ``imagens`` = id do item -> ``{"fechado": png, "aberto": png}``, tiradas pela
        página do configurador 3D (portas fechadas e abertas). Os itens entram pela
        ordem do orçamento; os que não foram feitos no configurador ficam de fora.
        Levanta ``ValueError`` sem pasta configurada ou sem nenhuma imagem.
        """
        # Só aqui: o Pillow e o reportlab só se carregam quando se pede este PDF.
        from app.services.desenhos_3d_pdf_export import (  # noqa: PLC0415
            PaginaDesenho3D,
            gerar_pdf_desenhos_3d,
        )

        orcamento = self.orcamento_service.get_orcamento_by_versao_id(orcamento_versao_id)
        if orcamento is None:
            raise ValueError("Orçamento não encontrado para esta versão.")
        paginas = []
        itens = OrcamentoItemService(self.session).list_items_by_versao(orcamento_versao_id)
        for numero, item in enumerate(itens, start=1):
            fotos = imagens.get(item.id)
            if not fotos:
                continue
            paginas.append(
                PaginaDesenho3D(
                    numero=numero,
                    codigo=item.codigo or item.item or "",
                    titulo=(item.descricao or "").strip().split("\n")[0].strip(),
                    altura=item.altura,
                    largura=item.largura,
                    profundidade=item.profundidade,
                    quantidade=item.quantidade,
                    fechado=fotos.get("fechado"),
                    aberto=fotos.get("aberto"),
                )
            )
        if not paginas:
            raise ValueError("Não há nenhum desenho 3D para exportar.")

        pasta = self.resolver_pasta_versao(orcamento_versao_id, criar=True)
        if pasta is None:
            raise ValueError(
                "Defina a 'Pasta base dos Orcamentos' em Configurações → Caminhos."
            )
        num_versao = (
            f"{orcamento.num_orcamento}_"
            f"{export_paths.subpasta_versao(orcamento.numero_versao)}"
        )
        return gerar_pdf_desenhos_3d(
            pasta / f"Desenhos_3D_{num_versao}.pdf",
            num_versao=num_versao,
            cliente=(getattr(orcamento, "cliente_nome", "") or "").strip(),
            ref_cliente=(getattr(orcamento, "ref_cliente", "") or "").strip(),
            paginas=paginas,
        )
