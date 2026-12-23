"""Acha as classes da aplicação pelo nome, nas pastas de app/.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import importlib
import sys
import threading
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

PASTAS = ("model", "service", "control", "helpers", "view", "lib")


class AdiantiApplicationLoader:
    _raiz = Path("app")
    _pacote = "app"
    _indice: dict[str, str] = {}
    _carregadas: dict[str, type] = {}
    _trava = threading.RLock()

    @classmethod
    def set_root(cls, path: str | Path, package: str = "") -> None:
        """Pasta da aplicação. Padrão: `app`. Precisa ter nome de pacote Python.

        Dentro de outro pacote, diga o nome completo: `set_root("exemplos/vitrine", "exemplos.vitrine")`. Sem
        ele, a classe achada aqui não seria a mesma do import.
        """
        with cls._trava:
            cls._raiz = Path(path)
            cls._pacote = package or cls._raiz.resolve().name
            cls._indice = {}
            cls._carregadas = {}

    @classmethod
    def get_loaded_classes(cls) -> dict[str, type]:
        return dict(cls._carregadas)

    @classmethod
    def is_loaded_class(cls, class_name: str) -> bool:
        return class_name in cls._carregadas

    @classmethod
    def autoload(cls, class_name: str) -> type | None:
        """Importa e devolve a classe. O arquivo tem o nome dela (`Pessoa.py`), em qualquer subpasta.

        O import passa pelo sistema de pacotes, então a classe achada aqui é a mesma de um
        `from app.model.Pessoa import Pessoa`.
        """
        if not class_name.isidentifier():
            return None
        with cls._trava:
            if class_name in cls._carregadas:
                return cls._carregadas[class_name]
            if class_name not in cls._indice:
                cls._indexar()
            modulo = cls._indice.get(class_name)
            if modulo is None:
                return None
            base = str(cls._raiz.resolve().parents[cls._pacote.count(".")])
            if base not in sys.path:
                sys.path.insert(0, base)
            classe: Any = getattr(importlib.import_module(modulo), class_name, None)
            if not isinstance(classe, type):
                return None
            cls._carregadas[class_name] = classe
            return classe

    @classmethod
    def _indexar(cls) -> None:
        cls._indice = cls._mapear(cls._raiz.resolve(), cls._pacote, PASTAS)

    @staticmethod
    def _mapear(raiz: Path, pacote: str, pastas: Iterable[str]) -> dict[str, str]:
        indice: dict[str, str] = {}
        for nome, modulo in _arquivos(raiz, pacote, pastas):
            indice.setdefault(nome, modulo)
        return indice

    @staticmethod
    def list_classes(path: Path, package: str) -> list[tuple[str, str]]:
        """`(classe, módulo)` dos arquivos com nome de classe, ou seja, que começam com maiúscula."""
        return [par for par in _arquivos(path.resolve(), package, PASTAS) if par[0][0].isupper()]


def _arquivos(raiz: Path, pacote: str, pastas: Iterable[str]) -> Iterator[tuple[str, str]]:
    for pasta in pastas:
        for arquivo in sorted((raiz / pasta).rglob("*.py")):
            partes = (pacote, *arquivo.relative_to(raiz).with_suffix("").parts)
            yield arquivo.stem, ".".join(partes)
