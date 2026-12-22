"""Chama uma função com só os argumentos que ela aceita.

O PHP descarta argumento a mais. Por isso os retornos de chamada da origem recebem cinco argumentos e
quase sempre declaram um ou dois.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from typing import Any


def chamar(funcao: Callable[..., Any], *args: Any) -> Any:
    try:
        parametros = inspect.signature(funcao).parameters.values()
    except ValueError:  # função em C sem assinatura
        return funcao(args[0])
    if any(p.kind is p.VAR_POSITIONAL for p in parametros):
        return funcao(*args)
    posicionais = [p for p in parametros if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
    return funcao(*args[: len(posicionais)])
