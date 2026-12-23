"""Registro ativo: uma linha de tabela com métodos para ler, gravar e relacionar.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import json
import re
import secrets
import time
import uuid
from collections.abc import Callable, Iterable, Iterator, Mapping
from functools import partial
from typing import Any, ClassVar, Self
from weakref import WeakValueDictionary

from nucleo.core.adianti_application_loader import AdiantiApplicationLoader
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import estado_requisicao
from nucleo.core.excecoes import NucleoError
from nucleo.core.relogio import agora_texto
from nucleo.database.driver import Connection
from nucleo.database.tcriteria import TCriteria
from nucleo.database.texpression import TExpression
from nucleo.database.tfilter import TFilter
from nucleo.database.trepository import TRepository
from nucleo.database.tsql_delete import TSqlDelete
from nucleo.database.tsql_insert import TSqlInsert
from nucleo.database.tsql_select import TSqlSelect
from nucleo.database.tsql_update import TSqlUpdate
from nucleo.database.ttransaction import TTransaction
from nucleo.database.valores import resolver_sessao
from nucleo.registry.adianti_registry_interface import AdiantiRegistryInterface
from nucleo.registry.tsession import TSession
from nucleo.util.adianti_string_conversion import AdiantiStringConversion
from nucleo.util.expressao import avaliar
from nucleo.util.std_class import StdClass, is_scalar, ler_propriedade, to_text

_t = AdiantiCoreTranslator.translate
_classes: WeakValueDictionary[str, MetaRecord] = WeakValueDictionary()
_cache_requisicao = estado_requisicao("nucleo_cache_registros")

ClasseOuNome = Any  # subclasse de TRecord ou o nome dela
Conversor = Any  # função (valor, dados) ou valor fixo


class MetaRecord(type):
    """Faz o papel do __callStatic: `Pessoa.sum_by(...)` e `Pessoa.find_in_transaction(banco, ...)`."""

    def __init__(cls, nome: str, bases: tuple[type, ...], corpo: dict[str, Any]) -> None:
        super().__init__(nome, bases, corpo)
        _classes[nome] = cls

    def __getattr__(cls, nome: str) -> Any:
        if nome.startswith("_"):
            raise AttributeError(nome)
        if nome.endswith("_in_transaction"):
            metodo = nome.removesuffix("_in_transaction")
            if not hasattr(cls, metodo):
                raise NucleoError(_t("Method ^1 not found", f"{cls.__name__}.{metodo}()"))

            def em_transacao(database: str, *args: Any, **kwargs: Any) -> Any:
                with TTransaction.open(database):
                    return getattr(cls, metodo)(*args, **kwargs)

            return em_transacao
        if callable(getattr(TRepository, nome, None)):
            return getattr(TRepository(cls), nome)
        raise AttributeError(_t("Method ^1 not found", f"{cls.__name__}.{nome}()"))


def resolver_classe(classe: ClasseOuNome) -> type[TRecord]:
    """Aceita a classe ou o nome dela. O nome evita import circular entre modelos."""
    if isinstance(classe, str):
        achada = _classes.get(classe) or AdiantiApplicationLoader.autoload(classe)
        if achada is None:
            mensagem = "The class ^1 was not found. Check the class name or the file name. They must match"
            raise NucleoError(_t(mensagem, f'"{classe}"'))
        classe = achada
    if not (isinstance(classe, type) and issubclass(classe, TRecord)):
        mensagem = (
            "The class ^1 was not accepted as argument. "
            "The class informed as parameter must be subclass of ^2."
        )
        raise NucleoError(_t(mensagem, getattr(classe, "__name__", classe), "TRecord"))
    return classe


class TRecord(metaclass=MetaRecord):
    """Base dos modelos.

    A subclasse define TABLENAME e PRIMARYKEY e, se quiser, IDPOLICY (serial, max, uuid, uuid7), CREATEDAT,
    UPDATEDAT, DELETEDAT, CREATEDBY, UPDATEDBY, DELETEDBY, CREATEDIN, USERBYATT, PREFILTERS e CACHECONTROL.

    `serial`, o padrão, deixa o banco numerar: a coluna precisa ser identidade (AUTOINCREMENT no SQLite, para
    não repetir o número de um registro apagado). `max` é o maior id mais um: repete e disputa o número.

    Colunas viram atributos (`pessoa.nome`). Coluna com o mesmo nome de um método se lê por índice:
    `pessoa["count"]`. Atributo que começa com `_` é do objeto Python e nunca vai para o banco.
    """

    TABLENAME: ClassVar[str]
    PRIMARYKEY: ClassVar[str] = "id"
    IDPOLICY: ClassVar[str] = "serial"
    CREATEDAT: ClassVar[str | None] = None
    UPDATEDAT: ClassVar[str | None] = None
    DELETEDAT: ClassVar[str | None] = None
    CREATEDBY: ClassVar[str | None] = None
    UPDATEDBY: ClassVar[str | None] = None
    DELETEDBY: ClassVar[str | None] = None
    CREATEDIN: ClassVar[str | None] = None
    USERBYATT: ClassVar[str | None] = None
    PREFILTERS: ClassVar[Mapping[str, Any] | None] = None
    CACHECONTROL: ClassVar[type[AdiantiRegistryInterface] | None] = None

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        self._data: dict[str, Any] = {}
        self._vdata: dict[str, Any] = {}
        self._attributes: list[str] = []
        self._writers: dict[str, Conversor] = {}
        self._readers: dict[str, Conversor] = {}
        self._trashed = False
        if id:
            objeto = self.load(id) if call_object_load else TRecord.load(self, id)
            if objeto is None:
                raise NucleoError(_t("Object ^1 not found in ^2", id, self.get_entity()))
            self.from_array(objeto.to_array())

    # --- propriedades --------------------------------------------------------------------------------

    def _metodo(self, nome: str) -> Callable[..., Any] | None:
        """Método escrito no modelo. Ignora os do framework: a coluna `entity` não chama get_entity()."""
        if hasattr(TRecord, nome):
            return None
        definido = any(nome in classe.__dict__ for classe in type(self).__mro__)
        return getattr(self, nome) if definido else None

    def _ler(self, nome: str) -> Any:
        leitor = self._metodo(f"get_{nome}")
        if leitor is not None:
            return leitor()
        if "->" in nome:
            valor: Any = self
            for parte in nome.split("->"):
                if valor is None or is_scalar(valor):
                    raise NucleoError(_t("Trying to access a non-existent property (^1)", nome))
                valor = ler_propriedade(valor, parte)
            return valor
        valor = self._data.get(nome)
        return self._vdata.get(nome) if valor is None else valor

    def _gravar(self, nome: str, valor: Any) -> None:
        escritor = self._metodo(f"set_{nome}")
        if escritor is not None:
            escritor(valor)
        elif valor is None:
            self._data[nome] = None
        elif is_scalar(valor):
            self._data[nome] = valor
            self._vdata.pop(nome, None)
        else:
            self._vdata[nome] = valor
            self._data.pop(nome, None)

    def __getattr__(self, nome: str) -> Any:
        if nome.startswith("_") or (nome == "keys" and nome not in self._data):  # dict() procura keys()
            raise AttributeError(nome)
        return self._ler(nome)

    def __setattr__(self, nome: str, valor: Any) -> None:
        if nome.startswith("_") or isinstance(type(self).__dict__.get(nome), property):
            object.__setattr__(self, nome, valor)
        else:
            self._gravar(nome, valor)

    def __delattr__(self, nome: str) -> None:
        if nome.startswith("_"):
            object.__delattr__(self, nome)
        self._data.pop(nome, None)
        self._vdata.pop(nome, None)

    def __getitem__(self, nome: str) -> Any:
        return self._ler(nome)

    def __setitem__(self, nome: str, valor: Any) -> None:
        self._gravar(nome, valor)

    def __contains__(self, nome: str) -> bool:
        """isset(): existe e não é nulo, ou é calculado por get_<nome>."""
        preenchido = self._data.get(nome) is not None or self._vdata.get(nome) is not None
        return preenchido or self._metodo(f"get_{nome}") is not None

    def __iter__(self) -> Iterator[tuple[str, Any]]:
        return iter(list(self._data.items()))

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self.PRIMARYKEY}={self._data.get(self.PRIMARYKEY)!r}>"

    def __copy__(self) -> Self:
        """Cópia sem a chave, para gravar como registro novo."""
        novo = type(self).__new__(type(self))
        for nome, valor in self.__dict__.items():
            copiavel = isinstance(valor, dict | list)
            object.__setattr__(novo, nome, valor.copy() if copiavel else valor)
        for coluna in (self.PRIMARYKEY, self.UPDATEDAT, self.UPDATEDBY):
            if coluna:
                novo.__delattr__(coluna)
        return novo

    def clone(self) -> Self:
        return self.__copy__()

    # --- metadados -----------------------------------------------------------------------------------

    @classmethod
    def get_cache_control(cls) -> type[AdiantiRegistryInterface] | None:
        """Cache do modelo. Com PREFILTERS fica desligado: a chave não distingue usuário nem unidade."""
        cache = cls.CACHECONTROL
        if cache is None or cls.PREFILTERS or not issubclass(cache, AdiantiRegistryInterface):
            return None
        return cache if cache.enabled() else None

    @classmethod
    def get_entity(cls) -> str:
        return cls.TABLENAME

    @classmethod
    def get_primary_key(cls) -> str:
        return cls.PRIMARYKEY

    def get_primary_key_value(self) -> Any:
        return self._ler(self.PRIMARYKEY)

    @classmethod
    def get_created_at_column(cls) -> str | None:
        return cls.CREATEDAT

    @classmethod
    def get_updated_at_column(cls) -> str | None:
        return cls.UPDATEDAT

    @classmethod
    def get_deleted_at_column(cls, with_prefix: bool = False) -> str | None:
        return f"{cls.TABLENAME}.{cls.DELETEDAT}" if cls.DELETEDAT and with_prefix else cls.DELETEDAT

    @classmethod
    def get_prefilters(cls) -> Mapping[str, Any] | None:
        return cls.PREFILTERS

    @classmethod
    def has_session_filters(cls) -> bool:
        de_sessao = ("{session.userid}", "{session.userunitid}")
        return any(filtro in de_sessao for filtro in (cls.PREFILTERS or {}).values())

    @classmethod
    def get_created_by_column(cls) -> str | None:
        return cls.CREATEDBY

    @classmethod
    def get_created_in_column(cls) -> str | None:
        return cls.CREATEDIN

    @classmethod
    def get_updated_by_column(cls) -> str | None:
        return cls.UPDATEDBY

    @classmethod
    def get_deleted_by_column(cls) -> str | None:
        return cls.DELETEDBY

    @classmethod
    def get_user_by_attribute(cls) -> str | None:
        return cls.USERBYATT

    @classmethod
    def get_by_user_session_identificator(cls) -> Any:
        return TSession.get_value(cls.USERBYATT or "userid")

    @staticmethod
    def get_by_unit_session_identificator() -> Any:
        return TSession.get_value("userunitid")

    def is_created_by_session_user(self) -> bool:
        autor = self._ler(self.CREATEDBY) if self.CREATEDBY else None
        return autor is not None and to_text(autor) == to_text(self.get_by_user_session_identificator())

    # --- dados ---------------------------------------------------------------------------------------

    def merge_object(self, object: TRecord) -> None:
        self._data.update(object.to_array())

    def from_array(self, data: Any, check_attribute_list: bool = True) -> None:
        """Preenche de dicionário, StdClass ou outro registro. Com atributos declarados, só entram eles."""
        dados = dict(data) if isinstance(data, Mapping) else dict(iter(data))
        if self._attributes and check_attribute_list:
            aceitos = {*self._attributes, self.PRIMARYKEY}
            dados = {chave: valor for chave, valor in dados.items() if chave in aceitos}
        self._data.update(dados)

    def to_array(self, filter_attributes: Iterable[str] | None = None) -> dict[str, Any]:
        atributos = list(filter_attributes or self._attributes)
        if not atributos:
            return dict(self._data)
        aceitos = {*atributos, self.PRIMARYKEY}
        return {chave: valor for chave, valor in self._data.items() if chave in aceitos}

    def get_virtual_data(self) -> dict[str, Any]:
        return self._vdata

    def to_json(self) -> str:
        return json.dumps(self.to_array(), ensure_ascii=False, default=to_text)

    def render(self, pattern: str, cast: Callable[[Any], Any] | None = None) -> str:
        """Troca `{coluna}` e `{objeto->coluna}` pelos valores."""

        def trocar(achado: re.Match[str]) -> str:
            valor = self._ler(achado[1].removeprefix("$"))
            return to_text(cast(valor) if cast else valor)

        return re.sub(r"\{(.*?)\}", trocar, pattern)

    def evaluate(self, pattern: str) -> float:
        """Calcula uma fórmula com as colunas: `= {preco} * {quantidade}`."""
        return avaliar(self.render(pattern, lambda valor: float(valor or 0)).strip().removeprefix("="))

    def add_attribute(self, attribute: str, writer: Conversor = None, reader: Conversor = None) -> None:
        """Declara a coluna. `writer` e `reader` são função (valor, dados) ou valor fixo."""
        self._attributes.append(attribute)
        self._writers[attribute] = writer
        self._readers[attribute] = reader

    def get_attributes(self) -> list[str]:
        return self._attributes

    def get_attribute_list(self) -> str:
        if not self._attributes:
            return "*"
        return ", ".join(dict.fromkeys((self.PRIMARYKEY, *self._attributes)))

    # --- gravação ------------------------------------------------------------------------------------

    def _conexao(self, metodo: str) -> Connection:
        return exigir_conexao(f"{type(self).__name__}.{metodo}", self.get_entity())

    def _criterio_da_chave(self, id: Any) -> TCriteria:
        criterio = TCriteria()
        criterio.add(TFilter(self.PRIMARYKEY, "=", id, literal=True))
        if self.PREFILTERS:
            criterio.add(TCriteria.create(self.PREFILTERS))
        return criterio

    def _criterio_ativo(self, id: Any) -> TCriteria:
        """Para ler e mudar. Registro excluído logicamente só entra se o objeto foi lido com os excluídos."""
        criterio = self._criterio_da_chave(id)
        if self.DELETEDAT and not self._trashed:
            criterio.add(TFilter(self.DELETEDAT, "IS", None))
        return criterio

    def _colunas_para_gravar(self) -> dict[str, Any]:
        if self._attributes:
            return self.to_array()
        # sem atributos declarados, o que tem get_<coluna> é calculado e não existe na tabela
        return {c: v for c, v in self._data.items() if self._metodo(f"get_{c}") is None}

    def store(self) -> None:
        """Insere ou atualiza, conforme a chave já exista."""
        conn = self._conexao("store")
        antes = self._metodo("on_before_store")
        if antes is not None:
            objeto = StdClass(self._data)
            antes(objeto)
            self._data = dict(objeto)

        pk = self.PRIMARYKEY
        if not self._data.get(pk) or not self.exists(self._data[pk]):
            self._inserir(conn)
        else:
            self._atualizar(conn)

        cache = self.get_cache_control()
        if cache is not None:
            chave = f"{type(self).__name__}[{self._data[pk]}]"
            if not self._pode_ir_para_o_cache():
                cache.del_value(chave)
            elif cache.set_value(chave, self.to_array()):
                TTransaction.log(f"{chave} stored in cache")
        depois = self._metodo("on_after_store")
        if depois is not None:
            depois(StdClass(self.to_array()))

    def _pode_ir_para_o_cache(self) -> bool:
        """O cache é de todos: registro excluído, ou lido junto com os excluídos, fica fora dele."""
        return not self._trashed and not (self.DELETEDAT and self._data.get(self.DELETEDAT))

    def _inserir(self, conn: Connection) -> None:
        pk = self.PRIMARYKEY
        gera_no_banco = False
        if not self._data.get(pk):
            if self.IDPOLICY == "serial":
                self._data.pop(pk, None)
                gera_no_banco = True
            elif self.IDPOLICY == "uuid":
                self._data[pk] = str(uuid.uuid4())
            elif self.IDPOLICY == "uuid7":
                self._data[pk] = _uuid7()
            elif self.IDPOLICY != "max":
                raise NucleoError(
                    _t("Unknown id policy: ^1", f"{type(self).__name__}.IDPOLICY={self.IDPOLICY!r}")
                )
            else:
                if conn.driver == "pgsql":
                    # até o fim da transação: duas ao mesmo tempo leriam o mesmo maior código
                    trava = conn.prepare("SELECT pg_advisory_xact_lock(hashtext(?))")
                    trava.execute([f"{self.get_entity()}.{pk}"])
                self._data[pk] = int(self._extremo("max", com_prefiltros=False) or 0) + 1
        sql = TSqlInsert()
        sql.set_entity(self.get_entity())
        for coluna, valor in self._colunas_para_gravar().items():
            sql.set_row_data(coluna, valor)
        if self.CREATEDAT:
            sql.set_row_data(self.CREATEDAT, agora_texto())
        if self.CREATEDBY:
            sql.set_row_data(self.CREATEDBY, self.get_by_user_session_identificator())
        if self.CREATEDIN:
            sql.set_row_data(self.CREATEDIN, self.get_by_unit_session_identificator())
        self._run_writers(sql.set_row_data)
        resultado = sql.execute(conn, f" RETURNING {pk}" if gera_no_banco else "")
        if gera_no_banco and resultado is not None:
            [linha] = resultado.fetch_all()
            [self._data[pk]] = linha.values()

    def _atualizar(self, conn: Connection) -> None:
        pk = self.PRIMARYKEY
        sql = TSqlUpdate()
        sql.set_entity(self.get_entity())
        sql.set_criteria(self._criterio_ativo(self._data[pk]))
        for coluna, valor in self._colunas_para_gravar().items():
            if coluna not in (pk, self.CREATEDAT):
                sql.set_row_data(coluna, valor, literal=True)
        if self.UPDATEDAT:
            sql.set_row_data(self.UPDATEDAT, agora_texto())
        if self.UPDATEDBY:
            sql.set_row_data(self.UPDATEDBY, self.get_by_user_session_identificator(), literal=True)
        self._run_writers(partial(sql.set_row_data, literal=True))
        resultado = sql.execute(conn)
        if self.DELETEDAT and resultado is not None and not resultado.row_count:
            raise NucleoError(_t("Object ^1 not found in ^2", self._data[pk], self.get_entity()))

    def save(self) -> None:
        self.store()

    def _run_writers(self, gravar: Callable[[str, Any], None]) -> None:
        for atributo, escritor in self._writers.items():
            if callable(escritor):
                gravar(atributo, escritor(self._data.get(atributo), self._data))
            elif escritor is not None:
                gravar(atributo, resolver_sessao(escritor))

    def run_readers(self) -> None:
        for atributo, leitor in self._readers.items():
            if callable(leitor):
                self._data[atributo] = leitor(self._data.get(atributo), self._data)
            elif leitor is not None:
                self._data[atributo] = leitor

    def exists(self, id: Any) -> bool:
        """Diz se a chave existe, contando os excluídos logicamente."""
        if not id:
            return False
        conn = self._conexao("exists")
        sql = TSqlSelect()
        sql.set_entity(self.get_entity())
        sql.add_column(self.PRIMARYKEY)
        sql.set_criteria(self._criterio_da_chave(id))
        resultado = sql.execute(conn)
        return resultado is not None and resultado.fetch() is not None

    # --- leitura -------------------------------------------------------------------------------------

    def reload(self) -> Self | None:
        """Lê de novo do banco e devolve outro objeto."""
        return self.load(self.get_primary_key_value())

    def load(self, id: Any) -> Self | None:
        """Lê pela chave. Devolve None se não existir ou estiver excluído logicamente."""
        antes = self._metodo("on_before_load")
        if antes is not None:
            antes(id)
        depois = self._metodo("on_after_load")
        cache = self.get_cache_control()
        chave = f"{type(self).__name__}[{id}]"
        lido = cache.get_value(chave) if cache is not None else None
        veio_do_cache = bool(lido)
        if veio_do_cache:
            TTransaction.log(f"{chave} loaded from cache")
        else:
            lido = self._ler_do_banco(id)
        if not lido:
            return None

        bruto = StdClass(lido)
        if depois is not None:
            depois(bruto)
        objeto = type(self)()
        objeto._trashed = self._trashed
        objeto.from_array(bruto)
        if not veio_do_cache:
            objeto.run_readers()
            if cache is not None and objeto._pode_ir_para_o_cache():
                if cache.set_value(chave, objeto.to_array()):
                    TTransaction.log(f"{chave} stored in cache")
        return objeto

    def _ler_do_banco(self, id: Any) -> dict[str, Any] | None:
        conn = self._conexao("load")
        sql = TSqlSelect()
        sql.set_entity(self.get_entity())
        sql.add_column(self.get_attribute_list())
        sql.set_criteria(self._criterio_ativo(id))
        resultado = sql.execute(conn)
        return resultado.fetch() if resultado is not None else None

    def load_trashed(self, id: Any) -> Self | None:
        self._trashed = True
        return self.load(id)

    # --- exclusão ------------------------------------------------------------------------------------

    def delete(self, id: Any = None) -> int:
        """Apaga (ou marca como excluído, com DELETEDAT). Devolve quantas linhas mudaram."""
        antes = self._metodo("on_before_delete")
        if antes is not None:
            antes(StdClass(self.to_array()))
        id = id or self.get_primary_key_value()
        conn = self._conexao("delete")
        sql: TSqlUpdate | TSqlDelete
        if self.DELETEDAT:
            sql = TSqlUpdate()
            sql.set_row_data(self.DELETEDAT, agora_texto())
            if self.DELETEDBY:
                sql.set_row_data(self.DELETEDBY, self.get_by_user_session_identificator(), literal=True)
        else:
            sql = TSqlDelete()
        sql.set_entity(self.get_entity())
        sql.set_criteria(self._criterio_ativo(id))
        resultado = sql.execute(conn)
        cache = self.get_cache_control()
        chave = f"{type(self).__name__}[{id}]"
        if cache is not None and cache.del_value(chave):
            TTransaction.log(f"{chave} deleted from cache")
        depois = self._metodo("on_after_delete")
        if depois is not None:
            depois(StdClass(self.to_array()))
        self._data = {}
        return resultado.row_count if resultado is not None else 0

    def restore(self) -> Self:
        """Desfaz a exclusão lógica."""
        if not self.DELETEDAT:
            raise NucleoError(f"{_t('Softdelete is not active')} : {self.get_entity()}")
        pk = self.PRIMARYKEY
        self.with_trashed().where(pk, "=", self.get_primary_key_value()).set(self.DELETEDAT, None).update()
        return self

    # --- chaves extremas -----------------------------------------------------------------------------

    def _extremo(self, funcao: str, com_prefiltros: bool = True) -> Any:
        conn = self._conexao(funcao)
        sql = TSqlSelect()
        sql.add_column(f"{funcao}({self.PRIMARYKEY}) as {self.PRIMARYKEY}")
        sql.set_entity(self.get_entity())
        if self.PREFILTERS and com_prefiltros:
            sql.set_criteria(TCriteria.create(self.PREFILTERS))
        resultado = sql.execute(conn)
        return resultado.fetch_column() if resultado is not None else None

    def get_first_id(self) -> Any:
        return self._extremo("min")

    def get_last_id(self) -> Any:
        return self._extremo("max")

    # --- relações ------------------------------------------------------------------------------------

    def check_dependencies(
        self, class_name: ClasseOuNome, foreign_key: str, id: Any = None, label: str | None = None
    ) -> None:
        """Impede a exclusão de quem tem registros dependentes."""
        classe = resolver_classe(class_name)
        quantos = classe.where(foreign_key, "=", id or self.get_primary_key_value()).count()
        if quantos > 0:
            mensagem = 'Found (^1) records in "^2". Record cannot be deleted'
            raise NucleoError(_t(mensagem, quantos, label or classe.__name__))

    def load_composite(
        self, composite_class: ClasseOuNome, foreign_key: str, id: Any = None, order: str | None = None
    ) -> list[Any]:
        criterio = TCriteria.create({foreign_key: id or self.get_primary_key_value()}, {"order": order})
        return TRepository(composite_class).load(criterio)

    def _chave_estrangeira(self) -> str:
        return AdiantiStringConversion.underscore_from_camel_case(type(self).__name__) + "_id"

    def has_many(
        self,
        composite_class: ClasseOuNome,
        foreign_key: str | None = None,
        primary_key: str | None = None,
        order: str | None = None,
    ) -> list[Any]:
        """Um para muitos. Sem `foreign_key`, usa <classe>_id."""
        valor = self._ler(primary_key or self.PRIMARYKEY)
        return self.load_composite(composite_class, foreign_key or self._chave_estrangeira(), valor, order)

    def filter_many(
        self,
        composite_class: ClasseOuNome,
        foreign_key: str | None = None,
        primary_key: str | None = None,
        order: str | None = None,
    ) -> TRepository:
        """Como has_many, mas devolve o repositório para encadear mais filtros."""
        valor = self._ler(primary_key or self.PRIMARYKEY)
        repositorio = TRepository(composite_class)
        repositorio.set_criteria(
            TCriteria.create({foreign_key or self._chave_estrangeira(): valor}, {"order": order})
        )
        return repositorio

    def _achar_relacao(self, grupo: str, propriedade: str, procurado: Any) -> dict[str, Any] | None:
        declaradas = self._metodo("get_relationships")
        if declaradas is None:
            return None
        nome = _nome(procurado)
        for relacao in declaradas().get(grupo) or ():
            if _nome(relacao.get(propriedade)) == nome:
                return relacao
        return None

    def find_aggregation_for(self, class_name: ClasseOuNome) -> dict[str, Any] | None:
        return self._achar_relacao("aggregations", "model2", class_name)

    def find_composition_for(self, class_name: ClasseOuNome) -> dict[str, Any] | None:
        return self._achar_relacao("compositions", "model", class_name)

    def find_association_for(self, search: Any, property: str = "model") -> dict[str, Any] | None:
        return self._achar_relacao("associations", property, search)

    def find_dependency_for(self, class_name: ClasseOuNome) -> dict[str, Any] | None:
        return self._achar_relacao("dependencies", "model", class_name)

    def delete_composite(
        self, composite_class: ClasseOuNome, foreign_key: str, id: Any, call_object_load: bool = False
    ) -> int:
        criterio = TCriteria.create({foreign_key: id})
        return TRepository(composite_class).delete(criterio, call_object_load)

    def save_composite(
        self,
        composite_class: ClasseOuNome,
        foreign_key: str,
        id: Any,
        objects: Iterable[TRecord] | None,
        call_object_load: bool = False,
    ) -> None:
        """Troca todos os filhos pelos informados."""
        self.delete_composite(composite_class, foreign_key, id, call_object_load)
        for objeto in objects or ():
            objeto[foreign_key] = id
            objeto.store()

    def load_aggregate(
        self,
        aggregate_class: ClasseOuNome,
        join_class: ClasseOuNome,
        foreign_key_parent: str,
        foreign_key_child: str,
        id: Any = None,
    ) -> list[Any]:
        classe = resolver_classe(aggregate_class)
        ligacoes = self.load_composite(join_class, foreign_key_parent, id)
        return [classe(ligacao[foreign_key_child]) for ligacao in ligacoes]

    def load_aggregated_class(self, aggregate_class: ClasseOuNome) -> list[Any] | None:
        """Agregação pelo que está em get_relationships()."""
        relacao = self.find_aggregation_for(aggregate_class)
        if relacao is None:
            return None
        return self.load_aggregate(aggregate_class, relacao["model"], relacao["fkey"], relacao["fkey2"])

    def load_aggregate_ids(
        self,
        aggregate_class: ClasseOuNome,
        join_class: ClasseOuNome,
        foreign_key_parent: str,
        foreign_key_child: str,
        id: Any = None,
    ) -> list[Any]:
        objetos = self.load_aggregate(aggregate_class, join_class, foreign_key_parent, foreign_key_child, id)
        return [objeto.get_primary_key_value() for objeto in objetos]

    def belongs_to_many(
        self,
        aggregate_class: ClasseOuNome,
        join_class: ClasseOuNome | None = None,
        foreign_key_parent: str | None = None,
        foreign_key_child: str | None = None,
    ) -> list[Any]:
        """Muitos para muitos. Sem `join_class`, usa <Classe><Agregada>."""
        agregada = _nome(aggregate_class)
        da_agregada = AdiantiStringConversion.underscore_from_camel_case(agregada) + "_id"
        return self.load_aggregate(
            aggregate_class,
            join_class or type(self).__name__ + agregada,
            foreign_key_parent or self._chave_estrangeira(),
            foreign_key_child or da_agregada,
        )

    def save_aggregate(
        self,
        join_class: ClasseOuNome,
        foreign_key_parent: str,
        foreign_key_child: str,
        id: Any,
        objects: Iterable[TRecord] | None,
    ) -> None:
        """Troca todas as ligações pelas informadas."""
        classe = resolver_classe(join_class)
        self.delete_composite(classe, foreign_key_parent, id)
        for objeto in objects or ():
            ligacao = classe()
            ligacao[foreign_key_parent] = id
            ligacao[foreign_key_child] = objeto.get_primary_key_value()
            ligacao.store()

    # --- consultas de classe -------------------------------------------------------------------------

    @classmethod
    def create(cls, data: Mapping[str, Any]) -> Self:
        objeto = cls()
        objeto.from_array(data)
        objeto.store()
        return objeto

    @classmethod
    def get_objects(
        cls, criteria: TCriteria | None = None, call_object_load: bool = True, with_trashed: bool = False
    ) -> list[Self]:
        return TRepository(cls, with_trashed).load(criteria, call_object_load)

    @classmethod
    def count_objects(cls, criteria: TCriteria | None = None, with_trashed: bool = False) -> int:
        return TRepository(cls, with_trashed).count(criteria)

    @classmethod
    def first(cls, with_trashed: bool = False) -> Self | None:
        return TRepository(cls, with_trashed).order_by(cls.PRIMARYKEY).first()

    @classmethod
    def last(cls, with_trashed: bool = False) -> Self | None:
        return TRepository(cls, with_trashed).last()

    @classmethod
    def first_or_new(cls, filters: Mapping[str, Any] | None = None) -> Self:
        achados = cls.get_objects(TCriteria.create(filters, {"limit": 1}))
        if achados:
            return achados[0]
        novo = cls()
        novo.from_array(filters or {})
        return novo

    @classmethod
    def first_or_create(cls, filters: Mapping[str, Any] | None = None) -> Self:
        objeto = cls.first_or_new(filters)
        objeto.store()
        return objeto

    @classmethod
    def find(cls, id: Any, with_trashed: bool = False) -> Self | None:
        objeto = cls()
        return objeto.load_trashed(id) if with_trashed else objeto.load(id)

    @classmethod
    def _cache_do_atributo(cls, attr: str, with_trashed: bool) -> dict[Any, Any]:
        tudo = _cache_requisicao.get()
        if tudo is None:
            tudo = {}
            _cache_requisicao.set(tudo)
        return tudo.setdefault((cls, attr, with_trashed), {})

    @classmethod
    def find_cache(cls, id: Any, with_trashed: bool = False) -> Self | None:
        """find() que consulta o banco uma vez só por requisição."""
        if id is None:
            return None
        guardados = cls._cache_do_atributo(cls.PRIMARYKEY, with_trashed)
        if id not in guardados:
            guardados[id] = cls.find(id, with_trashed)
        return guardados[id]

    @classmethod
    def find_cache_by(cls, id: Any, attr: str, with_trashed: bool = False) -> Self | None:
        guardados = cls._cache_do_atributo(attr, with_trashed)
        if id not in guardados:
            guardados[id] = TRepository(cls, with_trashed).where(attr, "=", id).first()
        return guardados[id]

    @classmethod
    def pre_cache(cls, collection: Iterable[TRecord] | None, attr: str | None = None) -> None:
        """Deixa uma coleção já lida disponível para find_cache, evitando uma consulta por linha."""
        attr = attr or cls.PRIMARYKEY
        for objeto in collection or ():
            cls._cache_do_atributo(attr, objeto._trashed)[objeto[attr]] = objeto

    @classmethod
    def all(cls, indexed: bool = False, with_trashed: bool = False) -> Any:
        """Lista, ou dicionário pela chave com `indexed=True`."""
        objetos = cls.get_objects(None, False, with_trashed)
        return {objeto.get_primary_key_value(): objeto for objeto in objetos} if indexed else objetos

    @classmethod
    def get_indexed_array(
        cls,
        index_column: str,
        value_column: str | None = None,
        criteria: TCriteria | None = None,
        with_trashed: bool = False,
    ) -> dict[Any, Any]:
        """Dicionário para combos. Aceita coluna ou modelo de texto: `{nome} ({uf})`."""
        return TRepository(cls, with_trashed).get_indexed_array(index_column, value_column, criteria)

    @classmethod
    def select(cls, *columns: Any) -> TRepository:
        return TRepository(cls).select(*columns)

    @classmethod
    def group_by(cls, group: str | list[str]) -> TRepository:
        return TRepository(cls).group_by(group)

    @classmethod
    def where(
        cls, variable: str, operator: str, value: Any, logic_operator: str = TExpression.AND_OPERATOR
    ) -> TRepository:
        return TRepository(cls).where(variable, operator, value, logic_operator)

    @classmethod
    def or_where(cls, variable: str, operator: str, value: Any) -> TRepository:
        return TRepository(cls).or_where(variable, operator, value)

    @classmethod
    def set(cls, column: str, value: Any) -> TRepository:
        return TRepository(cls).set(column, value)

    @classmethod
    def count(cls) -> int:
        return TRepository(cls).count()

    @classmethod
    def order_by(cls, order: str, direction: str = "asc") -> TRepository:
        return TRepository(cls).order_by(order, direction)

    @classmethod
    def take(cls, limit: int) -> TRepository:
        return TRepository(cls).take(limit)

    @classmethod
    def skip(cls, offset: int) -> TRepository:
        return TRepository(cls).skip(offset)

    @classmethod
    def with_trashed(cls) -> TRepository:
        return TRepository(cls, True)


def exigir_conexao(metodo: str, entidade: str) -> Connection:
    conn = TTransaction.get()
    if conn is None:
        raise NucleoError(f"{_t('No active transactions')}: {metodo} {entidade}")
    return conn


def _nome(classe: Any) -> str:
    return classe.__name__ if isinstance(classe, type) else str(classe)


def _uuid7() -> str:
    """UUID que cresce com o tempo (RFC 9562). Usa a hora real: serve à ordem do índice, não à regra."""
    instante = time.time_ns() // 1_000_000
    bits = (instante << 80) | (7 << 76) | (secrets.randbits(12) << 64) | (2 << 62) | secrets.randbits(62)
    return str(uuid.UUID(int=bits))
