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
        secretas = self.get_secret_columns()
        SystemChangeLogService.register(self, self._antes, dict(objeto), secret_columns=secretas)

    def get_secret_columns(self) -> set[str]:
        """Colunas para esconder no log, além das que o próprio nome já entrega."""
        return set()

    def delete(self, id: Any = None) -> int:
        """Lê a linha antes: quem chama pode ter só a chave."""
        registro: Any = self
        chave = id or dict(registro.to_array()).get(registro.get_primary_key())
        gravado = registro.load(chave) if chave else None
        antes = gravado.to_array() if gravado else {}
        # o nome da preferência some do objeto depois de apagar
        secretas = gravado.get_secret_columns() if gravado else set()
        apagadas: int = super().delete(id)  # type: ignore[misc]
        if apagadas:
            SystemChangeLogService.register(self, antes, {}, "delete", secretas)
        return apagadas
