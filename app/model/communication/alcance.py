"""Quem fala com quem na Comunicação: só quem divide uma unidade. Quem administra fala com todos.

Escrito por Erik Zilli em 2026: na origem todos veem todos.
"""

from __future__ import annotations

from collections.abc import Iterable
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


def administra(id: Any) -> bool:
    """É de um grupo de `admin_groups`?"""
    with transacao("permission"):
        dele = onde("SystemUserGroup", system_user_id=id, system_group_id=ids_de("admin_groups"))
        return dele.count() > 0


def _alcanca_todos(id: int) -> bool:
    if AdiantiApplicationConfig.get().get("general", {}).get("multiunit") != "1":
        return True
    return administra(id)


def quem_alcanco(tambem: Iterable[int] = ()) -> TCriteria:
    """Filtro de `SystemUser`: pessoas ativas que a da sessão pode ver, chamar e pôr em um documento.

    `tambem`: os de uma conversa, a quem se pode responder mesmo sem dividir unidade.
    """
    criterio, eu = TCriteria(), int(usuario_da_sessao())
    criterio.add(TFilter("active", "=", "Y"))
    with transacao("permission"):
        if not _alcanca_todos(eu):
            alcance = TCriteria()
            alcance.add(TFilter("id", "IN", _DA_MESMA_UNIDADE.format(eu)))
            if conversa := sorted(tambem):
                alcance.add(TFilter("id", "IN", conversa, literal=True), TCriteria.OR_OPERATOR)
            criterio.add(alcance)
    return criterio


def quem_recebe(ids: Iterable[int | None], tambem: Iterable[int] = ()) -> list[int]:
    """Dos `ids`, os que podem receber agora. Com nenhum, avisa."""
    criterio = quem_alcanco(tambem)
    criterio.add(TFilter("id", "IN", sorted(id for id in ids if id is not None), literal=True))
    with transacao("permission"):
        achados = sorted(pessoa.id for pessoa in SystemUser.get_objects(criterio))
    if not achados:
        raise NucleoError(_t("You can only write to active people who share a unit with you"))
    return achados


def conferir_alcance(ids: set[int], tambem: Iterable[int] = ()) -> None:
    """O código veio do navegador: a lista da tela não basta."""
    if set(quem_recebe(ids, tambem)) != ids:
        raise NucleoError(_t("You can only write to active people who share a unit with you"))


def unidades_de(id: Any) -> str:
    """Como fica em `system_unit_ids`: `"1,3"`. Sem unidade, vazio, que não abre para ninguém."""
    with transacao("permission"):
        unidades = onde("SystemUserUnit", system_user_id=id).get_indexed_array("system_unit_id")
    return ",".join(map(str, sorted(unidades)))


def compartilhado_com(dono: Any, leitor: Any, ligacoes: Iterable[Any]) -> bool:
    """Alguma destas ligações vale para `leitor` agora?

    A que veio de um dono excluído ficou presa às unidades que ele tinha: o herdeiro, que pode ser
    administrador e alcançar todos, não abre para as outras.
    """
    presas = {ligacao.system_unit_ids for ligacao in ligacoes}
    if None in presas and se_alcancam(dono, leitor):
        return True
    presas.discard(None)
    if not presas or leitor is None:
        return False
    if _alcanca_todos(leitor):
        return True
    permitidas = {unidade for lista in presas for unidade in lista.split(",") if unidade}
    return not permitidas.isdisjoint(unidades_de(leitor).split(","))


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
