"""Linha do tempo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.control.taction import TAction
from nucleo.util.std_class import StdClass, to_text
from nucleo.widget.form.tdate import TDate
from nucleo.widget.util.comum import (
    Condicao,
    acao_json,
    compacto,
    conteudo,
    icone,
    ler_data,
    simples,
    texto,
    visivel,
)
from nucleo.widget.util.item_com_modelo import ComModelo


class TTimeline(ComModelo):
    def __init__(self) -> None:
        super().__init__()
        self._both_sides = False
        self._final_icon: Any = None
        self._mask = "yyyy-mm-dd"
        self._items: list[StdClass] = []
        self._actions: list[tuple[TAction, Condicao]] = []

    def set_final_icon(self, icon: Any) -> None:
        self._final_icon = icon

    def set_time_display_mask(self, mask: str) -> None:
        self._mask = mask

    def set_use_both_sides(self) -> None:
        self._both_sides = True

    def add_item(
        self,
        id: Any,
        title: str,
        content: Any,
        date: Any,
        icon: Any,
        align: str | None = None,
        object: Any = None,
    ) -> None:
        """`title` e `content` são modelos com `{campo}` de `object`. A ordem é a de inclusão."""
        if object is None:
            object = StdClass()
        if isinstance(object, StdClass) and not object.id:
            vars(object)["id"] = id
        self._items.append(
            StdClass(id=id, title=title, content=content, date=date, icon=icon, align=align, object=object)
        )

    def add_action(self, action: TAction, label: str, icon: Any, display_condition: Condicao = None) -> None:
        """A classe do botão vem da propriedade `btn-class` da ação."""
        action.set_property("label", label)
        action.set_property("icon", icon)
        self._actions.append((action, display_condition))

    def _acoes(self, objeto: Any) -> list[dict[str, Any]]:
        return [
            compacto(
                {
                    "label": acao.get_property("label"),
                    "icon": icone(acao.get_property("icon")),
                    "class": acao.get_property("btn-class"),
                    "action": acao_json(acao, objeto),
                }
            )
            for acao, condicao in self._actions
            if visivel(condicao, objeto)
        ]

    def _item(self, item: StdClass) -> dict[str, Any]:
        objeto = item.object
        partes: dict[str, Any] = {
            "id": simples(item.id),
            "label": to_text(TDate.convert_to_mask(item.date, "yyyy-mm-dd", self._mask)),
            "icon": icone(item.icon),
        }
        filhos = self._pelo_modelo(objeto)
        if filhos is None:
            tem_hora = len(to_text(item.date)) > 10
            partes["title"] = texto(item.title, objeto)
            partes["time"] = ler_data(item.date, "add_item()").strftime("%H:%M") if tem_hora else None
            partes["actions"] = self._acoes(objeto)
            filhos = conteudo(item.content, objeto)
        partes["align"] = (item.align or "left") if self._both_sides else None
        return compacto({**partes, "children": filhos})

    def _props(self) -> dict[str, Any]:
        with self._transacao():
            itens = [self._item(item) for item in self._items]
        return {
            "items": itens,
            "both_sides": self._both_sides or None,
            "final_icon": icone(self._final_icon),
        }
