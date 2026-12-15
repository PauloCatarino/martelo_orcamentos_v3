"""Lista Material Integrada, 13.ª ronda (o Paulo, 10-12-2026): setas para mudar a ordem das
ferragens, pastas e subpastas nas minhas listas, PDF por artigo (ID a negrito, linha sim /
linha não) e PDF do armazém ao alto, sem a coluna UN."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QInputDialog, QMessageBox  # noqa: E402

from app.services import lista_material_integrada_export as ex  # noqa: E402
from app.services import lista_material_integrada_service as lmi  # noqa: E402

PURCH = [
    {"ID": n, "ARTICLE_ID": f"FF{n:05d}", "TEXT_SHORT": nome, "CONTYPE": 15, "CNT": 1,
     "ASSOCPART": "10", "BOM_FLAG": 1}
    for n, nome in enumerate(("Alfa", "Beta", "Delta", "Gama"), start=1)
]


def _lista() -> dict:
    return {"obra": "OBRA", "ferragens_imos": lmi.agrupar_ferragens(PURCH, [], {"10": "RP_01"})}


def _descricoes(lista, **opcoes) -> list[str]:
    return [g["descricao"] for g in lmi.ferragens_da_lista(lista, **opcoes)]


# ---------------------------------------------------------------------------
# Setas das ferragens
# ---------------------------------------------------------------------------

def test_mover_ferragens_para_cima_e_para_baixo():
    lista = _lista()
    assert _descricoes(lista) == ["Alfa", "Beta", "Delta", "Gama"]
    chave = {g["descricao"]: g["chave"] for g in lmi.ferragens_da_lista(lista)}
    assert lmi.mover_ferragens(lista, [chave["Delta"]], -1)
    assert _descricoes(lista) == ["Alfa", "Delta", "Beta", "Gama"]
    assert lmi.mover_ferragens(lista, [chave["Alfa"]], 1)
    assert _descricoes(lista) == ["Delta", "Alfa", "Beta", "Gama"]
    # No topo já não sobe mais; no fim já não desce mais.
    assert not lmi.mover_ferragens(lista, [chave["Delta"]], -1)
    assert not lmi.mover_ferragens(lista, [chave["Gama"]], 1)
    assert lmi.repor_ordem_ferragens(lista)
    assert _descricoes(lista) == ["Alfa", "Beta", "Delta", "Gama"]


def test_mover_varias_ferragens_em_bloco():
    lista = _lista()
    chave = {g["descricao"]: g["chave"] for g in lmi.ferragens_da_lista(lista)}
    assert lmi.mover_ferragens(lista, [chave["Delta"], chave["Gama"]], -1)
    assert _descricoes(lista) == ["Alfa", "Delta", "Gama", "Beta"]
    assert lmi.mover_ferragens(lista, [chave["Alfa"], chave["Delta"]], 1)
    assert _descricoes(lista) == ["Gama", "Alfa", "Delta", "Beta"]


def test_mover_salta_as_linhas_removidas_e_a_ordem_aguenta_linhas_novas():
    lista = _lista()
    chave = {g["descricao"]: g["chave"] for g in lmi.ferragens_da_lista(lista)}
    lmi.remover_ferragem(lista, chave["Beta"])
    assert _descricoes(lista) == ["Alfa", "Delta", "Gama"]
    assert lmi.mover_ferragens(lista, [chave["Delta"]], -1)    # passa por cima da removida
    assert _descricoes(lista) == ["Delta", "Alfa", "Gama"]
    # Uma ferragem que aparece depois (nova gravação do iMos) entra junto da vizinha de
    # antes na ordem automática, sem desfazer a ordem escolhida.
    novo = dict(PURCH[0], ID=9, ARTICLE_ID="FF00009", TEXT_SHORT="Alfa 2")
    lista["ferragens_imos"] = lmi.agrupar_ferragens(PURCH + [novo], [], {"10": "RP_01"})
    assert _descricoes(lista) == ["Delta", "Alfa", "Alfa 2", "Gama"]


def test_a_ordem_das_ferragens_sai_no_pdf_do_armazem():
    lista = _lista()
    chave = {g["descricao"]: g["chave"] for g in lmi.ferragens_da_lista(lista)}
    lmi.mover_ferragens(lista, [chave["Gama"]], -1)
    secao = ex.linhas_pdf_ferragens(lmi.ferragens_da_lista(lista))[0]
    coluna = secao["cabecalhos"].index("Descrição")
    assert [l[coluna] for l in secao["linhas"]] == ["Alfa", "Beta", "Gama", "Delta"]


# ---------------------------------------------------------------------------
# PDF do armazém: ao alto, sem UN
# ---------------------------------------------------------------------------

def test_pdf_do_armazem_ao_alto_sem_a_coluna_un(tmp_path):
    from pypdf import PdfReader

    lista = _lista()
    lmi.acrescentar_extra(lista, "", "Régua extra", 2)
    descricao = ("Corrediça de extração total com amortecedor e fecho suave para gavetas de "
                 "cozinha com frente interior alta")
    lista["ferragens_imos"][0]["descricao"] = descricao
    secoes = ex.linhas_pdf_ferragens(lmi.ferragens_da_lista(lista))
    for secao in secoes:
        assert "UN" not in secao["cabecalhos"]
        assert len(secao["cabecalhos"]) == len(secao["larguras"]) == len(secao["linhas"][0])
        assert sum(secao["larguras"]) == 200          # A4 ao alto menos as margens (mm)
    destino = ex.pdf_ferragens(tmp_path / "f.pdf", lmi.ferragens_da_lista(lista), lista)
    pagina = PdfReader(str(destino)).pages[0]
    assert float(pagina.mediabox.height) > float(pagina.mediabox.width)   # ao alto
    texto = " ".join(pagina.extract_text().split())
    assert descricao in texto                         # partida em linhas, sem cortar nada


def test_qt_com_unidade_so_escreve_a_unidade_quando_nao_e_un():
    # Desde 15-12-2026 o PDF do armazém já não usa isto (na Qt sai só o valor).
    assert ex._qt_com_unidade({"qt": 3.0, "un": "UN"}) == "3"
    assert ex._qt_com_unidade({"qt": 2.5, "un": "ml"}) == "2.50 ml"
    assert ex._qt_com_unidade({"qt": 4.0, "un": ""}) == "4"


# ---------------------------------------------------------------------------
# PDF por artigo: ID a negrito e maior; linha sim, linha não
# ---------------------------------------------------------------------------

def test_pdf_por_artigo_id_a_negrito_e_linhas_alternadas(tmp_path):
    from pypdf import PdfReader

    assert ex.LETRAS_POR_ARTIGO["ID"] > ex.LETRA_POR_ARTIGO and "ID" in ex.NEGRITO_POR_ARTIGO
    linhas = []
    for i in range(6):
        v = {c: "" for c in lmi.COLUNAS}
        v.update({"Descricao": "Teto falso", "Material": "AGL_19MM", "Comp.": "600", "Larg.": "300",
                  "Esp": "19", "Qt.": "1", "Artigo": "RP_K_01", "NCNO": str(100 + i)})
        linhas.append({"chave": lmi.chave_da_linha([str(100 + i)], v), "v": v})
    lista = lmi.nova_lista("OBRA", linhas)
    destino = ex.pdf_por_artigo(tmp_path / "a.pdf", lista)
    pagina = PdfReader(str(destino)).pages[0]
    letras = {}

    def ver(texto, _cm, _tm, fonte, tamanho):
        if texto.strip():
            letras.setdefault(texto.strip(), (str((fonte or {}).get("/BaseFont", "")),
                                              round(tamanho, 1)))

    pagina.extract_text(visitor_text=ver)
    # 15-12-2026: tudo um ponto acima (era 16 e 12) e os títulos em maiúsculas.
    assert letras["3"] == ("/Helvetica-Bold", 17)     # o ID
    # Só no PDF: a Descrição em maiúsculas; o Material e a lista ficam como estão.
    assert letras["TETO FALSO"] == ("/Helvetica", 13) and "Teto falso" not in letras
    assert letras["DESCRICAO"] == ("/Helvetica-Bold", 13) and "Descricao" not in letras
    assert "AGL_19MM" in letras
    assert lista["linhas"][0]["v"]["Descricao"] == "Teto falso"
    conteudo = pagina.get_contents().get_data().decode("latin-1")
    cinzento = ".937255 .937255 .937255 rg"           # #EFEFEF
    assert conteudo.count(cinzento) == 3              # 6 linhas: a 2.ª, a 4.ª e a 6.ª


# ---------------------------------------------------------------------------
# As minhas listas: pastas e subpastas
# ---------------------------------------------------------------------------

def _dialogo(listas, monkeypatch, respostas):
    from app.ui.widgets import lista_material_ferragens as lf

    QApplication.instance() or QApplication([])
    fila = list(respostas)
    monkeypatch.setattr(QInputDialog, "getText",
                        staticmethod(lambda *_a, **_k: (fila.pop(0), True)))
    monkeypatch.setattr(QInputDialog, "getItem",
                        staticmethod(lambda *_a, **_k: (fila.pop(0), True)))
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *_a, **_k: QMessageBox.StandardButton.Yes))
    return lf.ListasFerragensDialog(listas)


def _arvore(dialogo) -> list[str]:
    resultado = []

    def descer(item, nivel):
        resultado.append("  " * nivel + item.text(0))
        for k in range(item.childCount()):
            descer(item.child(k), nivel + 1)

    for t in range(dialogo.nomes.topLevelItemCount()):
        descer(dialogo.nomes.topLevelItem(t), 0)
    return resultado


def test_minhas_listas_em_pastas_e_subpastas(monkeypatch):
    listas = {"ROUPEIROS": [{"descricao": "Tapa autocolante"}], "ILUMINAÇÃO": []}
    d = _dialogo(listas, monkeypatch, ["Portas de correr", "Calhas", "Portas correr", "LED"])
    assert _arvore(d) == ["ILUMINAÇÃO", "ROUPEIROS"]          # como antes: tudo na raiz
    d.nomes.setCurrentItem(d._item_do_caminho("ROUPEIROS"))
    d._nova_subpasta()                                        # ROUPEIROS/Portas de correr
    assert d._atual == "ROUPEIROS/Portas de correr"
    d._nova_subpasta()                                        # …/Calhas (subpasta da subpasta)
    assert _arvore(d) == ["ILUMINAÇÃO", "ROUPEIROS", "  Portas de correr", "    Calhas"]
    d._mais_linha(copia={"descricao": "Calha U"})
    assert d.listas["ROUPEIROS/Portas de correr/Calhas"] == [{"descricao": "Calha U"}]
    assert d.listas["ROUPEIROS"] == [{"descricao": "Tapa autocolante"}]   # a mãe não muda
    # Renomear a do meio leva as de dentro atrás.
    d.nomes.setCurrentItem(d._item_do_caminho("ROUPEIROS/Portas de correr"))
    d._renomear()
    assert "ROUPEIROS/Portas correr/Calhas" in d.listas
    assert "ROUPEIROS/Portas de correr" not in d.listas
    # Mover para dentro de outra pasta.
    d.nomes.setCurrentItem(d._item_do_caminho("ILUMINAÇÃO"))
    d._nova_subpasta()                                        # ILUMINAÇÃO/LED
    fila_mover = ["ROUPEIROS"]
    monkeypatch.setattr(QInputDialog, "getItem",
                        staticmethod(lambda *_a, **_k: (fila_mover.pop(0), True)))
    d._mover_pasta()
    assert "ROUPEIROS/LED" in d.listas and "ILUMINAÇÃO/LED" not in d.listas
    # Remover uma pasta leva as subpastas.
    d.nomes.setCurrentItem(d._item_do_caminho("ROUPEIROS/Portas correr"))
    d._tirar()
    assert sorted(d.listas) == ["ILUMINAÇÃO", "ROUPEIROS", "ROUPEIROS/LED"]
    d.close()


def test_minhas_listas_subpasta_sem_mae_e_nomes_repetidos(monkeypatch):
    # Uma subpasta gravada sem a mãe (ex.: copiada de um colega): a mãe aparece sozinha.
    d = _dialogo({"COZINHAS/Gavetas": [{"descricao": "Régua"}]}, monkeypatch,
                 ["Gavetas", "a/b"])
    assert _arvore(d) == ["COZINHAS", "  Gavetas"]
    d.nomes.setCurrentItem(d._item_do_caminho("COZINHAS"))
    d._nova_subpasta()                                        # já existe: não duplica
    assert sorted(d.listas) == ["COZINHAS", "COZINHAS/Gavetas"]
    assert d.listas["COZINHAS/Gavetas"] == [{"descricao": "Régua"}]
    d._nova()                                                 # a «/» no nome vira «-»
    assert "a-b" in d.listas
    d.close()


def test_minhas_listas_mover_linhas_para_outra_lista(monkeypatch):
    from PySide6.QtCore import Qt

    listas = {"ILUMINACAO": [{"descricao": f"Transformador {n}"} for n in (24, 36, 60, 100)],
              "ILUMINACAO/TRANSFORMADORES": [], "ROUPEIROS": [{"descricao": "Tapa"}]}
    d = _dialogo(listas, monkeypatch, ["ILUMINACAO/TRANSFORMADORES", "ROUPEIROS"])
    d.nomes.setCurrentItem(d._item_do_caminho("ILUMINACAO"))
    # As marcadas (caixa na Descricao) mandam.
    for r in (0, 2):
        d.tabela.item(r, d.COL_MARCA).setCheckState(Qt.CheckState.Checked)
    assert d._linhas_escolhidas() == [0, 2]
    d._mover_linhas()
    assert [l["descricao"] for l in d.listas["ILUMINACAO"]] == ["Transformador 36",
                                                               "Transformador 100"]
    assert [l["descricao"] for l in d.listas["ILUMINACAO/TRANSFORMADORES"]] == [
        "Transformador 24", "Transformador 60"]
    assert d._atual == "ILUMINACAO" and d.tabela.rowCount() == 2
    assert not d._linhas_marcadas()                # ficam desmarcadas depois de mover
    # Sem marcadas: as escolhidas com o rato.
    d.tabela.setCurrentCell(1, d.COL_MARCA)
    assert d._linhas_escolhidas() == [1]
    d._mover_linhas()
    assert [l["descricao"] for l in d.listas["ROUPEIROS"]] == ["Tapa", "Transformador 100"]
    assert [l["descricao"] for l in d.listas["ILUMINACAO"]] == ["Transformador 36"]
    # As opcoes do botao direito tem icone.
    assert not d._icone_menu("orcamento_eliminar").isNull()
    assert not d._icone_menu("➜").isNull()
    d.close()
