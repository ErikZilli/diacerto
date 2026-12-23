"""Tipos que o envio de documento aceita e o ícone de cada um.

Quem recebe, confere e guarda o arquivo é o AdiantiUploaderService, em `/engine/upload`. Quem entrega é o
endereço assinado de `/engine/download`, que confere o acesso de novo a cada vez: faz o papel do
SystemDocumentDownloaderService da origem, que lia qualquer caminho que recebesse.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from pathlib import PurePath

IMAGES = frozenset({"jpg", "jpeg", "png", "gif", "webp"})
_ICONS = {
    "far:file-pdf red": "pdf",
    "far:file-word blue": "doc docx odt rtf",
    "far:file-excel green": "xls xlsx ods csv",
    "far:file-powerpoint orange": "ppt pptx",
    "far:file-zipper gray": "zip rar 7z bz bz2 tar",
    "far:file-lines blue": "txt md",
    "far:file-code blue": "html sql xml",
    "far:file-audio blue": "mp3",
    "far:file-video blue": "mp4",
    "far:file-image blue": f"svg {' '.join(sorted(IMAGES))}",
}
_BY_EXTENSION = {extension: icon for icon, names in _ICONS.items() for extension in names.split()}


class SystemDocumentUploaderService:
    EXTENSIONS = tuple(sorted(_BY_EXTENSION))

    @staticmethod
    def get_font_awesome_icon(file_path: str) -> str:
        extensao = PurePath(file_path).suffix.lstrip(".").lower()
        return _BY_EXTENSION.get(extensao, "far:file gray")
