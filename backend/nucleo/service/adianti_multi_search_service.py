"""Busca remota do TMultiSearch e do TUniqueSearch.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.assinatura import abrir, assinar
from nucleo.core.contexto import devolver_dados
from nucleo.core.excecoes import NucleoError
from nucleo.core.permissao import metodo_web
from nucleo.database import TCriteria, TFilter
from nucleo.database.trecord import TRecord
from nucleo.service.busca import LIMITE, colunas_de, filtro_de_texto, nome_do_modelo, procurar
from nucleo.util.std_class import ler_propriedade, to_text

_NOME = "AdiantiMultiSearchService"
_DIGITOS = 18  # o que cabe em um bigint


class AdiantiMultiSearchService:
    @staticmethod
    def assinar(
        database: str,
        model: Any,
        key: str,
        column: str,
        order_column: str | None = None,
        mask: str | None = None,
        criteria: TCriteria | None = None,
        operator: str | None = None,
        id_search: bool = True,
        id_text_search: bool = False,
        only_id_search: bool = False,
        min_length: int = 1,
        operator_id_search: str = "=",
    ) -> str:
        """`params.signed` do serviço.

        `min_length` é quantas letras a pessoa precisa digitar: com zero, a lista abre sem digitar. `column`
        aceita várias colunas separadas por vírgula. `id_text_search` é para chave em texto.
        """
        regra = {
            "database": database,
            "model": nome_do_modelo(model),
            "key": key,
            "column": column,
            "order": order_column,
            "mask": mask,
            "criteria": criteria,
            "operator": operator,
            "id": id_search or only_id_search,
            "id_text": id_text_search,
            "id_only": only_id_search,
            "id_operator": operator_id_search,
            "min": min_length,
        }
        return assinar(regra, _NOME, "on_search")

    @staticmethod
    @metodo_web
    def on_search(param: Mapping[str, Any]) -> list[list[Any]]:
        """Recebe `signed` e `value`. Devolve `[[chave, rótulo]]` em `data`.

        `value` em lista procura só pelas chaves: serve para buscar os rótulos do que já estava escolhido.
        """
        regra = abrir(param.get("signed"), _NOME, "on_search")
        valor = param.get("value")

        def filtros(modelo: type[TRecord]) -> list[TFilter]:
            if isinstance(valor, list | tuple):
                if len(valor) > LIMITE:
                    raise NucleoError(AdiantiCoreTranslator.translate("Invalid request"))
                chaves = [c for c in (_chave(item, regra, modelo) for item in valor) if c is not None]
                return [TFilter(regra["key"], "in", chaves, literal=True)] if chaves else []
            texto = to_text(valor).strip()
            if len(texto) < max(regra["min"], 1):  # o componente já não procura; aqui vale para todo pedido
                return []
            colunas = [] if regra["id_only"] else colunas_de(regra["column"])
            lista = [filtro_de_texto(coluna, regra["operator"], texto) for coluna in colunas]
            chave = _chave(texto, regra, modelo) if regra["id"] else None
            if chave is not None:
                lista.append(TFilter(regra["key"], regra["id_operator"], chave, literal=True))
            return lista

        vazio = valor in (None, "")
        achados = procurar(regra, filtros, exige_filtro=not (vazio and regra["min"] == 0))
        pares = [(ler_propriedade(objeto, regra["key"]), texto) for objeto, texto in achados]
        linhas = [[chave, texto] for chave, texto in pares if chave is not None and texto]
        devolver_dados(linhas)
        return linhas


def _chave(valor: Any, regra: dict[str, Any], modelo: type[TRecord]) -> Any:
    """Valor para comparar com a chave, ou None se não puder ser uma."""
    texto = to_text(valor).strip() if not isinstance(valor, list | tuple | dict) else ""
    if regra["id_text"]:
        return texto or None
    if str(getattr(modelo, "IDPOLICY", "") or "").startswith("uuid"):
        try:
            return str(UUID(texto))
        except ValueError:
            return None
    return int(texto) if texto.isascii() and texto.isdigit() and len(texto) <= _DIGITOS else None
