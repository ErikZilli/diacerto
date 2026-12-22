"""Os 11 achados de docs/revisao/2026-12-22-seguranca-telas.md, um teste ou mais para cada."""

from __future__ import annotations

import time
from typing import Any

import pytest

from app.lib.util.cifra import decifrar
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemPreference import SystemPreference
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemRole import SystemRole
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import onde
from app.model.communication.SystemMailOutbox import SystemMailOutbox
from app.model.log.SystemAccessLog import SystemAccessLog
from app.model.log.SystemAuthLog import SystemAuthLog
from app.model.log.SystemChangeLog import SystemChangeLog
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, erros, navegador, textos
from tests.test_app_telas_admin import SENHA, admin, criar, gerir, linhas, usuario

NOVA = "Trocada#1234"
SENHAS = {"password": NOVA, "repassword": NOVA}


def programa(classe: str) -> SystemProgram:
    achado = SystemProgram.find_by_controller(classe)
    assert achado is not None
    return achado


def entrar(navegador: Navegador, login: str, unidade: int = 1, senha: str = SENHA) -> dict[str, Any]:
    navegador("LoginForm", "on_logout", static="1")
    envelope = navegador.entrar(login, senha, unidade)
    navegador.casca()
    return envelope


def usuario_por_login(login: str) -> SystemUser:
    with TTransaction.open("permission"):
        achado = SystemUser.new_from_login(login)
        assert achado is not None
        return achado


@pytest.fixture
def gestora(navegador: Navegador) -> Navegador:
    gerir(criar("gestora"), 1)
    entrar(navegador, "gestora")
    return navegador


def exigir_fora_do_alcance(gestora: Navegador, id: int, login: str) -> None:
    """Nada que o gestor possa fazer funciona, e a pessoa nem aparece na lista."""
    antes = dict(usuario(id))
    assert login not in {linha["cells"]["login"] for linha in linhas(gestora("SystemUnitUsersList"))}
    dados = {"id": id, "key": id, "name": "X", "login": login, **SENHAS}
    for classe, metodo in (
        ("SystemUnitUserForm", "on_edit"),
        ("SystemUnitUserForm", "on_save"),
        ("SystemUnitUsersList", "on_turn_on_off"),
        ("SystemUnitUsersList", "on_clone"),
        ("SystemUnitUsersList", "on_unlock"),
        ("SystemUnitUsersList", "on_unlock_login"),
        ("SystemUnitUsersList", "on_impersonation"),
        ("SystemUnitUsersList", "delete"),
    ):
        assert erros(gestora(classe, metodo, **dados)), metodo
    assert dict(usuario(id)) == antes
    with TTransaction.open("permission"):
        assert SystemUser.new_from_login(f"{login}-clone") is None


# --- 1. quem administra, por qualquer caminho --------------------------------------------------------------


@pytest.mark.parametrize("caminho", ["direto", "outro grupo", "papel", "fora do grupo 1"])
def test_1_gestor_nao_alcanca_quem_administra(gestora: Navegador, caminho: str) -> None:
    diretor = criar("diretor")
    with TTransaction.open("permission"):
        pessoa, cadastro = SystemUser(diretor), programa("SystemUserForm")
        if caminho == "direto":
            pessoa.add_system_user_program(cadastro)
        elif caminho == "outro grupo":
            grupo = SystemGroup.create({"name": "Suporte"})
            grupo.add_system_program(cadastro)
            pessoa.add_system_user_group(grupo)
        elif caminho == "papel":
            cadastro.add_system_method_role("on_save", SystemRole(1))
            pessoa.add_system_user_role(SystemRole(1))
        else:  # o programa saiu do grupo 1, mas ainda dá acesso
            pessoa.add_system_user_program(cadastro)
            SystemGroup(1).clear_parts()
    exigir_fora_do_alcance(gestora, diretor, "diretor")


# --- 4. gestor de uma unidade, e não da outra -------------------------------------------------------------


def test_4_gestor_da_unidade_1_nao_gere_a_2(navegador: Navegador) -> None:
    gestora = criar("gestora")
    with TTransaction.open("permission"):
        SystemUser(gestora).add_system_user_unit(SystemUnit(2))
    gerir(gestora, 1)
    vizinho = criar("vizinho", unidade=2)
    entrar(navegador, "gestora", unidade=2)
    lista = navegador("SystemUnitUsersList")
    assert erros(lista) or not linhas(lista)
    for metodo in ("on_edit", "on_save"):
        dados = {"id": vizinho, "key": vizinho, "name": "X", "login": "vizinho", **SENHAS}
        assert erros(navegador("SystemUnitUserForm", metodo, **dados)), metodo
    # nem cria gente na unidade em que é só membro
    novo = {"name": "Novo", "login": "novo", **SENHAS}
    assert erros(navegador("SystemUnitUserForm", "on_save", **novo))
    entrar(navegador, "gestora", unidade=1)
    assert not erros(navegador("SystemUnitUsersList"))


def test_4_administrador_diz_de_qual_unidade(admin: Navegador) -> None:
    dados = {"name": "Bia", "login": "bia", **SENHAS, "system_unit_id": "1"}
    assert erros(admin("SystemUserForm", "on_save", **dados, unit_list=["1"], manager_list=["2"]))
    feito = admin("SystemUserForm", "on_save", **dados, unit_list=["1", "2"], manager_list=["2"])
    assert not erros(feito)
    bia = usuario_por_login("bia")
    with TTransaction.open("permission"):
        assert bia.get_managed_unit_ids() == [2] and "SystemUnitUsersList" in bia.get_programs()
    ficha = {"id": bia.id, "name": "Bia", "login": "bia", "system_unit_id": "1", "unit_list": ["1", "2"]}
    assert not erros(admin("SystemUserForm", "on_save", **ficha))
    with TTransaction.open("permission"):
        assert bia.get_managed_unit_ids() == [] and "SystemUnitUsersList" not in bia.get_programs()
