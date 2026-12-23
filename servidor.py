"""Servidor do template. Rodar: python -m uvicorn servidor:app --port 8019 --no-proxy-headers

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from app.lib.casca import casca
from app.lib.util.registro_de_erros import ligar
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService
from app.service.auth.SystemPasswordService import SystemPasswordService
from nucleo.engine import criar_app
from partida import iniciar

iniciar()
ligar()
SystemPasswordService.void_links_if_disabled()
SystemPasswordService.warn_default_accounts()
app = criar_app(casca, autenticar_rest=ApplicationAuthenticationService.from_token)
