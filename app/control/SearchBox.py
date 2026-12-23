"""Busca de programas na barra do topo: só o que está no menu e a pessoa pode abrir.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.menu import MENUS
from app.lib.menu.AdiantiMenuBuilder import AdiantiMenuBuilder
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import transacao
from nucleo.control import TAction, TPage
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.excecoes import PermissaoNegadaError
from nucleo.registry import TSession
from nucleo.widget.form import TForm, TUniqueSearch

_MENU = MENUS / "menu.xml"
_FORM, _CAMPO = "search_box", "input"


class SearchBox(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        # na origem é um TMultiSearch de um item só, que é o TUniqueSearch
        busca = TUniqueSearch(_CAMPO)
        busca.set_label(_t("Search program"))
        busca.set_property("placeholder", _t("Search program"))
        busca.add_items(self.get_programs())
        busca.set_min_length(1)
        busca.set_size(220)
        busca.set_change_action(TAction(["SearchBox", "load_program"], {"static": "1"}))
        self.form = TForm(_FORM)
        self.form.add(busca, is_field=True)
        self.add(self.form)

    @staticmethod
    def get_programs() -> dict[str, str]:
        """`{classe: rótulo do menu}`, em ordem de rótulo.

        A origem mostra o nome do programa, que fica no banco em inglês. O do menu já vem no idioma da pessoa.
        """
        with transacao("permission"):
            programas = SystemUser(TSession.get_value("userid")).get_programs_list()
        no_menu = _acoes(AdiantiMenuBuilder.parse(_MENU))
        achados = {classe: str(no_menu[classe]["label"]) for classe in programas if classe in no_menu}
        return dict(sorted(achados.items(), key=lambda item: item[1]))

    @classmethod
    def load_program(cls, param: Any) -> None:
        classe = str(param.get(_CAMPO) or "")
        if not classe:
            return
        if classe not in cls.get_programs():
            raise PermissaoNegadaError(_t("Permission denied"))
        TUniqueSearch.clear_field(_FORM, _CAMPO)  # pronta para a próxima busca
        acao = _acoes(AdiantiMenuBuilder.parse(_MENU))[classe]["action"]
        AdiantiCoreApplication.load_page(classe, acao.get("method"), acao.get("params"))


def _acoes(itens: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """`{classe: item}` de cada item do menu que abre uma tela, em qualquer nível."""
    achadas: dict[str, dict[str, Any]] = {}
    for item in itens:
        if acao := item.get("action"):
            achadas.setdefault(acao["class"], item)
        achadas = {**_acoes(item.get("items") or []), **achadas}
    return achadas
