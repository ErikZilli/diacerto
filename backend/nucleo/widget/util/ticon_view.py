"""Ícones com rótulo, menu de contexto e arrastar para dentro de outro.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from nucleo.control.taction import TAction
from nucleo.util.std_class import StdClass, ler_propriedade, to_text
from nucleo.widget.base.telement import TElement
from nucleo.widget.util.comum import (
    Condicao,
    acao_que_grava,
    balao,
    chave_do_objeto,
    compacto,
    conteudo,
    icone,
    item_de_menu,
    simples,
    visivel,
)

Seletor = Mapping[str, Any]


class TIconView(TElement):
    def __init__(self) -> None:
        super().__init__("ul")
        self._items: list[tuple[Any, StdClass]] = []
        self._options: list[tuple[str | None, TAction | None, Any, Condicao]] = []
        self._popovers: list[tuple[str, Any, str | None, Condicao]] = []
        self._double_click = False
        self._item_template: Any = None
        self._template_attribute: str | None = None
        self._icon_attribute: str | None = None
        self._label_attribute: str | None = None
        self._info_attributes: list[str] = []
        self._move_action: TAction | None = None
        self._source: Seletor = {}
        self._target: Seletor = {}

    def enable_double_click(self) -> None:
        """Dois cliques, no lugar de um, chamam a primeira ação do menu."""
        self._double_click = True

    def set_item_template(self, template: Any) -> None:
        self._item_template = template

    def set_template_attribute(self, attribute: str) -> None:
        """Campo do objeto que guarda o modelo dele. O modelo não pode ter texto digitado por pessoa."""
        self._template_attribute = attribute

    def enable_popover(
        self, title: str, content: Any, popside: str | None = None, popcondition: Condicao = None
    ) -> None:
        """Pode ser chamado mais de uma vez, com condições diferentes. Vale o último que servir."""
        self._popovers.append((title, content, popside, popcondition))

    def enable_move_action(
        self, move_action: TAction, source_selector: Seletor, target_selector: Seletor
    ) -> None:
        """Seletor: `{"type": "file"}`, `{"type": ["file", "link"]}` ou, na origem, `{"type": "!folder"}`.

        Olha os campos de `set_info_attributes` e as propriedades do item. A ação recebe `source_<campo>` e
        `target_<campo>` de cada campo de informação.
        """
        self._move_action, self._source, self._target = move_action, source_selector, target_selector

    def set_info_attributes(self, fields: Iterable[str]) -> None:
        """Campos que vão para o navegador: não ponha o que a pessoa não pode ver."""
        self._info_attributes = list(fields)

    def add_item(self, object: Any) -> StdClass:
        """Devolve as propriedades do item: servem para o `id` e para os seletores de mover."""
        propriedades = StdClass()
        self._items.append((object, propriedades))
        return propriedades

    def set_icon_attribute(self, icon_field: str) -> None:
        self._icon_attribute = icon_field

    def set_label_attribute(self, label_field: str) -> None:
        self._label_attribute = label_field

    def add_context_menu_option(
        self,
        label: str | None,
        action: TAction | None = None,
        icon: Any = None,
        display_condition: Condicao = None,
    ) -> None:
        """Sem ação, o rótulo vira título. Sem rótulo também, vira um traço."""
        self._options.append((label, action, icon, display_condition))

    def _menu(self, objeto: Any, info: dict[str, Any]) -> list[dict[str, Any]]:
        itens = []
        for rotulo, acao, imagem, condicao in self._options:
            if acao is None:
                itens.append({"kind": "header", "label": rotulo} if rotulo else {"kind": "separator"})
            elif visivel(condicao, objeto):
                pronta = acao.prepare(objeto).clone_with_parameters(info)
                itens.append(item_de_menu(rotulo or "", pronta, imagem))
        return itens

    def _item(self, objeto: Any, propriedades: StdClass) -> dict[str, Any]:
        info = {nome: simples(ler_propriedade(objeto, nome)) for nome in self._info_attributes}
        item: dict[str, Any] = {
            "id": simples(propriedades.id) or chave_do_objeto(objeto),
            "info": info,
            "menu": self._menu(objeto, info),
        }
        modelo = self._template_attribute and ler_propriedade(objeto, self._template_attribute)
        if modelo or self._item_template:
            item["children"] = conteudo(modelo or self._item_template, objeto)
        if self._icon_attribute:
            item["icon"] = icone(ler_propriedade(objeto, self._icon_attribute))
        if self._label_attribute:
            item["label"] = to_text(ler_propriedade(objeto, self._label_attribute))
        for titulo, corpo, lado, condicao in self._popovers:
            if visivel(condicao, objeto):
                item["popover"] = balao(titulo, corpo, objeto, lado, metodos=True)
        if self._move_action:
            campos = {**info, **dict(propriedades)}
            item["drag"] = _combina(self._source, campos)
            item["drop"] = bool(self._target) and _combina(self._target, campos)
        return compacto(item)

    def _props(self) -> dict[str, Any]:
        return {
            "items": [self._item(objeto, propriedades) for objeto, propriedades in self._items],
            "double_click": self._double_click or None,
            "move_action": acao_que_grava(self._move_action),
        }


def _combina(seletor: Seletor, campos: Mapping[str, Any]) -> bool:
    """Algum valor pedido, se houver, e nenhum dos recusados com `!`."""
    pedidos, serve = False, False
    for campo, valores in seletor.items():
        atual = to_text(campos.get(campo))
        for valor in map(to_text, valores if isinstance(valores, list | tuple) else [valores]):
            if valor.startswith("!"):
                if atual == valor[1:]:
                    return False
            else:
                pedidos, serve = True, serve or atual == valor
    return serve or not pedidos
