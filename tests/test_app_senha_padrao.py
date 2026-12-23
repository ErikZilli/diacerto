"""As contas admin / admin e user / user: troca em produção, faixa em desenvolvimento e na demo."""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.database.__main__ import preparar
from app.lib.casca import casca
from app.model.admin.SystemUser import SystemUser
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService as Entrada
from app.service.auth.SystemPasswordService import SystemPasswordService
from nucleo.core import AdiantiCoreApplication
from nucleo.core.excecoes import NucleoError, PermissaoNegadaError
from nucleo.database import TTransaction
from nucleo.engine import criar_app
from nucleo.registry import MemorySessionHandler
from tests.apoio_app import APP, bancos, bancos_vazios
from tests.apoio_telas import Navegador, comandos, config_do_app, destino, erros

RAIZ = APP.parent
NOVA = {"password1": "Outra#2233", "password2": "Outra#2233"}


@pytest.fixture
def tela(config_do_app: dict[str, Any]) -> Iterator[Navegador]:
    preparar()
    AdiantiCoreApplication.set_action_verification(Entrada.check_action)
    app = criar_app(casca, MemorySessionHandler())
    yield Navegador(TestClient(app, base_url="https://testserver"), "")
    AdiantiCoreApplication.set_action_verification(None)


def digitar(tela: Navegador, login: str, senha: str) -> dict[str, Any]:
    return tela("LoginForm", "on_login", login=login, password=senha, unit_id=1, static="1")


@pytest.mark.parametrize("login", ["admin", "user"])
def test_em_producao_so_entra_depois_de_trocar_uma_vez(tela: Navegador, login: str) -> None:
    assert destino(digitar(tela, login, login))["class"] == "SystemPasswordRenewalForm"
    pagina = json.dumps(tela("SystemPasswordRenewalForm")["page"], ensure_ascii=False)
    assert "Você está usando a senha padrão" in pagina
    assert "user" not in tela.casca()  # ainda do lado de fora
    # ver as unidades não abre a sessão nem pula a troca
    assert comandos(
        tela("LoginForm", "on_exit_password", login=login, password=login, static="1"), "reload_combo"
    )
    assert "user" not in tela.casca()

    digitar(tela, login, login)
    passo = tela("SystemPasswordRenewalForm", "on_renewal", static="1", **NOVA)
    assert destino(passo)["class"] == "WelcomeView"  # a unidade já veio do formulário
    dentro = tela.casca()
    assert dentro["user"]["role"] == login and "notice" not in dentro

    tela("LoginForm", "on_logout", static="1")
    assert destino(digitar(tela, login, "Outra#2233"))["class"] == "WelcomeView"  # não troca de novo
    assert erros(digitar(tela, login, login))  # e a padrão deixou de valer


def test_a_nova_nao_pode_ser_outra_senha_padrao(tela: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["general"]["validate_strong_pass"] = "0"
    digitar(tela, "admin", "admin")
    for senha in ("admin", "user"):
        recusa = tela("SystemPasswordRenewalForm", "on_renewal", static="1", password1=senha, password2=senha)
        assert "Esta é uma senha padrão" in json.dumps(recusa["commands"], ensure_ascii=False)
    assert "user" not in tela.casca()


@pytest.mark.parametrize("opcao", ["debug", "demo"])
def test_em_desenvolvimento_e_na_demo_entra_direto_com_a_faixa(
    tela: Navegador, config_do_app: dict[str, Any], opcao: str
) -> None:
    config_do_app["general"][opcao] = "1"
    assert not erros(tela.entrar("admin", "admin"))
    faixa = tela.casca()["notice"]
    assert faixa["text"] == "Esta conta está com a senha padrão" and faixa["always"] is True
    assert faixa["action"]["action"]["class"] == "SystemProfileForm"
    assert not erros(tela("SystemProfileForm", "on_edit"))

    troca = tela(
        "SystemProfileForm",
        "on_save",
        static="1",
        name="Administrador",
        login="admin",
        email="admin@exemplo.com.br",
        current_password="admin",
        **NOVA,
    )
    assert not erros(troca) and "notice" not in tela.casca()  # trocou, a faixa sai
    tela("LoginForm", "on_logout", static="1")
    tela.entrar("admin", "Outra#2233")
    assert "notice" not in tela.casca()


def test_rest_segue_a_mesma_regra(tela: Navegador, config_do_app: dict[str, Any]) -> None:
    app = criar_app(casca, MemorySessionHandler(), autenticar_rest=Entrada.from_token)
    cliente = TestClient(app, base_url="https://testserver")

    def codigo() -> Any:
        endereco = "/rest?class=ApplicationAuthenticationRestService&method=get_token"
        return cliente.post(endereco, json={"login": "admin", "password": "admin", "unit_id": 1})

    recusado = codigo()
    assert recusado.status_code == 403, recusado.text
    config_do_app["general"]["debug"] = "1"
    aceito = codigo()
    assert aceito.status_code == 200, aceito.text


def test_aviso_no_log_enquanto_houver_conta_com_a_senha_padrao(
    tela: Navegador, caplog: pytest.LogCaptureFixture
) -> None:
    def avisos() -> list[str]:
        caplog.clear()
        with caplog.at_level(logging.WARNING, "app.auth"):
            SystemPasswordService.warn_default_accounts()
        return [registro.getMessage() for registro in caplog.records]

    def trocar(login: str) -> None:
        with TTransaction.open("permission"):
            usuario = SystemUser.new_from_login(login)
            assert usuario is not None
            SystemPasswordService.set_password(usuario, "Outra#2233")

    assert [a.split(". ")[0] for a in avisos()] == ["Ainda com a senha padrão: admin, user"]
    trocar("admin")
    assert [a.split(". ")[0] for a in avisos()] == ["Ainda com a senha padrão: user"]
    trocar("user")
    assert avisos() == []


def test_sem_bancos_a_partida_nao_quebra(bancos_vazios: Any) -> None:
    SystemPasswordService.warn_default_accounts()


def test_senha_de_outro_servico_nao_e_da_nossa_conta(config_do_app: dict[str, Any]) -> None:
    assert SystemPasswordService.is_default("admin") and not SystemPasswordService.is_default("Admin")
    config_do_app["permission"]["auth_service"] = "LdapAuthenticationService"
    assert not SystemPasswordService.is_default("admin")


def test_o_servidor_so_ouve_este_computador() -> None:
    """Sem --host o uvicorn ouve 127.0.0.1. Nenhum comando do projeto abre para a rede."""
    import uvicorn

    assert uvicorn.Config("servidor:app").host == "127.0.0.1"
    for nome in ("README.md", "rodar-template.ps1", "package.json", "vite.config.ts", "servidor.py"):
        texto = (RAIZ / nome).read_text("utf-8-sig")
        assert not re.search(r"--host|0\.0\.0\.0|host: true", texto), nome
