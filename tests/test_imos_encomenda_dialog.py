"""Verificações do diálogo de criação da encomenda no iMos."""

from __future__ import annotations

import inspect
from types import SimpleNamespace

import pytest
from PySide6.QtWidgets import QApplication

from app.services.imos_encomenda_service import CampoImos, PlanoCriacaoImos
from app.services.imos_sql import (
    IMOS_TIPO_ENCOMENDA,
    IMOS_TIPO_PASTA,
    CaminhoImos,
    NivelCaminho,
)
from app.ui.dialogs import imos_encomenda_dialog
from app.ui.dialogs.imos_encomenda_dialog import ImosEncomendaDialog

_app = QApplication.instance() or QApplication([])


class _SessaoFalsa:
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def get(self, _modelo, _id):
        return SimpleNamespace(codigo_processo="26.1260_01_01")


def _plano(
    *,
    cliente_dir_id: int | None = 6641,
    encomenda_dir_id: int | None = None,
    avisos: tuple[str, ...] = (),
    bloqueios: tuple[str, ...] = (),
    nome: str = "1260_01_26_LINHAS_DIREITAS",
    nome_sugerido: str | None = None,
) -> PlanoCriacaoImos:
    return PlanoCriacaoImos(
        caminho=CaminhoImos(
            niveis=(
                NivelCaminho("LANCA_ENCANTO", IMOS_TIPO_PASTA, 180),
                NivelCaminho("ANO_2026", IMOS_TIPO_PASTA, 6624),
                NivelCaminho("LINHAS_DIREITAS", IMOS_TIPO_PASTA, cliente_dir_id),
                NivelCaminho(nome, IMOS_TIPO_ENCOMENDA, encomenda_dir_id),
            )
        ),
        nome_encomenda=nome,
        nome_sugerido=nome_sugerido or nome,
        campos=(
            CampoImos("COMM", "Nº Enc PHC", "Nº Enc PHC", "1260", "1260", 80),
            CampoImos(
                "TEXT_SHORT",
                "Descrição produção",
                "Descrição produção",
                "A" * 255,
                "A" * 400,
                255,
            ),
            CampoImos("ARTICLENO", "Ref. Cliente", "Ref Cliente", "", "", 30),
        ),
        avisos=avisos,
        bloqueios=bloqueios,
        contacto=(
            CampoImos(
                "FIRMA", "Cliente", "Cliente", "LINHAS DIREITAS, LDA", "LINHAS DIREITAS, LDA", 150
            ),
            CampoImos("MOBILE", "Telefone", "Ficha do cliente", "", "", 50),
        ),
    )


def _plano_com_textos() -> PlanoCriacaoImos:
    """Plano com as duas colunas editáveis: uma preenchida, outra vazia."""
    return PlanoCriacaoImos(
        caminho=CaminhoImos(
            niveis=(
                NivelCaminho("LANCA_ENCANTO", IMOS_TIPO_PASTA, 180),
                NivelCaminho("ANO_2026", IMOS_TIPO_PASTA, 6624),
                NivelCaminho("LINHAS_DIREITAS", IMOS_TIPO_PASTA, 6641),
                NivelCaminho("1260_01_26_LD", IMOS_TIPO_ENCOMENDA, None),
            )
        ),
        nome_encomenda="1260_01_26_LD",
        nome_sugerido="1260_01_26_LD",
        campos=(
            CampoImos("COMM", "Nº Enc PHC", "Nº Enc PHC", "1260", "1260", 80),
            CampoImos(
                "TEXT_SHORT",
                "Descrição produção",
                "Descrição produção",
                "roupeiro 4 portas",
                "roupeiro 4 portas",
                255,
            ),
            CampoImos(
                "TEXT_LONG", "Matérias usados", "Matérias usados", "", "", 255
            ),
        ),
        avisos=(),
        bloqueios=(),
    )


@pytest.fixture()
def dialogo(monkeypatch):
    """Constrói o diálogo real, com o iMos e a base substituídos."""

    def _montar(
        plano: PlanoCriacaoImos,
        *,
        escrita_ativa: bool = True,
        com_permissao: bool = True,
        com_ix_cad: bool = True,
        base: str = "base_de_teste",
    ):
        monkeypatch.setattr(
            imos_encomenda_dialog,
            "localizar_instalacao",
            lambda: SimpleNamespace(versao=17) if com_ix_cad else None,
        )
        monkeypatch.setattr(
            imos_encomenda_dialog, "SessionLocal", lambda: _SessaoFalsa()
        )
        monkeypatch.setattr(
            imos_encomenda_dialog, "load_imos_config", lambda _s: {"database": base}
        )
        monkeypatch.setattr(
            imos_encomenda_dialog, "carregar_escrita_ativa", lambda _s: escrita_ativa
        )
        monkeypatch.setattr(
            imos_encomenda_dialog,
            "permissions_for_user",
            lambda *_a, **_k: {
                imos_encomenda_dialog.PERMISSAO_CRIAR_ENCOMENDA_IMOS: com_permissao
            },
        )
        monkeypatch.setattr(
            imos_encomenda_dialog, "preparar", lambda *_a, **_k: plano
        )
        return ImosEncomendaDialog(processo_id=1)

    return _montar


def test_dialogo_constroi_e_preenche_as_tabelas(dialogo) -> None:
    dlg = dialogo(_plano())

    assert dlg.caminho_table.rowCount() == 5
    assert dlg.caminho_table.item(1, 1).text() == "LANCA_ENCANTO"
    assert "já existe (DIR_ID 180)" in dlg.caminho_table.item(1, 2).text()
    assert dlg.caminho_table.item(4, 2).text() == "vai ser criada agora"

    # 3 campos da encomenda + 2 dos dados do cliente
    assert dlg.campos_table.rowCount() == 5
    assert dlg.nome_input.text() == "1260_01_26_LINHAS_DIREITAS"
    assert dlg.contador_label.text() == "26/30"
    assert dlg.criar_button.isEnabled() is True


def test_dialogo_marca_a_pasta_que_falta(dialogo) -> None:
    dlg = dialogo(_plano(cliente_dir_id=None))

    assert dlg.caminho_table.item(3, 2).text() == "vai ser criada (não existe)"


def test_dialogo_mostra_o_campo_cortado_e_o_valor_original_na_dica(dialogo) -> None:
    dlg = dialogo(_plano())

    assert dlg.campos_table.item(1, 3).text() == "cortado de 400 para 255"
    # TEXT_SHORT é editável: a dica junta o valor original e o convite a corrigir.
    dica = dlg.campos_table.item(1, 2).toolTip()
    assert dica.startswith("A" * 400)
    assert "Duplo clique para corrigir" in dica
    assert dlg.campos_table.item(2, 3).text() == "vazio na obra"


def test_dialogo_distingue_os_dados_do_cliente_dos_da_encomenda(dialogo) -> None:
    dlg = dialogo(_plano())

    # As 3 primeiras linhas sao da encomenda; as 2 ultimas do cliente.
    assert dlg.campos_table.item(0, 1).text() == "COMM"
    assert dlg.campos_table.item(3, 1).text() == "FIRMA (dados do cliente)"
    assert dlg.campos_table.item(3, 2).text() == "LINHAS DIREITAS, LDA"
    assert dlg.campos_table.item(4, 1).text() == "MOBILE (dados do cliente)"
    assert dlg.campos_table.item(4, 3).text() == "vazio na obra"


def test_dialogo_bloqueado_desativa_o_botao_criar(dialogo) -> None:
    dlg = dialogo(_plano(bloqueios=("Já existe uma encomenda 'X' nesta pasta.",)))

    assert dlg.criar_button.isEnabled() is False
    assert "Já existe uma encomenda" in dlg.avisos_label.text()
    assert "Resolva os pontos a vermelho" in dlg.status_label.text()


def test_escrita_desligada_desativa_o_botao_mesmo_sem_bloqueios(dialogo) -> None:
    dlg = dialogo(_plano(), escrita_ativa=False)

    assert dlg.criar_button.isEnabled() is False
    assert "imos_escrita_ativa" in dlg.avisos_label.text()
    assert "escrita no iMos está desligada" in dlg.status_label.text()


def test_nome_cortado_explica_qual_era_o_nome_completo(dialogo) -> None:
    dlg = dialogo(
        _plano(
            nome="1260_01_26_VIRGILIO_PEREIRA_LO",
            nome_sugerido="1260_01_26_VIRGILIO_PEREIRA_LOPES",
        )
    )

    assert "1260_01_26_VIRGILIO_PEREIRA_LOPES" in dlg.nome_original_label.text()
    assert "33 caracteres" in dlg.nome_original_label.text()
    assert dlg.contador_label.text() == "30/30"


def test_contador_acompanha_a_edicao_do_nome(dialogo) -> None:
    dlg = dialogo(_plano())

    dlg.nome_input.setText("1260_01_26_LD")

    assert dlg.contador_label.text() == "13/30"


def test_nome_nao_pode_ultrapassar_o_limite_do_imos(dialogo) -> None:
    dlg = dialogo(_plano())

    dlg.nome_input.setText("X" * 60)

    assert len(dlg.nome_input.text()) == 30


def test_dialogo_comeca_sem_nada_criado(dialogo) -> None:
    assert dialogo(_plano()).criada is False


def test_ensaio_ano_teste_foi_removido(dialogo) -> None:
    dlg = dialogo(_plano())

    assert not hasattr(dlg, "ensaio_check")
    assert "ANO_TESTE" not in inspect.getsource(ImosEncomendaDialog)


def test_aviso_ao_atingir_o_limite_de_30_caracteres(dialogo) -> None:
    dlg = dialogo(_plano())

    dlg.nome_input.setText("X" * 30)
    assert "máximo de 30 caracteres" in dlg.nome_limite_label.text()

    dlg.nome_input.setText("X" * 20)
    assert dlg.nome_limite_label.text() == ""


def test_larguras_das_colunas_ficam_guardadas_por_utilizador() -> None:
    source = inspect.getsource(ImosEncomendaDialog)

    assert source.count("ligar_persistencia_larguras(") == 2
    assert "dialog_imos_encomenda_caminho" in source
    assert "dialog_imos_encomenda_campos" in source


def test_so_a_descricao_e_as_materias_sao_editaveis(dialogo) -> None:
    from PySide6.QtCore import Qt

    dlg = dialogo(_plano_com_textos())

    editaveis = [
        dlg.campos_table.item(linha, 2).data(Qt.ItemDataRole.UserRole)
        for linha in range(dlg.campos_table.rowCount())
    ]
    assert editaveis == [None, "TEXT_SHORT", "TEXT_LONG"]

    def _e_editavel(linha: int) -> bool:
        flags = dlg.campos_table.item(linha, 2).flags()
        return bool(flags & Qt.ItemFlag.ItemIsEditable)

    assert _e_editavel(0) is False
    assert _e_editavel(1) is True
    assert _e_editavel(2) is True


def test_editar_a_descricao_guarda_a_correcao_sem_tocar_na_obra(dialogo) -> None:
    dlg = dialogo(_plano_com_textos())

    dlg.campos_table.item(1, 2).setText("ROUPEIRO CORRIGIDO")

    assert dlg._textos == {"TEXT_SHORT": "ROUPEIRO CORRIGIDO"}


def test_texto_editado_grande_demais_avisa_e_corta(dialogo, monkeypatch) -> None:
    avisos: list = []
    monkeypatch.setattr(
        imos_encomenda_dialog.QMessageBox,
        "warning",
        lambda *args, **_k: avisos.append(args[2]),
    )
    dlg = dialogo(_plano_com_textos())

    dlg.campos_table.item(1, 2).setText("Z" * 300)

    assert len(dlg._textos["TEXT_SHORT"]) == 255
    assert avisos and "só aceita 255 caracteres" in avisos[0]


def test_linhas_editaveis_dizem_que_o_sao(dialogo) -> None:
    dlg = dialogo(_plano_com_textos())

    assert dlg.campos_table.item(1, 3).text() == "editável"
    assert dlg.campos_table.item(2, 3).text() == "vazio na obra — pode escrever"
    assert "não é alterada" in dlg.campos_table.item(1, 2).toolTip()


def test_ligacao_imos_tem_interruptor_de_escrita() -> None:
    from app.ui.pages.imos_ligacao_page import ImosLigacaoPage

    source = inspect.getsource(ImosLigacaoPage)
    assert "Permitir que o Martelo crie encomendas no iMos" in source
    assert "KEY_IMOS_ESCRITA_ATIVA" in source
    # Gravar o interruptor é o que cria a definição numa base já existente.
    assert "guardar_valor(" in source
    assert "O iMos não tem desfazer" in source


def test_dialogo_mostra_caminho_nome_e_campos() -> None:
    source = inspect.getsource(ImosEncomendaDialog)

    assert "Onde vai ser criada" in source
    assert "Nome da encomenda" in source
    assert "O que vai ser gravado na encomenda" in source
    assert "já existe (DIR_ID" in source


def test_dialogo_avisa_que_o_imos_nao_tem_desfazer() -> None:
    source = inspect.getsource(ImosEncomendaDialog)

    assert "não tem desfazer" in source
    assert "O iMos não tem desfazer." in source


def test_botao_criar_nasce_desativado_e_confirma_antes_de_gravar() -> None:
    source = inspect.getsource(ImosEncomendaDialog)

    assert "self.criar_button.setEnabled(False)" in source
    assert "QMessageBox.question" in source
    assert "StandardButton.No," in source  # a resposta pré-selecionada é Não


def test_criar_recalcula_o_plano_antes_de_escrever() -> None:
    """O nome pode ter sido editado: o plano tem de ser refeito antes de gravar."""
    source = inspect.getsource(ImosEncomendaDialog._criar)

    assert source.index("self._recarregar()") < source.index("QMessageBox.question")
    assert "if not plano.pode_criar or not self._escrita_ativa:" in source


def test_dialogo_respeita_o_interruptor_de_escrita() -> None:
    source = inspect.getsource(ImosEncomendaDialog)

    assert "carregar_escrita_ativa" in source
    assert "KEY_IMOS_ESCRITA_ATIVA" in source
    assert (
        "plano.pode_criar and self._escrita_ativa and self._pode_criar" in source
    )


def test_sem_permissao_nao_deixa_criar(dialogo) -> None:
    dlg = dialogo(_plano(), com_permissao=False)

    assert dlg.criar_button.isEnabled() is False
    assert "Não tem permissão" in dlg.avisos_label.text()
    assert "Utilizadores e acessos" in dlg.avisos_label.text()
    assert "Não tem permissão" in dlg.status_label.text()


def test_com_permissao_e_escrita_ligada_deixa_criar(dialogo) -> None:
    dlg = dialogo(_plano(), com_permissao=True, escrita_ativa=True)

    assert dlg.criar_button.isEnabled() is True


def test_criar_verifica_a_permissao_mesmo_com_o_botao_ativo(dialogo, monkeypatch) -> None:
    """A permissão pode ter mudado desde que o diálogo abriu."""
    avisos: list = []
    monkeypatch.setattr(
        imos_encomenda_dialog.QMessageBox,
        "warning",
        lambda *args, **_k: avisos.append(args[2]),
    )
    dlg = dialogo(_plano(), com_permissao=False)

    dlg._criar()

    assert avisos and "Não tem permissão" in avisos[0]
    assert dlg.criada is False


# --------------------------------------------------------------------------
# «Abrir no iX CAD e gravar» (fase E3)
# --------------------------------------------------------------------------


def test_opcao_de_abrir_e_gravar_vem_marcada_com_o_ix_cad_instalado(dialogo) -> None:
    dlg = dialogo(_plano())

    assert dlg.abrir_ix_cad_check.isEnabled() and dlg.abrir_ix_cad_check.isChecked()
    assert "IMOS.dwt" in dlg.abrir_ix_cad_check.toolTip()
    assert "Organizer" in dlg.abrir_ix_cad_check.toolTip()


def test_sem_ix_cad_neste_pc_a_opcao_fica_desligada_e_explica(dialogo) -> None:
    dlg = dialogo(_plano(), com_ix_cad=False)

    assert not dlg.abrir_ix_cad_check.isEnabled()
    assert not dlg.abrir_ix_cad_check.isChecked()
    assert "não está instalado" in dlg.abrir_ix_cad_check.toolTip()


def _criar_com_sucesso(dlg, monkeypatch) -> list[str]:
    from app.services.imos_escrita import NoCriado

    informacoes: list[str] = []
    monkeypatch.setattr(
        imos_encomenda_dialog.QMessageBox,
        "question",
        lambda *_a, **_k: imos_encomenda_dialog.QMessageBox.StandardButton.Yes,
    )
    monkeypatch.setattr(
        imos_encomenda_dialog.QMessageBox,
        "information",
        lambda *args, **_k: informacoes.append(args[2]),
    )
    monkeypatch.setattr(
        imos_encomenda_dialog,
        "executar",
        lambda *_a, **_k: [
            NoCriado(
                nome="1260_01_26_LINHAS_DIREITAS", tipo=IMOS_TIPO_ENCOMENDA,
                dir_id=7797, proadmin_id=7774, parent_dir_id=6641, favoritos=891,
            )
        ],
    )
    dlg._criar()
    return informacoes


def test_criar_com_a_opcao_marcada_fecha_e_pede_para_abrir(dialogo, monkeypatch) -> None:
    dlg = dialogo(_plano())

    informacoes = _criar_com_sucesso(dlg, monkeypatch)

    assert dlg.criada and dlg.abrir_a_seguir
    assert dlg.encomenda_criada is not None
    assert (dlg.encomenda_criada.nome, dlg.encomenda_criada.dir_id) == (
        "1260_01_26_LINHAS_DIREITAS",
        7797,
    )
    assert dlg.result() == imos_encomenda_dialog.QDialog.DialogCode.Accepted
    assert "abre a obra no iX CAD e grava-a" in informacoes[0]


def test_criar_com_a_opcao_desmarcada_fica_como_antes(dialogo, monkeypatch) -> None:
    dlg = dialogo(_plano())
    dlg.abrir_ix_cad_check.setChecked(False)

    informacoes = _criar_com_sucesso(dlg, monkeypatch)

    assert dlg.criada and not dlg.abrir_a_seguir
    assert dlg.result() != imos_encomenda_dialog.QDialog.DialogCode.Accepted
    assert "iX CAD" not in informacoes[0]


def test_mensagem_final_diz_quem_criou_e_que_ficou_registado() -> None:
    source = inspect.getsource(ImosEncomendaDialog._criar)

    assert "por_quem" in source
    assert "Ficou registado na base de dados do Martelo quem criou e " in source


def test_contador_do_nome_usa_o_limite_do_imos() -> None:
    source = inspect.getsource(ImosEncomendaDialog)

    assert "setMaxLength(IMOS_NOME_MAX)" in source
    assert 'f"{usados}/{IMOS_NOME_MAX}"' in source


def test_enter_nao_dispara_a_criacao() -> None:
    assert "keyPressEvent" in inspect.getsource(ImosEncomendaDialog)


def test_producao_liga_a_acao_ao_menu_funcoes() -> None:
    from app.ui.pages.producao_page import ProducaoPage

    source = inspect.getsource(ProducaoPage)
    assert "Criar Encomenda IMOS…" in source
    assert "self.funcoes_menu.addAction(self.criar_encomenda_imos_action)" in source
    assert "_abrir_criar_encomenda_imos" in source


def test_producao_exige_obra_selecionada() -> None:
    from app.ui.pages.producao_page import ProducaoPage

    source = inspect.getsource(ProducaoPage._abrir_criar_encomenda_imos)
    assert "Selecione uma obra" in source
    assert "processo_id=processo.id" in source


def test_dialogo_mostra_a_encomenda_ja_criada_sem_vermelho() -> None:
    """A informação de "já criada" não pode sair no bloco vermelho dos erros."""
    import inspect

    from app.ui.dialogs.imos_encomenda_dialog import ImosEncomendaDialog

    fonte = inspect.getsource(ImosEncomendaDialog._render_avisos)

    # A frase informativa vem do plano e aparece antes dos bloqueios.
    assert "ja_criada_com_este_nome" in fonte
    assert "texto_ja_criada" in fonte
    assert fonte.index("plano.ja_criada_com_este_nome") < fonte.index("plano.bloqueios")

    # O vermelho continua reservado aos bloqueios e à falta de permissão.
    assert "if plano.bloqueios or not self._pode_criar" in fonte


def test_resumo_final_diz_os_favoritos_copiados_so_na_encomenda() -> None:
    from app.services.imos_escrita import NoCriado

    pasta = NoCriado(
        nome="JF_VIVA", tipo=IMOS_TIPO_PASTA, dir_id=6626, proadmin_id=6600,
        parent_dir_id=180,
    )
    encomenda = NoCriado(
        nome="1804_01_26_JF_VIVA", tipo=IMOS_TIPO_ENCOMENDA, dir_id=7788,
        proadmin_id=7765, parent_dir_id=6626, favoritos=891,
    )

    assert "favoritos" not in imos_encomenda_dialog._linha_criado(pasta)
    linha = imos_encomenda_dialog._linha_criado(encomenda)
    assert linha.startswith("• 1804_01_26_JF_VIVA — DIR_ID 7788, PROADMIN 7765")
    assert "891 favoritos do Article Designer copiados" in linha


# --------------------------------------------------------------------------
# Base de dados onde a encomenda vai ser criada, e altura da janela
# --------------------------------------------------------------------------


def _linha_base(dlg) -> list[str]:
    return [dlg.caminho_table.item(0, coluna).text() for coluna in range(3)]


@pytest.mark.parametrize("base", ["imos_LE", "imos_LE2"])
def test_primeira_linha_diz_a_base_da_ligacao(dialogo, base) -> None:
    dlg = dialogo(_plano(), base=base)

    assert _linha_base(dlg) == ["Base de dados", base, "ligação confirmada"]


def test_plano_que_nao_foi_ao_imos_nao_diz_ligacao_confirmada(dialogo) -> None:
    plano = PlanoCriacaoImos(
        caminho=CaminhoImos(niveis=()), nome_encomenda="", nome_sugerido="",
        campos=(), avisos=(), bloqueios=("Falta o cliente.",),
    )

    assert _linha_base(dialogo(plano))[2] == "ainda não verificada"


def test_ligacao_falhada_e_verificar_de_novo(dialogo, monkeypatch) -> None:
    dlg = dialogo(_plano(), base="imos_LE2")
    certo = imos_encomenda_dialog.preparar

    def _falhar(*_a, **_k):
        raise RuntimeError("sem rede")

    monkeypatch.setattr(imos_encomenda_dialog, "preparar", _falhar)
    dlg.recarregar_button.click()

    assert dlg.caminho_table.rowCount() == 1
    assert _linha_base(dlg)[1] == "imos_LE2"
    assert _linha_base(dlg)[2] == "não confirmada"
    assert not dlg.criar_button.isEnabled()

    # A ligação volta, já configurada para a outra base.
    monkeypatch.setattr(imos_encomenda_dialog, "preparar", certo)
    monkeypatch.setattr(
        imos_encomenda_dialog, "load_imos_config", lambda _s: {"database": "imos_LE"}
    )
    dlg.recarregar_button.click()

    assert dlg.caminho_table.rowCount() == 5
    assert _linha_base(dlg)[1:] == ["imos_LE", "ligação confirmada"]
    assert dlg.criar_button.isEnabled()


def test_falha_ao_abrir_e_verificar_de_novo_sugere_o_nome(dialogo, monkeypatch) -> None:
    dlg = dialogo(_plano())
    dlg._plano = None
    dlg.nome_input.clear()
    nomes: list = []
    monkeypatch.setattr(
        imos_encomenda_dialog,
        "preparar",
        lambda *_a, **k: nomes.append(k["nome_encomenda"]) or _plano(),
    )

    dlg.recarregar_button.click()

    assert nomes == [None]  # None = usar o nome sugerido
    assert dlg.nome_input.text() == "1260_01_26_LINHAS_DIREITAS"


def test_grava_na_base_mostrada_mesmo_que_a_definicao_mude(dialogo, monkeypatch) -> None:
    """A definição pode mudar (noutro PC) enquanto se confirma a criação."""
    dlg = dialogo(_plano(), base="imos_LE2")
    perguntas: list[str] = []
    usadas: list[str] = []

    def _confirmar(*args, **_k):
        perguntas.append(args[2])
        monkeypatch.setattr(
            imos_encomenda_dialog, "load_imos_config", lambda _s: {"database": "imos_LE"}
        )
        return imos_encomenda_dialog.QMessageBox.StandardButton.Yes

    monkeypatch.setattr(imos_encomenda_dialog.QMessageBox, "question", _confirmar)
    monkeypatch.setattr(
        imos_encomenda_dialog.QMessageBox, "information", lambda *_a, **_k: None
    )
    monkeypatch.setattr(
        imos_encomenda_dialog,
        "executar",
        lambda _s, cfg, *_a, **_k: usadas.append(cfg["database"]) or [],
    )

    dlg._criar()

    assert "Base de dados: imos_LE2" in perguntas[0]
    assert usadas == ["imos_LE2"]


def test_num_ecra_baixo_os_botoes_continuam_a_ver_se(dialogo) -> None:
    # Portátil 1366x768 a 125%: sobram perto de 1090 x 540.
    dlg = dialogo(_plano(avisos=tuple(f"Aviso {n}" for n in range(6))))
    dlg.resize(960, 500)
    dlg.show()
    for _ in range(5):  # a tabela acerta a altura em mais do que uma passagem
        _app.processEvents()

    assert dlg.height() == 500
    for botao in (dlg.recarregar_button, dlg.criar_button, dlg.fechar_button):
        assert dlg.rect().contains(botao.geometry())
    assert not dlg.caminho_table.verticalScrollBar().isVisible()
    dlg.close()
