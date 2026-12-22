"""Datagrid com atalhos para coluna e ação.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from nucleo.control.taction import TAction
from nucleo.widget.datagrid.tdatagrid import TDataGrid
from nucleo.widget.datagrid.tdatagrid_action import TDataGridAction
from nucleo.widget.datagrid.tdatagrid_column import TDataGridColumn


class TQuickGrid(TDataGrid):
    def _tipo(self) -> str:
        return "TDataGrid"

    def add_quick_column(
        self,
        label: str,
        name: str,
        align: str = "left",
        size: Any = 200,
        action: TAction | None = None,
        param: tuple[str, Any] | None = None,
    ) -> TDataGridColumn:
        """`param` é um par a mais nos parâmetros da ação do título: `("order", "nome")`."""
        coluna = TDataGridColumn(name, label, align, size)
        if action is not None:
            coluna.set_action(action.clone_with_parameters(dict([param]) if param else None))
        return self.add_column(coluna)

    def add_quick_action(
        self, label: str, action: TDataGridAction, field: str | Iterable[str], icon: str | None = None
    ) -> TDataGridAction:
        if isinstance(field, str):
            action.set_field(field)
        else:
            action.set_fields(list(field))
        self.add_action(action, label, icon or "")
        return action
