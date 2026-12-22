"""Tabela em que se marcam linhas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from nucleo.control.taction import TAction
from nucleo.core.contexto import emitir_comando
from nucleo.database import TCriteria
from nucleo.util.std_class import ler_propriedade, to_text
from nucleo.widget.form.acao_do_campo import acao_json, exigir_estatica
from nucleo.widget.form.campos_com_acao import lista_de_textos
from nucleo.widget.form.tfield import TField

if TYPE_CHECKING:
    from nucleo.widget.datagrid.tdatagrid import TDataGrid
    from nucleo.widget.datagrid.tdatagrid_column import TDataGridColumn


class TCheckList(TField):
    """O valor é a lista dos ids marcados. Só volta id que está na lista."""

    def __init__(self, name: str) -> None:
        from nucleo.widget.datagrid.tdatagrid import TDataGrid

        super().__init__(name)
        self._datagrid: TDataGrid = TDataGrid()
        self._id_column: str | None = None
        self._size = "100%"
        self._height: Any = None
        self._check_all = True
        self._separator: str | None = None
        self._select_action: TAction | None = None

    def set_select_action(self, action: TAction) -> None:
        """Roda ao marcar ou desmarcar, com `key` da linha (sem ele, foi o marcar todos)."""
        self._select_action = exigir_estatica(action, "TCheckList.set_select_action")

    def set_size(self, width: Any, height: Any = None) -> None:
        self._size, self._height = width, height or self._height

    def set_height(self, height: Any) -> None:
        self._height = height

    def disable_check_all(self) -> None:
        """Tira o marcar todos."""
        self._check_all = False

    @staticmethod
    def check_all(form_name: str, name: str) -> None:
        emitir_comando("field_state", form=form_name, field=name, state="check_all")

    @staticmethod
    def check_none(form_name: str, name: str) -> None:
        emitir_comando("field_state", form=form_name, field=name, state="check_none")

    def set_id_column(self, name: str) -> None:
        """Coluna que identifica a linha. Sem isso, é a primeira."""
        self._id_column = name

    def add_column(self, name: str, label: str, align: str = "left", width: Any = None) -> TDataGridColumn:
        from nucleo.widget.datagrid.tdatagrid_column import TDataGridColumn

        self._id_column = self._id_column or name
        return self._datagrid.add_column(TDataGridColumn(name, label, align, width))

    def add_item(self, object: Any) -> dict[str, Any]:
        linha = self._datagrid.add_item(object)
        linha["id"] = to_text(ler_propriedade(object, self._id_column or "id"))
        return linha

    def add_items(self, objects: Iterable[Any]) -> None:
        for objeto in objects or ():
            self.add_item(objeto)

    def fill_with(
        self,
        database: str,
        model: Any,
        key: str,
        order_column: str | None = None,
        criteria: TCriteria | None = None,
    ) -> None:
        from nucleo.widget.wrapper.adianti_database_widget_trait import AdiantiDatabaseWidgetTrait, transacao

        self._id_column = self._id_column or key
        with transacao(database):  # a coluna pode ler relação do banco
            objetos = AdiantiDatabaseWidgetTrait.get_objects_from_model(
                database, model, key, order_column, criteria
            )
            self.add_items(objetos.values())

    def clear(self) -> None:
        self._datagrid.clear()

    def get_items(self) -> list[Any]:
        return self._datagrid.get_items()

    def set_value_separator(self, sep: str) -> None:
        self._separator = sep

    def set_value(self, value: Any) -> None:
        if self._separator and isinstance(value, str):
            value = value.split(self._separator) if value else []
        super().set_value(value)

    def get_post_data(self) -> Any:
        marcados = set(lista_de_textos(super().get_post_data()))
        valores = [linha["id"] for linha in self._datagrid.get_rows() if linha["id"] in marcados]
        return self._separator.join(valores) if self._separator else valores

    def _props(self) -> dict[str, Any]:
        grade = self._datagrid._props()
        return {
            **super()._props(),
            "value": lista_de_textos(self._value),
            "columns": grade["columns"],
            "rows": [{"id": linha["id"], "cells": linha["cells"]} for linha in grade["rows"]],
            "check_all": None if self._check_all else False,
            "height": self._height,
            "select_action": acao_json(self._select_action),
        }
