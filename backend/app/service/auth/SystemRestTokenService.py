"""Códigos de acesso ao REST: criar, achar e revogar.

Na origem o código é um JWT: vale até vencer, mesmo que a pessoa troque a senha ou seja desativada, e quem
descobre o `seed` fabrica um para qualquer conta. Aqui é um número sorteado, conferido no banco a cada pedido.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Any

from app.model.admin.SystemRestToken import SystemRestToken
from app.model.apoio import onde, transacao
from app.service.log.SystemAuthLogService import AuthEvent, SystemAuthLogService
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.relogio import agora, agora_texto
from nucleo.database import TTransaction

_FORMATO = "%Y-%m-%d %H:%M:%S"


class SystemRestTokenService:
    @classmethod
    def create(cls, user_id: Any, unit_id: Any, password_mark: str) -> tuple[str, datetime]:
        """Devolve o código, que só aparece aqui, e até quando ele vale. Passou de `rest.max_tokens`, o mais
        antigo da pessoa deixa de valer."""
        codigo = secrets.token_urlsafe(32)
        vence = agora() + timedelta(hours=_opcao("token_hours", 3))
        with TTransaction.open("permission"):
            cls.purge()  # gravar primeiro também evita perder a vez no SQLite
            SystemRestToken.create(
                {
                    "system_user_id": user_id,
                    "system_unit_id": unit_id,
                    "token_hash": _hash(codigo),
                    "password_mark": password_mark,
                    "created_at": agora_texto(),
                    "expires_at": vence.strftime(_FORMATO),
                }
            )
            da_pessoa = onde(SystemRestToken, system_user_id=user_id).order_by("id", "desc").load()
            for antigo in da_pessoa[_opcao("max_tokens", 10) :]:
                antigo.delete()
        SystemAuthLogService.register(AuthEvent.TOKEN_CREATED, user_id)
        return codigo, vence

    @staticmethod
    def find(token: str) -> SystemRestToken | None:
        """O registro de um código que ainda não venceu."""
        with transacao("permission"):
            achado = onde(SystemRestToken, token_hash=_hash(token)).first()
        return achado if achado is not None and str(achado.expires_at) > agora_texto() else None

    @staticmethod
    def discard(token: str) -> None:
        """Apaga um código recusado. Não faz nada se ele não existe."""
        with transacao("permission"):
            onde(SystemRestToken, token_hash=_hash(token)).delete()

    @staticmethod
    def revoke(user_id: Any, id: Any = None) -> int:
        """Tira um código da pessoa ou, sem `id`, todos. Vale no pedido seguinte."""
        with transacao("permission"):
            filtro = {"system_user_id": user_id, **({} if id is None else {"id": id})}
            quantos = int(onde(SystemRestToken, **filtro).delete())
        if quantos:
            SystemAuthLogService.register(AuthEvent.TOKEN_REVOKED, user_id, str(quantos))
        return quantos

    @staticmethod
    def purge() -> None:
        """Apaga os vencidos. O agendador também chama."""
        with transacao("permission"):
            conn = TTransaction.get()
            assert conn is not None
            conn.prepare("DELETE FROM system_rest_token WHERE expires_at <= ?").execute([agora_texto()])


def _opcao(nome: str, padrao: int) -> int:
    return max(int(AdiantiApplicationConfig.get().get("rest", {}).get(nome) or padrao), 1)


def _hash(codigo: str) -> str:
    return hashlib.sha256(codigo.encode()).hexdigest()
