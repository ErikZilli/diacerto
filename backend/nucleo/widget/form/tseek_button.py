"""Código com um botão que abre a busca e devolve o registro escolhido.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.control.taction import TAction
from nucleo.widget.base.telement import desenhar
from nucleo.widget.form.acao_do_campo import acao_json
from nucleo.widget.form.tentry import TEntry, texto_do_icone
from nucleo.widget.form.tfield import TField


class TSeekButton(TEntry):
    def __init__(self, name: str, icon: Any = None) -> None:
        super().__init__(name)
        self._size = "100%"
        self._icon = texto_do_icone(icon)
        self._action: TAction | None = None
        self._auxiliar: Any = None
        self._use_out_event = True

    def set_action(self, action: TAction) -> None:
        """Página de busca. Se ela tiver `on_select` estático, digitar o código também procura."""
        self._action = action

    def get_action(self) -> TAction | None:
        return self._action

    def set_use_out_event(self, bool: bool) -> None:
        """False: não procura ao sair do campo."""
        self._use_out_event = bool

    def set_auxiliar(self, object: Any) -> None:
        """Campo ao lado, que mostra a descrição do registro."""
        self._auxiliar = object
        if self._action is not None and isinstance(object, TField):
            self._action.set_parameter("receive_field", object.get_name())

    def has_auxiliar(self) -> bool:
        return self._auxiliar is not None

    def set_form_name(self, name: str) -> None:
        super().set_form_name(name)
        if isinstance(self._auxiliar, TField):
            self._auxiliar.set_form_name(name)

    def _acao_ao_sair(self) -> TAction | None:
        if self._exit_action or not self._action or not self._use_out_event:
            return self._exit_action
        classe = self._action.get_action()[0]
        if not callable(getattr(self._action.get_page_class(), "on_select", None)):
            return None
        procurar = TAction([classe, "on_select"], self._action.get_parameters())
        return procurar if procurar.is_static() else None

    def _parametros_do_campo(self, acao: TAction) -> TAction:
        return acao.clone_with_parameters({"field_name": self._name, "form_name": self._form_name})

    def _props(self) -> dict[str, Any]:
        sair = self._acao_ao_sair() if self._editable else None
        auxiliar = desenhar([self._auxiliar])
        abrir = self._action if self._editable else None
        return {
            **super()._props(),
            "action": acao_json(self._parametros_do_campo(abrir)) if abrir else None,
            "exit_action": acao_json(self._parametros_do_campo(sair)) if sair else None,
            "icon": self._icon,
            "auxiliar": auxiliar[0] if auxiliar else None,
        }
