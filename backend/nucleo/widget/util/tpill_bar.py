"""Barra de escolha em botões arredondados.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.util.tpage_step import TPageStep


class TPillBar(TPageStep):
    def __init__(self) -> None:
        super().__init__()
        self._selected_index: int | None = None

    def select(self, title: str) -> None:
        self._selected, self._selected_index = title, None

    def select_index(self, index: int) -> None:
        self._selected, self._selected_index = None, index

    def _props(self) -> dict[str, Any]:
        return {**super()._props(), "selected_index": self._selected_index}
