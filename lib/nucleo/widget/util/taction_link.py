"""Texto que chama uma ação.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.control.taction import TAction
from nucleo.widget.util.comum import icone
from nucleo.widget.util.ttext_display import TTextDisplay


class TActionLink(TTextDisplay):
    def __init__(
        self,
        value: Any,
        action: TAction | None = None,
        color: str | None = None,
        size: Any = None,
        decoration: str | None = None,
        icon: Any = None,
    ) -> None:
        super().__init__(value, color, size, decoration)
        self._icon = icon
        self._action = action
        self._function: str | None = None
        self._classes: list[str] = []

    def set_action(self, action: TAction) -> None:
        self._action = action

    def get_action(self) -> TAction | None:
        return self._action

    def add_function(self, function: str) -> None:
        """Nome de uma função registrada no cliente. Código JavaScript em texto não roda."""
        self._function = function or None

    def set_image(self, icon: Any) -> None:
        self._icon = icon

    def add_style_class(self, class_name: str) -> None:
        self._classes.append(class_name)

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "action": self._action.to_json() if self._action else None,
            "icon": icone(self._icon),
            "class": " ".join(self._classes) or None,
            "function": self._function,
        }
