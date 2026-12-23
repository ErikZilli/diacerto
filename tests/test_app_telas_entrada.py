"""Telas de entrada do template, pela rede: login, etapas, volta para a página pedida e páginas públicas."""

from __future__ import annotations

import ast
import json
from datetime import timedelta
from typing import Any

import pytest

from app.lib.util import cifra, totp
from app.model.admin.SystemPreference import SystemPreference
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserOldPassword import SystemUserOldPassword
from app.service.auth.SystemPasswordService import SystemPasswordService
from app.service.auth.SystemTwoFactorService import contexto
from nucleo.core._mensagens import MENSAGENS
from nucleo.core.relogio import agora, definir_relogio
from nucleo.database import TTransaction
from tests.apoio_app import APP, bancos, bancos_vazios
from tests.apoio_telas import (
    Navegador,
    comandos,
    config_do_app,
    destino,
    erros,
    janelas,
    navegador,
    nos,
    textos,
)


def mudar_admin(**dados: Any) -> int:
    with TTransaction.open("permission"):
        admin = SystemUser.new_from_login("admin")
        assert admin is not None
        admin.from_array(dados)
        admin.store()
        return int(admin.id)


def test_sem_entrar_a_casca_leva_ao_login(navegador: Navegador) -> None:
    casca = navegador.casca()
    assert casca["home"] == {"class": "LoginForm"} and casca["menu"] == [] and "user" not in casca
    pagina = navegador("LoginForm", from_url=True)["page"]
    assert pagina["layout"] == "blank"
    campos = [linha["field"]["props"]["name"] for linha in nos(pagina, "TModalForm")[0]["props"]["rows"]]
    assert campos == ["login", "password", "lang_id"]  # a unidade só depois da senha


def test_entra_escolhe_a_unidade_e_ve_o_menu(navegador: Navegador) -> None:
    passo = navegador("LoginForm", "on_login", login="admin", password=navegador.senha, static="1")
    [janela] = janelas(passo)
    assert nos(janela, "TCombo")[0]["props"]["items"]
    assert "user" not in navegador.casca()  # a senha sozinha não basta
    assert erros(navegador("LoginForm", "on_choose_unit", static="1")) or navegador.status == 200
    certo = navegador("LoginForm", "on_choose_unit", unit_id="2", static="1")
    assert destino(certo)["class"] == "WelcomeView" and comandos(certo, "close_window")
    casca = navegador.casca()
    assert casca["company"]["name"] == "Unidade B" and casca["user"]["name"] == "Administrador"
    assert casca["home"] == {"class": "WelcomeView"}
    assert navegador("WelcomeView")["page"]["title"] == "Boas-vindas"


def test_senha_errada_nao_conta_o_que_errou(navegador: Navegador) -> None:
    errada = navegador("LoginForm", "on_login", login="admin", password="x", static="1")
    ninguem = navegador("LoginForm", "on_login", login="ninguem", password="x", static="1")
    assert textos(errada) == textos(ninguem) == "Usuário não encontrado ou senha incorreta"
    vazio = navegador("LoginForm", "on_login", login="", password="", static="1")
    assert set(vazio["errors"]["fields"]) == {"login", "password"}


def test_volta_para_a_pagina_que_pediu(navegador: Navegador) -> None:
    pedido = navegador("CommonPage", "on_reload", from_url=True, offset="10")
    assert navegador.status == 401
    acao = destino(pedido)
    assert acao["class"] == "LoginForm"
    pagina = navegador("LoginForm", from_url=True, **acao["params"])["page"]
    escondidos = {no["props"]["name"]: no["props"]["value"] for no in nos(pagina, "THidden")}
    assert escondidos["previous_class"] == "CommonPage"
    assert json.loads(escondidos["previous_parameters"]) == {"offset": "10"}
    navegador("LoginForm", "on_login", login="admin", password=navegador.senha, static="1", **escondidos)
    volta = destino(navegador("LoginForm", "on_choose_unit", unit_id="1", static="1", **escondidos))
    assert (volta["class"], volta["method"], volta["params"]["offset"]) == ("CommonPage", "on_reload", "10")


@pytest.mark.parametrize(
    ("classe", "metodo"), [("LoginForm", "on_logout"), ("CommonPage", "on_delete"), ("NaoExiste", "")]
)
def test_endereco_montado_nao_leva_a_acao_que_grava(navegador: Navegador, classe: str, metodo: str) -> None:
    pedida = {"previous_class": classe, "previous_method": metodo, "previous_parameters": "{"}
    navegador("LoginForm", "on_login", login="admin", password=navegador.senha, static="1")
    fim = navegador("LoginForm", "on_choose_unit", unit_id="1", static="1", **pedida)
    assert destino(fim)["class"] == "WelcomeView"


def test_segundo_fator_e_termos(navegador: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["general"]["require_terms"] = "1"
    segredo = totp.novo_segredo()
    id = mudar_admin()
    mudar_admin(otp_secret=cifra.cifrar(segredo, contexto(id)))
    with TTransaction.open("permission"):
        SystemPreference.set_preference("term_policy", "<p>Regras da casa</p>")
    passo = navegador("LoginForm", "on_login", login="admin", password=navegador.senha, static="1")
    assert nos(janelas(passo), "TEntry")[0]["props"]["name"] == "two_factor"
    errado = navegador("LoginForm", "on_confirm_code", two_factor="000000", static="1")
    assert erros(errado) and not comandos(errado, "close_window")
    # ninguém pula o código
    assert not janelas(navegador("LoginForm", "on_accept_terms", static="1"))
    navegador("LoginForm", "on_login", login="admin", password=navegador.senha, static="1")
    codigo = totp.codigo(segredo, int(agora().timestamp()) // 30)
    termos = navegador("LoginForm", "on_confirm_code", two_factor=codigo, static="1")
    assert "Regras da casa" in json.dumps(janelas(termos), ensure_ascii=False)
    unidade = navegador("LoginForm", "on_accept_terms", static="1")
    assert nos(janelas(unidade), "TCombo")[0]["props"]["name"] == "unit_id"


def test_senha_vencida(navegador: Navegador, config_do_app: dict[str, Any], relogio: Any) -> None:
    config_do_app["general"]["password_renewal_interval"] = 30
    id = mudar_admin()
    with TTransaction.open("permission"):
        definir_relogio(relogio)  # vale só fora das requisições: elas usam a hora de verdade
        relogio.momento -= timedelta(days=40)
        SystemUserOldPassword.register(id, navegador.senha)
    passo = navegador("LoginForm", "on_login", login="admin", password=navegador.senha, static="1")
    assert destino(passo)["class"] == "SystemPasswordRenewalForm"
    assert "30 dias" in json.dumps(navegador("SystemPasswordRenewalForm")["page"], ensure_ascii=False)
    nova = {"password1": "Outra#2233", "password2": "Outra#2233"}
    seguinte = navegador("SystemPasswordRenewalForm", "on_renewal", static="1", **nova)
    assert nos(janelas(seguinte), "TCombo")


def test_troca_de_senha_vencida_pede_a_senha_antes(navegador: Navegador) -> None:
    navegador(
        "SystemPasswordRenewalForm", "on_renewal", static="1", password1="Outra#2233", password2="Outra#2233"
    )
    assert navegador.status == 401


def test_sair(navegador: Navegador) -> None:
    navegador.entrar()
    navegador.casca()
    navegador("LoginForm", "on_logout", from_url=True)
    assert navegador.status == 403  # um link não derruba ninguém
    assert destino(navegador("LoginForm", "on_logout", static="1"))["class"] == "LoginForm"
    assert "user" not in navegador.casca()


def test_idioma_escolhido_vale_para_as_paginas_e_o_menu(navegador: Navegador) -> None:
    dados = {"login": "admin", "password": navegador.senha, "lang_id": "es", "static": "1"}
    navegador("LoginForm", "on_login", **dados)
    navegador("LoginForm", "on_choose_unit", unit_id="1", static="1")
    assert navegador.casca()["user"]["menu"][-1]["label"] == "Salir"
    assert navegador.casca()["language"] == "es"
    assert navegador("WelcomeView")["page"]["title"] == "Bienvenida"


def test_recuperar_a_senha(navegador: Navegador, monkeypatch: pytest.MonkeyPatch) -> None:
    pedidos: list[str] = []
    monkeypatch.setattr(
        SystemPasswordService, "request_reset", lambda login: pedidos.append(login) or "Enviado"
    )
    assert navegador("SystemRequestPasswordResetForm", "on_load", from_url=True)["page"]["layout"] == "blank"
    assert (
        textos(navegador("SystemRequestPasswordResetForm", "on_request", login="ana", static="1"))
        == "Enviado"
    )
    assert pedidos == ["ana"]
    pagina = navegador("SystemPasswordResetForm", "on_load", from_url=True, token="abc")["page"]
    assert nos(pagina, "THidden")[0]["props"]["value"] == "abc"
    nova = {"password1": "Outra#2233", "password2": "Outra#2233", "token": "abc"}
    assert "não vale mais" in textos(navegador("SystemPasswordResetForm", "on_reset", static="1", **nova))


def test_criar_conta(navegador: Navegador, config_do_app: dict[str, Any]) -> None:
    dados = {
        "login": "bia",
        "name": "Bia",
        "email": "bia@exemplo.com.br",
        "password": "Certa#1234",
        "repassword": "Certa#1234",
        "static": "1",
        "active": "N",
        "custom_code": "x",
    }
    assert "desligado" in textos(navegador("SystemRegistrationForm", "on_save", **dados))
    config_do_app["permission"]["user_register"] = "1"
    assert "Conta criada" in textos(navegador("SystemRegistrationForm", "on_save", **dados))
    with TTransaction.open("permission"):
        bia = SystemUser.new_from_login("bia")
        assert bia is not None and bia.active == "Y" and not bia.custom_code
        assert bia.get_system_user_group_ids() == [2] and bia.get_system_user_unit_ids() == [1]
    outro = {**dados, "email": "outra@exemplo.com.br", "login": "BIA"}
    assert "Já existe" in textos(navegador("SystemRegistrationForm", "on_save", **outro))
    assert destino(navegador.entrar("bia", "Certa#1234"))["class"] == "WelcomeView"
    assert [g["label"] for g in navegador.casca()["menu"]] == ["Comunicação", "Páginas comuns"]


def test_paginas_publicas(navegador: Navegador, config_do_app: dict[str, Any]) -> None:
    golpe = navegador("SystemInvalidAccessView", from_url=True, message64="TGlndWUgcGFyYSAwODAw")["page"]
    assert "0800" not in json.dumps(golpe)
    assert navegador("SystemConcurrentAccessView", from_url=True)["page"]
    navegador("PublicView", from_url=True)
    assert navegador.status == 401  # só abre se a configuração listar
    config_do_app["permission"]["public_classes"].append("PublicView")
    config_do_app["general"].update(public_view="1", public_entry="PublicView")
    assert navegador("PublicView", from_url=True)["page"]
    casca = navegador.casca()
    assert casca["home"] == {"class": "PublicView"} and casca["menu"] and casca["toolbar"]


def test_todo_texto_do_app_tem_traducao() -> None:
    textos_do_app = [
        json.loads(arquivo.read_text("utf-8")) for arquivo in APP.glob("config/translations*.json")
    ]
    conhecidos = {m["en"] for traducoes in textos_do_app for m in traducoes} | set(MENSAGENS)
    faltam = set()
    for arquivo in APP.rglob("*.py"):
        for no in ast.walk(ast.parse(arquivo.read_text("utf-8"))):
            if isinstance(no, ast.Call) and getattr(no.func, "id", "") in ("_t", "_item") and no.args:
                texto = getattr(no.args[0], "value", None)
                if isinstance(texto, str) and texto not in conhecidos:
                    faltam.add(f"{arquivo.name}: {texto}")
    assert not faltam
