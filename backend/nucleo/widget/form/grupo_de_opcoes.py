"""Aparência comum ao TCheckGroup e ao TRadioGroup."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from nucleo.core.contexto import emitir_comando
from nucleo.widget.form.campos_com_acao import CampoComItens, recarregar


class GrupoDeOpcoes(CampoComItens):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._layout = "vertical"
        self._break_items: int | None = None
        self._use_button = False

    def set_layout(self, dir: str) -> None:
        """`vertical` ou `horizontal`."""
        self._layout = dir

    def get_layout(self) -> str:
        return self._layout

    def set_break_items(self, break_items: int) -> None:
        """Quantos itens por linha."""
        self._break_items = break_items

    def set_use_button(self) -> None:
        self._use_button = True

    @staticmethod
    def reload(
        form_name: str, name: str, items: Mapping[Any, str], options: Mapping[str, Any] | None = None
    ) -> None:
        """Troca os itens. Em `options` só vale `value`: a aparência fica a que o campo já tem."""
        recarregar(form_name, name, items)
        if (options or {}).get("value") is not None:
            emitir_comando("send_data", form=form_name, data={name: (options or {})["value"]})

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "layout": self._layout,
            "break_items": self._break_items,
            "use_button": self._use_button or None,
        }
