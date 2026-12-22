from types import SimpleNamespace

import pytest

from nucleo.core.excecoes import NucleoError
from nucleo.util import AdiantiTemplateHandler as H
from nucleo.util import StdClass


def test_replace() -> None:
    cidade = StdClass(nome="Içara", uf=StdClass(sigla="SC"))
    pessoa = StdClass(nome="Ana", cidade=cidade, vago=None, saldo=5.0)
    assert H.replace("{nome} de {cidade->nome}/{cidade->uf->sigla} {saldo}", pessoa) == "Ana de Içara/SC 5"
    assert H.replace("{ nada disso } {1x}", pessoa) == "{ nada disso } {1x}"
    assert H.replace("{saldo}", pessoa, int) == "5"
    assert H.replace("x{vago?->nome}", pessoa) == ""
    with pytest.raises(NucleoError):
        H.replace("{vago->nome}", pessoa)


def test_replace_nao_reinterpreta_valor() -> None:
    assert H.replace("{a} {b}", StdClass(a="{b}", b="segredo")) == "{b} segredo"


def test_replace_metodos() -> None:
    objeto = SimpleNamespace(nome="x", dobro=lambda: 4, _privado=lambda: "não")
    assert H.replace("{dobro()} {_privado()}", objeto, replace_methods=True) == "4 {_privado()}"
    assert H.replace("{dobro()}", objeto) == "{dobro()}"


@pytest.mark.parametrize(
    ("expressao", "esperado"),
    [("2+3*4", 14), ("(2+3)*-4", -20), ("10 / 4", 2.5), ("0", 0), ("1.5 - -1", 2.5)],
)
def test_expressao(expressao: str, esperado: float) -> None:
    assert H.evaluate_expression(expressao) == esperado


@pytest.mark.parametrize("ruim", ["__import__('os')", "2**99999", "a+1", "1/0", "", "(" * 500])
def test_expressao_recusada(ruim: str) -> None:
    with pytest.raises(NucleoError):
        H.evaluate_expression(ruim)


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("nada", "nada"),
        ("total evaluate( 2 * (3 + 1) )", "total 8"),
        ("date_format(2026-12-05, 'd/m/Y')", "05/12/2026"),
        ("date_format(2026-12-05 08:09:07, 'd/m/y H:i:s')", "05/12/26 08:09:07"),
        ("date_format(2026-12-05 08:09:07.123, 'j/n')", "5/12"),
        ("[date_format(, 'd/m/Y')]", "[]"),
        ("number_format(1234567.895, 2, ',', '.')", "1.234.567,90"),
        ("number_format(0, 2, ',', '.')", "0,00"),
        ("[number_format(, 2, ',', '.')]", "[]"),
        ("number_format(evaluate(1000 * 2), 0, ',', '.')", "2.000"),
    ],
)
def test_funcoes(texto: str, esperado: str) -> None:
    assert H.replace_functions(texto) == esperado


def test_atribuicao() -> None:
    trocas: dict = {}
    H.process_attribution("{% set total = 5 * 2 %}{% set soma += 3 %}{% set soma += 4 %}", trocas)
    assert trocas == {"main": {"total": 10.0, "soma": 7.0}}
