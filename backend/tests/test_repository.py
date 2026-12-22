from decimal import Decimal
from typing import Any

import pytest
from modelos import Cidade, Cliente, Nota, criar_tabelas

from nucleo.core.excecoes import NucleoError
from nucleo.database import TCriteria, TFilter, TRepository, TTransaction


@pytest.fixture(autouse=True)
def aberto(banco: dict[str, Any], relogio: Any) -> Any:
    with TTransaction.open("teste") as conn:
        criar_tabelas(conn)
        for nome, uf in (("Içara", "SC"), ("Criciúma", "SC"), ("Curitiba", "PR"), ("Rio", "RJ")):
            Cidade.create({"nome": nome, "uf": uf})
        for nome, cidade, saldo in (("Ana", 1, 10), ("Bia", 1, 20), ("Caio", 3, 30)):
            Cliente.create({"nome": nome, "cidade_id": cidade, "saldo": saldo})
        yield conn


def ids(colecao: list[Any]) -> list[int]:
    return [objeto.id for objeto in colecao]


def test_encadeamento() -> None:
    assert ids(Cidade.where("uf", "=", "SC").order_by("id", "desc").load()) == [2, 1]
    assert ids(Cidade.where("uf", "=", "PR").or_where("uf", "=", "RJ").order_by("id").get()) == [3, 4]
    assert ids(Cidade.order_by("id").take(2).skip(1).load()) == [2, 3]
    assert ids(Cidade.order_by("id").skip(3).load()) == [4]
    assert ids(Cidade.where("id", "between", [2, 3]).order_by("id").load()) == [2, 3]
    assert ids(Cidade.where("id", "in", [1, 4]).order_by("id").load()) == [1, 4]
    assert ids(Cidade.where("nome", "like", "C%").order_by("id").load()) == [2, 3]
    assert Cidade.where("id", "in", []).load() == []


def test_first_last_nao_mudam_o_repositorio() -> None:
    repo = Cidade.where("uf", "=", "SC")
    assert (repo.first().id, repo.last().id) == (1, 2)
    assert len(repo.load()) == 2
    assert Cidade.where("uf", "=", "XX").first() is None


def test_count_ignora_ordem_e_pagina() -> None:
    criterio = TCriteria.create({"uf": "SC"}, {"order": "nome", "limit": 1, "offset": 1})
    assert TRepository(Cidade).count(criterio) == 2
    assert criterio.get_property("limit") == 1


def test_select_de_colunas() -> None:
    cidade = Cidade.select("id", "nome").where("id", "=", 1).first()
    assert cidade.to_array() == {"id": 1, "nome": "Içara"}
    assert Cidade.select(["id"]).first().to_array() == {"id": 1}


def test_update_e_delete_em_lote() -> None:
    assert Cidade.where("uf", "=", "SC").set("nome", "x").update() == 2
    assert Cidade.set("uf", "ZZ").where("id", "=", 4).update() == 1
    assert Cidade.where("uf", "=", "ZZ").update({"nome": "NOESC:nome || '!'"}) == 1
    assert Cidade.find(4).nome == "Rio!"
    assert Cidade.where("uf", "=", "ZZ").delete() == 1
    assert Cidade.count() == 3


def test_delete_com_objetos_dispara_os_ganchos() -> None:
    apagados: list[int] = []

    class CidadeAvisa(Cidade):
        def on_before_delete(self, objeto: Any) -> None:
            apagados.append(objeto.id)

    TRepository(CidadeAvisa).where("id", "in", [2, 4]).delete(call_object_load=True)
    assert sorted(apagados) == [2, 4]
    assert Cidade.count() == 2


def test_join() -> None:
    repo = (
        TRepository(Cliente)
        .select(["cliente.id", "cliente.nome", "cidade.nome as cidade_nome"])
        .join("cidade", {"cidade.id": "cliente.cidade_id"})
        .where("cidade.uf", "=", "PR")
    )
    assert repo.get_entity() == "cliente INNER JOIN cidade ON cidade.id = cliente.cidade_id"
    assert repo.get_entity(with_joins=False) == "cliente"
    [cliente] = repo.load()
    assert (cliente["nome"], cliente["cidade_nome"]) == ("Caio", "Curitiba")


def test_agregacoes() -> None:
    assert Decimal(str(Cliente.where("cidade_id", "=", 1).sum_by("saldo"))) == 30
    assert float(Cliente.avg_by("saldo")) == 20
    assert float(Cliente.min_by("saldo")) == 10
    assert Cliente.max_by("saldo", "maior", lambda v: f"R$ {int(v)}") == "R$ 30"
    assert Cliente.count_distinct_by("cidade_id") == 2
    assert Cliente.where("id", "=", -1).count_by("id") == 0


def test_agregacao_por_grupo() -> None:
    linhas = (
        Cliente.group_by("cidade_id").order_by("cidade_id").count_by_and("id", "qtd").sum_by("saldo", "total")
    )
    assert [(li.cidade_id, li.qtd, int(li.total)) for li in linhas] == [(1, 2, 30), (3, 1, 30)]
    [unica] = (
        Cliente.where("cidade_id", "=", 3).group_by(["cidade_id"]).add_aggregate("max", "id", "m").aggregate()
    )
    assert unica.m == 3


def test_transformacoes_e_filtro() -> None:
    vistos: list[str] = []
    Cidade.order_by("id").transform(lambda c: vistos.append(c.nome))
    assert vistos[0] == "Içara"
    assert ids(Cidade.order_by("id").filter(lambda c: c.id > 2)) == [3, 4]
    assert Cidade.where("id", "=", 1).transform_column("nome", str.upper).first().nome == "IÇARA"
    assert TRepository.get_collection_attribute(Cidade.order_by("id").load(), "uf") == [
        "SC",
        "SC",
        "PR",
        "RJ",
    ]


def test_indexado_sem_ordem_vem_ordenado_pelo_valor() -> None:
    assert list(Cidade.where("uf", "=", "SC").get_indexed_array("id", "nome")) == [2, 1]
    assert list(Cidade.order_by("id").get_indexed_array("id", "nome")) == [1, 2, 3, 4]


def test_criterio_dump_e_novo_objeto() -> None:
    repo = Nota.where("id", "=", 1)
    assert repo.dump() == "((id = 1) AND excluido_em IS NULL)"
    assert isinstance(repo.new_object(), Nota)
    repo = TRepository("Cidade").add_filter(TFilter("id", "=", 2))
    assert ids(repo.load_static()) == [2]
    repo.set_criteria(TCriteria.create({"id": 3}))
    assert ids(repo.load()) == [3]


def test_load_sobrescrito_e_chamado() -> None:
    class CidadeComposta(Cidade):
        def load(self, id: Any) -> Any:
            self.extra = [id]
            return super().load(id)

    assert CidadeComposta.where("id", "=", 1).first().extra == [1]
    assert CidadeComposta.where("id", "=", 1).first(call_object_load=False).extra is None


def test_classe_invalida() -> None:
    with pytest.raises(NucleoError):
        TRepository("NaoExiste")
    with pytest.raises(NucleoError):
        TRepository(dict)  # type: ignore[arg-type]
