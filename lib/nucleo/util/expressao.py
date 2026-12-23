"""Avaliador de expressões aritméticas (a classe Math\\Parser da origem), sem usar eval."""

from __future__ import annotations

import ast
import operator
from collections.abc import Callable
from typing import Any

from nucleo.core.excecoes import NucleoError

_OPERACOES: dict[type[ast.AST], Callable[..., Any]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def avaliar(expressao: str) -> float:
    """Aceita números, + - * / e parênteses."""
    try:
        return float(_calcular(ast.parse(expressao.strip(), mode="eval").body))
    except (SyntaxError, ValueError, RecursionError, MemoryError, OverflowError):
        raise NucleoError(f"Expressão inválida: {expressao}") from None
    except ZeroDivisionError:
        raise NucleoError(f"Divisão por zero: {expressao}") from None


def _calcular(no: ast.AST) -> float:
    if isinstance(no, ast.Constant) and isinstance(no.value, int | float) and not isinstance(no.value, bool):
        return float(no.value)
    if isinstance(no, ast.BinOp) and type(no.op) in _OPERACOES:
        return _OPERACOES[type(no.op)](_calcular(no.left), _calcular(no.right))
    if isinstance(no, ast.UnaryOp) and type(no.op) in _OPERACOES:
        return _OPERACOES[type(no.op)](_calcular(no.operand))
    raise ValueError(type(no).__name__)
