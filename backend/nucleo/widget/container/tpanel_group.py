"""Painel com título, corpo e rodapé. Mínimo da F2; o resto entra na F3.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.base.telement import TElement, desenhar


class TPanelGroup(TElement):
    def __init__(self, title: str | None = None) -> None:
        super().__init__("div")
        self._title = title
        self._header: list[Any] = []
        self._footer: list[Any] = []

    @classmethod
    def pack(cls, title: str | None, element: Any, footer: Any = None) -> TPanelGroup:
        painel = cls(title)
        painel.add(element)
        if footer is not None:
            painel.add_footer(footer)
        return painel

    def set_title(self, title: str) -> None:
        self._title = title

    def add_header_widget(self, widget: Any) -> None:
        self._header.append(widget)

    def add_footer(self, footer: Any) -> None:
        self._footer.append(footer)

    def _props(self) -> dict[str, Any]:
        return {
            "title": self._title,
            "header_actions": desenhar(self._header) or None,
            "footer": desenhar(self._footer) or None,
        }
