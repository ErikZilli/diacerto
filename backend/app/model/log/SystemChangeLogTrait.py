"""Registra no log cada coluna criada, alterada ou apagada.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.service.log.SystemChangeLogService import SystemChangeLogService


class SystemChangeLogTrait:
    """Mixin: `class Produto(SystemChangeLogTrait, TRecord)`."""

    _antes: dict[str, Any]

    def on_before_store(self, objeto: Any) -> None:
        registro: Any = self
        chave = dict(objeto).get(registro.get_primary_key())
        gravado = registro.load(chave) if chave else None
        self._antes = gravado.to_array() if gravado else {}

    def on_after_store(self, objeto: Any) -> None:
        SystemChangeLogService.register(self, self._antes, dict(objeto))

    def on_after_delete(self, objeto: Any) -> None:
        SystemChangeLogService.register(self, dict(objeto), {}, "delete")
