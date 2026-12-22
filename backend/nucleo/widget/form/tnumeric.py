"""Número na máscara. Chega ao objeto com ponto decimal: `1234.56`.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from nucleo.widget.form.tentry import TEntry


class TNumeric(TEntry):
    def __init__(
        self,
        name: str,
        decimals: int,
        decimals_separator: str,
        thousand_separator: str,
        replace_on_post: bool = True,
        reverse: bool = False,
        allow_negative: bool = True,
    ) -> None:
        super().__init__(name)
        self.set_numeric_mask(
            decimals, decimals_separator, thousand_separator, replace_on_post, reverse, allow_negative
        )

    def set_allow_negative(self, allow_negative: bool) -> None:
        if self._numeric_mask:
            self._numeric_mask["allow_negative"] = allow_negative
