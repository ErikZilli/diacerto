"""Conexão e resultado no estilo do PDO, sobre sqlite3 e psycopg 3.

A origem chama o PDO direto. Aqui esta camada é o único lugar que conhece a diferença entre os drivers.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Callable, Iterator, Mapping, Sequence
from datetime import date, datetime, time
from decimal import Decimal
from types import TracebackType
from typing import Any
from uuid import UUID

import psycopg
from psycopg.pq import TransactionStatus
from psycopg.types.string import TextLoader

from nucleo.core.excecoes import BancoError
from nucleo.util.std_class import StdClass

Parametros = Mapping[str, Any] | Sequence[Any] | None

# Textos, identificadores, comentários, blocos $$ e "::" passam direto; o resto é marcador
_FICHA = re.compile(
    r"""(?P<fixo>'(?:[^']|'')*' | "(?:[^"]|"")*" | --[^\n]* | /\*.*?\*/ | ::
        | \$(?P<tag>\w*)\$.*?\$(?P=tag)\$)
      | :(?P<nome>[A-Za-z_]\w*) | (?P<posicao>\?) | (?P<porcento>%)""",
    re.VERBOSE | re.DOTALL,
)

_ESPERA = 5  # segundos que uma gravação espera a outra terminar, no SQLite
# Comentários e depois a primeira palavra. WITH pode ser leitura ou gravação
_SO_LE = re.compile(
    r"(?:--[^\n]*\n|/\*.*?\*/|\s+)*+(?:SELECT|VALUES|EXPLAIN|(WITH))\b", re.IGNORECASE | re.DOTALL
)
_GRAVA = re.compile(r"\b(?:INSERT|UPDATE|DELETE|REPLACE)\b", re.IGNORECASE)


def quote(valor: Any) -> str:
    """Literal SQL de um texto. Só para log e para quem monta SQL à mão: a execução usa parâmetros."""
    return "'" + str(valor).replace("'", "''") + "'"


class Result:
    """Resultado de um comando (PDOStatement já executado)."""

    def __init__(self, cursor: Any, caixa: Callable[[str], str] | None = None) -> None:
        self._cursor = cursor
        nomes = [coluna[0] for coluna in cursor.description or ()]
        self.columns = [caixa(nome) for nome in nomes] if caixa else nomes
        self.row_count: int = max(cursor.rowcount, 0)

    def fetch(self) -> dict[str, Any] | None:
        linha = self._cursor.fetchone() if self.columns else None
        return None if linha is None else dict(zip(self.columns, linha, strict=True))

    def fetch_all(self) -> list[dict[str, Any]]:
        return list(self)

    def fetch_object(self) -> StdClass | None:
        linha = self.fetch()
        return None if linha is None else StdClass(linha)

    def fetch_column(self, indice: int = 0) -> Any:
        linha = self._cursor.fetchone() if self.columns else None
        return None if linha is None else linha[indice]

    def __iter__(self) -> Iterator[dict[str, Any]]:
        while (linha := self.fetch()) is not None:
            yield linha


class Statement:
    def __init__(self, conexao: Connection, sql: str) -> None:
        self._conexao = conexao
        self._sql = sql

    def execute(self, params: Parametros = None) -> Result:
        return self._conexao.run(self._sql, params)


class Connection:
    """Conexão aberta. Usada com `with`, encerra a transação que a abriu."""

    driver = ""

    def __init__(self, nativa: Any, caixa: Callable[[str], str] | None = None) -> None:
        self.nativa = nativa
        self._caixa = caixa
        self.em_transacao = False
        self.ao_sair: Callable[[bool], None] | None = None

    def _executar(self, sql: str, params: Parametros) -> Any:
        raise NotImplementedError

    def run(self, sql: str, params: Parametros = None) -> Result:
        try:
            return Result(self._executar(sql, params), self._caixa)
        except (sqlite3.Error, psycopg.Error) as erro:
            raise BancoError(str(erro), getattr(erro, "sqlstate", None)) from erro

    def query(self, sql: str) -> Result:
        return self.run(sql)

    def exec(self, sql: str) -> int:
        """Roda o comando e devolve quantas linhas mudaram."""
        return self.run(sql).row_count

    def prepare(self, sql: str) -> Statement:
        """Parâmetros por nome (`:nome`, com dicionário) ou por posição (`?`, com lista)."""
        return Statement(self, sql)

    def quote(self, valor: Any) -> str:
        return quote(valor)

    def begin_transaction(self) -> None:
        self.run("BEGIN")
        self.em_transacao = True

    def commit(self) -> None:
        if self.em_transacao:
            self.run("COMMIT")
            self.em_transacao = False

    def rollback(self) -> None:
        if self.em_transacao:
            self.em_transacao = False
            self.run("ROLLBACK")

    def esperar_a_vez(self, do_que: str) -> None:
        """Até o fim da transação, quem pedir a vez para a mesma coisa espera. Chame antes de ler."""
        raise NotImplementedError

    def close(self) -> None:
        """Fecha a conexão. O que não teve commit é desfeito pelo banco."""
        self.em_transacao = False
        self.nativa.close()

    def __enter__(self) -> Connection:
        return self

    def __exit__(
        self, tipo: type[BaseException] | None, erro: BaseException | None, pilha: TracebackType | None
    ) -> None:
        if self.ao_sair is not None:
            self.ao_sair(tipo is None)


class _Lidas:
    """Resultado de uma leitura já trazido inteiro: cursor aberto impediria a gravação seguinte."""

    def __init__(self, cursor: sqlite3.Cursor) -> None:
        self.description = cursor.description
        self.rowcount = cursor.rowcount
        self._linhas = iter(cursor.fetchall())

    def fetchone(self) -> Any:
        return next(self._linhas, None)


class SqliteConnection(Connection):
    """A transação do banco só começa no primeiro comando que grava, e já pede a vez de gravar.

    No SQLite uma gravação acontece por vez. Quem lê dentro da transação e grava depois é recusado na hora,
    sem espera, se outra pessoa gravou no meio. Começando na gravação, ela espera a outra terminar. Cada
    leitura vê o que já foi gravado até ali, como no PostgreSQL.
    """

    driver = "sqlite"

    def begin_transaction(self) -> None:
        self.em_transacao = True

    def commit(self) -> None:
        if self.nativa.in_transaction:
            super().commit()
        self.em_transacao = False

    def rollback(self) -> None:
        if self.nativa.in_transaction:
            super().rollback()
        self.em_transacao = False

    def esperar_a_vez(self, do_que: str) -> None:
        if self.em_transacao and not self.nativa.in_transaction:
            self.run("BEGIN IMMEDIATE")

    def _executar(self, sql: str, params: Parametros) -> Any:
        if not self.em_transacao or self.nativa.in_transaction or sql == "BEGIN IMMEDIATE":
            return self._mandar(sql, params)
        if (leitura := _SO_LE.match(sql)) and not (leitura[1] and _GRAVA.search(sql)):
            return _Lidas(self._mandar(sql, params))
        self.nativa.execute("BEGIN IMMEDIATE")
        return self._mandar(sql, params)

    def _mandar(self, sql: str, params: Parametros) -> Any:
        if params is None:
            return self.nativa.execute(sql)
        if isinstance(params, Mapping):
            return self.nativa.execute(sql, {k.lstrip(":"): _para_sqlite(v) for k, v in params.items()})
        return self.nativa.execute(sql, [_para_sqlite(v) for v in params])


class PgsqlConnection(Connection):
    driver = "pgsql"

    def _executar(self, sql: str, params: Parametros) -> Any:
        if not params:
            return self.nativa.execute(sql)
        if isinstance(params, Mapping):
            nomeados = {k.lstrip(":"): _para_pgsql(v) for k, v in params.items()}
            return self.nativa.execute(_para_psycopg(sql, nomeados), nomeados)
        return self.nativa.execute(_para_psycopg(sql, None), [_para_pgsql(v) for v in params])

    def esperar_a_vez(self, do_que: str) -> None:
        self.run("SELECT pg_advisory_xact_lock(hashtext(?))", [do_que])

    def commit(self) -> None:
        # Depois de um erro o PostgreSQL aceita COMMIT e faz ROLLBACK calado. Melhor avisar.
        if self.em_transacao and self.nativa.info.transaction_status == TransactionStatus.INERROR:
            raise BancoError("Transação com erro anterior: nada foi gravado", "25P02")
        super().commit()


def _para_psycopg(sql: str, nomes: Mapping[str, Any] | None) -> str:
    """Troca `:nome` por `%(nome)s` e `?` por `%s`, sem mexer em texto, comentário ou `::tipo`."""

    def trocar(achado: re.Match[str]) -> str:
        nome = achado["nome"]
        if nome is not None and nomes is not None and nome in nomes:
            return f"%({nome})s"
        if achado["posicao"] and nomes is None:
            return "%s"
        return achado[0].replace("%", "%%")

    return _FICHA.sub(trocar, sql)


def _para_sqlite(valor: Any) -> Any:
    if isinstance(valor, datetime):
        return valor.isoformat(" ")
    if isinstance(valor, date | time):
        return valor.isoformat()
    if isinstance(valor, Decimal | UUID):
        return str(valor)
    return valor


def _para_pgsql(valor: Any) -> Any:
    """Número vai como texto sem tipo, igual ao PDO: o PostgreSQL adota o tipo da coluna comparada."""
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    if isinstance(valor, int | float | Decimal):
        return str(valor)
    return valor


def conectar_sqlite(
    arquivo: str, chaves_estrangeiras: bool, caixa: Callable[[str], str] | None
) -> Connection:
    try:
        # isolation_level=None: quem abre e fecha a transação é o TTransaction
        nativa = sqlite3.connect(arquivo, timeout=_ESPERA, isolation_level=None, check_same_thread=False)
    except sqlite3.Error as erro:
        raise BancoError(f"{erro}: {arquivo}") from erro
    try:
        nativa.execute("PRAGMA journal_mode = WAL")  # quem lê não espera quem grava, e o contrário
    except sqlite3.OperationalError:
        pass  # arquivo só de leitura, ou outro abrindo agora: fica no modo em que está
    conexao = SqliteConnection(nativa, caixa)
    if chaves_estrangeiras:
        conexao.query("PRAGMA foreign_keys = ON")
    return conexao


def conectar_pgsql(opcoes: Mapping[str, Any], fuso: str, caixa: Callable[[str], str] | None) -> Connection:
    try:
        nativa = psycopg.connect(autocommit=True, **{k: v for k, v in opcoes.items() if v not in (None, "")})
    except psycopg.Error as erro:
        raise BancoError(str(erro), erro.sqlstate) from erro
    # JSON chega como texto, como no PDO, para o registro poder gravar de volta
    nativa.adapters.register_loader("json", TextLoader)
    nativa.adapters.register_loader("jsonb", TextLoader)
    conexao = PgsqlConnection(nativa, caixa)
    try:
        # Sem isso a data gravada como texto seria lida no fuso do servidor do banco
        conexao.run("SELECT set_config('TimeZone', ?, false)", [fuso])
    except BancoError:
        conexao.close()
        raise
    return conexao
