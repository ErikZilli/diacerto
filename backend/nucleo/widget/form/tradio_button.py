"""Uma opção solta. Sai na tela como um TRadioGroup de um item só.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.util.std_class import to_text
from nucleo.widget.form.tfield import TField


class TRadioButton(TField):
    """`set_value` diz o valor da opção. `set_property("checked", "1")` deixa marcada."""

    def _tipo(self) -> str:
        return "TRadioGroup"

    def _props(self) -> dict[str, Any]:
        valor = to_text(self._value)
        return {
            **super()._props(),
            "value": valor if self.get_property("checked") else "",
            "items": [[valor, self._label or ""]],
        }
