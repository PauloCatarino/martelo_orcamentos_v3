"""Application entry point."""

from __future__ import annotations

import sys

# O backend Qt do matplotlib importa dateutil -> six.moves; se isso correr DEPOIS do
# PySide6 ser importado, o hook de "feature" do shiboken rebenta
# ('_SixMetaPathImporter' object has no attribute '_path'). Pré-carregar aqui, antes do
# PySide6, evita o conflito. Opcional: se o matplotlib não existir, os dashboards
# mostram apenas o aviso de fallback.
try:
    import matplotlib
    matplotlib.use("QtAgg")
    import matplotlib.dates  # noqa: F401  -- pré-carrega a cadeia dateutil/six.moves
except Exception:
    pass

from PySide6.QtCore import QCoreApplication, Qt, QTimer
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QProxyStyle,
    QStyle,
    QStyleOptionViewItem,
)

from app.config.logging_config import configure_logging
from app.config.qt_message_handler import instalar_filtro_mensagens_qt
from app.config.versao import VERSAO_APLICACAO
from app.core import diario_bordo
from app.core.session import app_session
from app.db.session import desligar
from app.ui import tema
from app.ui.mensagens_compridas import instalar_mensagens_compridas
from app.ui.registo_avisos import instalar_registo_de_avisos
from app.ui.icones import icone_ficheiro
from app.ui.login_window import LoginWindow
from app.ui.introducao_window import IntroducaoWindow
from app.ui.main_window import MainWindow


class EstiloSelecaoLegivel(QProxyStyle):
    """Força texto branco legível em qualquer célula selecionada."""

    def drawControl(self, element, option, painter, widget=None) -> None:  # noqa: N802
        if (
            element == QStyle.ControlElement.CE_ItemViewItem
            and isinstance(option, QStyleOptionViewItem)
            and (option.state & QStyle.StateFlag.State_Selected)
        ):
            opcao = QStyleOptionViewItem(option)
            branco = QColor("#FFFFFF")
            opcao.palette.setColor(QPalette.ColorRole.HighlightedText, branco)
            opcao.palette.setColor(QPalette.ColorRole.Text, branco)
            super().drawControl(element, opcao, painter, widget)
            return
        super().drawControl(element, option, painter, widget)


def main() -> int:
    """Start the desktop application."""
    configure_logging()
    # Caixa negra: guarda o rasto do que foi feito e apanha os erros que
    # ninguém tratou — sem isto, um erro no PC de um utilizador não deixa rasto.
    diario_bordo.instalar_apanhador_de_erros()
    diario_bordo.registar_arranque(VERSAO_APLICACAO)
    # E os crashes que matam o processo sem mensagem nenhuma (Qt/Python a
    # rebentar por baixo): ficam num ficheiro e passam para o diário a seguir.
    diario_bordo.instalar_registo_de_crash()
    # Arrumar a casa sozinho: o registo guarda um mês e o resto é apagado.
    diario_bordo.limpar_registos_antigos()
    # Silencia o ruído benigno do Qt no terminal (falsos "Could not parse
    # stylesheet" das tabelas/árvores). Tem de correr antes da QApplication.
    instalar_filtro_mensagens_qt()

    # No Windows, associar um AppUserModelID próprio faz a barra de tarefas usar o
    # nosso ícone (e agrupar as janelas sob a app) em vez do ícone genérico do host.
    # Tem de correr antes de qualquer janela aparecer.
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "LancaEncanto.Martelo.Orcamentos.V3"
            )
        except Exception:  # noqa: BLE001 -- cosmético; nunca deve impedir o arranque
            pass

    # O Qt exige isto ANTES da QApplication para o navegador interno (janela
    # «Montar por passos») poder ser carregado só quando é preciso.
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    qt_app = QApplication(sys.argv)
    # Tudo o que o Martelo mostrar ao utilizador passa a ficar no diário.
    instalar_registo_de_avisos(qt_app)
    # Mensagens com muito texto: botões sempre à vista.
    instalar_mensagens_compridas(qt_app)
    # Ícone da aplicação: passa a ser o ícone por omissão de TODAS as janelas e
    # diálogos (barra de título e barra de tarefas). O .exe já tem o ícone do
    # ficheiro; isto trata do ícone em tempo de execução.
    qt_app.setWindowIcon(icone_ficheiro("icon_le.ico"))
    # Estilo que garante texto branco em qualquer célula selecionada (todas as tabelas).
    qt_app.setStyle(EstiloSelecaoLegivel())
    # Cor de seleção do tema via paleta, incluindo quando a tabela perde foco.
    paleta = qt_app.palette()
    realce_fundo = QColor(tema.CASTANHO_ESCURO)
    realce_texto = QColor("#FFFFFF")
    for grupo in (
        QPalette.ColorGroup.Active,
        QPalette.ColorGroup.Inactive,
        QPalette.ColorGroup.Disabled,
    ):
        paleta.setColor(grupo, QPalette.ColorRole.Highlight, realce_fundo)
        paleta.setColor(grupo, QPalette.ColorRole.HighlightedText, realce_texto)
    qt_app.setPalette(paleta)
    # Realce transversal do separador selecionado (R2.11).
    tema.aplicar_aparencia(qt_app, tema.aparencia_guardada())

    # A app nunca trabalha com uma conta vinda de ficheiro: se o .env desta
    # máquina tiver credenciais (a de manutenção, para os scripts de seed), são
    # largadas aqui. A ligação passa a ser a de quem entrar no login.
    desligar()

    introducao_mostrada = False
    # Só ao abrir o Martelo: depois de uma "mudança de utilizador" a janela de
    # login aparece sempre — foi para isso que a pessoa saiu.
    entrar_sozinho = True
    while True:
        login_window = LoginWindow()
        memorizado = entrar_sozinho and login_window.entrar_memorizado()
        entrar_sozinho = False
        if not memorizado and (
            login_window.exec() != QDialog.DialogCode.Accepted
            or login_window.authenticated_user is None
        ):
            app_session.clear_current_user()
            desligar()
            diario_bordo.marcar_saida_normal()
            return 0

        app_session.set_current_user(login_window.authenticated_user)
        from app.services.versoes_postos import aviso_versao, registar_login, revisao_da_base
        registar_login(app_session.current_user.id)
        # Programa e base de versões diferentes: avisa-se, mas não se impede de entrar.
        aviso = aviso_versao(revisao_da_base())
        if aviso:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(None, "Versão do Martelo", aviso)
        diario_bordo.definir_utilizador(
            getattr(login_window.authenticated_user, "username", None)
            or getattr(login_window.authenticated_user, "nome", None)
        )
        diario_bordo.registar_acao(
            "Sessão iniciada", "login memorizado neste PC" if memorizado else ""
        )

        logout_requested = False

        introducao = None
        if not introducao_mostrada:
            introducao_mostrada = True
            introducao = IntroducaoWindow(app_session.current_user.nome)
            introducao.show()
            qt_app.processEvents()

        window = MainWindow(authenticated_user=app_session.current_user)

        def handle_logout() -> None:
            nonlocal logout_requested
            logout_requested = True
            app_session.clear_current_user()
            window.close()

        window.logout_requested.connect(handle_logout)
        if introducao is not None:
            introducao.concluida.connect(window.showMaximized)
            # Pré-carrega o Estado de Produção em segundo plano: a barra de
            # progresso do ecrã inicial anda enquanto consulta o Streamlit e a
            # app só abre quando terminar (já com o separador preenchido). O
            # limite de tempo garante que a app abre na mesma se o Streamlit
            # estiver lento ou indisponível — nunca fica presa.
            window.ponto_situacao_page.iniciar_carregamento_estado_fundo(
                quando_terminar=introducao.marcar_aplicacao_pronta
            )
            QTimer.singleShot(15000, introducao.marcar_aplicacao_pronta)
        else:
            window.showMaximized()

        qt_app.exec()

        if logout_requested:
            # A ligação à base é a da pessoa que sai: fecha-se aqui para quem
            # entrar a seguir abrir a sua, com os seus privilégios.
            desligar()
            diario_bordo.registar_acao("Sessão terminada (mudança de utilizador)")
            continue

        app_session.clear_current_user()
        desligar()
        diario_bordo.registar_acao("Martelo fechado")
        diario_bordo.marcar_saida_normal()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
