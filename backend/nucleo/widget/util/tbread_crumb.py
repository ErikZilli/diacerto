"""Caminho da página: Cadastros > Clientes.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any, Self

from nucleo.control.taction import TAction
from nucleo.widget.base.telement import TElement
from nucleo.widget.util.comum import compacto


class TBreadCrumb(TElement):
    def __init__(self) -> None:
        super().__init__("div")
        self._items: list[tuple[str, TAction | None]] = []
        self._selected: str | None = None

    @classmethod
    def create(cls, options: Iterable[str]) -> Self:
        caminho = cls()
        for opcao in options:
            caminho.add_item(opcao)
        return caminho

    def add_item(self, path: str, last: bool = False, action: TAction | None = None) -> None:
        """O último não leva ação."""
        self._items.append((path, None if last else action))

    def select(self, path: str) -> None:
        self._selected = path

    def _props(self) -> dict[str, Any]:
        itens = [compacto({"label": r, "action": a.to_json() if a else None}) for r, a in self._items]
        return {"items": itens, "selected": self._selected}
