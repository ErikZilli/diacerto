"""Abas em botões ou ao lado do conteúdo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.widget.container.tnotebook import TNotebook


class BootstrapNotebookWrapper:
    def __init__(self, notebook: TNotebook) -> None:
        self._decorado = notebook
        self._pills = False
        self._direction: str | None = None
        self._divisions: list[int] | None = None

    def __getattr__(self, nome: str) -> Any:
        if nome == "_decorado":  # copy e pickle procuram antes do __init__
            raise AttributeError(nome)
        return getattr(self._decorado, nome)

    def enable_pills(self) -> None:
        self._pills = True

    def set_tabs_direction(self, direction: str | None, divisions: Sequence[int] | None = None) -> None:
        """`left`, `right` ou `below`. `divisions` é a largura das abas e do conteúdo, em doze avos."""
        if direction and direction not in ("left", "right", "below"):
            mensagem = "Invalid parameter (^1) in ^2"
            onde = "BootstrapNotebookWrapper.set_tabs_direction"
            raise NucleoError(AdiantiCoreTranslator.translate(mensagem, direction, onde))
        self._direction = direction or None
        self._divisions = list(divisions) if direction and divisions else self._divisions

    def show(self, param: Any = None) -> dict[str, Any] | None:
        no = self._decorado.show(param)
        if no is None:
            return None
        extras = {"pills": self._pills or None, "direction": self._direction, "divisions": self._divisions}
        no["props"].update({chave: valor for chave, valor in extras.items() if valor is not None})
        return no
