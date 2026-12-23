"""Etapas em setas, com itens do banco.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.database import TCriteria
from nucleo.util.std_class import ler_propriedade
from nucleo.widget.form.tarrow_step import TArrowStep
from nucleo.widget.wrapper.adianti_database_widget_trait import (
    AdiantiDatabaseWidgetTrait,
    descrever,
    exigir,
    transacao,
)


class TDBArrowStep(AdiantiDatabaseWidgetTrait, TArrowStep):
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
        exigir("TDBArrowStep", value=value)
        with transacao(database):
            self._objetos = self.get_objects_from_model(database, model, key, order_column, criteria)
            self.set_items({chave: descrever(objeto, value) for chave, objeto in self._objetos.items()})

    def set_color_column(self, color_column: str) -> None:
        """Coluna do modelo com a cor da etapa."""
        cores = {chave: ler_propriedade(objeto, color_column) for chave, objeto in self._objetos.items()}
        self.set_color_items(cores)
