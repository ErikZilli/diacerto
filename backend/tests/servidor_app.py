"""Template com bancos novos em uma pasta temporária, para o teste no navegador (`npm run app`).

A pasta vem em APP_E2E_PASTA e a senha do administrador em APP_E2E_SENHA, criadas a cada rodada.
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

os.environ.setdefault("DIACERTO_SEED", secrets.token_hex(32))

from app.database.__main__ import preparar
from app.database.migracoes import BANCOS
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserUnit import SystemUserUnit
from app.service.auth.SystemPasswordService import SystemPasswordService
from nucleo.core import AdiantiApplicationConfig
from nucleo.database import TConnection, TTransaction

_PASTA = Path(os.environ["APP_E2E_PASTA"])
_SENHA = os.environ["APP_E2E_SENHA"]
_PESSOAS = ("Ana Prado", "Bruno Reis", "Carla Dias", "Davi Lopes", "Elisa Moura", "Fábio Nunes")

for _nome in BANCOS:
    TConnection.set_database_info(_nome, {"type": "sqlite", "name": str(_PASTA / f"{_nome}.db")})

from app.servidor import app  # noqa: E402  (lê os bancos registrados acima)

_geral = AdiantiApplicationConfig.get()["general"]
_geral.update(request_log="1", error_log=str(_PASTA / "erros.log"), mail_dir=str(_PASTA / "emails"))
preparar()
# só agora: o log de SQL grava em uma tabela que o preparo acabou de criar
_permissao = TConnection.get_database_info("permission") or {}
TConnection.set_database_info("permission", {**_permissao, "slog": "SystemSqlLogService"})
with TTransaction.open("permission"):
    SystemPasswordService.set_password(SystemUser(1), _SENHA)
    for _classe in ("SystemUnitUsersList", "SystemUnitUserForm"):  # administrador que também é gestor
        SystemUser(1).add_system_user_program(SystemProgram.find_by_controller(_classe))
    SystemUserUnit.where("system_user_id", "=", 1).set("manager", "Y").update()
    for _i, _pessoa in enumerate(_PESSOAS):
        _login = _pessoa.split()[0].lower().replace("á", "a")
        _usuario = SystemUser.create(
            {
                "name": _pessoa,
                "login": _login,
                "email": f"{_login}@exemplo.com.br",
                "active": "N" if _i == 3 else "Y",
                "system_unit_id": 1 + _i % 2,
                "password": SystemUser.password_hash(_SENHA),
            }
        )
        _usuario.add_system_user_group(SystemGroup(2 + _i % 2))
        _usuario.add_system_user_unit(SystemUnit(1 + _i % 2))

__all__ = ["app"]
