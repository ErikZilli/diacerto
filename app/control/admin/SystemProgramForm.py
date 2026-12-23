"""Cadastro de programa: quem pode abrir a tela e quais métodos pedem um papel.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from typing import Any

from app.lib.control.admin.cadastro import CadastroDoTemplate, codigo, marcados, texto
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemGroupProgram import SystemGroupProgram
from app.model.admin.SystemProgramMethodRole import SystemProgramMethodRole
from app.model.admin.SystemRole import SystemRole
from app.model.administradores import exigir_administrador, ha_administrador
from app.model.ligacoes import sincronizar
from app.service.system.SystemProgramService import SystemProgramService
from nucleo.control import TAction
from nucleo.core.excecoes import NucleoError
from nucleo.database import TTransaction
from nucleo.util.std_class import StdClass
from nucleo.validator import TRequiredValidator
from nucleo.widget.dialog import TAlert
from nucleo.widget.form import TCombo, TFieldList, TForm, TLabel, TUniqueSearch
from nucleo.widget.wrapper import TDBCheckList, TDBCombo


class SystemProgramForm(CadastroDoTemplate):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        param = param or {}
        self._preparar("SystemProgram", "SystemProgramList", _t("Program"))
        self.set_after_save_callback(self._ligar)

        classe = TUniqueSearch("controller")
        classe.add_items(SystemProgramService.get_programs(not (param.get("key") or param.get("id"))))
        classe.set_min_length(0)
        classe.set_size("100%")
        classe.set_change_action(TAction([self, "on_change_controller"], {"static": "1"}))
        classe.add_validation(_t("Controller"), TRequiredValidator())
        self._grupos = TDBCheckList("group_list", "permission", "SystemGroup", "id", "name")
        self._grupos.set_height(210)

        self._metodo = TCombo("method_name")
        papel = TDBCombo("granted_role", "permission", "SystemRole", "id", "name")
        for combo in (self._metodo, papel):
            combo.set_size("100%")
        self._metodo.enable_search()
        self._restricoes = TFieldList("methods_list")
        self._restricoes.add_field(_t("Method"), self._metodo, {"width": "50%"})
        self._restricoes.add_field(_t("Role"), papel, {"width": "50%"})
        self._restricoes.add_header()
        self._restricoes.add_clone_action()
        self._restricoes.add_detail(StdClass())
        self._restricoes.disable_post_empty_row()
        self._opcoes(param.get("controller"))

        self.form.append_page(_t("Program"))
        self.form.add_fields([TLabel("Id")], [codigo()])
        self.form.add_fields([TLabel(_t("Controller"))], [classe])
        self.form.add_fields([TLabel(_t("Name"))], [texto("name", _t("Name"), True)])
        self.form.append_page(_t("Groups"))
        self.form.add_fields([self._grupos])
        self.form.add_content(
            [TAlert("info", _t("Who is in the groups checked here can open this program"), False)]
        )
        self.form.append_page(_t("Restricted methods"))
        self.form.add_fields([self._restricoes])
        self.form.add_content(
            [TAlert("info", _t("Only who has the role can run the method listed here"), False)]
        )
        self._botoes()

    def _opcoes(self, classe: Any) -> None:
        if classe in SystemProgramService.get_programs():
            self._metodo.add_items(_metodos(str(classe)))

    @staticmethod
    def on_change_controller(param: Any) -> None:
        """Sugere o nome e troca a lista de métodos."""
        classe = str(param.get("controller") or "")
        if not classe:
            return
        if not param.get("name"):
            nome = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", classe)
            TForm.send_data("form_SystemProgram", {"name": nome})
        TCombo.reload("form_SystemProgram", "method_name", _metodos(classe), True)

    def on_save(self, param: Any = None) -> Any:
        with TTransaction.open("permission"):
            self._havia_administrador = ha_administrador()
        return super().on_save(param)

    def _ligar(self, programa: Any, dados: Any) -> None:
        aceitos = _metodos(str(programa.controller))
        dono = {"system_program_id": programa.id}
        sincronizar(SystemGroupProgram, dono, [{"system_group_id": id} for id in marcados(self._grupos)])
        regras = []
        for linha in self._restricoes.get_post_data():
            if linha.method_name and linha.granted_role:
                if linha.method_name not in aceitos:
                    raise NucleoError(_t("Method ^1 not found", linha.method_name))
                papel = SystemRole(linha.granted_role)
                regras.append({"method_name": linha.method_name, "system_role_id": papel.id})
        sincronizar(SystemProgramMethodRole, dono, regras)
        if self._havia_administrador:
            exigir_administrador()

    def on_edit(self, param: Any = None) -> Any:
        programa = super().on_edit(param)
        if programa is not None:
            self._opcoes(programa.controller)
            with TTransaction.open("permission"):
                self._grupos.set_value([grupo.id for grupo in programa.get_system_groups()])
                regras = programa.get_system_method_roles()
            if regras:
                self._restricoes.set_value(
                    [StdClass(method_name=r.method_name, granted_role=r.system_role_id) for r in regras]
                )
        return programa


def _metodos(classe: str) -> dict[str, str]:
    return {metodo: metodo for metodo in SystemProgramService.get_program_methods(classe)}
