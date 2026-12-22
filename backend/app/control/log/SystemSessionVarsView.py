"""O que o programa pode ler da sessão, com o valor da pessoa que está vendo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.util.ApplicationTranslator import _t
from nucleo.control import TPage
from nucleo.registry import TSession
from nucleo.util.std_class import StdClass
from nucleo.widget.container import TPanelGroup
from nucleo.widget.datagrid import TDataGrid, TDataGridColumn
from nucleo.wrapper import BootstrapDatagridWrapper

# Lista do que aparece, e não do que some: a sessão guarda também marcas de senha e o segredo do 2FA
VARIAVEIS = {
    "logged": "If the user is logged",
    "login": "User login",
    "userid": "User id",
    "username": "User name",
    "usermail": "User e-mail",
    "usercustomcode": "User custom code",
    "userunitid": "Unit id",
    "userunitname": "Unit name",
    "userunitcustomcode": "Unit custom code",
    "unit_database": "Unit database",
    "user_language": "User language",
    "usergroupids": "Ids of the user groups",
    "userunitids": "Ids of the user units",
    "userroleids": "Ids of the user roles",
    "userroles": "Custom codes of the user roles",
}


class SystemSessionVarsView(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Session vars"))
        lista = BootstrapDatagridWrapper(TDataGrid())
        lista.add_column(TDataGridColumn("description", _t("Description"), "left", "30%"))
        lista.add_column(TDataGridColumn("code", _t("Code"), "left", "40%"))
        lista.add_column(TDataGridColumn("value", _t("Current value"), "left", "30%"))
        for nome, descricao in VARIAVEIS.items():
            valor = repr(TSession.get_value(nome))
            codigo = f'TSession.get_value("{nome}")'
            lista.add_item(StdClass(description=_t(descricao), code=codigo, value=valor))
        self.add(TPanelGroup.pack(None, lista))
