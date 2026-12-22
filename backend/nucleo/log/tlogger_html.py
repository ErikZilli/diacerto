"""Log em arquivo HTML. A mensagem é escapada (a origem grava crua).

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from html import escape

from nucleo.core.relogio import agora_texto
from nucleo.log.tlogger import TLogger


class TLoggerHTML(TLogger):
    def write(self, message: str) -> None:
        self._acrescentar(
            f"<p>\n   <b>Debug</b>: \n   <b>{agora_texto()}</b> - \n   <i>{escape(message)}</i> <br>\n</p>\n"
        )
