"""Ações da linha juntas em um menu.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.datagrid.tdatagrid_action import TDataGridAction


class TDataGridActionGroup:
    def __init__(self, label: str, icon: str | None = None) -> None:
        self._label, self._icon = label, icon
        self._items: list[TDataGridAction | dict[str, Any]] = []

    def get_label(self) -> str:
        return self._label

    def get_icon(self) -> str | None:
        return self._icon

    def add_action(self, action: TDataGridAction) -> None:
        self._items.append(action)

    def add_separator(self) -> None:
        self._items.append({"separator": True})

    def add_header(self, header: str) -> None:
        self._items.append({"header": header})

    def get_items(self) -> list[TDataGridAction | dict[str, Any]]:
        """Ações, `{"header": texto}` e `{"separator": True}`, na ordem em que aparecem."""
        return self._items

    def get_actions(self) -> dict[int, TDataGridAction]:
        """Ações pela posição no menu."""
        return {i: item for i, item in enumerate(self._items) if isinstance(item, TDataGridAction)}

    def get_headers(self) -> dict[int, str]:
        return {i: x["header"] for i, x in enumerate(self._items) if isinstance(x, dict) and "header" in x}

    def get_separators(self) -> dict[int, bool]:
        return {i: True for i, x in enumerate(self._items) if isinstance(x, dict) and "separator" in x}
