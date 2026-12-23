"""Vários itens escolhidos por busca.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.form.tselect import TSelect


class TMultiSearch(TSelect):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._min_search = 3
        self._max_size = 0
        self._allow_clear = True
        self._allow_search = True
        self._service: dict[str, Any] | None = None

    def set_min_length(self, length: int) -> None:
        """Letras digitadas antes de buscar."""
        self._min_search = length

    def set_max_size(self, maxsize: int) -> None:
        self._max_size = maxsize

    def disable_clear(self) -> None:
        self._allow_clear = False

    def disable_search(self) -> None:
        self._allow_search = False

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "service": self._service,
            "min_length": self._min_search,
            "max_size": self._max_size or None,
            "allow_clear": None if self._allow_clear else False,
            "allow_search": None if self._allow_search else False,
        }
