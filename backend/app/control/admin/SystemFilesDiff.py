"""Arquivos do sistema que mudaram desde a publicação. Só leitura, só para administrador.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.control.admin.so_administrador import TelaDeAdministrador
from app.lib.util.ApplicationTranslator import _t
from app.service.system.AdiantiFileHashGeneratorService import AdiantiFileHashGeneratorService as Arquivos
from nucleo.util.std_class import StdClass
from nucleo.widget.base import TElement
from nucleo.widget.container import TPanelGroup
from nucleo.widget.datagrid import TDataGrid, TDataGridColumn
from nucleo.widget.dialog import TAlert
from nucleo.wrapper import BootstrapDatagridWrapper

_SITUACOES = {
    Arquivos.REMOVED: ("Removed", "danger"),
    Arquivos.MODIFIED: ("Modified", "warning"),
    Arquivos.NEW: ("New file", "info"),
}


class SystemFilesDiff(TelaDeAdministrador):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Modified files"))
        painel = TPanelGroup()
        self.add(painel)
        mudancas = Arquivos.compare()
        if mudancas is None:
            comando = "python -m app.arquivos"
            painel.add(
                TAlert(
                    "info", _t("There is no record of the files yet. On the server, run: ^1", comando), False
                )
            )
        elif not mudancas:
            painel.add(TAlert("success", _t("No file changed since the last record"), False))
        else:
            painel.add(TAlert("warning", _t("These files changed since the last record"), False))
            lista = BootstrapDatagridWrapper(TDataGrid())
            lista.add_column(TDataGridColumn("status", _t("Status"), "center", 130)).set_transformer(
                _situacao
            )
            lista.add_column(TDataGridColumn("file", _t("File")))
            lista.add_items([StdClass(file=nome, status=status) for nome, status in mudancas.items()])
            painel.add(lista)


def _situacao(valor: Any) -> TElement:
    texto, cor = _SITUACOES[valor]
    return TElement.tag("span", _t(texto), {"class": f"label label-{cor}"})
