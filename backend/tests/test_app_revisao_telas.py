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
def gestora(navegador: Navegador, config_do_app: dict[str, Any]) -> Navegador:
    config_do_app["permission"]["allowed_unit_groups"] = [2]  # o grupo que todos recebem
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


# --- 2. o que o gestor concede ----------------------------------------------------------------------------


def test_2_sem_lista_no_toml_o_gestor_nao_concede_nada(
    gestora: Navegador, config_do_app: dict[str, Any]
) -> None:
    config_do_app["permission"]["allowed_unit_groups"] = []
    colega = criar("colega", (2,))
    dados = {"id": colega, "name": "C", "login": "colega"}
    gestora("SystemUnitUserForm", "on_save", **dados, group_list=["3"], role_list=["1"])
    with TTransaction.open("permission"):
        salvo = SystemUser(colega)
        assert salvo.get_system_user_group_ids() == [2] and salvo.get_system_user_role_ids() == []


def test_2_so_concede_o_que_esta_na_lista(gestora: Navegador, config_do_app: dict[str, Any]) -> None:
    with TTransaction.open("permission"):
        suporte = SystemGroup.create({"name": "Suporte"})
        suporte.add_system_program(programa("SystemUserForm"))
        programa("SystemUserForm").add_system_method_role("on_save", SystemRole(2))
    # o 1 e o Suporte administram: nem na lista valem. O papel 2 abre método de administração
    config_do_app["permission"].update(
        allowed_unit_groups=[1, 2, 3, suporte.id], allowed_unit_roles=["1", "2"]
    )
    colega = criar("colega", (2,))
    dados = {"id": colega, "name": "C", "login": "colega", "role_list": ["1", "2"]}
    dados["email"] = "colega@exemplo.com.br"
    grupos = ["1", "2", "3", str(suporte.id)]
    assert not erros(gestora("SystemUnitUserForm", "on_save", **dados, group_list=grupos))
    with TTransaction.open("permission"):
        salvo = SystemUser(colega)
        assert salvo.get_system_user_group_ids() == [2, 3] and salvo.get_system_user_role_ids() == [1]


def test_2_gestor_nao_muda_os_proprios_grupos(gestora: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["permission"].update(allowed_unit_groups=["3"], allowed_unit_roles=["1"])
    with TTransaction.open("permission"):
        eu = SystemUser.new_from_login("gestora")
        assert eu is not None
    dados = {"id": eu.id, "name": "G", "login": "gestora", "email": eu.email}
    gestora("SystemUnitUserForm", "on_save", **dados, group_list=["3"], role_list=["1"])
    with TTransaction.open("permission"):
        assert SystemUser(eu.id).get_system_user_group_ids() == [2]
        assert SystemUser(eu.id).get_system_user_role_ids() == []


# --- 3. quem está em duas unidades ------------------------------------------------------------------------


def test_3_gestor_nao_alcanca_quem_tem_unidade_que_nao_e_dele(gestora: Navegador) -> None:
    colega = criar("colega")
    with TTransaction.open("permission"):
        SystemUser(colega).add_system_user_unit(SystemUnit(2))
    exigir_fora_do_alcance(gestora, colega, "colega")
    eu = int(usuario_por_login("gestora").id)
    with TTransaction.open("permission"):
        SystemUser(eu).add_system_user_unit(SystemUnit(2))
    assert not erros(gestora("SystemUnitUsersList")) and not linhas(gestora("SystemUnitUsersList"))
    gerir(eu, 1, 2)
    assert not erros(gestora("SystemUnitUserForm", "on_edit", key=colega))  # agora gere as duas


def test_3_unidade_principal_fora_da_lista_tambem_conta(gestora: Navegador) -> None:
    colega = criar("colega")
    with TTransaction.open("permission"):
        SystemUser.where("id", "=", colega).set("system_unit_id", 2).update()
    exigir_fora_do_alcance(gestora, colega, "colega")


def test_3_copia_do_gestor_nao_leva_programa_direto(
    gestora: Navegador, config_do_app: dict[str, Any]
) -> None:
    config_do_app["permission"].update(allowed_unit_groups=["2", "3"], allowed_unit_roles=["1"])
    colega = criar("colega", (2, 3))
    with TTransaction.open("permission"):
        SystemUser(colega).add_system_user_program(SystemProgram(30))
        SystemUser(colega).add_system_user_role(SystemRole(1))
    assert not erros(gestora("SystemUnitUsersList", "on_clone", id=colega))
    with TTransaction.open("permission"):
        copia = SystemUser.new_from_login("colega-clone")
        assert copia is not None
        assert copia.get_system_user_unit_ids() == [1] and copia.get_system_user_group_ids() == [2, 3]
        assert not copia.get_system_user_programs() and copia.get_system_user_role_ids() == [1]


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


# --- 5. tirar a unidade tira o acesso ---------------------------------------------------------------------


def test_5_sem_a_unidade_a_principal_nao_vale(gestora: Navegador) -> None:
    eu = usuario_por_login("gestora")
    colega = criar("colega")
    with TTransaction.open("permission"):
        conn = TTransaction.get()
        assert conn is not None
        conn.prepare("DELETE FROM system_user_unit WHERE system_user_id = ?").execute([eu.id])
    gestora("SystemUnitUsersList")
    assert gestora.status == 401  # cai na hora
    entrar(gestora, "gestora")
    assert erros(gestora("SystemUnitUserForm", "on_edit", key=colega))
    assert erros(gestora("SystemUnitUsersList")) or not linhas(gestora("SystemUnitUsersList"))


def test_5_cadastro_recusa_principal_fora_da_lista(admin: Navegador) -> None:
    bia = criar("bia")
    dados = {"id": bia, "name": "Bia", "login": "bia", "email": "bia@exemplo.com.br", "system_unit_id": "1"}
    assert erros(admin("SystemUserForm", "on_save", **dados, unit_list=["2"]))
    assert erros(admin("SystemUserForm", "on_save", **dados))
    assert not erros(admin("SystemUserForm", "on_save", **dados, unit_list=["1", "2"]))


# --- 6. a própria senha e o próprio e-mail ----------------------------------------------------------------


@pytest.mark.parametrize("mudanca", [SENHAS, {"email": "outro@exemplo.com.br"}])
def test_6_a_propria_conta_muda_so_no_perfil(admin: Navegador, mudanca: dict[str, str]) -> None:
    antes = usuario(1)
    dados = {
        "id": "1",
        "name": "Administrador",
        "login": "admin",
        "email": "admin@exemplo.com.br",
        "group_list": ["1"],
        **mudanca,
    }
    assert "Perfil" in textos(admin("SystemUserForm", "on_save", **dados))
    assert (usuario(1).password, usuario(1).email) == (antes.password, antes.email)


def test_6_gestora_tambem(gestora: Navegador) -> None:
    eu = usuario_por_login("gestora")
    dados = {"id": eu.id, "name": "G", "login": "gestora", "email": eu.email}
    assert "Perfil" in textos(gestora("SystemUnitUserForm", "on_save", **dados, **SENHAS))
    assert "Perfil" in textos(gestora("SystemUnitUserForm", "on_save", **{**dados, "email": ""}))
    assert not erros(gestora("SystemUnitUserForm", "on_save", **dados))


# --- 7. log de alterações ---------------------------------------------------------------------------------


def mudancas() -> list[tuple[Any, ...]]:
    with TTransaction.open("log"):
        return [
            (m.login, m.tablename, m.columnname, m.operation, m.oldvalue or "", m.newvalue or "")
            for m in SystemChangeLog.order_by("id").load()
        ]


def test_7_registra_quem_deu_acesso_a_quem(admin: Navegador) -> None:
    bia = criar("bia")
    antes = len(mudancas())
    dados = {"id": bia, "name": "Bia", "login": "bia", "email": "b@exemplo.com.br", **SENHAS}
    dados["current_password"] = admin.senha
    dados |= {"system_unit_id": "1", "unit_list": ["1"], "group_list": ["1", "2"], "program_list": ["7"]}
    assert not erros(admin("SystemUserForm", "on_save", **dados))
    novas = mudancas()[antes:]
    assert ("admin", "system_users", "email", "changed", "bia@exemplo.com.br", "b@exemplo.com.br") in novas
    assert ("admin", "system_user_group", "system_group_id", "created", "", "1") in novas
    assert ("admin", "system_user_program", "system_program_id", "created", "", "7") in novas
    assert [m[4:] for m in novas if m[2] == "password"] == [("[REDACTED]", "[REDACTED]")]
    # o grupo 2 e a unidade 1 já eram dela: gravar de novo não é mudança
    assert not [m for m in novas if m[1] == "system_user_unit" or m[3] == "deleted"]

    antes = len(mudancas())
    dados = {**dados, "group_list": ["2"], "password": "", "repassword": ""}
    assert not erros(admin("SystemUserForm", "on_save", **dados))
    tirou = [m for m in mudancas()[antes:] if m[2] == "system_group_id"]
    assert tirou == [("admin", "system_user_group", "system_group_id", "deleted", "1", "")]


def test_7_grupos_programas_e_exclusao(admin: Navegador) -> None:
    bia = criar("bia")
    antes = len(mudancas())
    dados = {"id": "3", "name": "Aplicação", "program_list": ["7"], "user_list": [str(bia)]}
    assert not erros(admin("SystemGroupForm", "on_save", **dados))
    novas = {m[1:4] for m in mudancas()[antes:]}
    assert ("system_group_program", "system_program_id", "created") in novas
    assert ("system_user_group", "system_user_id", "created") in novas
    antes = len(mudancas())
    assert not erros(admin("SystemUserList", "delete", id=bia, key=bia))
    novas = {m[1:4] for m in mudancas()[antes:]}
    assert ("system_users", "login", "deleted") in novas
    assert ("system_user_group", "system_group_id", "deleted") in novas


def test_7_preferencia_secreta_nao_aparece(admin: Navegador) -> None:
    admin("SystemPreferenceForm", "on_save", mail_support="s@exemplo.com.br", smtp_pass="muito-secreta")
    valores = [m for m in mudancas() if m[1] == "system_preference"]
    assert "s@exemplo.com.br" in {m[5] for m in valores}
    with TTransaction.open("permission"):
        cifrada = SystemPreference.get_preference("smtp_pass")
    assert cifrada and "[REDACTED]" in {m[5] for m in valores}
    assert not [m for m in valores if m[5] in (cifrada, "muito-secreta")]


# --- 8. senha do SMTP ------------------------------------------------------------------------------------


@pytest.mark.parametrize("campo", ["smtp_host", "smtp_port", "smtp_user"])
def test_8_trocar_o_servidor_zera_a_senha(admin: Navegador, campo: str) -> None:
    dados = {"smtp_host": "ssl://a.exemplo.com.br", "smtp_port": "465", "smtp_user": "u", "smtp_auth": "1"}
    admin("SystemPreferenceForm", "on_save", **dados, smtp_pass="secreta")

    def gravada() -> str | None:
        with TTransaction.open("permission"):
            return SystemPreference.get_preference("smtp_pass")

    admin("SystemPreferenceForm", "on_save", **dados, mail_support="s@exemplo.com.br")
    assert gravada()  # nada do servidor mudou
    outro = {**dados, campo: "587"}
    aviso = admin("SystemPreferenceForm", "on_save", **outro)
    assert not gravada() and "senha do SMTP" in textos(aviso)
    admin("SystemPreferenceForm", "on_save", **dados, smtp_pass="nova")
    assert decifrar(str(gravada()), "system_preference.value:smtp_pass") == "nova"


# --- 9. personificação -----------------------------------------------------------------------------------


def test_9_o_prazo_da_sessao_nao_recomeca(navegador: Navegador, config_do_app: dict[str, Any]) -> None:
    bia = criar("bia")
    config_do_app["permission"]["session_max_hours"] = 2 / 3600
    entrar(navegador, "admin", senha=navegador.senha)
    time.sleep(1.2)
    navegador("SystemUserList", "on_impersonation", id=bia)
    time.sleep(1)
    navegador("WelcomeView")
    assert navegador.status == 401


def test_9_guarda_quem_comecou_e_nao_encadeia(admin: Navegador) -> None:
    caio, bia = criar("caio", (1, 2)), criar("bia")
    admin("SystemUserList", "on_impersonation", id=caio)
    casca = admin.casca()
    assert "admin" in casca["user"]["name"]  # aviso sempre à vista
    assert "Caio" in casca["notice"]["text"] or "caio" in casca["notice"]["text"]
    assert casca["notice"]["action"]["action"]["method"] == "on_end_impersonation"
    assert erros(admin("SystemUserList", "on_impersonation", id=bia))
    dados = {"id": bia, "name": "Bia B", "login": "bia", "email": "nova@exemplo.com.br"}
    assert not erros(admin("SystemUserForm", "on_save", **dados, current_password=SENHA))  # a do Caio
    with TTransaction.open("log"):
        for modelo in (SystemAccessLog, SystemChangeLog, SystemAuthLog):
            ultimo = modelo.order_by("id", "desc").first()
            assert ultimo is not None and ultimo.impersonated_by == "admin", modelo
    assert admin("SystemUserList", "on_reload") and admin.status == 200


def test_9_volta_para_a_propria_conta(admin: Navegador) -> None:
    bia = criar("bia")
    admin("SystemUserList", "on_impersonation", id=bia)
    admin("SystemUserList")
    assert admin.status == 403
    menu = [item["action"]["method"] for item in admin.casca()["user"]["menu"]]
    assert "on_end_impersonation" in menu
    assert not erros(admin("LoginForm", "on_end_impersonation", static="1"))
    casca = admin.casca()
    assert casca["user"]["name"] == "Administrador"
    assert "notice" not in casca
    assert "on_end_impersonation" not in str(casca) and linhas(admin("SystemUserList"))
    # sem personificação, o método não faz nada
    assert erros(admin("LoginForm", "on_end_impersonation", static="1"))


def test_9_cai_se_quem_comecou_perde_o_acesso(admin: Navegador) -> None:
    chefe, bia = criar("chefe", (1, 2)), criar("bia")
    entrar(admin, "chefe")
    admin("SystemUserList", "on_impersonation", id=bia)
    with TTransaction.open("permission"):
        SystemUser.where("id", "=", chefe).set("active", "N").update()
    admin("WelcomeView")
    assert admin.status == 401


# --- 10. e-mail ------------------------------------------------------------------------------------------


@pytest.mark.parametrize("repetido", ["admin@exemplo.com.br", " ADMIN@exemplo.com.br "])
def test_10_email_e_unico_tambem_na_edicao(admin: Navegador, repetido: str) -> None:
    bia = criar("bia")
    dados = {"id": bia, "name": "Bia", "login": "bia", "system_unit_id": "1", "unit_list": ["1"]}
    dados["current_password"] = admin.senha
    assert "Já existe" in textos(admin("SystemUserForm", "on_save", **dados, email=repetido))
    assert usuario(bia).email == "bia@exemplo.com.br"


def test_10_copia_nao_leva_o_email(admin: Navegador) -> None:
    admin("SystemUserList", "on_clone", id=criar("bia"))
    assert usuario_por_login("bia-clone").email is None


def test_10_troca_registra_e_avisa_o_endereco_antigo(admin: Navegador) -> None:
    with TTransaction.open("permission"):
        SystemPreference.set_preference("mail_from", "sistema@exemplo.com.br")
    bia = criar("bia")
    dados = {"id": bia, "name": "Bia", "login": "bia", "system_unit_id": "1", "unit_list": ["1"]}
    dados["current_password"] = admin.senha
    assert not erros(admin("SystemUserForm", "on_save", **dados, email="nova@exemplo.com.br"))
    entrar(admin, "admin", senha=admin.senha)
    perfil = {"name": "Administrador", "email": "chefe@exemplo.com.br", "current_password": admin.senha}
    assert not erros(admin("SystemProfileForm", "on_save", **perfil))
    with TTransaction.open("log"):
        eventos = [
            (e.system_user_id, e.by_user_id) for e in onde(SystemAuthLog, event="email_changed").load()
        ]
    assert eventos == [(bia, 1), (1, 1)]
    with TTransaction.open("communication"):
        avisos = [str(aviso.recipients) + str(aviso.body) for aviso in SystemMailOutbox.order_by("id").load()]
    assert len(avisos) == 2 and "bia@exemplo.com.br" in avisos[0] and "admin@exemplo.com.br" in avisos[1]
    assert "nova@exemplo.com.br" not in avisos[0]  # o antigo dono pode não ser mais a pessoa


def test_10_sem_remetente_a_troca_vale_e_fica_no_log(admin: Navegador) -> None:
    bia = criar("bia")
    dados = {"id": bia, "name": "Bia", "login": "bia", "system_unit_id": "1", "unit_list": ["1"]}
    dados["current_password"] = admin.senha
    assert not erros(admin("SystemUserForm", "on_save", **dados, email="nova@exemplo.com.br"))
    with TTransaction.open("log"):
        assert onde(SystemAuthLog, event="email_changed").count() == 1


# --- 11. último administrador ----------------------------------------------------------------------------


def test_11_o_sistema_nunca_fica_sem_administrador(admin: Navegador) -> None:
    eu = {"id": "1", "name": "Administrador", "login": "admin", "email": "admin@exemplo.com.br"}
    eu |= {"system_unit_id": "1", "unit_list": ["1", "2"]}
    with TTransaction.open("permission"):
        cadastro = programa("SystemUserForm").id
        todos = [p.id for p in SystemGroup(1).get_system_programs() if p.id != cadastro]
    tentativas = [
        ("SystemUserForm", "on_save", {**eu, "group_list": ["2"]}),
        ("SystemGroupForm", "on_save", {"id": "1", "name": "A", "program_list": ["1"], "user_list": ["1"]}),
        ("SystemGroupForm", "on_save", {"id": "1", "name": "A", "program_list": todos, "user_list": ["1"]}),
        ("SystemGroupForm", "on_save", {"id": "1", "name": "A", "user_list": []}),
        ("SystemGroupList", "delete", {"id": "1", "key": "1"}),
        ("SystemProgramList", "delete", {"id": cadastro, "key": cadastro}),
        (
            "SystemProgramForm",
            "on_save",
            {"id": cadastro, "name": "U", "controller": "SystemUserForm", "group_list": []},
        ),
    ]
    for classe, metodo, dados in tentativas:
        assert "administrador" in textos(admin(classe, metodo, **dados)), (classe, metodo, dados)
        with TTransaction.open("permission"):
            assert SystemUser(1).get_system_user_group_ids()[0] == 1
            assert "SystemUserForm" in SystemUser(1).get_programs()


def test_11_com_outro_administrador_pode_sair(admin: Navegador) -> None:
    chefe = criar("chefe", (1, 2))
    eu = {"id": "1", "name": "Administrador", "login": "admin", "email": "admin@exemplo.com.br"}
    eu |= {"system_unit_id": "1", "unit_list": ["1", "2"], "group_list": ["2"]}
    with TTransaction.open("permission"):
        SystemUser.where("id", "=", chefe).set("active", "N").update()
    assert "administrador" in textos(admin("SystemUserForm", "on_save", **eu))  # o outro está inativo
    with TTransaction.open("permission"):
        SystemUser.where("id", "=", chefe).set("active", "Y").update()
    assert not erros(admin("SystemUserForm", "on_save", **eu))
    entrar(admin, "chefe")
    assert not erros(admin("SystemUserList", "delete", id="1", key="1"))
    assert "próprio usuário" in textos(admin("SystemUserList", "on_turn_on_off", id=chefe))
