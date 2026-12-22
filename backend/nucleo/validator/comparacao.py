"""Comparação de valores de formulário, que chegam como texto."""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Any

from nucleo.util.std_class import to_text

_NUMERO = re.compile(r"\s*[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?\s*", re.ASCII)


def e_numero(valor: Any) -> bool:
    """is_numeric do PHP: aceita texto numérico; recusa booleano, vazio e NaN."""
    return not isinstance(valor, bool) and valor is not None and _NUMERO.fullmatch(to_text(valor)) is not None


def comparar(valor: Any, limite: Any) -> int:
    """-1, 0 ou 1. Dois números comparam como número; senão, como texto (serve para data em ISO)."""
    a: Any = to_text(valor)
    b: Any = to_text(limite)
    if e_numero(valor) and e_numero(limite):
        a, b = Decimal(a.strip()), Decimal(b.strip())
    return (a > b) - (a < b)
