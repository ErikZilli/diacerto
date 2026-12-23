from __future__ import annotations

import io
import time
from pathlib import Path

import pytest

from nucleo.core import AdiantiApplicationConfig
from nucleo.core.arquivos import (
    arquivo_para_baixar,
    assinar_envio,
    consumir_envio,
    guardar_envio,
    nome_seguro,
    url_de_download,
)
from nucleo.core.assinatura import abrir, assinar
from nucleo.core.contexto import escopo_requisicao
from nucleo.core.excecoes import NucleoError, PermissaoNegadaError
from nucleo.registry import TSession


@pytest.fixture(autouse=True)
def pasta(tmp_path: Path) -> Path:
    AdiantiApplicationConfig.load(
        {
            "general": {"seed": "s" * 32},
            "permission": {"public_classes": ["FotoForm"]},
            "files": {
                "upload_dir": str(tmp_path / "up"),
                "output_dir": str(tmp_path / "out"),
                "download_dirs": [str(tmp_path / "manuais")],
                "max_upload_mb": 1,
            },
        }
    )
    return tmp_path


def test_assinatura_vai_e_volta() -> None:
    assert abrir(assinar({"a": [1, "é"]}, "X", "m", "c"), "X", "m", "c") == {"a": [1, "é"]}


def test_assinatura_trocada_ou_fora_do_lugar() -> None:
    assinado = assinar({"a": 1}, "X", "m", "c")
    corpo, mac = assinado.split(".")
    outro_corpo = assinar({"a": 2}, "X", "m", "c").split(".")[0]
    for ruim in (f"{outro_corpo}.{mac}", corpo, f"{corpo}.", "", None, "a.b.c", "é.é", f".{mac}"):
        with pytest.raises(PermissaoNegadaError):
            abrir(ruim, "X", "m", "c")
    for escopo in (("Y", "m", "c"), ("X", "n", "c"), ("X", "m", "d")):
        with pytest.raises(PermissaoNegadaError):
            abrir(assinado, *escopo)


def test_assinatura_vence_e_e_so_do_usuario(monkeypatch: pytest.MonkeyPatch) -> None:
    TSession.set_value("login", "ana")
    assinado = assinar({"a": 1}, "X", validade=60)
    assert abrir(assinado, "X") == {"a": 1}
    TSession.set_value("login", "bia")
    with pytest.raises(PermissaoNegadaError):
        abrir(assinado, "X")
    TSession.set_value("login", "ana")
    depois = time.time() + 61
    monkeypatch.setattr(time, "time", lambda: depois)
    with pytest.raises(PermissaoNegadaError):
        abrir(assinado, "X")


@pytest.mark.parametrize("geral", [{}, {"seed": "curta"}, {"seed": "curta", "debug": "1"}])
def test_sem_chave_boa_nao_assina(geral: dict[str, str]) -> None:
    AdiantiApplicationConfig.load({"general": geral})
    with pytest.raises(NucleoError, match="seed"):
        assinar({}, "X")


@pytest.mark.parametrize(
    ("nome", "limpo"),
    [
        ("../../etc/passwd", "passwd"),
        ("C:\\x\\foto.png", "foto.png"),
        ("con.txt", "_con.txt"),
        ("a\r\nb\x00.txt", "a__b_.txt"),
        ("...", "_"),
        (".htaccess", "htaccess"),
        ("ação é.pdf", "ação é.pdf"),
    ],
)
def test_nome_seguro(nome: str, limpo: str) -> None:
    assert nome_seguro(nome) == limpo


def _enviar(nome: str = "foto.png", dados: bytes = b"abc", campo: str = "foto", **regra: object) -> str:
    assinado = assinar_envio("foto", **regra)  # type: ignore[arg-type]
    return guardar_envio(io.BytesIO(dados), nome, campo, assinado)["upload_id"]


def test_envio_vale_uma_vez() -> None:
    with escopo_requisicao({"class": "FotoForm"}):
        codigo = _enviar()
        caminho, nome = consumir_envio(codigo, "foto")
        assert (caminho.read_bytes(), nome) == (b"abc", "foto.png")
        with pytest.raises(NucleoError):
            consumir_envio(codigo, "foto")


def test_envio_de_outra_sessao_campo_ou_pagina() -> None:
    with escopo_requisicao({"class": "FotoForm"}) as requisicao:
        with pytest.raises(NucleoError):
            consumir_envio(_enviar(), "outro")
        codigo = _enviar()
        requisicao.params["class"] = "OutroForm"
        with pytest.raises(NucleoError):
            consumir_envio(codigo, "foto")
    with escopo_requisicao({"class": "FotoForm"}):
        codigo = _enviar()
    with escopo_requisicao({"class": "FotoForm"}):  # outra sessão
        with pytest.raises(NucleoError):
            consumir_envio(codigo, "foto")
        for ruim in ("../../x", "", None, "a" * 32):
            with pytest.raises(NucleoError):
                consumir_envio(ruim, "foto")


@pytest.mark.parametrize("nome", ["x.php", "x.php.jpg", "X.PHTML", "x.exe"])
def test_envio_perigoso(nome: str, pasta: Path) -> None:
    with pytest.raises(NucleoError):
        _enviar(nome)


def test_envio_limites(pasta: Path) -> None:
    with pytest.raises(NucleoError):
        _enviar("a.pdf", extensoes=["png"])
    with pytest.raises(NucleoError):
        _enviar(dados=b"x" * 2048, limite_mb=0.001)
    with pytest.raises(NucleoError):
        _enviar(dados=b"x" * (1024 * 1024 + 1))
    with pytest.raises(PermissaoNegadaError):
        _enviar(campo="outro")
    assert list((pasta / "up").glob("*")) == [], "envio recusado não deixa resto"


def test_download_assinado(pasta: Path) -> None:
    arquivo = pasta / "manuais/a.csv"
    arquivo.parent.mkdir()
    arquivo.write_text("x")
    assinado = url_de_download(arquivo, "../lista.csv").partition("signed=")[2]
    assert arquivo_para_baixar(assinado) == (arquivo, "lista.csv")
    with pytest.raises(PermissaoNegadaError):
        arquivo_para_baixar(str(arquivo))
    arquivo.unlink()
    with pytest.raises(NucleoError):
        arquivo_para_baixar(assinado)
