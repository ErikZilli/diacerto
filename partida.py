"""O que servidor e linha de comando fazem antes de atender: configuração, classes e permissão."""

from __future__ import annotations

from pathlib import Path

from app.lib.util.AdiantiRouteTranslator import AdiantiRouteTranslator
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.core.adianti_core_application import AdiantiCoreApplication

_AQUI = Path(__file__).resolve().parent


def iniciar() -> None:
    """Sem isto o engine não derruba sessão de quem foi desativado ou trocou a senha."""
    AdiantiApplicationConfig.start(_AQUI / "app" / "config" / "application.toml")
    AdiantiApplicationLoader.set_root(_AQUI / "app")
    ligar_rotas()
    AdiantiCoreApplication.set_action_verification(ApplicationAuthenticationService.check_action)
    AdiantiCoreApplication.set_session_verification(ApplicationAuthenticationService.check_session)


def ligar_rotas() -> None:
    ligadas = str(AdiantiApplicationConfig.get().get("general", {}).get("friendly_urls")) == "1"
    AdiantiCoreApplication.set_router(AdiantiRouteTranslator.translate if ligadas else None)
