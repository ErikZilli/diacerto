"""Um teste por achado de docs/revisao/2026-12-22-seguranca-ferramentas.md."""

from __future__ import annotations

from typing import Any

import pytest

from app.model.communication.messages.SystemMessage import SystemMessage
from app.model.log.SystemAuthLog import SystemAuthLog
from app.service.system.SystemDatabaseInformationService import SystemDatabaseInformationService
from nucleo.core.excecoes import BancoError
from nucleo.core.sigilo import nome_secreto
from nucleo.database import TTransaction
from nucleo.database.tsql_statement import literal_para_log
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, erros, navegador, textos
from tests.test_app_telas_admin import admin
from tests.test_app_telas_servidor import texto

ABRIR = ("SystemDataBrowser", "on_reload")

# --- 1. segredo pelo nome --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "nome",
    "chave_api chave_privada private_key privateKey access_key rest_key encryption_key webhook_url api hash"
    " connection_string password_hash salt seed dsn RSAKey API_KEY apikey key keys pin cvv otp".split(),
)
def test_1_segredo_e_reconhecido_pelo_nome(nome: str) -> None:
    assert nome_secreto(nome) and literal_para_log(nome, "S3GR3DO") == "'[REDACTED]'"


@pytest.mark.parametrize(
    "nome",
    "primarykey pkvalue author shipping keyboard monkey capital rapido hashtag salto connection_name"
    " system_user_id class_name description tablename".split(),
)
def test_1_nome_comum_continua_visivel(nome: str) -> None:
    assert not nome_secreto(nome)


def test_1_dados_do_banco_esconde_a_chave_de_um_servico(admin: Navegador) -> None:
    with TTransaction.open("permission") as conn:
        conn.exec("CREATE TABLE servico (id integer, nome text, chave_api text, rest_key text)")
        conn.exec("INSERT INTO servico VALUES (1, 'pagamento', 'S3GR3DO-A', 'S3GR3DO-B')")
    pagina = texto(admin(*ABRIR, table="permission.servico"))
    assert "pagamento" in pagina and "S3GR3DO" not in pagina
    procura = texto(admin(*ABRIR, table="permission.servico", search="S3GR3DO"))
    assert "pagamento" not in procura


# --- 2. conteúdo particular e registro -------------------------------------------------------------------


def test_2_comunicacao_so_mostra_contagem_e_colunas(admin: Navegador) -> None:
    with TTransaction.open("communication"):
        for assunto in ("ASSUNTO-UM", "ASSUNTO-DOIS"):
            SystemMessage.create(
                {"system_user_id": 8, "system_user_to_id": 9, "subject": assunto, "message": "TEXTO"}
            )
    for extra in ({}, {"search": "ASSUNTO-UM"}, {"order": "subject"}, {"page": "2"}):
        resposta = admin(*ABRIR, table="communication.system_message", **extra)
        pagina = texto(resposta)
        assert not erros(resposta) and "ASSUNTO-D" not in pagina and "TEXTO" not in pagina
        assert "2 registros" in pagina and "subject" in pagina  # a contagem não muda com a busca


def test_2_toda_abertura_fica_no_log_de_seguranca(admin: Navegador) -> None:
    admin("SystemDataBrowser")  # só a tela, sem tabela
    admin(*ABRIR, table="permission.system_users")
    admin(*ABRIR, table="permission.system_users", page="2")
    admin(*ABRIR, table="communication.system_document")
    admin(*ABRIR, table="permission.nao_existe")
    with TTransaction.open("log"):
        feitos = [
            (r.system_user_id, r.detail)
            for r in SystemAuthLog.where("event", "=", "table_opened").order_by("id").load()
        ]
    assert feitos == [
        (1, "permission.system_users"),
        (1, "permission.system_users"),
        (1, "communication.system_document"),
    ]
    lista = texto(admin("SystemAuthLogList"))
    assert "Tabela aberta" in lista and "communication.system_document" in lista


# --- 3. banco fora do ar ---------------------------------------------------------------------------------


def test_3_banco_fora_do_ar_vira_aviso(admin: Navegador, monkeypatch: pytest.MonkeyPatch) -> None:
    original = SystemDatabaseInformationService.get_database_tables

    def tabelas(banco: str) -> list[str]:
        if banco == "communication":
            raise BancoError("connection to server at 10.0.0.9 failed for user dono")
        return original(banco)

    monkeypatch.setattr(SystemDatabaseInformationService, "get_database_tables", staticmethod(tabelas))
    tela = admin("SystemDataBrowser")
    assert admin.status == 200 and "communication" in texto(tela) and "não respondeu" in texto(tela)
    assert "10.0.0.9" not in texto(tela)
    assert "admin@exemplo.com.br" in texto(admin(*ABRIR, table="permission.system_users"))

    def cair(banco: str, tabela: str) -> list[str]:
        raise BancoError("connection to server at 10.0.0.9 failed for user dono")

    monkeypatch.setattr(SystemDatabaseInformationService, "get_table_columns", staticmethod(cair))
    tela = admin(*ABRIR, table="permission.system_users")  # caiu entre abrir a tela e ler a tabela
    assert admin.status == 200 and "não respondeu" in texto(tela) and "10.0.0.9" not in texto(tela)
