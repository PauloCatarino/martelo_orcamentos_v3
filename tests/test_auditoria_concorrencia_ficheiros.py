"""Auditoria de 26-12-2026 (concorrência): ficheiros partilhados da Lista Material e ligação
à base. Achados 4, 5, 6, 9 e 12 do anexo ``audit_concorrencia.md``."""

from __future__ import annotations

import json
import os
import socket
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from app.db import database
from app.services import ficheiro_partilhado
from app.services import lista_material_decisoes_service as decisoes
from app.services import lista_material_integrada_service as lmi

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def _leitura_falha(monkeypatch, nome: str) -> None:
    """A rede / o antivírus falham a leitura deste ficheiro (ele continua lá)."""
    original = Path.read_text

    def falha(self, *args, **kwargs):
        if self.name == nome:
            raise PermissionError(13, "ficheiro em uso por outro processo")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", falha)


# ---- A: uma leitura falhada não apaga o ficheiro de todos --------------------------------

def test_equivalencias_leitura_falhada_nao_grava_por_cima(tmp_path, monkeypatch):
    ficheiro = tmp_path / lmi.FICHEIRO_EQUIVALENCIAS
    pares = [{"a": f"R{i}", "b": f"S{i}", "n": 3} for i in range(50)]
    ficheiro.write_text(json.dumps({"pares": pares}), encoding="utf-8")
    de, para = {"ref_phc": "", "descricao": "dobradica x"}, {"ref_phc": "NOVA1", "descricao": "y"}
    with monkeypatch.context() as m:
        _leitura_falha(m, ficheiro.name)
        assert lmi.registar_equivalencia(ficheiro, de, para) is False
    assert len(lmi.ler_equivalencias(ficheiro)) == 50
    assert lmi.registar_equivalencia(ficheiro, de, para) is True      # à segunda, lê-se bem
    assert len(lmi.ler_equivalencias(ficheiro)) == 51
    assert lmi.registar_equivalencia(tmp_path / "novo.json", de, para) is True   # sem ficheiro


def test_decisoes_leitura_falhada_nao_grava_por_cima(tmp_path, monkeypatch):
    livro = tmp_path / "Lista_Material_1.xlsm"
    for nome in "ABC":
        decisoes.gravar(livro, {nome: {"acao": decisoes.FORA_CUTRITE}}, utilizador="angela")
    with monkeypatch.context() as m:
        _leitura_falha(m, decisoes.caminho(livro).name)
        with pytest.raises(OSError, match="não foram gravadas"):
            decisoes.gravar(livro, {"D": {"acao": decisoes.TEMPORARIO}}, utilizador="paulo")
    assert sorted(decisoes.ler(livro)) == ["A", "B", "C"]


# ---- B: quem abriu antes de o colega gravar não grava por cima -----------------------------

def _outro_pc_grava(caminho: Path, conteudo: dict) -> None:
    """Outro Martelo (outro PC) grava o ficheiro: este processo não fica a saber."""
    caminho.write_text(json.dumps({**conteudo, "gravada_em": "2026-12-26 10:00:00",
                                   "gravada_por": "Angela"}), encoding="utf-8")


def test_lista_gravada_por_outro_depois_de_abrir_e_recusada(tmp_path):
    caminho = tmp_path / "LMI_1.json"
    lmi.gravar_lista(caminho, {"obra": "1", "linhas": []})
    minha = lmi.ler_lista(caminho)                 # B abre
    _outro_pc_grava(caminho, {"obra": "1", "linhas": [{"ID": 1, "Descricao": "da Angela"}]})
    minha["linhas"] = [{"ID": 1, "Descricao": "do B"}]
    with pytest.raises(lmi.ListaMudou, match="Angela às 2026-12-26 10:00:00"):
        lmi.gravar_lista(caminho, minha, copia_anterior=True)
    gravado = json.loads(caminho.read_text(encoding="utf-8"))
    assert gravado["linhas"][0]["Descricao"] == "da Angela"
    assert not (tmp_path / "_ARQUIVO").exists()     # recusou antes de mexer em qualquer coisa
    lmi.gravar_lista(caminho, lmi.ler_lista(caminho))   # depois de reabrir, já grava


def test_lista_geral_gravada_por_outro_depois_de_abrir_e_recusada(tmp_path):
    caminho = lmi.ficheiro_lista_geral(tmp_path)
    lmi.gravar_lista_geral(caminho, {"LUZ": []})
    lmi.ler_lista_geral(caminho)
    lmi.gravar_lista_geral(caminho, {"LUZ": [], "BALDES": []})   # as minhas gravações seguidas passam
    _outro_pc_grava(caminho, {"listas": {"DA_ANGELA": []}})
    with pytest.raises(lmi.ListaMudou):
        lmi.gravar_lista_geral(caminho, {"MINHA": []})
    assert list(lmi.ler_lista_geral(caminho)["listas"]) == ["DA_ANGELA"]


def test_lista_geral_sem_trinco_abre_so_para_ver(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication

    QApplication.instance() or QApplication([])
    from app.ui.widgets import lista_material_ferragens as lf

    def sem_acesso(caminho):
        raise PermissionError(13, "sem acesso")

    monkeypatch.setattr(lmi, "trancar", sem_acesso)
    geral = lf.ListaGeralDialog(lmi.ficheiro_lista_geral(tmp_path), pasta_imagens=tmp_path)
    assert geral.so_ver and not geral.gravar_btn.isEnabled()
    assert "só para ver" in geral.status_label.text()


# ---- C: trinco de 2 h, renovado em cada gravação -------------------------------------------

def _sou(monkeypatch, nome: str) -> None:
    monkeypatch.setattr(lmi, "utilizador_atual", lambda: nome)
    monkeypatch.setattr(socket, "gethostname", lambda: f"PC-{nome}")


def _desde(caminho: Path) -> datetime:
    dados = json.loads(caminho.with_suffix(".trinco").read_text(encoding="utf-8"))
    return datetime.strptime(dados["desde"], "%Y-%m-%d %H:%M:%S")


def test_trinco_caduca_as_2_horas_e_a_gravacao_renova(tmp_path, monkeypatch):
    caminho = tmp_path / "LMI_2.json"
    _sou(monkeypatch, "A")
    lmi.trancar(caminho)
    _sou(monkeypatch, "B")
    agora = datetime.now()
    assert lmi.TRINCO_VALIDADE == timedelta(hours=2)
    assert lmi.quem_esta_a_editar(caminho, agora + timedelta(hours=1, minutes=59))["quem"] == "A"
    assert lmi.quem_esta_a_editar(caminho, agora + timedelta(hours=3)) is None

    _sou(monkeypatch, "A")
    trinco = caminho.with_suffix(".trinco")
    velho = (agora - timedelta(hours=1, minutes=50)).strftime("%Y-%m-%d %H:%M:%S")
    trinco.write_text(json.dumps({"quem": "A", "pc": "PC-A", "desde": velho}), encoding="utf-8")
    lmi.gravar_lista(caminho, {"obra": "2", "linhas": []})
    assert agora - _desde(caminho) < timedelta(minutes=1)        # a gravação renovou a hora

    _sou(monkeypatch, "B")
    lmi.trancar(caminho)                                         # B toma a edição
    _sou(monkeypatch, "A")
    lmi.gravar_lista(caminho, {"obra": "2", "linhas": []})
    assert json.loads(trinco.read_text(encoding="utf-8"))["quem"] == "B"   # A não a tira a B


# ---- D: temporário com o nome do PC e do processo ------------------------------------------

def test_temporario_leva_o_pc_e_o_processo(tmp_path, monkeypatch):
    usados = []
    trocar = os.replace
    monkeypatch.setattr(ficheiro_partilhado.os, "replace",
                        lambda de, para: (usados.append(Path(de).name), trocar(de, para)))
    monkeypatch.setattr(socket, "gethostname", lambda: "PC-ANGELA")
    destino = tmp_path / "LMI_3.json"
    lmi.gravar_lista(destino, {"obra": "3", "linhas": []})
    lmi.gravar_lista_geral(lmi.ficheiro_lista_geral(tmp_path), {})
    assert lmi.registar_equivalencia(tmp_path / "eq.json",
                                     {"ref_phc": "", "descricao": "dobradica x"},
                                     {"ref_phc": "N1"})
    decisoes.gravar(tmp_path / "L.xlsm", {"A": {"acao": decisoes.FORA_CUTRITE}}, utilizador="p")
    assert len(usados) == 4
    assert all(nome.endswith(f".PC-ANGELA.{os.getpid()}.tmp") for nome in usados)
    assert usados[0] == f"LMI_3.json.PC-ANGELA.{os.getpid()}.tmp"
    assert not list(tmp_path.rglob("*.tmp"))


# ---- F: tempos-limite só no PyMySQL ----------------------------------------------------------

def test_engine_da_app_tem_tempos_limite_so_em_mysql(monkeypatch):
    assert database.tempos_limite("sqlite:///:memory:") == {}
    esperado = {"connect_timeout": 10, "read_timeout": 120, "write_timeout": 120}
    assert database.tempos_limite("mysql+pymysql://u:p@h:3306/b?charset=utf8mb4") == esperado
    criados = []
    monkeypatch.setattr(database, "create_engine", lambda url, **k: criados.append((url, k)))
    monkeypatch.setattr(database.settings, "DB_DRIVER", "pymysql")
    database.criar_engine("angela", "segredo")
    assert criados[0][1]["connect_args"] == esperado
