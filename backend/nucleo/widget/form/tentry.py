"""Campo de texto de uma linha. Mínimo da F2.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from typing import Any

from nucleo.widget.form.tfield import TField


class TEntry(TField):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._mask: str | None = None
        self._numeric_mask: dict[str, Any] | None = None
        self._replace_on_post = False
        self._max_length: int | None = None
        self._input_type: str | None = None
        self._force_case: str | None = None

    def set_input_type(self, type: str) -> None:
        self._input_type = type

    def set_max_length(self, length: int) -> None:
        self._max_length = length

    def force_lower_case(self) -> None:
        self._force_case = "lower"

    def force_upper_case(self) -> None:
        self._force_case = "upper"

    def set_mask(self, mask: str, replace_on_post: bool = False) -> None:
        """Com `replace_on_post`, só letras e números chegam ao banco."""
        self._mask, self._replace_on_post = mask, replace_on_post

    def set_numeric_mask(
        self,
        decimals: int,
        decimals_separator: str,
        thousand_separator: str,
        replace_on_post: bool = False,
        reverse: bool = False,
        allow_negative: bool = True,
    ) -> None:
        self._numeric_mask = {
            "decimals": decimals,
            "decimal_separator": decimals_separator,
            "thousand_separator": thousand_separator,
            "allow_negative": allow_negative,
        }
        self._replace_on_post = replace_on_post

    def get_post_data(self) -> Any:
        valor = super().get_post_data()
        if not self._replace_on_post or not isinstance(valor, str):
            return valor
        if self._numeric_mask:
            sem_milhar = valor.replace(self._numeric_mask["thousand_separator"], "")
            return sem_milhar.replace(self._numeric_mask["decimal_separator"], ".")
        return re.sub(r"[^A-Za-z0-9]+", "", valor) if self._mask else valor

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "mask": self._mask,
            "numeric_mask": self._numeric_mask,
            "max_length": self._max_length,
            "input_type": self._input_type,
            "force_case": self._force_case,
        }
