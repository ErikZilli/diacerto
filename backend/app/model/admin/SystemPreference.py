"""Preferências do sistema: uma linha por nome.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.model.log.SystemChangeLogTrait import SystemChangeLogTrait
from nucleo.core.sigilo import nome_secreto
from nucleo.database import TRecord


class SystemPreference(SystemChangeLogTrait, TRecord):
    TABLENAME = "system_preference"
    PRIMARYKEY = "id"
    IDPOLICY = "max"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in ("value",):
            self.add_attribute(coluna)

    def get_secret_columns(self) -> set[str]:
        """Aqui o segredo está em `value`, e quem conta isso é o nome da preferência."""
        return {"value"} if nome_secreto(str(self.id or "")) else set()

    @classmethod
    def get_preference(cls, id: str) -> str | None:
        """Valor gravado, ou None se a preferência nunca foi preenchida."""
        preferencia = cls.find(id)
        return preferencia.value if preferencia else None

    @classmethod
    def set_preference(cls, id: str, value: Any) -> None:
        preferencia = cls()
        preferencia.id, preferencia.value = id, value
        preferencia.store()

    @classmethod
    def get_all_preferences(cls) -> dict[str, Any]:
        return {preferencia.id: preferencia.value for preferencia in cls.all()}
