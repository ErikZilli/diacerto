"""Aviso que some sozinho.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from nucleo.core.contexto import emitir_comando


class TToast:
    @staticmethod
    def show(type: str, message: str, place: str = "bottom center", icon: str | None = None) -> None:
        """`type`: show, info, success, warning ou error."""
        emitir_comando("toast", kind=type, text=message, place=place, icon=icon)
