"""Vários registros escolhidos por busca no banco.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from nucleo.database import TCriteria
from nucleo.database.trecord import resolver_classe
from nucleo.widget.form.campos_com_acao import lista_de_textos
from nucleo.widget.form.tmulti_search import TMultiSearch
from nucleo.widget.wrapper.adianti_database_widget_trait import (
    AdiantiDatabaseWidgetTrait,
    exigir,
    rotulos_das_chaves,
)
from nucleo.widget.wrapper.tdb_entry import acao_de_servico


class TDBMultiSearch(AdiantiDatabaseWidgetTrait, TMultiSearch):
    def __init__(
        self,
        name: str,
        database: str,
        model: Any,
        key: str,
        value: str,
        order_column: str | None = None,
        criteria: TCriteria | None = None,
    ) -> None:
        """`value` aceita várias colunas separadas por vírgula: procura em todas e mostra a primeira."""
        super().__init__(name)
        exigir(type(self).__name__, database=database, model=model, key=key, value=value)
        self._service_class = "AdiantiMultiSearchService"
        politica = str(getattr(resolver_classe(model), "IDPOLICY", "") or "")
        self._busca: dict[str, Any] = {
            "database": database,
            "model": model,
            "key": key.strip(),
            "column": value.strip(),
            "order_column": order_column,
            "mask": f"{{{value.split(',')[0].strip()}}}",
            "criteria": criteria,
            "operator": None,
            "id_search": True,
            "id_text_search": politica.startswith("uuid"),
        }
        self._lidos: dict[str, str | None] = {}

    def set_service(self, service: str) -> None:
        """Outra classe com `on_search` estático. Recebe `signed` e `value`."""
        self._service_class = service

    def _mudar(self, **dados: Any) -> None:
        self._busca.update(dados)
        self._lidos = {}

    def disable_id_search(self) -> None:
        """Número digitado não procura mais pela chave."""
        self._mudar(id_search=False)

    def enable_id_textual_search(self) -> None:
        """Para chave que é texto."""
        self._mudar(id_text_search=True)

    def set_operator(self, operator: str) -> None:
        self._mudar(operator=operator)

    def set_mask(self, mask: str) -> None:
        """Texto do item: `"{nome} ({uf})"`."""
        self._mudar(mask=mask)

    def set_filter_columns(self, columns: str | Iterable[str]) -> None:
        self._mudar(column=columns if isinstance(columns, str) else ",".join(columns))

    def ler_rotulos(self, valores: Iterable[Any]) -> None:
        """Lê do banco, de uma vez, o rótulo das chaves que ainda não foram lidas."""
        chaves = dict.fromkeys(chave for valor in valores for chave in self._chaves(valor))
        novas = [chave for chave in chaves if chave not in self._lidos]
        if novas:
            achados = rotulos_das_chaves({**self._busca, "id_text": self._busca["id_text_search"]}, novas)
            self._lidos.update({chave: achados.get(chave) for chave in novas})

    def _chaves(self, valor: Any) -> list[str]:
        if self._separator and isinstance(valor, str):
            valor = valor.split(self._separator) if valor else None
        return lista_de_textos(valor)

    def _chaves_aceitas(self, escolhidas: set[str]) -> set[str]:
        self.ler_rotulos([list(escolhidas)])
        return {chave for chave in escolhidas if self._lidos.get(chave) is not None}

    def _rotulos(self) -> dict[str, str]:
        """Só do que está escolhido. O resto o cliente procura pelo serviço."""
        self.ler_rotulos([self._value])
        lidos = ((chave, self._lidos[chave]) for chave in self._chaves(self._value))
        return {chave: rotulo for chave, rotulo in lidos if rotulo is not None}

    def _props(self) -> dict[str, Any]:
        from nucleo.service import AdiantiMultiSearchService

        self._items = dict(self._rotulos())
        assinado = AdiantiMultiSearchService.assinar(**self._busca, min_length=self._min_search)
        return {**super()._props(), "service": acao_de_servico(self._service_class, assinado)}
