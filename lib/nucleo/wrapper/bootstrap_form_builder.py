"""Monta formulários em linhas e abas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import hmac
import secrets
from collections.abc import Iterable, Mapping
from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import NucleoError
from nucleo.registry import TSession
from nucleo.util.std_class import to_text
from nucleo.widget.base.telement import desenhar
from nucleo.widget.form.tbutton import TButton, botao_do_formulario
from nucleo.widget.form.tfield import TField
from nucleo.widget.form.tform import TForm
from nucleo.widget.form.thidden import THidden


class LinhaDoFormulario:
    """Devolvida por add_fields.

    `layout` é a lista de classes: `["col-sm-6", "col-sm-6"]`. Também aceita `id`, `class_name` e `hidden`.
    """

    def __init__(self, tipo: str, slots: list[list[Any]]) -> None:
        self.tipo, self.slots = tipo, slots
        self.layout: list[str] | None = None
        self.id: str | None = None
        self.class_name: str | None = None
        self.hidden = False

    def show(self, classes_por_coluna: Mapping[int, list[str]]) -> dict[str, Any]:
        componentes = [componente for slot in self.slots for componente in slot]
        so_escondidos = bool(componentes) and all(isinstance(c, THidden) for c in componentes)
        extras = {"id": self.id, "class": self.class_name, "hidden": self.hidden or so_escondidos}
        return {
            "kind": self.tipo,
            "layout": self.layout or classes_por_coluna.get(len(self.slots)),
            "slots": [desenhar(slot) for slot in self.slots],
            **{chave: valor for chave, valor in extras.items() if valor},
        }


class BootstrapFormBuilder(TForm):
    def __init__(self, name: str = "my_form") -> None:
        super().__init__(name)
        self._title: str | None = None
        self._pages: list[tuple[str | None, list[LinhaDoFormulario]]] = []
        self._current_page = 0
        self._field_sizes: Any = None
        self._actions: list[Any] = []
        self._header_actions: list[Any] = []
        self._tab_action: TAction | None = None
        self._expandable: dict[str, Any] | None = None
        self._column_classes: dict[int, list[str]] = {}
        self._csrf = False
        self._fora: BootstrapFormBuilder | None = None  # o formulário em que este está dentro
        self._dentro: list[BootstrapFormBuilder] = []

    def set_form_title(self, title: str) -> None:
        self._title = title

    def get_form_title(self) -> str | None:
        return self._title

    def set_field_sizes(self, size: Any) -> None:
        self._field_sizes = size

    def set_current_page(self, i: int) -> None:
        self._current_page = i

    def set_tab_action(self, action: TAction) -> None:
        """Roda na troca de aba, com `current_page` nos parâmetros."""
        self._tab_action = action

    def set_column_classes(self, key: int, classes: Iterable[str]) -> None:
        """Classes de coluna das linhas com `key` partes, quando a linha não tem `layout`."""
        self._column_classes[key] = list(classes)

    def add_expand_button(
        self, label: str | None = None, icon: str | None = None, start_hidden: bool = True
    ) -> None:
        """Botão no topo que mostra e esconde o corpo do formulário."""
        textos = {"label": label or AdiantiCoreTranslator.translate("Expand"), "icon": icon or "fa:search"}
        self._expandable = {**textos, "start_hidden": start_hidden}

    def append_page(self, title: str | None) -> None:
        self._pages.append((title, []))

    def add_fields(self, *slots: Iterable[Any]) -> LinhaDoFormulario:
        """Cada argumento é uma lista de componentes: `add_fields([TLabel("Nome")], [nome])`."""
        linha = self._linha("fields", slots)
        for slot in linha.slots:
            for campo in slot:
                if isinstance(campo, TField):
                    self.add_field(campo)
        return linha

    def add_content(self, *slots: Iterable[Any]) -> LinhaDoFormulario:
        """Como add_fields, mas só os campos de outro BootstrapFormBuilder entram no formulário."""
        return self._linha("content", slots)

    def _linha(self, tipo: str, slots: tuple[Any, ...]) -> LinhaDoFormulario:
        if not all(isinstance(slot, list | tuple) for slot in slots):
            mensagem = "Method ^1 must receive a parameter of type ^2"
            raise NucleoError(AdiantiCoreTranslator.translate(mensagem, f"add_{tipo}", "list"))
        if not self._pages:
            self.append_page(None)
        linha = LinhaDoFormulario(tipo, [list(slot) for slot in slots])
        self._pages[-1][1].append(linha)
        for componente in (c for slot in linha.slots for c in slot):
            if isinstance(componente, BootstrapFormBuilder):  # os campos são do formulário de fora
                componente._fora = self
                self._dentro.append(componente)
                for campo in componente.get_fields().values():
                    self.add_field(campo)
        return linha

    def add_action(
        self, label: Any, action: TAction, icon: str | None = "fa:save", name: str | None = None
    ) -> TButton:
        """Botão que manda os dados do formulário."""
        return self._botao(self._actions, label, action, icon, name)

    def add_action_link(self, label: Any, action: TAction, icon: str | None = "fa:save") -> TButton:
        """Botão que só navega."""
        return self._botao(self._actions, label, action, icon, post=False)

    def add_button(self, label: Any, action: str, icon: str | None = "fa:save") -> TButton:
        """`action` é o nome de uma função registrada no React."""
        return self._botao(self._actions, label, action, icon)

    def add_footer_widget(self, widget: Any) -> Any:
        self._actions.append(widget)
        return widget

    def add_header_action(self, label: Any, action: TAction, icon: str | None = "fa:save") -> TButton:
        """Botão no topo, que também manda os dados."""
        return self._botao(self._header_actions, label, action, icon)

    def add_header_action_link(self, label: Any, action: TAction, icon: str | None = "fa:save") -> TButton:
        return self._botao(self._header_actions, label, action, icon, post=False)

    def add_header_widget(self, widget: Any) -> Any:
        self._header_actions.append(widget)
        return widget

    def _botao(
        self,
        destino: list[Any],
        label: Any,
        action: TAction | str,
        icon: str | None,
        name: str | None = None,
        post: bool = True,
    ) -> TButton:
        metodo = action.get_action()[1] if isinstance(action, TAction) else action
        lado = "header_" if destino is self._header_actions else ""
        nome = name or f"btn_{lado}{metodo}_{len(destino)}"
        botao = botao_do_formulario(self._name, label, action, icon, nome, post)
        destino.append(botao)
        return botao

    def get_action_buttons(self) -> list[Any]:
        return self._actions

    def get_actions(self) -> list[Any]:
        return self._actions

    def del_actions(self) -> None:
        self._actions = []

    # --- CSRF ----------------------------------------------------------------------------------------

    def enable_csrf_protection(self) -> None:
        """Só aceita o envio de quem abriu este formulário. O engine já recusa pedido vindo de outro site.

        Quem confere é o `validate`: método que só lê o `get_data` chama `validate_csrf_token`. Em um
        formulário dentro de outro, vale para o de fora, que é o enviado.
        """
        self._csrf = True
        self._criar_token(self._name)

    @staticmethod
    def _criar_token(name: str) -> None:
        chave = BootstrapFormBuilder._chave_csrf(name)
        if not TSession.get_value(chave):
            TSession.set_value(chave, secrets.token_hex(32))

    def _enviado(self) -> BootstrapFormBuilder:
        """O formulário que vai no envio: o mais de fora."""
        return self._fora._enviado() if self._fora else self

    def _pede_csrf(self) -> bool:
        return self._csrf or any(formulario._pede_csrf() for formulario in self._dentro)

    @staticmethod
    def _chave_csrf(name: str) -> str:
        return f"csrf_token_{name}"

    @staticmethod
    def validate_csrf_token(name: str) -> None:
        enviado = to_text(requisicao_atual().params.get("csrf_token"))
        guardado = TSession.get_value(BootstrapFormBuilder._chave_csrf(name)) or ""
        if not guardado or not hmac.compare_digest(enviado.encode(), guardado.encode()):
            raise NucleoError(AdiantiCoreTranslator.translate("CSRF Error"))

    def validate(self) -> None:
        if self._pede_csrf():
            self.validate_csrf_token(self._enviado().get_name())
        super().validate()

    def _linha_csrf(self) -> dict[str, Any]:
        self._criar_token(self._name)
        escondido = THidden("csrf_token")
        escondido.set_value(TSession.get_value(self._chave_csrf(self._name)))
        return LinhaDoFormulario("fields", [[escondido]]).show({})

    def _props(self) -> dict[str, Any]:
        paginas = [
            {"title": titulo, "rows": [linha.show(self._column_classes) for linha in linhas]}
            for titulo, linhas in self._pages
        ]
        if self._fora is None and self._pede_csrf():
            paginas = paginas or [{"title": None, "rows": []}]
            paginas[0]["rows"] = [self._linha_csrf(), *(paginas[0]["rows"] or [])]
        return {
            "name": self._name,
            "title": self._title,
            "current_page": self._current_page or None,
            "field_sizes": self._field_sizes,
            "tab_action": self._tab_action.to_json() if self._tab_action else None,
            "expandable": self._expandable,
            "header_actions": desenhar(self._header_actions) or None,
            "pages": paginas,
            "actions": desenhar(self._actions),
        }
