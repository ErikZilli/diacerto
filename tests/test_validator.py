from typing import Any

import pytest

from nucleo.core.excecoes import ValidacaoError
from nucleo.validator import (
    TCNPJValidator,
    TCPFValidator,
    TEmailValidator,
    TFieldValidator,
    TMaxLengthValidator,
    TMaxValueValidator,
    TMinLengthValidator,
    TMinValueValidator,
    TNumericValidator,
    TRequiredListValidator,
    TRequiredValidator,
    TStrippedTextMaxLengthValidator,
    TStrippedTextMinLengthValidator,
)

ACEITA: list[tuple[type[TFieldValidator], Any, Any]] = [
    (TCPFValidator, "529.982.247-25", None),
    (TCPFValidator, "52998224725", None),
    (TCNPJValidator, "11.222.333/0001-81", None),
    (TCNPJValidator, "12.ABC.345/01DE-35", None),
    (TCNPJValidator, "12.abc.345/01de-35", None),
    (TEmailValidator, "ana@exemplo.com.br", None),
    (TEmailValidator, " ana.b+x@exemplo.com ", None),
    (TEmailValidator, "", None),
    (TEmailValidator, None, None),
    (TEmailValidator, ["a@b.co", ""], None),
    (TMaxLengthValidator, "açã", [3]),
    (TMaxLengthValidator, None, [3]),
    (TMinLengthValidator, "abc", [3]),
    (TMaxValueValidator, "10", [10]),
    (TMaxValueValidator, "9", [10]),
    (TMinValueValidator, "10", ["9"]),
    (TNumericValidator, "-1.5", None),
    (TNumericValidator, 0, None),
    (TRequiredValidator, "0", None),
    (TRequiredValidator, 0, None),
    (TRequiredValidator, False, None),
    (TRequiredValidator, ["", "a"], None),
    (TRequiredListValidator, ["a", "b"], None),
    (TStrippedTextMaxLengthValidator, "<b>abc</b>", [3]),
    (TStrippedTextMinLengthValidator, "<p>abc</p>", [3]),
]
RECUSA: list[tuple[type[TFieldValidator], Any, Any]] = [
    (TCPFValidator, "529.982.247-24", None),
    (TCPFValidator, "111.111.111-11", None),
    (TCPFValidator, "123", None),
    (TCPFValidator, "", None),
    (TCPFValidator, None, None),
    (TCNPJValidator, "11.222.333/0001-82", None),
    (TCNPJValidator, "00.000.000/0000-00", None),
    (TCNPJValidator, "12.ABC.345/01DE-3A", None),
    (TCNPJValidator, None, None),
    (TEmailValidator, "ana", None),
    (TEmailValidator, "ana@exemplo", None),
    (TEmailValidator, "a..b@exemplo.com", None),
    (TEmailValidator, "a@exemplo.com\nBcc: x@y.com", None),
    (TEmailValidator, ["a@b.co", "x"], None),
    (TMaxLengthValidator, "abcd", [3]),
    (TMinLengthValidator, " ab ", [3]),
    (TMaxValueValidator, "10.5", [10]),
    (TMaxValueValidator, "abc", [10]),
    (TMinValueValidator, "9", ["10"]),
    (TMinValueValidator, "", [1]),
    (TNumericValidator, "1a", None),
    (TNumericValidator, "", None),
    (TNumericValidator, "nan", None),
    (TNumericValidator, True, None),
    (TRequiredValidator, None, None),
    (TRequiredValidator, "  ", None),
    (TRequiredValidator, [], None),
    (TRequiredValidator, [""], None),
    (TRequiredListValidator, ["a", ""], None),
    (TStrippedTextMaxLengthValidator, "<b>a</b>&nbsp;bc", [3]),
    (TStrippedTextMinLengthValidator, "<p>ab</p>", [3]),
]


@pytest.mark.parametrize(("classe", "valor", "parametros"), ACEITA)
def test_aceita(classe: type[TFieldValidator], valor: Any, parametros: Any) -> None:
    classe().validate("Campo", valor, parametros)


@pytest.mark.parametrize(("classe", "valor", "parametros"), RECUSA)
def test_recusa_citando_o_campo(classe: type[TFieldValidator], valor: Any, parametros: Any) -> None:
    with pytest.raises(ValidacaoError, match="Campo"):
        classe().validate("Campo", valor, parametros)
