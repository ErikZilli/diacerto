"""Parte comum das buscas remotas.

Na origem o navegador manda banco, modelo, coluna e critério junto de um md5 com semente fixa no código.
Aqui tudo isso vai em um parâmetro assinado, e do navegador só se lê o que a pessoa digitou.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from nucleo.database import TCriteria, TExpression, TFilter, TRepository, TTransaction
from nucleo.database.trecord import TRecord, resolver_classe
from nucleo.util.adianti_template_handler import AdiantiTemplateHandler
from nucleo.util.std_class import to_text

LIMITE = 1000


def nome_do_modelo(model: Any) -> str:
    return model if isinstance(model, str) else model.__name__


def colunas_de(texto: str) -> list[str]:
    return [coluna.strip() for coluna in texto.split(",") if coluna.strip()]


def filtro_de_texto(coluna: str, operador: str | None, valor: str) -> TFilter:
    """Espaço vale "qualquer coisa no meio": `jo silva` acha João da Silva. `%` e `_` são texto comum."""
    if not operador:
        operador = "ilike" if TTransaction.get_database_info().get("type") == "pgsql" else "like"
    if "like" in operador.lower():
        valor = f"%{re.sub('([!%_])', '!\\1', valor).replace(' ', '%')}%"
        return TFilter(coluna, operador, valor, literal=True, escape="!")
    return TFilter(coluna, operador, valor, literal=True)


def procurar(
    regra: dict[str, Any], montar_filtros: Callable[[type[TRecord]], list[TFilter]], exige_filtro: bool = True
) -> list[tuple[Any, str]]:
    """Registros que passam no critério assinado e em pelo menos um dos filtros, com o texto da máscara."""
    modelo = resolver_classe(regra["model"])
    with TTransaction.open(regra["database"]):
        filtros = montar_filtros(modelo)
        if exige_filtro and not filtros:
            return []
        criterio = regra["criteria"] or TCriteria()
        if filtros:
            procurados = TCriteria()
            for filtro in filtros:
                procurados.add(filtro, TExpression.OR_OPERATOR)
            criterio.add(procurados)
        if regra["order"]:
            criterio.set_property("order", regra["order"])
        criterio.set_property("limit", LIMITE)
        mascara = regra["mask"] or f"{{{colunas_de(regra['column'])[0]}}}"
        # a máscara é do programador, então pode chamar método do modelo: {nome_completo()}
        return [
            (objeto, to_text(AdiantiTemplateHandler.replace(mascara, objeto, None, True)))
            for objeto in TRepository(modelo).load(criterio, False)
        ]
