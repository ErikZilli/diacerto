"""Quadro de etapas com cartões que mudam de lugar.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.util.endereco import cor_segura
from nucleo.util.std_class import StdClass, to_text
from nucleo.widget.util.comum import (
    Condicao,
    acao_json,
    acao_que_grava,
    chave_do_objeto,
    compacto,
    conteudo,
    exigir_estatica,
    icone,
    simples,
    texto,
    visivel,
)
from nucleo.widget.util.item_com_modelo import ComFormularios, ComModelo


class TKanban(ComModelo, ComFormularios):
    def __init__(self) -> None:
        super().__init__()
        self._stages: list[StdClass] = []
        self._items: dict[str, list[StdClass]] = {}
        self._item_actions: list[StdClass] = []
        self._stage_actions: list[StdClass] = []
        self._stage_shortcuts: list[StdClass] = []
        self._item_drop: TAction | None = None
        self._stage_drop: TAction | None = None
        self._top_scrollbar = False
        self._drag_scroll = False
        self._stage_height: Any = None

    def set_stage_height(self, height: Any) -> None:
        self._stage_height = height

    def enable_top_scrollbar(self) -> None:
        self._top_scrollbar = True

    def enable_drag_scroll(self) -> None:
        """Rolar o quadro puxando o fundo. Não combina com mover etapas."""
        if self._stage_drop:
            raise _conflito()
        self._drag_scroll = True

    def add_stage(self, id: Any, title: str, object: Any = None, color: str | None = None) -> None:
        self._stages.append(StdClass(id=id, title=title, object=object or StdClass(), color=color))

    def add_item(
        self, id: Any, stage_id: Any, title: str, content: Any, color: str | None = None, object: Any = None
    ) -> None:
        """`title` e `content` são modelos com `{campo}` de `object`."""
        if object is None:
            object = StdClass(title=title, content=content, color=color)
        if isinstance(object, StdClass) and not object.id:
            vars(object)["id"] = id
        item = StdClass(id=id, title=title, content=content, color=color, object=object)
        self._items.setdefault(to_text(stage_id), []).append(item)

    def add_object(self, object: Any) -> None:
        """Usa os campos dos dados `stage_field` e `color_field`."""
        etapa, cor = (texto(f"{{{self.get_metadata(n)}}}", object) for n in ("stage_field", "color_field"))
        self.add_item(chave_do_objeto(object), etapa, "", "", cor, object)

    def clear(self) -> None:
        self._items = {}

    def set_item_drop_action(self, action: TAction) -> None:
        """Recebe `id`, `key`, `stage_id` e `order` (ids da etapa nova, na ordem)."""
        self._item_drop = exigir_estatica(action, "set_item_drop_action()")

    def set_stage_drop_action(self, action: TAction) -> None:
        """Recebe `id`, `key`, `stage_id` e `order` (ids das etapas, na ordem)."""
        if self._drag_scroll:
            raise _conflito()
        self._stage_drop = exigir_estatica(action, "set_stage_drop_action()")

    def add_item_action(
        self,
        label: str,
        action: TAction,
        icon: Any = None,
        display_condition: Condicao = None,
        use_button: bool = False,
    ) -> StdClass:
        """Devolve a ação, para mudar `button_class`."""
        acao = StdClass(
            label=label, action=action, icon=icon, condition=display_condition, use_button=use_button
        )
        self._item_actions.append(acao)
        return acao

    def add_stage_action(
        self, label: str, action: TAction, icon: Any = None, display_condition: Condicao = None
    ) -> None:
        """Menu da etapa. A condição recebe a etapa (`id`, `title`, `color`, `object`)."""
        self._stage_actions.append(
            StdClass(label=label, action=action, icon=icon, condition=display_condition)
        )

    def add_stage_shortcut(self, label: str, action: TAction, icon: Any = None) -> None:
        """Botão no pé da etapa."""
        self._stage_shortcuts.append(StdClass(label=label, action=action, icon=icon))

    # --- JSON ---

    def _item(self, item: StdClass) -> dict[str, Any]:
        partes: dict[str, Any] = {"id": simples(item.id)}
        filhos = self._pelo_modelo(item.object)
        if not self._template_path:
            partes |= {"title": texto(item.title, item.object), "color": cor_segura(item.color)}
        partes["children"] = conteudo(item.content, item.object) if filhos is None else filhos
        if self._item_actions and not self._template_path:
            chave = {"id": item.id, "key": item.id}
            partes["actions"] = [
                acao_json(a.action, item.object, chave) if visivel(a.condition, item.object) else None
                for a in self._item_actions
            ]
        return compacto(partes)

    @staticmethod
    def _da_etapa(acoes: list[StdClass], etapa: StdClass) -> list[dict[str, Any]]:
        chave = {"id": etapa.id, "key": etapa.id}
        return [
            compacto({"label": a.label, "icon": icone(a.icon), "action": acao_json(a.action, etapa, chave)})
            for a in acoes
            if visivel(a.condition, etapa)
        ]

    def _etapa(self, etapa: StdClass) -> dict[str, Any]:
        partes = {
            "id": simples(etapa.id),
            "title": texto(etapa.title, etapa.object),
            "color": cor_segura(etapa.color),
            "actions": self._da_etapa(self._stage_actions, etapa),
            "shortcuts": self._da_etapa(self._stage_shortcuts, etapa),
        }
        return {**compacto(partes), "items": [self._item(i) for i in self._items.get(to_text(etapa.id), [])]}

    def _props(self) -> dict[str, Any]:
        with self._transacao():
            etapas = [self._etapa(etapa) for etapa in self._stages]
        acoes = [
            compacto(
                {"label": a.label, "icon": icone(a.icon), "use_button": a.use_button, "class": a.button_class}
            )
            for a in self._item_actions
        ]
        return {
            "stages": etapas,
            **compacto(
                {
                    "item_actions": acoes,
                    "item_drop_action": acao_que_grava(self._item_drop),
                    "stage_drop_action": acao_que_grava(self._stage_drop),
                    "stage_height": self._stage_height,
                    "top_scrollbar": self._top_scrollbar,
                    "drag_scroll": self._drag_scroll,
                }
            ),
        }


def _conflito() -> NucleoError:
    mensagem = "The method ^1 cannot be used together with the method ^2"
    return NucleoError(
        AdiantiCoreTranslator.translate(mensagem, "enable_drag_scroll()", "set_stage_drop_action()")
    )
