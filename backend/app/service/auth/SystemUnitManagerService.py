"""O que o gestor de unidade pode fazer, e com quem. Uma regra só, lida do banco a cada pedido.

O gestor alcança quem está na unidade em que ele entrou, desde que ele também seja gestor de todas as outras
unidades da pessoa e que ela não administre nada. Trocar a senha de alguém, ou entrar como a pessoa, dá tudo o
que ela pode: por isso conta cada acesso dela, venha de onde vier.
"""

from __future__ import annotations

from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserGroup import SystemUserGroup
from app.model.admin.SystemUserUnit import SystemUserUnit
from app.model.apoio import onde, transacao, usuario_da_sessao
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.excecoes import NucleoError
from nucleo.registry import TSession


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
            membros = {linha.system_user_id for linha in onde(SystemUserUnit, system_unit_id=unidade).load()}
            principais = {pessoa.id for pessoa in onde(SystemUser, system_unit_id=unidade, id=membros).load()}
            return sorted(principais - _quem_administra())

    @classmethod
    def check(cls, user: SystemUser) -> None:
        if user.id not in cls.get_reachable_user_ids():
            raise NucleoError(_t("Permission denied"))


def _quem_administra() -> set[int]:
    grupos = _da_configuracao("admin_groups")
    return {ligacao.system_user_id for ligacao in onde(SystemUserGroup, system_group_id=grupos).load()}


def _da_configuracao(nome: str) -> set[int]:
    """Ids em lista ou em texto separado por vírgula."""
    valor = AdiantiApplicationConfig.get().get("permission", {}).get(nome) or ()
    partes = valor.split(",") if isinstance(valor, str) else valor
    return {int(id) for id in partes if str(id).strip()}
