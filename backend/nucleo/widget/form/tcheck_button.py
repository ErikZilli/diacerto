"""Caixa de marcar.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.util.std_class import to_text
from nucleo.widget.form.campos_com_acao import CampoComTroca
from nucleo.widget.form.tlabel import TLabel


class TCheckButton(CampoComTroca):
    """Marcado, vale o `index_value`. Desmarcado, texto vazio."""

    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._index_value: Any = "on"
        self._use_switch = False
        self._caption: str | None = None

    def set_index_value(self, index: Any) -> None:
        self._index_value = index

    def set_use_switch(self, use_switch: bool = True, label_class: str = "blue") -> None:
        """Mostra como chave de ligar e desligar. A cor é a do tema."""
        self._use_switch = use_switch

    def after(self, element: Any) -> None:
        """Texto ou TLabel vira a legenda, que também marca ao clicar."""
        if isinstance(element, str | TLabel):
            self._caption = element if isinstance(element, str) else element.get_value()
        else:
            super().after(element)

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "value": to_text(self._value),
            "index_value": to_text(self._index_value),
            "use_switch": self._use_switch or None,
            "caption": self._caption,
        }
