"""Caminho das chamadas que levaram a uma gravação, para os registros de log."""

from __future__ import annotations

import traceback
from pathlib import Path

from nucleo.widget.base import TElement

_BASE = Path(__file__).resolve().parents[3]


def rastro_atual() -> str:
    """Uma linha por chamada, da mais recente para a mais antiga, só com arquivos deste projeto."""
    linhas: list[str] = []
    for quadro in reversed(traceback.extract_stack()[:-1]):
        arquivo = Path(quadro.filename)
        if arquivo.is_relative_to(_BASE) and "site-packages" not in arquivo.parts:
            caminho = arquivo.relative_to(_BASE).as_posix()
            linhas.append(f"#{len(linhas)} {caminho}({quadro.lineno}): {quadro.name}")
    return "\n".join(linhas)


def rastro_formatado(texto: str | None) -> TElement:
    """Destaca as linhas que são de páginas da aplicação."""
    bloco = TElement("div")
    for linha in (texto or "").splitlines():
        da_pagina = "app/control" in linha
        bloco.add(TElement.tag("b", linha, {"class": "red"}) if da_pagina else linha, TElement("br"))
    return bloco
