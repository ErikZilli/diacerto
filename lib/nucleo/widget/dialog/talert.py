"""Aviso dentro da página.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.base.telement import TElement


class TAlert(TElement):
    def __init__(self, type: str, message: Any, with_close_button: bool = True) -> None:
        """`type`: info, success, warning ou danger. `message` é texto ou componente."""
        super().__init__("div")
        self._kind = "danger" if type == "error" else type
        self._closable = with_close_button
        self.add(message)

    def _props(self) -> dict[str, Any]:
        return {"kind": self._kind, "closable": self._closable}
