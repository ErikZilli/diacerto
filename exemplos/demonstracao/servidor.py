"""Servidor da demonstração. A pasta vem em PYLAR_DEMO_PASTA, já preparada pelo `__main__.py` daqui."""

from __future__ import annotations

import os
from pathlib import Path

from app.lib.casca import casca
from app.lib.util.registro_de_erros import ligar as ligar_registro
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService
from app.service.auth.SystemPasswordService import SystemPasswordService
from exemplos.demonstracao.ambiente import ligar, ligar_log_de_sql
from nucleo.engine import criar_app
from partida import aceitar_nomes_antigos

aceitar_nomes_antigos()
ligar(Path(os.environ["PYLAR_DEMO_PASTA"]))
ligar_log_de_sql()
ligar_registro()
SystemPasswordService.warn_default_accounts()
app = criar_app(casca, autenticar_rest=ApplicationAuthenticationService.from_token)
