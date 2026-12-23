"""Envio de arquivo. Quem recebe é `/engine/upload`; aqui ficam a assinatura e os limites.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any, BinaryIO

from nucleo.core.arquivos import assinar_envio, guardar_envio, tamanho_maximo

_SUFIXOS = "KMGTP"


class AdiantiUploaderService:
    @staticmethod
    def assinar(name: str, extensions: Iterable[str] | None = None, limit_mb: float | None = None) -> str:
        """`params.signed` do campo de arquivo `name`, válido só para a página atual."""
        return assinar_envio(name, list(extensions) if extensions else None, limit_mb)

    @staticmethod
    def guardar(file: BinaryIO, file_name: str, name: str, signed: Any) -> dict[str, str]:
        """O `show` da origem: confere, guarda e devolve `{file_name, upload_id}`.

        O nome no disco é sorteado, e o cliente só recebe um código que vale uma vez.
        """
        return guardar_envio(file, file_name, name, signed)

    @staticmethod
    def get_maximum_file_upload_size() -> int:
        """Em bytes."""
        return tamanho_maximo()

    @staticmethod
    def get_maximum_file_upload_size_formatted() -> str:
        return f"{tamanho_maximo() / 1024 / 1024:g} MB"

    @staticmethod
    def convert_size_to_bytes(size: str | int) -> int:
        """`"8M"` vira 8388608."""
        texto = str(size).strip().upper()
        if not texto or texto[-1] not in _SUFIXOS:
            return int(texto or 0)
        return int(float(texto[:-1]) * 1024 ** (_SUFIXOS.index(texto[-1]) + 1))
