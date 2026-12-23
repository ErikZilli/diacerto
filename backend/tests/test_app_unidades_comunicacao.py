"""Achado 2 de docs/revisao/2026-12-22-seguranca-comunicacao.md: a Comunicação separa as unidades.

Ana (2) e Bia (3) são da unidade 1, e Caio (4) é da 2. O administrador (1) está nas duas.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserUnit import SystemUserUnit
from app.model.apoio import onde
from app.model.communication.documents.SystemDocument import SystemDocument
from app.model.communication.documents.SystemDocumentGroup import SystemDocumentGroup
from app.model.communication.documents.SystemDocumentUser import SystemDocumentUser
from app.model.communication.documents.SystemFolder import SystemFolder
from app.model.communication.documents.SystemFolderGroup import SystemFolderGroup
from app.model.communication.messages.SystemMessage import SystemMessage
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, erros, navegador, nos
from tests.test_app_telas_admin import SENHA, admin, criar
from tests.test_app_telas_comunicacao import mensagem, texto_da
from tests.test_app_telas_documentos import LISTA, ana, documento, ler, pasta, ver


@pytest.fixture
def duas(ana: Navegador) -> Navegador:
    with TTransaction.open("permission"):
        assert SystemUnit.find(2) is not None
        assert SystemUser(3).name == "Bia"
    assert criar("caio", unidade=2) == 4
    return ana


def entrar(tela: Navegador, login: str, unidade: int = 1) -> Navegador:
    tela("LoginForm", "on_logout", static="1")
    if login == "admin":
        tela.entrar()
    else:
        tela.entrar(login, SENHA, unidade)
    tela.casca()
    return tela


def contatos(tela: Navegador) -> list[int]:
    cartoes = nos(tela("SystemContactsList", "on_reload")["page"], "TCardView")
    return sorted(i["id"] for i in cartoes[0]["props"]["items"])


def mandar(tela: Navegador, *para: Any) -> dict[str, Any]:
    dados = {"system_user_to_id": list(para), "subject": "A", "message": "B"}
    return tela("SystemMessageForm", "on_send", static="1", **dados)


def mandadas() -> int:
    with TTransaction.open("communication"):
        return int(SystemMessage.count())


def procurar(tela: Navegador, valor: Any) -> list[int]:
    [campo] = nos(tela("SystemMessageForm", "on_clear")["page"], "TDBMultiSearch") or nos(
        tela("SystemMessageForm", "on_clear")["page"], "TMultiSearch"
    )
    servico = campo["props"]["service"]
    resposta = tela(servico["class"], servico["method"], static="1", **servico["params"], value=valor)
    return sorted(linha[0] for linha in resposta["data"])


def test_contatos_so_de_quem_divide_unidade_e_sem_endereco(duas: Navegador) -> None:
    with TTransaction.open("permission") as conn:
        conn.query("UPDATE system_users SET address = 'Rua das Flores, 10' WHERE id = 3")
    assert contatos(duas) == [1, 2, 3]
    assert "Rua das Flores" not in texto_da(duas("SystemContactsList", "on_reload"))
    assert contatos(entrar(duas, "caio", 2)) == [1, 4]
    assert contatos(entrar(duas, "admin")) == [1, 2, 3, 4]


def test_uma_unidade_em_comum_basta(duas: Navegador) -> None:
    with TTransaction.open("permission"):
        SystemUser(4).add_system_user_unit(SystemUnit(1))
    assert contatos(duas) == [1, 2, 3, 4]
    assert not erros(mandar(duas, "4"))


def test_mensagem_so_para_quem_divide_unidade(duas: Navegador) -> None:
    assert procurar(duas, "a") and 4 not in procurar(duas, "a") and procurar(duas, ["3", "4"]) == [3]
    for para in (["4"], ["3", "4"], ["999"], ["x"]):
        assert erros(mandar(duas, *para))
    assert mandadas() == 0  # nem para a Bia, que estava na mesma lista
    assert not erros(mandar(duas, "3"))
    entrar(duas, "admin")
    assert procurar(duas, ["3", "4"]) == [3, 4] and not erros(mandar(duas, "4"))
    assert mandadas() == 2


def test_mensagem_nao_vai_para_quem_foi_desativado(duas: Navegador) -> None:
    with TTransaction.open("permission") as conn:
        conn.query("UPDATE system_users SET active = 'N' WHERE id = 3")
    assert erros(mandar(duas, "3")) and mandadas() == 0


def test_responder_a_outra_unidade_avisa(duas: Navegador) -> None:
    de_fora, de_dentro = mensagem(system_user_id=4), mensagem()
    assert erros(duas("SystemMessageForm", "on_reply", id=de_fora))
    assert not erros(duas("SystemMessageFormView", "on_view", id=de_fora))
    assert not erros(duas("SystemMessageForm", "on_reply", id=de_dentro))


@pytest.mark.parametrize("tipo", ["file", "folder"])
def test_compartilhar_so_com_quem_divide_unidade(duas: Navegador, tipo: str) -> None:
    tela = "SystemDocumentShareForm" if tipo == "file" else "SystemFolderShareForm"
    modelo = SystemDocument if tipo == "file" else SystemFolder
    id = documento("Plano") if tipo == "file" else pasta("Plano")
    [_, pessoas] = nos(duas(tela, "on_edit", id=id)["page"], "TCheckList")
    assert "Bia" in json.dumps(pessoas) and "Caio" not in json.dumps(pessoas)
    # o grupo 2 é o de todos: só vale para quem a Ana alcança
    duas(tela, "on_save", static="1", id=id, group_list=["2"], user_list=["3", "4"])
    with TTransaction.open("communication"):
        assert modelo(id).get_system_users() == {3: 3}
    assert ver(entrar(duas, "bia"), "shared") == ["Plano"]
    assert ver(entrar(duas, "caio", 2), "shared") == []
    assert erros(duas(LISTA, "on_open", type=tipo, id=id, static="1"))


def test_o_que_ja_estava_compartilhado_cai_ao_sair_da_unidade(duas: Navegador) -> None:
    id, dentro = documento("Solto", dono=3), pasta("Pasta", dono=3)
    documento("Dentro", dono=3, mae=dentro)
    with TTransaction.open("communication"):
        SystemDocumentUser.create({"document_id": id, "system_user_id": 2})
        SystemFolderGroup.create({"system_folder_id": dentro, "system_group_id": 2})
    assert ver(duas, "shared") == ["Pasta", "Solto"]
    assert ver(duas, path=dentro)[-1] == "Dentro"
    assert not erros(duas(LISTA, "on_bookmark", type="file", id=id, static="1"))
    with TTransaction.open("permission"):
        onde(SystemUserUnit, system_user_id=3).update({"system_unit_id": 2})
    assert ver(duas, "shared") == ver(duas, "bookmark") == []
    assert erros(duas(LISTA, "on_load", path=dentro)) and erros(duas(LISTA, "on_view", id=id))
    assert ler(SystemDocument, id).system_user_id == 3


def test_o_que_o_administrador_compartilha_chega_a_todos(duas: Navegador) -> None:
    id = documento("Aviso geral", dono=1)
    do_caio = documento("Do Caio", dono=4)
    with TTransaction.open("communication"):
        SystemDocumentGroup.create({"document_id": id, "system_group_id": 2})
        SystemDocumentUser.create({"document_id": do_caio, "system_user_id": 1})
    assert ver(entrar(duas, "caio", 2), "shared") == ["Aviso geral"]
    assert ver(entrar(duas, "admin"), "shared") == ["Do Caio"]


def test_sem_multiunidade_todos_se_alcancam(duas: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["general"]["multiunit"] = "0"
    assert contatos(duas) == [1, 2, 3, 4] and not erros(mandar(duas, "4"))
