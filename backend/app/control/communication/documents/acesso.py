"""O que as telas de documentos dividem: quem vê o quê, tipos de arquivo e a volta para a lista.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import eh_o_usuario_da_sessao, onde, usuario_da_sessao
from app.model.communication.documents.SystemDocument import SystemDocument
from app.model.communication.documents.SystemFolder import SystemFolder
from nucleo.control import TWindow
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.excecoes import NaoEncontradoError, NucleoError, PermissaoNegadaError
from nucleo.registry import TSession
from nucleo.widget.dialog import TToast

IMAGENS = frozenset({"jpg", "jpeg", "png", "gif", "webp"})
TEXTOS = frozenset({"txt", "sql", "html", "csv", "md"})
_MAIOR_TEXTO = 1024 * 1024
_ICONES = {
    "pdf": "far:file-pdf red",
    "doc": "far:file-word blue",
    "docx": "far:file-word blue",
    "odt": "far:file-word blue",
    "xls": "far:file-excel green",
    "xlsx": "far:file-excel green",
    "ods": "far:file-excel green",
    "csv": "far:file-excel green",
    "ppt": "far:file-powerpoint orange",
    "pptx": "far:file-powerpoint orange",
    "zip": "far:file-zipper gray",
    "rar": "far:file-zipper gray",
    "7z": "far:file-zipper gray",
    "txt": "far:file-lines blue",
    "md": "far:file-lines blue",
    "sql": "far:file-code blue",
    "html": "far:file-code blue",
    "mp3": "far:file-audio blue",
    "mp4": "far:file-video blue",
}


def quem_sou() -> tuple[int, list[int]]:
    return int(usuario_da_sessao()), [int(id) for id in TSession.get_value("usergroupids") or ()]


# --- acesso. Tudo aqui usa a transação atual -------------------------------------------------------------


def no_lixo(item: Any) -> bool:
    """Está na lixeira, ou dentro de uma pasta que está."""
    if item.in_trash == "Y":
        return True
    mae = item.get_system_folder() if isinstance(item, SystemDocument) else item.get_system_folder_parent()
    return mae is not None and mae.is_trashed()


def que_vejo(tipo: Any, id: int) -> Any:
    """Arquivo ou pasta. O que não é da pessoa responde o mesmo que um que não existe."""
    modelo = {"file": SystemDocument, "folder": SystemFolder}.get(str(tipo))
    item = onde(modelo, id=id).first() if modelo else None
    if item is not None and (
        eh_o_usuario_da_sessao(item.system_user_id)
        or (item.has_permission(*quem_sou()) and not no_lixo(item))
    ):
        return item
    raise NaoEncontradoError(_t("Record not found"))


def meu(tipo: Any, id: int) -> Any:
    """O mesmo, e só o dono: para mudar, mover, compartilhar e excluir."""
    item = que_vejo(tipo, id)
    if not eh_o_usuario_da_sessao(item.system_user_id):
        raise PermissaoNegadaError(_t("Permission denied"))
    return item


def minha_pasta(id: Any) -> int | None:
    """Pasta onde gravar. Vazio é a raiz. Só vale uma do dono, fora da lixeira."""
    if id in (None, ""):
        return None
    pasta = meu("folder", int(id) if str(id).isdecimal() else 0)
    if no_lixo(pasta):
        raise NaoEncontradoError(_t("Record not found"))
    return int(pasta.id)


def conferir_nome(nome: Any, mae: int | None, fora: Any = None) -> None:
    """Uma pasta com cada nome em cada lugar."""
    for pasta in onde(SystemFolder, system_user_id=usuario_da_sessao(), name=nome).load():
        if pasta.system_folder_parent_id == mae and pasta.in_trash != "Y" and str(pasta.id) != str(fora):
            raise NucleoError(_t("This folder already exists"))


# --- arquivo ---------------------------------------------------------------------------------------------


def extensao(documento: SystemDocument) -> str:
    """Sem ponto e em minúscula. O texto escrito aqui dentro não tem arquivo: vazio."""
    return Path(str(documento.filename or "")).suffix.lstrip(".").lower()


def icone_do(documento: SystemDocument) -> str:
    if not documento.filename:
        return "far:file-code blue" if documento.content_type == "html" else "far:file-lines blue"
    tipo = extensao(documento)
    return "far:file-image blue" if tipo in IMAGENS else _ICONES.get(tipo, "far:file gray")


def eh_texto(documento: SystemDocument) -> bool:
    """Dá para ler e editar na tela?"""
    if not documento.filename:
        return True
    arquivo = documento.get_file()
    return extensao(documento) in TEXTOS and arquivo is not None and arquivo.stat().st_size <= _MAIOR_TEXTO


def eh_html(documento: SystemDocument) -> bool:
    return documento.content_type == "html" if not documento.filename else extensao(documento) == "html"


def ler_texto(documento: SystemDocument) -> str:
    arquivo = documento.get_file()
    if arquivo is None:
        return str(documento.content or "")
    dados = arquivo.read_bytes()
    try:
        return dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        return dados.decode("cp1252", "replace")  # texto salvo por programa antigo do Windows


# --- depois de gravar ------------------------------------------------------------------------------------


def voltar_para_a_lista(**lugar: Any) -> None:
    """Sem `lugar`, volta para onde a pessoa estava."""
    TToast.show("success", _t("Record saved"))
    TWindow.close_window()
    AdiantiCoreApplication.load_page("SystemDriveList", "on_load" if lugar else "on_reload", lugar)
