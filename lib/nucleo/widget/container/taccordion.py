"""Painéis que abrem e fecham, um embaixo do outro. Todos começam fechados.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.base.telement import TElement, desenhar


class TAccordion(TElement):
    def __init__(self) -> None:
        super().__init__("div")
        self._pages: list[tuple[str, Any]] = []

    def append_page(self, title: str, object: Any) -> None:
        self._pages.append((title, object))

    def _props(self) -> dict[str, Any]:
        return {
            "pages": [{"title": titulo, "children": desenhar([objeto])} for titulo, objeto in self._pages]
        }
