"""Configuração da aplicação, lida de app/config/application.toml.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import logging
import tomllib
from collections.abc import Mapping
from importlib.util import find_spec
from pathlib import Path
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.adianti_helpers import AdiantiHelpers
from nucleo.core.ambiente import expandir_ambiente
from nucleo.core.excecoes import NucleoError
from nucleo.core.relogio import definir_fuso
from nucleo.util.adianti_string_conversion import AdiantiStringConversion


class AdiantiApplicationConfig:
    _config: dict[str, Any] = {}

    @classmethod
    def start(cls, path: str | Path = "app/config/application.toml") -> None:
        """Lê o arquivo e aplica fuso, idioma e modo debug. Chamar uma vez, na partida."""
        cls.validate_extensions()
        arquivo = Path(path)
        if not arquivo.is_file():
            raise NucleoError(f"{AdiantiCoreTranslator.translate('File not found')}: {arquivo}")
        cls.load(expandir_ambiente(tomllib.loads(arquivo.read_text("utf-8"))))
        geral = cls._config.get("general", {})
        if geral.get("timezone"):
            definir_fuso(geral["timezone"])
        AdiantiCoreTranslator.set_default_language(geral.get("language"))
        cls.apply()
        AdiantiHelpers.register()

    @staticmethod
    def validate_extensions() -> None:
        """Confere os pacotes obrigatórios (as extensões do PHP)."""
        for pacote in ("psycopg", "sqlite3"):
            if find_spec(pacote) is None:
                raise NucleoError(AdiantiCoreTranslator.translate("Extension not found: ^1", pacote))

    @classmethod
    def load(cls, config: Mapping[str, Any]) -> None:
        cls._config = dict(config)

    @classmethod
    def apply(cls) -> None:
        logging.getLogger("nucleo").setLevel(logging.DEBUG if cls.is_debug() else logging.INFO)

    @classmethod
    def get(cls) -> dict[str, Any]:
        return cls._config

    @classmethod
    def is_debug(cls) -> bool:
        return str(cls._config.get("general", {}).get("debug", "")).lower() in ("1", "true")

    @classmethod
    def get_application_name(cls) -> str:
        """Constante APPLICATION_NAME da origem: separa sessão e cache de cada aplicação."""
        return AdiantiStringConversion.slug(cls._config.get("general", {}).get("application", ""), "")
