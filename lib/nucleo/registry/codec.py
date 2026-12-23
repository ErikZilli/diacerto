"""Transforma valores da sessão e do cache em texto JSON e de volta, sem perder o tipo.

Nada de pickle: ler um pickle adulterado executa código. Aqui só voltam os tipos da lista.
"""

from __future__ import annotations

import json
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any
from uuid import UUID

from nucleo.util.std_class import StdClass

_MARCA = "$t"


def codificar(valor: Any) -> str:
    return json.dumps(_simples(valor), ensure_ascii=False, separators=(",", ":"))


def decodificar(texto: str) -> Any:
    return _original(json.loads(texto))


def _simples(valor: Any) -> Any:
    from nucleo.database.tcriteria import TCriteria
    from nucleo.database.tfilter import TFilter

    if valor is None or isinstance(valor, str | bool | int | float):
        return valor
    if isinstance(valor, dict):
        if _MARCA not in valor and all(isinstance(chave, str) for chave in valor):
            return {chave: _simples(item) for chave, item in valor.items()}
        # chave que não é texto (ou igual à marca) vai em pares, para voltar igual
        return {_MARCA: "dict", "v": [[_simples(k), _simples(v)] for k, v in valor.items()]}
    if isinstance(valor, list):
        return [_simples(item) for item in valor]
    if isinstance(valor, tuple):
        return {_MARCA: "tuple", "v": [_simples(item) for item in valor]}
    for tipo, nome in ((Decimal, "decimal"), (UUID, "uuid")):
        if isinstance(valor, tipo):
            return {_MARCA: nome, "v": str(valor)}
    if isinstance(valor, date | time):
        return {_MARCA: type(valor).__name__, "v": valor.isoformat()}
    if isinstance(valor, StdClass):
        return {_MARCA: "StdClass", "v": _simples(dict(iter(valor)))}
    if isinstance(valor, TFilter | TCriteria):
        return {_MARCA: type(valor).__name__, "v": _simples(valor.to_dict())}
    raise TypeError(f"{type(valor).__name__} não pode ir para a sessão nem para o cache")


def _original(valor: Any) -> Any:
    if isinstance(valor, list):
        return [_original(item) for item in valor]
    if not isinstance(valor, dict):
        return valor
    if _MARCA not in valor:
        return {chave: _original(item) for chave, item in valor.items()}
    from nucleo.database.tcriteria import TCriteria
    from nucleo.database.tfilter import TFilter

    conteudo = _original(valor["v"])
    match valor[_MARCA]:
        case "dict":
            return {chave: item for chave, item in conteudo}
        case "tuple":
            return tuple(conteudo)
        case "decimal":
            return Decimal(conteudo)
        case "uuid":
            return UUID(conteudo)
        case "datetime":
            return datetime.fromisoformat(conteudo)
        case "date":
            return date.fromisoformat(conteudo)
        case "time":
            return time.fromisoformat(conteudo)
        case "StdClass":
            return StdClass(conteudo)
        case "TFilter":
            return TFilter.from_dict(conteudo)
        case "TCriteria":
            return TCriteria.from_dict(conteudo)
    raise ValueError(f"Tipo desconhecido: {valor[_MARCA]}")
