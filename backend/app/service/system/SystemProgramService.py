"""O que existe em `app/` para virar programa, método restrito ou tarefa agendada.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import inspect
from pathlib import Path
from typing import Any

from app.model.admin.SystemPermission import DE_QUEM_ENTROU
from app.model.admin.SystemProgram import SystemProgram
from app.model.apoio import transacao
from nucleo.control import TPage
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.core.excecoes import NucleoError
from nucleo.core.permissao import classe_de_login, classe_publica, metodo_publico
from nucleo.service import AdiantiJob, AdiantiRestService

_APP = Path(__file__).resolve().parents[2]


def _classes(pasta: str, base: type) -> dict[str, type]:
    """Classes de `app/<pasta>` que herdam de `base`, em ordem de nome. O arquivo tem o nome da classe."""
    achadas = {}
    for nome in sorted({arquivo.stem for arquivo in (_APP / pasta).rglob("*.py")}):
        classe = AdiantiApplicationLoader.autoload(nome)
        if classe is not None and issubclass(classe, base):
            achadas[nome] = classe
    return achadas


class SystemProgramService:
    @staticmethod
    def get_programs(just_new_programs: bool = False) -> dict[str, str]:
        """Telas e serviços do REST que podem ser cadastrados. `just_new_programs` tira os já cadastrados
        e os que abrem para qualquer um."""
        telas = _classes("control", TPage)
        abertos = AdiantiApplicationConfig.get().get("rest", {}).get("public_classes") or ()
        telas |= {n: c for n, c in _classes("service", AdiantiRestService).items() if n not in abertos}
        if just_new_programs:
            with transacao("permission"):
                registradas = {str(programa.controller) for programa in SystemProgram.get()}
            livres = registradas | {*DE_QUEM_ENTROU, classe_de_login()}
            telas = {n: c for n, c in telas.items() if n not in livres and not classe_publica(n)}
        return {nome: nome for nome in telas}

    @staticmethod
    def get_program_methods(controller: str) -> list[str]:
        """Métodos que o navegador pode chamar, para restringir a um papel."""
        classe: Any = AdiantiApplicationLoader.autoload(controller)
        if classe is None or not issubclass(classe, TPage | AdiantiRestService):
            raise NucleoError(f"Class {controller} not found")
        return [nome for nome in dir(classe) if metodo_publico(classe, nome)]

    @staticmethod
    def get_cron_service_class_entries() -> dict[str, str]:
        """`{"Classe::metodo": "Classe::metodo()"}` das tarefas. A origem lista qualquer método de serviço."""
        entradas = {}
        for nome, classe in _classes("service", AdiantiJob).items():
            for metodo, _ in inspect.getmembers(classe, callable):
                if metodo_publico(classe, metodo):
                    entradas[f"{nome}::{metodo}"] = f"{nome}::{metodo}()"
        return entradas
