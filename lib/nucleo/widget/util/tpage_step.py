"""Etapas de um cadastro longo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.control.taction import TAction
from nucleo.widget.base.telement import TElement
from nucleo.widget.util.comum import compacto


class TPageStep(TElement):
    def __init__(self) -> None:
        super().__init__("div")
        self._items: dict[str, TAction | None] = {}
        self._selected: str | None = None

    def add_item(self, title: str, action: TAction | None = None) -> None:
        self._items[title] = action

    def select(self, title: str) -> None:
        """As etapas antes desta aparecem como prontas."""
        self._selected = title

    def _props(self) -> dict[str, Any]:
        itens = [compacto({"label": r, "action": a.to_json() if a else None}) for r, a in self._items.items()]
        return {"items": itens, "selected": self._selected}
