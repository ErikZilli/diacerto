"""Base dos registradores de log.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from pathlib import Path

from nucleo.log.adianti_logger_interface import AdiantiLoggerInterface


class TLogger(AdiantiLoggerInterface):
    def __init__(self, filename: str | Path | None = None) -> None:
        """Com arquivo, começa com ele vazio, como na origem."""
        self.filename = Path(filename) if filename else None
        if self.filename:
            self.filename.write_text("", "utf-8")

    def _acrescentar(self, texto: str) -> None:
        if self.filename is None:
            raise ValueError(f"{type(self).__name__} precisa do nome do arquivo")
        with self.filename.open("a", encoding="utf-8", newline="\n") as arquivo:
            arquivo.write(texto)
