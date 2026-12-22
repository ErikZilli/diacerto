"""Funções de ajuda globais.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import builtins
from pprint import pformat
from typing import Any

from nucleo.core.contexto import emitir_comando
from nucleo.core.relogio import agora_texto


def a_dump(content: Any, title: str | None = None) -> None:
    """Mostra um valor na página, para depurar. Fora do modo debug não faz nada."""
    from nucleo.core.adianti_application_config import AdiantiApplicationConfig

    if AdiantiApplicationConfig.is_debug():
        texto = content if isinstance(content, str) else pformat(content)
        emitir_comando("dump", title=title, text=texto, time=agora_texto())


class AdiantiHelpers:
    @staticmethod
    def register() -> None:
        """Deixa `a_dump` disponível sem import, como na origem."""
        if not hasattr(builtins, "a_dump"):
            builtins.a_dump = a_dump  # type: ignore[attr-defined]
