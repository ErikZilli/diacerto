"""Grupo de caixas de marcar.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.util.std_class import to_text
from nucleo.widget.form.campos_com_acao import CampoDeLista
from nucleo.widget.form.grupo_de_opcoes import GrupoDeOpcoes


class TCheckGroup(CampoDeLista, GrupoDeOpcoes):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._use_switch = False
        self._all_checked = False

    def set_use_switch(self, use_switch: bool = True, label_class: str = "blue") -> None:
        self._use_switch = use_switch

    def check_all(self) -> None:
        """Começa com todos marcados."""
        self._all_checked = True

    def _props(self) -> dict[str, Any]:
        base = super()._props()
        if self._all_checked:
            base["value"] = [to_text(chave) for chave in self._items]
        return {**base, "use_switch": self._use_switch or None}
