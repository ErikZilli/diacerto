"""Árvore de pastas e itens.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from nucleo.control.taction import TAction
from nucleo.util.std_class import StdClass, is_scalar, to_text
from nucleo.widget.base.telement import TElement
from nucleo.widget.util.comum import compacto, conteudo, icone

Transformador = Callable[[StdClass], Any]


class TTreeView(TElement):
    def __init__(self) -> None:
        super().__init__("div")
        self._icon: Any = None
        self._action: TAction | None = None
        self._collapsed = False
        self._width: Any = None
        self._transformer: Transformador | None = None
        self._folder_transformer: Transformador | None = None
        self._items: list[dict[str, Any]] = []

    def set_transformer(self, callback: Transformador) -> None:
        """Recebe o item com `key`, `label` e `icon`, e devolve o mesmo mudado ou um componente."""
        self._transformer = callback

    def set_folder_transformer(self, callback: Transformador) -> None:
        """Igual a `set_transformer`, para pasta. Pasta não pode virar componente."""
        self._folder_transformer = callback

    def set_size(self, width: Any) -> None:
        self._width = width

    def set_item_icon(self, icon: Any) -> None:
        self._icon = icon

    def set_item_action(self, action: TAction) -> None:
        """Recebe `key` e `value` do item escolhido."""
        self._action = action

    def collapse(self) -> None:
        self._collapsed = True

    def from_array(self, tree: Mapping[Any, Any] | list[Any] | None) -> None:
        """Chame depois de definir os transformadores. Dicionário ou lista dentro vira pasta."""
        self._items = [self._item(chave, valor) for chave, valor in _pares(tree or {})]

    def _item(self, chave: Any, valor: Any) -> dict[str, Any]:
        if isinstance(valor, Mapping | list | tuple):
            item = StdClass(key=to_text(chave), label=to_text(chave))
            if self._folder_transformer:
                item = self._folder_transformer(item) or item
            return {**_campos(item), "items": [self._item(c, v) for c, v in _pares(valor)]}
        if not is_scalar(valor) and valor is not None:
            return {"children": conteudo(valor)}
        item = StdClass(key=to_text(chave), label=to_text(valor))
        pronto = (self._transformer(item) or item) if self._transformer else item
        return _campos(pronto) if isinstance(pronto, StdClass) else {"children": conteudo(pronto)}

    def _props(self) -> dict[str, Any]:
        return {
            "items": self._items,
            "collapsed": self._collapsed or None,
            "width": self._width,
            "item_icon": icone(self._icon),
            "item_action": self._action.to_json() if self._action else None,
        }


def _pares(valor: Any) -> list[tuple[Any, Any]]:
    return list(valor.items() if isinstance(valor, Mapping) else enumerate(valor))


def _campos(item: StdClass) -> dict[str, Any]:
    return compacto({"key": item.key, "label": to_text(item.label), "icon": icone(item.icon)})
