"""Servidor da vitrine. Rodar:

python -m uvicorn exemplos.vitrine.servidor:app --port 8017 --no-proxy-headers
"""

from __future__ import annotations

import secrets
from pathlib import Path

from exemplos.vitrine.casca import casca
from exemplos.vitrine.dados import preparar
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.engine import criar_app

_AQUI = Path(__file__).resolve().parent


AdiantiApplicationConfig.start(_AQUI / "config" / "application.toml")
# Assina as buscas e os envios. Aqui muda a cada partida: tela aberta antes precisa ser recarregada.
AdiantiApplicationConfig.get()["general"]["seed"] = secrets.token_hex(32)
AdiantiApplicationLoader.set_root(_AQUI, "exemplos.vitrine")
preparar()
app = criar_app(casca)
