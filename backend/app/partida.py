"""O que servidor e linha de comando fazem antes de atender: configuração, classes e permissão."""

from __future__ import annotations

from pathlib import Path

from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.core.adianti_core_application import AdiantiCoreApplication

_AQUI = Path(__file__).resolve().parent


def iniciar() -> None:
    """Sem isto o engine não derruba sessão de quem foi desativado ou trocou a senha."""
    AdiantiApplicationConfig.start(_AQUI / "config" / "application.toml")
    AdiantiApplicationLoader.set_root(_AQUI)
    AdiantiCoreApplication.set_action_verification(ApplicationAuthenticationService.check_action)
    AdiantiCoreApplication.set_session_verification(ApplicationAuthenticationService.check_session)
