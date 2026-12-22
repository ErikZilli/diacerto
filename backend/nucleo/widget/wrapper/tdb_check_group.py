"""Caixas de marcar com itens do banco.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from nucleo.database import TCriteria
from nucleo.widget.form.tcheck_group import TCheckGroup
from nucleo.widget.wrapper.adianti_database_widget_trait import AdiantiDatabaseWidgetTrait


class TDBCheckGroup(AdiantiDatabaseWidgetTrait, TCheckGroup):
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

    @classmethod
    def reload_from_model(
        cls,
        form_name: str,
        field: str,
        database: str,
        model: Any,
        key: str,
        value: str,
        order_column: str | None = None,
        criteria: TCriteria | None = None,
        options: Mapping[str, Any] | None = None,
    ) -> None:
        """Troca os itens de um campo que já está na tela."""
        itens = cls.get_items_from_model(database, model, key, value, order_column, criteria)
        cls.reload(form_name, field, itens, options)
