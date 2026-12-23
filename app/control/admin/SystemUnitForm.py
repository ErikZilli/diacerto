"""Cadastro de unidade.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.cadastro import CadastroDoTemplate, codigo, texto
from app.lib.util.ApplicationTranslator import _t
from app.service.system.SystemDatabaseInformationService import SystemDatabaseInformationService
from app.service.system.SystemHookService import SystemHookService
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import NucleoError
from nucleo.widget.form import TCombo, TLabel


class SystemUnitForm(CadastroDoTemplate):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar("SystemUnit", "SystemUnitList", _t("Unit"))
        self.set_after_save_callback(self._depois_de_gravar)
        self.form.add_fields([TLabel("Id")], [codigo()])
        self.form.add_fields([TLabel(_t("Name"))], [texto("name", _t("Name"), True)])
        if str(AdiantiApplicationConfig.get().get("general", {}).get("multi_database")) == "1":
            self._banco = TCombo("connection_name")
            self._banco.set_size("100%")
            self._banco.add_items({nome: nome for nome in SystemDatabaseInformationService.get_databases()})
            self.form.add_fields([TLabel(_t("Database"))], [self._banco])
        self.form.add_fields([TLabel(_t("Custom code"))], [texto("custom_code", _t("Custom code"))])
        self._botoes()

    def on_save(self, param: Any = None) -> Any:
        """O banco tem de existir em app/config: um nome errado só apareceria quando alguém entrasse."""
        banco = str((param or {}).get("connection_name") or "")
        if (
            hasattr(self, "_banco")
            and banco
            and banco not in SystemDatabaseInformationService.get_databases()
        ):
            AdiantiCoreApplication.mostrar_erro(
                NucleoError(_t("Invalid parameter (^1) in ^2", banco, _t("Database")))
            )
            return None
        return super().on_save(param)

    @staticmethod
    def _depois_de_gravar(unidade: Any, dados: Any) -> None:
        if not requisicao_atual().params.get("id"):
            SystemHookService.on_after_unit_creation(unidade)
