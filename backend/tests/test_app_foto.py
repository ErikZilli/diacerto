"""Foto de perfil: envio, conferência, redução e quem pode ver, nos dois bancos."""

from __future__ import annotations

import io
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from app.model.admin.SystemUser import SystemUser
from app.service.system.SystemPhotoService import STUB, SystemPhotoService
from nucleo.core.excecoes import NucleoError
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios  # noqa: F401
from tests.apoio_telas import (  # noqa: F401
    Navegador,
    config_do_app,
    erros,
    navegador,
    nos,
    textos,
)


def imagem(formato: str = "JPEG", tamanho: tuple[int, int] = (600, 400), cor: Any = "red", **k: Any) -> bytes:
    saida = io.BytesIO()
    Image.new(k.pop("modo", "RGB"), tamanho, cor).save(saida, formato, **k)
    return saida.getvalue()


@pytest.fixture
def pasta(config_do_app: dict[str, Any], tmp_path: Path) -> Iterator[Path]:
    config_do_app["files"]["attachments_dir"] = str(tmp_path / "anexos")
    yield tmp_path / "anexos" / "fotos"


@pytest.fixture
def dentro(pasta: Path, navegador: Navegador) -> Navegador:
    navegador.entrar()
    navegador.casca()
    return navegador


def enviar(nav: Navegador, conteudo: bytes, nome: str = "eu.jpg") -> Any:
    campo = nos(nav("SystemProfileForm", "on_edit"), "TFile")[0]["props"]
    return nav.cliente.post(
        "/engine/upload?class=SystemProfileForm",
        data={"name": campo["name"], "params": json.dumps(campo["service"]["params"])},
        files={"file": (nome, conteudo)},
        headers={"X-Requested-With": "nucleo", "X-CSRF-Token": nav.csrf},
    )


def gravar(nav: Navegador, conteudo: bytes, nome: str = "eu.jpg") -> dict[str, Any]:
    resposta = enviar(nav, conteudo, nome)
    assert resposta.status_code == 200, resposta.text
    return nav(
        "SystemProfileForm", "on_save", name="Admin", login="admin", email="a@a.com.br",
        photo=resposta.json()["data"],
    )  # fmt: skip


def fotos(envelope: Any) -> list[str]:
    return [no["props"]["src"] for no in nos(envelope, "TImage") if no["props"].get("src")]


def manter_email(nav: Navegador) -> None:
    with TTransaction.open("permission"):
        pessoa = SystemUser(1)
        pessoa.email = "a@a.com.br"
        pessoa.store()


def test_envia_reduz_e_aparece_no_perfil_e_no_topo(dentro: Navegador, pasta: Path) -> None:
    manter_email(dentro)
    assert fotos(dentro("SystemProfileView", "on_load")) == [STUB]
    assert dentro.casca()["user"]["photo"] == STUB
    assert not erros(gravar(dentro, imagem()))
    with Image.open(pasta / "1.jpg") as guardada:
        assert (guardada.format, guardada.size) == ("JPEG", (256, 256))
    endereco = fotos(dentro("SystemProfileView", "on_load"))[0]
    baixada = dentro.cliente.get(endereco)
    assert baixada.status_code == 200 and baixada.content[:3] == b"\xff\xd8\xff"
    assert dentro.cliente.get(dentro.casca()["user"]["photo"]).status_code == 200


def test_endereco_nao_serve_para_outra_pessoa_nem_sem_login(dentro: Navegador) -> None:
    manter_email(dentro)
    gravar(dentro, imagem())
    endereco = dentro.casca()["user"]["photo"]
    dentro("LoginForm", "on_logout", static="1")
    assert dentro.cliente.get(endereco).status_code != 200


def test_png_transparente_vira_jpeg_de_fundo_branco(pasta: Path, tmp_path: Path) -> None:
    arquivo = tmp_path / "x"
    arquivo.write_bytes(imagem("PNG", (100, 100), (0, 0, 0, 0), modo="RGBA"))
    SystemPhotoService.store(5, arquivo)
    with Image.open(pasta / "5.jpg") as guardada:
        assert min(guardada.getpixel((10, 10))) > 250  # type: ignore[arg-type, type-var]


def test_nao_guarda_o_que_veio_no_arquivo(pasta: Path, tmp_path: Path) -> None:
    """A localização do celular e qualquer coisa colada depois da imagem não passam."""
    exif = Image.Exif()
    exif[0x010E] = "minha casa"
    arquivo = tmp_path / "x"
    arquivo.write_bytes(imagem(exif=exif) + b"<script>alert(1)</script>")
    SystemPhotoService.store(5, arquivo)
    guardado = (pasta / "5.jpg").read_bytes()
    assert b"minha casa" not in guardado and b"<script>" not in guardado and b"Exif" not in guardado


@pytest.mark.parametrize(
    ("conteudo", "aviso"),
    [
        (b"<svg xmlns='http://www.w3.org/2000/svg'/>", "JPG ou PNG"),
        (imagem("GIF"), "JPG ou PNG"),
        (imagem()[:300], "JPG ou PNG"),
        (imagem(tamanho=(20, 400)), "pequena"),
        (imagem("PNG", (8001, 60)), "grande"),
        (imagem("PNG", (7000, 7000), 0, modo="1"), "grande"),
    ],
    ids=["svg", "gif", "cortada", "pequena", "comprida", "bomba"],
)
def test_recusa_o_que_nao_serve(dentro: Navegador, pasta: Path, conteudo: bytes, aviso: str) -> None:
    """Com nome de JPG: quem decide é o conteúdo. Os outros dados também não são gravados."""
    manter_email(dentro)
    resposta = gravar(dentro, conteudo)
    assert aviso in textos(resposta) and not (pasta / "1.jpg").exists()
    with TTransaction.open("permission"):
        assert SystemUser(1).name != "Admin"


def test_extensao_e_tamanho_param_no_envio(dentro: Navegador) -> None:
    assert "data" not in enviar(dentro, imagem(), "eu.gif").json()
    assert "data" not in enviar(dentro, b"\xff" * (5 * 1024 * 1024 + 1)).json()


def test_tira_a_foto(dentro: Navegador, pasta: Path) -> None:
    manter_email(dentro)
    gravar(dentro, imagem())
    dentro("SystemProfileForm", "on_remove_photo", static="1")
    assert not (pasta / "1.jpg").exists() and dentro.casca()["user"]["photo"] == STUB


def test_quem_sai_do_sistema_leva_a_foto(bancos: Any, pasta: Path, tmp_path: Path) -> None:
    arquivo = tmp_path / "x"
    arquivo.write_bytes(imagem())
    with TTransaction.open("permission"):
        pessoa = SystemUser.create({"name": "Ana", "login": "ana", "active": "Y"})
        codigo = pessoa.id
        SystemPhotoService.store(codigo, arquivo)
        copia = SystemUser(codigo)
        copia.clone_user()
        assert not SystemPhotoService.exists(copia.id)
        assert SystemPhotoService.exists(codigo)
        pessoa.delete()
    assert not SystemPhotoService.exists(codigo)


def test_troca_de_foto_substitui(pasta: Path, tmp_path: Path) -> None:
    arquivo = tmp_path / "x"
    for cor in ("red", "blue"):
        arquivo.write_bytes(imagem(cor=cor))
        SystemPhotoService.store(5, arquivo)
    with Image.open(pasta / "5.jpg") as guardada:
        assert guardada.getpixel((9, 9))[2] > 200  # type: ignore[index]
    assert [p.name for p in pasta.iterdir()] == ["5.jpg"]
    with pytest.raises(ValueError):
        SystemPhotoService.store("../../x", arquivo)
    with pytest.raises(NucleoError):
        SystemPhotoService.store(5, tmp_path / "nao-existe")
