"""Cadastro de papel.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.cadastro import CadastroDoTemplate, codigo, texto
from app.lib.util.ApplicationTranslator import _t
from nucleo.widget.form import TLabel


class SystemRoleForm(CadastroDoTemplate):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar("SystemRole", "SystemRoleList", _t("Role"))
        self.form.add_fields([TLabel("Id")], [codigo()])
        self.form.add_fields([TLabel(_t("Name"))], [texto("name", _t("Name"), True)])
        self.form.add_fields([TLabel(_t("Custom code"))], [texto("custom_code", _t("Custom code"))])
        self._botoes()
