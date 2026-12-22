"""Log em arquivo XML. A mensagem é escapada: um "<" do SQL quebraria o XML da origem.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from xml.sax.saxutils import escape

from nucleo.core.relogio import agora_texto
from nucleo.log.tlogger import TLogger


class TLoggerXML(TLogger):
    def write(self, message: str) -> None:
        self._acrescentar(
            "<log>\n"
            "   <level>Debug</level>\n"
            f"   <time>{agora_texto()}</time>\n"
            f"   <message>{escape(message)}</message>\n"
            "</log>\n"
        )
