"""Lista de escolha única. Mínimo da F2.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.contexto import emitir_comando
from nucleo.util.std_class import to_text
from nucleo.widget.form.tfield import TField


class TCombo(TField):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._items: dict[Any, str] = {}
        self._default_option: str | bool | None = None
        self._change_action: TAction | None = None
        self._search = False

    def add_items(self, items: Mapping[Any, str]) -> None:
        self._items = dict(items)

    def get_items(self) -> dict[Any, str]:
        return self._items

    def enable_search(self) -> None:
        self._search = True

    def set_default_option(self, option: str | bool) -> None:
        """Texto da opção vazia. False tira a opção."""
        self._default_option = option

    def set_change_action(self, action: TAction) -> None:
        if not action.is_static():
            from nucleo.core import AdiantiCoreTranslator, NucleoError

            mensagem = "Action (^1) must be static to be used in ^2"
            raise NucleoError(
                AdiantiCoreTranslator.translate(mensagem, action.to_string(), "TCombo.set_change_action")
            )
        self._change_action = action

    @staticmethod
    def reload(form_name: str, name: str, items: Mapping[Any, str], start_empty: bool = False) -> None:
        emitir_comando(
            "reload_combo",
            form=form_name,
            field=name,
            items=[[to_text(chave), rotulo] for chave, rotulo in items.items()],
            default_option="" if start_empty else False,
        )

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "value": to_text(self._value),
            "items": [[to_text(chave), rotulo] for chave, rotulo in self._items.items()],
            "default_option": self._default_option,
            "search": self._search or None,
            "change_action": self._change_action.to_json(post=True) if self._change_action else None,
        }
