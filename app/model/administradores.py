"""O sistema nunca fica sem alguém que possa dar acesso aos outros.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from app.lib.util.ApplicationTranslator import _t
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.excecoes import NucleoError
from nucleo.database import TTransaction

# Sem uma destas telas ninguém devolve o acesso que se perdeu
_TELAS = ("SystemUserForm", "SystemGroupForm")

_PODE_GRAVAR = """
AND EXISTS (
    SELECT 1 FROM system_program p WHERE p.controller = ?
    AND (
        EXISTS (
            SELECT 1 FROM system_user_program up
            WHERE up.system_program_id = p.id AND up.system_user_id = u.id)
        OR EXISTS (
            SELECT 1 FROM system_group_program gp
            JOIN system_user_group ug ON ug.system_group_id = gp.system_group_id
            WHERE gp.system_program_id = p.id AND ug.system_user_id = u.id)
    )
    AND (
        NOT EXISTS (
            SELECT 1 FROM system_program_method_role r
            WHERE r.system_program_id = p.id AND r.method_name = 'on_save')
        OR EXISTS (
            SELECT 1 FROM system_program_method_role r
            JOIN system_user_role ur ON ur.system_role_id = r.system_role_id
            WHERE r.system_program_id = p.id AND r.method_name = 'on_save' AND ur.system_user_id = u.id)
    )
)"""


def ids_de(nome: str) -> set[int]:
    """Uma opção de `[permission]` com ids, em lista ou em texto separado por vírgula."""
    valor = AdiantiApplicationConfig.get().get("permission", {}).get(nome) or ()
    partes = valor.split(",") if isinstance(valor, str) else valor
    return {int(id) for id in partes if str(id).strip()}


def ha_administrador() -> bool:
    """Alguém ativo, de um grupo de `admin_groups`, que grava usuários e grupos. Usa a transação atual."""
    grupos = ids_de("admin_groups")
    if not grupos:
        return False
    conn = TTransaction.get()
    assert conn is not None
    sql = (
        "SELECT COUNT(*) AS total FROM system_users u WHERE u.active = 'Y' AND EXISTS ("
        "SELECT 1 FROM system_user_group g WHERE g.system_user_id = u.id "
        f"AND g.system_group_id IN ({', '.join('?' * len(grupos))}))"
    ) + _PODE_GRAVAR * len(_TELAS)
    [linha] = conn.prepare(sql).execute([*grupos, *_TELAS])
    return int(next(iter(linha.values()))) > 0


def exigir_administrador() -> None:
    if not ha_administrador():
        raise NucleoError(_t("The system needs at least one active administrator"))


@contextmanager
def manter_administrador() -> Iterator[None]:
    """Recusa a mudança que deixaria o sistema sem administrador. Se já não havia um, não atrapalha."""
    havia = ha_administrador()
    yield
    if havia:
        exigir_administrador()
