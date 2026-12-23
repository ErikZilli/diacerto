"""Tabela de registros. Mínimo da F2: grupos, popover, busca e totais entram na F3.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING, Any

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import emitir_comando, requisicao_atual
from nucleo.core.excecoes import NucleoError
from nucleo.util.adianti_template_handler import AdiantiTemplateHandler
from nucleo.util.chamada import chamar
from nucleo.util.expressao import avaliar
from nucleo.util.std_class import is_scalar, ler_propriedade, to_text
from nucleo.widget.base.telement import TElement, texto_do_no
from nucleo.widget.datagrid.grupos import Acumulado, Grupo, celulas_de_total, total_geral
from nucleo.widget.datagrid.tdatagrid_action import TDataGridAction
from nucleo.widget.datagrid.tdatagrid_action_group import TDataGridActionGroup
from nucleo.widget.datagrid.tdatagrid_column import TDataGridColumn

if TYPE_CHECKING:
    from nucleo.widget.form.tfield import TField

_t = AdiantiCoreTranslator.translate
_CONTA = re.compile(r"(\w*)\s*=(.+)")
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
        self._action_groups: list[TDataGridActionGroup] = []
        self._groups: list[Grupo] = []
        self._total = Acumulado()
        self._popovers: list[dict[str, Any]] = []
        self._search_input: str | None = None
        self._search_attributes: list[str] = []
        self._scrollable = False
        self._height: Any = None
        self._metadata: dict[str, Any] = {}
        self._page_navigation: Any = None
        self._search_form: Any = None
        self._edit_form: Any = None

    def set_id(self, id: str) -> None:
        self.set_property("id", id)

    def add_column(self, object: TDataGridColumn, action: TAction | None = None) -> TDataGridColumn:
        if action is not None:
            object.set_action(action)
        self._columns.append(object)
        return object

    def get_columns(self) -> list[TDataGridColumn]:
        return self._columns

    def get_total_columns(self) -> int:
        return len(self._columns) + len(self._actions) + len(self._action_groups)

    def add_action(self, action: TDataGridAction, label: str | None = None, image: str | None = None) -> None:
        if label is not None:
            action.set_label(label)
        if image is not None:
            action.set_image(image)
        if not action.field_defined():
            mensagem = "You must define the field for the action (^1)"
            raise NucleoError(_t(mensagem, action.to_string()))
        self._actions.append(action)

    def set_actions(self, actions: Iterable[TDataGridAction]) -> None:
        self._actions = []
        for acao in actions:
            self.add_action(acao)

    def add_action_group(self, object: TDataGridActionGroup) -> None:
        self._action_groups.append(object)

    # --- grupos ---------------------------------------------------------------------------------------

    def add_group(
        self,
        column: str,
        prefix: str = "",
        subtotals: bool = True,
        indent: bool = True,
        totlabels: bool = True,
        transformer: Callable[..., Any] | None = None,
        tot_function_label: bool = True,
    ) -> None:
        """Quebra a lista quando `column` muda. Os itens têm que vir ordenados por ela.

        `totlabels` repete o nome do grupo no subtotal. `transformer(rótulo, objeto, datagrid)`. O recuo
        por nível é do cliente, então `indent` não muda nada.
        """
        self._groups.append(Grupo(column, prefix, subtotals, totlabels, transformer, tot_function_label))

    def set_group_column(self, column: str, mask: str, transformer: Callable[..., Any] | None = None) -> None:
        """Um grupo só, com o título em um modelo: `"Cidade: {cidade->nome}"`."""
        self._groups = [Grupo(column, "", False, False, transformer, False, mask)]

    def get_groups(self) -> list[Grupo]:
        return self._groups

    def use_group_total(self, group_total: Any = None) -> None:
        if not self._groups:
            raise NucleoError(_t("You must call ^1 before ^2", "set_group_column()", "use_group_total()"))
        self._groups[0].subtotals = True

    def remap_group_column(self, oldname: str, newname: str) -> None:
        for grupo in self._groups:
            if grupo.column == oldname:
                grupo.column = newname

    def _abrir_grupos(self, objeto: Any) -> None:
        atuais = [self.get_column_content(objeto, grupo.column) for grupo in self._groups]
        pares = enumerate(zip(self._groups, atuais, strict=True))
        mudou = next((i for i, (g, atual) in pares if not g.aberto or g.current != atual), None)
        if mudou is None:
            return
        self._rows += self._subtotais(mudou)
        for nivel in range(mudou, len(self._groups)):
            grupo = self._groups[nivel]
            rotulo: Any = AdiantiTemplateHandler.replace(grupo.mask, objeto) if grupo.mask else atuais[nivel]
            if grupo.transformer is not None:
                rotulo = chamar(grupo.transformer, rotulo, objeto, self)
            grupo.aberto, grupo.current, grupo.soma = True, atuais[nivel], Acumulado()
            grupo.label = grupo.prefix + texto_do_no(rotulo.show() if hasattr(rotulo, "show") else rotulo)
            self._rows.append({"kind": "group", "level": nivel, "label": grupo.label})

    def _subtotais(self, desde: int = 0) -> list[dict[str, Any]]:
        """Do grupo de dentro para o de fora."""
        linhas = []
        for nivel in reversed(range(desde, len(self._groups))):
            grupo = self._groups[nivel]
            if not grupo.aberto or not grupo.subtotals:
                continue
            rotulo = grupo.label if grupo.totlabels else None
            celulas = celulas_de_total(self._visiveis(), grupo.soma, rotulo, grupo.totfunclabel)
            linhas.append({"kind": "subtotal", "level": nivel, "cells": celulas})
        return linhas

    def _visiveis(self) -> list[TDataGridColumn]:
        return [coluna for coluna in self._columns if coluna.is_visible()]

    # --- busca, balão e altura ------------------------------------------------------------------------

    def enable_search(self, input: TField, attributes: str) -> None:
        """Filtra as linhas da página atual pelo que for digitado em `input`.

        `attributes` são colunas separadas por vírgula. Chame antes de `add_items`.
        """
        if self._items:
            raise NucleoError(_t("You must call ^1 before ^2", "enable_search()", "add_item()"))
        self._search_input = input.get_name()
        self._search_attributes += [nome.strip() for nome in attributes.split(",") if nome.strip()]

    def set_search_attributes(self, attributes: Iterable[str]) -> None:
        self._search_attributes = list(attributes)

    def enable_popover(
        self,
        title: str,
        content: Any,
        popside: str | None = None,
        popcondition: Callable[[Any], Any] | None = None,
    ) -> None:
        """Balão ao passar o mouse. Título e conteúdo são modelos com `{campo}`."""
        self._popovers.append(
            {"title": title, "content": content, "side": popside, "condition": popcondition}
        )

    def _balao(self, objeto: Any) -> dict[str, Any] | None:
        from nucleo.widget.util.comum import balao

        for modelo in reversed(self._popovers):  # vale o último que se aplica, como na origem
            if modelo["condition"] is None or modelo["condition"](objeto):
                return balao(modelo["title"], modelo["content"], objeto, modelo["side"], metodos=True)
        return None

    def make_scrollable(self) -> None:
        """As linhas rolam dentro da altura de `set_height`, com o título fixo."""
        self._scrollable = True

    def is_scrollable(self) -> bool:
        return self._scrollable

    def set_height(self, height: Any) -> None:
        self._height = height

    def get_height(self) -> Any:
        return self._height

    # --- linhas ---------------------------------------------------------------------------------------

    def set_action_side(self, side: str) -> None:
        self._action_side = side

    def create_model(self) -> None:
        """Existe pela compatibilidade: as colunas são lidas na hora de desenhar."""

    def clear(self) -> None:
        self._rows, self._items = [], []
        self._total = Acumulado()
        for grupo in self._groups:
            grupo.aberto, grupo.soma = False, Acumulado()

    def rebuild(self) -> None:
        """Monta as linhas de novo, depois de mudar colunas ou grupos."""
        itens = self._items
        self.clear()
        self.add_items(itens)

    def add_items(self, objects: Iterable[Any]) -> None:
        for objeto in objects:
            self.add_item(objeto)

    def add_item(self, object: Any) -> dict[str, Any]:
        """Monta a linha na hora, enquanto a transação está aberta: a célula pode ler relação do banco."""
        self._abrir_grupos(object)
        linha: dict[str, Any] = {"cells": {}}
        chave = getattr(type(object), "PRIMARYKEY", "id")
        identificador = ler_propriedade(object, chave)
        if identificador is not None:
            linha["id"] = identificador
        edicoes, crus = {}, {}
        anterior = self._items[-1] if self._items else None
        for coluna in self._columns:
            nome = coluna.get_name()
            valor = original = crus[nome] = self.get_column_content(object, nome)
            transformador = coluna.get_transformer()
            if transformador is not None:
                valor = chamar(transformador, valor, object, linha, None, anterior, self._printing)
            linha["cells"][nome] = valor.show() if hasattr(valor, "show") else valor
            edicao = coluna.get_edit_action()
            if edicao is not None:
                edicoes[nome] = {"value": to_text(original), "action": self._acao(edicao, object)}
        if edicoes:
            linha["edits"] = edicoes
        if self._actions or self._action_groups:
            simples = [self._acao(acao, object) for acao in self._actions]
            linha["actions"] = simples + [self._acoes_do_grupo(g, object) for g in self._action_groups]
        if self._popovers and (balao := self._balao(object)):
            linha["popover"] = balao
        if self._search_attributes:
            conteudos = [self.get_column_content(object, nome) for nome in self._search_attributes]
            linha["search_text"] = " ".join(to_text(c) for c in conteudos if c is not None)
        for soma in (self._total, *(grupo.soma for grupo in self._groups)):
            soma.guardar(object, crus)
        self._rows.append(linha)
        self._items.append(object)
        return linha

    def _acoes_do_grupo(self, grupo: TDataGridActionGroup, objeto: Any) -> list[dict[str, Any] | None]:
        """Na ordem dos itens do menu. Ação sem permissão some."""
        acoes = [self._acao(x, objeto) if isinstance(x, TDataGridAction) else None for x in grupo.get_items()]
        return [None if acao is None or acao.get("disabled") else acao for acao in acoes]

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
        """Valor da coluna.

        Nome com `{}` é um modelo: `{cidade->nome}`. Com `=`, uma conta: `total=({qtd} * {valor})`, que
        também grava o resultado em `object.total`. Conta com valor vazio devolve None.
        """
        conta = _CONTA.fullmatch(name)
        if conta:
            try:
                resultado: Any = avaliar(AdiantiTemplateHandler.replace(conta[2], object, float))
            except (NucleoError, ValueError, ArithmeticError):
                resultado = None
            if conta[1]:
                setattr(object, conta[1], resultado)
            return resultado
        if "{" in name:
            return AdiantiTemplateHandler.replace(name, object)
        if "->" in name:
            return AdiantiTemplateHandler.replace(f"{{{name}}}", object)
        valor = ler_propriedade(object, name)
        return valor if valor is None or is_scalar(valor) else ""

    def get_items(self) -> list[Any]:
        return self._items

    def get_rows(self) -> list[dict[str, Any]]:
        """Linhas já montadas, no formato do contrato, com as de grupo e de subtotal."""
        return self._rows + self._subtotais()

    def get_row(self, position: int) -> dict[str, Any]:
        """Linha do item `position`, sem contar as de grupo."""
        return [linha for linha in self._rows if "kind" not in linha][position]

    def get_row_index(self, attribute: str, value: Any) -> int | None:
        for posicao, objeto in enumerate(self._items):
            if to_text(ler_propriedade(objeto, attribute)) == to_text(value):
                return posicao
        return None

    def get_output_data(self) -> list[list[str]]:
        """Títulos e linhas em texto, como aparecem na tela."""
        nomes = [coluna.get_name() for coluna in self._columns]
        linhas = [linha for linha in self._rows if "kind" not in linha]
        textos = [[texto_do_no(linha["cells"][nome]) for nome in nomes] for linha in linhas]
        return [[coluna.get_label() for coluna in self._columns], *textos]

    @staticmethod
    def append_row(table_id: str, row: dict[str, Any]) -> None:
        """Acrescenta em um datagrid que já está na tela. `row` vem de `add_item`."""
        emitir_comando("grid_row", grid=table_id, op="append", row=row)

    @staticmethod
    def remove_row_by_id(table_id: str, id: Any) -> None:
        emitir_comando("grid_row", grid=table_id, op="remove", id=to_text(id))

    @staticmethod
    def replace_row_by_id(table_id: str, id: Any, row: dict[str, Any]) -> None:
        emitir_comando("grid_row", grid=table_id, op="replace", id=to_text(id), row=row)

    # --- o resto --------------------------------------------------------------------------------------

    def get_width(self) -> int:
        """Soma das larguras em pixels, com 22 para cada ação."""
        larguras = [to_text(coluna.get_width()) for coluna in self._columns]
        return 22 * len(self._actions) + sum(int(largura) for largura in larguras if largura.isdigit())

    def set_page_navigation(self, page_navigation: Any) -> None:
        self._page_navigation = page_navigation

    def get_page_navigation(self) -> Any:
        return self._page_navigation

    def set_search_form(self, search_form: Any) -> None:
        self._search_form = search_form

    def get_search_form(self) -> Any:
        return self._search_form

    def set_edit_form(self, edit_form: Any) -> None:
        self._edit_form = edit_form

    def get_edit_form(self) -> Any:
        return self._edit_form

    def set_metadata(self, metadata: str, value: Any) -> None:
        self._metadata[metadata] = value

    def get_metadata(self, metadata: str) -> Any:
        return self._metadata.get(metadata)

    def set_footer(self, footer: dict[str, str]) -> None:
        """Texto do rodapé por nome de coluna. Vence o total calculado."""
        self._footer = footer

    def get_footer(self) -> dict[str, Any]:
        """Totais das colunas com `enable_total`, mais o que foi dado em `set_footer`."""
        com_funcao = bool(self._groups) and self._groups[0].totfunclabel
        return {**celulas_de_total(self._visiveis(), self._total, total_geral(), com_funcao), **self._footer}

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
            "searchable": coluna.is_searchable() or None,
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
        acoes = [acao.to_model() for acao in self._actions]
        for grupo in self._action_groups:
            itens = [x.to_model() if isinstance(x, TDataGridAction) else x for x in grupo.get_items()]
            menu = {"kind": "group", "label": grupo.get_label(), "icon": grupo.get_icon(), "items": itens}
            acoes.append({chave: valor for chave, valor in menu.items() if valor is not None})
        return {
            "id": self.get_property("id"),
            "columns": [self._coluna(coluna) for coluna in self._columns],
            "actions": acoes,
            "action_side": self._action_side,
            "rows": self.get_rows(),
            "footer": self.get_footer() or None,
            "search_input": self._search_input,
            "height": self._height if self._scrollable else None,
        }
