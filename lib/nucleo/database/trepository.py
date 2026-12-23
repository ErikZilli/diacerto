"""Repositório: consulta e altera coleções de registros, com encadeamento.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import TYPE_CHECKING, Any, Self

from nucleo.core.relogio import agora_texto
from nucleo.database.tcriteria import TCriteria
from nucleo.database.texpression import TExpression
from nucleo.database.tfilter import TFilter
from nucleo.database.tsql_delete import TSqlDelete
from nucleo.database.tsql_select import TSqlSelect
from nucleo.database.tsql_update import TSqlUpdate
from nucleo.database.ttransaction import TTransaction
from nucleo.util.std_class import StdClass, is_scalar

if TYPE_CHECKING:
    from nucleo.database.driver import Connection
    from nucleo.database.trecord import TRecord

Transformador = Callable[[Any], Any]


class TRepository:
    def __init__(self, class_name: Any, with_trashed: bool = False) -> None:
        """`class_name` é a subclasse de TRecord ou o nome dela."""
        from nucleo.database.trecord import resolver_classe

        self._class: type[TRecord] = resolver_classe(class_name)
        self._trashed = with_trashed
        self._criteria = TCriteria()
        self._set_values: dict[str, Any] = {}
        self._columns: list[str] = []
        self._aggregates: list[tuple[str, str, str]] = []
        self._joins: dict[str, Mapping[str, str]] = {}
        self._col_transformers: dict[str, Transformador] = {}

    def new_object(self) -> Any:
        return self._class()

    def get_joins(self) -> dict[str, Mapping[str, str]]:
        return self._joins

    def set_criteria(self, criteria: TCriteria) -> None:
        self._criteria = criteria

    def get_criteria(self) -> TCriteria:
        return self._criteria

    def with_trashed(self) -> Self:
        self._trashed = True
        return self

    def join(self, table: str, conditions: Mapping[str, str]) -> Self:
        """INNER JOIN: `join("cidade", {"cidade.id": "cliente.cidade_id"})`."""
        self._joins[table] = conditions
        return self

    def get_entity(self, with_joins: bool = True) -> str:
        entidade = self._class.TABLENAME
        if with_joins:
            for tabela, condicoes in self._joins.items():
                igualdades = " AND ".join(f"{a} = {b}" for a, b in condicoes.items())
                entidade += f" INNER JOIN {tabela} ON {igualdades}"
        return entidade

    # --- encadeamento --------------------------------------------------------------------------------

    def select(self, *columns: Any) -> Self:
        """Aceita `select("a", "b")` ou `select(["a", "b"])`."""
        if len(columns) == 1 and not isinstance(columns[0], str):
            columns = tuple(columns[0])
        self._columns = list(columns)
        return self

    def where(
        self, variable: str, operator: str, value: Any, logic_operator: str = TExpression.AND_OPERATOR
    ) -> Self:
        valor2 = None
        if operator.upper() == "BETWEEN" and isinstance(value, list | tuple) and len(value) == 2:
            value, valor2 = value
        self._criteria.add(TFilter(variable, operator, value, valor2), logic_operator)
        return self

    def add_filter(self, filter: TFilter) -> Self:
        self._criteria.add(filter)
        return self

    def set(self, column: str, value: Any) -> Self:
        """Valor para o update()."""
        if value is None or is_scalar(value):
            self._set_values[column] = value
        return self

    def or_where(self, variable: str, operator: str, value: Any) -> Self:
        return self.where(variable, operator, value, TExpression.OR_OPERATOR)

    def order_by(self, order: str, direction: str = "asc") -> Self:
        self._criteria.set_property("order", order)
        self._criteria.set_property("direction", direction)
        return self

    def group_by(self, group: str | list[str]) -> Self:
        self._criteria.set_property("group", group)
        return self

    def take(self, limit: int) -> Self:
        self._criteria.set_property("limit", limit)
        return self

    def skip(self, offset: int) -> Self:
        self._criteria.set_property("offset", offset)
        return self

    # --- execução ------------------------------------------------------------------------------------

    def _conexao(self, metodo: str) -> Connection:
        from nucleo.database.trecord import exigir_conexao

        return exigir_conexao(f"TRepository.{metodo}", self.get_entity(False))

    def _criterio_efetivo(self, criteria: TCriteria | None, prefiltros: bool = True) -> TCriteria:
        """Junta exclusão lógica e PREFILTERS ao critério pedido, sem alterar o original.

        O critério pedido entra entre parênteses. Na origem ele é emendado direto, e um OR do usuário
        trazia de volta registro excluído ou de outra unidade.
        """
        pedido = criteria if criteria is not None else self._criteria
        com_join = bool(self._joins)
        fixos = TCriteria()
        excluido_em = self._class.get_deleted_at_column(com_join)
        if excluido_em and not self._trashed:
            fixos.add(TFilter(excluido_em, "IS", None))
        if prefiltros and self._class.PREFILTERS:
            tabela = f"{self._class.TABLENAME}." if com_join else ""
            for coluna, valor in self._class.PREFILTERS.items():
                fixos.add(TFilter(coluna if "." in coluna else tabela + coluna, "=", valor))
        efetivo = pedido.clone()
        if fixos.is_empty():
            return efetivo
        dentro = efetivo.clone()
        efetivo._expressions = []
        if not dentro.is_empty():
            efetivo.add(dentro)
        efetivo.merge_criteria(fixos)
        return efetivo

    def _consulta(self, criterio: TCriteria, *colunas: str) -> TSqlSelect:
        sql = TSqlSelect()
        for coluna in colunas:
            sql.add_column(coluna)
        sql.set_entity(self.get_entity())
        sql.set_criteria(criterio)
        return sql

    def load(self, criteria: TCriteria | None = None, call_object_load: bool = True) -> list[Any]:
        """Lista de registros. `call_object_load` respeita o load() que o modelo tiver sobrescrito."""
        from nucleo.database.trecord import TRecord

        conn = self._conexao("load")
        colunas = ", ".join(self._columns) or self._class().get_attribute_list()
        resultado = self._consulta(self._criterio_efetivo(criteria), colunas).execute(conn)
        load_proprio = call_object_load and self._class.load is not TRecord.load
        cache = self._class.get_cache_control() if not self._columns else None
        so_declarados = not (self._columns and self._joins)
        objetos = []
        for linha in resultado.fetch_all() if resultado is not None else ():
            objeto = self._class()
            objeto._trashed = self._trashed
            depois = objeto._metodo("on_after_load_collection")
            if depois is not None:
                linha = _aplicar_gancho(depois, linha)
            objeto.from_array(linha, so_declarados)
            if load_proprio:
                objeto.reload()
            objeto.run_readers()
            if cache is not None and objeto._pode_ir_para_o_cache():
                cache.set_value(self._chave_cache(objeto.get_primary_key_value()), objeto.to_array())
            for apelido, transformar in self._col_transformers.items():
                if objeto[apelido] is not None:
                    objeto[apelido] = transformar(objeto[apelido])
            objetos.append(objeto)
        return objetos

    def load_static(self) -> list[Any]:
        return self.load(None, False)

    def get(self, criteria: TCriteria | None = None, call_object_load: bool = True) -> list[Any]:
        return self.load(criteria, call_object_load)

    def first(self, call_object_load: bool = True) -> Any:
        criterio = self._criteria.clone()
        criterio.set_property("limit", 1)
        return next(iter(self.load(criterio, call_object_load)), None)

    def last(self, call_object_load: bool = True) -> Any:
        """O de maior chave, qualquer que seja a ordem pedida."""
        criterio = self._criteria.clone()
        criterio.set_property("order", self._class.PRIMARYKEY)
        criterio.set_property("direction", "desc")
        criterio.set_property("limit", 1)
        return next(iter(self.load(criterio, call_object_load)), None)

    def get_indexed_array(
        self, index_column: str, value_column: str | None = None, criteria: TCriteria | None = None
    ) -> dict[Any, Any]:
        """Dicionário {índice: valor}. Sem ordem no critério, sai ordenado pelo valor."""
        criterio = criteria if criteria is not None else self._criteria
        coluna_valor = value_column or index_column
        itens = {}
        for objeto in self.load(criterio, False):
            valor = objeto if coluna_valor == "*" else _coluna_ou_modelo(objeto, coluna_valor)
            itens[_coluna_ou_modelo(objeto, index_column)] = valor
        if criterio.get_property("order") or coluna_valor == "*":
            return itens
        return dict(sorted(itens.items(), key=lambda item: _chave_de_ordem(item[1])))

    def update(self, set_values: Mapping[str, Any] | None = None, criteria: TCriteria | None = None) -> int:
        """Atualiza em lote, sem ganchos. Devolve quantas linhas mudaram."""
        conn = self._conexao("update")
        criterio = self._criterio_efetivo(criteria)
        criterio.reset_properties()
        sql = TSqlUpdate()
        sql.set_entity(self.get_entity())
        for coluna, valor in (self._set_values if set_values is None else set_values).items():
            sql.set_row_data(coluna, valor)
        sql.set_criteria(criterio)
        if self._class.get_cache_control() is not None:
            self._limpar_cache(self._chaves(conn, criterio))
        resultado = sql.execute(conn)
        return resultado.row_count if resultado is not None else 0

    def delete(self, criteria: TCriteria | None = None, call_object_load: bool = False) -> int:
        """Apaga em lote e devolve quantas linhas mudaram.

        Com `call_object_load`, apaga um por um, passando pelos ganchos do modelo.
        """
        conn = self._conexao("delete")
        criterio = self._criterio_efetivo(criteria)
        criterio.reset_properties()
        chaves: list[Any] = []
        if call_object_load or self._class.get_cache_control() is not None:
            chaves = self._chaves(conn, criterio)
            self._limpar_cache(chaves)
        if call_object_load:
            apagados = 0
            for chave in chaves:
                objeto = self._class()
                objeto._trashed = self._trashed
                objeto[self._class.PRIMARYKEY] = chave
                apagados += objeto.delete()
            return apagados
        sql: TSqlUpdate | TSqlDelete
        if self._class.DELETEDAT:
            sql = TSqlUpdate()
            sql.set_row_data(self._class.DELETEDAT, agora_texto())
        else:
            sql = TSqlDelete()
        sql.set_entity(self.get_entity())
        sql.set_criteria(criterio)
        resultado = sql.execute(conn)
        return resultado.row_count if resultado is not None else 0

    def _chaves(self, conn: Connection, criterio: TCriteria) -> list[Any]:
        resultado = self._consulta(criterio, self._class.PRIMARYKEY).execute(conn)
        linhas = resultado.fetch_all() if resultado is not None else []
        return [next(iter(linha.values())) for linha in linhas]

    def _chave_cache(self, id: Any) -> str:
        return f"{self._class.__name__}[{id}]"

    def _limpar_cache(self, chaves: Iterable[Any]) -> None:
        cache = self._class.get_cache_control()
        for chave in chaves:
            if cache is not None and cache.del_value(self._chave_cache(chave)):
                TTransaction.log(f"{self._chave_cache(chave)} deleted from cache")

    def count(self, criteria: TCriteria | None = None) -> int:
        """Total de linhas. Ignora ordem, limite e início, para servir direto à paginação."""
        conn = self._conexao("count")
        criterio = self._criterio_efetivo(criteria)
        for propriedade in ("order", "limit", "offset"):
            criterio.set_property(propriedade, None)
        resultado = self._consulta(criterio, "count(*)").execute(conn)
        return int(resultado.fetch_column() or 0) if resultado is not None else 0

    # --- agregações ----------------------------------------------------------------------------------

    def count_distinct_by(
        self, column: str, alias: str | None = None, transformation: Transformador | None = None
    ) -> Any:
        return self.aggregate("count", f"distinct {column}", alias or column, transformation)

    def count_by(
        self, column: str, alias: str | None = None, transformation: Transformador | None = None
    ) -> Any:
        return self.aggregate("count", column, alias, transformation)

    def sum_by(
        self, column: str, alias: str | None = None, transformation: Transformador | None = None
    ) -> Any:
        return self.aggregate("sum", column, alias, transformation)

    def avg_by(
        self, column: str, alias: str | None = None, transformation: Transformador | None = None
    ) -> Any:
        return self.aggregate("avg", column, alias, transformation)

    def min_by(
        self, column: str, alias: str | None = None, transformation: Transformador | None = None
    ) -> Any:
        return self.aggregate("min", column, alias, transformation)

    def max_by(
        self, column: str, alias: str | None = None, transformation: Transformador | None = None
    ) -> Any:
        return self.aggregate("max", column, alias, transformation)

    def count_by_and(
        self, column: str, alias: str | None = None, transformation: Transformador | None = None
    ) -> Self:
        return self.add_aggregate("count", column, alias, transformation)

    def sum_by_and(
        self, column: str, alias: str | None = None, transformation: Transformador | None = None
    ) -> Self:
        return self.add_aggregate("sum", column, alias, transformation)

    def avg_by_and(
        self, column: str, alias: str | None = None, transformation: Transformador | None = None
    ) -> Self:
        return self.add_aggregate("avg", column, alias, transformation)

    def min_by_and(
        self, column: str, alias: str | None = None, transformation: Transformador | None = None
    ) -> Self:
        return self.add_aggregate("min", column, alias, transformation)

    def max_by_and(
        self, column: str, alias: str | None = None, transformation: Transformador | None = None
    ) -> Self:
        return self.add_aggregate("max", column, alias, transformation)

    def add_aggregate(
        self,
        function: str,
        column: str,
        alias: str | None = None,
        transformation: Transformador | None = None,
    ) -> Self:
        """Acumula uma agregação. A última da cadeia (sum_by, aggregate...) executa todas."""
        apelido = alias or column
        self._aggregates.append((function, column, apelido))
        if transformation is not None:
            self.transform_column(apelido, transformation)
        return self

    def aggregate(
        self,
        function: str | None = None,
        column: str | None = None,
        alias: str | None = None,
        transformation: Transformador | None = None,
    ) -> Any:
        """Com group_by devolve lista de StdClass; sem, devolve o valor (0 se não houver linha)."""
        conn = self._conexao("aggregate")
        if function and column:
            self.add_aggregate(function, column, alias, transformation)
        grupo = self._criteria.get_property("group")
        grupos = [grupo] if isinstance(grupo, str) and grupo else list(grupo or ())
        rotulos = self._criteria.get_property("group_labels") or []
        colunas = [
            f'{coluna} as "{rotulos[i]}"' if i < len(rotulos) and rotulos[i] else coluna
            for i, coluna in enumerate(grupos)
        ]
        colunas += [f'{funcao}({coluna}) as "{apelido}"' for funcao, coluna, apelido in self._aggregates]
        resultado = self._consulta(self._criterio_efetivo(None), *colunas).execute(conn)
        linhas = []
        while resultado is not None and (objeto := resultado.fetch_object()) is not None:
            for apelido, transformar in self._col_transformers.items():
                if getattr(objeto, apelido) is not None:
                    setattr(objeto, apelido, transformar(getattr(objeto, apelido)))
            linhas.append(objeto)
        if not linhas:
            return 0
        if grupos or len(linhas) > 1:
            return linhas
        valores = dict(linhas[0])
        return valores[self._aggregates[-1][2]] if function else next(iter(valores.values()))

    # --- transformações ------------------------------------------------------------------------------

    def transform(self, callback: Callable[[Any], Any], call_object_load: bool = True) -> list[Any]:
        """Carrega e passa cada objeto pela função, que pode alterá-lo."""
        colecao = self.load(None, call_object_load)
        for objeto in colecao:
            callback(objeto)
        return colecao

    def transform_column(self, alias: str, callback: Transformador) -> Self:
        self._col_transformers[alias] = callback
        return self

    def filter(self, callback: Callable[[Any], bool], call_object_load: bool = True) -> list[Any]:
        """Carrega e fica só com os objetos para os quais a função devolve verdadeiro."""
        return [objeto for objeto in self.load(None, call_object_load) if callback(objeto)]

    def dump(self, prepared: bool = False) -> str:
        """Filtro montado, para usar em outra consulta. Não inclui os PREFILTERS, como na origem."""
        return self._criterio_efetivo(None, prefiltros=False).dump(prepared)

    @staticmethod
    def get_collection_attribute(collection: Iterable[Any] | None, attribute: str) -> list[Any]:
        return [objeto[attribute] for objeto in collection or () if objeto[attribute] is not None]


def _aplicar_gancho(gancho: Callable[[Any], Any], linha: dict[str, Any]) -> dict[str, Any]:
    objeto = StdClass(linha)
    gancho(objeto)
    return dict(objeto)


def _coluna_ou_modelo(objeto: TRecord, coluna: str) -> Any:
    return objeto.render(coluna) if "{" in coluna else objeto[coluna]


def _chave_de_ordem(valor: Any) -> tuple[int, Any]:
    if valor is None:
        return (0, 0)
    if isinstance(valor, str):
        return (2, valor)
    try:
        return (1, float(valor))
    except (TypeError, ValueError):
        return (2, str(valor))
