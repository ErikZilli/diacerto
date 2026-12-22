"""Acha uma classe pelo nome: primeiro no framework, depois na aplicação.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import importlib

from nucleo.core.adianti_application_loader import AdiantiApplicationLoader
from nucleo.core.adianti_class_map import AdiantiClassMap


class AdiantiCoreLoader:
    _class_map: dict[str, str] = {}

    @classmethod
    def load_class_map(cls) -> None:
        mapa = AdiantiClassMap.get_map()
        for antigo, novo in AdiantiClassMap.get_aliases().items():
            mapa[antigo] = mapa[novo]
        cls._class_map = mapa

    @classmethod
    def set_class_path(cls, class_name: str, path: str) -> None:
        """`path` no formato `pacote.modulo:Classe`."""
        if not cls._class_map:
            cls.load_class_map()
        cls._class_map[class_name] = path

    @classmethod
    def autoload(cls, class_name: str) -> type | None:
        return cls.legacy_autoload(class_name) or AdiantiApplicationLoader.autoload(class_name)

    @classmethod
    def legacy_autoload(cls, class_name: str) -> type | None:
        """Só as classes do mapa do framework."""
        if not cls._class_map:
            cls.load_class_map()
        caminho = cls._class_map.get(class_name)
        if caminho is None:
            return None
        modulo, _, classe = caminho.partition(":")
        return getattr(importlib.import_module(modulo), classe)
