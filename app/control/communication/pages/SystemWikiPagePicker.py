"""Escolhe uma página para pôr o link dela no texto que está sendo escrito.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from html import escape
from typing import Any
from urllib.parse import urlencode

from app.lib.control.communication.pecas import empilhar
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import onde
from app.model.communication.pages.SystemWikiPage import SystemWikiPage
from nucleo.control import TAction, TWindow
from nucleo.database import TTransaction
from nucleo.validator import TRequiredValidator
from nucleo.widget.form import TCombo, TEntry, THtmlEditor
from nucleo.wrapper import BootstrapFormBuilder


class SystemWikiPagePicker(TWindow):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_size(600, None)
        self.set_min_width(0.9, 600)
        self.set_title(_t("Add wiki link"))
        with TTransaction.open("communication"):
            paginas = {p.id: p.title for p in onde(SystemWikiPage, active="Y").order_by("title").load()}
        pagina = TCombo("page")
        pagina.add_items(paginas)
        pagina.enable_search()
        rotulo = TEntry("label")
        self.form = BootstrapFormBuilder("wiki_picker")
        for titulo, campo in ((_t("Page"), pagina), (_t("Label"), rotulo)):
            campo.set_size("100%")
            campo.add_validation(titulo, TRequiredValidator())
            empilhar(self.form, titulo, campo)
        aplicar = self.form.add_action(_t("Apply"), TAction([self, "on_apply"], {"static": "1"}), "fas:check")
        aplicar.add_style_class("btn-primary")
        self.add(self.form)

    def on_show(self, param: Any = None) -> None:
        """Janela em branco."""

    def on_apply(self, param: Any = None) -> None:
        self.form.validate()
        dados = self.form.get_data()
        endereco = "/?" + urlencode({"class": "SystemWikiView", "method": "on_load", "key": dados.page})
        link = f'<a href="{escape(endereco)}">{escape(str(dados.label))}</a>'
        THtmlEditor.insert_html("form_SystemWikiPage", "content", link)
        self.close_window()
