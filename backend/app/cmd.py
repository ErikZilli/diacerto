"""Executa uma classe pela linha de comando, sem checar permissão. Rodar na pasta backend:

python -m app.cmd "class=SystemScheduleService&method=run"

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import sys
from urllib.parse import parse_qsl

from app.partida import iniciar
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.contexto import escopo_requisicao


def main(argumentos: list[str]) -> int:
    params = dict(parse_qsl("&".join(argumentos), keep_blank_values=True))
    if not params.get("class") or not params.get("method"):
        print(__doc__)
        return 2
    iniciar()
    try:
        with escopo_requisicao(params):
            resposta = AdiantiCoreApplication.execute(params["class"], params["method"], params, "cli")
    except Exception as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    if resposta is not None:
        print(resposta)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
