"""Veste um TDataGrid com o visual padrão. Todo o resto é repassado a ele.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.datagrid.tdatagrid import TDataGrid


class BootstrapDatagridWrapper:
    def __init__(self, datagrid: TDataGrid) -> None:
        self._decorado = datagrid

    def __getattr__(self, nome: str) -> Any:
        if nome == "_decorado":  # copy e pickle procuram antes do __init__
            raise AttributeError(nome)
        return getattr(self._decorado, nome)

    def show(self, param: Any = None) -> dict[str, Any] | None:
        no = self._decorado.show(param)
        return {**no, "type": "BootstrapDatagridWrapper"} if no else None
