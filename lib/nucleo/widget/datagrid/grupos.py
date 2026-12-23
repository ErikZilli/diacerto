"""Quebra por grupo e totais do datagrid."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.util.chamada import chamar
from nucleo.util.std_class import to_text
from nucleo.widget.datagrid.tdatagrid_column import TDataGridColumn


@dataclass
class Acumulado:
    """Objetos e valores crus das colunas, para somar no fim."""

    objetos: list[Any] = field(default_factory=list)
    valores: dict[str, list[Any]] = field(default_factory=dict)

    def guardar(self, objeto: Any, valores: dict[str, Any]) -> None:
        self.objetos.append(objeto)
        for nome, valor in valores.items():
            self.valores.setdefault(nome, []).append(valor)


@dataclass
class Grupo:
    column: str
    prefix: str = ""
    subtotals: bool = True
    totlabels: bool = True
    transformer: Callable[..., Any] | None = None
    totfunclabel: bool = True
    mask: str | None = None
    aberto: bool = False
    current: Any = None
    label: str = ""
    soma: Acumulado = field(default_factory=Acumulado)


def numeros(valores: Sequence[Any]) -> list[Decimal]:
    """Só o que é número, inclusive em texto."""
    lidos = []
    for valor in valores:
        if valor is None or isinstance(valor, bool):
            continue
        try:
            numero = Decimal(str(valor))
        except InvalidOperation:
            continue
        if numero.is_finite():
            lidos.append(numero)
    return lidos


def celulas_de_total(
    colunas: Sequence[TDataGridColumn], soma: Acumulado, rotulo: str | None, com_funcao: bool
) -> dict[str, Any]:
    """Uma célula por coluna com total. `rotulo` fica na coluna antes da primeira delas."""
    celulas: dict[str, Any] = {}
    anterior: str | None = None
    for coluna in colunas:
        total = coluna.get_total_callback()
        if total is None:
            anterior = coluna.get_name() if not celulas else anterior
            continue
        if not celulas and rotulo and anterior is not None:
            celulas[anterior] = rotulo
        valor: Any = (
            chamar(total, soma.valores.get(coluna.get_name(), []), soma.objetos) if soma.objetos else 0
        )
        transformador = coluna.get_transformer()
        if transformador is not None and coluna.total_transformed() and soma.objetos:
            valor = chamar(transformador, valor, None, {}, None, None, None)
        elif transformador is None:
            valor = coluna.format_total(valor)
        prefixo = coluna.get_total_function_label() if com_funcao else None
        if hasattr(valor, "show"):
            valor = valor.show()
        celulas[coluna.get_name()] = f"{prefixo}{to_text(valor)}" if prefixo else valor
    return celulas


def total_geral() -> str:
    return AdiantiCoreTranslator.translate("Total")
