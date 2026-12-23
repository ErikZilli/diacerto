"""Lista em cartões.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

from nucleo.control.taction import TAction
from nucleo.util.endereco import cor_segura
from nucleo.util.std_class import StdClass, ler_propriedade, to_text
from nucleo.widget.util.comum import (
    Condicao,
    acao_json,
    chave_do_objeto,
    compacto,
    conteudo,
    icone,
    texto,
    visivel,
)
from nucleo.widget.util.item_com_modelo import ComFormularios, ComModelo


class TCardView(ComModelo, ComFormularios):
    def __init__(self) -> None:
        super().__init__()
        self._items: list[Any] = []
        self._actions: list[StdClass] = []
        self._groups: list[dict[str, Any]] = []
        self._grouped: list[StdClass] = []
        self._title_template: Any = None
        self._title_field: str | None = None
        self._content_field: str | None = None
        self._color_field: str | None = None
        self._search_attributes: list[str] = []
        self._search: str | None = None
        self._use_button = False
        self._default_click: dict[str, bool] | None = None
        self._layout: dict[str, Any] = {}
        self._page_navigation: Any = None
        self._printing = False
        self._page: dict[str, Any] = {}

    # --- aparência ---

    def enable_default_click(self, head: bool = True, body: bool = True) -> None:
        """Clicar no cartão chama a primeira ação."""
        self._default_click = {"head": head, "body": body}

    def set_item_height(self, height: Any) -> None:
        self._layout["item_height"] = height

    def set_item_width(self, width: Any) -> None:
        self._layout["item_width"] = width

    def set_content_height(self, height: Any) -> None:
        self._layout["content_height"] = height

    def set_item_class(self, class_name: str) -> None:
        self._layout["item_class"] = class_name

    def set_use_button(self) -> None:
        self._use_button = True

    # --- conteúdo ---

    def set_title_attribute(self, field: str) -> None:
        """Nome do campo, ou modelo: `{nome} ({cidade->nome})`."""
        self._title_field = field

    def set_content_attribute(self, field: str) -> None:
        self._content_field = field

    def set_color_attribute(self, field: str) -> None:
        self._color_field = field

    def set_title_template(self, template: Any) -> None:
        self._title_template = template

    def add_item(self, object: Any) -> None:
        self._items.append(object)

    def clear(self) -> None:
        self._items = []

    # --- ações ---

    def add_action(
        self,
        action: TAction,
        label: str,
        icon: Any = None,
        display_condition: Condicao = None,
        title: str | None = None,
    ) -> StdClass:
        """Rótulo e ícone podem levar `{campo}`: aí cada cartão mostra os seus."""
        acao = StdClass(action=action, label=label, icon=icon, condition=display_condition, title=title)
        self._actions.append(acao)
        return acao

    def add_action_group(self, title: str, actions: Iterable[Sequence[Any]], icon: Any = None) -> None:
        """Cada ação é `[título, ação, ícone, condição]`."""
        inicio = len(self._grouped)
        for rotulo, acao, *resto in actions:
            imagem, condicao = (*resto, None, None)[:2]
            self._grouped.append(StdClass(action=acao, label=rotulo, icon=imagem, condition=condicao))
        self._groups.append({"title": title, "icon": icone(icon), "de": inicio, "ate": len(self._grouped)})

    # --- busca, paginação e impressão ---

    def add_search_attribute(self, attribute: str) -> None:
        self._search_attributes.append(attribute)

    def enable_search(self, input: Any, attribute: str) -> None:
        """Filtra os cartões na tela enquanto a pessoa digita no campo."""
        self._search = input.get_name()
        self.add_search_attribute(attribute)

    def set_page_navigation(self, page_navigation: Any) -> None:
        """A página é quem põe a paginação na tela, como no TDataGrid."""
        self._page_navigation = page_navigation

    def get_page_navigation(self) -> Any:
        return self._page_navigation

    def prepare_for_printing(self) -> None:
        self._printing = True

    def is_printing(self) -> bool:
        return self._printing

    def set_page_size(self, page_size: Any) -> None:
        self._page["size"] = page_size

    def get_page_size(self) -> Any:
        return self._page.get("size")

    def set_page_orientation(self, page_orientation: str) -> None:
        self._page["orientation"] = page_orientation

    def get_page_orientation(self) -> Any:
        return self._page.get("orientation")

    # --- JSON ---

    def _item(self, objeto: Any, acoes: list[StdClass]) -> dict[str, Any]:
        item: dict[str, Any] = {"id": chave_do_objeto(objeto)}
        if self._template_path:
            item["children"] = self._pelo_modelo(objeto)
        else:
            item["title"] = conteudo(self._title_template or _marca(self._title_field), objeto)
            filhos = self._pelo_modelo(objeto)
            item["children"] = conteudo(_marca(self._content_field), objeto) if filhos is None else filhos
            item["color"] = (
                cor_segura(ler_propriedade(objeto, self._color_field)) if self._color_field else None
            )
        buscados = (to_text(ler_propriedade(objeto, nome)) for nome in self._search_attributes)
        item["search_text"] = " ".join(filter(None, buscados))
        if any(self._varia(a) for a in acoes):
            item["action_labels"] = [
                {"label": texto(a.label, objeto), "icon": icone(texto(a.icon, objeto))}
                if self._varia(a)
                else None
                for a in acoes
            ]
        return {**compacto(item), **({"actions": [self._acao(a, objeto) for a in acoes]} if acoes else {})}

    @staticmethod
    def _varia(acao: StdClass) -> bool:
        return any(isinstance(valor, str) and "{" in valor for valor in (acao.label, acao.icon))

    @staticmethod
    def _acao(acao: StdClass, objeto: Any) -> dict[str, Any] | None:
        if not visivel(acao.condition, objeto):
            return None
        campos = acao.action.get_field_parameters()
        chave = {"key": ler_propriedade(objeto, campos[0])} if campos and "->" not in campos[0] else {}
        return acao_json(acao.action, objeto, chave)

    def _props(self) -> dict[str, Any]:
        acoes = [] if self._printing else [*self._actions, *self._grouped]
        with self._transacao():
            itens = [self._item(objeto, acoes) for objeto in self._items]
        soltas = len(self._actions)
        grupos = [
            compacto(
                {
                    "title": grupo["title"],
                    "icon": grupo["icon"],
                    "actions": list(range(soltas + grupo["de"], soltas + grupo["ate"])),
                }
            )
            for grupo in self._groups
        ]
        return {
            "items": itens,
            **compacto(
                {
                    "actions": [
                        compacto({"label": a.label, "icon": icone(a.icon), "title": a.title}) for a in acoes
                    ],
                    "action_groups": grupos if acoes else None,
                    "use_button": self._use_button,
                    "default_click": self._default_click,
                    "search": self._search,
                    **self._layout,
                }
            ),
        }


def _marca(campo: str | None) -> str | None:
    return f"{{{campo}}}" if campo and "{" not in campo else campo
