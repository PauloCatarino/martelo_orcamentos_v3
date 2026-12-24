"""Consultar e criar placas: juntar os sistemas, sugerir, pedido, ZIP e a janela."""

from __future__ import annotations

import inspect
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import replace
from types import SimpleNamespace
from urllib.parse import unquote

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox

from app.domain import placas_nomes as pn
from app.services import criar_placas_service as svc
from app.ui.dialogs import criar_placas_dialog as dlg

_app = QApplication.instance() or QApplication([])

PASTAS = {
    1: ("Material", 0), 2: ("_LANCA_ENCANTO", 1), 3: ("AGLOMERADO", 2), 4: ("MELAMINAS", 3),
    5: ("19MM", 4), 6: ("08MM", 4), 7: ("Importar", 1), 8: ("_LANCA_ENCANTO", 7),
    9: ("AGLOMERADO", 8), 10: ("19MM_NOMES_MATER_TEMPORARIOS", 5), 11: ("EGGER", 1),
}


def _imos(nome, texto, pasta=5, render="EG_H1180_ST37", **extra) -> dict:
    return {"NAME": nome, "TEXT": texto, "RENDER_PRZ": render, "COST": 20, "CFACTOR": 1.15,
            "CLASS_CUT": "0", "SURF_LOC": 2, "GRAIN": 1, "MATCAT": "Particle board",
            "STHK": "$Espessura_19", "PRODUCER": "Egger", "SDWEIGHT": "650", "PARENT_ID": pasta,
            **extra}


@pytest.fixture
def catalogo() -> svc.Catalogo:
    imos = [
        _imos("AGL_MLM_CARVALH_H1180ST37_19MM", "AGL_MLM_CARVALHO_H1180/ST37_19MM"),
        _imos("AGL_MLM_BRAN_X_19MM", "AGL_MLM_BRANCO_B3768/TF_19MM", render="i_Uni_WHITE", GRAIN=0),
    ]
    woodstore = [
        {"Codigo": "AGL_MLM_CARVALHO_HALIFAX_H1180/ST37_19MM", "Referencia": "FM00448"},
        {"Codigo": "AGL_MLM_PINHO_ALAND_H3430/ST22_19MM", "Referencia": "FM00423",
         "Comprimento": 3660, "Largura": 2100},
        {"Codigo": "AGL_MLM_PINHO_ALAND_H3430/ST22_19MM", "Referencia": "X_RESTO"},
    ]
    phc = [
        {"Ref": "FM00448 ", "Descricao": "AGL MLM CARVALHO HALIFAX H1180/ST37 2800X2070X19",
         "Familia": "FM00000", "Preco_Custo": 23.53},
        {"Ref": "FM00423", "Descricao": "PINHO SEM MEDIDA", "Familia": "FM00000", "Preco_Custo": 15.25},
        {"Ref": "FF00001", "Descricao": "PARAFUSO 19MM", "Familia": "FF00000"},
    ]
    materias = [SimpleNamespace(familia_martelo="PLACAS", familia_original_excel=None,
                                descricao="AGL MLM CARVALHO H1180/ST37  19MM", ref_le="PLC0001",
                                ref_phc=None)]
    return svc.Catalogo(placas=svc.juntar_placas(imos, woodstore, phc, materias), imos=imos,
                        pastas=PASTAS, ultimo_id=500, renders=["EG_H1180_ST10", "EG_H1180_ST37", "i_Uni_WHITE"])


def _dados(**mudar) -> svc.DadosZip:
    base = svc.DadosZip(
        nome="AGL_MLM_PINH_H3430ST22_19MM", descricao_1="AGL_MLM_PINHO_ALAND_H3430/ST22_19MM",
        descricao_2="PINHO ALAND EGGER 19MM", fabricante="EGGER", ref_phc="FM00423",
        cor="EG_H1180_ST37", custo=15.25, comprimento=2800, largura=2070,
        espessura="$Espessura_19", veio=True, pasta=5, categoria="Decor Panel")
    return replace(base, **mudar)


def test_junta_a_mesma_placa_dos_quatro_sistemas(catalogo) -> None:
    assert len(catalogo.placas) == 3
    placa = svc.procurar(catalogo.placas, "h1180%19")[0]
    assert set(placa.em) == set(svc.SISTEMAS)
    assert placa.nome == "AGL_MLM_CARVALHO_HALIFAX_H1180/ST37_19MM"   # manda o Woodstore
    assert (placa.ref_phc, placa.custo, placa.fabricante) == ("FM00448", 23.53, "EGGER")
    assert placa.nome_diferente
    assert placa.medida == (2800, 2070)   # do PHC, por o Woodstore não a ter aqui


def test_phc_ligado_pela_referencia_fm_do_woodstore(catalogo) -> None:
    placa = svc.procurar(catalogo.placas, "h3430")[0]
    assert placa.ref_phc == "FM00423"
    assert not placa.em.get(svc.IMOS)
    assert placa.identificadores(svc.WOODSTORE) == "FM00423"   # o resto não entra


def test_procurar_um_numero_curto_e_a_espessura() -> None:
    placas = svc.juntar_placas([], [{"Codigo": "AGL_MLM_CINZA_L166/SC_30MM"},
                                    {"Codigo": "AGL_MLM_CINZA_L166/SC_16MM"},
                                    {"Codigo": "AGL_MLM_CINZA_L166/SC_08MM"}], [], [])
    assert [p.nome[-4:] for p in svc.procurar(placas, "l166 16")] == ["16MM"]
    assert [p.nome[-4:] for p in svc.procurar(placas, "8%cinza")] == ["08MM"]


def test_iguais_e_parecidas(catalogo) -> None:
    iguais, parecidas = svc.iguais_e_parecidas(catalogo.placas, "AGL_MLM_CARVALHO_H1180/ST37_08MM")
    assert iguais == []
    assert [m for _p, m in parecidas] == ["outra espessura"]
    assert len(svc.iguais_e_parecidas(catalogo.placas, "AGL_MLM_CARVALHO_H1180/ST37_19MM")[0]) == 1


def test_pastas_sem_importar_nem_temporarias(catalogo) -> None:
    nomes = set(svc.pastas_para_criar(catalogo).values())
    assert "AGLOMERADO\\MELAMINAS\\19MM" in nomes
    assert not any("TEMPORARIOS" in n or "Importar" in n or "EGGER" in n for n in nomes)


def test_sugestoes_vem_das_placas_irmas(catalogo) -> None:
    igual = svc.sugerir(catalogo, pn.Placa("AGL", False, "MLM", "CARVALHO", "H1180", "ST10", 19))
    assert (igual.pasta, igual.espessura, igual.veio) == (5, "$Espessura_19", True)
    # Sem nenhuma de 22: a pasta de cima, e o número por não haver variável.
    nova = svc.sugerir(catalogo, pn.Placa("AGL", False, "MLM", "BRANCO", "B3768", "TF", 22))
    assert (nova.pasta, nova.espessura, nova.veio) == (4, "22", False)
    decimal = svc.sugerir(catalogo, pn.Placa("AGL", False, "MLM", "BRANCO", "B1", "", 19.6))
    assert decimal.espessura == "$Espessura_19+0.6"


def test_cor_propria_primeiro_e_parecida_quando_nao_ha(catalogo) -> None:
    propria = svc.sugerir_cores(catalogo, pn.Placa("AGL", False, "MLM", "CARVALHO", "H1180", "ST37", 8))
    assert [r for r, _m in propria][:2] == ["EG_H1180_ST37", "EG_H1180_ST10"]
    parecida = svc.sugerir_cores(catalogo, pn.Placa("AGL", False, "MLM", "BRANCO", "PY0101", "", 19))
    assert parecida == [("i_Uni_WHITE", "parecida (BRANCO)")]


def test_pedido_so_com_o_que_falta(catalogo) -> None:
    codigo = "AGL_MLM_CARVALHO_H1180/ST37_08MM"
    tudo = svc.texto_pedido(codigo, "EGGER", 2800, 2070)
    assert "Descrição: AGL MLM CARVALHO H1180/ST37 2800X2070X8" in tudo
    assert f"Material code: {codigo}" in tudo
    assert "a FM que o PHC der" in tudo
    so_phc = svc.PlacaExistente(None, {svc.PHC: [("FM00999", codigo)]})
    texto = svc.texto_pedido(codigo, "EGGER", 2800, 2070, so_phc)
    assert "PHC: já existe, com a referência FM00999" in texto and "Referência: FM00999" in texto
    completa = svc.procurar(catalogo.placas, "h1180")[0]
    assert svc.texto_pedido(completa.nome, "EGGER", 2800, 2070, completa) == ""


def test_zip_igual_ao_que_o_organizer_aceitou(catalogo, tmp_path) -> None:
    """A estrutura do ficheiro importado com sucesso a 24-12-2026."""
    destino = svc.gravar_zip(_dados(), catalogo, tmp_path)
    with zipfile.ZipFile(destino) as z:
        assert z.namelist() == ["DB/imostransfer.xml"]
        texto = z.read("DB/imostransfer.xml").decode("utf-8")
    assert '<FLD DB="ORDERID" VAL="PINHO%20ALAND%20EGGER%2019MM" TYP="0"></FLD>\r\n' in texto
    assert '<FLD DB="STHK" VAL="$Espessura_19" TYP="0"></FLD>' in texto
    raiz = ET.fromstring(texto)
    assert raiz.attrib == {"Type": "CMS-XMLExport", "ExportVersion": "17.0.2.95"}
    sets = {s.get("TABLE"): {f.get("DB"): unquote(f.get("VAL")) for f in s} for s in raiz.iter("Set")}
    assert set(sets) == {"100", "334"}
    assert sets["100"]["TEXT"] == "AGL_MLM_PINHO_ALAND_H3430/ST22_19MM"
    assert (sets["100"]["THK"], sets["100"]["COST"], len(sets["100"])) == ("0", "15.25", 37)
    assert sets["334"]["MATID"] == sets["100"]["NAME"] and sets["334"]["L"] == "2800"
    assert raiz.find("Folder")[0].get("ID") == "501"   # livre: as placas também têm número
    pastas = [(f.get("VAL"), f.get("TYP"), f.get("PAR")) for f in raiz.find("Folder")]
    assert pastas == [("AGL_MLM_PINH_H3430ST22_19MM", "100", "5"), ("19MM", "1000001", "4"),
                      ("MELAMINAS", "1000001", "3"), ("AGLOMERADO", "1000001", "2"),
                      ("_LANCA_ENCANTO", "1000001", "1"), ("Material", "1000015", "0")]


def test_zip_nunca_escreve_por_cima(catalogo, tmp_path) -> None:
    primeiro = svc.gravar_zip(_dados(), catalogo, tmp_path)
    antes = primeiro.read_bytes()
    segundo = svc.gravar_zip(_dados(custo=99.0), catalogo, tmp_path)
    assert segundo.name == "AGL_MLM_PINH_H3430ST22_19MM_v2.zip"
    assert primeiro.read_bytes() == antes


@pytest.mark.parametrize(("mudar", "erro"), [
    ({"nome": "A" * 31}, "31 caracteres"), ({"cor": "NAO_EXISTE"}, "Cor no iMos"),
    ({"pasta": 0}, "Pasta no Organizer"), ({"largura": 0}, "Medida da chapa"),
    ({"espessura": "$Outra"}, "Espessura no iMos"), ({"descricao_1": "AGL_MLM"}, "falta a espessura"),
])
def test_zip_com_erros_nao_se_grava(catalogo, tmp_path, mudar, erro) -> None:
    with pytest.raises(ValueError, match=erro):
        svc.gravar_zip(_dados(**mudar), catalogo, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_um_sistema_sem_ligacao_nao_tapa_os_outros(monkeypatch) -> None:
    from app.repositories import def_materia_prima_repository as repo
    from app.services import phc_materiais_service, woodstore_service

    def falha(*_a):
        raise RuntimeError("sem rede")

    monkeypatch.setattr(svc, "_config_imos", falha)
    monkeypatch.setattr(phc_materiais_service, "query_phc_materiais", falha)
    monkeypatch.setattr(woodstore_service, "query_woodstore",
                        lambda _s: [{"Codigo": "AGL_MLM_CINZA_L166/SC_16MM", "Referencia": "FM1"}])
    monkeypatch.setattr(repo, "DefMateriaPrimaRepository",
                        lambda _s: SimpleNamespace(list_active=list))
    catalogo = svc.ler_catalogo(None)
    assert set(catalogo.avisos) == {svc.IMOS, svc.PHC}
    assert len(catalogo.placas) == 1


# ---- a janela ---------------------------------------------------------------------


class _SessaoFalsa:
    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False


def _abrir(monkeypatch, catalogo, material="", pode=True) -> dlg.CriarPlacasDialog:
    monkeypatch.setattr(dlg, "SessionLocal", _SessaoFalsa)
    monkeypatch.setattr(dlg, "permissions_for_user",
                        lambda *_a: {dlg.PERMISSAO_CRIAR_PLACAS_IMOS: pode})
    monkeypatch.setattr(dlg.tex, "consola_ix", lambda: None)
    monkeypatch.setattr(dlg.CriarPlacasDialog, "atualizar", lambda self: None)
    janela = dlg.CriarPlacasDialog(material)
    janela._ao_ler(catalogo)
    return janela


def test_janela_placa_que_ja_existe_no_imos(monkeypatch, catalogo) -> None:
    janela = _abrir(monkeypatch, catalogo, "AGL_MLM_CARVALHO_H1180/ST37_19MM")
    assert janela.descricao_1.text() == "AGL_MLM_CARVALHO_HALIFAX_H1180/ST37_19MM"
    assert "Já existe no iMos" in janela.aviso.text()
    assert not janela.zip_button.isEnabled()
    assert not janela.pedido_button.isEnabled()


def test_janela_usa_o_codigo_do_woodstore_e_cria_o_zip(monkeypatch, catalogo, tmp_path) -> None:
    janela = _abrir(monkeypatch, catalogo, "AGL_MLM_PINHO_H3430/ST22_19MM")
    assert janela.descricao_1.text() == "AGL_MLM_PINHO_ALAND_H3430/ST22_19MM"
    assert janela.nome.text() == "AGL_MLM_PINH_H3430ST22_19MM"
    assert (janela.ref_phc.text(), janela.custo.text()) == ("FM00423", "15.25")
    assert janela.pasta.currentText() == "AGLOMERADO\\MELAMINAS\\19MM"
    assert (janela.comprimento.text(), janela.largura.text()) == ("3660", "2100")
    assert janela.zip_button.isEnabled()
    janela.cor_imos.setCurrentIndex(janela.cor_imos.findData("i_Uni_WHITE"))

    gravados = []
    monkeypatch.setattr(svc, "ja_no_imos", lambda *_a: [])
    monkeypatch.setattr(svc, "gravar_zip", lambda d, _c: gravados.append(d) or tmp_path / "x.zip")
    monkeypatch.setattr(QMessageBox, "question", lambda *_a: QMessageBox.StandardButton.No)
    monkeypatch.setattr(QMessageBox, "information", lambda *_a: None)
    janela._criar_zip()
    assert gravados == []
    monkeypatch.setattr(QMessageBox, "question", lambda *_a: QMessageBox.StandardButton.Yes)
    janela._criar_zip()
    assert (gravados[0].ref_phc, gravados[0].cor, gravados[0].pasta) == ("FM00423", "i_Uni_WHITE", 5)


def test_janela_nao_cria_se_entretanto_apareceu_no_imos(monkeypatch, catalogo) -> None:
    janela = _abrir(monkeypatch, catalogo, "AGL_MLM_PINHO_H3430/ST22_19MM")
    janela.cor_imos.setCurrentIndex(0)
    avisos = []
    monkeypatch.setattr(svc, "ja_no_imos", lambda *_a: ["AGL_X (AGL_X)"])
    monkeypatch.setattr(svc, "gravar_zip", lambda *_a: pytest.fail("não podia gravar"))
    monkeypatch.setattr(QMessageBox, "warning", lambda _p, _t, texto: avisos.append(texto))
    janela._criar_zip()
    assert "já existe no iMos" in avisos[0]


def test_janela_placa_nova_e_sem_acesso(monkeypatch, catalogo) -> None:
    janela = _abrir(monkeypatch, catalogo, "AGL_MLM_CINZA_L166/SC_16MM", pode=False)
    assert "Falta também em: PHC, Woodstore" in janela.aviso.text()
    assert janela.fabricante.currentText() == "SONAE"
    assert janela.pedido_button.isEnabled()
    assert "AGL_MLM_CINZA_L166/SC_16MM" in janela._texto_do_pedido()
    assert not janela.zip_button.isEnabled()
    assert "não tem o acesso" in janela.zip_button.toolTip()


def test_sem_woodstore_nao_se_pede_nada(monkeypatch, catalogo) -> None:
    catalogo.avisos[svc.WOODSTORE] = "sem rede"
    janela = _abrir(monkeypatch, catalogo, "AGL_MLM_CINZA_L166/SC_16MM")
    assert not janela.pedido_button.isEnabled()
    assert "Sem ligação a Woodstore" in janela.pedido_button.toolTip()
    assert "Sem resposta de: Woodstore" in janela.status_label.text()


def test_sem_woodstore_nao_se_cria_o_zip(monkeypatch, catalogo) -> None:
    """A U216 foi criada sem o «CREME» que tem no Woodstore, por falta de ligação."""
    catalogo.avisos[svc.WOODSTORE] = "sem rede"
    janela = _abrir(monkeypatch, catalogo, "AGL_MLM_PINHO_H3430/ST22_19MM")
    assert not janela.zip_button.isEnabled()
    assert "Sem ligação ao Woodstore" in janela.aviso.text()
    del catalogo.avisos[svc.WOODSTORE]
    janela._ao_ler(catalogo)
    assert janela.zip_button.isEnabled()


def test_opcoes_nos_menus() -> None:
    from app.ui.dialogs import lista_material_integrada_dialog as lmi_dlg
    from app.ui.pages.producao_page import ProducaoPage

    init = inspect.getsource(ProducaoPage.__init__)
    assert "self.funcoes_menu.addAction(self.criar_placas_action)" in init
    assert "self.criar_placas_action.triggered.connect(self._abrir_criar_placas)" in init
    assert inspect.getsource(lmi_dlg).count("Consultar / criar esta placa…") == 2


def test_pinheiro_tem_veio(catalogo) -> None:
    placa = pn.ler_placa("AGL_MLM_PINHEIRO_M6053/NTL_19MM")
    assert svc.sugerir(catalogo, placa).veio
