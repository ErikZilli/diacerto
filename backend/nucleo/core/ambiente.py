"""Troca ${VARIAVEL} por variável de ambiente nos arquivos de configuração, para segredo não ir ao git."""

from __future__ import annotations

import os
import re
from typing import Any

_VARIAVEL = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


def expandir_ambiente(valor: Any) -> Any:
    if isinstance(valor, dict):
        return {chave: expandir_ambiente(item) for chave, item in valor.items()}
    if isinstance(valor, list):
        return [expandir_ambiente(item) for item in valor]
    if isinstance(valor, str):
        return _VARIAVEL.sub(_ler, valor)
    return valor


def _ler(achado: re.Match[str]) -> str:
    nome = achado.group(1)
    if nome not in os.environ:
        raise KeyError(f"Variável de ambiente não definida: {nome}")
    return os.environ[nome]
