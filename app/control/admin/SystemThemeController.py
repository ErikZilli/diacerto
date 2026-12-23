"""Guarda o modo claro ou escuro de quem está na sessão."""

from __future__ import annotations

from typing import Any

from app.service.system.SystemThemeService import SystemThemeService
from nucleo.control import TPage


class SystemThemeController(TPage):
    @staticmethod
    def on_save(param: Any = None) -> None:
        SystemThemeService.save(param)
