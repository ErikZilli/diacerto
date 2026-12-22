import pytest

from nucleo.util.adianti_string_conversion import AdiantiStringConversion as S
from nucleo.util.std_class import to_text


def test_caixa() -> None:
    assert S.camel_case_from_underscore("system_user_group") == "SystemUserGroup"
    assert S.camel_case_from_underscore("system_user", True) == "System User"
    assert S.underscore_from_camel_case("SystemUserGroup") == "system_user_group"
    assert S.underscore_from_camel_case("System User", True) == "system_user"


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [("Ação à força", "Acao a forca"), ("Łódź Æsir", "Lodz AEsir"), ("日本 ß", "日本 s")],
)
def test_remove_acento(texto: str, esperado: str) -> None:
    assert S.remove_accent(texto) == esperado


@pytest.mark.parametrize(
    ("args", "esperado"),
    [
        (("São João  do -- Sul!",), "sao-joao-do-sul"),
        (("Meu App", ""), "meuapp"),
        (("A_b C", "-", False), "A-b-C"),
        ((b"S\xe3o",), "sao"),
    ],
)
def test_slug(args: tuple, esperado: str) -> None:
    assert S.slug(*args) == esperado


def test_entre_marcadores() -> None:
    assert S.get_between("a {session.id} b", "{session.", "}") == "id"
    assert S.get_between("a {x} b", "{", "}", False) == "{x}"
    assert S.get_between("nada", "{", "}") == ""
    assert S.replace_between("a {x} b", "{", "}", "y") == "a {y} b"
    assert S.replace_between("a {x} b", "{", "}", "y", False) == "a y b"
    assert S.replace_between("a {x", "{", "}", "y") == "a {x"


def test_codificacao() -> None:
    assert S.utf8_encode(b"a\xe7") == "aç"
    assert S.utf8_decode("aç€") == b"a\xe7?"
    assert S.assure_unicode("aç".encode()) == "aç"
    assert S.assure_unicode(b"a\xe7") == "aç"
    assert S.assure_unicode(5) == 5
    assert S.assure_iso("aç".encode()) == b"a\xe7"
    assert S.assure_iso(b"a\xe7") == b"a\xe7"


@pytest.mark.parametrize(
    ("valor", "esperado"), [(None, ""), (True, "1"), (False, ""), (5.0, "5"), (1.5, "1.5"), (0, "0")]
)
def test_to_text_segue_o_php(valor: object, esperado: str) -> None:
    assert to_text(valor) == esperado
