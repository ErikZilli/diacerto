"""O /rest com o template: código de acesso, permissões, cadastro por REST e limite de pedidos."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.lib.casca import casca
from app.lib.util import cifra, totp
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemPreference import SystemPreference
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemProgramMethodRole import SystemProgramMethodRole
from app.model.admin.SystemRestToken import SystemRestToken
from app.model.admin.SystemRole import SystemRole
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserUnit import SystemUserUnit
from app.model.apoio import onde
from app.model.log.SystemAccessNotificationLog import SystemAccessNotificationLog
from app.model.log.SystemAuthLog import SystemAuthLog
from app.model.log.SystemChangeLog import SystemChangeLog
from app.model.log.SystemRequestLog import SystemRequestLog
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService as Entrada
from app.service.auth.SystemRestTokenService import SystemRestTokenService
from app.service.auth.SystemTwoFactorService import contexto
from app.service.rest.RecordServiceExample import RecordServiceExample
from app.service.system.SystemProgramService import SystemProgramService
from app.service.system.SystemScheduleService import SystemScheduleService
from nucleo.core.relogio import agora
from nucleo.database import TTransaction
from nucleo.engine import criar_app
from nucleo.registry import MemorySessionHandler
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, navegador

SENHA = "Certa#12345"
ENTRADA = "ApplicationAuthenticationRestService"
UNIDADES = "RecordServiceExample"


class Sistema:
    """Outro sistema: só o endereço e o código de acesso, sem cookie."""

    def __init__(self, cliente: TestClient) -> None:
        self.cliente, self.codigo = cliente, ""

    def __call__(
        self,
        verbo: str,
        classe: str,
        metodo: str = "",
        corpo: Any = None,
        codigo: str | None = None,
        **query: Any,
    ) -> tuple[int, Any]:
        codigo = self.codigo if codigo is None else codigo
        resposta = self.cliente.request(
            verbo,
            "/rest",
            params={"class": classe, **({"method": metodo} if metodo else {}), **query},
            json=corpo,
            headers={"Authorization": f"Bearer {codigo}"} if codigo else {},
        )
        dados = resposta.json()
        assert dados["status"] == ("success" if resposta.status_code == 200 else "error")
        assert "set-cookie" not in resposta.headers and resposta.headers["cache-control"] == "no-store"
        return resposta.status_code, dados["data"]

    def pedir(self, login: str = "ana", senha: str = SENHA, **mais: Any) -> tuple[int, Any]:
        return self("POST", ENTRADA, "get_token", {"login": login, "password": senha, **mais}, codigo="")

    def entrar(self, login: str = "ana", **mais: Any) -> Sistema:
        status, dados = self.pedir(login, **mais)
        assert status == 200, dados
        self.codigo = dados["token"]
        return self


@pytest.fixture
def rest(navegador: Navegador) -> Iterator[Sistema]:
    """Ana está no grupo 2, que recebeu o programa das unidades. Bia não está em grupo nenhum."""
    with TTransaction.open("permission"):
        programa = SystemProgram.create({"name": "Unidades por REST", "controller": UNIDADES})
        SystemGroup(2).add_system_program(programa)
        for login in ("ana", "bia"):
            pessoa = SystemUser.create(
                {
                    "name": login.title(),
                    "login": login,
                    "active": "Y",
                    "system_unit_id": 1,
                    "password": SystemUser.password_hash(SENHA),
                }
            )
            pessoa.add_system_user_unit(SystemUnit(1))
            if login == "ana":
                pessoa.add_system_user_group(SystemGroup(2))
    app = criar_app(casca, MemorySessionHandler(), Entrada.from_token)
    yield Sistema(TestClient(app, base_url="https://testserver"))


def usuario(login: str = "ana") -> SystemUser:
    achado = SystemUser.new_from_login(login)
    assert achado is not None
    return achado


def usuario_id(login: str) -> int:
    with TTransaction.open("permission"):
        return int(usuario(login).id)


def mudar(**dados: Any) -> None:
    with TTransaction.open("permission"):
        pessoa = usuario()
        pessoa.from_array(dados)
        pessoa.store()


def codigos() -> list[Any]:
    with TTransaction.open("permission"):
        return SystemRestToken.order_by("id").load()


def eventos() -> list[str]:
    with TTransaction.open("log"):
        return [registro.event for registro in SystemAuthLog.order_by("id").load()]


# --- código de acesso ----------------------------------------------------------------------------------


def test_troca_a_senha_por_um_codigo_com_prazo_guardado_so_como_hash(rest: Sistema) -> None:
    status, dados = rest.pedir()
    assert status == 200 and dados["expires_at"] > agora().isoformat()
    [registro] = codigos()
    assert registro.token_hash == hashlib.sha256(dados["token"].encode()).hexdigest()
    with TTransaction.open("permission") as conn:
        assert dados["token"] not in str(conn.query("SELECT * FROM system_rest_token").fetch_all())
    assert eventos() == ["token_created"]
    assert rest("GET", UNIDADES, codigo=dados["token"])[0] == 200
    assert rest("GET", UNIDADES, codigo=dados["token"] + "x")[0] == 401
    assert rest("GET", UNIDADES, codigo=registro.token_hash)[0] == 401


def test_sem_codigo_ou_com_outro_tipo_de_autorizacao(rest: Sistema) -> None:
    assert rest("GET", UNIDADES)[0] == 401
    assert rest("GET", "NaoExiste")[0] == 401
    for cabecalho in ("Basic 123", "Bearer", "Bearer  ", "123"):
        resposta = rest.cliente.get(f"/rest?class={UNIDADES}", headers={"Authorization": cabecalho})
        assert resposta.status_code == 401 and resposta.headers["www-authenticate"] == "Bearer"


def test_senha_errada_conta_nas_tentativas_da_tela(rest: Sistema) -> None:
    for n in range(5):
        status, texto = rest.pedir(senha=f"errada{n}")
        assert status == 401 and "senha incorreta" in texto
    assert rest.pedir()[0] == 429  # nem com a certa
    resposta = rest.cliente.post(
        f"/rest?class={ENTRADA}&method=get_token", json={"login": "ana", "password": SENHA}
    )
    assert int(resposta.headers["retry-after"]) > 60
    assert rest.pedir("ninguem", "errada")[1] == rest.pedir("bia", "errada")[1] and not codigos()


def test_senha_no_endereco_ou_por_get_e_recusada(rest: Sistema) -> None:
    dados = {"login": "ana", "password": SENHA}
    assert rest("GET", ENTRADA, "get_token", **dados)[0] == 400
    assert rest("POST", ENTRADA, "get_token", {"login": "ana"}, password=SENHA)[0] == 400
    assert rest("GET", ENTRADA, "get_token", dados)[0] == 400
    assert not codigos()


def test_vencido_nao_entra_e_e_apagado(rest: Sistema) -> None:
    rest.entrar()
    with TTransaction.open("permission") as conn:
        conn.exec("UPDATE system_rest_token SET expires_at = '2020-01-01 00:00:00'")
    assert rest("GET", UNIDADES)[0] == 401
    SystemScheduleService.run()
    assert not codigos()


def test_revogar_um_e_revogar_todos(rest: Sistema) -> None:
    primeiro, segundo = rest.entrar().codigo, rest.entrar().codigo
    bia = rest.entrar("bia").codigo
    assert rest("GET", ENTRADA, "revoke_token", codigo=primeiro)[0] == 400  # um GET só lê
    assert rest("POST", ENTRADA, "revoke_token", codigo=primeiro) == (200, 1)
    assert rest("GET", UNIDADES, codigo=primeiro)[0] == 401
    assert rest("GET", UNIDADES, codigo=segundo)[0] == 200
    terceiro = rest.entrar().codigo
    assert rest("POST", ENTRADA, "revoke_all_tokens", codigo=terceiro) == (200, 2)
    assert {rest("GET", UNIDADES, codigo=c)[0] for c in (segundo, terceiro)} == {401}
    assert rest("GET", UNIDADES, codigo=bia)[0] == 403  # o de outra pessoa continua valendo
    assert rest("POST", ENTRADA, "revoke_token", codigo="")[0] == 401
    assert eventos().count("token_revoked") == 2


def _desativar() -> None:
    mudar(active="N")


def _trocar_a_senha() -> None:
    mudar(password=SystemUser.password_hash("Outra#12345"))


def _ligar_duas_etapas() -> None:
    mudar(otp_secret="x")


def _perder_a_unidade() -> None:
    with TTransaction.open("permission"):
        onde(SystemUserUnit, system_user_id=usuario().id).delete()


def _excluir() -> None:
    with TTransaction.open("permission"):
        usuario().delete()


@pytest.mark.parametrize(
    "mudanca", [_desativar, _trocar_a_senha, _ligar_duas_etapas, _perder_a_unidade, _excluir]
)
def test_o_que_derruba_a_sessao_derruba_o_codigo(rest: Sistema, mudanca: Callable[[], None]) -> None:
    rest.entrar()
    assert rest("GET", UNIDADES)[0] == 200
    mudanca()
    assert rest("GET", UNIDADES)[0] == 401


def _direto_no_banco(comando: str) -> Callable[[], None]:
    def mudar_no_banco() -> None:
        with TTransaction.open("permission") as conn:
            conn.exec(f"UPDATE system_users SET {comando} WHERE login = 'ana'")

    return mudar_no_banco


def test_desfazer_a_mudanca_nao_traz_o_codigo_de_volta(rest: Sistema) -> None:
    da_bia = rest.entrar("bia").codigo
    # pelas telas o código é apagado na hora: não depende de alguém tentar usar no intervalo
    for muda, desfaz in (
        (_desativar, lambda: mudar(active="Y")),
        (_ligar_duas_etapas, lambda: mudar(otp_secret=None)),
    ):
        rest.entrar()
        muda()
        assert [codigo.system_user_id for codigo in codigos()] == [usuario_id("bia")]
        desfaz()
        assert rest("GET", UNIDADES)[0] == 401
    # direto no banco, cai na primeira recusa
    for comando, volta in (("active = 'N'", "active = 'Y'"), ("otp_secret = 'x'", "otp_secret = NULL")):
        rest.entrar()
        _direto_no_banco(comando)()
        assert rest("GET", UNIDADES)[0] == 401
        _direto_no_banco(volta)()
        assert rest("GET", UNIDADES)[0] == 401
    mudar(phone="48 99999-0000", active="Y")  # outra mudança não derruba
    rest.entrar()
    mudar(phone="48 98888-0000", active="Y")
    assert rest("GET", UNIDADES)[0] == 200
    assert rest("GET", UNIDADES, codigo=da_bia)[0] == 403


def test_criar_codigo_avisa_a_pessoa(rest: Sistema, config_do_app: dict[str, Any]) -> None:
    def avisos() -> list[Any]:
        with TTransaction.open("log"):
            return SystemAccessNotificationLog.order_by("id").load()

    mudar(email="ana@exemplo.com.br")
    rest.entrar()
    assert not avisos()
    config_do_app["general"]["notification_login"] = "1"
    rest.entrar()
    assert rest.pedir(senha="errada")[0] == 401
    rest("GET", UNIDADES)
    [aviso] = avisos()
    assert (aviso.email, aviso.login) == ("ana@exemplo.com.br", "ana") and aviso.ip_address


def test_passou_do_maximo_o_mais_antigo_cai(rest: Sistema, config_do_app: dict[str, Any]) -> None:
    config_do_app["rest"]["max_tokens"] = 2
    da_bia = rest.entrar("bia").codigo
    tres = [rest.entrar().codigo for _ in range(3)]
    assert [rest("GET", UNIDADES, codigo=c)[0] for c in tres] == [401, 200, 200]
    assert rest("GET", UNIDADES, codigo=da_bia)[0] == 403


def test_etapas_da_tela_valem_aqui(rest: Sistema, config_do_app: dict[str, Any]) -> None:
    segredo = totp.novo_segredo()
    with TTransaction.open("permission"):
        id = usuario().id
    mudar(otp_secret=cifra.cifrar(segredo, contexto(id)))
    status, texto = rest.pedir()
    assert status == 401 and "code" in texto
    assert rest.pedir(code="000000")[0] == 401 and not codigos()
    assert rest.pedir(code=totp.codigo(segredo, int(agora().timestamp()) // 30))[0] == 200
    mudar(otp_secret=None)
    config_do_app["general"]["require_terms"] = "1"
    with TTransaction.open("permission"):
        SystemPreference.set_preference("term_policy", "<p>Termos</p>")
    assert rest.pedir()[0] == 403


def test_unidade(rest: Sistema) -> None:
    with TTransaction.open("permission"):
        outra, alheia = (SystemUnit.create({"name": nome}) for nome in ("Praia", "Alheia"))
        usuario().add_system_user_unit(outra)
    status, texto = rest.pedir()
    assert status == 400 and "unit_id" in texto
    assert rest.pedir(unit_id=alheia.id)[0] == 403 and not codigos()
    rest.entrar(unit_id=outra.id)
    assert [codigo.system_unit_id for codigo in codigos()] == [outra.id]
    assert rest("GET", UNIDADES)[0] == 200


def test_nao_derruba_a_sessao_do_navegador(
    rest: Sistema, navegador: Navegador, config_do_app: dict[str, Any]
) -> None:
    config_do_app["general"]["concurrent_sessions"] = "0"
    navegador.entrar("ana", SENHA)
    rest.entrar()
    assert rest("GET", UNIDADES)[0] == 200
    navegador("WelcomeView")
    assert navegador.status == 200


# --- o que se pode chamar --------------------------------------------------------------------------------


def test_so_o_que_a_pessoa_pode_e_so_servico(rest: Sistema) -> None:
    rest.entrar("bia")
    assert rest("GET", UNIDADES)[0] == rest("GET", "NaoExiste")[0] == rest("GET", "SystemUser")[0] == 403
    rest.entrar()
    assert rest("GET", "SystemProfileView", "on_reload")[0] == 404  # tela: ela pode abrir, mas não por aqui
    assert rest("GET", "LoginForm")[0] == 404 and rest("GET", "LoginForm", codigo="")[0] == 401
    assert rest("POST", UNIDADES, "_modelo")[0] == rest("POST", UNIDADES, "naoexiste")[0] == 404
    with TTransaction.open("permission"):
        usuario().clear_parts()
        usuario().add_system_user_unit(SystemUnit(1))
    assert rest("GET", UNIDADES)[0] == 403  # perdeu o grupo: vale na hora


def test_a_entrada_do_rest_nao_abre_no_navegador(rest: Sistema, navegador: Navegador) -> None:
    navegador(ENTRADA, "get_token", login="ana", password=SENHA, static="1")
    assert navegador.status == 401 and not codigos()
    assert rest.cliente.post("/engine").status_code == 403  # as outras rotas seguem iguais


def restringir(metodo: str) -> None:
    """Só quem tem o papel Chefe, que ninguém tem."""
    with TTransaction.open("permission"):
        papel = SystemRole.create({"name": "Chefe"})
        [programa] = onde(SystemProgram, controller=UNIDADES).load()
        SystemProgramMethodRole.create(
            {"system_program_id": programa.id, "system_role_id": papel.id, "method_name": metodo}
        )


def test_apagar_restrito_por_papel_vale_por_codigo_e_por_filtro(rest: Sistema) -> None:
    rest.entrar()
    nova = rest("POST", UNIDADES, corpo={"name": "Praia"})[1]["id"]
    restringir("delete")
    filtro = {"filters": [["id", "=", nova]]}
    assert rest("DELETE", UNIDADES, id=nova)[0] == rest("POST", UNIDADES, "delete", {"id": nova})[0] == 403
    assert rest("DELETE", UNIDADES, filters=json.dumps(filtro["filters"]))[0] == 403
    assert rest("DELETE", UNIDADES, corpo=filtro)[0] == rest("POST", UNIDADES, "delete_all", filtro)[0] == 403
    assert rest("GET", UNIDADES, id=nova)[0] == 200


def test_ler_restrito_por_papel_vale_para_listar_contar_e_gravar(rest: Sistema) -> None:
    rest.entrar()
    nova = rest("POST", UNIDADES, corpo={"name": "Praia"})[1]["id"]
    restringir("load")
    assert rest("GET", UNIDADES, id=nova)[0] == rest("GET", UNIDADES)[0] == 403
    for metodo in ("load", "load_all", "count_all"):
        assert rest("GET", UNIDADES, metodo, id=nova)[0] == 403
    # gravar continua podendo, mas a resposta não mostra o que a pessoa não pode ler
    assert rest("PUT", UNIDADES, corpo={"custom_code": "P"}, id=nova) == (200, {"id": nova})


def test_quem_nao_pode_gravar_nao_descobre_o_que_existe(rest: Sistema) -> None:
    rest.entrar()
    restringir("store")
    assert rest("PUT", UNIDADES, id=1)[0] == rest("PUT", UNIDADES, id=999)[0] == 403


def test_apagar_por_filtro_passa_pelo_modelo_e_deixa_registro(
    rest: Sistema, monkeypatch: pytest.MonkeyPatch
) -> None:
    rest.entrar()
    novas = [rest("POST", UNIDADES, corpo={"name": nome})[1]["id"] for nome in ("Praia", "Serra")]
    assert rest("DELETE", UNIDADES, filters=json.dumps([["id", "in", [*novas, 1]]]))[0] == 409
    assert rest("GET", UNIDADES, id=novas[0])[0] == 200  # uma não pôde sair: nenhuma saiu
    filtro = json.dumps([["id", "in", novas]])
    monkeypatch.setattr(RecordServiceExample, "MAX_LIMIT", 1)
    assert rest("DELETE", UNIDADES, filters=filtro)[0] == 400
    monkeypatch.setattr(RecordServiceExample, "MAX_LIMIT", 1000)
    assert rest("DELETE", UNIDADES, filters=filtro) == (200, 2)
    with TTransaction.open("log"):
        apagadas = onde(SystemChangeLog, tablename="system_unit", operation="deleted").load()
    assert {str(linha.primarykey) + linha.pkvalue for linha in apagadas} >= {f"id{id}" for id in novas}
    assert {linha.login for linha in apagadas} == {"ana"}


def test_servico_entra_no_cadastro_de_programas(rest: Sistema) -> None:
    programas = SystemProgramService.get_programs()
    assert UNIDADES in programas and ENTRADA not in programas
    assert UNIDADES not in SystemProgramService.get_programs(True)
    assert {"load", "store", "delete"} <= set(SystemProgramService.get_program_methods(UNIDADES))


# --- cadastro por REST -------------------------------------------------------------------------------------


def test_le_cria_altera_e_apaga_pelo_metodo_http(rest: Sistema) -> None:
    rest.entrar()
    status, nova = rest("POST", UNIDADES, corpo={"name": "Praia", "connection_name": "outro"})
    assert status == 200 and nova["name"] == "Praia" and "connection_name" not in nova
    with TTransaction.open("permission"):
        assert SystemUnit(nova["id"]).connection_name is None  # fora de ATTRIBUTES não grava
    assert rest("PUT", UNIDADES, corpo={"custom_code": "P1"}, id=nova["id"])[0] == 200
    assert rest("GET", UNIDADES, id=nova["id"]) == (200, {**nova, "custom_code": "P1"})
    filtro = json.dumps([["name", "=", "Praia"]])
    assert [u["id"] for u in rest("GET", UNIDADES, filters=filtro)[1]] == [nova["id"]]
    assert rest("GET", UNIDADES, "count_all", filters=filtro) == (200, 1)
    todas = [u["id"] for u in rest("GET", UNIDADES, order="id", direction="desc")[1]]
    assert todas == sorted(todas, reverse=True) and len(todas) >= 2
    assert rest("DELETE", UNIDADES, id=nova["id"]) == (200, None)
    for verbo in ("GET", "PUT", "DELETE"):
        assert rest(verbo, UNIDADES, corpo=None if verbo == "GET" else {"name": "x"}, id=nova["id"])[0] == 404


@pytest.mark.parametrize("escolhido", [1, 500, 9223372036854775807])
def test_criar_ignora_o_codigo_recebido(rest: Sistema, escolhido: int) -> None:
    rest.entrar()
    dados = {"id": escolhido, "name": "Trocada"}
    codigos_novos = [
        rest("POST", UNIDADES, corpo=dados)[1]["id"],
        rest("POST", UNIDADES, corpo={"name": "Trocada"}, id=escolhido)[1]["id"],
        rest("POST", UNIDADES, "store", {"data": dados})[1]["id"],
        rest("DELETE", UNIDADES, "store", {"data": dados})[1]["id"],
        rest("POST", UNIDADES, corpo={"name": "Seguinte"})[1]["id"],  # a numeração não parou
    ]
    assert escolhido not in codigos_novos and len(set(codigos_novos)) == 5
    with TTransaction.open("permission"):
        assert SystemUnit(1).name != "Trocada" and max(codigos_novos) < 100


def test_so_put_e_patch_alteram_e_so_o_que_existe(rest: Sistema) -> None:
    rest.entrar()
    for verbo in ("PUT", "PATCH"):
        nova = rest("POST", UNIDADES, corpo={"name": "Praia"})[1]["id"]
        assert rest(verbo, UNIDADES, corpo={"id": nova, "name": verbo}) == (
            200,
            {"id": nova, "name": verbo},
        )
        # o código do endereço vale mais que o do corpo
        assert rest(verbo, UNIDADES, "store", {"data": {"id": 1, "name": "x"}}, id=nova)[1]["id"] == nova
        assert rest(verbo, UNIDADES, corpo={"name": "x"})[0] == 400
        for metodo in ("", "store"):
            corpo = {"id": 500, "data": {"id": 500, "name": "x"}}
            assert rest(verbo, UNIDADES, metodo, corpo)[0] == 404
    with TTransaction.open("permission"):
        assert SystemUnit(1).name != "x" and SystemUnit.find(500) is None


def test_pedido_errado_nao_vira_erro_500(rest: Sistema) -> None:
    rest.entrar()
    assert rest("DELETE", UNIDADES)[0] == 400  # sem filtro apagaria tudo
    assert rest("DELETE", UNIDADES, id=1)[0] == 409  # há pessoas nela
    assert rest("GET", UNIDADES, id="abc")[0] in (400, 404)
    assert rest("GET", UNIDADES, "delete", id=1)[0] == 400
    assert rest("GET", UNIDADES, filters=json.dumps([["connection_name", "=", "x"]]))[0] == 400
    assert rest("GET", UNIDADES, limit=1001)[0] == 400
    assert rest("POST", UNIDADES, "store", {"data": "texto"})[0] == 400
    assert rest("POST", "", corpo={"class": ["x"]})[0] in (400, 403)
    for corpo in ("[1]", "{", '"a"'):
        resposta = rest.cliente.post(f"/rest?class={UNIDADES}", content=corpo)
        assert resposta.status_code == 400 and resposta.json()["status"] == "error"
    grande = rest.cliente.post(f"/rest?class={UNIDADES}", content=b"x" * (2 * 1024 * 1024 + 1))
    assert grande.status_code == 413 and grande.json()["status"] == "error"
    assert rest.cliente.options("/rest").json()["status"] == "error"


def test_exemplo_so_alcanca_as_unidades_da_pessoa(rest: Sistema) -> None:
    with TTransaction.open("permission"):
        alheia = SystemUnit.create({"name": "Alheia"}).id
    rest.entrar()
    minha = rest("POST", UNIDADES, corpo={"name": "Minha"})[1]["id"]
    assert [u["id"] for u in rest("GET", UNIDADES, order="id")[1]] == [1, minha]
    assert rest("GET", UNIDADES, "count_all") == (200, 2)
    for verbo in ("GET", "PUT", "PATCH", "DELETE"):
        assert rest(verbo, UNIDADES, corpo=None if verbo == "GET" else {"name": "x"}, id=alheia)[0] == 404
    filtro = json.dumps([["id", "=", alheia]])
    assert rest("GET", UNIDADES, filters=filtro) == (200, [])
    assert rest("DELETE", UNIDADES, filters=filtro) == (200, 0)
    assert rest("DELETE", UNIDADES)[0] == 400  # sem filtro, nem as dela
    with TTransaction.open("permission"):
        assert SystemUnit(alheia).name == "Alheia"
        onde(SystemUserUnit, system_user_id=usuario("bia").id).delete()
        usuario("bia").add_system_user_unit(SystemUnit(minha))
    assert rest("DELETE", UNIDADES, id=minha)[0] == 409  # há outra pessoa nela, e a ligação da Ana fica
    assert rest("GET", UNIDADES, id=minha)[0] == 200
    for gancho in ("get_scope", "on_create", "on_before_remove"):
        assert rest("POST", UNIDADES, gancho)[0] == 404


def test_exemplo_nao_atende_quem_usa_a_conta_de_outra_pessoa(rest: Sistema, navegador: Navegador) -> None:
    navegador.entrar("ana", SENHA)
    navegador(UNIDADES, "load_all", static="1")
    assert navegador.status == 200
    navegador.entrar()
    navegador.casca()
    navegador("SystemUserList", "on_impersonation", id=usuario_id("ana"))
    pedidos: list[tuple[str, dict[str, Any]]] = [
        ("load_all", {}),
        ("load", {"id": 1}),
        ("delete", {"id": 1}),
        ("store", {"data": {"name": "Nova"}}),
    ]
    for metodo, param in pedidos:
        navegador(UNIDADES, metodo, static="1", **param)
        assert navegador.status == 403, metodo
    with TTransaction.open("permission"):
        assert not onde(SystemUnit, name="Nova").count()


def test_filtro_malformado_responde_400(rest: Sistema, bancos: Any) -> None:
    rest.entrar()
    enorme = 10**30
    ruins: list[Any] = [
        "[" * 5000,
        [["id", "=", 1]] * 51,
        [["id", "in", list(range(1001))]],
        [["id", "in", list(range(600))], ["id", "not in", list(range(600))]],
        [["id", "=", enorme]],
        [["id", "in", [1, enorme]]],
        [["id", "between", [-enorme, enorme]]],
    ]
    for ruim in ruins:
        for verbo, metodo in (("POST", "load_all"), ("POST", "count_all"), ("POST", "delete_all")):
            status, texto = rest(verbo, UNIDADES, metodo, {"filters": ruim})
            assert status == 400 and len(texto) < 250, (str(ruim)[:60], status, texto)
    assert rest("GET", UNIDADES, filters="[" * 5000)[0] == 400
    assert rest("GET", UNIDADES, offset="9" * 30)[0] == rest("GET", UNIDADES, offset="9" * 19)[0] == 400
    assert rest("GET", UNIDADES, offset=5000) == (200, [])
    assert rest("PUT", UNIDADES, corpo={"id": enorme, "name": "x"})[0] == 400
    # o SQLite compara número com texto; o PostgreSQL não
    esperado = 200 if _eh_sqlite() else 400
    assert rest("GET", UNIDADES, filters=json.dumps([["id", "like", "1%"]]))[0] == esperado
    assert rest("GET", UNIDADES, filters=json.dumps([["id", "=", "abc"]]))[0] == esperado
    assert rest("GET", UNIDADES, filters=json.dumps([["id", "=", 1]] * 50))[0] == 200


def _eh_sqlite() -> bool:
    with TTransaction.open("permission"):
        return bool(TTransaction.get_database_info()["type"] == "sqlite")


def test_lista_sem_limite_para_no_maximo(rest: Sistema, monkeypatch: pytest.MonkeyPatch) -> None:
    rest.entrar()
    assert rest("POST", UNIDADES, corpo={"name": "Praia"})[0] == 200
    monkeypatch.setattr(RecordServiceExample, "MAX_LIMIT", 1)
    assert len(rest("GET", UNIDADES)[1]) == 1 and rest("GET", UNIDADES, "count_all")[1] >= 2


def test_o_log_de_requisicoes_nao_guarda_senha_nem_codigo(
    rest: Sistema, config_do_app: dict[str, Any]
) -> None:
    config_do_app["general"]["request_log"] = "1"
    rest.entrar()
    rest("GET", UNIDADES)
    with TTransaction.open("log"):
        registros = SystemRequestLog.order_by("id").load()
    assert [(r.endpoint, r.class_name, r.login) for r in registros][-1] == ("rest", UNIDADES, "ana")
    tudo = str([r.to_array() for r in registros])
    assert SENHA not in tudo and rest.codigo not in tudo


def test_recusa_entra_no_log_de_requisicoes(rest: Sistema, config_do_app: dict[str, Any]) -> None:
    config_do_app["general"]["request_log"] = "1"
    rest.entrar()
    rest("GET", UNIDADES)
    rest("DELETE", UNIDADES, id=1)
    rest("GET", "SystemUser")
    rest("GET", UNIDADES, codigo="inventado")
    rest.pedir(senha="Segredo#999")
    injecao = "(SELECT login FROM system_request_log)"
    rest("GET", injecao, "NOESC:1")
    for classe in (UNIDADES, "SystemUser"):  # metade de um emoji
        rest.cliente.post(
            f"/rest?class={classe}",
            content='{"name": "\\ud83d"}',
            headers={"Authorization": f"Bearer {rest.codigo}"},
        )
    config_do_app["rest"]["requests_per_minute"] = 1
    rest("GET", UNIDADES)
    with TTransaction.open("log"):
        linhas = SystemRequestLog.order_by("id").load()
    assert [(n.response_status, n.class_name or "", n.login or "") for n in linhas] == [
        (200, ENTRADA, "ana"),
        (200, UNIDADES, "ana"),
        (409, UNIDADES, "ana"),
        (403, "SystemUser", "ana"),
        (401, UNIDADES, ""),
        (401, ENTRADA, ""),
        (403, "", "ana"),  # o texto que seria SQL não chega ao banco
        (400, "", "ana"),
        (403, "", "ana"),
        (429, UNIDADES, "ana"),
    ]
    tudo = str([n.to_array() for n in linhas])
    assert "Segredo#999" not in tudo and "inventado" not in tudo and rest.codigo not in tudo


def test_log_fora_do_ar_nao_troca_a_resposta(rest: Sistema, config_do_app: dict[str, Any]) -> None:
    rest.entrar()
    config_do_app["general"].update(request_log="1", request_log_service="NaoExiste")
    assert rest("DELETE", UNIDADES, id=1)[0] == 409


# --- limite de pedidos e chave geral ----------------------------------------------------------------------


def test_limite_por_pessoa_soma_os_codigos_dela(rest: Sistema, config_do_app: dict[str, Any]) -> None:
    config_do_app["rest"]["requests_per_minute"] = 3
    um, outro, bia = rest.entrar().codigo, rest.entrar().codigo, rest.entrar("bia").codigo
    assert [rest("GET", UNIDADES, codigo=c)[0] for c in (um, outro, um, outro)] == [200, 200, 200, 429]
    assert rest("GET", UNIDADES, codigo=bia)[0] == 403
    resposta = rest.cliente.get(f"/rest?class={UNIDADES}", headers={"Authorization": f"Bearer {um}"})
    assert 0 < int(resposta.headers["retry-after"]) <= 60


def test_limite_por_endereco_vale_sem_codigo(rest: Sistema, config_do_app: dict[str, Any]) -> None:
    config_do_app["rest"]["requests_per_minute_per_address"] = 2
    assert [rest("GET", UNIDADES)[0] for _ in range(3)] == [401, 401, 429]


def test_desligado_e_sem_autenticador(rest: Sistema, config_do_app: dict[str, Any]) -> None:
    rest.entrar()
    config_do_app["rest"]["enabled"] = "0"
    assert rest("GET", UNIDADES)[0] == 404
    sem = TestClient(criar_app(casca, MemorySessionHandler()), base_url="https://testserver")
    assert sem.get("/rest").status_code == 404


def test_criar_codigos_ao_mesmo_tempo(rest: Sistema) -> None:
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(5) as juntos:
        respostas = list(juntos.map(lambda _: rest.pedir("bia")[0], range(5)))
    assert set(respostas) <= {200, 429} and respostas.count(200) == len(codigos()) > 0
    with TTransaction.open("permission"):
        assert SystemRestTokenService.revoke(usuario("bia").id) == respostas.count(200)
