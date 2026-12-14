import pytest

from app.ui.dialogs.orcamento_passos_dialog import PedidosPassos


def test_transferencia_isolada(tmp_path):
    p = object.__new__(PedidosPassos)
    p.user_id = 2
    p.biblioteca_3d = tmp_path / "base_biblioteca_3d_u2.json"
    p.biblioteca_3d.write_bytes(b"{}")
    artigo = {"estrutura": [], "root": {"items": []}, "name": "RP_01"}
    p._cfg_transferir({"artigo": artigo})
    for chave in ("martelo", "vsLocal", "pedido", "__proto__"):
        with pytest.raises(ValueError):
            p._cfg_transferir({"artigo": {**artigo, "root": {"sub": {chave: {}}}}})
    assert p._cfg_transferir({}) == artigo
    assert p.biblioteca_3d.read_bytes() == b"{}"
    p.biblioteca_3d = tmp_path / "base_biblioteca_3d_u3.json"
    p.user_id = 3
    with pytest.raises(ValueError):
        p._cfg_transferir({})
