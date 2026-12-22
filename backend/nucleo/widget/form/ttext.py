"""Texto de várias linhas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.core.contexto import emitir_comando
from nucleo.widget.form.campos_com_acao import CampoComSaida


class TText(CampoComSaida):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._height: Any = 100
        self._force_case: str | None = None
        self._vertical_resize = False

    def set_size(self, width: Any, height: Any = None) -> None:
        self._size = width
        if height:
            self._height = height

    def get_size(self) -> tuple[Any, Any]:
        return self._size, self._height

    def set_max_length(self, length: int) -> None:
        self._max_length = length if length > 0 else None

    def enable_vertical_resize(self) -> None:
        self._vertical_resize = True

    def force_lower_case(self) -> None:
        self._force_case = "lower"

    def force_upper_case(self) -> None:
        self._force_case = "upper"

    @staticmethod
    def insert_text(form_name: str, field: str, content: str) -> None:
        """Põe o texto na posição do cursor."""
        emitir_comando("insert_content", form=form_name, field=field, content=content)

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "height": self._height,
            "max_length": self._max_length,
            "force_case": self._force_case,
            "vertical_resize": self._vertical_resize,
        }
