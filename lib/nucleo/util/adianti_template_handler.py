"""Troca marcas de um modelo de texto por propriedades, datas, números e contas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from calendar import monthrange
from collections.abc import Callable, MutableMapping
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.util.expressao import avaliar
from nucleo.util.std_class import is_scalar, ler_propriedade, to_text

_MARCA = re.compile(r"\{(.*?)\}")
_METODO = r"\{([A-Za-z]\w*)\(\)\}"
# Método e propriedade na mesma passada. O trecho comum para antes de um método, que pode estar dentro dele.
_MARCA_OU_METODO = re.compile(rf"{_METODO}|\{{((?:(?!{_METODO.replace('(', '(?:', 1)}).)*?)\}}")
_CONTA = re.compile(r"[-+*/\d.\s()]*")
_DATA = re.compile(r"date_format\((\s*|\d{4}-\d\d-\d\d(?: \d\d:\d\d:\d\d(?:\.\d+)?)?),\s*'([^']*)'\)")
_NUMERO = re.compile(r"number_format\(\s*(-?[\d.]*)\s*,\s*(\d+)\s*,\s*'([,.]*)'\s*,\s*'([,.]*)'\s*\)")
_ATRIBUICAO = re.compile(r"\{%\s*set\s+(\w+)\s*(\+?=)\s*([-+*/\d.\s()]*?)\s*%\}")

# Letras do date() do PHP
_MASCARA: dict[str, Callable[[datetime], str]] = {
    "d": lambda d: f"{d.day:02}",
    "j": lambda d: str(d.day),
    "m": lambda d: f"{d.month:02}",
    "n": lambda d: str(d.month),
    "Y": lambda d: f"{d.year:04}",
    "y": lambda d: f"{d.year % 100:02}",
    "H": lambda d: f"{d.hour:02}",
    "G": lambda d: str(d.hour),
    "h": lambda d: f"{d.hour % 12 or 12:02}",
    "g": lambda d: str(d.hour % 12 or 12),
    "i": lambda d: f"{d.minute:02}",
    "s": lambda d: f"{d.second:02}",
    "A": lambda d: "PM" if d.hour >= 12 else "AM",
    "a": lambda d: "pm" if d.hour >= 12 else "am",
    "N": lambda d: str(d.isoweekday()),
    "w": lambda d: str(d.isoweekday() % 7),
    "t": lambda d: str(_dias_no_mes(d)),
}


class AdiantiTemplateHandler:
    @staticmethod
    def replace(
        content: str | None,
        object: Any,
        cast: Callable[[Any], Any] | None = None,
        replace_methods: bool = False,
    ) -> str:
        """Troca `{nome}` e `{cidade->nome}` pelas propriedades do objeto.

        `{cidade?->nome}` devolve texto vazio se `cidade` for nulo; sem o `?`, é erro. Com
        `replace_methods`, `{metodo()}` chama métodos públicos: use só com modelo escrito pelo programador.
        """

        def trocar_ou_chamar(achado: re.Match[str]) -> str:
            if achado[1] is None:
                return trocar(achado)
            metodo = getattr(object, achado[1], None)
            return to_text(metodo()) if callable(metodo) else achado[0]

        def trocar(achado: re.Match[str]) -> str:
            propriedade = achado[achado.lastindex or 1]
            if "->" in propriedade:
                valor = _percorrer(object, propriedade)
            elif propriedade.isidentifier():
                valor = ler_propriedade(object, propriedade)
            else:
                return achado[0]
            return to_text(cast(valor) if cast and valor is not None else valor)

        try:
            # uma passada só: o que um método ou uma coluna devolve é dado, nunca lido de novo como modelo
            if replace_methods:
                return _MARCA_OU_METODO.sub(trocar_ou_chamar, content or "")
            return _MARCA.sub(trocar, content or "")
        except _CaminhoOpcionalVazio:
            return ""

    @staticmethod
    def evaluate_expression(expression: str) -> float:
        return avaliar(expression)

    @classmethod
    def replace_functions(cls, content: str) -> str:
        """Resolve `evaluate(...)`, `date_format(data, 'd/m/Y')` e `number_format(n, 2, ',', '.')`."""
        content = _trocar_contas(content)
        content = _DATA.sub(lambda m: _formatar_data(m[1], m[2]) if m[1].strip() else "", content)
        return _NUMERO.sub(lambda m: _formatar_numero(m[1], int(m[2]), m[3], m[4]) if m[1] else "", content)

    @classmethod
    def process_attribution(cls, content: str, replacements: MutableMapping[str, Any]) -> None:
        """Lê `{% set total = 10 %}` e `{% set total += 5 %}` para replacements["main"]."""
        principal = replacements.setdefault("main", {})
        for variavel, operador, expressao in _ATRIBUICAO.findall(content):
            valor = cls.evaluate_expression(expressao)
            principal[variavel] = principal.get(variavel, 0) + valor if operador == "+=" else valor


class _CaminhoOpcionalVazio(Exception):
    pass


def _percorrer(objeto: Any, caminho: str) -> Any:
    opcional = False
    for parte in caminho.split("->"):
        if objeto is None or is_scalar(objeto):
            if opcional:
                raise _CaminhoOpcionalVazio
            mensagem = "Trying to access a non-existent property (^1)"
            raise NucleoError(AdiantiCoreTranslator.translate(mensagem, caminho))
        opcional = opcional or parte.endswith("?")
        objeto = ler_propriedade(objeto, parte.removesuffix("?"))
    return objeto


def _trocar_contas(content: str) -> str:
    """Troca cada `evaluate(conta)` pelo resultado, achando o parêntese que fecha."""
    partes = []
    pos = 0
    while (inicio := content.find("evaluate(", pos)) >= 0:
        abre = inicio + len("evaluate(")
        nivel, fim = 1, abre
        while fim < len(content) and nivel:
            nivel += {"(": 1, ")": -1}.get(content[fim], 0)
            fim += 1
        conta = content[abre : fim - 1]
        partes.append(content[pos:inicio])
        if nivel or not _CONTA.fullmatch(conta):
            partes.append("evaluate(")  # não é uma conta: fica como está
            pos = abre
            continue
        valor = avaliar(conta)
        partes.append(to_text(valor) if valor.is_integer() else f"{valor:.14g}")
        pos = fim
    return "".join(partes) + content[pos:]


def _formatar_data(texto: str, mascara: str) -> str:
    try:
        data = datetime.fromisoformat(texto)
    except ValueError:
        return texto
    return "".join(_MASCARA[letra](data) if letra in _MASCARA else letra for letra in mascara)


def _formatar_numero(texto: str, casas: int, decimal: str, milhar: str) -> str:
    try:
        numero = Decimal(texto).quantize(Decimal(1).scaleb(-casas), ROUND_HALF_UP)
    except InvalidOperation:
        return texto
    return f"{numero:,.{casas}f}".translate({ord(","): milhar, ord("."): decimal})


def _dias_no_mes(data: datetime) -> int:
    return monthrange(data.year, data.month)[1]
