"""Página com busca, datagrid e paginação.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from typing import Any

from nucleo.base.adianti_standard_list_trait import AdiantiStandardListTrait
from nucleo.control.tpage import TPage


class TStandardList(AdiantiStandardListTrait, TPage):
    form: Any = None
    datagrid: Any = None
    page_navigation: Any = None
