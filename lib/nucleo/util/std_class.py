"""Objeto simples (stdClass do PHP) e leitura de propriedades por nome."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any
from uuid import UUID

ESCALARES = (str, int, float, bool, Decimal, date, time, UUID, bytes)


class StdClass:
    """Objeto de atributos livres. Atributo ausente vale None, como no PHP."""

    def __init__(self, dados: Mapping[str, Any] | None = None, /, **campos: Any) -> None:
        self.__dict__.update(dados or {})
        self.__dict__.update(campos)

    def __getattr__(self, nome: str) -> Any:
        if nome.startswith("__") or nome == "keys":  # dict(objeto) procura keys()
            raise AttributeError(nome)
        return None

    def __iter__(self) -> Iterator[tuple[str, Any]]:
        return iter(self.__dict__.items())

    def __eq__(self, outro: object) -> bool:
        return isinstance(outro, StdClass) and self.__dict__ == outro.__dict__

    __hash__ = None  # type: ignore[assignment]

    def __repr__(self) -> str:
        return f"StdClass({self.__dict__!r})"


def is_scalar(valor: Any) -> bool:
    """is_scalar do PHP, mais os tipos que os drivers Python devolvem prontos (Decimal, data, UUID)."""
    return isinstance(valor, ESCALARES)


def to_text(valor: Any) -> str:
    """Conversão para texto com as regras do PHP: None e False viram vazio, True vira 1, 5.0 vira 5."""
    if valor is None or valor is False:
        return ""
    if valor is True:
        return "1"
    if isinstance(valor, float) and valor.is_integer() and abs(valor) < 1e15:
        return str(int(valor))
    if isinstance(valor, datetime):
        return valor.isoformat(" ")
    if isinstance(valor, bytes):
        return valor.decode("utf-8", "replace")
    return str(valor)


def ler_propriedade(objeto: Any, nome: str) -> Any:
    """Lê `nome` de registro, dicionário ou objeto. Registro e dicionário devolvem None se não houver."""
    leitor = getattr(type(objeto), "_ler", None)
    if leitor is not None:
        return leitor(objeto, nome)
    if isinstance(objeto, Mapping):
        return objeto.get(nome)
    if nome.startswith("_"):
        return None
    return getattr(objeto, nome, None)
