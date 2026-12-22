"""Itens de um componente vindos do banco.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from contextlib import nullcontext
from copy import deepcopy
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.database import TCriteria, TRepository, TTransaction
from nucleo.database.trecord import resolver_classe
from nucleo.util.std_class import ler_propriedade, to_text


class AdiantiDatabaseWidgetTrait:
    @classmethod
    def get_items_from_model(
        cls,
        database: str,
        model: Any,
        key: str,
        value: str,
        order_column: str | None = None,
        criteria: TCriteria | None = None,
    ) -> dict[Any, str]:
        """Chave e rótulo. `value` é uma coluna ou um modelo: `"{nome} ({cidade->nome})"`."""
        exigir(cls.__name__, value=value)
        value = value.strip()
        with transacao(database):  # o rótulo pode ler relação do banco
            objetos = cls.get_objects_from_model(database, model, key, order_column, criteria)
            itens = {chave: descrever(objeto, value) for chave, objeto in objetos.items()}
        if "{" in value and order_column is None:
            itens = dict(sorted(itens.items(), key=lambda par: par[1]))
        return itens

    @classmethod
    def get_objects_from_model(
        cls,
        database: str,
        model: Any,
        key: str,
        order_column: str | None = None,
        criteria: TCriteria | None = None,
    ) -> dict[Any, Any]:
        """Registros pela chave, na ordem de `order_column` ou da própria chave."""
        exigir(cls.__name__, database=database, model=model, key=key)
        key = key.strip()
        criterio = deepcopy(criteria) if criteria is not None else TCriteria()
        criterio.set_property("order", order_column or key)
        with transacao(database):
            objetos = TRepository(resolver_classe(model)).load(criterio, False)
            return {ler_propriedade(objeto, key): objeto for objeto in objetos}

    def _tipo(self) -> str:
        """O React desenha a classe de base: `TDBCombo` sai como `TCombo`."""
        base = next(c for c in type(self).__mro__ if c.__module__.startswith("nucleo.widget.form."))
        return base.__name__


def exigir(classe: str, **parametros: Any) -> None:
    for nome, valor in parametros.items():
        if not valor or (isinstance(valor, str) and not valor.strip()):
            mensagem = "The parameter (^1) of ^2 is required"
            raise NucleoError(AdiantiCoreTranslator.translate(mensagem, nome, classe))


def transacao(database: str) -> Any:
    """Usa a transação aberta, se for do mesmo banco. Senão abre uma conexão só para a leitura."""
    if TTransaction.get_database() == database:
        return nullcontext()
    return TTransaction.open_fake(database)


def descrever(objeto: Any, value: str) -> str:
    return objeto.render(value) if "{" in value else to_text(ler_propriedade(objeto, value))


def rotulos_das_chaves(regra: dict[str, Any], valores: Iterable[Any]) -> dict[str, str]:
    """Rótulo de cada chave já escolhida.

    Passa pelo critério do componente: chave trocada no navegador não mostra registro que a busca não
    mostraria. Valor que não pode ser chave é ignorado.
    """
    from nucleo.database import TFilter
    from nucleo.service.adianti_multi_search_service import _chave

    modelo = resolver_classe(regra["model"])
    chaves = [chave for chave in (_chave(v, regra, modelo) for v in valores) if chave is not None]
    if not chaves:
        return {}
    criterio = deepcopy(regra["criteria"]) if regra["criteria"] is not None else TCriteria()
    criterio.add(TFilter(regra["key"], "in", chaves, literal=True))
    with transacao(regra["database"]):
        objetos = TRepository(modelo).load(criterio, False)
        return {to_text(ler_propriedade(o, regra["key"])): descrever(o, regra["mask"]) for o in objetos}
