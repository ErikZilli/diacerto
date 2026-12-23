"""O que servidor e linha de comando fazem antes de atender: configuração, classes e permissão.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

from app.lib.util.AdiantiRouteTranslator import AdiantiRouteTranslator
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader, globais
from nucleo.core.adianti_core_application import AdiantiCoreApplication

_AQUI = Path(__file__).resolve().parent
_PREFIXO, _PREFIXO_ANTIGO = "PYLAR_", "DIACERTO_"
_log = logging.getLogger("app.partida")


def aceitar_nomes_antigos() -> None:
    """As variáveis começavam com DIACERTO_. Sair na versão 0.3: os valores são os mesmos, só muda o nome."""
    for antigo in [nome for nome in os.environ if nome.startswith(_PREFIXO_ANTIGO)]:
        novo = _PREFIXO + antigo.removeprefix(_PREFIXO_ANTIGO)
        if os.environ[antigo] and novo not in os.environ:
            os.environ[novo] = os.environ[antigo]
            _log.warning("%s mudou de nome: use %s, com o mesmo valor", antigo, novo)


def em_desenvolvimento() -> bool:
    """`uvicorn --reload`, que repassa os argumentos ao processo que atende, ou `general.debug` ligado."""
    return "--reload" in sys.argv or AdiantiApplicationConfig.is_debug()


def iniciar() -> None:
    """Sem isto o engine não derruba sessão de quem foi desativado ou trocou a senha."""
    aceitar_nomes_antigos()
    AdiantiApplicationConfig.start(_AQUI / "app" / "config" / "application.toml")
    AdiantiApplicationLoader.set_root(_AQUI / "app")
    ligar_rotas()
    globais.registrar_tudo()
    if em_desenvolvimento() and (mudaram := globais.gerar_tipos(_AQUI)):
        _log.info("Tipos do editor em dia: %s", ", ".join(mudaram))
    AdiantiCoreApplication.set_action_verification(ApplicationAuthenticationService.check_action)
    AdiantiCoreApplication.set_session_verification(ApplicationAuthenticationService.check_session)


def ligar_rotas() -> None:
    ligadas = str(AdiantiApplicationConfig.get().get("general", {}).get("friendly_urls")) == "1"
    AdiantiCoreApplication.set_router(AdiantiRouteTranslator.translate if ligadas else None)
