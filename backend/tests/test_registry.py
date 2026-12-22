import time
from datetime import date, datetime
from datetime import time as dtime
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest

from nucleo.core.contexto import escopo_requisicao
from nucleo.database import TCriteria, TFilter
from nucleo.registry import FileSessionHandler, MemorySessionHandler, TAPCache, TSession
from nucleo.registry.codec import codificar, decodificar
from nucleo.util.std_class import StdClass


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


# --- F2: formato guardado, validade e troca do cache --------------------------------------------------


class RedisDeMentira:
    """Os mesmos quatro métodos que uma classe em cima do Redis teria."""

    def __init__(self) -> None:
        self.dados: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self.dados.get(key)

    def set(self, key: str, value: str) -> None:
        assert isinstance(value, str)
        self.dados[key] = value

    def delete(self, key: str) -> bool:
        return self.dados.pop(key, None) is not None

    def clear(self, prefix: str) -> None:
        self.dados = {k: v for k, v in self.dados.items() if not k.startswith(prefix)}


def test_troca_o_lugar_do_cache() -> None:
    antigo, redis = TAPCache.get_backend(), RedisDeMentira()
    TAPCache.set_backend(redis)
    try:
        TAPCache.set_value("k", {"total": Decimal("1.10")})
        assert list(redis.dados) == ["teste_k"]
        assert TAPCache.get_value("k") == {"total": Decimal("1.10")}
        redis.dados["outra_k"] = '"fica"'
        TAPCache.clear()
        assert list(redis.dados) == ["outra_k"], "não apaga o cache de outra aplicação"
        assert TAPCache.get_value("k") is None and TAPCache.del_value("k") is False
    finally:
        TAPCache.set_backend(antigo)


@pytest.mark.parametrize(
    "valor",
    [
        None,
        {"a": [1, 2.5, True, "é"]},
        {1: "um", "2": "dois"},
        (1, "b"),
        Decimal("10.50"),
        date(2026, 12, 22),
        datetime(2026, 12, 22, 10, 30, 1),
        dtime(8, 15),
        UUID(int=7),
    ],
)
def test_codec_mantem_o_tipo(valor: object) -> None:
    volta = decodificar(codificar(valor))
    assert volta == valor and type(volta) is type(valor)


def test_codec_guarda_filtro_e_objeto() -> None:
    criterio = TCriteria()
    criterio.add(TFilter("nome", "like", "%(select 1)%", literal=True))
    volta = decodificar(codificar({"c": criterio, "o": StdClass(a=1)}))
    assert volta["c"].dump() == criterio.dump() and volta["o"].a == 1


def test_codec_recusa_o_que_nao_conhece() -> None:
    with pytest.raises(TypeError):
        codificar(object())


@pytest.mark.parametrize("tipo", ["memoria", "arquivo"])
def test_sessao_vence_por_falta_de_uso(tipo: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    handler = MemorySessionHandler(60) if tipo == "memoria" else FileSessionHandler(tmp_path, 60)
    handler.write("a" * 32, {"x": 1})
    assert handler.read("a" * 32) == {"x": 1}
    depois = time.time() + 61
    monkeypatch.setattr(time, "time", lambda: depois)
    assert handler.read("a" * 32) is None
    handler.gc()
    assert not list(tmp_path.iterdir())
    monkeypatch.undo()
    assert handler.read("a" * 32) is None


def test_sessao_vazia_nao_ocupa_lugar(tmp_path: Path) -> None:
    TSession(path=tmp_path)
    assert TSession.save() is False and not list(tmp_path.iterdir())
    TSession.set_value("a", 1)
    assert TSession.save() is True
    TSession.clear()
    assert TSession.save() is False and not list(tmp_path.iterdir())
