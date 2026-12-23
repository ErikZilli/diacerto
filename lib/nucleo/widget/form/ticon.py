"""Escolha de ícone. A lista de ícones fica no React.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.util.std_class import to_text
from nucleo.widget.form.campos_com_acao import CampoComTroca


class TIcon(CampoComTroca):
    def _props(self) -> dict[str, Any]:
        """A origem grava `fas fa-user`. O contrato usa `fas:user`."""
        return {**super()._props(), "value": to_text(self._value).replace(" fa-", ":", 1)}
