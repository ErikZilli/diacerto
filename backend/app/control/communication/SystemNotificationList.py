"""Todos os avisos da pessoa, os novos primeiro.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.control.communication.pecas import quanto_tempo
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import usuario_da_sessao
from nucleo.base import AdiantiStandardCollectionTrait
from nucleo.control import TAction, TPage
from nucleo.database import TCriteria, TFilter
from nucleo.widget.base import TElement
from nucleo.widget.datagrid import TPageNavigation
from nucleo.widget.util import TCardView


class SystemNotificationList(AdiantiStandardCollectionTrait, TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Notifications"))
        self.set_target_container("adianti_right_panel")
        self.set_database("communication")
        self.set_active_record("SystemNotification")
        self.set_default_order("id", "desc")
        meus = TCriteria()
        meus.add(TFilter("system_user_to_id", "=", usuario_da_sessao()))
        self.set_criteria(meus)

        cartoes = TCardView()
        cartoes.set_item_width("100%")
        cartoes.set_use_button()
        cartoes.set_title_attribute("subject")
        cartoes.set_item_template_callback(self._aviso)
        for rotulo, icone, tem_tela in (
            (_t("Open"), "fas:arrow-right", True),
            (_t("Mark as read"), "fas:check", False),
        ):
            acao = TAction(
                ["SystemNotificationFormView", "on_execute_action"],
                {"id": "{id}", "static": "1", "na_lista": "1"},
            )
            acao.set_post()
            cartoes.add_action(
                acao,
                rotulo,
                icone,
                _com_tela if tem_tela else _sem_tela,
            )
        self.set_collection_object(cartoes)
        self.page_navigation = TPageNavigation()
        self.page_navigation.set_action(TAction([self, "on_reload"]))
        self.add(cartoes)
        self.add(self.page_navigation)

    @staticmethod
    def _aviso(aviso: Any) -> TElement:
        caixa = TElement.tag("div", None, {"class": "lido" if aviso.checked == "Y" else "novo"})
        caixa.add(TElement.tag("p", aviso.message or ""))
        caixa.add(TElement.tag("small", quanto_tempo(aviso.dt_message)))
        return caixa


def _com_tela(aviso: Any) -> bool:
    return aviso.checked != "Y" and bool(aviso.action_url)


def _sem_tela(aviso: Any) -> bool:
    return aviso.checked != "Y" and not aviso.action_url
