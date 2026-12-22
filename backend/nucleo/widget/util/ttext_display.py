"""Texto com cor, tamanho e enfeite.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from nucleo.util.endereco import cor_segura
from nucleo.widget.base.telement import TElement
from nucleo.widget.util.comum import compacto, parametro_invalido, simples

# Estilo que `set_style_property` aceita -> propriedade do contrato
_ESTILOS = {"color": "color", "font-size": "size", "text-align": "align", "width": "width"}
_ENFEITES = {
    ("font-weight", "bold"): "b",
    ("font-style", "italic"): "i",
    ("text-decoration", "underline"): "u",
}


class TTextDisplay(TElement):
    def __init__(
        self, value: Any, color: str | None = None, font_size: Any = None, decoration: str | None = None
    ) -> None:
        """`font_size` em número é pt. `decoration` junta `b`, `i` e `u`."""
        super().__init__("span")
        self._value = value
        self._style: dict[str, Any] = {"color": color, "size": font_size}
        self._decoration = "".join(letra for letra in "biu" if letra in (decoration or "").lower())
        self._toggle_visibility = False
        self._transformer: Callable[[Any], Any] | None = None

    def set_label(self, label: Any) -> None:
        self._value = label

    def set_size(self, width: Any) -> None:
        self._style["width"] = width

    def get_size(self) -> Any:
        return self._style.get("width")

    def set_text_align(self, align: str) -> None:
        self._style["align"] = align

    def set_style_property(self, property: str, value: Any) -> None:
        """Só os estilos do contrato: cor, tamanho, alinhamento, largura, negrito, itálico e sublinhado."""
        if property in _ESTILOS:
            self._style[_ESTILOS[property]] = value
        elif (property, value) in _ENFEITES:
            self._decoration += _ENFEITES[property, value]
        else:
            raise parametro_invalido(property, "set_style_property()")

    def enable_toggle_visibility(self, toggle_visibility: bool = True) -> None:
        """Começa escondido, com um botão para mostrar."""
        self._toggle_visibility = toggle_visibility

    def set_transformer(self, callback: Callable[[Any], Any]) -> None:
        self._transformer = callback

    def _props(self) -> dict[str, Any]:
        valor = self._transformer(self._value) if self._transformer else self._value
        return {
            "value": simples(valor),
            **compacto(self._style | {"color": cor_segura(self._style["color"])}),
            **compacto({"decoration": self._decoration, "toggle_visibility": self._toggle_visibility}),
        }
