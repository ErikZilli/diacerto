"""Funções da aplicação chamadas em momentos do sistema (`[hooks]` no application.toml).

Cada item é o texto `"Classe.metodo"`, de uma classe em `app/`. O método é estático e recebe um dicionário.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.util.ApplicationTranslator import _t
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.core.excecoes import NucleoError
from nucleo.registry import TSession


class SystemHookService:
    @staticmethod
    def _funcoes(nome: str) -> list[Any]:
        funcoes = []
        for texto in AdiantiApplicationConfig.get().get("hooks", {}).get(nome) or ():
            classe, _, metodo = str(texto).rpartition(".")
            funcao = getattr(AdiantiApplicationLoader.autoload(classe), metodo, None) if classe else None
            if not callable(funcao):  # a origem ignora calada
                raise NucleoError(_t("Method ^1 not found", texto))
            funcoes.append(funcao)
        return funcoes

    @classmethod
    def _run(cls, nome: str) -> None:
        for funcao in cls._funcoes(nome):
            funcao({})

    @classmethod
    def on_after_login(cls) -> None:
        cls._run("after_login")

    @classmethod
    def on_before_logout(cls) -> None:
        cls._run("before_logout")

    @classmethod
    def on_after_user_creation(cls, user: Any) -> None:
        """Lá dentro, a sessão responde pelos dados do usuário criado."""
        from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService

        def rodar() -> None:
            ApplicationAuthenticationService.load_mini_session_vars(user, True)
            cls._run("after_user_creation")

        if cls._funcoes("after_user_creation"):
            TSession.with_context("creating_user", rodar)

    @classmethod
    def on_after_unit_creation(cls, unit: Any) -> None:
        from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService

        def rodar() -> None:
            ApplicationAuthenticationService.load_unit_mini_session_vars(unit)
            cls._run("after_unit_creation")

        if cls._funcoes("after_unit_creation"):
            TSession.with_context("creating_unit", rodar)
