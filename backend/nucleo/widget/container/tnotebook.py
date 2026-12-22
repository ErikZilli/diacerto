"""Abas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.control.taction import TAction
from nucleo.widget.base.telement import TElement, desenhar


class TNotebook(TElement):
    def __init__(self, width: Any = None, height: Any = None) -> None:
        super().__init__("div")
        self._width, self._height = width, height
        self._pages: dict[str, Any] = {}
        self._current_page = 0
        self._tabs_visible = True
        self._tabs_sensitive = True
        self._tab_action: TAction | None = None

    def set_tabs_visibility(self, visible: bool) -> None:
        self._tabs_visible = visible

    def set_tabs_sensibility(self, sensibility: bool) -> None:
        """False deixa as abas à vista, mas sem clique."""
        self._tabs_sensitive = sensibility

    def get_id(self) -> Any:
        return self.get_property("id")

    def set_size(self, width: Any, height: Any) -> None:
        self._width, self._height = width, height

    def get_size(self) -> tuple[Any, Any]:
        return self._width, self._height

    def set_current_page(self, i: int) -> None:
        """A primeira é 0."""
        self._current_page = i

    def get_current_page(self) -> int:
        return self._current_page

    def append_page(self, title: str, object: Any) -> None:
        self._pages[title] = object

    def get_page_count(self) -> int:
        return len(self._pages)

    def set_tab_action(self, action: TAction) -> None:
        """Roda na troca de aba, com `current_page` nos parâmetros."""
        self._tab_action = action

    def _props(self) -> dict[str, Any]:
        return {
            "pages": [{"title": t, "children": desenhar([objeto])} for t, objeto in self._pages.items()],
            "current_page": self._current_page or None,
            "tabs_visible": None if self._tabs_visible else False,
            "tabs_sensitive": None if self._tabs_sensitive else False,
            "tab_action": self._tab_action.to_json() if self._tab_action else None,
        }
