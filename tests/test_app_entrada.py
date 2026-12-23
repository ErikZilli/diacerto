"""Entrada no sistema: senha, bloqueio, segundo fator, termos, unidade, recuperação e queda da sessão."""

from __future__ import annotations

import re
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from html import unescape
from itertools import count
from pathlib import Path
from typing import Any

import pytest

from app.database import __main__ as comando
from app.lib.util import cifra, totp
from app.lib.util.segundo_plano import depois, esperar
from app.model.admin.SystemPasswordReset import SystemPasswordReset
from app.model.admin.SystemPreference import SystemPreference
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserOldPassword import SystemUserOldPassword
from app.model.communication.SystemMailOutbox import SystemMailOutbox
from app.model.log.SystemAccessLog import SystemAccessLog
from app.service.auth import repetidas
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService as Entrada
from app.service.auth.ApplicationAuthenticationService import LoginStep
from app.service.auth.SystemLoginAttemptService import BloqueadoError, SystemLoginAttemptService
from app.service.auth.SystemPasswordService import SystemPasswordService as Senha
from app.service.auth.SystemTwoFactorService import SystemTwoFactorService as DoisFatores
from app.service.auth.SystemTwoFactorService import contexto
from app.service.system.SystemPermissionService import SystemPermissionService
from nucleo.core import AdiantiApplicationConfig, NucleoError
from nucleo.core.contexto import escopo_requisicao, requisicao_atual
from nucleo.core.excecoes import NaoAutenticadoError, ValidacaoError
from nucleo.core.relogio import definir_relogio
from nucleo.database import TTransaction
from nucleo.registry import TSession
from tests.apoio_app import bancos, bancos_vazios

pytestmark = pytest.mark.usefixtures("bancos")
# o tema é de cada pessoa, então todos podem gravar o seu
_CLASSES = ("LoginForm", "EmptyPage", "SearchBox", "SystemPermissionController", "SystemThemeController")
DE_TODOS = dict.fromkeys(_CLASSES, True)
SENHA = "Certa#12345"


@pytest.fixture(autouse=True)
def ambiente(bancos: Any, relogio: Any, tmp_path: Path) -> Iterator[None]:
    config = AdiantiApplicationConfig.get()
    config["general"].update(
        url="https://app.exemplo.com.br/",
        title="Pylar",
        validate_strong_pass="1",
        seed="s" * 32,
        mail_dir=str(tmp_path / "emails"),
    )
    config["permission"] = {"reset_password": "1"}
    requisicao_atual().http_method = "POST"
    requisicao_atual().ip = "10.0.0.1"
    with TTransaction.open("permission"):
        SystemPreference.set_preference("mail_from", "sistema@x.com")
        SystemUser.create(
            {
                "name": "Ana",
                "login": "ana",
                "active": "Y",
                "email": "ana@x.com",
                "password": SystemUser.password_hash(SENHA),
            }
        )
    yield
    esperar()  # antes de o banco do teste sumir


def geral(**dados: Any) -> None:
    AdiantiApplicationConfig.get()["general"].update(dados)


def ana() -> SystemUser:
    with TTransaction.open("permission"):
        usuario = SystemUser.new_from_login("ana")
        assert usuario is not None
        return usuario


def mudar(**dados: Any) -> None:
    with TTransaction.open("permission"):
        usuario = SystemUser.new_from_login("ana")
        assert usuario is not None
        usuario.from_array(dados)
        usuario.store()


def acessos() -> list[Any]:
    with TTransaction.open("log"):
        return SystemAccessLog.order_by("id").load()


_numero = count()


def errada() -> str:
    """Sempre outra: a mesma senha errada de novo conta junto com a primeira."""
    return f"errada{next(_numero)}"


def errar(vezes: int, login: str = "ana", senha: str = "") -> None:
    for _ in range(vezes):
        with pytest.raises(NucleoError, match="senha incorreta"):
            Entrada.login(login, senha or errada())


def tentativas() -> list[int]:
    """Quanto somou cada conta: a dupla, o endereço e o login."""
    with TTransaction.open("permission") as conn:
        linhas = conn.query("SELECT attempts FROM system_login_attempt ORDER BY id").fetch_all()
    return [linha["attempts"] for linha in linhas]


# --- senha e sessão ------------------------------------------------------------------------------------


def test_entrar_e_sair() -> None:
    TSession.set_value("resto", "de quem usou antes")
    antes = TSession.get_id()
    assert Entrada.login("ana", SENHA) is LoginStep.DONE
    assert TSession.get_id() != antes and TSession.get_value("resto") is None
    assert (TSession.get_value("logged"), TSession.get_value("username")) == (True, "Ana")
    assert TSession.get_value("programs") == DE_TODOS
    sessao = TSession.get_id()
    Entrada.logout()
    assert TSession.get_value("logged") is None and TSession.get_id() != sessao
    [acesso] = acessos()
    assert (acesso.login, acesso.access_ip, acesso.impersonated) == ("ana", "10.0.0.1", "N")
    assert acesso.login_time == acesso.logout_time == "2026-12-22 10:30:00"
    assert acesso.sessionid not in (antes, sessao) and len(acesso.sessionid) == 64


def test_senha_errada_nao_deixa_nada_na_sessao() -> None:
    errar(1)
    assert TSession.get_value("logged") is None and TSession.get_value("login_pendente") is None
    assert acessos() == []


def test_falha_no_registro_do_acesso_nao_deixa_entrar(monkeypatch: pytest.MonkeyPatch) -> None:
    def falhar(*_: Any) -> None:
        raise NucleoError("log fora do ar")

    monkeypatch.setattr(
        "app.service.log.SystemAccessLogService.SystemAccessLogService.register_login", falhar
    )
    with pytest.raises(NucleoError, match="fora do ar"):
        Entrada.login("ana", SENHA)
    assert TSession.get_value("logged") is None


# --- bloqueio ------------------------------------------------------------------------------------------


def test_bloqueio_depois_de_cinco_erros_vence_sozinho(relogio: Any) -> None:
    errar(5)
    for senha in (SENHA, "errada"):  # nem a certa entra, e insistir não aumenta o prazo
        with pytest.raises(BloqueadoError, match="15 minuto"):
            Entrada.login("ana", senha)
    relogio.momento += timedelta(minutes=14)
    with pytest.raises(BloqueadoError, match="em 1 minuto"):
        Entrada.login("ANA ", SENHA)
    relogio.momento += timedelta(minutes=1)
    assert Entrada.login("ana", SENHA) is LoginStep.DONE


def test_a_mesma_senha_errada_conta_uma_tentativa() -> None:
    geral(multiunit="1")
    for n in range(1, 6):
        senha = errada()
        assert Entrada.get_units("ana", senha) == {}  # sai do campo
        errar(1, senha=senha)  # e clica em Entrar: na quinta ainda é "senha incorreta", e não bloqueio
        assert tentativas() == [n] * 3
    with pytest.raises(BloqueadoError):  # a sexta senha
        Entrada.login("ana", errada())


def test_bloqueado_repetir_a_senha_certa_nao_passa() -> None:
    errar(5)
    for _ in range(3):
        with pytest.raises(BloqueadoError):
            Entrada.login("ana", SENHA)


def test_so_o_mesmo_par_do_mesmo_endereco_conta_junto() -> None:
    errar(2, senha="x")
    assert tentativas() == [1, 1, 1]
    errar(1, "an", "ax")  # as mesmas letras, divididas em outro lugar
    requisicao_atual().ip = "10.0.0.2"
    errar(1, senha="x")
    assert sum(tentativas()) == 9


def test_a_repeticao_vale_poucos_minutos_e_poucas_vezes(relogio: Any) -> None:
    errar(6, senha="x")
    assert tentativas() == [1, 1, 1]
    errar(1, senha="x")  # passou das cinco repetições: conta de novo
    assert tentativas() == [2, 2, 2]
    relogio.momento += timedelta(minutes=5)
    errar(1, senha="x")
    assert tentativas() == [3, 3, 3]


def test_a_repeticao_confere_a_senha_e_nao_devolve_o_que_nao_somou() -> None:
    errar(1, "outro")
    errar(1, senha="NovaForte#12")
    mudar(password=SystemUser.password_hash("NovaForte#12"))
    assert Entrada.login("ana", "NovaForte#12") is LoginStep.DONE  # a senha passou a ser essa
    assert sorted(tentativas()) == [1, 1, 2]  # do endereço não saiu nada


def test_a_memoria_das_repetidas_tem_teto_e_nao_guarda_a_senha(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(repetidas, "TETO", 3)
    for n in range(5):
        errar(1, senha=f"S3GR3DO{n}")
    guardado = SystemLoginAttemptService.repetidas._pares
    assert len(guardado) == 3 and "S3GR3DO" not in repr(guardado) and "ana" not in repr(guardado)


def test_repeticoes_ao_mesmo_tempo_nao_passam_do_maximo() -> None:
    pares = repetidas.Repetidas()
    with ThreadPoolExecutor(8) as juntos:  # nas threads vale a hora de verdade
        juntos.submit(pares.guardar, "ana", "x", "ip").result()
        livres = list(juntos.map(lambda _: pares.gastar("ana", "x", "ip"), range(40)))
    assert livres.count(True) == repetidas.VEZES


def test_bloqueio_nao_diz_se_o_login_existe() -> None:
    errar(5, "ninguem")
    with pytest.raises(BloqueadoError):
        Entrada.login("ninguem", "x")


def test_acertar_zera_a_conta_do_login() -> None:
    errar(4)
    Entrada.login("ana", SENHA)
    errar(4)
    Entrada.login("ana", SENHA)


def test_outro_endereco_nao_e_bloqueado_ate_o_limite_do_login() -> None:
    errar(5)
    for n in range(2, 5):
        requisicao_atual().ip = f"10.0.0.{n}"
        errar(5)
    requisicao_atual().ip = "10.0.0.9"
    with pytest.raises(BloqueadoError):  # 20 erros no mesmo login, de qualquer lugar
        Entrada.login("ana", SENHA)


def test_um_endereco_tentando_muitos_logins_e_bloqueado() -> None:
    AdiantiApplicationConfig.get()["permission"]["login_max_attempts"] = 1
    for n in range(9):
        errar(1, f"login{n}")
    Entrada.login("ana", SENHA)  # acerto só devolve a própria tentativa
    errar(1, "login9")
    with pytest.raises(BloqueadoError):
        Entrada.login("ana", SENHA)


def test_o_que_foi_digitado_no_login_nao_fica_no_banco() -> None:
    errar(1, "MinhaSenha#1")
    with TTransaction.open("permission") as conn:
        assert "minhasenha" not in str(conn.query("SELECT * FROM system_login_attempt").fetch_all()).lower()


# --- segundo fator -------------------------------------------------------------------------------------

SEGREDO = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"


@pytest.mark.parametrize(
    ("segundos", "esperado"),
    [(59, "287082"), (1111111109, "081804"), (2000000000, "279037"), (20000000000, "353130")],
)
def test_totp_com_os_exemplos_da_rfc_6238(segundos: int, esperado: str) -> None:
    assert totp.codigo(SEGREDO, segundos // 30) == esperado
    assert totp.passo_do_codigo(SEGREDO, f"{esperado[:3]} {esperado[3:]}", segundos + 30) == segundos // 30
    assert totp.passo_do_codigo(SEGREDO, esperado, segundos + 90) is None


def codigo(relogio: Any, segredo: str = SEGREDO) -> str:
    return totp.codigo(segredo, int(relogio.momento.timestamp()) // 30)


def ligar_2fa() -> None:
    mudar(otp_secret=cifra.cifrar(SEGREDO, contexto(ana().id)))


def test_segundo_fator_na_entrada(relogio: Any) -> None:
    ligar_2fa()
    assert Entrada.login("ana", SENHA) is LoginStep.TWO_FACTOR
    assert TSession.get_value("logged") is None and acessos() == []
    for pular in (Entrada.accept_terms, Entrada.get_unit_options):
        with pytest.raises(NaoAutenticadoError):
            pular()
        Entrada.login("ana", SENHA)
    for errado in ("", "000000x", "٠٠٠٠٠٠"):
        with pytest.raises(NucleoError, match="Código de autenticação inválido"):
            Entrada.confirm_code(errado)
    assert Entrada.confirm_code(codigo(relogio)) is LoginStep.DONE
    Entrada.login("ana", SENHA)
    with pytest.raises(NucleoError, match="Código de autenticação inválido"):  # cada código entra uma vez
        Entrada.confirm_code(codigo(relogio))
    relogio.momento += timedelta(seconds=30)
    assert Entrada.confirm_code(codigo(relogio)) is LoginStep.DONE


def test_segundo_fator_tem_limite_que_a_senha_certa_nao_zera(relogio: Any) -> None:
    ligar_2fa()
    for _ in range(5):
        Entrada.login("ana", SENHA)
        with pytest.raises(NucleoError, match="inválido"):
            Entrada.confirm_code("x")
    Entrada.login("ana", SENHA)
    with pytest.raises(BloqueadoError):
        Entrada.confirm_code(codigo(relogio))


def test_a_etapa_pendente_vence_e_cai_se_a_senha_mudar(relogio: Any) -> None:
    ligar_2fa()
    Entrada.login("ana", SENHA)
    relogio.momento += timedelta(minutes=11)
    with pytest.raises(NaoAutenticadoError):
        Entrada.confirm_code(codigo(relogio))
    Entrada.login("ana", SENHA)
    mudar(password=SystemUser.password_hash("OutraForte#1"))
    with pytest.raises(NaoAutenticadoError):
        Entrada.confirm_code(codigo(relogio))
    with pytest.raises(NaoAutenticadoError):  # sem ter passado pela senha
        Entrada.confirm_code(codigo(relogio))


def test_ligar_e_desligar_o_segundo_fator(relogio: Any, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(NaoAutenticadoError):
        DoisFatores.begin(SENHA)
    Entrada.login("ana", SENHA)
    dados = DoisFatores.begin(SENHA)
    assert dados["uri"].startswith("otpauth://totp/Pylar:ana?secret=" + dados["secret"])
    with pytest.raises(NucleoError, match="inválido"):
        DoisFatores.enable("000000x")
    assert ana().otp_secret is None
    DoisFatores.enable(codigo(relogio, dados["secret"]))
    guardado = str(ana().otp_secret)
    assert dados["secret"] not in guardado and dados["secret"] not in str(TSession._valores())
    assert cifra.decifrar(guardado, contexto(ana().id)) == dados["secret"]
    DoisFatores.begin(SENHA)
    with pytest.raises(NucleoError, match="já está ligada"):
        DoisFatores.enable("1")
    with pytest.raises(NucleoError, match="inválido"):
        DoisFatores.disable("1")
    relogio.momento += timedelta(seconds=60)
    DoisFatores.disable(codigo(relogio, dados["secret"]))
    assert ana().otp_secret is None
    ligar_2fa()
    assert comando.main(["sem-2fa", "ana"]) == 0
    assert ana().otp_secret is None
    with pytest.raises(NucleoError, match="Usuário não encontrado"):
        comando.sem_2fa("ninguem")


def test_migra_segredos_que_estavam_em_texto(relogio: Any, capsys: pytest.CaptureFixture[str]) -> None:
    mudar(otp_secret=SEGREDO)
    Entrada.login("ana", SENHA)
    with pytest.raises(NucleoError, match="dado protegido"):  # texto puro não é aceito
        Entrada.confirm_code(codigo(relogio))
    comando.preparar()
    assert "1 chave(s) do segundo fator" in capsys.readouterr().out
    guardado = ana().otp_secret
    assert SEGREDO not in str(guardado)
    comando.preparar()
    assert ana().otp_secret == guardado, "rodar de novo não cifra duas vezes"
    Entrada.login("ana", SENHA)
    assert Entrada.confirm_code(codigo(relogio)) is LoginStep.DONE


def test_cifra() -> None:
    um, dois = cifra.cifrar(SEGREDO, "a:1"), cifra.cifrar(SEGREDO, "a:1")
    assert um != dois and cifra.decifrar(um, "a:1") == cifra.decifrar(dois, "a:1") == SEGREDO
    trocado = um[:-6] + ("A" if um[-6] != "A" else "B") + um[-5:]
    for valor, dono in ((um, "a:2"), (trocado, "a:1"), ("v1:", "a:1"), ("v1:é", "a:1"), (SEGREDO, "a:1")):
        with pytest.raises(NucleoError, match="dado protegido"):
            cifra.decifrar(valor, dono)
    geral(seed="outro seed, com mais de trinta e dois caracteres")
    with pytest.raises(NucleoError, match="dado protegido"):
        cifra.decifrar(um, "a:1")
    geral(seed="", debug="1")
    with pytest.raises(NucleoError, match="PYLAR_SEED"):
        cifra.cifrar(SEGREDO, "a:1")


# --- termos, senha vencida e unidade -------------------------------------------------------------------


def test_etapas_na_ordem() -> None:
    geral(
        require_terms="1",
        multiunit="1",
        password_renewal_interval=30,
        multi_lang="1",
        lang_options={"en": "E"},
    )
    with TTransaction.open("permission"):
        SystemPreference.set_preference("term_policy", "Leia")
        usuario = SystemUser.new_from_login("ana")
        assert usuario is not None
        for nome in ("Matriz", "Filial", "Alheia"):
            unidade = SystemUnit.create({"name": nome, "custom_code": nome[0]})
            if nome != "Alheia":
                usuario.add_system_user_unit(unidade)
    assert Entrada.login("ana", SENHA, lang_id="en") is LoginStep.UNIT
    assert Entrada.get_unit_options() == {1: "Matriz", 2: "Filial"}
    with pytest.raises(NaoAutenticadoError):  # e ninguém segue sem ela
        Entrada.accept_terms()
    assert Entrada.login("ana", SENHA, unit_id=3) is LoginStep.UNIT  # a de outra pessoa não vale
    assert Entrada.login("ana", SENHA, unit_id="2", lang_id="en") is LoginStep.TERMS
    assert Entrada.get_terms() == "Leia"
    assert Entrada.accept_terms() is LoginStep.RENEW_PASSWORD
    assert ana().accepted_term_policy_data == "ip=10.0.0.1 user_agent="
    with pytest.raises(NucleoError, match="não conferem"):
        Entrada.renew_password("NovaForte#12", "NovaForte#13")
    with pytest.raises(NucleoError, match="já usou"):
        Entrada.renew_password(SENHA, SENHA)
    assert TSession.get_value("logged") is None
    assert Entrada.renew_password("NovaForte#12", "NovaForte#12") is LoginStep.DONE
    assert (TSession.get_value("userunitid"), TSession.get_value("userunitname")) == (2, "Filial")
    assert Entrada.login("ana", "NovaForte#12", unit_id=1) is LoginStep.DONE
    assert TSession.get_value("user_language") is None  # a segunda entrada não pediu idioma
    assert Entrada.login("ana", "NovaForte#12", unit_id=1, lang_id="en") is LoginStep.DONE
    assert (TSession.get_value("userunitcustomcode"), TSession.get_value("user_language")) == ("M", "en")


def test_uma_unidade_so_nao_pergunta() -> None:
    geral(multiunit="1", multi_database="1")
    with TTransaction.open("permission"):
        usuario = SystemUser.new_from_login("ana")
        assert usuario is not None
        usuario.add_system_user_unit(SystemUnit.create({"name": "Matriz", "connection_name": "b1"}))
    assert Entrada.login("ana", SENHA) is LoginStep.DONE
    assert (TSession.get_value("userunitid"), TSession.get_value("unit_database")) == (1, "b1")


# --- troca e recuperação -------------------------------------------------------------------------------


def link() -> tuple[str, str]:
    """Do último e-mail, no arquivo que faz as vezes do envio."""
    esperar()
    pasta = Path(AdiantiApplicationConfig.get()["general"]["mail_dir"])
    texto = unescape(max(pasta.glob("*.eml")).read_text("utf-8"))
    achado = re.search(r"https://\S+token=([\w-]+)", texto)
    assert achado is not None
    return achado[0], achado[1]


def test_trocar_a_propria_senha() -> None:
    with pytest.raises(NaoAutenticadoError):
        Senha.change(SENHA, "NovaForte#12", "NovaForte#12")
    Entrada.login("ana", SENHA)
    with pytest.raises(NucleoError, match="senha incorreta"):
        Senha.change("errada", "NovaForte#12", "NovaForte#12")
    with pytest.raises(ValidacaoError):
        Senha.change(SENHA, "fraca", "fraca")
    with pytest.raises(NucleoError, match="obrigatório"):
        Senha.change(SENHA, "", "")
    Senha.change(SENHA, "NovaForte#12", "NovaForte#12")
    assert Entrada.check_session()  # quem trocou continua dentro


def test_recuperar_a_senha() -> None:
    requisicao_atual().url = "https://site-falso.com/"
    requisicao_atual().headers["Host"] = "site-falso.com"
    Senha.request_reset("ana")
    endereco, token = link()
    assert endereco.startswith(
        "https://app.exemplo.com.br/?class=SystemPasswordResetForm&method=on_load&token="
    )
    with TTransaction.open("permission") as conn:
        assert token not in str(conn.query("SELECT * FROM system_password_reset").fetch_all())
    with pytest.raises(ValidacaoError):  # senha recusada não gasta o link
        Senha.reset(token, "fraca", "fraca")
    errar(5)
    Senha.reset(token, "NovaForte#12", "NovaForte#12")
    assert Entrada.login("ana", "NovaForte#12") is LoginStep.DONE  # e desfaz o bloqueio
    with pytest.raises(NucleoError, match="não vale mais"):
        Senha.reset(token, "OutraForte#1", "OutraForte#1")


def test_link_vence_e_cai_quando_a_senha_muda(relogio: Any) -> None:
    Senha.request_reset("ana")
    primeiro = link()[1]
    Senha.request_reset("ana")
    segundo = link()[1]
    relogio.momento += timedelta(minutes=60)
    for token in (primeiro, segundo, "", "x"):
        with pytest.raises(NucleoError, match="não vale mais"):
            Senha.reset(token, "NovaForte#12", "NovaForte#12")
    Senha.request_reset("ana")
    Entrada.login("ana", SENHA)
    Senha.change(SENHA, "NovaForte#12", "NovaForte#12")  # trocar a senha também anula
    with pytest.raises(NucleoError, match="não vale mais"):
        Senha.reset(link()[1], "OutraForte#1", "OutraForte#1")


def test_senha_repetida_nao_gasta_o_link() -> None:
    geral(password_renewal_interval=30)
    Senha.request_reset("ana")
    with pytest.raises(NucleoError, match="já usou"):
        Senha.reset(link()[1], SENHA, SENHA)
    Senha.reset(link()[1], "NovaForte#12", "NovaForte#12")


def test_pedido_de_link_responde_igual_para_todos() -> None:
    respostas = {Senha.request_reset("ana"), Senha.request_reset("ninguem")}
    esperar()
    mudar(active="N")
    respostas.add(Senha.request_reset("ana"))
    esperar()
    mudar(active="Y", email="")
    respostas.add(Senha.request_reset("ana"))
    esperar()
    mudar(email="ana@x.com")
    respostas |= {Senha.request_reset("ana") for _ in range(5)}
    assert len(respostas) == 1
    esperar()
    with TTransaction.open("communication"):
        assert SystemMailOutbox.count() == 3  # cinco pedidos por prazo, dois deles sem envio possível
    with TTransaction.open("permission"):
        SystemUser.new_from_login("ana").delete()  # type: ignore[union-attr]
        assert SystemPasswordReset.count() == 0


def test_link_sai_com_outra_gravacao_no_banco() -> None:
    """No SQLite, ler e gravar na mesma transação falha na hora se outra pessoa estiver gravando."""
    with TTransaction.open("permission"):
        mudanca = SystemUser.new_from_login("ana")
        assert mudanca is not None
        mudanca.phone = "1"
        mudanca.store()
        depois(Senha._mandar_link, "ana", "https://exemplo.com.br", 60)
        time.sleep(0.4)
    esperar()
    with TTransaction.open("communication"):
        assert SystemMailOutbox.count() == 1


def test_recuperacao_desligada_ou_sem_endereco() -> None:
    geral(url="")
    with pytest.raises(NucleoError, match="general.url"):
        Senha.request_reset("ninguem")
    AdiantiApplicationConfig.get()["permission"]["reset_password"] = "0"
    with pytest.raises(NucleoError, match="desligada"):
        Senha.request_reset("ana")


def test_desligar_a_recuperacao_anula_os_links_enviados() -> None:
    Senha.request_reset("ana")
    codigo = link()[1]
    permissao = AdiantiApplicationConfig.get()["permission"]
    Senha.void_links_if_disabled()  # ligada: não mexe em nada
    permissao["reset_password"] = "0"
    with pytest.raises(NucleoError, match="desligada"):
        Senha.reset(codigo, "NovaForte#12", "NovaForte#12")
    Senha.void_links_if_disabled()
    permissao["reset_password"] = "1"  # ligar de novo não traz o link de volta
    with pytest.raises(NucleoError, match="não vale mais"):
        Senha.reset(codigo, "NovaForte#12", "NovaForte#12")


def test_inativo_nao_usa_o_link() -> None:
    Senha.request_reset("ana")
    esperar()
    mudar(active="N")
    with pytest.raises(NucleoError, match="não vale mais"):
        Senha.reset(link()[1], "NovaForte#12", "NovaForte#12")


# --- queda da sessão -----------------------------------------------------------------------------------


def outra_requisicao(relogio: Any, dados: dict[str, Any]) -> Any:
    escopo = escopo_requisicao({}, {}, http_method="POST")

    class Contexto:
        def __enter__(self) -> None:
            escopo.__enter__()
            definir_relogio(relogio)
            for nome, valor in dados.items():
                TSession.set_value(nome, valor)

        def __exit__(self, *erro: Any) -> None:
            escopo.__exit__(*erro)

    return Contexto()


@pytest.mark.parametrize("motivo", ["senha", "inativo", "apagado", "outro aparelho"])
def test_sessao_cai(motivo: str, relogio: Any) -> None:
    Entrada.login("ana", SENHA)
    dados = dict(TSession._valores())
    dados["programs"] = {"LoginForm": True, "ClienteList": True}
    with outra_requisicao(relogio, dados):
        assert Entrada.check_action("ClienteList")
        assert not Entrada.check_action("OutraList")
    if motivo == "senha":
        mudar(password=SystemUser.password_hash("OutraForte#1"))
    elif motivo == "inativo":
        mudar(active="N")
    elif motivo == "apagado":
        with TTransaction.open("permission"):
            SystemUser(ana().id).delete()
    else:  # a sessão desta requisição já é outra
        geral(concurrent_sessions="0")
    with outra_requisicao(relogio, dados):
        assert not Entrada.check_action("ClienteList")
        assert TSession.get_value("logged") is None
        assert Entrada.check_action("LoginForm")


def test_sessao_unica_vale_para_a_ultima_entrada() -> None:
    geral(concurrent_sessions="0")
    Entrada.login("ana", SENHA)
    assert Entrada.check_session()


def test_recarregar_permissoes() -> None:
    from app.model.admin.SystemProgram import SystemProgram

    Entrada.login("ana", SENHA)
    with TTransaction.open("permission"):
        programa = SystemProgram.create({"name": "A", "controller": "AList"})
        ana_ = SystemUser(ana().id)
        ana_.add_system_user_program(programa)
    mudar(frontpage_id=programa.id)
    SystemPermissionService.reload_permissions()
    assert TSession.get_value("programs") == {"AList": True, **DE_TODOS}
    assert requisicao_atual().comandos[-1]["action"]["class"] == "AList"


def test_nova_senha_pelo_comando_desbloqueia_e_guarda_a_anterior() -> None:
    geral(password_renewal_interval=30)
    errar(5)
    senha = comando.nova_senha("ana")
    with TTransaction.open("permission"):
        assert SystemUserOldPassword.count() == 1
    assert Entrada.login("ana", senha) is LoginStep.DONE
