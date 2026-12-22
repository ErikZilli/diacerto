"""Converte valores Python para o que o contrato JSON aceita (docs/framework/contrato-json.md, seção 3)."""

from __future__ import annotations

import math
from collections.abc import Mapping
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any
from uuid import UUID

_MAIOR_INTEIRO_JS = 2**53


def para_json(valor: Any) -> Any:
    if valor is None or isinstance(valor, str | bool):
        return valor
    if isinstance(valor, int):
        return valor if abs(valor) <= _MAIOR_INTEIRO_JS else str(valor)
    if isinstance(valor, float):
        return valor if math.isfinite(valor) else None
    if isinstance(valor, Decimal):
        return format(valor, "f")
    if isinstance(valor, UUID):
        return str(valor)
    if isinstance(valor, datetime | date | time):
        return valor.isoformat()
    if isinstance(valor, Mapping):
        return {str(chave): para_json(item) for chave, item in valor.items()}
    if isinstance(valor, list | tuple | set | frozenset):
        return [para_json(item) for item in valor]
    raise TypeError(f"{type(valor).__name__} não cabe no contrato JSON")
