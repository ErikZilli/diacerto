"""Sugestões de texto para o TEntry enquanto a pessoa digita.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from nucleo.core.assinatura import abrir, assinar
from nucleo.core.contexto import devolver_dados
from nucleo.core.permissao import metodo_web
from nucleo.database import TCriteria
from nucleo.service.busca import colunas_de, filtro_de_texto, nome_do_modelo, procurar
from nucleo.util.std_class import to_text

_NOME = "AdiantiAutocompleteService"


class AdiantiAutocompleteService:
    @staticmethod
    def assinar(
        database: str,
        model: Any,
        column: str,
        order_column: str | None = None,
        mask: str | None = None,
        criteria: TCriteria | None = None,
        operator: str | None = None,
    ) -> str:
        """`params.signed` do serviço. Sem `operator`, procura em qualquer parte do texto."""
        regra = {
            "database": database,
            "model": nome_do_modelo(model),
            "column": column,
            "order": order_column,
            "mask": mask,
            "criteria": criteria,
            "operator": operator,
        }
        return assinar(regra, _NOME, "on_search")

    @staticmethod
    @metodo_web
    def on_search(param: Mapping[str, Any]) -> list[str]:
        """Recebe `signed` e `value`. Devolve os textos em `data`, sem repetir."""
        regra = abrir(param.get("signed"), _NOME, "on_search")
        valor = to_text(param.get("value")).strip()
        textos: list[str] = []
        if valor:
            colunas = colunas_de(regra["column"])
            achados = procurar(
                regra, lambda _: [filtro_de_texto(c, regra["operator"], valor) for c in colunas]
            )
            textos = list(dict.fromkeys(texto for _, texto in achados if texto))
        devolver_dados(textos)
        return textos
