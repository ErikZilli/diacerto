"""Cadastro de usuário, com grupos, unidades, papéis e programas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.cadastro import lista_de_marcar, marcados
from app.lib.control.admin.usuarios import CadastroDeUsuario
from app.lib.control.lista import caminho_no_menu
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserGroup import SystemUserGroup
from app.model.admin.SystemUserProgram import SystemUserProgram
from app.model.admin.SystemUserRole import SystemUserRole
from app.model.admin.SystemUserUnit import SystemUserUnit
from app.model.apoio import onde
from app.model.ligacoes import sincronizar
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
        dono = {"system_user_id": usuario.id}
        grupos, papeis = marcados(self._listas["group"]), marcados(self._listas["role"])
        sincronizar(SystemUserGroup, dono, [{"system_group_id": id} for id in grupos])
        sincronizar(SystemUserRole, dono, [{"system_role_id": id} for id in papeis])
        unidades = [
            {"system_unit_id": id, "manager": "Y" if id in geridas else None}
            for id in marcados(self._listas["unit"])
        ]
        sincronizar(SystemUserUnit, dono, unidades)
        # as unidades geridas mandam nos dois programas do gestor, marcados na lista ou não
        do_gestor = {linha.id for linha in onde(SystemProgram, controller=DO_GESTOR).load()}
        programas = [id for id in marcados(self._programas) if id not in do_gestor]
        programas += sorted(do_gestor) if geridas else []
        sincronizar(SystemUserProgram, dono, [{"system_program_id": id} for id in programas])

    def _mostrar_ligacoes(self, usuario: SystemUser) -> None:
        programas = usuario.get_system_user_programs()
        self._listas["group"].set_value(usuario.get_system_user_group_ids())
        self._listas["unit"].set_value(usuario.get_system_user_unit_ids())
        self._listas["role"].set_value(usuario.get_system_user_role_ids())
        self._programas.set_value([programa.id for programa in programas])
        self._geridas.set_value(usuario.get_managed_unit_ids())
