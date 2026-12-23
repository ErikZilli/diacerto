"""Senhas já usadas, para não repetir e para saber quando trocar.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.lib.util.senha import conferir, gerar_hash
from app.model.apoio import onde
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.excecoes import NucleoError
from nucleo.core.relogio import agora
from nucleo.database import TRecord


class SystemUserOldPassword(TRecord):
    TABLENAME = "system_user_old_password"
    PRIMARYKEY = "id"
    IDPOLICY = "max"
    CREATEDAT = "created_at"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in ("system_user_id", "password", "created_at"):
            self.add_attribute(coluna)

    @staticmethod
    def get_days() -> int:
        """Dias de validade da senha (`general.password_renewal_interval`). 0 desliga tudo daqui."""
        geral = AdiantiApplicationConfig.get().get("general", {})
        return max(int(geral.get("password_renewal_interval") or 0), 0)

    @classmethod
    def register(cls, user_id: Any, new_password: str) -> None:
        if cls.get_days():
            cls.create({"system_user_id": user_id, "password": gerar_hash(new_password)})

    @classmethod
    def validate(cls, user_id: Any, new_password: str) -> None:
        """Recusa a senha atual e as anteriores."""
        if not cls.get_days():
            return
        usuarios = onde("SystemUser", id=user_id).load()
        usadas = [linha.password for linha in (*usuarios, *onde(cls, system_user_id=user_id).load())]
        if any(usada and conferir(new_password, usada) for usada in usadas):
            raise NucleoError(_t("You have already registered this password"))

    @classmethod
    def need_renewal(cls, user_id: Any) -> bool:
        dias = cls.get_days()
        if not dias:
            return False
        ultima = onde(cls, system_user_id=user_id).order_by("created_at", "desc").first()
        if ultima is None:
            return True
        passados = agora().replace(tzinfo=None) - datetime.fromisoformat(ultima.created_at)
        return passados.days >= dias
