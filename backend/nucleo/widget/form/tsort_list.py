"""Lista que a pessoa põe em ordem, e que troca itens com outras listas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from nucleo.util.std_class import to_text
from nucleo.widget.form.campos_com_acao import CampoDeLista, itens_json, lista_de_textos, recarregar
from nucleo.widget.form.tentry import texto_do_icone


class TSortList(CampoDeLista):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._orientation = "vertical"
        self._limit = -1
        self._item_icon: str | None = None
        self._connected: list[TSortList] = []
        self._sources: list[TSortList] = []  # quem manda itens para cá

    def set_orientation(self, orientation: str) -> None:
        self._orientation = orientation

    def set_limit(self, limit: int) -> None:
        self._limit = limit

    def set_item_icon(self, icon: Any) -> None:
        self._item_icon = texto_do_icone(icon)

    def add_items(self, items: Mapping[Any, Any]) -> None:
        """Soma aos que já existem."""
        self._items = {**self._items, **(items or {})}

    def connect_to(self, list: TSortList) -> None:
        """Deixa arrastar itens daqui para `list`."""
        self._connected.append(list)
        list._sources.append(self)

    @staticmethod
    def reload(form_name: str, field: str, items: Mapping[Any, str]) -> None:
        recarregar(form_name, field, items)

    def _na_ordem(self) -> dict[str, Any]:
        """Os itens que estão nesta lista. O que veio de outra leva o rótulo de lá."""
        if self._value is None:
            return self._items
        rotulos: dict[str, Any] = {}
        for lista in (*self._connected, *self._sources, self):
            rotulos.update({to_text(chave): rotulo for chave, rotulo in lista._items.items()})
        return {chave: rotulos[chave] for chave in lista_de_textos(self._value) if chave in rotulos}

    def _props(self) -> dict[str, Any]:
        itens = itens_json(self._na_ordem())
        return {
            **super()._props(),
            "value": [chave for chave, _ in itens],
            "items": itens,
            "orientation": self._orientation,
            "limit": self._limit if self._limit > 0 else None,
            "connected_to": [lista.get_name() for lista in self._connected] or None,
            "item_icon": self._item_icon,
        }
