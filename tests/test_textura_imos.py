"""A textura de um decor novo que vai no ZIP da placa (sem iX CAD nem unidade I:)."""

import io
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
from PIL import Image

from app.domain import placas_nomes as pn
from app.services import criar_placas_service as svc
from app.services import textura_imos_service as tex
from app.ui.dialogs import criar_placas_dialog as dlg
from tests.test_criar_placas import _abrir, _dados, catalogo  # noqa: F401 - fixture

INDICE = {n: Path(f"{n}.jpg") for n in (
    "IN_M6340", "IN_M63401", "FI_25V", "PY_25V", "EG_H3158_ST19", "EG_H3158_ST9")}


def _placa(referencia="M6340", acabamento="FUN", fabricante="SONAE", cor="CARVALHO") -> pn.Placa:
    return pn.Placa("AGL", False, "MLM", cor, referencia, acabamento, 19, fabricante)


@pytest.mark.parametrize(("placa", "esperada"), [
    (_placa(), "IN_M6340"), (_placa("25V", "", "FINSA"), "FI_25V"),
    (_placa("H3158", "ST9", "EGGER"), "EG_H3158_ST9"), (_placa("M9999"), None),
    (_placa("25V", "", ""), None),   # sem fabricante não se adivinha
])
def test_imagem_do_decor(placa, esperada) -> None:
    achada = tex.imagem_do_decor(placa, INDICE)
    assert (achada.stem if achada else None) == esperada


def test_nomes_nunca_repetem_os_da_biblioteca() -> None:
    assert tex.nomes_livres(_placa(), set()) == ("INNOVUS_M6340_FUN", "INNOVUS_M6340")
    assert tex.nomes_livres(_placa(), {"innovus_m6340"}) == ("INNOVUS_M6340_FUN", "INNOVUS_M6340_FUN")
    assert tex.nomes_livres(_placa(), {"INNOVUS_M6340_FUN"}) is None
    assert tex.nomes_livres(_placa("", "", "", cor=""), set()) is None
    assert all(len(n) <= 30 for n in tex.nomes_livres(_placa("X" * 50), set()))


def _riscas(pasta: Path, deitadas: bool) -> Path:
    imagem = Image.new("L", (2048, 1024))
    imagem.putdata([255 * ((y if deitadas else x) // 32 % 2) for y in range(1024) for x in range(2048)])
    destino = pasta / f"riscas_{deitadas}.png"
    imagem.save(destino)
    return destino


def test_sentido_do_veio_e_imagem_leve(tmp_path) -> None:
    ao_alto = _riscas(tmp_path, False)
    assert tex.veio_ao_alto(ao_alto)
    assert not tex.veio_ao_alto(_riscas(tmp_path, True))
    dados, largura, altura = tex.jpg_leve(ao_alto)
    assert (largura, altura) == Image.open(io.BytesIO(dados)).size == (1024, 512)


def _dxf(*pares) -> str:
    return "".join(f"{c}\r\n{v}\r\n" for c, v in pares)


MOLDE = _dxf(
    (0, "SECTION"), (0, "DICTIONARY"), (5, "7C"), (3, "FBXASSET"), (360, "7D"), (3, "OUTRO"), (360, "7E"),
    (0, "XRECORD"), (5, "7D"), (1, "dados da Egger"), (0, "XRECORD"), (5, "7E"),
    (0, "MATERIAL"), (1, "EG_H1180_M"), (43, "0.002"), *[(43, "0.0")] * 4, (43, "0.002"),
    (3, "EG_H1180_M.jpg"), (0, "EOF"))


def test_dxf_troca_nome_imagem_e_proporcao() -> None:
    linhas = [l.strip() for l in tex.dxf_do_material(MOLDE, "INNOVUS_M6340", 1024, 2048).split("\r\n")]
    assert "INNOVUS_M6340" in linhas and "INNOVUS_M6340.jpg" in linhas
    assert "dados da Egger" not in linhas and "FBXASSET" not in linhas and "7D" not in linhas
    assert linhas.count("7E") == 2   # o resto do molde fica
    assert [v for c, v in zip(linhas[::2], linhas[1::2]) if c == "43"][5] == "0.001"
    with pytest.raises(ValueError, match="molde"):
        tex.dxf_do_material(MOLDE.replace("EG_H1180_M", "OUTRO"), "X", 1, 1)


def _textura(rotacao=90) -> tex.Textura:
    return tex.Textura("INNOVUS_M6340_FUN", "INNOVUS_M6340", Path("IN_M6340.jpg"), rotacao)


def test_zip_leva_a_cor_a_imagem_e_o_dwg(monkeypatch, catalogo, tmp_path) -> None:  # noqa: F811
    monkeypatch.setattr(tex, "criar_ficheiros", lambda t: {
        f"SYS/IVIS/{t.material}.jpg": b"jpg", f"SYS/IVIS/MatDWG/{t.material}.dwg": b"dwg"})
    dados = _dados(cor="INNOVUS_M6340_FUN", textura=_textura(0))
    with zipfile.ZipFile(svc.gravar_zip(dados, catalogo, tmp_path)) as z:
        assert z.namelist() == ["DB/imostransfer.xml", "SYS/IVIS/INNOVUS_M6340.jpg",
                                "SYS/IVIS/MatDWG/INNOVUS_M6340.dwg"]
        raiz = ET.fromstring(z.read("DB/imostransfer.xml"))
    sets = {s.get("TABLE"): {f.get("DB"): f.get("VAL") for f in s} for s in raiz.iter("Set")}
    cor = sets["188"]
    assert (cor["NAME"], cor["RENDER_MAT"], cor["ROTATION"], len(cor)) == (
        "INNOVUS_M6340_FUN", "INNOVUS_M6340", "0", 40)
    assert sets["100"]["RENDER_PRZ"] == cor["NAME"]
    pastas = [(f.get("VAL"), f.get("TYP")) for f in raiz.find("Folder") if f.get("DB") == "RENDERFOLDER"]
    assert pastas == [("INNOVUS_M6340_FUN", "188"), ("MADEIRAS", "1000001"),
                      ("LANCA_ENCANTO", "1000001"), ("Color_principals", "1000039")]


def test_textura_que_falha_ou_repetida_nao_deixa_zip(monkeypatch, catalogo, tmp_path) -> None:  # noqa: F811
    monkeypatch.setattr(tex, "consola_ix", lambda: None)
    with pytest.raises(ValueError, match="iX CAD instalado"):
        svc.gravar_zip(_dados(cor="INNOVUS_M6340_FUN", textura=_textura()), catalogo, tmp_path)
    catalogo.renders.append("INNOVUS_M6340_FUN")
    with pytest.raises(ValueError, match="já existe"):
        svc.gravar_zip(_dados(cor="INNOVUS_M6340_FUN", textura=_textura()), catalogo, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_janela_sugere_a_textura_nova_e_deixa_escolher_outra(monkeypatch, catalogo, tmp_path) -> None:  # noqa: F811
    imagem = _riscas(tmp_path, True)
    janela = _abrir(monkeypatch, catalogo)
    monkeypatch.setattr(tex, "nomes_da_biblioteca", set)
    janela._tem_ix, janela._texturas = True, {"IN_M6340": imagem}
    janela._preencher(_placa())
    assert janela.cor_imos.currentData() == "INNOVUS_M6340_FUN"
    textura = janela._dados_zip().textura
    assert (textura.imagem, textura.rotacao) == (imagem, 0)
    janela.veio_imagem.setCurrentIndex(0)
    assert janela._dados_zip().textura.rotacao == 90
    # Uma cor que já existe não leva textura.
    janela.cor_imos.setCurrentIndex(janela.cor_imos.findData("i_Uni_WHITE"))
    assert janela._dados_zip().textura is None
    assert not janela.veio_imagem.isEnabled()

    outra = _riscas(tmp_path, False)
    janela.nome.setText("NOME_ACERTADO")
    monkeypatch.setattr(dlg.QFileDialog, "getOpenFileName", lambda *_a: (str(outra), ""))
    janela._escolher_imagem()
    assert janela._dados_zip().textura.imagem == outra
    assert janela.nome.text() == "NOME_ACERTADO"
    assert [janela.cor_imos.itemData(i) for i in range(janela.cor_imos.count())].count(
        "INNOVUS_M6340_FUN") == 1


def test_janela_sem_ix_cad_nao_oferece_textura(monkeypatch, catalogo) -> None:  # noqa: F811
    janela = _abrir(monkeypatch, catalogo)
    janela._texturas = {"IN_M6340": Path("IN_M6340.jpg")}
    janela._preencher(_placa())
    assert janela._dados_zip().textura is None
    assert not janela.imagem_button.isEnabled()
    assert "iX CAD" in janela.imagem_button.toolTip()


def test_referencia_que_ja_tem_cor_na_casa_nao_ganha_outra(monkeypatch, catalogo) -> None:  # noqa: F811
    """O branco B3768 já usa a i_Uni_WHITE nas outras placas."""
    janela = _abrir(monkeypatch, catalogo)
    monkeypatch.setattr(tex, "nomes_da_biblioteca", set)
    janela._tem_ix, janela._texturas = True, {"IN_B3768": Path("IN_B3768.jpg")}
    janela._preencher(_placa("B3768", "SC", cor="BRANCO"))
    assert janela.cor_imos.currentData() == "i_Uni_WHITE"
