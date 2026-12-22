"""Lista em que dá para escolher vários.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from nucleo.util.std_class import to_text
from nucleo.widget.form.campos_com_acao import CampoDeLista, lista_de_textos, recarregar
from nucleo.widget.form.tfield import TField


class TSelect(CampoDeLista):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._height: Any = None
        self._multiple = True
        self._search = False
        self._default_option: str | bool | None = None

    def set_size(self, width: Any, height: Any = None) -> None:
        self._size, self._height = width, height or self._height

    def get_size(self) -> Any:
        return self._size, self._height

    def disable_multiple(self) -> None:
        """Aceita um valor só, que chega como texto."""
        self._multiple = False

    def enable_search(self) -> None:
        self._search = True

    def set_default_option(self, option: str | bool) -> None:
        self._default_option = option

    def get_post_data(self) -> Any:
        if self._multiple:
            return super().get_post_data()
        return next(iter(lista_de_textos(TField.get_post_data(self))), "")

    @staticmethod
    def reload(form_name: str, name: str, items: Mapping[Any, str], start_empty: bool = False) -> None:
        recarregar(form_name, name, items, "" if start_empty else False)

    def _props(self) -> dict[str, Any]:
        base = super()._props()
        return {
            **base,
            "value": base["value"] if self._multiple else to_text(next(iter(base["value"]), "")),
            "height": self._height,
            "multiple": None if self._multiple else False,
            "default_option": self._default_option,
            "search": self._search or None,
        }
