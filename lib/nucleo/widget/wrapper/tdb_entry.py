"""Campo de texto com sugestões do banco.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.database import TCriteria
from nucleo.widget.form.tentry import TEntry
from nucleo.widget.wrapper.adianti_database_widget_trait import AdiantiDatabaseWidgetTrait, exigir


class TDBEntry(AdiantiDatabaseWidgetTrait, TEntry):
    _confere_chave = False  # o texto é livre: o banco só sugere

    def __init__(
        self,
        name: str,
        database: str,
        model: Any,
        value: str,
        order_column: str | None = None,
        criteria: TCriteria | None = None,
    ) -> None:
        super().__init__(name)
        exigir("TDBEntry", database=database, model=model, value=value)
        self._min_length = 1
        self._service = "AdiantiAutocompleteService"
        self._busca: dict[str, Any] = {
            "database": database,
            "model": model,
            "column": value.strip(),
            "order_column": order_column,
            "mask": f"{{{value.strip()}}}",
            "criteria": criteria,
            "operator": None,
        }

    def set_display_mask(self, mask: str) -> None:
        """Texto da sugestão: `"{nome} ({uf})"`."""
        self._busca["mask"] = mask

    def set_service(self, service: str) -> None:
        """Outra classe com `on_search` estático. Recebe `signed` e `value`."""
        self._service = service

    def set_operator(self, operator: str) -> None:
        self._busca["operator"] = operator

    def _props(self) -> dict[str, Any]:
        from nucleo.service import AdiantiAutocompleteService

        assinado = AdiantiAutocompleteService.assinar(**self._busca)
        return {**super()._props(), "completion_service": acao_de_servico(self._service, assinado)}


def acao_de_servico(classe: str, assinado: str) -> dict[str, Any]:
    return {"class": classe, "method": "on_search", "params": {"signed": assinado}, "static": True}
