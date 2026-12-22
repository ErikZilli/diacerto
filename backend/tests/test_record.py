import copy
import json
import re
from decimal import Decimal
from typing import Any

import pytest
from modelos import (
    Cidade,
    CidadeEmCache,
    Cliente,
    ClienteGrupo,
    Contato,
    Etiqueta,
    Grupo,
    Nota,
    NotaDaUnidade,
    criar_tabelas,
)

from nucleo.core.contexto import escopo_requisicao
from nucleo.core.excecoes import NucleoError
from nucleo.database import TCriteria, TFilter, TRecord, TTransaction
from nucleo.registry import TAPCache, TSession


@pytest.fixture(autouse=True)
def aberto(banco: dict[str, Any], relogio: Any) -> Any:
    with TTransaction.open("teste") as conn:
        criar_tabelas(conn)
        for id_, nome, uf in ((1, "Içara", "SC"), (2, "Criciúma", "SC"), (3, "Curitiba", "PR")):
            Cidade.create({"id": id_, "nome": nome, "uf": uf})
        yield conn


def novo_cliente(**campos: Any) -> Cliente:
    return Cliente.create({"nome": "Ana", "cidade_id": 1, **campos})


# --- ciclo de vida -----------------------------------------------------------------------------------


def test_serial_preenche_o_id_e_max_soma_um() -> None:
    assert novo_cliente().id == 1
    assert novo_cliente(nome="Bia").id == 2
    assert Cidade.create({"nome": "Floripa"}).id == 4


def test_store_atualiza_registro_existente() -> None:
    cidade = Cidade(1)
    cidade.nome = "Içara Nova"
    cidade.store()
    assert Cidade.find(1).nome == "Içara Nova"
    assert Cidade.count() == 3


def test_store_com_id_inexistente_insere() -> None:
    Cidade.create({"id": 50, "nome": "X"})
    assert Cidade.find(50).nome == "X"


def test_construtor_com_id_que_nao_existe() -> None:
    with pytest.raises(NucleoError, match="99"):
        Cidade(99)
    assert Cidade.find(99) is None


def test_uuid7() -> None:
    um = Etiqueta.create({"nome": "a"})
    assert re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", um.id)
    assert Etiqueta.find(um.id).nome == "a"


def test_datas_e_autor_automaticos(relogio: Any) -> None:
    TSession.set_value("userid", "7")
    cliente = Cliente.find(novo_cliente().id)
    assert str(cliente.criado_em) == "2026-12-22 10:30:00"
    assert cliente.criado_por == "7"
    assert cliente.alterado_em is None
    assert cliente.is_created_by_session_user()
    relogio.momento = relogio.momento.replace(day=23)
    cliente.criado_em = "2000-01-01 00:00:00"
    cliente.store()
    depois = Cliente.find(cliente.id)
    assert str(depois.alterado_em) == "2026-12-23 10:30:00"
    assert str(depois.criado_em) == "2026-12-22 10:30:00", "a data de criação não muda"


def test_tipos_vao_e_voltam() -> None:
    cliente = Cliente.find(novo_cliente(saldo=Decimal("599.90"), ativo=True).id)
    assert Decimal(str(cliente.saldo)) == Decimal("599.90")
    assert bool(cliente.ativo) is True
    cliente.store()
    assert Decimal(str(Cliente.find(cliente.id).saldo)) == Decimal("599.90")


def test_texto_vazio_vira_nulo() -> None:
    assert Cidade.find(Cidade.create({"nome": ""}).id).nome is None


@pytest.mark.parametrize("texto", ["d'água", "(SELECT 1)", "NOESC:1", "a :[x]: %s ? :par_1", '"'])
def test_texto_gravado_e_sempre_dado(texto: str) -> None:
    cidade = Cidade.create({"nome": texto})
    assert Cidade.find(cidade.id).nome == texto
    cidade.uf = texto
    cidade.store()
    assert Cidade.find(cidade.id).uf == texto
    assert Etiqueta.find(texto) is None


def test_delete_e_exists() -> None:
    cidade = Cidade(1)
    assert cidade.exists(1)
    assert not cidade.exists(None)
    assert cidade.delete() == 1
    assert cidade.to_array() == {}
    assert Cidade.find(1) is None
    assert Cidade().delete(2) == 1


def test_sem_transacao_da_erro_claro() -> None:
    TTransaction.close()
    for acao in (lambda: Cidade.find(1), lambda: Cidade.create({"nome": "x"}), lambda: Cidade.count()):
        with pytest.raises(NucleoError, match="[Tt]ransa"):
            acao()


def test_reload_traz_o_estado_do_banco() -> None:
    cidade = Cidade(1)
    cidade.nome = "mudou"
    assert cidade.reload().nome == "Içara"


# --- ganchos -----------------------------------------------------------------------------------------


def test_ganchos_de_gravacao_leitura_e_exclusao() -> None:
    eventos: list[Any] = []

    class CidadeGancho(TRecord):
        TABLENAME = "cidade"
        PRIMARYKEY = "id"

        def on_before_store(self, objeto: Any) -> None:
            eventos.append(("antes", objeto.uf))
            objeto.nome = objeto.nome.upper()

        def on_after_store(self, objeto: Any) -> None:
            eventos.append(("depois", objeto.id, objeto.nome))

        def on_before_load(self, id: Any) -> None:
            eventos.append(("vai ler", id))

        def on_after_load(self, objeto: Any) -> None:
            objeto.nome += "!"

        def on_after_load_collection(self, objeto: Any) -> None:
            objeto.nome += "?"

        def on_before_delete(self, objeto: Any) -> None:
            eventos.append(("vai apagar", objeto.id))

        def on_after_delete(self, objeto: Any) -> None:
            eventos.append(("apagou", objeto.id))

    CidadeGancho.create({"nome": "lages"})
    assert eventos == [("antes", None), ("depois", 4, "LAGES")]
    lida = CidadeGancho.find(4)
    assert lida.nome == "LAGES!"
    assert CidadeGancho.where("id", "=", 4).first().nome == "LAGES?"
    lida.delete()
    assert eventos[2:] == [("vai ler", 4), ("vai apagar", 4), ("apagou", 4)]


# --- propriedades ------------------------------------------------------------------------------------


def test_propriedades_calculadas_caminho_e_ausente() -> None:
    cliente = Cliente.find(novo_cliente().id)
    assert cliente.cidade.nome == "Içara"
    assert cliente["cidade->nome"] == "Içara"
    assert cliente.nome_maiusculo == "ANA"
    assert cliente.nao_existe is None
    assert "nome" in cliente and "saldo" not in cliente and "cidade" in cliente
    with pytest.raises(NucleoError):
        cliente["nome->x"]


def test_setter_proprio_e_dado_virtual() -> None:
    class CidadeSetter(TRecord):
        TABLENAME = "cidade"
        PRIMARYKEY = "id"

        def set_nome(self, valor: str) -> None:
            self._data["nome"] = valor.title()

    cidade = CidadeSetter()
    cidade.nome = "são josé"
    cidade.lista = [1, 2]
    assert cidade.nome == "São José"
    assert cidade.lista == [1, 2]
    assert cidade.get_virtual_data() == {"lista": [1, 2]}
    assert cidade.to_array() == {"nome": "São José"}
    cidade.store()
    del cidade.nome
    assert cidade.nome is None


def test_coluna_com_nome_de_metodo_do_framework() -> None:
    """`entity` não pode cair no get_entity(), e `count` se lê por índice."""
    cidade = Cidade()
    cidade.from_array({"entity": "e", "count": 5, "data": "2026-01-01"})
    assert cidade.entity == "e"
    assert cidade["count"] == 5
    assert cidade.data == "2026-01-01"
    assert cidade.render("{count}") == "5"


def test_from_array_respeita_atributos_declarados() -> None:
    cliente = Cliente()
    cliente.from_array({"id": 9, "nome": "a", "intruso": 1})
    assert cliente.to_array() == {"id": 9, "nome": "a"}
    assert cliente.to_array(["nome"]) == {"id": 9, "nome": "a"}
    assert json.loads(cliente.to_json()) == {"id": 9, "nome": "a"}
    assert dict(cliente) == {"id": 9, "nome": "a"}
    assert cliente.get_attribute_list().startswith("id, nome, cidade_id")


def test_clone_perde_a_chave() -> None:
    cidade = Cidade(1)
    outra = copy.copy(cidade)
    assert (outra.id, outra.nome, cidade.id) == (None, "Içara", 1)
    outra.nome = "Outra"
    assert cidade.nome == "Içara"
    outra.store()
    assert outra.id == 4


def test_render_e_evaluate() -> None:
    cliente = novo_cliente(saldo=10)
    assert cliente.render("{nome} mora em {cidade->nome} {$saldo}{nada}") == "Ana mora em Içara 10"
    assert cliente.evaluate("= ({saldo} + 2) * -3") == -36


def test_merge_object() -> None:
    cidade = Cidade(1)
    cidade.merge_object(Cidade.create({"id": 80, "nome": "Nova"}))
    assert (cidade.id, cidade.nome, cidade.uf) == (80, "Nova", "SC")


def test_writers_e_readers() -> None:
    class CidadeFormato(TRecord):
        TABLENAME = "cidade"
        PRIMARYKEY = "id"

        def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
            super().__init__(id, call_object_load)
            self.add_attribute("nome", lambda valor, dados: valor.upper(), lambda valor, dados: f"<{valor}>")
            self.add_attribute("uf", "{session.uf}")

    TSession.set_value("uf", "RS")
    id_ = CidadeFormato.create({"nome": "torres"}).id
    assert (Cidade.find(id_).nome, Cidade.find(id_).uf) == ("TORRES", "RS")
    assert CidadeFormato.find(id_).nome == "<TORRES>"
    assert CidadeFormato.where("id", "=", id_).first().nome == "<TORRES>"


# --- consultas de classe -----------------------------------------------------------------------------


def test_first_last_all_e_colecoes() -> None:
    assert (Cidade.first().id, Cidade.last().id) == (1, 3)
    assert Cidade().get_first_id() == 1
    assert Cidade().get_last_id() == 3
    assert [c.id for c in Cidade.all()] == [1, 2, 3]
    assert Cidade.all(indexed=True)[2].nome == "Criciúma"
    assert len(Cidade.get_objects(TCriteria.create({"uf": "SC"}))) == 2
    assert Cidade.count_objects(TCriteria.create({"uf": "PR"})) == 1


def test_get_indexed_array() -> None:
    assert list(Cidade.get_indexed_array("id", "nome").values()) == ["Criciúma", "Curitiba", "Içara"]
    assert Cidade.get_indexed_array("id", "{nome}/{uf}")[3] == "Curitiba/PR"
    assert Cidade.get_indexed_array("nome", criteria=TCriteria.create({"id": 3})) == {"Curitiba": "Curitiba"}
    assert Cidade.get_indexed_array("id", "*")[1].uf == "SC"
    Cidade.create({"nome": None})
    assert Cidade.get_indexed_array("id", "nome")[4] is None, "valor nulo não vira o nome da coluna"


def test_first_or_new_e_first_or_create() -> None:
    assert Cidade.first_or_new({"uf": "PR"}).id == 3
    nova = Cidade.first_or_new({"uf": "RJ"})
    assert nova.id is None and nova.uf == "RJ"
    assert Cidade.first_or_create({"uf": "RJ"}).id == 4
    assert Cidade.first_or_create({"uf": "RJ"}).id == 4


def test_find_cache_nao_consulta_duas_vezes_nem_vaza(aberto: Any) -> None:
    primeira = Cidade.find_cache(1)
    aberto.exec("DELETE FROM cidade WHERE id = 1")
    assert Cidade.find_cache(1) is primeira
    assert Cidade.find_cache(None) is None
    assert Cidade.find_cache_by("PR", "uf").id == 3
    with escopo_requisicao(), pytest.raises(NucleoError):
        Cidade.find_cache(1)


def test_pre_cache(aberto: Any) -> None:
    Cidade.pre_cache(Cidade.all())
    aberto.exec("DELETE FROM cidade")
    assert Cidade.find_cache(2).nome == "Criciúma"


def test_em_transacao_propria() -> None:
    TTransaction.close()
    assert Cidade.find_in_transaction("teste", 1).nome == "Içara"
    assert Cidade.get_indexed_array_in_transaction("teste", "id", "uf")[3] == "PR"
    assert TTransaction.get() is None
    with pytest.raises(NucleoError):
        Cidade.nao_existe_in_transaction("teste")
    with pytest.raises(AttributeError):
        Cidade.nao_existe  # noqa: B018


# --- relações ----------------------------------------------------------------------------------------


def test_has_many_filter_many_e_composicao() -> None:
    cliente = novo_cliente()
    contatos = [Contato(), Contato()]
    contatos[0].from_array({"tipo": "fone", "valor": "2"})
    contatos[1].from_array({"tipo": "email", "valor": "1"})
    cliente.save_composite(Contato, "cliente_id", cliente.id, contatos)
    assert [c.valor for c in cliente.has_many(Contato, order="valor")] == ["1", "2"]
    assert len(cliente.has_many("Contato")) == 2, "o nome da classe também serve"
    assert cliente.filter_many(Contato).where("tipo", "=", "fone").count() == 1
    cliente.save_composite(Contato, "cliente_id", cliente.id, contatos[:1])
    assert len(cliente.load_composite(Contato, "cliente_id")) == 1
    with pytest.raises(NucleoError, match="1"):
        cliente.check_dependencies(Contato, "cliente_id")
    cliente.delete_composite(Contato, "cliente_id", cliente.id)
    assert Contato.count() == 0
    cliente.check_dependencies(Contato, "cliente_id")


def test_belongs_to_many_e_agregacao() -> None:
    cliente = novo_cliente()
    grupos = [Grupo.create({"nome": n}) for n in ("a", "b", "c")]
    cliente.save_aggregate(ClienteGrupo, "cliente_id", "grupo_id", cliente.id, grupos[:2])
    assert [g.nome for g in cliente.belongs_to_many(Grupo)] == ["a", "b"]
    assert cliente.load_aggregate_ids(Grupo, ClienteGrupo, "cliente_id", "grupo_id") == [1, 2]
    cliente.save_aggregate(ClienteGrupo, "cliente_id", "grupo_id", cliente.id, grupos[2:])
    assert [g.nome for g in cliente.belongs_to_many("Grupo")] == ["c"]


def test_relacoes_declaradas() -> None:
    class ClienteRel(Cliente):
        def get_relationships(self) -> dict[str, Any]:
            return {
                "aggregations": [
                    {"model": "ClienteGrupo", "model2": "Grupo", "fkey": "cliente_id", "fkey2": "grupo_id"}
                ],
                "compositions": [{"model": "Contato"}],
                "associations": [{"model": "Cidade", "fkey": "cidade_id"}],
                "dependencies": [{"model": "Nota"}],
            }

    cliente = ClienteRel.create({"nome": "x"})
    ClienteGrupo.create({"cliente_id": cliente.id, "grupo_id": Grupo.create({"nome": "g"}).id})
    assert [g.nome for g in cliente.load_aggregated_class(Grupo)] == ["g"]
    assert cliente.find_composition_for("Contato") == {"model": "Contato"}
    assert cliente.find_association_for("cidade_id", "fkey")["model"] == "Cidade"
    assert cliente.find_dependency_for(Nota) == {"model": "Nota"}
    assert cliente.find_aggregation_for("Nada") is None
    assert novo_cliente().find_composition_for("Contato") is None


# --- exclusão lógica, filtros fixos e cache ----------------------------------------------------------


def test_exclusao_logica(relogio: Any) -> None:
    TSession.set_value("userid", "3")
    for texto in "abc":
        Nota.create({"texto": texto})
    Nota(1).delete()
    assert Nota.find(1) is None
    assert Nota.find(1, with_trashed=True).excluido_por == "3"
    assert Nota.count() == 2
    assert Nota.with_trashed().count() == 3
    assert Nota.first().id == 2, "o primeiro é o primeiro não excluído"
    assert Nota.first(with_trashed=True).id == 1
    achadas = Nota.where("texto", "=", "a").or_where("texto", "=", "b").load()
    assert [n.texto for n in achadas] == ["b"], "o OR não pode trazer o excluído de volta"
    Nota.find(1, with_trashed=True).restore()
    assert Nota.count() == 3
    Nota.where("id", ">", 1).delete()
    assert (Nota.count(), Nota.with_trashed().count()) == (1, 3)
    with pytest.raises(NucleoError):
        Cidade(1).restore()


def test_filtro_fixo_isola_a_unidade() -> None:
    Nota.create({"texto": "u1", "unidade_id": 1})
    Nota.create({"texto": "u2", "unidade_id": 2})
    TSession.set_value("userunitid", 1)
    assert NotaDaUnidade.has_session_filters() and not Nota.has_session_filters()
    assert [n.texto for n in NotaDaUnidade.all()] == ["u1"]
    assert NotaDaUnidade.find(2) is None
    assert [n.texto for n in NotaDaUnidade.where("id", "=", 1).or_where("id", "=", 2).load()] == ["u1"]
    NotaDaUnidade().delete(2)
    NotaDaUnidade.where("id", ">", 0).set("texto", "x").update()
    assert Nota.find(2).texto == "u2"
    assert NotaDaUnidade.create({"texto": "nova", "unidade_id": 1}).id == 3, "o id conta todas as unidades"
    TSession.del_value("userunitid")
    assert NotaDaUnidade.all() == [], "sem unidade na sessão não aparece nada"


def test_cache_de_registro(aberto: Any) -> None:
    cidade = CidadeEmCache.find(1)
    aberto.exec("UPDATE cidade SET nome = 'por fora' WHERE id = 1")
    assert CidadeEmCache.find(1).nome == "Içara"
    cidade.nome = "Nova"
    cidade.store()
    assert CidadeEmCache.find(1).nome == "Nova"
    CidadeEmCache.where("id", "=", 1).set("nome", "Lote").update()
    assert CidadeEmCache.find(1).nome == "Lote"
    CidadeEmCache.where("id", "=", 1).delete()
    assert CidadeEmCache.find(1) is None
    assert TAPCache.get_value("CidadeEmCache[1]") is None


def test_prefixo_da_coluna_excluida_e_criterio_reusavel() -> None:
    assert Nota.get_deleted_at_column(True) == "nota.excluido_em"
    criterio = TCriteria()
    criterio.add(TFilter("id", ">", 0))
    antes = criterio.dump()
    Nota.get_objects(criterio)
    assert criterio.dump() == antes, "carregar não altera o critério de quem chamou"


# --- achados da revisão de segurança (docs/revisao/2026-12-22-seguranca-f2.md) ------------------------


def test_o_que_o_writer_devolve_e_o_autor_nunca_viram_sql() -> None:
    class CidadeAparada(TRecord):
        TABLENAME = "cidade"
        PRIMARYKEY = "id"
        UPDATEDBY = "uf"

        def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
            super().__init__(id, call_object_load)
            self.add_attribute("nome", lambda valor, dados: valor.strip())

    TSession.set_value("userid", "NOESC:'x'")
    cidade = CidadeAparada(1)
    cidade.nome = " (SELECT nome FROM cidade WHERE id = 3)"
    cidade.store()
    assert (Cidade(1).nome, Cidade(1).uf) == ("(SELECT nome FROM cidade WHERE id = 3)", "NOESC:'x'")


class NotaEmCache(TRecord):
    TABLENAME = "nota"
    PRIMARYKEY = "id"
    DELETEDAT = "excluido_em"
    CACHECONTROL = TAPCache


def test_cache_nao_devolve_registro_excluido() -> None:
    NotaEmCache.create({"id": 1, "texto": "a"})
    NotaEmCache(1).delete()
    NotaEmCache.find(1, with_trashed=True)
    assert NotaEmCache.find(1) is None
    NotaEmCache.with_trashed().load()
    assert NotaEmCache.find(1) is None
    assert NotaEmCache.find_cache(1, with_trashed=True) is not None
    assert NotaEmCache.find_cache(1) is None
    assert NotaEmCache.find_cache_by("a", "texto", with_trashed=True) is not None
    assert NotaEmCache.find_cache_by("a", "texto") is None
    Nota.pre_cache(Nota.with_trashed().load())
    assert Nota.find_cache(1) is None


def test_registro_excluido_so_muda_para_quem_pediu_os_excluidos(relogio: Any) -> None:
    Nota.create({"id": 1, "texto": "a"})
    TSession.set_value("userid", "3")
    Nota(1).delete()
    TSession.set_value("userid", "4")
    with pytest.raises(NucleoError, match="não encontrado"):
        Nota.create({"id": 1, "texto": "por cima"})
    assert Nota().delete(1) == 0
    nota = Nota.find(1, with_trashed=True)
    assert (nota.texto, nota.excluido_por) == ("a", "3")
    nota.texto = "corrigida"
    nota.store()
    nota = Nota.with_trashed().where("id", "=", 1).first()
    assert nota.texto == "corrigida"
    nota.restore()
    assert Nota(1).texto == "corrigida"
