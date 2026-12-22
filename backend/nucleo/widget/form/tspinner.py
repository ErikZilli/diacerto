"""Número com passo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.widget.form.campos_com_acao import CampoComSaida, CampoComTroca


class TSpinner(CampoComTroca, CampoComSaida):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._min: Any = None
        self._max: Any = None
        self._step: Any = None
        self._stepper = False

    def set_range(self, min: Any, max: Any, step: Any) -> None:
        if not step:
            mensagem = "Invalid parameter (^1) in ^2"
            raise NucleoError(AdiantiCoreTranslator.translate(mensagem, str(step), "TSpinner.set_range"))
        self._min, self._max, self._step = min, max, step
        if isinstance(step, int) and isinstance(self._value, int | float) and self._value % step:
            self._value = min

    def enable_stepper(self) -> None:
        """Mostra os botões de mais e de menos."""
        self._stepper = True

    def disable_stepper(self) -> None:
        self._stepper = False

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "min": self._min,
            "max": self._max,
            "step": self._step,
            "stepper": self._stepper,
        }
