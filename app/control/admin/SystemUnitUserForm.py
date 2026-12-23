"""Cadastro de usuário feito pelo gestor da unidade.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.cadastro import marcados
from app.lib.control.admin.usuarios import CadastroDeUsuario
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserGroup import SystemUserGroup
from app.model.admin.SystemUserRole import SystemUserRole
from app.model.apoio import eh_o_usuario_da_sessao
from app.model.ligacoes import sincronizar
from app.service.auth.SystemUnitManagerService import SystemUnitManagerService
from nucleo.database import TCriteria, TFilter
from nucleo.widget.wrapper import TDBCheckList


class SystemUnitUserForm(CadastroDeUsuario):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._unidade = SystemUnitManagerService.get_unit()
        self._preparar_usuario("SystemUnitUsersList")
        self._grupos = _lista("group_list", "SystemGroup", SystemUnitManagerService.get_grantable_group_ids())
        self._papeis = _lista("role_list", "SystemRole", SystemUnitManagerService.get_grantable_role_ids())
        for titulo, lista in ((_t("Groups"), self._grupos), (_t("Roles"), self._papeis)):
            lista.set_height(260)
            self.form.append_page(titulo)
            self.form.add_fields([lista])
        self._botoes()

    def _exigir_alcance(self, usuario: SystemUser) -> None:
        SystemUnitManagerService.check(usuario)

    def _completar(self, usuario: SystemUser, dados: Any) -> None:
        if not usuario.id:
            usuario.system_unit_id = self._unidade

    def _ligar(self, usuario: SystemUser, dados: Any) -> None:
        """Só mexe no que a tela mostra. A origem apaga também as unidades, os programas e outros grupos."""
        if not dados.id:
            usuario.add_system_user_unit(SystemUnit(self._unidade))
        if eh_o_usuario_da_sessao(usuario.id):  # ninguém aumenta o próprio acesso
            return
        dono = {"system_user_id": usuario.id}
        grupos = _trocar(usuario.get_system_user_group_ids(), self._grupos)
        papeis = _trocar(usuario.get_system_user_role_ids(), self._papeis)
        sincronizar(SystemUserGroup, dono, [{"system_group_id": id} for id in grupos])
        sincronizar(SystemUserRole, dono, [{"system_role_id": id} for id in papeis])

    def _mostrar_ligacoes(self, usuario: SystemUser) -> None:
        self._grupos.set_value(usuario.get_system_user_group_ids())
        self._papeis.set_value(usuario.get_system_user_role_ids())


def _lista(nome: str, modelo: str, ids: set[int]) -> TDBCheckList:
    """Só o que o gestor pode dar. O que vier a mais do navegador é ignorado."""
    criterio = TCriteria()
    criterio.add(TFilter("id", "IN", sorted(ids)))
    return TDBCheckList(nome, "permission", modelo, "id", "name", "id", criterio)


def _trocar(atuais: list[int], lista: TDBCheckList) -> list[int]:
    """O que a pessoa já tinha e a tela não mostra fica como está."""
    mostrados = {linha.id for linha in lista.get_items()}
    return [id for id in atuais if id not in mostrados] + marcados(lista)
