"""Cadastro de usuário, com grupos, unidades, papéis e programas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.control.admin.cadastro import lista_de_marcar, marcados
from app.control.admin.usuarios import CadastroDeUsuario
from app.control.lista import caminho_no_menu
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemRole import SystemRole
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from nucleo.core.excecoes import NucleoError
from nucleo.database import TTransaction
from nucleo.widget.dialog import TAlert
from nucleo.widget.form import TFormSeparator, TLabel
from nucleo.widget.wrapper import TDBCheckList, TDBCombo

DO_GESTOR = ("SystemUnitUserForm", "SystemUnitUsersList")


class SystemUserForm(CadastroDeUsuario):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar_usuario("SystemUserList")
        self._principal = TDBCombo("system_unit_id", "permission", "SystemUnit", "id", "name")
        self._principal.set_size("100%")
        self.form.add_fields([TLabel(_t("Main unit"))], [self._principal])

        self._listas = {
            nome: TDBCheckList(f"{nome}_list", "permission", modelo, "id", "name")
            for nome, modelo in (("group", "SystemGroup"), ("unit", "SystemUnit"), ("role", "SystemRole"))
        }
        for nome, titulo in (("group", _t("Groups")), ("unit", _t("Units")), ("role", _t("Roles"))):
            self._listas[nome].set_height(260)
            self.form.append_page(titulo)
            self.form.add_fields([self._listas[nome]])
            if nome == "unit":
                self._geridas = TDBCheckList("manager_list", "permission", "SystemUnit", "id", "name")
                self._geridas.set_height(180)
                self.form.add_content([TFormSeparator(_t("Unit manager"))])
                aviso = _t("Check the units this person manages. Being in the unit is not enough")
                self.form.add_content([TAlert("info", aviso, False)])
                self.form.add_fields([self._geridas])
        with TTransaction.open("permission"):
            programas = SystemProgram.order_by("name").load()
        self._programas = lista_de_marcar(
            "program_list",
            (
                ("id", "Id", "center", "12%"),
                ("name", _t("Name"), "left", "48%"),
                ("controller", _t("Menu path"), "left", "40%", caminho_no_menu),
            ),
            programas,
        )
        self.form.append_page(_t("Programs"))
        self.form.add_fields([self._programas])
        self._botoes()

    def _completar(self, usuario: SystemUser, dados: Any) -> None:
        usuario.system_unit_id = dados.system_unit_id or None
        if usuario.system_unit_id and int(usuario.system_unit_id) not in marcados(self._listas["unit"]):
            raise NucleoError(_t("The main unit must be one of the units checked"))

    def _ligar(self, usuario: SystemUser, dados: Any) -> None:
        geridas = marcados(self._geridas)
        if set(geridas) - set(marcados(self._listas["unit"])):
            raise NucleoError(_t("Who manages a unit must also be in it"))
        usuario.clear_parts()
        for id in marcados(self._listas["group"]):
            usuario.add_system_user_group(SystemGroup(id))
        for id in marcados(self._listas["unit"]):
            usuario.add_system_user_unit(SystemUnit(id), id in geridas)
        for id in marcados(self._listas["role"]):
            usuario.add_system_user_role(SystemRole(id))
        # as unidades geridas mandam nos dois programas do gestor, marcados na lista ou não
        for id in marcados(self._programas):
            programa = SystemProgram(id)
            if programa.controller not in DO_GESTOR:
                usuario.add_system_user_program(programa)
        if geridas:
            for classe in DO_GESTOR:
                if do_gestor := SystemProgram.find_by_controller(classe):
                    usuario.add_system_user_program(do_gestor)

    def _mostrar_ligacoes(self, usuario: SystemUser) -> None:
        programas = usuario.get_system_user_programs()
        self._listas["group"].set_value(usuario.get_system_user_group_ids())
        self._listas["unit"].set_value(usuario.get_system_user_unit_ids())
        self._listas["role"].set_value(usuario.get_system_user_role_ids())
        self._programas.set_value([programa.id for programa in programas])
        self._geridas.set_value(usuario.get_managed_unit_ids())
