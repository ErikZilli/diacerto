"""Arquivos do sistema que mudaram desde a publicação. Só leitura, só para administrador.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.so_administrador import TelaDeAdministrador
from app.lib.util.ApplicationTranslator import _t
from app.service.system.AdiantiFileHashGeneratorService import AdiantiFileHashGeneratorService as Arquivos
from nucleo.control import TAction
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.versao import VERSAO_DA_ORIGEM
from nucleo.util.std_class import StdClass
from nucleo.widget.base import TElement
from nucleo.widget.container import TPanelGroup
from nucleo.widget.datagrid import TDataGrid, TDataGridColumn
from nucleo.widget.dialog import TAlert
from nucleo.widget.form import TCombo, TEntry, TLabel
from nucleo.wrapper import BootstrapDatagridWrapper, BootstrapFormBuilder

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
        self._form = BootstrapFormBuilder("form_files_diff")
        self.add(self._form)
        self.add(painel)
        pedido = param or {}
        situacao, arquivo = str(pedido.get("status") or ""), str(pedido.get("file") or "").strip()
        self._montar_busca(situacao, arquivo)
        mudancas = Arquivos.compare()
        if mudancas is None:
            comando = "python -m arquivos"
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
            achados = [
                StdClass(file=nome, status=status)
                for nome, status in mudancas.items()
                if situacao in ("", status) and arquivo.lower() in nome.lower()
            ]
            lista.add_items(achados)
            painel.add(lista if achados else TAlert("info", _t("No records found"), False))

    def _montar_busca(self, situacao: str, arquivo: str) -> None:
        self._form.set_form_title(f"{_t('Modified files')} · Adianti {VERSAO_DA_ORIGEM}")
        status, nome = TCombo("status"), TEntry("file")
        status.add_items({codigo: _t(texto) for codigo, (texto, _) in _SITUACOES.items()})
        for campo in (status, nome):
            campo.set_size("100%")
        self._form.add_fields([TLabel(_t("Status"))], [status], [TLabel(_t("File"))], [nome])
        self._form.set_data(StdClass(status=situacao, file=arquivo))
        buscar = self._form.add_action(
            _t("Search"), TAction([self, "on_search"], {"static": "1"}), "fas:search"
        )
        buscar.add_style_class("btn-primary")

    def on_search(self, param: Any = None) -> None:
        dados = self._form.get_data()
        pedido = {"status": dados.status or "", "file": dados.file or ""}
        AdiantiCoreApplication.load_page("SystemFilesDiff", "on_reload", pedido)

    def on_reload(self, param: Any = None) -> None:
        """A lista já saiu filtrada na montagem da tela."""


def _situacao(valor: Any) -> TElement:
    texto, cor = _SITUACOES[valor]
    return TElement.tag("span", _t(texto), {"class": f"label label-{cor}"})
