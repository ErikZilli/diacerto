"""Outra página do sistema dentro desta, em um quadro separado.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from nucleo.core.contexto import requisicao_atual
from nucleo.widget.base.telement import TElement


class TPageFrame(TElement):
    def __init__(self) -> None:
        super().__init__("iframe")
        self._class: str | None = None
        self._method: str | None = None
        self._parameters: dict[str, Any] = {}
        self._width: Any = "100%"
        self._height: Any = 400

    def set_id(self, id: str) -> None:
        self.set_property("id", id)

    def set_class(self, class_name: str | type) -> None:
        self._class = class_name if isinstance(class_name, str) else class_name.__name__

    def set_method(self, method: str) -> None:
        """Abre como um endereço: só método de leitura."""
        self._method = method

    def set_size(self, width: Any, height: Any) -> None:
        self._width, self._height = width, height

    def set_parameter(self, parameter: str, value: Any) -> None:
        self._parameters[parameter] = value

    def preserve_request_parameters(self, request_parameters: Iterable[str] = ()) -> None:
        recebidos = requisicao_atual().params
        for nome in request_parameters:
            if recebidos.get(nome) is not None:
                self.set_parameter(nome, recebidos[nome])

    def _tipo(self) -> str:
        return "TPageFrame"

    def _props(self) -> dict[str, Any]:
        return {
            "class": self._class,
            "method": self._method,
            "params": self._parameters or None,
            "width": self._width,
            "height": self._height,
        }
