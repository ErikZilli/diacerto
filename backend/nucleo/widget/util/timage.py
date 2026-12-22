"""Imagem ou ícone.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from nucleo.core.arquivos import url_de_download
from nucleo.util.endereco import endereco_seguro
from nucleo.widget.base.telement import TElement

_ICONE = re.compile(r"(fa[a-z]?|mi|bi):")


class TImage(TElement):
    def __init__(self, source: str | Path = "") -> None:
        """`"fas:user #fff #2b6cd0"` é ícone (a segunda cor é o fundo). O resto é endereço.

        Arquivo do servidor só com `Path`, que vira um download assinado para a pessoa atual.
        """
        super().__init__("img")
        self._icon: str | None = None
        self._src: str | None = None
        if isinstance(source, Path):
            self._src = url_de_download(source)
        elif _ICONE.match(source):
            self._icon = source
        else:
            self._src = endereco_seguro(source, imagem=True)

    def get_icon(self) -> str | None:
        return self._icon

    def _props(self) -> dict[str, Any]:
        """`alt`, `width` e `height` vêm de `set_property`."""
        extras = {nome: self.get_property(nome) for nome in ("alt", "width", "height")}
        return {"icon": self._icon, "src": self._src, **extras}
