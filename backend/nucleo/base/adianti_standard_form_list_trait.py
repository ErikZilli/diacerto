"""Formulário e lista na mesma página.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.base.adianti_standard_form_trait import AdiantiStandardFormTrait
from nucleo.base.carga import ExclusaoDaLista
from nucleo.core.permissao import metodo_web


class AdiantiStandardFormListTrait(AdiantiStandardFormTrait, ExclusaoDaLista):
    _manter_tela = False  # a lista precisa ser redesenhada

    @metodo_web
    def on_save(self, param: Any = None) -> Any:
        objeto = super().on_save(param)
        if objeto is not None:
            self.on_reload()
        return objeto

    @metodo_web
    def on_clear(self, param: Any = None) -> None:
        self.form.clear()

    @metodo_web
    def on_edit(self, param: Any = None) -> Any:
        objeto = super().on_edit(param)
        if objeto is not None:
            self.on_reload(param)
        return objeto
