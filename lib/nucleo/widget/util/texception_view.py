"""Erro com a lista de chamadas. A lista só sai em modo debug, e nunca com valor de argumento.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.widget.base.telement import TElement


class TExceptionView(TElement):
    def __init__(self, exception: BaseException) -> None:
        super().__init__("div")
        self._exception = exception

    def _props(self) -> dict[str, Any]:
        """Fora do modo debug, erro inesperado vira uma mensagem comum com o código da requisição."""
        erro = self._exception if isinstance(self._exception, Exception) else Exception(str(self._exception))
        mostrar = AdiantiCoreApplication.get_debug_mode()
        return {
            "message": AdiantiCoreApplication._texto_do_erro(erro),
            "trace": _chamadas(self._exception) if mostrar else None,
        }


def _chamadas(erro: BaseException) -> list[dict[str, Any]]:
    """Da mais recente para a mais antiga, como na origem."""
    chamadas = []
    passo = erro.__traceback__
    while passo:
        codigo = passo.tb_frame.f_code
        arquivo = Path(codigo.co_filename)
        if arquivo.is_relative_to(Path.cwd()):
            arquivo = arquivo.relative_to(Path.cwd())
        chamadas.append({"file": arquivo.as_posix(), "line": passo.tb_lineno, "call": codigo.co_qualname})
        passo = passo.tb_next
    return chamadas[::-1]
