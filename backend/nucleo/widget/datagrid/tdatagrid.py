"""Tabela de registros. Mínimo da F2: grupos, popover, busca e totais entram na F3.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.contexto import requisicao_atual
from nucleo.util.adianti_template_handler import AdiantiTemplateHandler
from nucleo.util.chamada import chamar
from nucleo.util.std_class import is_scalar, ler_propriedade, to_text
from nucleo.widget.base.telement import TElement
from nucleo.widget.datagrid.tdatagrid_action import TDataGridAction
from nucleo.widget.datagrid.tdatagrid_column import TDataGridColumn

_DA_LISTA = ("offset", "limit", "page", "first_page", "order", "direction")


class TDataGrid(TElement):
    def __init__(self) -> None:
        super().__init__("table")
        self._columns: list[TDataGridColumn] = []
        self._actions: list[TDataGridAction] = []
        self._rows: list[dict[str, Any]] = []
        self._items: list[Any] = []
        self._footer: dict[str, str] = {}
        self._action_side = "left"
        self._printing = False
        self._page_size = "A4"
        self._page_orientation = "portrait"

    def add_column(self, object: TDataGridColumn, action: TAction | None = None) -> TDataGridColumn:
        if action is not None:
            object.set_action(action)
        self._columns.append(object)
        return object

    def get_columns(self) -> list[TDataGridColumn]:
        return self._columns

    def get_total_columns(self) -> int:
        return len(self._columns) + len(self._actions)

    def add_action(self, action: TDataGridAction, label: str | None = None, image: str | None = None) -> None:
        if label is not None:
            action.set_label(label)
        if image is not None:
            action.set_image(image)
        self._actions.append(action)

    def set_action_side(self, side: str) -> None:
        self._action_side = side

    def create_model(self) -> None:
        """Existe pela compatibilidade: as colunas são lidas na hora de desenhar."""

    def clear(self) -> None:
        self._rows, self._items = [], []

    def add_items(self, objects: Iterable[Any]) -> None:
        for objeto in objects:
            self.add_item(objeto)

    def add_item(self, object: Any) -> dict[str, Any]:
        """Monta a linha na hora, enquanto a transação está aberta: a célula pode ler relação do banco."""
        linha: dict[str, Any] = {"cells": {}}
        chave = getattr(type(object), "PRIMARYKEY", "id")
        identificador = ler_propriedade(object, chave)
        if identificador is not None:
            linha["id"] = identificador
        edicoes = {}
        for coluna in self._columns:
            nome = coluna.get_name()
            valor = original = self.get_column_content(object, nome)
            transformador = coluna.get_transformer()
            if transformador is not None:
                valor = chamar(transformador, valor, object, linha)
            linha["cells"][nome] = valor.show() if hasattr(valor, "show") else valor
            edicao = coluna.get_edit_action()
            if edicao is not None:
                edicoes[nome] = {"value": to_text(original), "action": self._acao(edicao, object)}
        if edicoes:
            linha["edits"] = edicoes
        if self._actions:
            linha["actions"] = [self._acao(acao, object) for acao in self._actions]
        self._rows.append(linha)
        self._items.append(object)
        return linha

    @staticmethod
    def _acao(acao: TDataGridAction, objeto: Any) -> dict[str, Any] | None:
        condicao = acao.get_display_condition()
        if condicao is not None and not condicao(objeto):
            return None
        pronta = acao.prepare(objeto)
        recebidos = requisicao_atual().params
        if recebidos.get("class") == pronta.get_action()[0]:  # volta para a mesma página da lista
            for nome in _DA_LISTA:
                if recebidos.get(nome) and nome not in pronta.get_parameters():
                    pronta.set_parameter(nome, recebidos[nome])
        return pronta.to_json()

    @staticmethod
    def get_column_content(object: Any, name: str) -> Any:
        """Valor da coluna. Nome com `{}` é um modelo: `{cidade->nome}`."""
        if "{" in name:
            return AdiantiTemplateHandler.replace(name, object)
        if "->" in name:
            return AdiantiTemplateHandler.replace(f"{{{name}}}", object)
        valor = ler_propriedade(object, name)
        return valor if valor is None or is_scalar(valor) else ""

    def get_items(self) -> list[Any]:
        return self._items

    def get_rows(self) -> list[dict[str, Any]]:
        """Linhas já montadas, no formato do contrato."""
        return self._rows

    def set_footer(self, footer: dict[str, str]) -> None:
        """Texto do rodapé por nome de coluna."""
        self._footer = footer

    def prepare_for_printing(self) -> None:
        self._printing = True

    def is_printing(self) -> bool:
        return self._printing

    def set_page_size(self, page_size: str) -> None:
        self._page_size = page_size

    def get_page_size(self) -> str:
        return self._page_size

    def set_page_orientation(self, page_orientation: str) -> None:
        self._page_orientation = page_orientation

    def get_page_orientation(self) -> str:
        return self._page_orientation

    def _coluna(self, coluna: TDataGridColumn) -> dict[str, Any]:
        dados: dict[str, Any] = {
            "name": coluna.get_name(),
            "label": coluna.get_label(),
            "align": coluna.get_align(),
            "width": coluna.get_width(),
            "auto_hide": coluna.get_auto_hide(),
            "visible": None if coluna.is_visible() else False,
        }
        acao = coluna.get_action()
        if acao is not None:
            recebidos = requisicao_atual().params
            ordem = acao.get_parameter("order")
            if ordem:
                atual = None
                if recebidos.get("order") == ordem:
                    atual = "desc" if str(recebidos.get("direction")).lower() == "desc" else "asc"
                dados["sorted"] = atual
                acao = acao.clone_with_parameters({"direction": "desc" if atual == "asc" else "asc"})
            dados["action"] = acao.to_json()
        return {chave: valor for chave, valor in dados.items() if valor is not None}

    def _props(self) -> dict[str, Any]:
        acoes = [
            {
                "label": acao.get_label(),
                "icon": acao.get_image(),
                "class": acao.get_button_class(),
                "use_button": acao.get_use_button() or None,
            }
            for acao in self._actions
        ]
        return {
            "id": self.get_property("id"),
            "columns": [self._coluna(coluna) for coluna in self._columns],
            "actions": [{k: v for k, v in acao.items() if v is not None} for acao in acoes],
            "action_side": self._action_side,
            "rows": self._rows,
            "footer": self._footer or None,
        }
