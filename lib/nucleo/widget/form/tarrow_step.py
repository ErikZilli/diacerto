"""Etapas em forma de setas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import emitir_comando
from nucleo.core.excecoes import NucleoError
from nucleo.util.std_class import to_text
from nucleo.widget.form.acao_do_campo import acao_json
from nucleo.widget.form.tfield import TField


class TArrowStep(TField):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._items: dict[Any, str] = {}
        self._color_items: dict[Any, str | None] = {}
        self._action: TAction | None = None
        self._hide_text = False
        self._height: Any = 50
        self._size = "100%"
        self._filled = ("#6c757d", "#ffffff")
        self._unfilled = ("#e8e8e8", "#333333")

    @staticmethod
    def define_current(form_name: str, name: str, value: Any) -> None:
        """Muda a etapa atual de um campo que já está na tela."""
        emitir_comando("send_data", form=form_name, data={name: value})

    def get_post_data(self) -> Any:
        return super().get_post_data() or None

    def set_hide_text(self, hide: bool = True) -> None:
        self._hide_text = hide

    def set_filled_color(self, color: str, font_color: str | None = None) -> None:
        self._filled = (color, font_color or self._filled[1])

    def set_filled_font_color(self, font_color: str) -> None:
        self._filled = (self._filled[0], font_color)

    def set_unfilled_color(self, color: str, font_color: str | None = None) -> None:
        self._unfilled = (color, font_color or self._unfilled[1])

    def set_unfilled_font_color(self, color: str) -> None:
        self._unfilled = (self._unfilled[0], color)

    def set_width(self, width: Any) -> None:
        self._size = width

    def get_width(self) -> Any:
        return self._size

    def set_height(self, height: Any) -> None:
        if not to_text(height).replace(".", "", 1).isdigit():
            mensagem = "Invalid parameter (^1) in ^2"
            raise NucleoError(
                AdiantiCoreTranslator.translate(mensagem, to_text(height), "TArrowStep.set_height")
            )
        self._height = height

    def get_height(self) -> Any:
        return self._height

    def set_size(self, width: Any, height: Any = None) -> None:
        if height:
            self.set_height(height)
        self._size = width

    def get_size(self) -> tuple[Any, Any]:
        return self._size, self._height

    def add_item(self, title: str, id: Any = None, color: str | None = None) -> None:
        chave = len(self._items) if id is None else id
        self._items[chave] = title
        self._color_items[chave] = color

    def set_color_items(self, color_items: Mapping[Any, str | None]) -> None:
        self._color_items = dict(color_items)

    def set_items(self, items: Mapping[Any, str]) -> None:
        self._items = dict(items)

    def add_items(self, items: Mapping[Any, str]) -> None:
        self._items.update(items)

    def get_items(self) -> dict[Any, str]:
        return self._items

    def get_item(self, key: Any) -> str | None:
        return self._items.get(key)

    def set_action(self, action: TAction) -> None:
        """Clique em uma etapa. Recebe `key` (a chave) e `value` (o título)."""
        self._action = action

    def get_action(self) -> TAction | None:
        return self._action

    def set_current_key(self, key: Any) -> None:
        self.set_value(key)

    def get_current(self) -> Any:
        return self.get_value()

    def set_current(self, title: str) -> None:
        """Pelo título. `set_current_key` é pela chave."""
        for chave, item in self._items.items():
            if item == title:
                self.set_value(chave)
                return

    def _itens(self) -> list[list[str]]:
        cores = {to_text(chave): cor for chave, cor in self._color_items.items()}
        textos = [[to_text(chave), titulo] for chave, titulo in self._items.items()]
        return [[*par, str(cores[par[0]])] if cores.get(par[0]) else par for par in textos]

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "value": to_text(self._value),
            "items": self._itens(),
            "action": acao_json(self._action),
            "filled_color": self._filled[0],
            "filled_font_color": self._filled[1],
            "unfilled_color": self._unfilled[0],
            "unfilled_font_color": self._unfilled[1],
            "hide_text": self._hide_text or None,
            "height": self._height,
        }
