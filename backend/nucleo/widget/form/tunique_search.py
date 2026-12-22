"""Um item escolhido por busca.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.form.tmulti_search import TMultiSearch


class TUniqueSearch(TMultiSearch):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self.disable_multiple()

    def get_size(self) -> Any:
        return self._size

    def _props(self) -> dict[str, Any]:
        return {**super()._props(), "multiple": None, "max_size": None}
