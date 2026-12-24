"""Lista Material Integrada: orla numa aresta cortada em ângulo (o Paulo, 24-12-2026)."""

from __future__ import annotations

import json
import os
from datetime import datetime

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox  # noqa: E402

from app.services import lista_corte_imos_base_service as base  # noqa: E402
from app.services import lista_material_integrada_service as lmi  # noqa: E402


def _aresta(numero, esp=0.4, angulo=0.0, fim=None, perfil="PVC_LINHO_04mm", pid=1, tipo="O"):
    return {"ID": str(pid), "PRFNO": numero, "PRFNAME": "PVC_0.4_LINHO" if esp else "",
            "PRFID": perfil, "PRFB": "1", "PRFLEN": 600, "PTYPE": tipo, "PRFTHK": esp,
            "STARTANGLE": angulo, "ENDANGLE": angulo if fim is None else fim}


def _peca(pid=1, ncno="10348", kms="LT_2101", ispec=0, cnt=1, comp=599.67):
    return {"ID": str(pid), "CNT": cnt, "NAME1": "Lateral", "MATID": "AGL", "MATNAME": "AGL_19MM",
            "MATGRID": 0, "CLENG": comp, "CWIDTH": 720, "CTHK": 19.2, "INFO1": "",
            "PARTPOSSTR": "RP_01.1", "ISPEC": ispec, "MPE_TYPE": 0, "PARENT_ID": 0,
            "NCNO": ncno, "KMS": kms}


ESQUADRIA = [_aresta(1, 1), _aresta(2, 0.4, -45), _aresta(3, 0), _aresta(4, 0.4, -45)]


def _dados(pecas=None, orlas=None):
    return base.DadosObraImos(
        nome="OBRA", cabecalho={"ARTICLENO": "1", "CLIENT": "C"}, grupos=[], artigos=[],
        pecas=pecas or [_peca()], orlas=ESQUADRIA if orlas is None else orlas, programas=[],
        ultima_gravacao=datetime(2026, 12, 24, 12, 0))


def _avisos(dados=None):
    dados = dados or _dados()
    return lmi.avisos_sutado(base.montar_lista(dados), dados)


def _lista(dados=None):
    dados = dados or _dados()
    return lmi.nova_lista("OBRA", lmi.linhas_do_imos(base.montar_lista(dados)))


# ---- a regra --------------------------------------------------------------------------

def test_esquadria_com_orla_avisa_com_a_medida_do_caso_real():
    [aviso] = _avisos()
    assert (aviso["ncno"], aviso["definicao"], aviso["sugestao"]) == ("10348", "LT_2101", "LT_2000")
    assert [l["numero"] for l in aviso["lados"]] == [2, 4]
    assert lmi.texto_falta_sutado(aviso) == "Comp 0,33 mm"      # 600 passou a 599,67
    assert lmi.texto_lados_sutado(aviso) == "BAIXO: PVC_0.4_LINHO a 45°; CIMA: PVC_0.4_LINHO a 45°"


def test_angulo_sem_orla_ou_orla_a_direito_nao_avisa():
    assert _avisos(_dados(orlas=[_aresta(1, 1), _aresta(2, 0, -45), _aresta(4, 0, -45)])) == []


@pytest.mark.parametrize("inicio, fim, avisa", [
    (10, 10, True), (0.5, 0.5, True), (0, 35.26, True), (35.26, 0, True), (0.05, 0, False),
])
def test_qualquer_angulo_avisa_menos_o_arredondamento(inicio, fim, avisa):
    assert bool(base.lados_sutados([_aresta(2, 0.4, inicio, fim)])) is avisa


@pytest.mark.parametrize("perfil, esp, avisa", [
    ("FRESAR_RECORTES_VARADO", 0.1, False),
    ("FRESAR_REC_VARADO_com_Orla_1mm", 1, True),   # recorte com orla verdadeira
])
def test_perfil_de_maquinacao_so_avisa_se_levar_orla(perfil, esp, avisa):
    assert bool(base.lados_sutados([_aresta(2, esp, 45, perfil=perfil)])) is avisa


def test_perfil_interior_nao_avisa():
    assert base.lados_sutados([_aresta(2, 0.4, 45, tipo="I")]) == []


@pytest.mark.parametrize("definicao, numeros, esperado", [
    ("LT_2101", [2, 4], "LT_2000"), ("LD_LT_2101", [2, 4], "LD_LT_2000"),
    ("LT_2101", [2], "LT_2001"), ("LT_2101", [3], ""), ("LT_2101", [5], ""),
    ("MP_PERFIL_18x18", [2], ""), ("PD_3_D_3333", [2], ""), ("", [2], ""),
])
def test_nome_da_definicao_sem_orla(definicao, numeros, esperado):
    assert base.definicao_sem_orla(definicao, [{"numero": n} for n in numeros]) == esperado


def test_definicoes_existentes_so_faz_select():
    sqls = []

    def executar(_cfg, sql):
        sqls.append(sql)
        return [{"NAME": "LT_2000"}]

    assert base.definicoes_existentes({}, ["LT_2000", "LT_2001", ""], executar=executar) == {"LT_2000"}
    assert sqls == ["SELECT NAME FROM KMS WHERE NAME IN (N'LT_2000', N'LT_2001')"]
    assert base.definicoes_existentes({}, [""], executar=executar) == set() and len(sqls) == 1


# ---- a decisão peça a peça --------------------------------------------------------------

def test_ignorada_nao_volta_a_nao_ser_que_mude():
    lista = _lista()
    lmi.ignorar_sutados(lista, _avisos())
    lista = json.loads(json.dumps(lista))                        # como depois de gravar e abrir
    assert lmi.sutados_por_decidir(lista, _avisos()) == []
    assert lista["sutados_ignorados"][0]["quem"] and lista["sutados_ignorados"][0]["quando"]
    outra_orla = [dict(a, PRFTHK=1.0, PRFNAME="PVC_1.0_LINHO") for a in ESQUADRIA]
    outro_angulo = [dict(a, STARTANGLE=a["STARTANGLE"] / 2) for a in ESQUADRIA]
    for dados in (_dados([_peca(kms="LT_2202")]), _dados(orlas=outra_orla),
                  _dados(orlas=outro_angulo), _dados([_peca(ncno="10999")])):
        assert len(lmi.sutados_por_decidir(lista, _avisos(dados))) == 1


def test_revisor_mostra_sempre_como_aviso_mesmo_ignorada():
    lista = _lista()
    lista["avisos_sutado"] = _avisos()
    [aviso] = [a for a in lmi.rever(lista) if a.regra == "sutado"]
    assert aviso.gravidade == lmi.AVISO and aviso.id_linha == 1
    assert "tolerável" in aviso.texto and "LT_2000" in aviso.texto and "Ignorada" not in aviso.texto
    lmi.ignorar_sutados(lista, lista["avisos_sutado"])
    [aviso] = [a for a in lmi.rever(lista) if a.regra == "sutado"]
    assert aviso.gravidade == lmi.AVISO and "Ignorada por" in aviso.texto


def test_peca_eliminada_nao_avisa_mas_a_agrupada_sim():
    for motivo, avisa in (("", False), ("agrupada na linha 1", True)):
        lista = _lista()
        lmi.eliminar_linhas(lista, [1], motivo=motivo)
        assert bool(lmi.sutados_por_decidir(lista, _avisos())) is avisa


def test_lista_antiga_sem_os_campos_novos():
    lista = _lista()
    assert "avisos_sutado" not in lista and "sutados_ignorados" not in lista
    assert not [a for a in lmi.rever(lmi.migrar(lista)) if a.regra == "sutado"]


# ---- a janela ---------------------------------------------------------------------------

@pytest.fixture()
def abrir(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])
    from app.ui.dialogs import lista_material_integrada_dialog as mod

    estado = {"dados": _dados(), "existem": {"LT_2000"}, "resposta": "ignorar", "perguntas": []}
    monkeypatch.setattr(mod.base_imos, "ler_obra", lambda *_a, **_k: estado["dados"])
    monkeypatch.setattr(mod.base_imos, "avisos_maquinas_cam", lambda *_a, **_k: [])
    monkeypatch.setattr(mod.base_imos, "definicoes_existentes", lambda *_a, **_k: estado["existem"])
    monkeypatch.setattr(lmi, "ler_ferragens_imos", lambda *_a: ([], []))
    monkeypatch.setattr(lmi, "ler_artigo_de_topo", lambda *_a: {})
    monkeypatch.setattr(QMessageBox, "information", staticmethod(lambda *_a, **_k: None))
    monkeypatch.setattr(QMessageBox, "question", staticmethod(
        lambda *_a, **_k: QMessageBox.StandardButton.Yes))
    D = mod.ListaMaterialIntegradaDialog
    for nome in ("_carregar_streamlit", "_carregar_ordem", "_carregar_materiais",
                 "_depois_de_importar"):
        monkeypatch.setattr(D, nome, lambda self, *_a, **_k: None)

    def perguntar(janela):
        estado["perguntas"].append(janela._avisos)
        return (QDialog.DialogCode.Accepted if estado["resposta"] == "ignorar"
                else QDialog.DialogCode.Rejected)

    monkeypatch.setattr(mod.SutadosDialog, "exec", perguntar)
    monkeypatch.setattr(mod.FusaoDialog, "exec", lambda _s: QDialog.DialogCode.Accepted)

    def nova():
        d = D(obra="OBRA", pasta_obra=tmp_path, cfg_imos={}, cabecalho={})
        d.ordem = list(lmi.ORDEM_PADRAO)
        return d

    return nova, estado


def test_ignorar_grava_na_lista_e_nao_volta_a_perguntar(abrir):
    nova, estado = abrir
    d = nova()
    assert d.iniciar()
    assert len(estado["perguntas"]) == 1
    gravada = lmi.ler_lista(d.caminho)
    assert gravada["sutados_ignorados"][0]["ncno"] == "10348"
    outra = nova()
    assert outra.iniciar()
    outra._atualizar_do_imos()
    assert len(estado["perguntas"]) == 1
    # O ângulo mudou no CAD: pergunta outra vez e grava logo a resposta.
    estado["dados"] = _dados(orlas=[dict(a, STARTANGLE=20, ENDANGLE=20) for a in ESQUADRIA])
    outra._atualizar_do_imos()
    assert len(estado["perguntas"]) == 2
    assert len(lmi.ler_lista(d.caminho)["sutados_ignorados"]) == 2


def test_alterar_no_cad_nao_gera_nem_atualiza(abrir):
    nova, estado = abrir
    estado["resposta"] = "cad"
    d = nova()
    assert not d.iniciar() and not d.caminho.exists()
    assert json.loads(lmi._trinco(d.caminho).read_text(encoding="utf-8"))["livre"]
    estado["dados"] = _dados(orlas=[_aresta(1, 1)])               # sem aviso: a lista cria-se
    d = nova()
    assert d.iniciar()
    d._gravar()
    antes = d.caminho.read_text(encoding="utf-8")
    estado["dados"] = _dados([_peca(comp=700)])
    d._atualizar_do_imos()
    assert d.caminho.read_text(encoding="utf-8") == antes
    assert d.lista["linhas"][0]["v"]["Comp."] == "599.7" and "CAD" in d.status_label.text()


def test_so_ver_nao_pergunta_nem_grava(abrir):
    nova, estado = abrir
    d = nova()
    d.so_ver, d.lista = True, _lista()
    assert d._confirmar_sutados(_avisos())
    assert not estado["perguntas"] and not d.caminho.exists()
    assert "sutados_ignorados" not in d.lista


def test_sugestao_so_quando_existe_no_imos(abrir):
    nova, estado = abrir
    estado["existem"] = set()
    assert nova().iniciar()
    assert estado["perguntas"][0][0]["sugestao"] == ""


def test_bom_zero_nao_importado_nao_pergunta(abrir, monkeypatch):
    nova, estado = abrir
    estado["dados"] = _dados([_peca(cnt=0), _peca(2, "10400", "LT_2000")])
    d = nova()
    monkeypatch.setattr(d, "_perguntar_bom_zero", lambda *_a: False)
    assert d.iniciar() and not estado["perguntas"]


def test_dialogo_agrupa_e_deixa_escolher():
    QApplication.instance() or QApplication([])
    from app.ui.widgets.lista_material_ferramentas import SutadosDialog

    avisos = [dict(_avisos()[0], ncno=n, artigo=a) for n, a in
              (("1", "RP_01"), ("2", "RP_01"), ("3", "RP_02"))]
    janela = SutadosDialog(avisos)
    assert janela.arvore.topLevelItemCount() == 2 and len(janela.escolhidas()) == 3
    janela.arvore.topLevelItem(0).child(1).setCheckState(0, Qt.CheckState.Unchecked)
    assert [a["ncno"] for a in janela.escolhidas()] == ["1", "3"]
    janela.arvore.topLevelItem(0).setCheckState(0, Qt.CheckState.Unchecked)  # o grupo todo
    assert [a["ncno"] for a in janela.escolhidas()] == ["3"]
    assert janela.status_label.text().startswith("1 de 3")
