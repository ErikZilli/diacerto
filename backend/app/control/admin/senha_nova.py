"""Os dois campos de senha nova, usados por mais de uma tela.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from app.lib.util.ApplicationTranslator import _t
from nucleo.validator import TRequiredValidator
from nucleo.widget.form import TModalForm, TPassword


def pedir_senha_nova(form: TModalForm, primeira: str = "password1", segunda: str = "password2") -> None:
    for nome, rotulo in ((primeira, _t("New password")), (segunda, _t("Password confirmation"))):
        campo = TPassword(nome)
        campo.disable_auto_complete()
        campo.set_size("100%")
        campo.add_validation(rotulo, TRequiredValidator())
        form.add_row_field(rotulo, campo, True)
