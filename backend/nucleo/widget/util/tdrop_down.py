"""Botão que abre uma lista de ações.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

from nucleo.widget.base.telement import TElement
from nucleo.widget.util.comum import compacto, icone, item_de_menu


class TDropDown(TElement):
    def __init__(
        self, label: str, icon: Any = None, use_caret: bool = False, title: str = "", height: Any = None
    ) -> None:
        """`height` existe por compatibilidade: a lista já rola sozinha quando não cabe na tela."""
        super().__init__("div")
        self._label = label
        self._icon = icon
        self._caret = use_caret
        self._title = title
        self._class: str | None = None
        self._size: str | None = None
        self._items: list[dict[str, Any]] = []

    def set_pull_side(self, side: str) -> None:
        """Existe por compatibilidade: o cliente escolhe o lado em que a lista cabe."""

    def set_button_size(self, size: str) -> None:
        self._size = f"btn-{size}"

    def set_button_class(self, class_name: str) -> None:
        self._class, self._size = class_name, None

    def add_action(
        self, title: str, action: Any, icon: Any = None, popover: str = "", add: bool = True
    ) -> dict[str, Any]:
        """`action` é um TAction ou o nome de uma função registrada no cliente. Devolve o item."""
        return self._guardar(item_de_menu(title, action, icon, popover), add)

    def add_post_action(
        self, title: str, action: Any, form: str, icon: Any = None, popover: str = "", add: bool = True
    ) -> dict[str, Any]:
        """Manda os dados do formulário em volta. `form` existe por compatibilidade."""
        return self._guardar(item_de_menu(title, action, icon, popover, post=True), add)

    def _guardar(self, item: dict[str, Any], add: bool) -> dict[str, Any]:
        if add:
            self._items.append(item)
        return item

    def add_action_group(self, title: str, actions: Iterable[Sequence[Any]] | None, icon: Any = None) -> None:
        """Cada ação é `[título, ação, ícone]`. O grupo sai com título na mesma lista, sem submenu."""
        self.add_header(title)
        for acao in actions or ():
            self.add_action(*acao[:3])
        self.add_separator()

    def add_header(self, header: str) -> None:
        self._items.append({"kind": "header", "label": header})

    def add_separator(self) -> None:
        self._items.append({"kind": "separator"})

    def add_item(self, item: dict[str, Any]) -> None:
        """Item feito com `add=False`."""
        self._items.append(item)

    def clear_items(self) -> None:
        self._items = []

    def get_items(self) -> list[dict[str, Any]]:
        return self._items

    def _props(self) -> dict[str, Any]:
        itens = list(self._items)
        while itens and itens[-1]["kind"] == "separator":
            itens.pop()
        classe = " ".join(filter(None, (self._class, self._size)))
        partes = {"label": self._label, "icon": icone(self._icon), "title": self._title, "class": classe}
        return {**compacto(partes), "caret": self._caret, "items": itens}
