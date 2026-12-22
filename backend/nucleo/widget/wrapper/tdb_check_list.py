"""Tabela de marcar linhas, com itens do banco.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.database import TCriteria
from nucleo.widget.form.tcheck_list import TCheckList
from nucleo.widget.wrapper.adianti_database_widget_trait import AdiantiDatabaseWidgetTrait, exigir


class TDBCheckList(AdiantiDatabaseWidgetTrait, TCheckList):
    """Mostra uma coluna só, sem título. Para mais colunas, use TCheckList com `fill_with`."""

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
        exigir("TDBCheckList", value=value)
        self.set_id_column(key)
        self.add_column(value.strip(), "", "left", "100%")
        self.fill_with(database, model, key, order_column, criteria)

    def _chaves_aceitas(self, escolhidas: set[str]) -> set[str]:
        return {linha["id"] for linha in self._datagrid.get_rows()}
