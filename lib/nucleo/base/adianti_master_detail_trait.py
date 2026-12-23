"""Mestre e detalhe: itens editados na sessão e gravados junto com o registro principal.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from nucleo.database.trecord import resolver_classe
from nucleo.registry import TSession
from nucleo.util.chamada import chamar
from nucleo.util.std_class import StdClass


class AdiantiMasterDetailTrait:
    def store_items(
        self,
        model: Any,
        foreign_key: str,
        master_object: Any,
        detail_id: str,
        transformer: Callable[..., Any] | None = None,
    ) -> list[Any]:
        """Grava os itens da sessão e apaga do banco os que saíram dela.

        A chave do item só vale como id se o registro já for deste mestre; as outras são de itens novos.
        A origem adivinha pelo formato da chave.
        """
        modelo = resolver_classe(model)
        id_mestre = master_object.get_primary_key_value()
        prefixo = f"{detail_id}_"
        chave_primaria = modelo.get_primary_key()
        do_mestre = modelo.where(foreign_key, "=", id_mestre).load()
        existentes = {str(o.get_primary_key_value()): o.get_primary_key_value() for o in do_mestre}
        gravados: list[Any] = []
        for chave, item in (TSession.get_value(f"{detail_id}_items") or {}).items():
            objeto = modelo()
            objeto.from_array({nome.removeprefix(prefixo): valor for nome, valor in dict(item).items()})
            setattr(objeto, chave_primaria, existentes.get(str(chave)))
            setattr(objeto, foreign_key, id_mestre)
            if transformer is not None:
                chamar(transformer, master_object, objeto)
            objeto.store()
            gravados.append(objeto)
        ficaram = {str(objeto.get_primary_key_value()) for objeto in gravados}
        sairam = [id_ for texto, id_ in existentes.items() if texto not in ficaram]
        if sairam:
            modelo.where(foreign_key, "=", id_mestre).where(chave_primaria, "in", sairam).delete()
        return gravados

    def load_items(
        self,
        model: Any,
        foreign_key: str,
        master_object: Any,
        detail_id: str,
        transformer: Callable[..., Any] | None = None,
    ) -> list[Any]:
        """Lê os itens do mestre para a sessão, com o nome de cada campo começando por `detail_id`."""
        modelo = resolver_classe(model)
        objetos = modelo.where(foreign_key, "=", master_object.get_primary_key_value()).load()
        itens: dict[Any, dict[str, Any]] = {}
        for objeto in objetos:
            campos = StdClass({f"{detail_id}_{nome}": valor for nome, valor in objeto.to_array().items()})
            if transformer is not None:
                chamar(transformer, master_object, objeto, campos)
            itens[objeto.get_primary_key_value()] = dict(iter(campos))
        TSession.set_value(f"{detail_id}_items", itens)
        return objetos
