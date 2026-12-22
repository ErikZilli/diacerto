"""Paginação de uma lista. Os botões são montados pelo React.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.widget.base.telement import TElement


class TPageNavigation(TElement):
    def __init__(self) -> None:
        super().__init__("nav")
        self._limit = 10
        self._count = 0
        self._page = 1
        self._order = ""
        self._direction: str | None = None
        self._action: TAction | None = None
        self._escondida = False
        self._counters: bool | None = None

    def hide(self) -> None:
        self._escondida = True

    def enable_counters(self) -> None:
        """Mostra "1 a 10 de 200 registros". O cliente já mostra por padrão."""
        self._counters = True

    def set_limit(self, limit: Any) -> None:
        self._limit = _inteiro(limit, 0)

    def get_limit(self) -> int:
        return self._limit

    def set_count(self, count: Any) -> None:
        self._count = _inteiro(count, 0)

    def get_count(self) -> int:
        return self._count

    def set_page(self, page: Any) -> None:
        self._page = max(1, _inteiro(page, 1))

    def get_page(self) -> int:
        return self._page

    def set_order(self, order: Any) -> None:
        self._order = str(order or "")

    def set_direction(self, direction: Any) -> None:
        self._direction = direction if direction in ("asc", "desc") else None

    def set_properties(self, properties: Mapping[str, Any] | None) -> None:
        propriedades = properties or {}
        self.set_order(propriedades.get("order"))
        self.set_page(propriedades.get("page"))
        self.set_direction(propriedades.get("direction"))

    def set_action(self, action: TAction) -> None:
        self._action = action

    def _props(self) -> dict[str, Any]:
        if self._action is None:
            mensagem = "You must call ^1 before add this component"
            raise NucleoError(AdiantiCoreTranslator.translate(mensagem, "TPageNavigation.set_action()"))
        return {
            "count": self._count,
            "limit": self._limit or max(self._count, 1),  # sem limite: uma página só
            "page": self._page,
            "order": self._order or None,
            "direction": self._direction,
            "action": self._action.to_json(),
            "hidden": self._escondida or None,
            "counters": self._counters,
        }


def _inteiro(valor: Any, padrao: int) -> int:
    try:
        return int(valor)
    except (TypeError, ValueError):
        return padrao
