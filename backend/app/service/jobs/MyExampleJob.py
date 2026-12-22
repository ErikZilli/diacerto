"""Modelo de tarefa agendada: conta os usuários ativos.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.model.admin.SystemUser import SystemUser
from app.model.apoio import onde
from nucleo.database import TTransaction
from nucleo.service import AdiantiJob


class MyExampleJob(AdiantiJob):
    @classmethod
    def run(cls, param: Any = None) -> int:
        with TTransaction.open("permission"):
            return onde(SystemUser, active="Y").count()
