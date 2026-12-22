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
from nucleo.database import TTransaction
from nucleo.widget.form import TCheckButton, TLabel
from nucleo.widget.wrapper import TDBCheckList, TDBCombo

DO_GESTOR = ("SystemUnitUserForm", "SystemUnitUsersList")


class SystemUserForm(CadastroDeUsuario):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar_usuario("SystemUserList")
        self._principal = TDBCombo("system_unit_id", "permission", "SystemUnit", "id", "name")
        self._principal.set_size("100%")
        self._gestor = TCheckButton("unit_manager")
        self._gestor.set_index_value("1")
        self._gestor.set_use_switch(True, "blue")
        self.form.add_fields([TLabel(_t("Main unit"))], [self._principal])
        self.form.add_fields([TLabel(_t("Unit manager"))], [self._gestor])

        self._listas = {
            nome: TDBCheckList(f"{nome}_list", "permission", modelo, "id", "name")
            for nome, modelo in (("group", "SystemGroup"), ("unit", "SystemUnit"), ("role", "SystemRole"))
        }
        for nome, titulo in (("group", _t("Groups")), ("unit", _t("Units")), ("role", _t("Roles"))):
            self._listas[nome].set_height(260)
            self.form.append_page(titulo)
            self.form.add_fields([self._listas[nome]])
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

    def _ligar(self, usuario: SystemUser, dados: Any) -> None:
        usuario.clear_parts()
        for id in marcados(self._listas["group"]):
            usuario.add_system_user_group(SystemGroup(id))
        for id in marcados(self._listas["unit"]):
            usuario.add_system_user_unit(SystemUnit(id))
        for id in marcados(self._listas["role"]):
            usuario.add_system_user_role(SystemRole(id))
        # a chave "gestor da unidade" manda nos dois programas dela, marcados na lista ou não
        for id in marcados(self._programas):
            programa = SystemProgram(id)
            if programa.controller not in DO_GESTOR:
                usuario.add_system_user_program(programa)
        if str(dados.unit_manager or "") == "1":
            for classe in DO_GESTOR:
                if do_gestor := SystemProgram.find_by_controller(classe):
                    usuario.add_system_user_program(do_gestor)

    def _mostrar_ligacoes(self, usuario: SystemUser) -> None:
        programas = usuario.get_system_user_programs()
        self._listas["group"].set_value(usuario.get_system_user_group_ids())
        self._listas["unit"].set_value(usuario.get_system_user_unit_ids())
        self._listas["role"].set_value(usuario.get_system_user_role_ids())
        self._programas.set_value([programa.id for programa in programas])
        do_gestor = [programa for programa in programas if programa.controller in DO_GESTOR]
        self._gestor.set_value("1" if len(do_gestor) == len(DO_GESTOR) else None)
