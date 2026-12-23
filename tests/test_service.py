"""Serviços: busca remota assinada, registro por REST e envio de arquivo."""

from __future__ import annotations

import io
from collections.abc import Iterator
from typing import Any

import pytest

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.adianti_core_loader import AdiantiCoreLoader
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import NucleoError, PermissaoNegadaError
from nucleo.core.permissao import metodo_publico
from nucleo.database import TCriteria, TFilter, TTransaction
from nucleo.registry import TSession
from nucleo.service import (
    AdiantiAutocompleteService,
    AdiantiJob,
    AdiantiMultiSearchService,
    AdiantiRecordService,
    AdiantiRestService,
    AdiantiUploaderService,
)
from tests.modelos import Cidade, Cliente, Etiqueta, NotaDaUnidade, criar_tabelas

Busca = AdiantiMultiSearchService
Completar = AdiantiAutocompleteService


@pytest.fixture
def dados(banco: dict[str, Any]) -> None:
    with TTransaction.open("teste") as conn:
        criar_tabelas(conn)
        for id, nome, uf in (
            (1, "Içara", "SC"),
            (2, "Criciúma", "SC"),
            (3, "São Paulo", "SP"),
            (12, "Rio 3", "RJ"),
        ):
            Cidade.create({"id": id, "nome": nome, "uf": uf})


def buscar(valor: Any = None, mask: str | None = None, **opcoes: Any) -> list[list[Any]]:
    """O que o cliente faz: manda o `signed` que recebeu e o que a pessoa digitou."""
    opcoes = {"column": "nome", "order_column": "id", **opcoes}
    assinado = Busca.assinar("teste", Cidade, "id", mask=mask, **opcoes)
    AdiantiMultiSearchService.on_search({"signed": assinado, "value": valor})
    return requisicao_atual().dados


# --- busca remota ------------------------------------------------------------------------------------


def test_busca_por_texto_e_por_codigo(dados: None) -> None:
    assert buscar("paulo") == [[3, "São Paulo"]]
    assert buscar("ri") == [[2, "Criciúma"], [12, "Rio 3"]]
    assert buscar("3") == [[3, "São Paulo"], [12, "Rio 3"]]
    assert buscar("3", id_search=False) == [[12, "Rio 3"]]
    assert buscar("3", only_id_search=True) == [[3, "São Paulo"]]
    assert buscar("paulo são") == []
    assert buscar("são aulo") == [[3, "São Paulo"]]
    assert buscar("9" * 30) == []


def test_busca_mascara_colunas_e_criterio(dados: None) -> None:
    assert buscar("sp", mask="{nome} ({uf})", column="nome, uf") == [[3, "São Paulo (SP)"]]
    criterio = TCriteria()
    criterio.add(TFilter("uf", "=", "SC"))
    assert buscar("ri", criteria=criterio) == [[2, "Criciúma"]]
    assert buscar("Içara", operator="=") == [[1, "Içara"]]


def test_busca_vazia_so_com_min_length_zero(dados: None) -> None:
    assert buscar() == [] and buscar("") == []
    assert [linha[0] for linha in buscar(min_length=0)] == [1, 2, 3, 12]
    assert buscar([1, "3", "x"]) == [[1, "Içara"], [3, "São Paulo"]]


def test_busca_com_chave_em_texto(dados: None) -> None:
    with TTransaction.open("teste"):
        etiqueta = Etiqueta.create({"nome": "Nova"})
    assinado = Busca.assinar("teste", "Etiqueta", "id", "nome")
    for valor, achados in (
        (etiqueta.id, [[etiqueta.id, "Nova"]]),
        ("no", [[etiqueta.id, "Nova"]]),
        ("zz", []),
    ):
        assert Busca.on_search({"signed": assinado, "value": valor}) == achados


def test_valor_digitado_e_sempre_dado(dados: None) -> None:
    for valor in ("' OR 1=1 --", "NOESC:1 OR 1=1", "(SELECT 1)", "{session.login}"):
        assert buscar(valor) == []
        assert buscar(valor, operator="=") == []


def test_busca_recusa_o_que_nao_foi_assinado(dados: None) -> None:
    assinado = Busca.assinar("teste", Cidade, "id", "nome")
    completar = Completar.assinar("teste", Cidade, "nome")
    ruins: tuple[dict[str, Any], ...] = (
        {},
        {"signed": assinado[:-2] + "xx"},
        {"signed": completar},
        {"database": "teste", "model": "Cidade", "key": "id", "column": "nome"},
    )
    for ruim in ruins:
        with pytest.raises(PermissaoNegadaError):
            Busca.on_search({**ruim, "value": "a"})
    with pytest.raises(PermissaoNegadaError):
        Completar.on_search({"signed": assinado, "value": "a"})
    TSession.set_value("login", "outra_pessoa")
    with pytest.raises(PermissaoNegadaError):
        Busca.on_search({"signed": assinado, "value": "a"})


def test_completar_texto(dados: None) -> None:
    def completar(valor: Any, **opcoes: Any) -> Any:
        Completar.on_search({"signed": Completar.assinar("teste", Cidade, "nome", **opcoes), "value": valor})
        return requisicao_atual().dados

    assert completar("ri", order_column="nome") == ["Criciúma", "Rio 3"]
    assert completar("ri", order_column="nome", mask="{nome}/{uf}") == ["Criciúma/SC", "Rio 3/RJ"]
    assert completar("") == []
    with TTransaction.open("teste"):
        Cidade.create({"id": 20, "nome": "Rio 3", "uf": "SC"})
    assert completar("rio") == ["Rio 3"]


# --- registro por REST -------------------------------------------------------------------------------


class CidadeService(AdiantiRecordService):
    DATABASE = "teste"
    ACTIVE_RECORD = Cidade
    ATTRIBUTES = ("nome",)


class ClienteService(AdiantiRecordService):
    DATABASE = "teste"
    ACTIVE_RECORD = Cliente.__name__


class NotaService(AdiantiRecordService):
    DATABASE = "teste"
    ACTIVE_RECORD = NotaDaUnidade


@pytest.fixture
def carregado(monkeypatch: pytest.MonkeyPatch) -> None:
    """O carregador acha a classe do teste como acharia uma da pasta da aplicação."""
    achar = AdiantiCoreLoader.autoload
    monkeypatch.setattr(
        AdiantiCoreLoader,
        "autoload",
        lambda nome: ClienteService if nome == "ClienteService" else achar(nome),
    )


@pytest.fixture
def liberado(carregado: None) -> Iterator[None]:
    AdiantiCoreApplication.set_action_verification(lambda classe, metodo: metodo != "count_all")
    yield
    AdiantiCoreApplication.set_action_verification(None)


def test_registro_le_grava_e_apaga(dados: None) -> None:
    servico = CidadeService()
    assert servico.load({"id": 1}) == {"id": 1, "nome": "Içara"}
    assert servico.store({"data": {"id": 1, "nome": "Içara Nova", "uf": "XX"}}) == {
        "id": 1,
        "nome": "Içara Nova",
    }
    with TTransaction.open("teste"):
        assert Cidade(1).uf == "SC"  # fora de ATTRIBUTES não grava
    novo = servico.store({"data": {"nome": "Rincão"}})
    assert novo == {"id": 13, "nome": "Rincão"}
    servico.delete({"id": 13})
    with pytest.raises(NucleoError):
        servico.load({"id": 13})
    with pytest.raises(NucleoError):
        servico.delete({"id": 13})


def test_registro_lista_filtra_e_conta(dados: None) -> None:
    servico = CidadeService()
    todos = servico.load_all({"order": "id", "direction": "desc", "limit": "2", "offset": 1})
    assert todos == [{"id": 3, "nome": "São Paulo"}, {"id": 2, "nome": "Criciúma"}]
    casos: list[tuple[Any, int]] = [
        ([["nome", "ilike", "%paulo%"]], 1),
        ('[["id", "in", [1, 2, "3"]]]', 3),
        ([["id", "between", [2, 3]]], 2),
        ([["nome", "is", ""]], 0),
        ([["nome", "IS NOT", None], ["id", ">=", 3]], 2),
        ([["nome", "=", "NOESC:nome"]], 0),
        (None, 4),
    ]
    for filtros, quantos in casos:
        assert (
            servico.count_all({"filters": filtros}) == len(servico.load_all({"filters": filtros})) == quantos
        )
    assert servico.count_all({"limit": 1, "order": "id"}) == 4


@pytest.mark.parametrize(
    "param",
    [
        {"filters": [["uf", "=", "SC"]]},
        {"filters": [["1=1 OR id", "=", 1]]},
        {"filters": [["id", "= 1 OR 1 =", 1]]},
        {"filters": [["id", "between", [1]]]},
        {"filters": [["id", "is", "1 OR 1=1"]]},
        {"filters": [["id", "=", {"a": 1}]]},
        {"filters": [["id"]]},
        {"filters": "id"},
        {"order": "uf"},
        {"order": "id; DROP TABLE cidade"},
        {"limit": "-1"},
        {"limit": "x"},
    ],
)
def test_registro_recusa_filtro_e_ordem_fora_do_que_mostra(dados: None, param: dict[str, Any]) -> None:
    with pytest.raises(NucleoError):
        CidadeService().load_all(param)


def test_apagar_varios_exige_filtro(dados: None) -> None:
    servico = CidadeService()
    for param in ({}, {"filters": []}, {"filters": "[]"}):
        with pytest.raises(NucleoError):
            servico.delete_all(param)
    assert servico.delete_all({"filters": [["id", "<=", 2]]}) == 2
    assert servico.count_all({}) == 2


def test_registro_respeita_o_filtro_fixo_do_modelo(dados: None) -> None:
    with TTransaction.open("teste") as conn:
        conn.exec("INSERT INTO nota (id, texto, unidade_id) VALUES (1, 'a', 1), (2, 'b', 2)")
    TSession.set_value("userunitid", 1)
    servico = NotaService()
    assert servico.load({"id": 1})["texto"] == "a"
    for tentativa in (servico.load, servico.delete):
        with pytest.raises(NucleoError):
            tentativa({"id": 2})
    with pytest.raises(Exception):  # noqa: B017  chave repetida: a nota da outra unidade não muda
        servico.store({"data": {"id": 2, "texto": "x"}})
    with TTransaction.open("teste") as conn:
        assert conn.query("SELECT texto FROM nota WHERE id = 2").fetch()["texto"] == "b"


def test_handle_escolhe_pelo_metodo_http(dados: None, liberado: None) -> None:
    def pedir(verbo: str, **param: Any) -> Any:
        requisicao_atual().http_method = verbo  # type: ignore[attr-defined]
        return AdiantiCoreApplication.execute("ClienteService", "handle", {"class": "x", **param}, "rest")

    criado = pedir("POST", nome="Joana", saldo="10.50")
    assert criado["nome"] == "Joana" and criado["id"]
    assert pedir("PUT", id=criado["id"], nome="Joana P.")["nome"] == "Joana P."
    assert pedir("GET", id=criado["id"])["nome"] == "Joana P."
    assert [c["id"] for c in pedir("GET", filters=[["nome", "like", "Joana%"]])] == [criado["id"]]
    with pytest.raises(NucleoError):
        pedir("PUT", nome="sem id")
    with pytest.raises(NucleoError):
        pedir("DELETE")
    pedir("DELETE", id=criado["id"])
    assert pedir("GET") == []
    for verbo in ("PATCH", ""):
        with pytest.raises(NucleoError):
            pedir(verbo)


def test_handle_exige_a_permissao_do_metodo_chamado(dados: None, carregado: None) -> None:
    TSession.set_value("logged", True)
    AdiantiCoreApplication.set_action_verification(lambda classe, metodo: metodo != "delete")
    try:
        requisicao_atual().http_method = "DELETE"  # type: ignore[attr-defined]
        with pytest.raises(PermissaoNegadaError):
            AdiantiCoreApplication.execute("ClienteService", "handle", {"id": 1}, "rest")
    finally:
        AdiantiCoreApplication.set_action_verification(None)


def test_interfaces() -> None:
    assert issubclass(AdiantiRecordService, AdiantiRestService) and isinstance(AdiantiJob, type)
    assert metodo_publico(Busca, "on_search") and not metodo_publico(Busca, "assinar")
    assert not metodo_publico(ClienteService, "_criterio") and metodo_publico(ClienteService, "load_all")


# --- envio -------------------------------------------------------------------------------------------


def test_envio(tmp_path: Any) -> None:
    config = {"general": {"debug": "1"}, "files": {"upload_dir": str(tmp_path), "max_upload_mb": 2}}
    AdiantiApplicationConfig.load(config)
    assinado = AdiantiUploaderService.assinar("foto", ["png"], 1)
    guardado = AdiantiUploaderService.guardar(io.BytesIO(b"x"), "eu.png", "foto", assinado)
    assert guardado["file_name"] == "eu.png" and guardado["upload_id"]
    with pytest.raises(NucleoError):
        AdiantiUploaderService.guardar(io.BytesIO(b"x"), "eu.php", "foto", assinado)
    assert AdiantiUploaderService.get_maximum_file_upload_size() == 2 * 1024 * 1024
    assert AdiantiUploaderService.get_maximum_file_upload_size_formatted() == "2 MB"
    tamanhos = {"10": 10, "2K": 2048, "8m": 8 * 1024**2, "1G": 1024**3, 7: 7}
    for texto, bytes_ in tamanhos.items():
        assert AdiantiUploaderService.convert_size_to_bytes(texto) == bytes_
