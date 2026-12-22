"""Chama no navegador uma função registrada.

A origem escreve JavaScript em texto na página, o que abre XSS. Aqui só vai o nome de uma função que o
React registrou com `registrarFuncao('nome', fn)`, e os argumentos dela.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.core.contexto import emitir_comando


class TScript:
    @staticmethod
    def create(function: str, *args: Any) -> None:
        """`TScript.create("set_page_title", "Clientes")`."""
        from nucleo.widget.form.acao_do_campo import nome_de_funcao

        emitir_comando("script", function=nome_de_funcao(function), args=list(args))
