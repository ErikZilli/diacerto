"""Quem fala com quem na Comunicação: só quem divide uma unidade. Quem administra fala com todos.

Escrito por Erik Zilli em 2026: na origem todos veem todos.
"""

from __future__ import annotations

from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.administradores import ids_de
from app.model.apoio import onde, transacao, usuario_da_sessao
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.excecoes import NucleoError
from nucleo.database import TCriteria, TFilter

_DA_MESMA_UNIDADE = (
    "(SELECT system_user_id FROM system_user_unit WHERE system_unit_id IN "
    "(SELECT system_unit_id FROM system_user_unit WHERE system_user_id = {}))"
)


def _alcanca_todos(id: int) -> bool:
    if AdiantiApplicationConfig.get().get("general", {}).get("multiunit") != "1":
        return True
    return onde("SystemUserGroup", system_user_id=id, system_group_id=ids_de("admin_groups")).count() > 0


def quem_alcanco() -> TCriteria:
    """Filtro de `SystemUser`: pessoas ativas que a da sessão pode ver, chamar e pôr em um documento."""
    criterio, eu = TCriteria(), int(usuario_da_sessao())
    criterio.add(TFilter("active", "=", "Y"))
    with transacao("permission"):
        if not _alcanca_todos(eu):
            criterio.add(TFilter("id", "IN", _DA_MESMA_UNIDADE.format(eu)))
    return criterio


def conferir_alcance(ids: set[int]) -> None:
    """O código veio do navegador: a lista da tela não basta."""
    criterio = quem_alcanco()
    criterio.add(TFilter("id", "IN", sorted(ids), literal=True))
    with transacao("permission"):
        achados = {pessoa.id for pessoa in SystemUser.get_objects(criterio)}
    if not ids or achados != ids:
        raise NucleoError(_t("You can only write to active people who share a unit with you"))


def se_alcancam(uma: Any, outra: Any) -> bool:
    """O compartilhamento entre as duas pessoas vale? Conferido ao abrir: sair da unidade já corta."""
    if uma is None or outra is None:
        return False
    with transacao("permission"):
        if _alcanca_todos(uma) or _alcanca_todos(outra):
            return True
        unidades = onde("SystemUserUnit", system_user_id=uma).get_indexed_array("system_unit_id")
        em_comum = onde("SystemUserUnit", system_user_id=outra, system_unit_id=list(unidades))
        return bool(unidades) and em_comum.count() > 0
