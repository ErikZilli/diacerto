"""Elemento de tela e base de todo componente.

Na origem `show()` imprime HTML. Aqui devolve o nó do contrato JSON: `{type, props, children}`.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from typing import Any

from nucleo.core.json_contrato import para_json
from nucleo.util.std_class import is_scalar, to_text


class TElement:
    def __init__(self, tagname: str) -> None:
        self._tag = tagname
        self._properties: dict[str, Any] = {}
        self._children: list[Any] = []
        self._wrapped = False
        self._hidden = False
        self._before: Any = None
        self._after: Any = None
        self._balao_proprio: tuple[str, Any, str | None] | None = None

    @classmethod
    def tag(cls, tagname: str, value: Any = None, attributes: Mapping[str, Any] | None = None) -> TElement:
        """Atalho: `TElement.tag("span", "Ativa", {"class": "label label-success"})`."""
        elemento = TElement(tagname)
        elemento.set_properties(attributes or {})
        if value is not None:
            elemento.add(*value if isinstance(value, list | tuple) else (value,))
        return elemento

    def set_name(self, tagname: str) -> None:
        self._tag = tagname

    def get_name(self) -> str:
        return self._tag

    def hide(self) -> None:
        self._hidden = True

    def before(self, element: Any) -> None:
        """Desenhado logo antes deste, no mesmo recipiente."""
        self._before = element

    def after(self, element: Any) -> None:
        self._after = element

    def get_before_element(self) -> Any:
        return self._before

    def get_after_element(self) -> Any:
        return self._after

    def set_is_wrapped(self, bool: bool) -> None:
        """Página dentro de outra não executa o método da requisição."""
        self._wrapped = bool

    def get_is_wrapped(self) -> bool:
        return self._wrapped

    def set_property(self, name: str, value: Any) -> None:
        self._properties[name] = value

    def set_properties(self, properties: Mapping[str, Any]) -> None:
        self._properties.update(properties)

    def get_property(self, name: str) -> Any:
        return self._properties.get(name)

    def get_properties(self) -> dict[str, Any]:
        return self._properties

    def set_popover(self, title: str, content: Any, side: str | None = None) -> None:
        """Balão ao passar o mouse, tocar ou chegar com o teclado. Na origem, `popover`, `poptitle`..."""
        self._balao_proprio = (title, content, side)

    def add(self, *children: Any) -> None:
        self._children.extend(children)

    def add_many(self, children: Iterable[Any]) -> None:
        self.add(*children)

    def insert(self, position: int, child: Any) -> None:
        self._children.insert(position, child)

    def delete_child(self, child: Any) -> None:
        self._children = [filho for filho in self._children if filho is not child]

    def get_children(self) -> list[Any]:
        return self._children

    def get(self, position: int) -> Any:
        return self._children[position]

    def find(self, element: str, properties: Mapping[str, Any] | None = None) -> list[TElement]:
        """Elementos com esta tag e estas propriedades, em qualquer nível abaixo deste."""
        achados: list[TElement] = []
        for filho in self._children:
            if isinstance(filho, TElement):
                pedidas = (properties or {}).items()
                if filho._tag == element and all(filho.get_property(k) == v for k, v in pedidas):
                    achados.append(filho)
                achados.extend(filho.find(element, properties))
        return achados

    def clear_children(self) -> None:
        self._children = []

    # --- JSON ----------------------------------------------------------------------------------------

    def _tipo(self) -> str:
        """Nome do componente no React. Classe criada no projeto sai com o nome da classe do Núcleo."""
        return next(c.__name__ for c in type(self).__mro__ if c.__module__.startswith("nucleo."))

    def _props(self) -> dict[str, Any]:
        if type(self) is TElement:
            atributos = {k: to_text(v) for k, v in self._properties.items() if is_scalar(v)}
            return {"tag": self._tag, "attributes": atributos, "popover": self._desenhar_balao()}
        return {}

    def _desenhar_balao(self) -> dict[str, Any] | None:
        if self._balao_proprio is None:
            return None
        titulo, corpo, lado = self._balao_proprio
        balao = {"title": titulo, "content": desenhar(corpo if isinstance(corpo, list) else [corpo])}
        return {**balao, "side": lado} if lado else balao

    def show(self, param: Any = None) -> dict[str, Any] | None:
        if self._hidden:
            return None
        no: dict[str, Any] = {"type": self._tipo()}
        if self._properties.get("id"):
            no["id"] = to_text(self._properties["id"])
        props = {chave: valor for chave, valor in self._props().items() if valor is not None}
        if props:
            no["props"] = props
        filhos = desenhar(self._children)
        if filhos:
            no["children"] = filhos
        return no

    def get_contents(self) -> str:
        """O nó em texto JSON. Na origem é o HTML."""
        return json.dumps(para_json(self.show()), ensure_ascii=False)


def desenhar(filhos: Iterable[Any]) -> list[Any]:
    """Nós de uma lista de componentes e textos. Texto é sempre texto, nunca HTML."""
    nos: list[Any] = []
    for filho in filhos:
        if isinstance(filho, TElement) and (filho._before is not None or filho._after is not None):
            nos += [*desenhar([filho._before]), filho.show(), *desenhar([filho._after])]
        elif filho is not None:
            nos.append(filho.show() if hasattr(filho, "show") else to_text(filho))
    return [no for no in nos if no is not None]


def texto_do_no(no: Any) -> str:
    """Só o texto de um nó já desenhado, para exportar e imprimir."""
    if isinstance(no, dict):
        partes = [texto_do_no(filho) for filho in no.get("children") or ()]
        return "".join(partes) or to_text((no.get("props") or {}).get("value"))
    return to_text(no)
