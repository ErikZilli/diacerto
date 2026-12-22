"""Onde as sessões ficam guardadas no servidor (SessionHandlerInterface do PHP)."""

from __future__ import annotations

import copy
import json
import os
import re
import tempfile
import threading
from pathlib import Path
from typing import Any, Protocol

_ID_VALIDO = re.compile(r"[A-Za-z0-9_-]{20,128}")


class SessionHandler(Protocol):
    def read(self, session_id: str) -> dict[str, Any] | None: ...

    def write(self, session_id: str, data: dict[str, Any]) -> None: ...

    def destroy(self, session_id: str) -> None: ...


class MemorySessionHandler:
    """Sessões na memória do processo. Serve para desenvolvimento e teste."""

    def __init__(self) -> None:
        self._dados: dict[str, dict[str, Any]] = {}
        self._trava = threading.Lock()

    def read(self, session_id: str) -> dict[str, Any] | None:
        with self._trava:
            return copy.deepcopy(self._dados.get(session_id))

    def write(self, session_id: str, data: dict[str, Any]) -> None:
        with self._trava:
            self._dados[session_id] = copy.deepcopy(data)

    def destroy(self, session_id: str) -> None:
        with self._trava:
            self._dados.pop(session_id, None)


class FileSessionHandler:
    """Uma sessão por arquivo JSON, como o session_save_path. O valor precisa caber em JSON."""

    def __init__(self, path: str | Path) -> None:
        self._pasta = Path(path)
        self._pasta.mkdir(parents=True, exist_ok=True)

    def _arquivo(self, session_id: str) -> Path:
        if not _ID_VALIDO.fullmatch(session_id):
            raise ValueError("Identificador de sessão inválido")
        return self._pasta / f"sess_{session_id}.json"

    def read(self, session_id: str) -> dict[str, Any] | None:
        try:
            dados = json.loads(self._arquivo(session_id).read_text("utf-8"))
        except (FileNotFoundError, ValueError):
            return None
        return dados if isinstance(dados, dict) else None

    def write(self, session_id: str, data: dict[str, Any]) -> None:
        destino = self._arquivo(session_id)
        conteudo = json.dumps(data, ensure_ascii=False)
        # grava ao lado e troca, para ninguém ler um arquivo pela metade
        descritor, temporario = tempfile.mkstemp(dir=self._pasta)
        with os.fdopen(descritor, "w", encoding="utf-8") as arquivo:
            arquivo.write(conteudo)
        os.replace(temporario, destino)

    def destroy(self, session_id: str) -> None:
        self._arquivo(session_id).unlink(missing_ok=True)
