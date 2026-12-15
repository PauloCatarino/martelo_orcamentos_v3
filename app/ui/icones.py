"""Icon helpers for UI assets."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QIcon


def _raiz_icons() -> Path:
    """Pasta ``icons`` da raiz, resolvida tanto em dev como no .exe empacotado.

    No executável (PyInstaller) os dados são desempacotados em ``sys._MEIPASS``;
    o .spec copia a pasta para ``<_MEIPASS>/icons``. Em desenvolvimento, é a
    pasta ``icons`` na raiz do projeto (dois níveis acima deste ficheiro).
    """
    base = getattr(sys, "_MEIPASS", None)
    if base:
        candidato = Path(base) / "icons"
        if candidato.exists():
            return candidato
    return Path(__file__).resolve().parents[2] / "icons"


_ICONES_DIR = Path(__file__).parent / "assets" / "icons"
_RAIZ_ICONS = _raiz_icons()


def icone(nome: str) -> QIcon:
    """QIcon from app/ui/assets/icons/<nome>.svg."""
    return QIcon(str(_ICONES_DIR / f"{nome}.svg"))


def icone_ficheiro(nome_ficheiro: str) -> QIcon:
    """QIcon a partir de <raiz>/icons/<nome_ficheiro> (ex.: 'icon_cleaner.ico')."""
    return QIcon(str(_RAIZ_ICONS / nome_ficheiro))


_ICONES_NATIVOS: dict[tuple[str, int], int] = {}  # (ficheiro, tamanho) -> HICON (não se libertam)


def forcar_icone_windows(janela, nome_ficheiro: str = "icon_le.ico") -> bool:
    """Dá o ícone à janela diretamente no Windows, além do que o Qt já faz.

    Numa janela independente que abre ocupada (a Lista Material Integrada lê o iMos e as
    imagens logo ao abrir), a barra de tarefas pode ficar com o ícone genérico. Aqui o ícone
    fica também como o da «classe» das janelas do Martelo, que é o que o Windows usa quando
    a janela não lhe responde a tempo, e a barra de tarefas é avisada outra vez.
    Só no Windows; nunca levanta erro (é cosmético). True = feito."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes  # noqa: PLC0415
        from ctypes import wintypes  # noqa: PLC0415

        u = ctypes.windll.user32
        u.LoadImageW.restype = wintypes.HANDLE
        u.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                                 ctypes.c_int, ctypes.c_int, wintypes.UINT]
        u.SendMessageW.restype = ctypes.c_void_p
        u.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p]
        u.SetClassLongPtrW.restype = ctypes.c_void_p
        u.SetClassLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
        caminho = str(_RAIZ_ICONS / nome_ficheiro)

        def nativo(tamanho: int) -> int:
            chave = (caminho, tamanho)
            if chave not in _ICONES_NATIVOS:
                # IMAGE_ICON = 1, LR_LOADFROMFILE = 0x10
                _ICONES_NATIVOS[chave] = u.LoadImageW(None, caminho, 1, tamanho, tamanho, 0x10) or 0
            return _ICONES_NATIVOS[chave]

        grande = nativo(u.GetSystemMetrics(11) or 32)   # SM_CXICON
        pequeno = nativo(u.GetSystemMetrics(49) or 16)  # SM_CXSMICON
        if not grande or not pequeno:
            return False
        hwnd = int(janela.winId())
        u.SetClassLongPtrW(hwnd, -14, grande)    # GCLP_HICON
        u.SetClassLongPtrW(hwnd, -34, pequeno)   # GCLP_HICONSM
        u.SendMessageW(hwnd, 0x80, 1, grande)    # WM_SETICON, ICON_BIG
        u.SendMessageW(hwnd, 0x80, 0, pequeno)   # WM_SETICON, ICON_SMALL
        return True
    except Exception:  # noqa: BLE001 -- cosmético
        return False


def icone_imagem(nome_ficheiro: str) -> QIcon:
    """QIcon de uma imagem em app/ui/assets/icons (ex.: 'imos_ix.png', o logótipo do iX)."""
    return QIcon(str(_ICONES_DIR / nome_ficheiro))


#: Fundo do ícone na linha selecionada (bege claro do tema).
_FUNDO_ICONE_SELECIONADO = "#F7F2EA"


def icone_menu(nome_ficheiro: str, tamanho: int = 18) -> QIcon:
    """Ícone para a barra lateral, legível também na linha selecionada.

    Os traços dos ícones são castanho-escuro, a mesma cor da linha
    selecionada: aí desapareciam e ficava só uma mancha clara. Na linha
    selecionada o desenho vai sobre um quadradinho bege, como o logótipo do
    iX (que já traz o fundo branco).
    """
    from PySide6.QtCore import QRectF, QSize, Qt
    from PySide6.QtGui import QColor, QPainter, QPixmap

    origem = icone_imagem(nome_ficheiro)
    icone = QIcon()
    for lado in (tamanho, tamanho * 2):  # o dobro, para ecrãs com escala
        normal = origem.pixmap(QSize(lado, lado))
        icone.addPixmap(normal, QIcon.Mode.Normal)
        selecionado = QPixmap(lado, lado)
        selecionado.fill(Qt.GlobalColor.transparent)
        pintor = QPainter(selecionado)
        pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
        pintor.setPen(Qt.PenStyle.NoPen)
        pintor.setBrush(QColor(_FUNDO_ICONE_SELECIONADO))
        pintor.drawRoundedRect(QRectF(0, 0, lado, lado), lado * 0.2, lado * 0.2)
        margem = round(lado * 0.1)
        pintor.drawPixmap(
            margem, margem, origem.pixmap(QSize(lado - 2 * margem, lado - 2 * margem))
        )
        pintor.end()
        icone.addPixmap(selecionado, QIcon.Mode.Selected)
    return icone


#: Que ícone leva um botão, a partir do que está escrito nele.
#:
#: O programa tem quase 400 botões e os nomes repetem-se de página para
#: página — "Novo X", "Editar X", "Atualizar", "Ativar/Desativar". Pôr o ícone
#: à mão em cada um dava trabalho e, pior, dava resultados diferentes conforme
#: quem o fizesse. Assim é o texto que decide, e a mesma ação tem sempre a
#: mesma cara em todo o lado.
#:
#: A ordem CONTA: procura-se de cima para baixo, e a primeira que encaixar no
#: princípio do texto ganha. Por isso "Abrir / Editar Peça" tem de vir antes de
#: "Abrir".
_ICONE_POR_PREFIXO: tuple[tuple[tuple[str, ...], str], ...] = (
    (("voltar", "‹ voltar"), "acao_voltar"),
    (("abrir / editar", "abrir/editar"), "orcamento_editar"),
    (("nova", "novo"), "orcamento_novo"),
    (("configurar 3d", "montar por passos"), "configurar_3d"),
    (("adicionar", "inserir", "criar"), "acao_adicionar"),
    (("editar", "alterar", "renomear"), "orcamento_editar"),
    (("eliminar", "remover", "apagar"), "orcamento_eliminar"),
    (("ativar/desativar", "ativar / desativar", "desativar", "ativar"), "acao_ativar_desativar"),
    (("atualizar", "recarregar", "verificar", "sincronizar", "carregar", "ligar /"), "atualizar"),
    (("guardar", "gravar"), "acao_guardar"),
    (("importar",), "acao_importar"),
    (("exportar",), "acao_exportar"),
    (("limpar",), "acao_limpar"),
    (("pesquisar", "procurar", "selecionar mat"), "orcamento_abrir"),
    (("abrir pasta", "pasta d"), "pasta_abrir"),
    (("abrir",), "orcamento_abrir"),
)


def nome_icone_para_rotulo(rotulo: str | None) -> str | None:
    """Nome do ícone que serve este texto de botão, ou None."""
    texto = " ".join((rotulo or "").strip().lower().split())
    # Alguns rotulos comecam por um simbolo decorativo ("+ Nova...",
    # "✉ Pedir precos...", "▶ Catalogos"): o que interessa e' a palavra.
    texto = texto.lstrip("+✉▶▼◀▲«» ").strip()
    if not texto:
        return None
    for prefixos, nome in _ICONE_POR_PREFIXO:
        if any(texto.startswith(prefixo) for prefixo in prefixos):
            return nome
    return None


def decorar_botoes(*botoes) -> int:
    """Pôr em cada botão o ícone que o seu texto pede; devolve quantos levaram.

    Botões que já tenham um ícone próprio ficam como estão — quem o escolheu à
    mão sabia melhor.
    """
    postos = 0
    for botao in botoes:
        if botao is None or not hasattr(botao, "setIcon"):
            continue
        if not botao.icon().isNull():
            continue
        nome = nome_icone_para_rotulo(botao.text())
        if nome is None:
            continue
        botao.setIcon(icone(nome))
        postos += 1
    return postos


def decorar_barra(layout) -> int:
    """O mesmo, para todos os botões de um layout (a barra de ações da página)."""
    from PySide6.QtWidgets import QPushButton

    botoes = []
    for indice in range(layout.count()):
        widget = layout.itemAt(indice).widget()
        if isinstance(widget, QPushButton):
            botoes.append(widget)
    return decorar_botoes(*botoes)
