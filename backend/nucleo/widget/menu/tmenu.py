"""Lista de itens de menu, com submenus.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterable
from typing import Any

from nucleo.widget.base.telement import TElement, desenhar
from nucleo.widget.menu.arquivo_xml import filho, submenu
from nucleo.widget.menu.tmenu_item import TMenuItem

Permissao = Callable[[str], bool]


class TMenu(TElement):
    def __init__(
        self,
        xml: Iterable[ET.Element] | None = None,
        permission_callback: Permissao | None = None,
        menu_level: int = 1,
        item_transformer: Callable[[TMenuItem], Any] | None = None,
    ) -> None:
        """`xml` são os elementos `menuitem`. `permission_callback(classe)` diz quais aparecem."""
        super().__init__("ul")
        self._items: list[TMenuItem] = []
        self._level = menu_level
        self._item_transformer = item_transformer
        if xml is not None:
            self.parse(xml, permission_callback)

    def add_menu_item(self, menuitem: TMenuItem) -> None:
        if self._item_transformer is not None:
            self._item_transformer(menuitem)
        self._items.append(menuitem)

    def get_menu_items(self) -> list[TMenuItem]:
        return self._items

    def parse(self, xml: Iterable[ET.Element], permission_callback: Permissao | None = None) -> None:
        """Item sem ação só entra se sobrar algo no submenu dele."""
        for elemento in xml:
            acao = filho(elemento, "action")
            item = TMenuItem(elemento.get("label") or "", acao, filho(elemento, "icon"), self._level)
            menu = TMenu(submenu(elemento), permission_callback, self._level + 1, self._item_transformer)
            if menu.get_menu_items():
                item.set_menu(menu)
            if self._pode(acao, permission_callback) if acao else item.get_menu():
                self.add_menu_item(item)

    @staticmethod
    def _pode(acao: str, permission_callback: Permissao | None) -> bool:
        if permission_callback is None or acao.startswith(("http://", "https://")):
            return True
        return bool(permission_callback(acao.partition("#")[0]))

    def _props(self) -> dict[str, Any]:
        return {"items": desenhar(self._items)}
