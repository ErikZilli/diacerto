"""Transações de banco, com pilha para abrir uma dentro da outra.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from nucleo.core.adianti_application_loader import AdiantiApplicationLoader
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import ao_encerrar, estado_requisicao
from nucleo.core.excecoes import NucleoError
from nucleo.database.driver import Connection
from nucleo.database.tconnection import TConnection
from nucleo.log import AdiantiLoggerInterface, TLoggerSTD, TLoggerTPL, TLoggerTXT

Logger = AdiantiLoggerInterface | Callable[[str], None]


@dataclass
class _Quadro:
    conexao: Connection
    banco: str
    info: dict[str, Any]
    logger: Logger | None = None
    uniqid: str = field(default_factory=lambda: uuid.uuid4().hex)

    @property
    def fake(self) -> bool:
        return bool(self.info.get("fake")) and str(self.info["fake"]) != "0"


# Tupla, e não lista: um contexto copiado para outra thread não enxerga aberturas posteriores
_pilha = estado_requisicao("nucleo_transacoes")
_mudos = estado_requisicao("nucleo_transacoes_mudas")


def _quadros() -> tuple[_Quadro, ...]:
    return _pilha.get() or ()


def _topo() -> _Quadro | None:
    quadros = _quadros()
    return quadros[-1] if quadros else None


class TTransaction:
    @classmethod
    def open(cls, database: str, dbinfo: Mapping[str, Any] | None = None) -> Connection:
        """Abre a conexão e a transação.

        Funciona solto (`open` e depois `close`) ou com `with`, que grava na saída e desfaz em erro.
        """
        if dbinfo:
            info = dict(dbinfo)
            conexao = TConnection.open_array(info)
        else:
            conexao = TConnection.open(database)
            info = TConnection.get_database_info(database) or {}
        quadro = _Quadro(conexao, database, info)
        try:
            if info.get("slog"):
                quadro.logger = _criar_logger(info["slog"])
            if not quadro.fake:
                conexao.begin_transaction()
        except Exception:
            conexao.close()
            raise
        conexao.ao_sair = lambda sucesso: cls._sair(quadro, sucesso)
        _pilha.set((*_quadros(), quadro))
        return conexao

    @classmethod
    def open_fake(cls, database: str) -> Connection:
        """Abre só a conexão, sem transação: cada comando grava na hora."""
        info = TConnection.get_database_info(database)
        return cls.open(database, {**info, "fake": 1} if info else None)

    @classmethod
    def _sair(cls, quadro: _Quadro, sucesso: bool) -> None:
        """Fim do `with`. Se já houve close ou rollback na mão, não há o que fazer."""
        if not any(q is quadro for q in _quadros()):
            return
        while _topo() is not quadro:
            cls.rollback()  # transação de dentro que ninguém fechou
        if not sucesso:
            cls.rollback()
            return
        try:
            cls.close()
        except BaseException:
            cls.rollback()
            raise

    @staticmethod
    def mute(database: str) -> None:
        """Até o fim da requisição, nada que passar por esse banco é gravado."""
        _mudos.set((_mudos.get() or frozenset()) | {database})

    @staticmethod
    def get() -> Connection | None:
        quadro = _topo()
        return quadro.conexao if quadro else None

    @classmethod
    def rollback(cls) -> bool:
        quadro = _topo()
        if quadro is None:
            return False
        _pilha.set(_quadros()[:-1])
        try:
            quadro.conexao.rollback()
        finally:
            quadro.conexao.close()
        return True

    @classmethod
    def close(cls) -> bool:
        """Grava e fecha. Se o commit falhar, a transação continua no topo para receber o rollback."""
        quadro = _topo()
        if quadro is None:
            return False
        if {quadro.banco, quadro.info.get("file")} & (_mudos.get() or frozenset()):
            return cls.rollback()
        quadro.conexao.commit()
        _pilha.set(_quadros()[:-1])
        quadro.conexao.close()
        return True

    @classmethod
    def close_all(cls) -> None:
        while cls.close():
            pass

    @classmethod
    def rollback_all(cls) -> None:
        while cls.rollback():
            pass

    @classmethod
    def set_logger_function(cls, logger: Callable[[str], None]) -> None:
        cls._exigir("set_logger_function").logger = logger

    @classmethod
    def set_logger(cls, logger: AdiantiLoggerInterface | None = None) -> None:
        cls._exigir("set_logger").logger = logger

    @staticmethod
    def _exigir(metodo: str) -> _Quadro:
        quadro = _topo()
        if quadro is None:
            mensagem = AdiantiCoreTranslator.translate("No active transactions")
            raise NucleoError(f"{mensagem}: TTransaction.{metodo}")
        return quadro

    @staticmethod
    def get_logger() -> Logger | None:
        quadro = _topo()
        return quadro.logger if quadro else None

    @staticmethod
    def log(message: str) -> None:
        quadro = _topo()
        if quadro is None or quadro.logger is None:
            return
        logger, quadro.logger = quadro.logger, None  # evita log dentro de log
        try:
            if isinstance(logger, AdiantiLoggerInterface):
                logger.write(message)
            else:
                logger(message)
        finally:
            quadro.logger = logger

    @staticmethod
    def get_database() -> str | None:
        quadro = _topo()
        return quadro.banco if quadro else None

    @staticmethod
    def get_database_info() -> dict[str, Any]:
        """Configuração da transação ativa, ou vazio se não houver."""
        quadro = _topo()
        return quadro.info if quadro else {}

    @staticmethod
    def get_enclosing_delimiters() -> tuple[str, str]:
        """Aspas de identificador. SQLite e PostgreSQL usam as mesmas."""
        return '"', '"'

    @staticmethod
    def get_uniq_id() -> str | None:
        quadro = _topo()
        return quadro.uniqid if quadro else None

    @classmethod
    def dump(cls, file: str | Path | None = None) -> None:
        """Mostra o SQL na saída padrão, ou grava no arquivo."""
        cls.set_logger(TLoggerTXT(file) if file else TLoggerSTD())

    @classmethod
    def adump(cls) -> None:
        """Mostra o SQL na própria página."""
        cls.set_logger(TLoggerTPL())


def _criar_logger(classe: Any) -> Logger:
    if isinstance(classe, str):
        classe = AdiantiApplicationLoader.autoload(classe) or _logger_do_nucleo(classe)
    return classe()


def _logger_do_nucleo(nome: str) -> type[AdiantiLoggerInterface]:
    from nucleo import log

    if nome not in log.__all__:
        raise NucleoError(AdiantiCoreTranslator.translate("Class ^1 not found", nome))
    return getattr(log, nome)


ao_encerrar(TTransaction.rollback_all)
