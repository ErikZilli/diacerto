"""Três pontos de carregando.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.util.endereco import cor_segura
from nucleo.widget.base.telement import TElement


class TMiniLoader(TElement):
    def __init__(self, size: Any = 12, color: str | None = None) -> None:
        super().__init__("div")
        self._size = size
        self._color = color

    def _props(self) -> dict[str, Any]:
        return {"size": int(self._size) if self._size else None, "color": cor_segura(self._color)}
