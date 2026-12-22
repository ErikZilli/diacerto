"""Erros do servidor. O nome é o da origem, para o menu e as permissões continuarem iguais.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.util import registro_de_erros
from app.lib.util.ApplicationTranslator import _t
from nucleo.control import TPage
from nucleo.util.std_class import StdClass
from nucleo.widget.base import TElement
from nucleo.widget.container import TPanelGroup
from nucleo.widget.datagrid import TDataGrid, TDataGridColumn
from nucleo.widget.dialog import TAlert
from nucleo.wrapper import BootstrapDatagridWrapper


class SystemPHPErrorLogView(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Error Log"))
        lista = BootstrapDatagridWrapper(TDataGrid())
        lista.add_column(TDataGridColumn("date", _t("Date"), "left", "12%"))
        lista.add_column(TDataGridColumn("time", _t("Time"), "left", "10%"))
        lista.add_column(TDataGridColumn("type", _t("Type"), "left", "10%")).set_transformer(_tipo)
        lista.add_column(TDataGridColumn("message", _t("Message"), "left", "68%")).set_transformer(_mensagem)
        lista.add_items([StdClass(**erro) for erro in registro_de_erros.ultimos()])
        painel = TPanelGroup()
        if not lista.get_items():
            painel.add(TAlert("info", _t("No errors were recorded"), False))
        else:
            painel.add(lista)
        self.add(painel)


def _tipo(valor: Any) -> TElement:
    cor = "warning" if valor == "WARNING" else "danger"
    return TElement.tag("span", valor, {"class": f"label label-{cor}"})


def _mensagem(valor: Any) -> TElement:
    texto = TElement("div")
    for linha in str(valor).splitlines():
        texto.add(linha, TElement("br"))
    return texto
