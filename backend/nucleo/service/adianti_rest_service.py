"""Marca a classe que o REST pode chamar em modo estrito.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any


class AdiantiRestService:
    """Serviço para outros sistemas: `class PedidoRest(AdiantiRestService)`."""

    def __init__(self, param: Any = None) -> None:
        """Recebe os parâmetros da chamada."""
