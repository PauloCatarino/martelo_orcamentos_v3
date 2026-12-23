"""Aviso diário: obras minhas já arquivadas com a Lista Material Integrada por fechar.

Quando a obra é produzida e entregue, passa a «Arquivado». É então que o custo real se
fecha: os tempos de produção estão no Streamlit e os preços das placas e ferragens novas
já entraram no PHC/WoodStore (o Paulo, 05-12-2026).

À noite o Martelo está fechado, por isso a procura faz-se de manhã: dias úteis, a partir
das 09h00, uma vez por dia por pessoa, numa thread (as listas estão no servidor). A
caixa só diz quais são as obras; quem abre a lista na Produção é que revê os tempos e
os preços e decide quando fechar. Nada é gravado aqui.
"""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QObject, QThread, QTimer, Signal, Slot
from PySide6.QtWidgets import QApplication, QMessageBox, QWidget

from app.core import diario_bordo
from app.db.session import SessionLocal
from app.domain import agenda_diaria_phc
from app.services import lista_material_arquivadas_service as arquivadas
from app.services.user_pref_service import UserPrefService
from app.ui.helpers.relogios import chamar_daqui_a

#: Chave (por utilizador) com a data da última procura já feita.
CHAVE_ULTIMA_VERIFICACAO = "listas_arquivadas_ultima_verificacao"

#: O relógio que dá pelas 09h00 num Martelo aberto desde a véspera.
INTERVALO_RELOGIO_MS = 10 * 60 * 1000

#: Depois dos avisos do PHC (60 s), para não irem todos ao mesmo tempo no arranque.
ATRASO_ARRANQUE_MS = 120 * 1000

TITULO = "Martelo — listas de obras arquivadas por fechar"

#: Quantas obras se escrevem na caixa (as outras ficam contadas).
MAXIMO_NA_CAIXA = 12


def texto_do_aviso(listas: list[arquivadas.ListaPorFechar]) -> str:
    estados = {"por": "custo por rever", "curso": "custo em revisão", "feita": "custo revisto"}
    linhas = [f"• {l.obra}" + (f" ({l.cliente})" if l.cliente else "")
              + f" — {estados.get(l.custo, l.custo)}" for l in listas[:MAXIMO_NA_CAIXA]]
    if len(listas) > MAXIMO_NA_CAIXA:
        linhas.append(f"• … e mais {len(listas) - MAXIMO_NA_CAIXA}.")
    return (
        "Sou o aviso diário da Lista Material Integrada (dias úteis, às 9h00).\n\n"
        f"Estas {len(listas)} obra(s) suas já foram produzidas e entregues (Arquivado), mas "
        "a lista ainda não foi fechada:\n\n" + "\n".join(linhas)
        + "\n\nAbra cada uma em Produção ▸ Lista Material Integrada: os tempos do Streamlit e "
        "os preços de hoje (PHC, WoodStore e Matérias-Primas) são revistos sozinhos. Confira "
        "o «Custo da obra», compare com o orçamento e, no fim, «Fechar a lista».")


class _TrabalhoListas(QObject):
    """Vive na thread de trabalho: lê a base e as listas no servidor."""

    verificado = Signal(object)  # list[ListaPorFechar]
    falhou = Signal(str)

    def __init__(self, responsavel: str = "") -> None:
        super().__init__()
        self._responsavel = responsavel

    @Slot()
    def verificar(self) -> None:
        try:
            with SessionLocal() as session:
                listas = arquivadas.procurar(session, self._responsavel)
        except Exception as erro:  # noqa: BLE001 - base/rede são externas
            self.falhou.emit(str(erro))
            return
        self.verificado.emit(listas)


class VerificadorListasArquivadas(QObject):
    """Agenda a procura diária e mostra a caixa quando há listas por fechar."""

    pedir_verificacao = Signal()

    def __init__(
        self,
        parent: QObject | None = None,
        *,
        user_id: int | None = None,
        responsavel: str = "",
        ativo: bool = True,
    ) -> None:
        super().__init__(parent)
        self._user_id = user_id
        self._responsavel = (responsavel or "").strip()
        self._ativo = ativo
        self._a_trabalhar = False

        self._thread = QThread(self)
        self._trabalho = _TrabalhoListas(self._responsavel)
        self._trabalho.moveToThread(self._thread)
        self.pedir_verificacao.connect(self._trabalho.verificar)
        self._trabalho.verificado.connect(self._on_verificado)
        self._trabalho.falhou.connect(self._on_falhou)
        self._thread.start()

        aplicacao = QApplication.instance()
        if aplicacao is not None:
            aplicacao.aboutToQuit.connect(self.parar)

        self._relogio = QTimer(self)
        self._relogio.setInterval(INTERVALO_RELOGIO_MS)
        self._relogio.timeout.connect(self.verificar_se_e_hora)
        if self._ativo:
            self._relogio.start()
            chamar_daqui_a(self, ATRASO_ARRANQUE_MS, self.verificar_se_e_hora)

    @Slot()
    def verificar_se_e_hora(self) -> None:
        if not self._ativo or self._a_trabalhar or self._user_id is None:
            return
        hoje = datetime.now()
        if not agenda_diaria_phc.deve_verificar(hoje, self._ultima_verificacao()):
            return
        # O dia fica já marcado: uma falha não volta a aparecer de dez em dez minutos.
        self._guardar_verificacao(hoje.date())
        self._a_trabalhar = True
        diario_bordo.registar_acao("Procura diária de listas de obras arquivadas por fechar")
        self.pedir_verificacao.emit()

    def _ultima_verificacao(self):
        try:
            with SessionLocal() as session:
                valor = UserPrefService(session).obter_valor(
                    self._user_id, CHAVE_ULTIMA_VERIFICACAO)
        except Exception:  # noqa: BLE001
            return None
        return agenda_diaria_phc.ler_data(valor)

    def _guardar_verificacao(self, dia) -> None:
        try:
            with SessionLocal() as session:
                UserPrefService(session).guardar_valor(
                    self._user_id, CHAVE_ULTIMA_VERIFICACAO, agenda_diaria_phc.escrever_data(dia))
        except Exception:  # noqa: BLE001
            pass

    @Slot(object)
    def _on_verificado(self, listas: list) -> None:
        self._a_trabalhar = False
        if not listas:
            return  # nada por fechar: o utilizador nem dá por isto
        caixa = QMessageBox(self._janela())
        caixa.setIcon(QMessageBox.Icon.Information)
        caixa.setWindowTitle(TITULO)
        caixa.setText(texto_do_aviso(listas))
        ok = caixa.addButton("Entendido, vejo hoje", QMessageBox.ButtonRole.AcceptRole)
        ok.setToolTip("Fecha o aviso. Amanhã às 9h00 volto a mostrar as que faltarem.")
        caixa.exec()

    @Slot(str)
    def _on_falhou(self, erro: str) -> None:
        self._a_trabalhar = False
        diario_bordo.registar_erro(f"Procura diária de listas arquivadas falhou: {erro}")

    def _janela(self) -> QWidget | None:
        pai = self.parent()
        return pai if isinstance(pai, QWidget) else None

    @Slot()
    def parar(self) -> None:
        self._ativo = False
        self._relogio.stop()
        if self._thread.isRunning():
            self._thread.quit()
            self._thread.wait(3000)
