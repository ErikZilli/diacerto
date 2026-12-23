"""Base dos gráficos: título, altura, máscara de número e cores.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal, InvalidOperation
from typing import Any

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.util.endereco import cor_segura
from nucleo.widget.base.telement import TElement


class TChartBase(TElement):
    # Paleta da origem. O cliente só usa outra cor quando `set_palette` ou `set_colors` for chamado.
    COLORS = (
        "#91afec #fcba6d #78cd8b #f4a1c3 #c3a643 #c49ac6 #e8dc66 #f37978 #4791cd #f0abab #bfd6ed #ffa640 "
        "#ffce9e #53b948 #aadca4 #ee4b4c #ffb6b0 #a982d3 #d3c5de #a67a6d #d0b5aa #ec91d1 #f9c4dd #999999 "
        "#d9d9d9 #d3cf45 #e4e4a9 #46c9e0 #afe4f1 #fba898 #93e3a3 #dcd9d6 #7edabf #ffd44f #d9ddd9 #b4dd79 "
        "#f3bfc9 #dbd7da #c199ff #c3d3e5 #d6f18a #f2ecc1 #dac4aa #ffe3cb #dac7c4 #f0dff0 #f2f240 #f0ebdd "
        "#f6b884 #bebebe"
    ).split()

    def __init__(self) -> None:
        super().__init__("div")
        self._title: str | None = None
        self._height: int | None = 400
        self._number_prefix = ""
        self._numeric_mask: tuple[int, str, str] = (2, ",", ".")
        self._colors: list[str] = []
        self._metadata: dict[str, Any] = {}

    def set_title(self, title: str) -> None:
        self._title = title

    def get_title(self) -> str | None:
        return self._title

    def set_height(self, height: int) -> None:
        self._height = height

    def set_metadata(self, metadata: str, value: Any) -> None:
        self._metadata[metadata] = value

    def get_metadata(self, metadata: str) -> Any:
        return self._metadata.get(metadata)

    def set_palette(self, palette: str) -> None:
        """Paleta da seção `palettes` da configuração. Nome que não existe é ignorado."""
        cores = AdiantiApplicationConfig.get().get("palettes", {}).get(palette)
        if cores:
            self.set_colors(cores)

    def set_colors(self, colors: Iterable[str]) -> None:
        self._colors = [cor for cor in map(cor_segura, colors) if cor]

    def get_colors(self) -> list[str]:
        return self._colors or list(self.COLORS)

    def set_numeric_mask(self, decimals: int, decimals_separator: str, thousand_separator: str) -> None:
        self._numeric_mask = (decimals, decimals_separator, thousand_separator)

    def set_number_prefix(self, prefix: str) -> None:
        self._number_prefix = prefix

    def _props(self) -> dict[str, Any]:
        nomes = ("decimals", "decimal_separator", "thousand_separator")
        return {
            "title": self._title,
            "height": self._height,
            "number_prefix": self._number_prefix or None,
            "numeric_mask": dict(zip(nomes, self._numeric_mask, strict=True)),
            "colors": self._colors or None,
        }


def numero(valor: Any) -> Any:
    """Número, ou None para "sem dado". Texto que não é número é erro do programa, não um zero."""
    if valor is None or type(valor) is int:
        return valor
    try:
        if Decimal(str(valor)).is_finite():
            return valor
    except InvalidOperation:
        pass
    raise NucleoError(AdiantiCoreTranslator.translate("Invalid parameter (^1) in ^2", valor, "TChartBase"))
