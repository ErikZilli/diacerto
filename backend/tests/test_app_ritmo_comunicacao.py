"""Limite de mensagens por hora de cada pessoa (`max_messages_per_hour`). Quem administra não tem."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import pytest

from app.model.communication.messages.SystemMessage import SystemMessage
from nucleo.core.relogio import agora
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, erros, navegador
from tests.test_app_resposta_comunicacao import responder
from tests.test_app_telas_admin import admin
from tests.test_app_telas_comunicacao import mensagem
from tests.test_app_telas_documentos import ana
from tests.test_app_unidades_comunicacao import entrar, mandadas, mandar


@pytest.fixture
def duas_por_hora(ana: Navegador, config_do_app: dict[str, Any]) -> Navegador:
    config_do_app["communication"]["max_messages_per_hour"] = 2
    return ana


def ha(minutos: int) -> str:
    momento: datetime = agora() - timedelta(minutes=minutos)
    return momento.strftime("%Y-%m-%d %H:%M:%S")


def test_padrao_de_fabrica(config_do_app: dict[str, Any]) -> None:
    assert config_do_app["communication"]["max_messages_per_hour"] == 30


def test_passou_do_limite_nao_manda(duas_por_hora: Navegador) -> None:
    # uma mensagem para várias pessoas conta uma vez
    assert not erros(mandar(duas_por_hora, "1", "3")) and not erros(mandar(duas_por_hora, "3"))
    recusa = mandar(duas_por_hora, "3")
    assert "2 mensagens por hora" in str(erros(recusa))
    assert mandadas() == 3
    assert not erros(mandar(entrar(duas_por_hora, "bia"), "2"))  # cada pessoa tem o seu


def test_so_conta_a_ultima_hora_e_a_resposta_tambem_conta(duas_por_hora: Navegador) -> None:
    for minutos in (61, 90, 59):  # sem `sending_id`, como as antigas
        mensagem(system_user_id=2, system_user_to_id=3, dt_message=ha(minutos))
    recebida = mensagem()
    assert not erros(responder(duas_por_hora, recebida, "3"))
    assert erros(responder(duas_por_hora, recebida, "3")) and erros(mandar(duas_por_hora, "3"))


def test_recusada_nao_gasta_o_limite(duas_por_hora: Navegador) -> None:
    for _ in range(3):
        assert erros(mandar(duas_por_hora, "999"))
    assert not erros(mandar(duas_por_hora, "3"))


def test_quem_administra_nao_tem_limite(duas_por_hora: Navegador) -> None:
    entrar(duas_por_hora, "admin")
    for _ in range(4):
        assert not erros(mandar(duas_por_hora, "2"))


def test_sem_multiunidade_o_limite_continua(duas_por_hora: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["general"]["multiunit"] = "0"
    assert [bool(erros(mandar(duas_por_hora, "3"))) for _ in range(3)] == [False, False, True]


def test_zero_tira_o_limite(duas_por_hora: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["communication"]["max_messages_per_hour"] = 0
    assert not any(erros(mandar(duas_por_hora, "3")) for _ in range(4))
    with TTransaction.open("communication"):
        assert SystemMessage.count() == 4
