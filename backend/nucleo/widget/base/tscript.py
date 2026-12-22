"""Chama no navegador uma função registrada.

A origem escreve JavaScript em texto na página, o que abre XSS. Aqui só vai o nome de uma função que o
React registrou com `registrarFuncao('nome', fn)`, e os argumentos dela.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import emitir_comando
from nucleo.core.excecoes import NucleoError


class TScript:
    @staticmethod
    def create(function: str, *args: Any) -> None:
        """`TScript.create("set_page_title", "Clientes")`."""
        if not function.isidentifier():
            raise NucleoError(f"{AdiantiCoreTranslator.translate('Invalid name')}: {function[:40]}")
        emitir_comando("script", function=function, args=list(args))
