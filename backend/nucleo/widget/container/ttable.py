"""Tabela montada linha a linha.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.widget.base.telement import TElement
from nucleo.widget.container.ttable_row import TTableRow

_SECOES = ("thead", "tbody", "tfoot")


class TTable(TElement):
    def __init__(self) -> None:
        super().__init__("table")
        self._section = "tbody"

    @classmethod
    def create(cls, properties: Mapping[str, Any]) -> TTable:
        tabela = cls()
        tabela.set_properties(properties)
        return tabela

    def add_section(self, type: str) -> None:
        """As próximas linhas entram em `thead`, `tbody` ou `tfoot`."""
        if type not in _SECOES:
            mensagem = "Invalid parameter (^1) in ^2"
            raise NucleoError(AdiantiCoreTranslator.translate(mensagem, type, "TTable.add_section"))
        self._section = type

    def add_row(self) -> TTableRow:
        linha = TTableRow(self._section)
        self.add(linha)
        return linha

    def add_row_set(self, *cells: Any) -> TTableRow:
        """Uma célula por argumento. Lista vira uma célula com vários componentes."""
        linha = self.add_row()
        for celula in cells:
            if isinstance(celula, list | tuple):
                linha.add_multi_cell(*celula)
            else:
                linha.add_cell(celula)
        return linha

    @classmethod
    def from_data(
        cls,
        array_data: Sequence[Mapping[str, Any]],
        table_properties: Mapping[str, Any] | None = None,
        header_properties: Mapping[str, Any] | None = None,
        body_properties: Mapping[str, Any] | None = None,
    ) -> TTable:
        """Tabela de uma lista de dicionários. As colunas são as chaves do primeiro."""
        tabela = cls.create(table_properties or {})
        colunas = list(array_data[0]) if array_data else []
        tabela.add_section("thead")
        for celula in tabela.add_row_set(*colunas).get_children():
            celula.set_properties(header_properties or {})
        tabela.add_section("tbody")
        for i, dados in enumerate(array_data):
            valores = [dados.get(coluna) for coluna in colunas]
            linha = tabela.add_row_set(*("" if valor is None else valor for valor in valores))
            linha.set_property("class", "even" if i % 2 else "odd")
            for celula in linha.get_children():
                celula.set_properties(body_properties or {})
        return tabela

    def _props(self) -> dict[str, Any]:
        return {nome: self.get_property(nome) for nome in ("width", "border", "class")}
