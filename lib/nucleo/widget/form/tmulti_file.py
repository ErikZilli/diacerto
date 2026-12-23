"""Envio de vários arquivos.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.widget.form.tfile import CampoDeArquivo, guardado, recebido


class TMultiFile(CampoDeArquivo):
    def set_value(self, value: Any) -> None:
        """`{id: caminho}`, uma lista de caminhos ou uma lista no formato do contrato."""
        if isinstance(value, Mapping):
            campos = [guardado(caminho, id_) for id_, caminho in value.items()]
        else:
            campos = [guardado(item) for item in value or ()]
        super().set_value([campo for campo in campos if campo])

    def get_post_data(self) -> Any:
        valor = super().get_post_data()
        if valor == "":
            return valor
        if not isinstance(valor, list):
            raise NucleoError(AdiantiCoreTranslator.translate("Invalid request"))
        return [item for item in map(recebido, valor) if item]

    def _props(self) -> dict[str, Any]:
        return {**super()._props(), "value": self._value or []}
