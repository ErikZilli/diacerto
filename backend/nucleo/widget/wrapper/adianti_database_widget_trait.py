"""Itens de um componente vindos do banco.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from contextlib import nullcontext
from copy import deepcopy
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError, ValidacaoError
from nucleo.database import TCriteria, TRepository, TTransaction
from nucleo.database.trecord import resolver_classe
from nucleo.util.adianti_template_handler import AdiantiTemplateHandler
from nucleo.util.std_class import ler_propriedade, to_text
from nucleo.widget.form.campos_com_acao import lista_de_textos

_POR_CONSULTA = 500  # os bancos limitam quantos valores cabem em um IN


class AdiantiDatabaseWidgetTrait:
    _confere_chave = True
    _items: Any
    _name: str
    _value: Any
    get_label: Callable[[], str | None]

    def disable_key_validation(self) -> None:
        """Aceita chave que não está entre as opções do campo.

        Para campo com as opções trocadas na tela (`reload`) por outro critério. Aí a página confere a chave
        antes de gravar.
        """
        self._confere_chave = False

    def validate(self) -> None:
        """Além dos validadores, recusa chave que o critério do campo não mostraria."""
        super().validate()  # type: ignore[misc]
        if self._confere_chave and self._value not in (None, "", []):
            escolhidas = set(lista_de_textos(self._value))
            if not escolhidas or escolhidas - self._chaves_aceitas(escolhidas):
                raise opcao_invalida(self.get_label() or self._name)

    def _chaves_aceitas(self, escolhidas: set[str]) -> set[str]:
        return {to_text(chave) for chave in self._items}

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


def opcao_invalida(campo: str) -> ValidacaoError:
    return ValidacaoError(AdiantiCoreTranslator.translate("The option chosen in ^1 is not available", campo))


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
    """`value` é do programador, então o modelo pode chamar método: `"{nome_completo()}"`."""
    if "{" not in value:
        return to_text(ler_propriedade(objeto, value))
    return AdiantiTemplateHandler.replace(value, objeto, None, True)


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
    rotulos = {}
    with transacao(regra["database"]):
        for inicio in range(0, len(chaves), _POR_CONSULTA):
            criterio = deepcopy(regra["criteria"]) if regra["criteria"] is not None else TCriteria()
            criterio.add(TFilter(regra["key"], "in", chaves[inicio : inicio + _POR_CONSULTA], literal=True))
            for objeto in TRepository(modelo).load(criterio, False):
                rotulos[to_text(ler_propriedade(objeto, regra["key"]))] = descrever(objeto, regra["mask"])
    return rotulos
