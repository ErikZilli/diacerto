"""Lista de ordenar com itens do banco.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.database import TCriteria
from nucleo.util.std_class import to_text
from nucleo.widget.form.tsort_list import TSortList
from nucleo.widget.wrapper.adianti_database_widget_trait import AdiantiDatabaseWidgetTrait


class TDBSortList(AdiantiDatabaseWidgetTrait, TSortList):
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
        super().__init__(name)
        self.add_items(self.get_items_from_model(database, model, key, value, order_column, criteria))

    def _chaves_aceitas(self, escolhidas: set[str]) -> set[str]:
        """Também as das listas ligadas, de onde os itens podem vir."""
        listas = (self, *self._connected, *self._sources)
        return {to_text(chave) for lista in listas for chave in lista.get_items()}
