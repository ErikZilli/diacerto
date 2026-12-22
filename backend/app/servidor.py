"""Servidor do template. Rodar: python -m uvicorn app.servidor:app --port 8019

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from app.casca import casca
from app.partida import iniciar
from nucleo.engine import criar_app

iniciar()
app = criar_app(casca)
