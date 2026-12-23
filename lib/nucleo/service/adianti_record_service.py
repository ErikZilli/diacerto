"""Registro por REST: ler, gravar, listar, contar e apagar um modelo.

Filtro, ordem e gravação só aceitam as colunas que o serviço mostra. Na origem dá para filtrar por
qualquer texto, o que deixa adivinhar coluna escondida e injetar SQL.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from typing import Any, ClassVar

from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import BancoError, NaoEncontradoError, NucleoError
from nucleo.core.permissao import abre_por_link, exige_permissao_de, metodo_web
from nucleo.database import TCriteria, TFilter, TRepository, TTransaction
from nucleo.database.trecord import TRecord, resolver_classe
from nucleo.service.adianti_rest_service import AdiantiRestService
from nucleo.util.std_class import is_scalar

_t = AdiantiCoreTranslator.translate
_COMUNS = frozenset(("=", "!=", "<>", "<", ">", "<=", ">=", "like", "not like", "ilike", "not ilike"))
_DE_LISTA = frozenset(("in", "not in"))
_NULOS = frozenset(("is", "is not"))
_MAXIMO_DE_FILTROS = 50
_MAXIMO_DE_VALORES = 1000  # somando as listas de `in`: cada banco tem um máximo por comando
_MAIOR_INTEIRO = 2**63 - 1
_COMPARACAO_IMPOSSIVEL = frozenset(("42883", "42804"))  # não existe este operador para estes tipos
_QUE_ALTERAM = frozenset(("PUT", "PATCH"))
Param = Mapping[str, Any]


class AdiantiRecordService(AdiantiRestService):
    DATABASE: ClassVar[str]
    ACTIVE_RECORD: ClassVar[type[TRecord] | str]
    # Colunas que o serviço mostra e aceita. Sem isto, valem as que o modelo declara
    ATTRIBUTES: ClassVar[Sequence[str] | None] = None
    # Registros por vez em load_all. Quem não manda `limit` recebe até isto; para o resto, use `offset`
    MAX_LIMIT: ClassVar[int] = 1000

    # --- o que cada serviço pode mudar ---

    def get_scope(self) -> TFilter | None:
        """Só os registros deste filtro existem para quem pede: ler, listar, contar, alterar e apagar.

        Sem ele, quem tem o programa alcança a tabela inteira, a não ser que o modelo tenha PREFILTERS. Para
        fechar o serviço, lance PermissaoNegadaError. É chamado em todo pedido, com a transação aberta.
        """
        return None

    def on_create(self, record: TRecord) -> None:
        """Depois de criar, na mesma transação."""

    def on_before_remove(self, record: TRecord) -> None:
        """Antes de apagar cada um, na mesma transação."""

    # --- chamados pelo pedido ---

    @abre_por_link
    def load(self, param: Param) -> dict[str, Any]:
        with TTransaction.open(self.DATABASE):
            return self._mostrar(self._achar(param, False))

    @metodo_web
    def delete(self, param: Param) -> None:
        with TTransaction.open(self.DATABASE):
            self._apagar(self._achar(param))

    @metodo_web
    def store(self, param: Param) -> dict[str, Any]:
        """Grava `data`. PUT e PATCH alteram o registro do `id`, que precisa existir.

        Nos outros métodos HTTP sempre cria, e o `id` recebido é ignorado: quem escolhe é o banco. Se quem
        pede escolhesse, daria para refazer o código de algo excluído e parar a numeração. Chamado pelo
        Python, sem pedido da rede, altera se houver `id`.
        """
        dados = param.get("data") or {}
        if not isinstance(dados, Mapping):
            raise _invalido(dados, "data")
        verbo = _verbo()
        id = param.get("id") or dados.get("id")
        altera = verbo in _QUE_ALTERAM or (not verbo and id not in (None, ""))
        with TTransaction.open(self.DATABASE):
            objeto = self._modelo()()
            chave = objeto.get_primary_key()
            aceitas = self._colunas(objeto)
            campos = {
                k: v for k, v in dados.items() if k not in (chave, "id") and (aceitas is None or k in aceitas)
            }
            if altera:
                campos[chave] = self._achar({"id": id}, False)[chave]
            else:
                self.get_scope()  # quem não pode usar o serviço também não cria
            objeto.from_array(campos)
            objeto.store()
            if not altera:
                self.on_create(objeto)
            if verbo and not AdiantiCoreApplication.pode_executar(type(self).__name__, "load"):
                return {"id": objeto[chave]}
            return self._mostrar(objeto)

    @abre_por_link
    @exige_permissao_de("load")
    def load_all(self, param: Param) -> list[dict[str, Any]]:
        """`offset`, `limit`, `order`, `direction` e `filters` (`[[coluna, operador, valor]]`)."""
        with _filtro_que_o_banco_entende(), TTransaction.open(self.DATABASE):
            objetos = TRepository(self._modelo()).load(self._criterio(param, True), False)
            return [self._mostrar(objeto) for objeto in objetos]

    @exige_permissao_de("delete")
    def delete_all(self, param: Param) -> int:
        """Apaga o que passar nos filtros, até MAX_LIMIT, e devolve quantos foram.

        Um por um, pelo `delete` do modelo: as regras dele valem e o log de alterações diz o que havia. Sem
        filtro é erro: na origem apagaria a tabela inteira.
        """
        with _filtro_que_o_banco_entende(), TTransaction.open(self.DATABASE):
            criterio = self._criterio(param, False)
            if not _filtros(param.get("filters")):  # o critério já pode ter o do serviço
                raise NucleoError(_t("Invalid parameter (^1) in ^2", "filters", "delete_all()"))
            repositorio = TRepository(self._modelo())
            if repositorio.count(criterio) > self.MAX_LIMIT:
                raise NucleoError(_t("The filter reaches more than ^1 records. Narrow it", self.MAX_LIMIT))
            return sum(self._apagar(objeto) for objeto in repositorio.load(criterio))

    @abre_por_link
    @exige_permissao_de("load")
    def count_all(self, param: Param) -> int:
        with _filtro_que_o_banco_entende(), TTransaction.open(self.DATABASE):
            return TRepository(self._modelo()).count(self._criterio(param, False))

    @metodo_web
    def handle(self, param: Param) -> Any:
        """Escolhe pelo método HTTP, e exige a permissão do método escolhido."""
        dados = {k: v for k, v in param.items() if k not in ("class", "method")}
        com_id = dados.get("id") not in (None, "")
        verbo = _verbo()
        metodo = {
            "GET": "load" if com_id else "load_all",
            "POST": "store",
            "PUT": "store",
            "PATCH": "store",
            "DELETE": "delete" if com_id else "delete_all",
        }.get(verbo)
        if metodo is None:
            raise NucleoError(_t("Method ^1 not found", verbo))
        AdiantiCoreApplication.exigir_permissao(type(self).__name__, metodo)
        AdiantiCoreApplication._exigir_metodo(type(self), metodo)  # e as que ele exige: delete_all, delete
        return getattr(self, metodo)({**dados, "data": dados})

    # --- interno ---

    def _modelo(self) -> type[TRecord]:
        return resolver_classe(self.ACTIVE_RECORD)

    def _achar(self, param: Param, call_object_load: bool = True) -> TRecord:
        id, modelo = _id(param), self._modelo()
        achado, alcance = modelo.find(id), self.get_scope()
        if achado is not None and alcance is not None:
            criterio = TCriteria()
            criterio.add(TFilter(modelo.PRIMARYKEY, "=", achado.get_primary_key_value(), literal=True))
            criterio.add(alcance)
            achado = achado if TRepository(modelo).count(criterio) else None
        if achado is None:
            raise NaoEncontradoError(_t("Object ^1 not found in ^2", id, type(self).__name__))
        return modelo(id, call_object_load)

    def _apagar(self, objeto: TRecord) -> int:
        self.on_before_remove(objeto)
        return objeto.delete()

    def _colunas(self, objeto: TRecord) -> set[str] | None:
        """Colunas que o serviço mostra. None se nem ele nem o modelo dizem quais são."""
        nomes = self.ATTRIBUTES or objeto.get_attributes()
        return {*nomes, objeto.get_primary_key()} if nomes else None

    def _mostrar(self, objeto: TRecord) -> dict[str, Any]:
        return objeto.to_array(self.ATTRIBUTES)

    def _criterio(self, param: Param, com_pagina: bool) -> TCriteria:
        colunas = self._colunas(self._modelo()())

        def coluna(nome: Any) -> str:
            if not isinstance(nome, str) or not (nome in colunas if colunas is not None else _simples(nome)):
                raise _invalido(nome, "filters")
            return nome

        criterio = TCriteria()
        if (alcance := self.get_scope()) is not None:
            criterio.add(alcance)
        for filtro in _filtros(param.get("filters")):
            criterio.add(_filtro(coluna(filtro[0]), filtro[1], filtro[2]))
        if com_pagina:
            if param.get("order"):
                criterio.set_property("order", coluna(param["order"]))
                criterio.set_property("direction", str(param.get("direction") or "asc").lower())
            for nome in ("limit", "offset"):
                if param.get(nome) not in (None, ""):
                    texto = str(param[nome])
                    if not (texto.isascii() and texto.isdigit()):
                        raise _invalido(texto, nome)
                    if len(texto) > 18:  # o banco não conta até lá
                        raise _invalido(texto, nome)
                    criterio.set_property(nome, int(texto))
            limite = criterio.get_property("limit")
            if limite is None:
                criterio.set_property("limit", self.MAX_LIMIT)
            elif int(limite) > self.MAX_LIMIT:
                raise _invalido(limite, "limit")
        return criterio


def _verbo() -> str:
    return str(requisicao_atual().http_method or "").upper()


def _invalido(valor: Any, onde: str) -> NucleoError:
    return NucleoError(_t("Invalid parameter (^1) in ^2", str(valor)[:100], onde))


def _grande_demais(valor: Any) -> bool:
    """Número que nenhum dos bancos guarda em coluna de número inteiro."""
    return isinstance(valor, int) and abs(valor) > _MAIOR_INTEIRO


@contextmanager
def _filtro_que_o_banco_entende() -> Iterator[None]:
    """`like` em coluna de número, por exemplo: o PostgreSQL não compara, e o erro é de quem pediu."""
    try:
        yield
    except BancoError as erro:
        if erro.sqlstate not in _COMPARACAO_IMPOSSIVEL:
            raise
        raise NucleoError(_t("The filter does not fit the type of the column")) from None


def _simples(nome: str) -> bool:
    return nome.isascii() and nome.isidentifier()


def _id(param: Param) -> Any:
    id = param.get("id")
    if id in (None, "") or not is_scalar(id) or _grande_demais(id):
        raise _invalido(id, "id")
    return id


def _filtros(valor: Any) -> list[Any]:
    """Lista de `[coluna, operador, valor]`, pronta ou em JSON no endereço."""
    if isinstance(valor, str) and valor:
        try:
            valor = json.loads(valor)
        except (ValueError, RecursionError):  # o segundo: milhares de colchetes, um dentro do outro
            raise _invalido(valor, "filters") from None
    if not valor:
        return []
    if not isinstance(valor, list) or any(not isinstance(f, list | tuple) or len(f) != 3 for f in valor):
        raise _invalido(valor, "filters")
    if len(valor) > _MAXIMO_DE_FILTROS:
        raise NucleoError(_t("Too many items in ^1. The maximum is ^2", "filters", _MAXIMO_DE_FILTROS))
    if sum(len(f[2]) for f in valor if isinstance(f[2], list | tuple)) > _MAXIMO_DE_VALORES:
        raise NucleoError(_t("Too many items in ^1. The maximum is ^2", "in", _MAXIMO_DE_VALORES))
    return valor


def _filtro(coluna: str, operador: Any, valor: Any) -> TFilter:
    """O valor é sempre dado: `NOESC:` e `(SELECT` vindos de fora não viram SQL."""
    operador = " ".join(str(operador).lower().split())
    eh_lista = isinstance(valor, list | tuple) and all(is_scalar(item) for item in valor)
    if any(_grande_demais(item) for item in (valor if eh_lista else [valor])):
        raise _invalido(valor, "filters")
    if operador in _NULOS and valor in (None, ""):
        return TFilter(coluna, operador, None, literal=True)
    if operador == "between" and eh_lista and len(valor) == 2:
        return TFilter(coluna, operador, valor[0], valor[1], literal=True)
    if operador in _DE_LISTA and eh_lista:
        return TFilter(coluna, operador, valor, literal=True)
    if operador in _COMUNS and is_scalar(valor):
        if "ilike" in operador and TTransaction.get_database_info().get("type") != "pgsql":
            operador = operador.replace("ilike", "like")
        return TFilter(coluna, operador, valor, literal=True)
    raise _invalido(operador, "filters")
