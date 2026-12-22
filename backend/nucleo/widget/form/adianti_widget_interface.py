"""O que o formulário espera de um campo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class AdiantiWidgetInterface(Protocol):
    def set_name(self, name: str) -> None: ...

    def get_name(self) -> str: ...

    def set_value(self, value: Any) -> None: ...

    def get_value(self) -> Any: ...

    def show(self) -> Any: ...
