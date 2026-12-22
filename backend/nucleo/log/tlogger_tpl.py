"""Log na própria página, pelo a_dump.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from nucleo.core.adianti_helpers import a_dump
from nucleo.log.tlogger import TLogger


class TLoggerTPL(TLogger):
    def write(self, message: str) -> None:
        a_dump(message)
