"""Cadastro de usuário feito pelo gestor da unidade.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.control.admin.cadastro import marcados
from app.control.admin.usuarios import CadastroDeUsuario, exigir_da_unidade, grupos_de_administrador
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemRole import SystemRole
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserGroup import SystemUserGroup
from app.model.admin.SystemUserRole import SystemUserRole
from app.model.apoio import onde
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.excecoes import NucleoError
from nucleo.database import TCriteria, TFilter
from nucleo.registry import TSession
from nucleo.widget.wrapper import TDBCheckList


class SystemUnitUserForm(CadastroDeUsuario):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar_usuario("SystemUnitUsersList")
        criterio = TCriteria()
        if administradores := grupos_de_administrador():
            criterio.add(TFilter("id", "NOT IN", administradores))
        if permitidos := AdiantiApplicationConfig.get().get("permission", {}).get("allowed_unit_groups"):
            criterio.add(TFilter("id", "IN", [str(id) for id in permitidos]))
        self._grupos = TDBCheckList("group_list", "permission", "SystemGroup", "id", "name", "id", criterio)
        self._papeis = TDBCheckList("role_list", "permission", "SystemRole", "id", "name")
        for titulo, lista in ((_t("Groups"), self._grupos), (_t("Roles"), self._papeis)):
            lista.set_height(260)
            self.form.append_page(titulo)
            self.form.add_fields([lista])
        self._botoes()

    def _exigir_alcance(self, usuario: SystemUser) -> None:
        exigir_da_unidade(usuario)

    def _completar(self, usuario: SystemUser, dados: Any) -> None:
        unidade = TSession.get_value("userunitid")
        if unidade is None:
            raise NucleoError(_t("Permission denied"))
        usuario.system_unit_id = unidade

    def _ligar(self, usuario: SystemUser, dados: Any) -> None:
        """Só mexe no que a tela mostra. A origem apaga também as unidades, os programas e outros grupos."""
        mostrados = [linha.id for linha in self._grupos.get_items()]
        onde(SystemUserGroup, system_user_id=usuario.id, system_group_id=mostrados).delete()
        onde(SystemUserRole, system_user_id=usuario.id).delete()
        for id in marcados(self._grupos):
            usuario.add_system_user_group(SystemGroup(id))
        for id in marcados(self._papeis):
            usuario.add_system_user_role(SystemRole(id))
        if usuario.system_unit_id not in usuario.get_system_user_unit_ids():
            usuario.add_system_user_unit(SystemUnit(usuario.system_unit_id))

    def _mostrar_ligacoes(self, usuario: SystemUser) -> None:
        self._grupos.set_value(usuario.get_system_user_group_ids())
        self._papeis.set_value(usuario.get_system_user_role_ids())
