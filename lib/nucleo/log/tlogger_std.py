"""Log na saída padrão.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from nucleo.core.relogio import agora_texto
from nucleo.log.tlogger import TLogger


class TLoggerSTD(TLogger):
    def write(self, message: str) -> None:
        print(f"Debug: {agora_texto()} - {message}")
