"""Telas de Administração, pela rede: listas, cadastros, permissão e o que o gestor da unidade não pode."""

from __future__ import annotations

import json
from typing import Any

import pytest

from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemRole import SystemRole
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.service.system.SystemProgramService import SystemProgramService
from nucleo.core import AdiantiApplicationLoader
from nucleo.database import TTransaction
from tests.apoio_app import APP, bancos, bancos_vazios
from tests.apoio_telas import (
    Navegador,
    comandos,
    config_do_app,
    destino,
    erros,
    navegador,
    nos,
    textos,
)

SENHA = "Certa#1234"
SENHAS = {"password": "Trocada#1234", "repassword": "Trocada#1234"}
EMAIL_DA_BIA = "bia@exemplo.com.br"
LISTAS = {
    "SystemRoleList": "SystemRoleForm",
    "SystemUnitList": "SystemUnitForm",
    "SystemGroupList": "SystemGroupForm",
    "SystemProgramList": "SystemProgramForm",
    "SystemUserList": "SystemUserForm",
}


@pytest.fixture
def admin(navegador: Navegador) -> Navegador:
    navegador.entrar()
    navegador.casca()
    return navegador


def criar(login: str, grupos: tuple[int, ...] = (2,), unidade: int = 1) -> int:
    with TTransaction.open("permission"):
        usuario = SystemUser.create(
            {
                "name": login.title(),
                "login": login,
                "email": f"{login}@exemplo.com.br",
                "active": "Y",
                "system_unit_id": unidade,
                "password": SystemUser.password_hash(SENHA),
            }
        )
        for grupo in grupos:
            usuario.add_system_user_group(SystemGroup(grupo))
        usuario.add_system_user_unit(SystemUnit(unidade))
        return int(usuario.id)


def gerir(id: int, *unidades: int) -> None:
    """Faz da pessoa gestora destas unidades."""
    with TTransaction.open("permission") as conn:
        pessoa = SystemUser(id)
        for classe in ("SystemUnitUserForm", "SystemUnitUsersList"):
            programa = SystemProgram.find_by_controller(classe)
            assert programa is not None
            if programa.controller not in pessoa.get_programs():
                pessoa.add_system_user_program(programa)
        for unidade in unidades:
            if unidade not in pessoa.get_system_user_unit_ids():
                pessoa.add_system_user_unit(SystemUnit(unidade))
            sql = "UPDATE system_user_unit SET manager = 'Y' WHERE system_user_id = ? AND system_unit_id = ?"
            conn.prepare(sql).execute([id, unidade])


def usuario(id: Any) -> SystemUser:
    with TTransaction.open("permission"):
        return SystemUser(id)


def linhas(envelope: dict[str, Any]) -> list[dict[str, Any]]:
    linhas: list[dict[str, Any]] = nos(envelope["page"], "BootstrapDatagridWrapper")[0]["props"]["rows"]
    return linhas


def valores(envelope: dict[str, Any]) -> dict[str, Any]:
    tipos = ("TEntry", "TCombo", "TCheckList", "TUniqueSearch", "TCheckButton", "TPassword", "TFieldList")
    achados = [no["props"] for tipo in tipos for no in nos(envelope["page"], tipo)]
    return {props["name"]: props.get("value") for props in achados}


@pytest.mark.parametrize(("lista", "cadastro"), LISTAS.items())
def test_lista_abre_filtra_e_leva_ao_cadastro(admin: Navegador, lista: str, cadastro: str) -> None:
    pagina = admin(lista)
    assert linhas(pagina) and not erros(pagina)
    filtros = admin(lista, "on_show_curtain_filters")["page"]
    assert filtros["container"] == "adianti_right_panel" and not nos(filtros, "BootstrapDatagridWrapper")
    ficha = admin(cadastro, "on_edit", key="1")
    assert ficha["page"]["container"] == "adianti_right_panel" and not erros(ficha)
    assert valores(ficha)["id"] in (1, "1")
    assert not erros(admin(cadastro, "on_edit"))
    exportado = admin(lista, "on_export_csv", static="1")
    assert comandos(exportado, "redirect") and not erros(exportado)


def test_busca_rapida_conta_os_filtros_e_limpa(admin: Navegador) -> None:
    achados = admin("SystemProgramList", "on_search", name="papel")
    assert len(linhas(achados)) == 1 and "Filtros (1)" in json.dumps(achados["page"], ensure_ascii=False)
    assert len(linhas(admin("SystemProgramList"))) == 1  # a busca fica guardada
    assert len(linhas(admin("SystemProgramList", "on_clear_filters"))) == 10


def test_enter_na_busca_rapida_aciona_a_lupa(admin: Navegador) -> None:
    lupa = [
        no["props"]
        for no in nos(admin("SystemProgramList")["page"], "TButton")
        if no["props"]["name"] == "find"
    ]
    assert lupa[0]["principal"] is True and lupa[0]["tip"] == "Buscar"


def test_itens_por_pagina(admin: Navegador) -> None:
    troca = admin("SystemProgramList", "on_change_limit", limit="20", static="1")
    assert destino(troca)["class"] == "SystemProgramList"
    assert len(linhas(admin("SystemProgramList", "on_reload"))) == 20
    assert erros(admin("SystemProgramList", "on_change_limit", limit="999999", static="1"))


def test_so_o_administrador_abre(navegador: Navegador) -> None:
    criar("bia")
    navegador.entrar("bia", SENHA)
    navegador.casca()
    for classe in (*LISTAS, *LISTAS.values(), "SystemPreferenceForm", "SystemUnitUsersList"):
        navegador(classe)
        assert navegador.status == 403, classe


def test_papel_grava_edita_e_exclui(admin: Navegador) -> None:
    vazio = admin("SystemRoleForm", "on_save", name="")
    assert "name" in vazio["errors"]["fields"]
    feito = admin("SystemRoleForm", "on_save", name="Papel C", custom_code="c")
    assert destino(feito)["class"] == "SystemRoleList"
    with TTransaction.open("permission"):
        papel = SystemRole.last()
        assert papel["name"] == "Papel C"
    admin("SystemRoleForm", "on_save", id=papel.id, name="Papel D", custom_code="c")
    assert comandos(admin("SystemRoleList", "on_delete", id=papel.id, key=papel.id), "question")
    admin("SystemRoleList", "delete", id=papel.id, key=papel.id)
    with TTransaction.open("permission"):
        assert SystemRole.count() == 2


def test_grupo_guarda_programas_e_usuarios(admin: Navegador) -> None:
    bia = criar("bia", ())
    feito = admin("SystemGroupForm", "on_save", name="Novo", program_list=["29", "30"], user_list=[str(bia)])
    assert not erros(feito)
    with TTransaction.open("permission"):
        grupo = SystemGroup.last()
        assert [p.id for p in grupo.get_system_programs()] == [29, 30]
        assert [u.id for u in grupo.get_system_users()] == [bia]
    assert set(valores(admin("SystemGroupForm", "on_edit", key=grupo.id))["program_list"]) == {"29", "30"}
    assert len(linhas(admin("SystemGroupList", "on_clone", id=grupo.id))) == 5


def test_programa_com_metodo_restrito(admin: Navegador) -> None:
    dados = {"id": "5", "controller": "SystemGroupList", "name": "Grupos", "group_list": ["1"]}
    restricao = [{"method_name": "on_delete", "granted_role": "1"}, {"method_name": "", "granted_role": ""}]
    assert not erros(admin("SystemProgramForm", "on_save", **dados, methods_list=restricao))
    ficha = admin("SystemProgramForm", "on_edit", key="5")
    assert "on_clone" in json.dumps(ficha["page"])
    # vale na hora, até para quem gravou
    admin("SystemGroupList", "on_delete", id="3", key="3")
    assert admin.status == 403
    falso = [{"method_name": "nao_existe", "granted_role": "1"}]
    assert erros(admin("SystemProgramForm", "on_save", **dados, methods_list=falso))


def test_escolher_a_classe_sugere_o_nome(admin: Navegador) -> None:
    trocas = admin("SystemProgramForm", "on_change_controller", controller="PublicView", static="1")
    assert "Public View" in json.dumps(trocas["commands"])
    assert not erros(trocas)


def test_programas_e_tarefas_disponiveis(admin: Navegador) -> None:
    AdiantiApplicationLoader.set_root(APP)
    todos = SystemProgramService.get_programs()
    assert "SystemUserList" in todos and "ListaDoTemplate" not in todos
    novos = SystemProgramService.get_programs(True)
    assert not {"SystemUserList", "LoginForm", "EmptyPage", "SystemRegistrationForm"} & set(novos)
    metodos = SystemProgramService.get_program_methods("SystemUserList")
    assert {"on_delete", "on_impersonation", "on_export_csv"} <= set(metodos)
    assert not [m for m in metodos if m.startswith("_") or m == "set_database"]
    assert any(c.startswith("MyExampleJob::") for c in SystemProgramService.get_cron_service_class_entries())


def test_usuario_novo_entra_no_sistema(navegador: Navegador, admin: Navegador) -> None:
    dados = {"name": "Bia", "login": "bia", "email": "bia@exemplo.com.br", "group_list": ["2"]}
    listas = {"unit_list": ["2"], "role_list": ["1"], "program_list": ["7"], "manager_list": ["2"]}
    assert "Senha" in textos(admin("SystemUserForm", "on_save", **dados))
    senhas = {"password": SENHA, "repassword": SENHA}
    feito = admin("SystemUserForm", "on_save", **dados, **listas, **senhas)
    assert not erros(feito) and destino(feito)["class"] == "SystemUserList", feito
    with TTransaction.open("permission"):
        bia = SystemUser.new_from_login("bia")
        assert bia is not None and bia.active == "Y" and bia.get_system_user_role_ids() == [1]
        programas = {programa.controller for programa in bia.get_system_user_programs()}
    assert programas == {"SystemUnitList", "SystemUnitUserForm", "SystemUnitUsersList"}
    ficha = valores(admin("SystemUserForm", "on_edit", key=bia.id))
    assert ficha["manager_list"] and not ficha["password"]
    repetido = {**dados, "email": "x@exemplo.com.br", "login": "BIA"}
    assert "Já existe" in textos(admin("SystemUserForm", "on_save", **repetido, **senhas))


def test_editar_sem_senha_mantem_a_antiga(admin: Navegador) -> None:
    bia = criar("bia")
    antes = usuario(bia).password
    assert not erros(
        admin("SystemUserForm", "on_save", id=bia, name="Bia B", login="bia", email=EMAIL_DA_BIA)
    )
    depois = usuario(bia)
    assert (depois["name"], depois.password, depois.active) == ("Bia B", antes, "Y")


@pytest.mark.parametrize("mudanca", [SENHAS, {"email": "outro@exemplo.com.br"}, {"email": ""}])
def test_conta_de_outra_pessoa_pede_a_senha_de_quem_muda(admin: Navegador, mudanca: dict[str, str]) -> None:
    bia = criar("bia")
    antes = (usuario(bia).password, usuario(bia).email)
    dados = {"id": bia, "name": "Bia", "login": "bia", "email": EMAIL_DA_BIA, **mudanca}
    assert "sua própria senha" in textos(admin("SystemUserForm", "on_save", **dados))
    assert erros(admin("SystemUserForm", "on_save", **dados, current_password=SENHA))  # é a da Bia
    assert (usuario(bia).password, usuario(bia).email) == antes
    assert not erros(admin("SystemUserForm", "on_save", **dados, current_password=admin.senha))
    assert (usuario(bia).password, usuario(bia).email) != antes


def test_errar_a_propria_senha_conta_tentativa(admin: Navegador) -> None:
    dados = {"id": criar("bia"), "name": "Bia", "login": "bia", "email": EMAIL_DA_BIA, **SENHAS}
    for _ in range(5):
        assert erros(admin("SystemUserForm", "on_save", **dados, current_password="Errada#1234"))
    assert erros(admin("SystemUserForm", "on_save", **dados, current_password=admin.senha))  # bloqueou


def test_gestor_tambem_digita_a_senha_dele(gestora: Navegador) -> None:
    dados = {
        "id": criar("colega"),
        "name": "C",
        "login": "colega",
        "email": "colega@exemplo.com.br",
        **SENHAS,
    }
    assert "sua própria senha" in textos(gestora("SystemUnitUserForm", "on_save", **dados))
    assert not erros(gestora("SystemUnitUserForm", "on_save", **dados, current_password=SENHA))


def test_acoes_da_lista_de_usuarios(admin: Navegador) -> None:
    bia = criar("bia")
    admin("SystemUserList", "on_turn_on_off", id=bia)
    assert usuario(bia).active == "N"
    with TTransaction.open("permission"):
        SystemUser.where("id", "=", bia).set("otp_secret", "segredo").set("active", "Y").update()
    lista = json.dumps(admin("SystemUserList")["page"])
    assert "segredo" not in lista
    admin("SystemUserList", "on_unlock", id=bia)
    assert not usuario(bia).otp_secret
    admin("SystemUserList", "on_clone", id=bia)
    assert "desbloqueado" in textos(admin("SystemUserList", "on_unlock_login", id=bia))
    for metodo in ("on_turn_on_off", "on_impersonation", "delete"):
        assert "próprio usuário" in textos(admin("SystemUserList", metodo, id="1", key="1")), metodo
    admin("SystemUserList", "delete_collection", selected=[str(bia)])
    admin("SystemUserList", "on_turn_on_off", from_url=True, id=bia)
    assert admin.status == 403 and usuario(bia).active == "Y"


def test_entrar_como_outra_pessoa(admin: Navegador) -> None:
    bia = criar("bia")
    admin("SystemProgramList", "on_search", name="papel")
    assert destino(admin("SystemUserList", "on_impersonation", id=bia))["class"] == "EmptyPage"
    assert admin.casca()["user"]["name"] == "Bia (aberta por admin)"
    admin("SystemUserList")
    assert admin.status == 403


def test_exclusao_de_usuario_desligada(admin: Navegador, config_do_app: dict[str, Any]) -> None:
    bia = criar("bia")
    config_do_app["permission"]["user_deletion"] = "0"
    assert erros(admin("SystemUserList", "delete", id=bia, key=bia))
    config_do_app["permission"]["user_deletion"] = "1"
    assert not erros(admin("SystemUserList", "delete", id=bia, key=bia))


@pytest.fixture
def gestora(navegador: Navegador, config_do_app: dict[str, Any]) -> Navegador:
    """Gestora da unidade 1, sem ser administradora. Alcança quem só tem o grupo que todos recebem."""
    config_do_app["permission"]["allowed_unit_groups"] = [2]
    gerir(criar("gestora"), 1)
    navegador.entrar("gestora", SENHA)
    navegador.casca()
    return navegador


def test_gestor_so_ve_a_unidade_dele(gestora: Navegador) -> None:
    colega, de_fora = criar("colega"), criar("fora", unidade=2)
    assert {linha["cells"]["login"] for linha in linhas(gestora("SystemUnitUsersList"))} == {
        "gestora",
        "colega",
    }
    assert not erros(gestora("SystemUnitUserForm", "on_edit", key=colega))
    for classe, metodo in (
        ("SystemUnitUserForm", "on_edit"),
        ("SystemUnitUserForm", "on_save"),
        ("SystemUnitUsersList", "on_turn_on_off"),
        ("SystemUnitUsersList", "on_impersonation"),
        ("SystemUnitUsersList", "delete"),
    ):
        dados = {"id": de_fora, "key": de_fora, "name": "X", "login": "fora"}
        assert erros(gestora(classe, metodo, **dados)), metodo
    assert usuario(de_fora)["name"] == "Fora"


def test_gestor_nao_vira_administrador(gestora: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["permission"]["allowed_unit_groups"] = [1, 2, 3]
    chefe, colega = criar("chefe", (1, 2)), criar("colega", (2, 3))
    dados = {"id": chefe, "name": "Chefe", "login": "chefe", **SENHAS}
    assert "negada" in textos(gestora("SystemUnitUserForm", "on_save", **dados))
    assert erros(gestora("SystemUnitUsersList", "on_impersonation", id=chefe))
    dados = {"id": colega, "name": "Colega", "login": "colega", "email": "colega@exemplo.com.br"}
    assert not erros(gestora("SystemUnitUserForm", "on_save", **dados, group_list=["1", "2"]))
    with TTransaction.open("permission"):
        assert 1 not in SystemUser(colega).get_system_user_group_ids()


def test_gestor_nao_apaga_o_que_a_tela_nao_mostra(gestora: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["permission"]["allowed_unit_groups"] = ["2", "3"]
    colega = criar("colega")
    with TTransaction.open("permission"):
        SystemUser(colega).add_system_user_program(SystemProgram(30))
    dados = {"id": colega, "name": "C", "login": "colega", "email": "colega@exemplo.com.br"}
    feito = gestora("SystemUnitUserForm", "on_save", **dados, group_list=["2", "3"])
    assert not erros(feito)
    with TTransaction.open("permission"):
        salvo = SystemUser(colega)
        assert salvo.get_system_user_unit_ids() == [1] and salvo.get_system_user_group_ids() == [2, 3]
        assert [p.id for p in salvo.get_system_user_programs()] == [30]
