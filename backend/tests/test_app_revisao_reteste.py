"""Itens 2, 3 e 4 de docs/revisao/2026-12-23-seguranca-reteste.md."""

from __future__ import annotations

import json
from typing import Any

import pytest

from app.database.migracoes import migrar
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemRole import SystemRole
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import onde
from app.model.communication.documents.SystemDocument import SystemDocument
from app.model.communication.messages.SystemMessage import SystemMessage
from app.model.communication.particular import tabelas_particulares
from app.model.log.SystemRequestLog import SystemRequestLog
from app.model.log.SystemSqlLog import SystemSqlLog
from app.service.auth.SystemUnitManagerService import SystemUnitManagerService
from app.service.log.SystemSqlLogService import SystemSqlLogService
from nucleo.database import TConnection, TTransaction
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, erros, navegador, nos
from tests.test_app_revisao_telas import entrar, exigir_fora_do_alcance, gestora, programa, usuario_por_login
from tests.test_app_telas_admin import admin, criar, gerir, linhas
from tests.test_app_telas_servidor import texto

TEXTO = "SEGREDO-DA-ANA"


# --- 2. na conta de outra pessoa -------------------------------------------------------------------------


@pytest.fixture
def na_conta_da_bia(gestora: Navegador) -> tuple[Navegador, int]:
    bia = criar("bia")
    assert not erros(gestora("SystemUnitUsersList", "on_impersonation", id=bia))
    gestora.casca()
    assert not erros(gestora("WelcomeView")) and gestora.status == 200
    return gestora, bia


@pytest.mark.parametrize("caminho", ["grupo", "programa", "papel"])
def test_2_a_pessoa_vira_administradora_e_o_gestor_cai(
    na_conta_da_bia: tuple[Navegador, int], caminho: str
) -> None:
    tela, bia = na_conta_da_bia
    with TTransaction.open("permission"):
        pessoa, cadastro = SystemUser(bia), programa("SystemUserForm")
        if caminho == "grupo":
            pessoa.add_system_user_group(SystemGroup(1))
        elif caminho == "programa":
            pessoa.add_system_user_program(cadastro)
        else:
            cadastro.add_system_method_role("on_save", SystemRole(1))
            pessoa.add_system_user_role(SystemRole(1))
    tela("SystemUserForm", "on_edit", key=1)
    assert tela.status == 401
    tela("WelcomeView")
    assert tela.status == 401


@pytest.mark.parametrize("perda", ["gestão", "tela", "unidade", "papel do método"])
def test_2_quem_perde_a_gestao_sai_da_conta_da_outra(
    na_conta_da_bia: tuple[Navegador, int], perda: str
) -> None:
    tela, _ = na_conta_da_bia
    eu = usuario_por_login("gestora").id
    with TTransaction.open("permission") as conn:
        lista = programa("SystemUnitUsersList")
        if perda == "gestão":
            conn.prepare("UPDATE system_user_unit SET manager = NULL WHERE system_user_id = ?").execute([eu])
        elif perda == "tela":
            conn.prepare(
                "DELETE FROM system_user_program WHERE system_user_id = ? AND system_program_id = ?"
            ).execute([eu, lista.id])
        elif perda == "unidade":
            conn.prepare("DELETE FROM system_user_unit WHERE system_user_id = ?").execute([eu])
        else:
            lista.add_system_method_role("on_impersonation", SystemRole(2))
    tela("WelcomeView")
    assert tela.status == 401


def test_2_administrador_que_deixa_de_ser_tambem_sai(admin: Navegador) -> None:
    chefe, bia = criar("chefe", (1, 2)), criar("bia", (1, 2))
    entrar(admin, "chefe")
    assert not erros(admin("SystemUserList", "on_impersonation", id=bia))  # quem administra pode
    admin("SystemUserList")
    assert admin.status == 200
    with TTransaction.open("permission") as conn:
        sql = "DELETE FROM system_user_group WHERE system_user_id = ? AND system_group_id = 1"
        conn.prepare(sql).execute([chefe])
    admin("SystemUserList")
    assert admin.status == 401


def test_2_quem_segue_gestor_volta_para_a_propria_conta(na_conta_da_bia: tuple[Navegador, int]) -> None:
    tela, _ = na_conta_da_bia
    assert not erros(tela("LoginForm", "on_end_impersonation", static="1"))
    assert tela.casca()["user"]["role"] == "gestora"


# --- 3. conteúdo particular ------------------------------------------------------------------------------


def test_3_com_um_banco_so_a_comunicacao_continua_escondida(admin: Navegador) -> None:
    """Como em um PostgreSQL só para os três: a tabela aparece também embaixo dos outros nomes."""
    with TTransaction.open("permission") as conn:
        migrar("communication")
        conn.prepare("INSERT INTO system_message (subject) VALUES (?)").execute([TEXTO])
        conn.prepare("INSERT INTO system_message_text (id, message) VALUES (?, ?)").execute([1, TEXTO])
        conn.prepare("INSERT INTO system_document (title, content) VALUES (?, ?)").execute([TEXTO, TEXTO])
    for tabela in ("system_message", "system_message_text", "system_document"):
        for extra in ({}, {"search": TEXTO}, {"order": "id"}):
            resposta = admin("SystemDataBrowser", "on_reload", table=f"permission.{tabela}", **extra)
            pagina = texto(resposta)
            assert not erros(resposta) and "1 registros" in pagina and "particular" in pagina
    aberta = str(admin("SystemDataBrowser", "on_reload", table="permission.system_message"))
    assert TEXTO not in aberta
    assert "admin@exemplo.com.br" in texto(
        admin("SystemDataBrowser", "on_reload", table="permission.system_users")
    )


def test_3_a_lista_sai_das_migracoes_da_comunicacao() -> None:
    tabelas = tabelas_particulares()
    assert {"system_message", "system_message_text", "system_document", "system_mail_outbox"} <= tabelas
    assert not {"system_users", "system_request_log", "migracao"} & tabelas


def _corpos() -> str:
    with TTransaction.open("log"):
        return str([registro.to_array() for registro in SystemRequestLog.order_by("id").load()])


def test_3_o_log_de_requisicoes_nao_guarda_o_que_a_pessoa_escreveu(
    admin: Navegador, config_do_app: dict[str, Any]
) -> None:
    config_do_app["general"].update(request_log="1", request_log_types="web")
    bia = criar("bia")
    dados = {"system_user_to_id": [str(bia)], "subject": TEXTO, "message": f"<p>{TEXTO}</p>"}
    assert not erros(admin("SystemMessageForm", "on_send", static="1", **dados))
    admin("SystemDriveDocumentCreateForm", "on_save", static="1", title=TEXTO, content=TEXTO)
    admin("SystemDriveList", "on_reload", search=TEXTO)
    admin("SystemMessageFormView", "on_view", id=1)
    admin("SystemUserList", "on_reload", obs="continua-no-log")
    corpos = _corpos()
    assert TEXTO not in corpos and "SystemMessageForm" in corpos and "continua-no-log" in corpos
    with TTransaction.open("log"):
        [visto] = onde(SystemRequestLog, class_name="SystemMessageFormView").load()
    assert json.loads(visto.request_body)["id"] in (1, "1")  # qual registro, sim; o que está nele, não


def test_3_o_log_de_sql_guarda_so_a_tabela(bancos: Any) -> None:
    for banco in ("communication", "permission"):
        info = TConnection.get_database_info(banco)
        assert info is not None
        TConnection.set_database_info(banco, {**info, "slog": "SystemSqlLogService"})
    with TTransaction.open("communication"):
        mensagem = SystemMessage.create({"system_user_to_id": 9, "subject": TEXTO, "message": TEXTO})
        mensagem.message = TEXTO * 2
        mensagem.store()
        SystemDocument.create({"title": TEXTO, "content": TEXTO})
        onde(SystemMessage, subject=TEXTO).delete()
    with TTransaction.open("permission"):
        SystemGroup.create({"name": "Vendas"})
    with TTransaction.open("log"):
        comandos = [linha.sql_command for linha in SystemSqlLog.order_by("id").load()]
    assert TEXTO not in str(comandos) and "Vendas" in comandos[-1]
    assert comandos[0] == "INSERT INTO system_message [REDACTED]"
    assert {"UPDATE system_message [REDACTED]", "DELETE FROM system_message [REDACTED]"} <= set(comandos)


@pytest.mark.parametrize(
    "comando",
    [
        f"INSERT OR REPLACE INTO system_message VALUES ('{TEXTO}')",
        f'UPDATE "public"."system_document" SET content = \'{TEXTO}\'',
        f"INSERT INTO copia SELECT '{TEXTO}' FROM system_message",
    ],
)
def test_3_outras_formas_de_escrever_o_comando(bancos: Any, comando: str) -> None:
    with TTransaction.open("permission"):
        TTransaction.set_logger(SystemSqlLogService())
        TTransaction.log(comando)
    with TTransaction.open("log"):
        [linha] = SystemSqlLog.order_by("id").load()
    assert TEXTO not in linha.sql_command and linha.sql_command.endswith("[REDACTED]")


# --- 4. só quem tem tudo dentro do que o gestor pode dar ---------------------------------------------------


@pytest.mark.parametrize("fora", ["grupo", "papel"])
def test_4_grupo_ou_papel_fora_da_lista_tira_do_alcance(
    gestora: Navegador, config_do_app: dict[str, Any], fora: str
) -> None:
    config_do_app["permission"].update(allowed_unit_groups=[2], allowed_unit_roles=[1])
    colega = criar("colega")
    with TTransaction.open("permission"):
        SystemUser(colega).add_system_user_role(SystemRole(1))
    assert "colega" in {linha["cells"]["login"] for linha in linhas(gestora("SystemUnitUsersList"))}
    with TTransaction.open("permission"):
        pessoa = SystemUser(colega)
        if fora == "grupo":
            pessoa.add_system_user_group(SystemGroup.create({"name": "Financeiro"}))
        else:
            pessoa.add_system_user_role(SystemRole(2))
    exigir_fora_do_alcance(gestora, colega, "colega")


def test_4_sem_lista_so_alcanca_quem_nao_tem_grupo(gestora: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["permission"].update(allowed_unit_groups=[], allowed_unit_roles=[])
    criar("livre", ())
    exigir_fora_do_alcance(gestora, criar("colega", (2,)), "colega")
    # a própria pessoa continua se vendo, com os grupos que tiver
    vistos = {linha["cells"]["login"] for linha in linhas(gestora("SystemUnitUsersList"))}
    assert vistos == {"gestora", "livre"}


def test_4_de_fabrica_o_gestor_cuida_do_usuario_comum(gestora: Navegador) -> None:
    colega = criar("colega")
    assert not erros(gestora("SystemUnitUserForm", "on_edit", key=colega))
    dados = {"id": colega, "name": "Colega B", "login": "colega", "email": "colega@exemplo.com.br"}
    assert not erros(gestora("SystemUnitUserForm", "on_save", **dados, group_list=["2"]))
    with TTransaction.open("permission"):
        assert SystemUnitManagerService.get_grantable_group_ids() == {2}
        assert SystemUnitManagerService.get_grantable_role_ids() == set()


def test_4_grupo_novo_derruba_quem_esta_na_conta(na_conta_da_bia: tuple[Navegador, int]) -> None:
    tela, bia = na_conta_da_bia
    with TTransaction.open("permission"):
        SystemUser(bia).add_system_user_group(SystemGroup(3))
    tela("WelcomeView")
    assert tela.status == 401


def test_lista_da_unidade_diz_de_qual_unidade_e(gestora: Navegador) -> None:
    [cartao] = nos(gestora("SystemUnitUsersList")["page"], "THtmlRenderer")
    with TTransaction.open("permission"):
        assert cartao["props"]["data"]["unit_name"] == SystemUnit(1).name
