"""Cadastro de grupo, com os programas e os usuários dele.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.cadastro import CadastroDoTemplate, codigo, lista_de_marcar, marcados, texto
from app.lib.control.lista import caminho_no_menu
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemGroupProgram import SystemGroupProgram
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserGroup import SystemUserGroup
from app.model.administradores import exigir_administrador, ha_administrador
from app.model.ligacoes import sincronizar
from nucleo.database import TTransaction
from nucleo.widget.dialog import TAlert
from nucleo.widget.form import TLabel


class SystemGroupForm(CadastroDoTemplate):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar("SystemGroup", "SystemGroupList", _t("Group"))
        self.set_after_save_callback(self._ligar)
        with TTransaction.open("permission"):
            programas = SystemProgram.order_by("name").load()
            usuarios = SystemUser.order_by("name").load()
        self._programas = lista_de_marcar(
            "program_list",
            (
                ("id", "Id", "center", "12%"),
                ("name", _t("Name"), "left", "48%"),
                ("controller", _t("Menu path"), "left", "40%", caminho_no_menu),
            ),
            programas,
        )
        self._usuarios = lista_de_marcar(
            "user_list", (("id", "Id", "center", "12%"), ("name", _t("Name"), "left", "88%")), usuarios
        )
        self.form.append_page(_t("Group"))
        self.form.add_fields([TLabel("Id")], [codigo()])
        self.form.add_fields([TLabel(_t("Name"))], [texto("name", _t("Name"), True)])
        self.form.append_page(_t("Programs"))
        self.form.add_fields([self._programas])
        self.form.add_content(
            [TAlert("info", _t("Who is in this group can open the programs checked here"), False)]
        )
        self.form.append_page(_t("Users"))
        self.form.add_fields([self._usuarios])
        self._botoes()

    def on_save(self, param: Any = None) -> Any:
        with TTransaction.open("permission"):
            self._havia_administrador = ha_administrador()
        return super().on_save(param)

    def _ligar(self, grupo: Any, dados: Any) -> None:
        dono = {"system_group_id": grupo.id}
        programas, usuarios = marcados(self._programas), marcados(self._usuarios)
        sincronizar(SystemGroupProgram, dono, [{"system_program_id": id} for id in programas])
        sincronizar(SystemUserGroup, dono, [{"system_user_id": id} for id in usuarios])
        if self._havia_administrador:
            exigir_administrador()

    def on_edit(self, param: Any = None) -> Any:
        grupo = super().on_edit(param)
        if grupo is not None:
            with TTransaction.open("permission"):
                self._programas.set_value([programa.id for programa in grupo.get_system_programs()])
                self._usuarios.set_value([usuario.id for usuario in grupo.get_system_users()])
        return grupo
