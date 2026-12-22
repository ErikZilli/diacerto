"""Cadastro de unidade.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.control.admin.cadastro import CadastroDoTemplate, codigo, texto
from app.lib.util.ApplicationTranslator import _t
from app.service.system.SystemHookService import SystemHookService
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.contexto import requisicao_atual
from nucleo.widget.form import TLabel


class SystemUnitForm(CadastroDoTemplate):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar("SystemUnit", "SystemUnitList", _t("Unit"))
        self.set_after_save_callback(self._depois_de_gravar)
        self.form.add_fields([TLabel("Id")], [codigo()])
        self.form.add_fields([TLabel(_t("Name"))], [texto("name", _t("Name"), True)])
        if str(AdiantiApplicationConfig.get().get("general", {}).get("multi_database")) == "1":
            self.form.add_fields([TLabel(_t("Database"))], [texto("connection_name", _t("Database"))])
        self.form.add_fields([TLabel(_t("Custom code"))], [texto("custom_code", _t("Custom code"))])
        self._botoes()

    @staticmethod
    def _depois_de_gravar(unidade: Any, dados: Any) -> None:
        if not requisicao_atual().params.get("id"):
            SystemHookService.on_after_unit_creation(unidade)
