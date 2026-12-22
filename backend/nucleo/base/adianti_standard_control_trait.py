"""Banco e modelo usados pelas páginas prontas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.core.adianti_core_loader import AdiantiCoreLoader
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.database import TCriteria, TFilter, TRecord, TRepository

_t = AdiantiCoreTranslator.translate


class AdiantiStandardControlTrait:
    database: str | None = None
    active_record: type[TRecord] | None = None
    _criteria: TCriteria | None = None

    def set_database(self, database: str) -> None:
        self.database = database

    def set_active_record(self, active_record: type[TRecord] | str) -> None:
        """Classe ou nome dela."""
        if isinstance(active_record, str):
            nome = active_record
            classe = AdiantiCoreLoader.autoload(nome)
            if classe is None:
                mensagem = (
                    "The class ^1 was not found. Check the class name or the file name. They must match"
                )
                raise NucleoError(_t(mensagem, nome))
        else:
            classe, nome = active_record, active_record.__name__
        if not issubclass(classe, TRecord):
            mensagem = (
                "The class ^1 was not accepted as argument. "
                "The class informed as parameter must be subclass of ^2."
            )
            raise NucleoError(_t(mensagem, nome, "TRecord"))
        self.active_record = classe

    def set_criteria(self, criteria: TCriteria) -> None:
        """Registros que a página alcança: vale para listar, abrir, gravar e excluir.

        É de cada página. Para separar por unidade ou dono em todo lugar, use PREFILTERS no modelo.
        """
        self._criteria = criteria

    def _conferir_criterio(self, modelo: type[Any], chave: Any) -> None:
        """A chave vem do navegador: registro fora do critério responde como se não existisse."""
        if self._criteria is None:
            return
        da_pagina = self._criteria.clone()
        da_pagina.reset_properties()
        criterio = TCriteria()
        criterio.add(TFilter(modelo.get_primary_key(), "=", chave, literal=True))
        criterio.add(da_pagina)
        if not TRepository(modelo).count(criterio):
            raise NucleoError(_t("Object ^1 not found in ^2", chave, modelo.get_entity()))

    def _definicoes(self) -> tuple[str, type[Any]]:
        """Banco e modelo, ou erro dizendo qual faltou."""
        for valor, nome, metodo in (
            (self.database, _t("Database"), "set_database()"),
            (self.active_record, "Active Record", "set_active_record()"),
        ):
            if not valor:
                mensagem = "^1 was not defined. You must call ^2 in ^3"
                raise NucleoError(_t(mensagem, nome, metodo, _t("Constructor")))
        assert self.database is not None and self.active_record is not None
        return self.database, self.active_record


def exigir_chave(param: Any) -> Any:
    """`key` da requisição. Sem ela o TRecord nasceria vazio e gravar criaria um registro novo."""
    chave = (param or {}).get("key")
    if chave in (None, ""):
        raise NucleoError(_t("Invalid parameter (^1) in ^2", "key", "param"))
    return chave
