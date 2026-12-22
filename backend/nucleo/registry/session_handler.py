"""Onde as sessões ficam guardadas no servidor (SessionHandlerInterface do PHP)."""

from __future__ import annotations

import os
import re
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Protocol

from nucleo.registry.codec import codificar, decodificar

_ID_VALIDO = re.compile(r"[A-Za-z0-9_-]{20,128}")
OITO_HORAS = 8 * 3600


class SessionHandler(Protocol):
    def read(self, session_id: str) -> dict[str, Any] | None: ...

    def write(self, session_id: str, data: dict[str, Any]) -> None: ...

    def destroy(self, session_id: str) -> None: ...

    def gc(self) -> None:
        """Apaga as sessões vencidas."""


class MemorySessionHandler:
    """Sessões na memória do processo. Serve para desenvolvimento e teste."""

    def __init__(self, max_idle: int = OITO_HORAS) -> None:
        self._dados: dict[str, tuple[float, str]] = {}
        self._trava = threading.Lock()
        self._max_idle = max_idle

    def read(self, session_id: str) -> dict[str, Any] | None:
        with self._trava:
            quando, texto = self._dados.get(session_id, (0.0, ""))
        return decodificar(texto) if texto and time.time() - quando <= self._max_idle else None

    def write(self, session_id: str, data: dict[str, Any]) -> None:
        texto = codificar(data)
        with self._trava:
            self._dados[session_id] = (time.time(), texto)

    def destroy(self, session_id: str) -> None:
        with self._trava:
            self._dados.pop(session_id, None)

    def gc(self) -> None:
        limite = time.time() - self._max_idle
        with self._trava:
            for chave in [c for c, (quando, _) in self._dados.items() if quando < limite]:
                del self._dados[chave]


class FileSessionHandler:
    """Uma sessão por arquivo JSON, como o session_save_path. Vence após `max_idle` segundos sem uso."""

    def __init__(self, path: str | Path, max_idle: int = OITO_HORAS) -> None:
        self._pasta = Path(path)
        self._pasta.mkdir(parents=True, exist_ok=True)
        self._max_idle = max_idle

    def _arquivo(self, session_id: str) -> Path:
        if not _ID_VALIDO.fullmatch(session_id):
            raise ValueError("Identificador de sessão inválido")
        return self._pasta / f"sess_{session_id}.json"

    def read(self, session_id: str) -> dict[str, Any] | None:
        arquivo = self._arquivo(session_id)
        try:
            if time.time() - arquivo.stat().st_mtime > self._max_idle:
                return None
            dados = decodificar(arquivo.read_text("utf-8"))
        except (FileNotFoundError, ValueError):
            return None
        return dados if isinstance(dados, dict) else None

    def write(self, session_id: str, data: dict[str, Any]) -> None:
        destino = self._arquivo(session_id)
        conteudo = codificar(data)
        # grava ao lado e troca, para ninguém ler um arquivo pela metade
        descritor, temporario = tempfile.mkstemp(dir=self._pasta)
        with os.fdopen(descritor, "w", encoding="utf-8") as arquivo:
            arquivo.write(conteudo)
        os.replace(temporario, destino)

    def destroy(self, session_id: str) -> None:
        self._arquivo(session_id).unlink(missing_ok=True)

    def gc(self) -> None:
        limite = time.time() - self._max_idle
        for arquivo in self._pasta.glob("sess_*.json"):
            try:
                if arquivo.stat().st_mtime < limite:
                    arquivo.unlink(missing_ok=True)
            except OSError:
                continue  # outro processo mexeu no arquivo agora: fica para a próxima
