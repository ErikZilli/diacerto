"""Senha. O valor nunca volta para o navegador.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.form.campos_com_acao import CampoComSaida
from nucleo.widget.form.tentry import texto_do_icone


class TPassword(CampoComSaida):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._toggle_visibility = True
        self._autocomplete = True
        self._inner_icon: dict[str, Any] | None = None

    def enable_toggle_visibility(self, toggle_visibility: bool = True) -> None:
        self._toggle_visibility = toggle_visibility

    def disable_toggle_visibility(self) -> None:
        self._toggle_visibility = False

    def set_max_length(self, length: int) -> None:
        self._max_length = length if length > 0 else None

    def set_inner_icon(self, image: Any, side: str = "right") -> None:
        self._inner_icon = {"icon": texto_do_icone(image), "side": side}

    def disable_auto_complete(self) -> None:
        self._autocomplete = False

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "value": None,
            "max_length": self._max_length,
            "inner_icon": self._inner_icon,
            "autocomplete": None if self._autocomplete else False,
            "toggle_visibility": None if self._toggle_visibility else False,
        }
