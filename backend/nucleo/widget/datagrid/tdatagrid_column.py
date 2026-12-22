"""Coluna do datagrid. Mínimo da F2: agrupamento, total e busca entram na F3.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator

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
        self._searchable = False
        self._total_function: str | None = None
        self._total_callback: Callable[..., Any] | None = None
        self._total_function_label: str | None = None
        self._total_transformed = True
        self._total_mask: tuple[str, int, str, str] | None = None

    def set_name(self, name: str) -> None:
        self._name = name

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

    def enable_search(self) -> None:
        """Campo no título que filtra as linhas da página atual, no navegador."""
        self._searchable = True

    def is_searchable(self) -> bool:
        return self._searchable

    def enable_total(
        self,
        function: str,
        prefix: str | None = None,
        decimals: int = 2,
        decimal_separator: str = ",",
        thousand_separator: str = ".",
        total_function_label: str | None = None,
    ) -> None:
        """Total no rodapé e nos grupos: `sum`, `min`, `max`, `avg` ou `count`.

        O número sai no formato pedido, menos se a coluna tiver transformador: aí é ele que formata.
        """
        from nucleo.widget.datagrid.grupos import numeros

        funcoes: dict[str, tuple[str, Callable[[list[Any]], Any]]] = {
            "sum": ("Sum", lambda valores: sum(numeros(valores))),
            "min": ("Min", lambda valores: min((v for v in valores if v is not None), default=None)),
            "max": ("Max", lambda valores: max((v for v in valores if v is not None), default=None)),
            "avg": ("Average", lambda valores: sum(numeros(valores)) / len(valores) if valores else 0),
            "count": ("Count", len),
        }
        self._total_function = function
        self._total_function_label = total_function_label
        self._total_mask = (prefix or "", decimals, decimal_separator, thousand_separator)
        if function in funcoes:
            nome, conta = funcoes[function]
            self.set_total_function(conta)
            self._total_function_label = f"{AdiantiCoreTranslator.translate(nome)}: "

    def set_total_function(self, callback: Callable[..., Any], apply_transformer: bool = True) -> None:
        """`callback(valores, objetos)`."""
        self._total_callback, self._total_transformed = callback, apply_transformer

    def get_total_callback(self) -> Callable[..., Any] | None:
        return self._total_callback

    def get_total_function(self) -> str | None:
        return self._total_function

    def get_total_mask(self) -> str | None:
        if self._total_mask is None:
            return None
        prefixo, casas, decimal, milhar = self._total_mask
        return f"{prefixo}:{casas}{decimal}{milhar}"

    def get_total_function_label(self) -> str | None:
        return self._total_function_label

    def total_transformed(self) -> bool:
        return self._total_transformed

    def format_total(self, value: Any) -> Any:
        """Número na máscara do `enable_total`. A contagem não leva casas."""
        numerico = isinstance(value, int | float | Decimal) and not isinstance(value, bool)
        if self._total_mask is None or not numerico:
            return value
        prefixo, casas, decimal, milhar = self._total_mask
        texto = f"{value:,.{0 if self._total_function == 'count' else casas}f}"
        return prefixo + texto.translate({ord(","): milhar, ord("."): decimal})
