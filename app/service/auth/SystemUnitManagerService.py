"""O que o gestor de unidade pode fazer, e com quem. Uma regra só, lida do banco a cada pedido.

O gestor alcança quem está na unidade em que ele entrou, desde que ele também seja gestor de todas as outras
unidades da pessoa, que ela não administre nada e que todos os grupos e papéis dela estejam em
`allowed_unit_groups` e `allowed_unit_roles`. Trocar a senha de alguém, ou entrar como a pessoa, dá tudo o
que ela pode: por isso conta cada acesso dela, venha de onde vier.
"""

from __future__ import annotations

from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemGroupProgram import SystemGroupProgram
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemProgramMethodRole import SystemProgramMethodRole
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserGroup import SystemUserGroup
from app.model.admin.SystemUserProgram import SystemUserProgram
from app.model.admin.SystemUserRole import SystemUserRole
from app.model.admin.SystemUserUnit import SystemUserUnit
from app.model.administradores import ids_de
from app.model.apoio import onde, transacao, usuario_da_sessao
from nucleo.core.excecoes import NucleoError
from nucleo.database import TRecord
from nucleo.registry import TSession

# telas que mudam o acesso dos outros: contam como administração mesmo fora de `admin_groups`
DAO_ACESSO = (
    "SystemUserForm",
    "SystemUserList",
    "SystemGroupForm",
    "SystemGroupList",
    "SystemProgramForm",
    "SystemProgramList",
    "SystemRoleForm",
    "SystemRoleList",
    "SystemPreferenceForm",
)


class SystemUnitManagerService:
    @staticmethod
    def get_managed_unit_ids() -> list[int]:
        with transacao("permission"):
            usuario = SystemUser.find(usuario_da_sessao())
            return usuario.get_managed_unit_ids() if usuario else []

    @classmethod
    def get_unit(cls) -> int:
        """A unidade em que a pessoa entrou, ou erro se ela não for gestora dela."""
        unidade = TSession.get_value("userunitid")
        if unidade is None or int(unidade) not in cls.get_managed_unit_ids():
            raise NucleoError(_t("Permission denied"))
        return int(unidade)

    @classmethod
    def get_reachable_user_ids(cls) -> list[int]:
        unidade = cls.get_unit()
        with transacao("permission"):
            return cls.get_reachable_by(SystemUser(usuario_da_sessao()), unidade)

    @classmethod
    def get_reachable_by(cls, gestor: SystemUser, unidade: int) -> list[int]:
        """Quem esta pessoa alcança nesta unidade. Vazio se ela não for gestora dela."""
        with transacao("permission"):
            geridas = set(gestor.get_managed_unit_ids())
            if unidade not in geridas:
                return []
            membros = _coluna(SystemUserUnit, "system_user_id", system_unit_id=unidade)
            de_fora = {
                ligacao.system_user_id
                for ligacao in onde(SystemUserUnit, system_user_id=membros).load()
                if ligacao.system_unit_id not in geridas
            }
            for pessoa in onde(SystemUser, id=membros).load():
                if pessoa.system_unit_id and pessoa.system_unit_id not in geridas:
                    de_fora.add(pessoa.id)
            # a própria pessoa não ganha nada ao se ver, e o que ela pode mudar em si está nas telas
            de_fora |= cls._com_mais_do_que_o_gestor_da(membros) - {gestor.id}
            return sorted(membros - de_fora - _quem_administra())

    @classmethod
    def _com_mais_do_que_o_gestor_da(cls, membros: set[int]) -> set[int]:
        """Com grupo ou papel fora das listas: entrar na conta usaria um acesso que o gestor não pode dar."""
        grupos, papeis = cls.get_grantable_group_ids(), cls.get_grantable_role_ids()
        return {
            ligacao.system_user_id
            for ligacao in onde(SystemUserGroup, system_user_id=membros).load()
            if ligacao.system_group_id not in grupos
        } | {
            ligacao.system_user_id
            for ligacao in onde(SystemUserRole, system_user_id=membros).load()
            if ligacao.system_role_id not in papeis
        }

    @staticmethod
    def get_grantable_group_ids() -> set[int]:
        """Grupos de `allowed_unit_groups`. Um que administre não entra, nem se estiver na lista."""
        with transacao("permission"):
            return ids_de("allowed_unit_groups") - _grupos_que_administram(_programas_de_administracao())

    @staticmethod
    def get_grantable_role_ids() -> set[int]:
        with transacao("permission"):
            return ids_de("allowed_unit_roles") - _papeis_que_administram(_programas_de_administracao())

    @classmethod
    def check(cls, user: SystemUser) -> None:
        if user.id not in cls.get_reachable_user_ids():
            raise NucleoError(_t("Permission denied"))


def _programas_de_administracao() -> set[int]:
    """Os dos grupos de `admin_groups`, menos os que todo mundo recebe, e sempre os que dão acesso."""
    de_admin = _coluna(SystemGroupProgram, "system_program_id", system_group_id=ids_de("admin_groups"))
    comuns = _coluna(SystemGroupProgram, "system_program_id", system_group_id=ids_de("default_groups"))
    return (de_admin - comuns) | _coluna(SystemProgram, "id", controller=DAO_ACESSO)


def _grupos_que_administram(programas: set[int]) -> set[int]:
    return ids_de("admin_groups") | _coluna(
        SystemGroupProgram, "system_group_id", system_program_id=programas
    )


def _papeis_que_administram(programas: set[int]) -> set[int]:
    """Papel que abre um método restrito de tela de administração."""
    return _coluna(SystemProgramMethodRole, "system_role_id", system_program_id=programas)


def _quem_administra() -> set[int]:
    """Por grupo, por programa dado direto à pessoa ou por papel."""
    programas = _programas_de_administracao()
    return (
        _coluna(SystemUserGroup, "system_user_id", system_group_id=_grupos_que_administram(programas))
        | _coluna(SystemUserProgram, "system_user_id", system_program_id=programas)
        | _coluna(SystemUserRole, "system_user_id", system_role_id=_papeis_que_administram(programas))
    )


def _coluna(modelo: type[TRecord], nome: str, **filtros: Any) -> set[int]:
    return {linha[nome] for linha in onde(modelo, **filtros).load()}
