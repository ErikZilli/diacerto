"""O /rest do Núcleo: limite de pedidos. O resto está em test_app_rest.py, com o template."""

from __future__ import annotations

import pytest

from nucleo.core.excecoes import MuitosPedidosError
from nucleo.core.rede import rede_de
from nucleo.engine.rest import LimiteDePedidos


def test_limite_conta_o_ultimo_minuto_de_cada_um() -> None:
    hora = [1000.0]
    limite = LimiteDePedidos(lambda: hora[0])
    limite.conferir("ana", 2)
    hora[0] += 40
    limite.conferir("ana", 2)
    with pytest.raises(MuitosPedidosError, match="20 segundo") as recusa:
        limite.conferir("ana", 2)
    assert recusa.value.espera == 20
    limite.conferir("bia", 2)
    hora[0] += 20  # o primeiro saiu da conta, e o recusado não entrou
    limite.conferir("ana", 2)
    with pytest.raises(MuitosPedidosError):
        limite.conferir("ana", 2)
    for _ in range(9):
        limite.conferir("ana", 0)  # zero: sem limite


def test_limite_esquece_quem_parou_de_pedir() -> None:
    hora = [0.0]
    limite = LimiteDePedidos(lambda: hora[0])
    for n in range(500):
        limite.conferir(f"ip:{n}", 5)
    hora[0] += 61
    limite.conferir("outro", 5)
    assert list(limite._pedidos) == ["outro"]


def test_rede_de() -> None:
    assert rede_de("2001:db8:1:2:3::1") == rede_de("2001:db8:1:2:9::7") != rede_de("2001:db8:1:3::1")
    assert rede_de("::ffff:10.0.0.1") == rede_de("10.0.0.1") == "10.0.0.1"
    assert rede_de("testclient") == "testclient"
