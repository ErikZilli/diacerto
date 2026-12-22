from pathlib import Path

import pytest

from nucleo.core.contexto import escopo_requisicao
from nucleo.registry import FileSessionHandler, MemorySessionHandler, TAPCache, TSession


def test_valor_vai_e_volta_e_some() -> None:
    TSession.set_value("login", "ana")
    assert TSession.get_value("login") == "ana"
    TSession.del_value("login")
    assert TSession.get_value("login") is None
    TSession.set_value("a", 1)
    TSession.free_session()
    assert TSession.get_value("a") is None


def test_contexto_isola_chaves_mesmo_com_erro() -> None:
    TSession.set_value("filtro", "fora")

    def dentro() -> None:
        assert TSession.get_value("filtro") is None
        TSession.set_value("filtro", "dentro")
        raise RuntimeError

    with pytest.raises(RuntimeError):
        TSession.with_context("aba1", dentro)
    assert TSession.get_value("filtro") == "fora"
    assert TSession.get_value("aba1.filtro") == "dentro"


@pytest.mark.parametrize("tipo", ["memoria", "arquivo"])
def test_sessao_persiste_entre_requisicoes(tipo: str, tmp_path: Path) -> None:
    handler = MemorySessionHandler() if tipo == "memoria" else FileSessionHandler(tmp_path / "s")
    with escopo_requisicao():
        TSession(handler)
        TSession.set_value("login", "ana")
        TSession.save()
        cookie = TSession.get_id()
    with escopo_requisicao():
        assert TSession.get_value("login") is None
        TSession(handler, session_id=cookie)
        assert TSession.get_value("login") == "ana"
        TSession.regenerate()
        novo = TSession.get_id()
    assert novo != cookie
    with escopo_requisicao():
        TSession(handler, session_id=cookie)
        assert TSession.get_value("login") is None, "o id antigo morre no regenerate"


@pytest.mark.parametrize("forjado", ["escolhido-pelo-atacante-123", "../../etc/passwd", "x"])
def test_id_desconhecido_nao_e_aceito(forjado: str, tmp_path: Path) -> None:
    TSession(path=tmp_path, session_id=forjado)
    assert TSession.get_id() != forjado


def test_cache_guarda_copia() -> None:
    valor = {"a": [1]}
    assert TAPCache.enabled()
    TAPCache.set_value("k", valor)
    valor["a"].append(2)
    assert TAPCache.get_value("k") == {"a": [1]}
    assert TAPCache.del_value("k") is True
    assert TAPCache.get_value("k") is None
