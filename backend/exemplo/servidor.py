"""Servidor do exemplo. Rodar: python -m uvicorn exemplo.servidor:app --port 8000"""

from __future__ import annotations

from pathlib import Path

from exemplo.casca import casca
from exemplo.dados import preparar
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.engine import criar_app

_AQUI = Path(__file__).resolve().parent


AdiantiApplicationConfig.start(_AQUI / "config" / "application.toml")
AdiantiApplicationLoader.set_root(_AQUI)
preparar()
app = criar_app(casca)
