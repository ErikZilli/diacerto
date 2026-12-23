"""Marcadores de uma mensagem recebida.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.messages.pastas import minha_mensagem
from app.lib.control.communication.pecas import empilhar
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import onde
from app.model.communication.messages.SystemMessageTag import SystemMessageTag
from nucleo.control import TAction, TWindow
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.database import TTransaction
from nucleo.util.std_class import StdClass
from nucleo.widget.form import THidden, TMultiEntry
from nucleo.wrapper import BootstrapFormBuilder

_MAXIMO = 50


class SystemMessageTagForm(TWindow):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_size(600, None)
        self.set_min_width(0.9, 600)
        self.set_title(_t("Tags"))
        marcadores = TMultiEntry("tags")
        marcadores.set_size("100%")
        self.form = BootstrapFormBuilder("form_SystemMessageTag")
        self.form.add_fields([THidden("id")])
        empilhar(self.form, _t("Tags"), marcadores)
        salvar = self.form.add_action(_t("Save"), TAction([self, "on_save"], {"static": "1"}), "fas:check")
        salvar.add_style_class("btn-primary")
        self.add(self.form)

    def on_edit(self, param: Any) -> None:
        with TTransaction.open("communication"):
            mensagem = minha_mensagem(param, so_recebida=True)
            tags = [linha.tag for linha in onde(SystemMessageTag, system_message_id=mensagem.id).load()]
        self.form.set_data(StdClass(id=mensagem.id, tags=tags))

    def on_save(self, param: Any = None) -> None:
        dados = self.form.get_data()
        tags = dict.fromkeys(str(tag).strip()[:_MAXIMO] for tag in dados.tags or ())
        with TTransaction.open("communication"):
            mensagem = minha_mensagem({"id": dados.id}, so_recebida=True)
            onde(SystemMessageTag, system_message_id=mensagem.id).delete()
            for tag in filter(None, tags):
                SystemMessageTag.create({"system_message_id": mensagem.id, "tag": tag})
        self.close_window()
        AdiantiCoreApplication.load_page("SystemMessageFormView", "on_view", {"id": mensagem.id})
