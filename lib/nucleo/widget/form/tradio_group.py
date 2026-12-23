"""Grupo de opções em que só uma vale.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from nucleo.widget.form.campos_com_acao import CampoBooleano
from nucleo.widget.form.grupo_de_opcoes import GrupoDeOpcoes


class TRadioGroup(CampoBooleano, GrupoDeOpcoes):
    def set_boolean_mode(self) -> None:
        super().set_boolean_mode()
        self.set_layout("horizontal")
        self.set_use_button()
