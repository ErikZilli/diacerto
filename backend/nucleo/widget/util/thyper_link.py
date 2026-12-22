"""Link para um endereço, sempre em outra aba.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from nucleo.core.arquivos import url_de_download
from nucleo.util.endereco import endereco_seguro
from nucleo.widget.util.comum import icone
from nucleo.widget.util.ttext_display import TTextDisplay


class THyperLink(TTextDisplay):
    def __init__(
        self,
        value: Any,
        location: str | Path,
        color: str | None = None,
        size: Any = None,
        decoration: str | None = None,
        icon: Any = None,
    ) -> None:
        """Arquivo do servidor só com `Path`: vira um download assinado para a pessoa atual.

        Na origem qualquer texto que fosse um caminho existente virava download, mesmo vindo do banco.
        """
        super().__init__(value, color, size, decoration)
        self._href = url_de_download(location) if isinstance(location, Path) else endereco_seguro(location)
        self._icon = icon

    def _props(self) -> dict[str, Any]:
        return {**super()._props(), "href": self._href, "icon": icone(self._icon)}
