"""Arquivo com os avisos e erros do servidor, que a tela de log de erros mostra.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import logging
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path

from nucleo.core import AdiantiApplicationConfig

_NOME = "erros do template"
_ENTRADA = re.compile(r"\[(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}:\d{2})[^\]]*\] (\w+) (.*)", re.DOTALL)
_LIDO = 256 * 1024


def arquivo() -> Path:
    return Path(AdiantiApplicationConfig.get().get("general", {}).get("error_log") or "tmp/erros.log")


def ligar() -> None:
    """Guarda do aviso para cima, em até 4 arquivos de 2 MB. Chamar de novo não repete as linhas."""
    destino = arquivo()
    destino.parent.mkdir(parents=True, exist_ok=True)
    escritor = RotatingFileHandler(destino, maxBytes=2_000_000, backupCount=3, encoding="utf-8", delay=True)
    escritor.set_name(_NOME)
    escritor.setLevel(logging.WARNING)
    escritor.setFormatter(logging.Formatter("[%(asctime)s] %(levelname)s %(name)s: %(message)s"))
    for nome in ("", "uvicorn"):  # o uvicorn não repassa o que registra
        registro = logging.getLogger(nome)
        for antigo in [a for a in registro.handlers if a.get_name() == _NOME]:
            registro.removeHandler(antigo)
            antigo.close()
        registro.addHandler(escritor)


def ultimos(quantos: int = 200) -> list[dict[str, str]]:
    """Do mais novo para o mais antigo. O rastro de uma exceção fica junto da mensagem dela."""
    try:
        with arquivo().open("rb") as aberto:
            aberto.seek(max(0, aberto.seek(0, 2) - _LIDO))
            texto = aberto.read().decode("utf-8", "replace")
    except FileNotFoundError:
        return []
    achados = [_ENTRADA.match(parte) for parte in re.split(r"^(?=\[\d{4}-)", texto, flags=re.MULTILINE)]
    return [
        {"date": a[1], "time": a[2], "type": a[3], "message": a[4].rstrip()} for a in reversed(achados) if a
    ][:quantos]
