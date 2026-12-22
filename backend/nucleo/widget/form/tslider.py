"""Número escolhido em uma barra.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.form.campos_com_acao import CampoComTroca


class TSlider(CampoComTroca):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._min: Any = None
        self._max: Any = None
        self._step: Any = None

    def set_range(self, min: Any, max: Any, step: Any) -> None:
        self._min, self._max, self._step = min, max, step
        self._value = min

    def _props(self) -> dict[str, Any]:
        return {**super()._props(), "min": self._min, "max": self._max, "step": self._step}
