"""Lista de seleção.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from nucleo.widget.form.campos_com_acao import CampoBooleano, recarregar


class TCombo(CampoBooleano):
    """Chave que começa com `>>>` abre um grupo. Com `###`, o item aparece desabilitado."""

    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._default_option: str | bool | None = None
        self._search = False

    def clear(self) -> None:
        self._items = {}

    def enable_search(self) -> None:
        self._search = True

    def set_default_option(self, option: str | bool) -> None:
        """Texto da opção vazia. False tira a opção."""
        self._default_option = option

    def get_post_data(self) -> Any:
        """`chave::texto` vale só a chave."""
        valor = super().get_post_data()
        return valor.partition("::")[0].strip() if isinstance(valor, str) and "::" in valor else valor

    @staticmethod
    def reload(form_name: str, name: str, items: Mapping[Any, str], start_empty: bool = False) -> None:
        recarregar(form_name, name, items, "" if start_empty else False)

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "default_option": self._default_option,
            "search": self._search or None,
        }
