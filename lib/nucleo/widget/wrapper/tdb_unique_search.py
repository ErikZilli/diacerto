"""Um registro escolhido por busca no banco.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from nucleo.widget.form.tunique_search import TUniqueSearch
from nucleo.widget.wrapper.tdb_multi_search import TDBMultiSearch


class TDBUniqueSearch(TDBMultiSearch, TUniqueSearch):
    pass
