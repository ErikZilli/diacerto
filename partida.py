"""O que servidor e linha de comando fazem antes de atender: configuração, classes e permissão.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from app.lib.util.AdiantiRouteTranslator import AdiantiRouteTranslator
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.core.adianti_core_application import AdiantiCoreApplication

_AQUI = Path(__file__).resolve().parent
_SEED, _SEED_ANTIGO = "PYLAR_SEED", "DIACERTO_SEED"
_log = logging.getLogger("app.partida")


def aceitar_nome_antigo() -> None:
    """O seed se chamava DIACERTO_SEED. Sair na versão 0.3: o valor é o mesmo, só muda o nome da variável."""
    if _SEED not in os.environ and os.environ.get(_SEED_ANTIGO):
        os.environ[_SEED] = os.environ[_SEED_ANTIGO]
        _log.warning("%s mudou de nome: use %s, com o mesmo valor", _SEED_ANTIGO, _SEED)


def iniciar() -> None:
    """Sem isto o engine não derruba sessão de quem foi desativado ou trocou a senha."""
    aceitar_nome_antigo()
    AdiantiApplicationConfig.start(_AQUI / "app" / "config" / "application.toml")
    AdiantiApplicationLoader.set_root(_AQUI / "app")
    ligar_rotas()
    AdiantiCoreApplication.set_action_verification(ApplicationAuthenticationService.check_action)
    AdiantiCoreApplication.set_session_verification(ApplicationAuthenticationService.check_session)


def ligar_rotas() -> None:
    ligadas = str(AdiantiApplicationConfig.get().get("general", {}).get("friendly_urls")) == "1"
    AdiantiCoreApplication.set_router(AdiantiRouteTranslator.translate if ligadas else None)
