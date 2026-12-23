"""Um teste por achado de docs/revisao/2026-12-22-seguranca-auth.md."""

from __future__ import annotations

import json
import os
import threading
from datetime import timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from app.lib.util.segundo_plano import esperar
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemPreference import SystemPreference
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemProgramMethodRole import SystemProgramMethodRole
from app.model.admin.SystemRole import SystemRole
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserUnit import SystemUserUnit
from app.model.apoio import onde
from app.model.communication.SystemMailOutbox import SystemMailOutbox
from app.model.log.SystemAuthLog import SystemAuthLog
from app.model.log.SystemRequestLog import SystemRequestLog
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService as Entrada
from app.service.auth.ApplicationAuthenticationService import LoginStep
from app.service.auth.SystemLoginAttemptService import BloqueadoError, SystemLoginAttemptService
from app.service.auth.SystemPasswordService import SystemPasswordService as Senha
from app.service.auth.SystemTwoFactorService import SystemTwoFactorService as DoisFatores
from app.service.log.SystemRequestLogService import SystemRequestLogService
from app.service.system.SystemPermissionService import SystemPermissionService
from app.service.system.SystemScheduleService import SystemScheduleService
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import NucleoError, ValidacaoError
from nucleo.core.relogio import definir_relogio
from nucleo.database import TConnection, TTransaction
from nucleo.database.tsql_statement import literal_para_log
from nucleo.engine import criar_app
from nucleo.engine.app import COOKIE
from nucleo.registry import MemorySessionHandler, TSession
from tests.apoio_app import bancos, bancos_vazios
from tests.test_app_entrada import SENHA, ambiente, codigo, errada, errar, link, outra_requisicao

pytestmark = pytest.mark.usefixtures("bancos")


def de(ip: str) -> None:
    requisicao_atual().ip = ip


def insistir(vezes: int, login: str = "ana") -> None:
    for _ in range(vezes):
        with pytest.raises(NucleoError):
            Entrada.login(login, errada())


def contas() -> list[Any]:
    with TTransaction.open("permission") as conn:
        return conn.query("SELECT * FROM system_login_attempt ORDER BY id").fetch_all()


# --- 1. um endereço só não bloqueia o login de outra pessoa ---------------------------------------------


def test_1_um_endereco_nao_bloqueia_o_login_para_os_outros(relogio: Any) -> None:
    de("203.0.113.9")
    for _ in range(4):  # uma hora de ataque
        insistir(50)
        relogio.momento += timedelta(minutes=15)
    insistir(50)
    de("10.0.0.1")
    assert Entrada.login("ana", SENHA) is LoginStep.DONE


def test_1_o_mesmo_bloco_ipv6_conta_como_um_endereco() -> None:
    for n in range(5):
        de(f"2001:db8::{n}")
        errar(1)
    de("2001:db8::ffff")
    with pytest.raises(BloqueadoError):
        Entrada.login("ana", SENHA)
    de("2001:db8:0:1::1")
    assert Entrada.login("ana", SENHA) is LoginStep.DONE


def test_1_muitos_enderecos_nao_travam_quem_ja_entrou_do_seu() -> None:
    Entrada.login("ana", SENHA)
    for n in range(2, 7):
        de(f"203.0.113.{n}")
        insistir(5)
    with pytest.raises(BloqueadoError):
        Entrada.login("ana", SENHA)
    de("10.0.0.1")
    errar(4)  # o limite da dupla continua valendo aqui
    assert Entrada.login("ana", SENHA) is LoginStep.DONE


# --- 2. o link de senha não fica no banco nem no log de SQL ----------------------------------------------


def tudo_que_esta_no(banco: str) -> str:
    with TTransaction.open(banco) as conn:
        tabelas = {
            "permission": ("system_password_reset",),
            "communication": ("system_mail_outbox",),
            "log": ("system_sql_log", "system_request_log", "system_auth_log"),
        }[banco]
        return str([conn.query(f"SELECT * FROM {tabela}").fetch_all() for tabela in tabelas])


def test_2_o_link_de_senha_nao_aparece_em_banco_nenhum() -> None:
    for banco in ("permission", "communication"):
        info = TConnection.get_database_info(banco)
        assert info is not None
        TConnection.set_database_info(banco, {**info, "slog": "SystemSqlLogService"})
    Senha.request_reset("ana")
    _, token = link()
    for banco in ("permission", "communication", "log"):
        assert token not in tudo_que_esta_no(banco)
    assert "token=[REDACTED]" in tudo_que_esta_no("communication")
    assert "INSERT INTO system_mail_outbox [REDACTED]" in tudo_que_esta_no("log")
    Senha.reset(token, "NovaForte#12", "NovaForte#12")


def test_2_o_arquivo_do_email_dura_uma_hora() -> None:
    Senha.request_reset("ana")
    esperar()
    [velho] = Path(AdiantiApplicationConfig.get()["general"]["mail_dir"]).glob("*.eml")
    os.utime(velho, (0, 0))
    Senha.request_reset("ana")
    assert link() and not velho.exists()


# --- 3. o que foi retirado da pessoa vale na hora -------------------------------------------------------


def continuar(relogio: Any) -> Any:
    """Outra requisição da mesma sessão."""
    return outra_requisicao(relogio, dict(TSession._valores()))


@pytest.fixture
def com_permissoes() -> dict[str, Any]:
    AdiantiApplicationConfig.get()["general"]["multiunit"] = "1"
    with TTransaction.open("permission"):
        usuario = SystemUser.new_from_login("ana")
        assert usuario is not None
        criados: dict[str, Any] = {
            "grupo": SystemGroup.create({"name": "Vendas"}),
            "papel": SystemRole.create({"name": "Gerente", "custom_code": "G"}),
            "programa": SystemProgram.create({"name": "Vendas", "controller": "VendaList"}),
            "direto": SystemProgram.create({"name": "Metas", "controller": "MetaList"}),
            "matriz": SystemUnit.create({"name": "Matriz"}),
            "filial": SystemUnit.create({"name": "Filial"}),
        }
        criados["grupo"].add_system_program(criados["programa"])
        usuario.add_system_user_group(criados["grupo"])
        usuario.add_system_user_role(criados["papel"])
        usuario.add_system_user_program(criados["direto"])
        for unidade in ("matriz", "filial"):
            usuario.add_system_user_unit(criados[unidade])
        SystemProgramMethodRole.create(
            {
                "system_program_id": criados["programa"].id,
                "system_role_id": criados["papel"].id,
                "method_name": "on_delete",
            }
        )
    Entrada.login("ana", SENHA, unit_id=criados["matriz"].id)
    return criados


@pytest.mark.parametrize(
    ("retirar", "classe", "metodo"),
    [
        ("DELETE FROM system_user_group", "VendaList", ""),
        ("DELETE FROM system_group_program", "VendaList", ""),
        ("DELETE FROM system_user_program", "MetaList", ""),
        ("DELETE FROM system_user_role", "VendaList", "on_delete"),
    ],
)
def test_3_permissao_retirada_vale_na_hora(
    retirar: str, classe: str, metodo: str, relogio: Any, com_permissoes: Any
) -> None:
    with continuar(relogio):
        assert Entrada.check_action(classe, metodo)
    with TTransaction.open("permission") as conn:
        conn.query(retirar)
    with continuar(relogio):
        assert not Entrada.check_action(classe, metodo)
        assert TSession.get_value("logged") and TSession.get_value("userunitname") == "Matriz"


def test_3_permissao_dada_tambem_vale_na_hora(relogio: Any, com_permissoes: Any) -> None:
    with TTransaction.open("permission"):
        novo = SystemProgram.create({"name": "Metas", "controller": "NovaList"})
        com_permissoes["grupo"].add_system_program(novo)
    with continuar(relogio):
        assert Entrada.check_action("NovaList")


def test_3_perder_a_unidade_atual_derruba_a_sessao(relogio: Any, com_permissoes: Any) -> None:
    def retirar(unidade: str) -> None:
        with TTransaction.open("permission"):
            onde(SystemUserUnit, system_unit_id=com_permissoes[unidade].id).delete()

    retirar("filial")
    with continuar(relogio):
        assert Entrada.check_session()
        assert TSession.get_value("userunitids") == [com_permissoes["matriz"].id]
    retirar("matriz")
    with continuar(relogio):
        assert not Entrada.check_session() and TSession.get_value("logged") is None


def test_3_a_sessao_tem_limite_total(relogio: Any) -> None:
    Entrada.login("ana", SENHA)
    relogio.momento += timedelta(hours=11, minutes=59)
    with continuar(relogio):
        SystemPermissionService.reload_permissions(goto=False)  # não estica o prazo
        dados = dict(TSession._valores())
    relogio.momento += timedelta(minutes=1)
    with outra_requisicao(relogio, dados):
        assert not Entrada.check_session()


# --- 4. ligar o segundo fator pede a senha e derruba as outras sessões -----------------------------------


def test_4_ligar_o_segundo_fator_pede_a_senha_e_conta_as_tentativas() -> None:
    Entrada.login("ana", SENHA)
    for _ in range(5):
        with pytest.raises(NucleoError, match="senha incorreta"):
            DoisFatores.begin("errada")
    with pytest.raises(BloqueadoError):
        DoisFatores.begin(SENHA)
    with pytest.raises(NucleoError):
        DoisFatores.enable("000000")


def test_4_ligar_e_desligar_derrubam_as_outras_sessoes_e_avisam(relogio: Any) -> None:
    Entrada.login("ana", SENHA)
    outra = dict(TSession._valores())
    dados = DoisFatores.begin(SENHA)
    DoisFatores.enable(codigo(relogio, dados["secret"]))
    with continuar(relogio):
        assert Entrada.check_session()  # quem mudou continua dentro
        com_2fa = dict(TSession._valores())
    with outra_requisicao(relogio, outra):
        assert not Entrada.check_session()
    relogio.momento += timedelta(seconds=60)
    DoisFatores.disable(codigo(relogio, dados["secret"]))
    with outra_requisicao(relogio, com_2fa):
        assert not Entrada.check_session()
    with TTransaction.open("communication"):
        avisos = [email.body for email in SystemMailOutbox.order_by("id").load()]
    assert ["ligada" in avisos[0], "desligada" in avisos[1], len(avisos)] == [True, True, 2]


def test_4_sem_remetente_o_segundo_fator_liga_do_mesmo_jeito(relogio: Any) -> None:
    with TTransaction.open("permission"):
        SystemPreference.set_preference("mail_from", "")
    Entrada.login("ana", SENHA)
    DoisFatores.enable(codigo(relogio, DoisFatores.begin(SENHA)["secret"]))
    with continuar(relogio):
        assert Entrada.check_session()


# --- 5. o pedido de um estranho não atrapalha a recuperação da vítima ------------------------------------


def test_5_pedidos_de_estranho_nao_anulam_o_link_nem_impedem_outro() -> None:
    Senha.request_reset("ana")
    [primeiro] = [link()[1]]
    de("203.0.113.9")
    for _ in range(50):
        Senha.request_reset("ana")
    de("10.0.0.1")
    Senha.request_reset("ana")
    segundo = link()[1]
    assert segundo != primeiro
    Senha.reset(primeiro, "NovaForte#12", "NovaForte#12")
    with pytest.raises(NucleoError, match="não vale mais"):  # a troca de senha anula todos
        Senha.reset(segundo, "OutraForte#1", "OutraForte#1")


# --- 6. o código da sessão troca logo depois da senha ----------------------------------------------------


def test_6_a_sessao_troca_de_codigo_antes_da_segunda_etapa() -> None:
    with TTransaction.open("permission"):
        usuario = SystemUser.new_from_login("ana")
        assert usuario is not None
        usuario.otp_secret = "ligado"
        usuario.store()
    TSession.set_value("visitante", "1")
    plantado = TSession.get_id()
    assert Entrada.login("ana", SENHA) is LoginStep.TWO_FACTOR
    assert TSession.get_id() != plantado


# --- 7. o log de requisição não guarda segredo -----------------------------------------------------------


def registrada(**params: Any) -> str:
    requisicao = requisicao_atual()
    requisicao.params = params
    requisicao.query_string = urlencode({nome: str(valor) for nome, valor in params.items()})
    codigo_do_registro = SystemRequestLogService.register("web")
    with TTransaction.open("log"):
        return str(SystemRequestLog(int(codigo_do_registro)).to_array())


@pytest.mark.parametrize(
    "nome", ["pwd", "pin", "cvv", "cardNumber", "cartao", "auth", "cookie", "codigo", "code", "currentPwd"]
)
def test_7_nomes_de_segredo(nome: str) -> None:
    assert "S3GR3DO" not in registrada(**{"class": "ClienteForm", nome: "S3GR3DO"})
    assert literal_para_log(nome, "S3GR3DO") == "'[REDACTED]'"


def test_7_nome_parecido_continua_no_log() -> None:
    assert "Correios" in registrada(**{"class": "ClienteForm", "shipping": "Correios", "author": "Bia"})


def test_7_key_so_aparece_se_for_o_codigo_do_registro() -> None:
    assert "4021" in registrada(**{"class": "ClienteForm", "key": "4021"})
    assert "S3GR3DO" not in registrada(**{"class": "ClienteForm", "key": "S3GR3DO"})


def test_7_json_dentro_de_texto() -> None:
    texto = json.dumps([{"nome": "Bia", "senha": "S3GR3DO", "mais": json.dumps({"token": "S3GR3DO"})}])
    guardado = registrada(**{"class": "ClienteForm", "linhas": texto, "nota": "{não é json"})
    assert "S3GR3DO" not in guardado and "Bia" in guardado and "{não é json" in guardado


def test_7_pagina_publica_guarda_so_os_nomes() -> None:
    guardado = registrada(
        **{"class": "LoginForm", "method": "on_login", "login": "S3GR3DO", "lista": ["S3GR3DO"]}
    )
    assert "S3GR3DO" not in guardado and '"login": "*****"' in guardado and "on_login" in guardado


# --- 8. o tempo da resposta não diz se o login existe -----------------------------------------------------


def test_8_a_resposta_sai_antes_de_procurar_o_login(monkeypatch: pytest.MonkeyPatch) -> None:
    liberar, onde_procurou = threading.Event(), []
    procurar = SystemUser.new_from_login

    def espera(login: str) -> Any:
        liberar.wait(10)
        onde_procurou.append(threading.current_thread().name)
        return procurar(login)

    monkeypatch.setattr(SystemUser, "new_from_login", espera)
    assert Senha.request_reset("ana") == Senha.request_reset("ninguem")
    assert onde_procurou == []
    liberar.set()
    assert link()
    assert len(onde_procurou) == 2 and all(nome.startswith("segundo-plano") for nome in onde_procurou)


def test_8_falha_no_envio_vai_para_o_log(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def falhar(*_: Any, **__: Any) -> None:
        raise RuntimeError("servidor de e-mail fora")

    monkeypatch.setattr("app.service.auth.SystemPasswordService.MailService.send", falhar)
    Senha.request_reset("ana")
    esperar()
    assert "Falha em segundo plano" in caplog.text


# --- 9. a sessão é conferida antes de montar a casca -----------------------------------------------------


def test_9_a_casca_nao_mostra_dados_de_quem_foi_desativado(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(AdiantiCoreApplication, "_session_verification", Entrada.check_session)
    definir_relogio(None)
    Entrada.login("ana", SENHA)
    guarda = MemorySessionHandler()
    guarda.write("s" * 43, {AdiantiApplicationConfig.get_application_name(): dict(TSession._valores())})

    def casca() -> dict[str, Any]:
        return {"menu": [], "company": {"name": TSession.get_value("username") or "ninguém"}}

    cliente = TestClient(criar_app(casca, guarda), base_url="https://app.exemplo.com.br")
    cliente.cookies.set(COOKIE, "s" * 43)
    assert cliente.get("/engine/shell").json()["company"]["name"] == "Ana"
    with TTransaction.open("permission") as conn:
        conn.query("UPDATE system_users SET active = 'N'")
    assert cliente.get("/engine/shell").json()["company"]["name"] == "ninguém"


# --- 10. senha nova com dez caracteres e fora da lista das comuns -----------------------------------------


@pytest.mark.parametrize("senha", ["Abc123!", "Senha@1234", "P@ssw0rd!2", "Mudar@2026", "BrasilBrasil#1"])
def test_10_senha_curta_ou_comum_e_recusada(senha: str) -> None:
    Entrada.login("ana", SENHA)
    with pytest.raises(ValidacaoError):
        Senha.change(SENHA, senha, senha)


# --- 11. bloqueios e trocas de senha ficam registrados ----------------------------------------------------


def eventos() -> list[tuple[Any, ...]]:
    with TTransaction.open("log"):
        linhas = SystemAuthLog.order_by("id").load()
    return [(linha.event, linha.system_user_id, linha.by_user_id, linha.access_ip) for linha in linhas]


def test_11_bloqueio_registrado_uma_vez_por_periodo_e_sem_o_digitado(relogio: Any) -> None:
    errar(5)
    insistir(3)
    errar(5, "MinhaSenha#1")
    insistir(3, "MinhaSenha#1")
    esperado: list[tuple[Any, ...]] = [
        ("login_blocked", 1, None, "10.0.0.1"),
        ("login_blocked", None, None, "10.0.0.1"),
    ]
    assert eventos() == esperado
    assert "minhasenha" not in tudo_que_esta_no("log").lower()
    relogio.momento += timedelta(minutes=15)
    errar(5)
    insistir(1)
    assert eventos() == [*esperado, esperado[0]]


def test_11_troca_de_senha_e_segundo_fator_registrados(relogio: Any) -> None:
    Senha.request_reset("ana")
    Senha.reset(link()[1], "NovaForte#12", "NovaForte#12")
    Entrada.login("ana", "NovaForte#12")
    Senha.change("NovaForte#12", "OutraForte#1", "OutraForte#1")
    DoisFatores.enable(codigo(relogio, DoisFatores.begin("OutraForte#1")["secret"]))
    assert eventos() == [
        ("password_changed", 1, None, "10.0.0.1"),
        ("password_changed", 1, 1, "10.0.0.1"),
        ("two_factor_on", 1, 1, "10.0.0.1"),
    ]


# --- 12. endereço bloqueado não grava mais, e as contas vencidas somem ----------------------------------


def test_12_tentativa_recusada_nao_grava_nada() -> None:
    errar(5)
    antes = contas()
    insistir(3)
    assert contas() == antes
    for n in range(45):
        SystemLoginAttemptService.register("entrada", f"login{n}")
    antes = contas()
    insistir(3, "outro login inventado")
    assert contas() == antes


def test_12_o_agendador_apaga_as_contas_vencidas(relogio: Any) -> None:
    errar(1)
    SystemScheduleService.run()
    assert len(contas()) == 3
    relogio.momento += timedelta(minutes=15)
    SystemScheduleService.run()
    assert contas() == []


# --- 13. texto que não vira UTF-8 é pedido inválido, e não erro do servidor -------------------------------


@pytest.mark.parametrize(
    "dados", ['{"login": "\\ud800"}', '{"\\ud800": "x"}', '{"lista": [{"a": "\\udfff"}]}']
)
def test_13_meio_caractere_responde_400(dados: str) -> None:
    AdiantiApplicationConfig.get()["general"].update(request_log="1", request_log_types="web")
    cliente = TestClient(criar_app(dict), base_url="https://app.exemplo.com.br")
    corpo = '{"params": {"class": "LoginForm", "method": "on_login"}, "form": {"data": ' + dados + "}}"
    resposta = cliente.post(
        "/engine", content=corpo, headers={"X-Requested-With": "nucleo", "Content-Type": "application/json"}
    )
    assert resposta.status_code == 400
    assert resposta.json()["commands"][0]["kind"] == "error"
