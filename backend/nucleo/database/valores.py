"""Regras comuns de valor: parâmetros, literais, SQL cru e variáveis de sessão."""

from __future__ import annotations

import itertools
import re
from collections.abc import MutableMapping
from decimal import Decimal
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.database.driver import quote
from nucleo.registry.tsession import TSession
from nucleo.util.std_class import to_text

_contador = itertools.count(1)
_SESSAO = re.compile(r"\{session\.([^}]+)\}")
_PSEUDO = re.compile(r":\[(.*?)\]:")
_COLUNA = re.compile(r'\w+|"[^"\x00]+"')
_COMENTARIO = re.compile(r"#|--|/\*")


def conferir_coluna(nome: str) -> str:
    """O nome da coluna entra cru no SQL, e em `Modelo.create(param)` ele vem de quem fez o pedido."""
    if not _COLUNA.fullmatch(nome):
        raise NucleoError(f"{AdiantiCoreTranslator.translate('Invalid name')}: {nome}")
    return nome


def parametro(valor: Any, variaveis: MutableMapping[str, Any]) -> str:
    """Guarda o valor e devolve o marcador `:par_N`."""
    nome = f"par_{next(_contador)}"
    variaveis[nome] = valor
    return f":{nome}"


def literal(valor: Any) -> str:
    """Literal SQL de um valor, para log e para instrução não preparada."""
    if valor is None:
        return "NULL"
    if isinstance(valor, bool):
        return "TRUE" if valor else "FALSE"
    if isinstance(valor, int | float | Decimal):
        return to_text(valor)
    return quote(to_text(valor))


def emitir(valor: Any, prepared: bool, variaveis: MutableMapping[str, Any]) -> str:
    """Valor comum: None e booleano saem escritos; o resto vira parâmetro ou literal."""
    if valor is None or isinstance(valor, bool) or not prepared:
        return literal(valor)
    return parametro(valor, variaveis)


def sql_cru(valor: Any, prepared: bool, variaveis: MutableMapping[str, Any]) -> str | None:
    """SQL que não deve ser escapado: `(SELECT ...` e `NOESC:...`. Outro valor devolve None.

    Dentro dele, `:[valor]:` vira parâmetro. Estes prefixos são para o programador: o engine apaga o que
    chegar do navegador começando assim (filter_input).

    Nunca ponha dado do usuário aqui, nem dentro de `:[...]:`: um valor com `]:` fecha o marcador e o resto
    vira SQL. Para dado do usuário, use TFilter com o valor separado, ou `Connection.prepare`.
    """
    if not isinstance(valor, str):
        return None
    if valor[:6] == "NOESC:":
        valor = valor[6:]
    elif valor[:7].upper() != "(SELECT":
        return None
    valor = _COMENTARIO.sub("", valor)
    return _PSEUDO.sub(lambda achado: emitir(achado[1], prepared, variaveis), valor)


def resolver_sessao(valor: Any) -> Any:
    """Troca `{session.x}` pelo valor da sessão. Sozinho no texto, mantém o tipo (e None fica None)."""
    if not isinstance(valor, str) or "{session." not in valor:
        return valor
    inteiro = _SESSAO.fullmatch(valor)
    if inteiro:
        return TSession.get_value(inteiro[1])
    return _SESSAO.sub(lambda achado: to_text(TSession.get_value(achado[1])), valor)
