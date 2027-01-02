"""Read-only helpers for production process folders on the server."""

from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.producao import Producao
from app.services.system_setting_service import SystemSettingService


DEFAULT_PASTA_ENCOMENDA = "Encomenda de Cliente"
DEFAULT_PASTA_ENCOMENDA_FINAL = "Encomenda de Cliente Final"
DEFAULT_BASE_PATH = r"\\SERVER_LE\_Lanca_Encanto\LancaEncanto\Dep_Producao"
KEY_PRODUCAO_BASE_PATH = "producao_base_path"
MAX_NOS_ARVORE = 2000

PRODUCAO_BASE_PATH_KEY = KEY_PRODUCAO_BASE_PATH
PRODUCAO_BASE_PATH_DEFAULT = DEFAULT_BASE_PATH
TIPO_ENCOMENDA_CLIENTE = DEFAULT_PASTA_ENCOMENDA
TIPO_ENCOMENDA_CLIENTE_FINAL = DEFAULT_PASTA_ENCOMENDA_FINAL

ArvorePastasProcesso = dict[str, dict[str, list[str]]]


def _normalizar_path_windows(p) -> str:
    s = str(p or "").strip().strip('"').strip("'").replace("/", "\\")
    if not s:
        return ""
    is_unc = s.startswith("\\\\")
    s = re.sub(r"\\+", r"\\", s)
    if is_unc and not s.startswith("\\\\"):
        s = "\\" + s
    return s


def _two_digit(value: str | int | None) -> str:
    """Normaliza para 2 digitos (zero-fill)."""
    if value is None:
        return "01"
    text = str(value).strip()
    if text.isdigit():
        return f"{int(text):02d}"
    return text[:2] if len(text) >= 2 else text.zfill(2)


def _num_enc_norm(num_enc: str | int | None) -> str:
    """Normaliza numero de encomenda em 4 caracteres (PHC: 4 digitos | Cliente Final: _NNN)."""
    if num_enc is None:
        raise ValueError("Numero de encomenda PHC em falta.")
    text = str(num_enc).strip()
    if text.startswith("_"):
        m = re.fullmatch(r"_(\d{1,3})", text)
        if not m:
            raise ValueError("Numero de encomenda invalido.")
        return "_" + m.group(1).zfill(3)

    digits = re.sub(r"\D", "", text)
    if not digits:
        raise ValueError("Numero de encomenda PHC invalido.")
    if len(digits) < 4:
        digits = digits.zfill(4)
    return digits


def _ano_two_digits(ano: str | int | None) -> tuple[str, str]:
    """
    Retorna (ano_completo, ano_2d). Aceita '2025' ou '25'.
    Se None, usa ano atual.
    """
    import datetime as _dt

    if ano is None:
        ano_completo = str(_dt.datetime.now().year)
    else:
        ano_completo = str(ano).strip()
    if len(ano_completo) == 2:
        ano_2d = ano_completo
    else:
        try:
            ano_int = int(ano_completo)
            ano_2d = f"{ano_int % 100:02d}"
        except Exception:
            ano_2d = ano_completo[-2:]
    return ano_completo, ano_2d


def _producao_root_dir(
    session: Session,
    *,
    ano: str | int,
    tipo_pasta: Optional[str],
    base_dir: str | Path | None = None,
) -> Path:
    ano_full, _ = _ano_two_digits(ano)
    resolved_base = _resolve_base_dir(session, base_dir)
    tipo_dir = _pasta_tipo_dir(tipo_pasta)
    root = (
        f"{_normalizar_path_windows(resolved_base)}\\"
        f"{_normalizar_path_windows(ano_full)}\\"
        f"{_normalizar_path_windows(tipo_dir)}"
    )
    return Path(_normalizar_path_windows(root))


def _pasta_tipo_dir(tipo: str | None) -> str:
    if not tipo:
        return DEFAULT_PASTA_ENCOMENDA
    tipo_norm = str(tipo).strip().lower()
    if "final" in tipo_norm:
        return DEFAULT_PASTA_ENCOMENDA_FINAL
    return DEFAULT_PASTA_ENCOMENDA


def _clean_base_path(text: str) -> str:
    cleaned = str(text or "").strip().strip('"').strip("'")
    cleaned = cleaned.replace("/", "\\").replace("\r", "").replace("\n", "")
    if not cleaned:
        return ""
    is_unc = cleaned.startswith("\\\\")
    rest = cleaned[2:] if is_unc else cleaned
    while "\\\\" in rest:
        rest = rest.replace("\\\\", "\\")
    cleaned = ("\\\\" + rest) if is_unc else rest
    cleaned = cleaned.rstrip(" .").strip()
    if not cleaned:
        return ""
    # Caracteres proibidos em paths Windows (":" e permitido apenas em "C:\..." / "C:")
    invalid = re.search(r'[<>\"|?*]', cleaned)
    if invalid:
        raise ValueError(f"Caminho base de producao invalido (caractere {invalid.group(0)}).")
    if ":" in cleaned:
        # Aceita drive-letter: "C:\" ou "C:"
        if not re.match(r"^[A-Za-z]:($|\\)", cleaned):
            raise ValueError("Caminho base de producao invalido (caractere :).")
    return cleaned


def _resolve_base_dir(session: Session, base_dir: str | Path | None = None) -> str:
    """
    Decide o caminho base para producao, respeitando override do utilizador.
    Limpa aspas e barras sobrantes para evitar paths invalidos.
    """
    candidates = []
    if base_dir:
        candidates.append(str(base_dir))
    try:
        cfg_value = SystemSettingService(session).obter_valor(KEY_PRODUCAO_BASE_PATH, None)
        if cfg_value:
            candidates.append(cfg_value)
    except Exception:
        pass
    candidates.append(DEFAULT_BASE_PATH)
    for path_text in candidates:
        cleaned = _clean_base_path(path_text)
        if cleaned:
            return _normalizar_path_windows(cleaned)
    return _normalizar_path_windows(DEFAULT_BASE_PATH)


_FOLDER_PREFIX_SEPARATORS = ("_", "-", " ")
_SEP_PATTERN = r"(?:_|-| )"


def _folder_name_matches_prefix(name: str, prefix: str) -> bool:
    """
    Verifica se `name` corresponde ao `prefix`:
    - igual ao prefix, OU
    - comeca por prefix e o proximo char e um separador (ex.: '_' ou ' ').
    """
    name_text = str(name or "")
    prefix_text = str(prefix or "")
    if not name_text or not prefix_text:
        return False
    if not name_text.startswith(prefix_text):
        return False
    if len(name_text) == len(prefix_text):
        return True
    return name_text[len(prefix_text)] in _FOLDER_PREFIX_SEPARATORS


def listar_versoes_obra_em_pastas(
    session: Session,
    *,
    ano: str | int,
    num_enc_phc: str | int,
    tipo_pasta: Optional[str] = None,
    base_dir: str | Path | None = None,
) -> set[str]:
    """
    Lista versoes de obra (VV) existentes nas pastas do servidor para o mesmo ano+encomenda.
    Isto cobre casos onde as pastas existem (ex.: criadas por outros sistemas) mas ainda nao ha registo na BD.
    """
    enc = _num_enc_norm(num_enc_phc)
    root = _producao_root_dir(session, ano=ano, tipo_pasta=tipo_pasta, base_dir=base_dir)
    try:
        if not root.is_dir():
            return set()
    except Exception:
        return set()

    pat_vv = re.compile(rf"^{re.escape(enc)}{_SEP_PATTERN}(?P<vv>\d{{2}}){_SEP_PATTERN}", re.IGNORECASE)
    found: set[str] = set()

    try:
        for seg1 in root.iterdir():
            if not seg1.is_dir():
                continue
            if not _folder_name_matches_prefix(seg1.name, enc):
                continue
            try:
                for seg2 in seg1.iterdir():
                    if not seg2.is_dir():
                        continue
                    m = pat_vv.match(seg2.name)
                    if not m:
                        continue
                    found.add(_two_digit(m.group("vv")))
            except Exception:
                continue
    except Exception:
        return set()

    return found


def listar_versoes_plano_em_pastas(
    session: Session,
    *,
    ano: str | int,
    num_enc_phc: str | int,
    versao_obra: str | int,
    tipo_pasta: Optional[str] = None,
    base_dir: str | Path | None = None,
) -> set[str]:
    """
    Lista versoes de plano CUT-RITE (PP) existentes nas pastas do servidor dentro da versao de obra.
    """
    enc = _num_enc_norm(num_enc_phc)
    vv = _two_digit(versao_obra)
    root = _producao_root_dir(session, ano=ano, tipo_pasta=tipo_pasta, base_dir=base_dir)
    try:
        if not root.is_dir():
            return set()
    except Exception:
        return set()

    pat_vvpp = re.compile(
        rf"^{re.escape(enc)}{_SEP_PATTERN}{re.escape(vv)}{_SEP_PATTERN}(?P<pp>\d{{2}}){_SEP_PATTERN}",
        re.IGNORECASE,
    )
    found: set[str] = set()

    try:
        for seg1 in root.iterdir():
            if not seg1.is_dir():
                continue
            if not _folder_name_matches_prefix(seg1.name, enc):
                continue
            try:
                for seg2 in seg1.iterdir():
                    if not seg2.is_dir():
                        continue
                    if not _folder_name_matches_prefix(seg2.name, f"{enc}_{vv}"):
                        continue
                    try:
                        for seg3 in seg2.iterdir():
                            if not seg3.is_dir():
                                continue
                            m = pat_vvpp.match(seg3.name)
                            if not m:
                                continue
                            found.add(_two_digit(m.group("pp")))
                    except Exception:
                        continue
            except Exception:
                continue
    except Exception:
        return set()

    return found


def listar_pastas_enc_arvore(
    session: Session,
    *,
    ano: str | int,
    num_enc_phc: str | int,
    tipo_pasta: Optional[str] = None,
    base_dir: str | Path | None = None,
    max_nodes: int = 2000,
) -> tuple[str, dict[str, dict[str, list[str]]]]:
    """
    Devolve (root_path, arvore) das pastas existentes para uma encomenda.

    arvore: {seg1: {seg2: [seg3, ...]}}
    """
    enc = _num_enc_norm(num_enc_phc)
    root = _producao_root_dir(session, ano=ano, tipo_pasta=tipo_pasta, base_dir=base_dir)
    tree: dict[str, dict[str, list[str]]] = {}
    nodes = 0

    try:
        if not root.is_dir():
            return str(root), tree
    except Exception:
        return str(root), tree

    try:
        for seg1 in sorted((p for p in root.iterdir() if p.is_dir()), key=lambda p: p.name.casefold()):
            if nodes >= max_nodes:
                break
            if not _folder_name_matches_prefix(seg1.name, enc):
                continue
            nodes += 1
            tree.setdefault(seg1.name, {})
            try:
                seg2_dirs = sorted((p for p in seg1.iterdir() if p.is_dir()), key=lambda p: p.name.casefold())
            except Exception:
                continue
            for seg2 in seg2_dirs:
                if nodes >= max_nodes:
                    break
                nodes += 1
                tree[seg1.name].setdefault(seg2.name, [])
                try:
                    seg3_dirs = sorted((p for p in seg2.iterdir() if p.is_dir()), key=lambda p: p.name.casefold())
                except Exception:
                    continue
                for seg3 in seg3_dirs:
                    if nodes >= max_nodes:
                        break
                    nodes += 1
                    tree[seg1.name][seg2.name].append(seg3.name)
    except Exception:
        pass

    return str(root), tree


def sugerir_proxima_versao_obra(
    session: Session,
    *,
    ano: str | int,
    num_enc_phc: str | int,
    tipo_pasta: Optional[str] = None,
    requested: str | int | None = None,
    base_dir: str | Path | None = None,
) -> str:
    """Sugere a proxima versao de obra (VV) nao usada para o mesmo ano+encomenda."""
    ano_full, _ = _ano_two_digits(ano)
    enc_norm = _num_enc_norm(num_enc_phc)
    existing = session.execute(
        select(Producao.versao_obra).where(
            Producao.ano == ano_full,
            Producao.num_enc_phc == enc_norm,
        )
    ).scalars().all()
    existing_set = {str(v or "").strip() for v in existing if str(v or "").strip()}
    try:
        existing_set |= set(
            listar_versoes_obra_em_pastas(
                session,
                ano=ano_full,
                num_enc_phc=enc_norm,
                tipo_pasta=tipo_pasta,
                base_dir=base_dir,
            )
        )
    except Exception:
        pass

    if requested is not None:
        req = _two_digit(requested)
        if req not in existing_set:
            return req

    parsed: list[int] = []
    for v in existing_set:
        try:
            parsed.append(int(v))
        except Exception:
            continue
    candidate = (max(parsed) + 1) if parsed else 1
    cand = _two_digit(candidate)
    while cand in existing_set:
        candidate += 1
        cand = _two_digit(candidate)
    return cand


def sugerir_proxima_versao_plano(
    session: Session,
    *,
    ano: str | int,
    num_enc_phc: str | int,
    versao_obra: str | int,
    tipo_pasta: Optional[str] = None,
    requested: str | int | None = None,
    base_dir: str | Path | None = None,
) -> str:
    """Sugere a proxima versao de plano CUT-RITE (PP) dentro da versao de obra."""
    ano_full, _ = _ano_two_digits(ano)
    enc_norm = _num_enc_norm(num_enc_phc)
    ver_obra = _two_digit(versao_obra)
    existing = session.execute(
        select(Producao.versao_plano).where(
            Producao.ano == ano_full,
            Producao.num_enc_phc == enc_norm,
            Producao.versao_obra == ver_obra,
        )
    ).scalars().all()
    existing_set = {str(v or "").strip() for v in existing if str(v or "").strip()}
    try:
        existing_set |= set(
            listar_versoes_plano_em_pastas(
                session,
                ano=ano_full,
                num_enc_phc=enc_norm,
                versao_obra=ver_obra,
                tipo_pasta=tipo_pasta,
                base_dir=base_dir,
            )
        )
    except Exception:
        pass

    if requested is not None:
        req = _two_digit(requested)
        if req not in existing_set:
            return req

    parsed: list[int] = []
    for v in existing_set:
        try:
            parsed.append(int(v))
        except Exception:
            continue
    candidate = (max(parsed) + 1) if parsed else 1
    cand = _two_digit(candidate)
    while cand in existing_set:
        candidate += 1
        cand = _two_digit(candidate)
    return cand


def _sanitize_folder_name(text: str) -> str:
    safe = re.sub(r"[\\/:*?\"<>|]", "_", text or "")
    return safe.strip() or "obra"


def _cliente_para_pasta(
    nome_simplex: Optional[str],
    nome_cliente: Optional[str],
    ref_cliente: Optional[str],
) -> str:
    return _sanitize_folder_name(nome_simplex or nome_cliente or ref_cliente or "cliente")


def segmentos_pasta(
    num_enc_phc: str | int,
    versao_obra: str | int,
    versao_plano: str | int,
    *,
    nome_simplex: Optional[str] = None,
    nome_cliente: Optional[str] = None,
    ref_cliente: Optional[str] = None,
) -> tuple[str, str, str]:
    enc = _num_enc_norm(num_enc_phc)
    ver_obra = _two_digit(versao_obra)
    ver_plano = _two_digit(versao_plano)
    cli = _cliente_para_pasta(nome_simplex, nome_cliente, ref_cliente)
    seg1 = f"{enc}_{cli}"
    seg2 = f"{enc}_{ver_obra}_{cli}"
    seg3 = f"{enc}_{ver_obra}_{ver_plano}_{cli}"
    return seg1, seg2, seg3


def caminho_versao(
    session: Session,
    *,
    ano: str | int,
    tipo_pasta: Optional[str],
    num_enc_phc: str | int,
    versao_obra: str | int,
    versao_plano: str | int,
    nome_simplex: Optional[str] = None,
    nome_cliente: Optional[str] = None,
    ref_cliente: Optional[str] = None,
) -> Path:
    root = _producao_root_dir(session, ano=ano, tipo_pasta=tipo_pasta)
    seg1, seg2, seg3 = segmentos_pasta(
        num_enc_phc,
        versao_obra,
        versao_plano,
        nome_simplex=nome_simplex,
        nome_cliente=nome_cliente,
        ref_cliente=ref_cliente,
    )
    path_text = (
        f"{_normalizar_path_windows(root)}\\"
        f"{_normalizar_path_windows(seg1)}\\"
        f"{_normalizar_path_windows(seg2)}\\"
        f"{_normalizar_path_windows(seg3)}"
    )
    return Path(_normalizar_path_windows(path_text))


def caminho_versao_de_processo(session: Session, processo: Producao) -> Path:
    """Return the server folder path for the exact production process version."""
    return caminho_versao(
        session,
        ano=processo.ano,
        tipo_pasta=processo.tipo_pasta,
        num_enc_phc=processo.num_enc_phc,
        versao_obra=processo.versao_obra,
        versao_plano=processo.versao_plano,
        nome_simplex=processo.nome_cliente_simplex,
        nome_cliente=processo.nome_cliente,
        ref_cliente=processo.ref_cliente,
    )


def _e_pasta(caminho: Path) -> bool:
    try:
        return caminho.is_dir()
    except OSError:
        return False


def _nome_ja_e_do_nivel_seguinte(nome: str, prefixo: str) -> bool:
    """True quando o nome ja traz a versao do nivel seguinte.

    Ex.: ao procurar a pasta da versao de obra ``1259_01`` o nome
    ``1259_01_01_LINHAS_DIREITA`` (que e a versao de plano) tambem comeca pelo
    prefixo; este teste deixa-o de fora.
    """
    padrao = rf"^{re.escape(prefixo)}{_SEP_PATTERN}\d{{2}}(?:{_SEP_PATTERN}|$)"
    return re.match(padrao, str(nome or ""), re.IGNORECASE) is not None


def _subpastas_candidatas(
    pasta: Path,
    prefixo: str,
    nome_esperado: str,
    *,
    excluir_nivel_seguinte: bool = False,
) -> list[Path]:
    """Subpastas cujo nome comeca pelo prefixo numerico da obra.

    O nome do cliente gravado na pasta nem sempre coincide com o da base de
    dados (pastas criadas pelo V2, nomes truncados ou com sufixo, como
    ``0621_WERNAGEN__IMOB``). O que identifica a obra com seguranca e o prefixo
    numerico; a pasta com o nome exatamente igual ao calculado vem primeiro.
    """
    try:
        filhos = [p for p in pasta.iterdir() if p.is_dir()]
    except OSError:
        return []

    candidatos = [p for p in filhos if _folder_name_matches_prefix(p.name, prefixo)]
    if excluir_nivel_seguinte:
        candidatos = [
            p for p in candidatos if not _nome_ja_e_do_nivel_seguinte(p.name, prefixo)
        ]

    esperado = str(nome_esperado or "").casefold()
    return sorted(
        candidatos,
        key=lambda p: (0 if p.name.casefold() == esperado else 1, p.name.casefold()),
    )


def encontrar_caminho_versao(
    session: Session,
    *,
    ano: str | int,
    tipo_pasta: Optional[str],
    num_enc_phc: str | int,
    versao_obra: str | int,
    versao_plano: str | int,
    nome_simplex: Optional[str] = None,
    nome_cliente: Optional[str] = None,
    ref_cliente: Optional[str] = None,
) -> Optional[Path]:
    """Devolve a pasta REAL desta versao no servidor, ou None se nao existir.

    Tenta primeiro o caminho calculado a partir da base de dados e, se esse nao
    existir, procura no servidor pelo prefixo numerico (encomenda / versao de
    obra / versao de plano). Assim tambem encontra as pastas antigas onde o
    nome do cliente difere do que esta guardado.
    """
    esperado = caminho_versao(
        session,
        ano=ano,
        tipo_pasta=tipo_pasta,
        num_enc_phc=num_enc_phc,
        versao_obra=versao_obra,
        versao_plano=versao_plano,
        nome_simplex=nome_simplex,
        nome_cliente=nome_cliente,
        ref_cliente=ref_cliente,
    )
    if _e_pasta(esperado):
        return esperado

    enc = _num_enc_norm(num_enc_phc)
    ver_obra = _two_digit(versao_obra)
    ver_plano = _two_digit(versao_plano)
    root = _producao_root_dir(session, ano=ano, tipo_pasta=tipo_pasta)
    if not _e_pasta(root):
        return None

    nome_seg1, nome_seg2, nome_seg3 = segmentos_pasta(
        num_enc_phc,
        versao_obra,
        versao_plano,
        nome_simplex=nome_simplex,
        nome_cliente=nome_cliente,
        ref_cliente=ref_cliente,
    )

    for seg1 in _subpastas_candidatas(root, enc, nome_seg1, excluir_nivel_seguinte=True):
        prefixo_seg2 = f"{enc}_{ver_obra}"
        for seg2 in _subpastas_candidatas(
            seg1, prefixo_seg2, nome_seg2, excluir_nivel_seguinte=True
        ):
            prefixo_seg3 = f"{enc}_{ver_obra}_{ver_plano}"
            for seg3 in _subpastas_candidatas(seg2, prefixo_seg3, nome_seg3):
                return seg3
    return None


def _pasta_para_criar(
    pai: Path,
    prefixo: str,
    nome_calculado: str,
    *,
    excluir_nivel_seguinte: bool = False,
) -> Path:
    """Subpasta a usar: a que já existe com este prefixo, senão a calculada."""
    candidatos = _subpastas_candidatas(
        pai,
        prefixo,
        nome_calculado,
        excluir_nivel_seguinte=excluir_nivel_seguinte,
    )
    return candidatos[0] if candidatos else pai / nome_calculado


def caminho_versao_para_criar(
    session: Session,
    *,
    ano: str | int,
    tipo_pasta: Optional[str],
    num_enc_phc: str | int,
    versao_obra: str | int,
    versao_plano: str | int,
    nome_simplex: Optional[str] = None,
    nome_cliente: Optional[str] = None,
    ref_cliente: Optional[str] = None,
) -> Path:
    """Onde criar a pasta desta versão, aproveitando as pastas-pai existentes.

    Sem isto, uma versão nova de uma obra cujas pastas tenham outro nome de
    cliente (``0621_WERNAGEN__IMOB``) nascia numa árvore paralela
    (``0621_WERNAGEN``) e a mesma encomenda ficava dividida em dois sítios.
    A identificação é sempre pelo prefixo numérico.
    """
    enc = _num_enc_norm(num_enc_phc)
    ver_obra = _two_digit(versao_obra)
    ver_plano = _two_digit(versao_plano)
    nome_seg1, nome_seg2, nome_seg3 = segmentos_pasta(
        num_enc_phc,
        versao_obra,
        versao_plano,
        nome_simplex=nome_simplex,
        nome_cliente=nome_cliente,
        ref_cliente=ref_cliente,
    )

    root = _producao_root_dir(session, ano=ano, tipo_pasta=tipo_pasta)
    if not _e_pasta(root):
        # Servidor inacessível ou ano ainda sem pastas: nome calculado.
        return Path(
            _normalizar_path_windows(
                f"{_normalizar_path_windows(root)}\\{nome_seg1}\\{nome_seg2}\\{nome_seg3}"
            )
        )

    seg1 = _pasta_para_criar(root, enc, nome_seg1, excluir_nivel_seguinte=True)
    seg2 = _pasta_para_criar(
        seg1, f"{enc}_{ver_obra}", nome_seg2, excluir_nivel_seguinte=True
    )
    seg3 = _pasta_para_criar(seg2, f"{enc}_{ver_obra}_{ver_plano}", nome_seg3)
    return Path(_normalizar_path_windows(str(seg3)))


def caminho_versao_de_processo_existente(
    session: Session, processo: Producao
) -> Optional[Path]:
    """Pasta desta obra tal como existe no servidor (None quando nao existe).

    Ordem: caminho calculado -> ``pasta_servidor`` gravada -> procura pelo
    prefixo numerico. So a ultima toca no servidor a listar pastas.
    """
    esperado = caminho_versao_de_processo(session, processo)
    if _e_pasta(esperado):
        return esperado

    guardada = str(getattr(processo, "pasta_servidor", "") or "").strip()
    if guardada:
        caminho_guardado = Path(_normalizar_path_windows(guardada))
        if _e_pasta(caminho_guardado):
            return caminho_guardado

    return encontrar_caminho_versao(
        session,
        ano=processo.ano,
        tipo_pasta=processo.tipo_pasta,
        num_enc_phc=processo.num_enc_phc,
        versao_obra=processo.versao_obra,
        versao_plano=processo.versao_plano,
        nome_simplex=processo.nome_cliente_simplex,
        nome_cliente=processo.nome_cliente,
        ref_cliente=processo.ref_cliente,
    )


def pasta_de_outro_cliente(caminho: Path | str, processo: Producao) -> str:
    """Nome da pasta (das 3 da obra) que parece ser de OUTRO cliente; "" se nenhuma.

    A procura no servidor e' pelo prefixo numerico, e o numero da encomenda
    repete-se todos os anos: com o ano errado, a obra ``0001`` da JF_VIVA
    ficou ligada a pasta ``0001_PCTS`` (02-01-2027). Nomes que so' diferem no
    fim (``WERNAGEN`` / ``WERNAGEN__IMOB``, nomes truncados) contam como o
    mesmo cliente.
    """
    esperados = segmentos_pasta(
        processo.num_enc_phc,
        processo.versao_obra,
        processo.versao_plano,
        nome_simplex=processo.nome_cliente_simplex,
        nome_cliente=processo.nome_cliente,
        ref_cliente=processo.ref_cliente,
    )
    prefixo = rf"^{re.escape(_num_enc_norm(processo.num_enc_phc))}(?:{_SEP_PATTERN}\d{{2}}){{0,2}}"

    def _cliente(nome: str) -> str:
        return re.sub(r"[^a-z0-9]", "", re.sub(prefixo, "", str(nome)).casefold())

    for real, esperado in zip(Path(str(caminho)).parts[-3:], esperados):
        a, b = _cliente(real), _cliente(esperado)
        if a and b and not (a.startswith(b) or b.startswith(a)):
            return real
    return ""


#: Aviso dos botoes que precisam da pasta da obra (Lista Material, CUT-RITE...).
#: O antigo mandava usar «Novo Processo / Nova Versao», que com a obra ja
#: criada recusava ou abria uma versao 02.
AVISO_PASTA_OBRA_EM_FALTA = (
    "Não encontrei a pasta desta obra no servidor.\n\n"
    "Carregue em «Abrir», ao lado da «Pasta da obra», para a criar com o "
    "nome certo, e volte a tentar."
)


def garantir_pasta_servidor(session: Session, processo: Producao) -> str:
    """Pasta gravada na obra; se faltar, grava a que ja existe no servidor.

    A ``pasta_servidor`` so era gravada quando era o Martelo a criar a pasta.
    Se outra ferramenta (ou alguem a mao) a tinha criado antes do «Converter
    Orcamento», a obra ficava sem caminho: o ecra mostrava a pasta, mas a
    Lista Material, o CUT-RITE e o resumo PDF diziam «Pasta do processo em
    falta» (obra 26.1538, setembro de 2026).

    So preenche quando esta vazia -- um caminho ja gravado nunca e' trocado.
    Devolve "" quando nao ha pasta gravada nem encontrada no servidor.
    """
    guardada = str(getattr(processo, "pasta_servidor", "") or "").strip()
    if guardada:
        return guardada
    encontrada = caminho_versao_de_processo_existente(session, processo)
    # Pasta de outro cliente (mesmo numero, ano errado): nunca se liga sozinha.
    if encontrada is None or pasta_de_outro_cliente(encontrada, processo):
        return ""
    processo.pasta_servidor = str(encontrada)
    session.commit()
    return processo.pasta_servidor


# Codigos do Windows que chegam nos OSError quando se toca no servidor.
_WINERROR_ACESSO_NEGADO = 5
_WINERROR_SESSAO_RECUSADA = 1385  # ERROR_LOGON_TYPE_NOT_GRANTED
_WINERRORS_SERVIDOR_SEM_RESPOSTA = {53, 64, 67, 1231}


def _conta_windows_em_uso() -> str:
    return (os.getenv("USERNAME") or "").strip() or "?"


def explicar_erro_pasta_servidor(
    exc: OSError, caminho, *, acao: str = "criar a pasta"
) -> str:
    r"""Traduzir para portugues o erro do Windows ao mexer nas pastas do servidor.

    O caso que motivou isto (setembro de 2026, PC do Bruno): o Martelo tinha
    ficado a correr com a conta ``ADMIN_<pessoa>`` por ter sido instalado com
    "Executar como administrador". Essa conta nao tem sessao no servidor, e o
    Novo Modelo/Versao mostrava ``[WinError 1385] Falha de inicio de sessao``
    -- que ninguem percebia. A solucao e' so' reabrir pelo atalho normal.
    """
    winerror = getattr(exc, "winerror", None)
    conta = _conta_windows_em_uso()
    if winerror == _WINERROR_SESSAO_RECUSADA:
        return (
            f"Não foi possível {acao} no servidor: o Windows recusou a conta com "
            f"que o Martelo está a correr neste PC («{conta}»). (erro 1385)\n\n"
            "Isto acontece quando o Martelo foi aberto como administrador — por "
            "exemplo no fim de uma instalação feita com botão direito → "
            "«Executar como administrador». Fica então a correr com a conta "
            "ADMIN_<pessoa>, que não tem acesso às pastas do servidor.\n\n"
            "Como resolver: feche o Martelo e volte a abri-lo pelo atalho normal "
            "(duplo clique, sem botão direito).\n\n"
            f"Pasta: {caminho}"
        )
    if winerror == _WINERROR_ACESSO_NEGADO or isinstance(exc, PermissionError):
        return (
            f"Não foi possível {acao} no servidor: a conta do Windows «{conta}» "
            "não tem permissão nesta pasta.\n\n"
            "Peça a quem gere o servidor para dar acesso a esta conta.\n\n"
            f"Pasta: {caminho}"
        )
    if winerror in _WINERRORS_SERVIDOR_SEM_RESPOSTA:
        return (
            f"Não foi possível {acao}: o servidor não responde.\n\n"
            "Verifique se este PC tem rede e se o servidor está ligado.\n\n"
            f"Pasta: {caminho}\n({exc})"
        )
    return f"Não foi possível {acao} no servidor:\n{caminho}\n\n{exc}"


def verificar_acesso_pastas_servidor(
    session: Session,
    *,
    ano: str | int,
    tipo_pasta: Optional[str],
    base_dir: str | Path | None = None,
) -> Optional[str]:
    """None quando as pastas de producao se deixam ler; senao, a explicacao.

    A listagem das pastas (``listar_pastas_enc_arvore``) engole os erros e
    devolve vazio, para que um servidor lento nao parta os menus. So' que um
    "vazio" por falta de acesso passava por "esta encomenda ainda nao tem
    pastas": as verificacoes de duplicados nao travavam nada e o erro so'
    aparecia no fim, ao criar a pasta. Isto separa os dois casos.

    Uma pasta do ano ou do tipo que ainda nao exista nao e' problema (cria-se);
    so' conta como falha quando nem a pasta base de producao se deixa ler.
    """
    base = Path(_normalizar_path_windows(_resolve_base_dir(session, base_dir)))
    root = _producao_root_dir(session, ano=ano, tipo_pasta=tipo_pasta, base_dir=base_dir)
    for pasta in (root, base):
        try:
            with os.scandir(pasta) as entradas:
                next(entradas, None)
            return None
        except FileNotFoundError:
            continue
        except OSError as exc:
            return explicar_erro_pasta_servidor(
                exc, pasta, acao="ler as pastas de produção"
            )
    return (
        "Não foi possível encontrar a pasta de produção no servidor:\n"
        f"{base}\n\n"
        "O servidor pode estar desligado ou este PC sem rede — ou o caminho em "
        "Configurações → Caminhos do Sistema está errado."
    )


def criar_pasta_versao(caminho: Path, *, exist_ok: bool = True) -> Path:
    try:
        caminho.mkdir(parents=True, exist_ok=exist_ok)
    except OSError as exc:
        raise OSError(explicar_erro_pasta_servidor(exc, caminho)) from exc
    return caminho


def preview_conteudo_pasta(caminho: Path, limite: int = 25) -> str:
    """Return a read-only preview of the first entries in a folder."""
    path = Path(caminho)
    try:
        if not path.exists():
            return "(pasta inexistente)"
        if not path.is_dir():
            return "(nao e uma pasta)"
        entries = sorted(path.iterdir(), key=lambda item: item.name.casefold())
    except OSError as exc:
        return f"(nao foi possivel listar a pasta: {exc})"

    if not entries:
        return "(pasta vazia)"

    limite = max(1, int(limite or 1))
    linhas = []
    for entry in entries[:limite]:
        try:
            prefixo = "[DIR]" if entry.is_dir() else "[FIC]"
        except OSError:
            prefixo = "[?]"
        linhas.append(f"{prefixo} {entry.name}")
    restantes = len(entries) - limite
    if restantes > 0:
        linhas.append(f"... mais {restantes} item(ns)")
    return "\n".join(linhas)


def validar_pasta_versao(
    session: Session,
    caminho: Path,
    *,
    nome_esperado: str,
) -> tuple[Path, Path]:
    """Strict safety checks before removing a version folder; deletes nothing."""
    path = Path(caminho)
    expected_name = str(nome_esperado or "").strip()
    if not expected_name:
        raise ValueError("Nome esperado da pasta de versao em falta.")

    try:
        resolved_path = path.resolve(strict=True)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Pasta de versao inexistente: {path}") from exc
    except OSError as exc:
        raise OSError(f"Nao foi possivel resolver a pasta de versao: {path} ({exc})") from exc

    if not resolved_path.is_dir():
        raise ValueError(f"O caminho nao e uma pasta: {resolved_path}")
    if resolved_path.name != expected_name:
        raise ValueError(
            "Nome da pasta de versao inesperado: "
            f"{resolved_path.name!r} (esperado {expected_name!r})."
        )

    base_path = Path(resolver_base_dir(session))
    try:
        resolved_base = base_path.resolve(strict=True)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Pasta base de producao inexistente: {base_path}") from exc
    except OSError as exc:
        raise OSError(f"Nao foi possivel resolver a pasta base de producao: {base_path} ({exc})") from exc

    if resolved_path == resolved_base or not resolved_path.is_relative_to(resolved_base):
        raise ValueError(
            "A pasta de versao esta fora da pasta base de producao: "
            f"{resolved_path}"
        )
    return resolved_path, resolved_base


def eliminar_pasta_versao(
    session: Session,
    caminho: Path,
    *,
    nome_esperado: str,
) -> None:
    """Permanently remove one version folder after strict safety checks."""
    resolved_path, resolved_base = validar_pasta_versao(
        session, caminho, nome_esperado=nome_esperado
    )

    try:
        shutil.rmtree(resolved_path)
    except PermissionError as exc:
        raise PermissionError(
            f"Falha ao apagar a pasta de versao: {resolved_path} "
            "(sem permissao ou ficheiro em uso?)"
        ) from exc
    except OSError as exc:
        raise OSError(f"Falha ao apagar a pasta de versao: {resolved_path} ({exc})") from exc

    _remover_pais_vazios(resolved_path, resolved_base)


def _remover_pais_vazios(caminho_removido: Path, base_dir: Path) -> None:
    """Remove seg2 and seg1 only if they became empty and stay inside base."""
    for parent in (caminho_removido.parent, caminho_removido.parent.parent):
        try:
            if not parent.exists():
                continue
            resolved_parent = parent.resolve(strict=True)
        except OSError:
            continue

        if resolved_parent == base_dir or not resolved_parent.is_relative_to(base_dir):
            continue

        try:
            next(resolved_parent.iterdir())
        except StopIteration:
            try:
                resolved_parent.rmdir()
            except OSError:
                pass
        except OSError:
            pass


def resolver_base_dir(session: Session) -> str:
    """Return the configured production base directory, normalized."""
    return _resolve_base_dir(session, None)


def arvore_pastas_processo(
    session: Session,
    *,
    ano,
    num_enc_phc,
    tipo_pasta,
) -> tuple[str, ArvorePastasProcesso]:
    """Return the read-only folder tree for one production process."""
    prefix = _num_enc_norm(num_enc_phc)
    root_path, arvore = listar_pastas_enc_arvore(
        session,
        ano=ano,
        num_enc_phc=prefix,
        tipo_pasta=tipo_pasta,
        max_nodes=MAX_NOS_ARVORE,
    )
    return root_path, arvore


def _norm_enc(num_enc: str | int | None) -> str:
    return _num_enc_norm(num_enc)


def _tipo_dir(tipo_pasta: str | None) -> str:
    return _pasta_tipo_dir(tipo_pasta)
