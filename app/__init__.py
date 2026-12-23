"""A aplicação. Toda classe daqui e do Núcleo existe em qualquer arquivo de `app/`, sem import.

Classe nova entra sozinha: basta o arquivo ter o nome dela. `_AVULSOS` é para o que foge disso.
"""

from pathlib import Path

from nucleo.core import globais

_AVULSOS = {
    "AuthEvent": "app.service.log.SystemAuthLogService",
    "SystemStandardList": "app.lib.control.lista",
    "_t": "app.lib.util.ApplicationTranslator",
}

globais.ligar(Path(__file__).resolve().parent, __name__, _AVULSOS)
