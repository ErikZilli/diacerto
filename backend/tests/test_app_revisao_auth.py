"""Um teste por achado de docs/revisao/2026-12-22-seguranca-auth.md."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest

from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService as Entrada
from app.service.auth.ApplicationAuthenticationService import LoginStep
from app.service.auth.SystemLoginAttemptService import BloqueadoError
from app.service.system.SystemScheduleService import SystemScheduleService
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import NucleoError
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios
from tests.test_app_entrada import SENHA, ambiente, errar

pytestmark = pytest.mark.usefixtures("bancos")


def de(ip: str) -> None:
    requisicao_atual().ip = ip


def insistir(vezes: int, login: str = "ana") -> None:
    for _ in range(vezes):
        with pytest.raises(NucleoError):
            Entrada.login(login, "errada")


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


# --- 12. endereço bloqueado não grava mais, e as contas vencidas somem ----------------------------------


def test_12_tentativa_recusada_nao_grava_nada() -> None:
    errar(5)
    antes = contas()
    insistir(3)
    assert contas() == antes
    for n in range(45):
        errar(1, f"login{n}")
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
