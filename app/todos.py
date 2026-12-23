"""Modelos e serviços da aplicação em uma linha, para as telas:

    from app.todos import *

Cada classe só é importada quando alguém pede o nome dela (PEP 562). O `import *` pede todos os nomes, então
carrega todas: serve para tela, que ninguém mais importa. Modelo e serviço continuam com o import de cada
classe, senão um dependeria de si mesmo.

`todos.pyi` diz ao editor e ao mypy de onde vem cada nome. Classe nova: `python -m app.todos` refaz o arquivo.
"""

from __future__ import annotations

import sys
from importlib import import_module
from pathlib import Path
from typing import Any

from nucleo.core.adianti_application_loader import AdiantiApplicationLoader

_AQUI = Path(__file__).resolve()

# Fora do mapa, porque o arquivo não tem o nome da classe
_AVULSOS = {
    "AuthEvent": "app.service.log.SystemAuthLogService",
    "SystemStandardList": "app.lib.control.lista",
    "_t": "app.lib.util.ApplicationTranslator",
}

_MODULOS = {
    **AdiantiApplicationLoader.map_classes(_AQUI.parent, "app", ("model", "service", "lib")),
    **_AVULSOS,
}

__all__ = sorted(_MODULOS)  # noqa: PLE0605


def __getattr__(nome: str) -> Any:
    modulo = _MODULOS.get(nome)
    if modulo is None:
        raise AttributeError(f"module {__name__!r} has no attribute {nome!r}")
    try:
        valor = getattr(import_module(modulo), nome)
    except AttributeError as erro:
        raise ImportError(
            f"{modulo} ainda está sendo importado e já precisa de app.todos. "
            "Modelo e serviço usam o import de cada classe, não o de app.todos."
        ) from erro
    globals()[nome] = valor
    return valor


def __dir__() -> list[str]:
    return sorted({*globals(), *__all__})


def tipos() -> str:
    """O texto de `todos.pyi`."""
    linhas = [
        f"from {modulo} import {nome}"
        for nome, modulo in sorted(_MODULOS.items(), key=lambda i: (i[1], i[0]))
    ]
    nomes = [f'    "{nome}",' for nome in __all__]
    aviso = ["# Gerado por `python -m app.todos`. Não editar.", "# ruff: noqa: I001"]
    return "\n".join([*aviso, "", *linhas, "", "__all__ = [", *nomes, "]", ""])


if __name__ == "__main__":
    _AQUI.with_suffix(".pyi").write_text(tipos(), "utf-8", newline="\n")
    sys.stdout.write(f"{len(__all__)} nomes em app/todos.pyi\n")
