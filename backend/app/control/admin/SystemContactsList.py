"""Contatos: quem divide uma unidade com a pessoa, com e-mail, telefone e o atalho para mandar mensagem.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.communication.alcance import quem_alcanco
from app.service.system.SystemPhotoService import SystemPhotoService
from nucleo.base import AdiantiStandardCollectionTrait
from nucleo.control import TAction, TPage
from nucleo.database import TConnection
from nucleo.widget.base import TElement
from nucleo.widget.datagrid import TPageNavigation
from nucleo.widget.form import TEntry
from nucleo.widget.util import TCardView, THyperLink
from nucleo.wrapper import BootstrapFormBuilder


class SystemContactsList(AdiantiStandardCollectionTrait, TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Contacts"))
        self.set_target_container("adianti_right_panel")
        self.set_database("permission")
        self.set_active_record("SystemUser")
        self.set_default_order("name")
        self.set_criteria(quem_alcanco())

        self.form = BootstrapFormBuilder("form_search_SystemContactsList")
        postgres = (TConnection.get_database_info("permission") or {}).get("type") == "pgsql"
        campos = []
        for nome, rotulo in (("name", _t("Name")), ("email", _t("Email"))):
            campo = TEntry(nome)
            campo.set_size("100%")
            campo.set_property("placeholder", rotulo)
            self.add_filter_field(nome, "ilike" if postgres else "like")
            campos.append([campo])
        self.form.add_fields(*campos)
        self.form.add_action(_t("Search"), TAction([self, "on_search"]), "fas:search")
        self.form.set_data(self.dados_da_busca())

        cartoes = TCardView()
        cartoes.set_item_width("100%")
        cartoes.set_use_button()
        cartoes.set_title_attribute("name")
        cartoes.set_item_template_callback(self._contato)
        cartoes.add_action(
            TAction(["SystemMessageForm", "on_load"], {"system_user_to_id": "{id}"}),
            _t("Send message"),
            "far:envelope",
        )
        self.set_collection_object(cartoes)
        self.page_navigation = TPageNavigation()
        self.page_navigation.set_action(TAction([self, "on_reload"]))
        self.add(self.form)
        self.add(cartoes)
        self.add(self.page_navigation)

    @staticmethod
    def _contato(pessoa: SystemUser) -> TElement:
        com_foto = TElement.tag("div", None, {"class": "com-foto"})
        caixa = TElement.tag("div", None, {"class": "contato"})
        com_foto.add(SystemPhotoService.get_image(pessoa.id, "media"), caixa)
        if pessoa.function_name:
            caixa.add(TElement.tag("span", pessoa.function_name, {"class": "label label-info"}))
        if pessoa.about:
            caixa.add(TElement.tag("p", pessoa.about))
        numero = pessoa.get_phone_trim()
        if pessoa.email:
            caixa.add(THyperLink(pessoa.email, f"mailto:{pessoa.email}", icon="fas:envelope"))
        if numero:
            caixa.add(THyperLink(pessoa.phone, f"tel:{numero}", icon="fas:phone"))
            caixa.add(THyperLink("WhatsApp", f"https://wa.me/{numero}", icon="fab:whatsapp"))
        return com_foto
