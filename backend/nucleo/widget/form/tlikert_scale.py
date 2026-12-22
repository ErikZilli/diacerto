"""Escala de concordância, de uma ponta à outra.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from nucleo.util.std_class import to_text
from nucleo.widget.form.campos_com_acao import CampoComItens
from nucleo.widget.form.grupo_de_opcoes import GrupoDeOpcoes


class TLikertScale(CampoComItens):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._full_width = False

    def enable_full_width(self) -> None:
        self._full_width = True

    @staticmethod
    def reload(
        form_name: str, name: str, items: Mapping[Any, str], options: Mapping[str, Any] | None = None
    ) -> None:
        GrupoDeOpcoes.reload(form_name, name, items, options)

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "value": to_text(self._value),
            "full_width": self._full_width or None,
        }
