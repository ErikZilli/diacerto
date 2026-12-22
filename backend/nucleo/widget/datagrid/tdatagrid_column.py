"""Coluna do datagrid. Mínimo da F2: agrupamento, total e busca entram na F3.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any

from nucleo.control.taction import TAction

if TYPE_CHECKING:
    from nucleo.widget.datagrid.tdatagrid_action import TDataGridAction


class TDataGridColumn:
    def __init__(self, name: str, label: str, align: str = "left", width: int | str | None = None) -> None:
        """`name` é uma coluna ou um modelo, como `{cidade->nome}`."""
        self._name, self._label, self._align, self._width = name, label, align, width
        self._action: TAction | None = None
        self._edit_action: TDataGridAction | None = None
        self._transformer: Callable[..., Any] | None = None
        self._visible = True
        self._printable = True
        self._auto_hide: int | None = None

    def get_name(self) -> str:
        return self._name

    def get_label(self) -> str:
        return self._label

    def set_label(self, label: str) -> None:
        self._label = label

    def get_align(self) -> str:
        return self._align

    def get_width(self) -> int | str | None:
        return self._width

    def set_visibility(self, bool: bool) -> None:
        self._visible = bool

    def is_visible(self) -> bool:
        return self._visible

    def disable_printing(self) -> None:
        self._printable = False

    def is_printable(self) -> bool:
        return self._printable

    def enable_auto_hide(self, width: int) -> None:
        """Some quando a janela tem essa largura ou menos."""
        self._auto_hide = width

    def get_auto_hide(self) -> int | None:
        return self._auto_hide

    def set_action(self, action: TAction, parameters: Mapping[str, Any] | None = None) -> None:
        """Clique no título. Para ordenar, dê o parâmetro `order`."""
        for nome, valor in (parameters or {}).items():
            action.set_parameter(nome, valor)
        self._action = action

    def get_action(self) -> TAction | None:
        return self._action

    def remove_action(self) -> None:
        self._action = None

    def set_edit_action(self, edit_action: TDataGridAction) -> None:
        self._edit_action = edit_action

    def get_edit_action(self) -> TDataGridAction | None:
        return self._edit_action

    def set_transformer(self, callback: Callable[..., Any]) -> None:
        """`callback(valor, objeto, linha)`. Pode devolver texto ou TElement."""
        self._transformer = callback

    def get_transformer(self) -> Callable[..., Any] | None:
        return self._transformer
