"""Lista fechada de vários, com itens do banco.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from nucleo.widget.form.tmulti_combo import TMultiCombo
from nucleo.widget.wrapper.tdb_select import TDBSelect


class TDBMultiCombo(TDBSelect, TMultiCombo):
    pass
