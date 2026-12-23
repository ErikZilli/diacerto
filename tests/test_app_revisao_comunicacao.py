"""Um teste para cada achado de docs/revisao/2026-12-22-seguranca-comunicacao.md."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import onde
from app.model.communication.documents.SystemDocument import SystemDocument
from app.model.communication.documents.SystemDocumentGroup import SystemDocumentGroup
from app.model.communication.documents.SystemDocumentUser import SystemDocumentUser
from app.model.communication.documents.SystemFolder import SystemFolder
from app.model.communication.documents.SystemFolderGroup import SystemFolderGroup
from app.model.communication.messages.SystemMessage import SystemMessage
from app.model.communication.pages.SystemWikiPage import SystemWikiPage
from app.model.communication.pages.SystemWikiShareGroup import SystemWikiShareGroup
from app.model.communication.posts.SystemPost import SystemPost
from app.model.communication.posts.SystemPostShareGroup import SystemPostShareGroup
from app.model.communication.SystemNotification import SystemNotification
from nucleo.database import TTransaction
from nucleo.util.html_seguro import FUNDO, MARCAS, limpar_html
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, erros, navegador, nos
from tests.test_app_telas_admin import admin, criar, linhas
from tests.test_app_telas_comunicacao import abrir_como, aviso, mensagem, texto_da
from tests.test_app_telas_documentos import LISTA, ana, documento, ler, pasta, ver

# --- 6: HTML muito aninhado ------------------------------------------------------------------------------


def test_html_muito_aninhado_perde_as_marcas_do_fundo_e_nao_o_texto() -> None:
    fundo = "<div>" * 2000 + "oi" + "</div>" * 2000 + "<b title='a>b'>fim</b><br>"
    limpo = limpar_html(fundo)
    assert limpo.count("<div>") == limpo.count("</div>") == FUNDO
    assert "oi" in limpo and limpo.endswith('">fim</b><br>')
    raso = "<ul><li><p>um<br>dois</p></li></ul>" * 200
    assert limpar_html(raso) == raso


def test_html_com_marcas_demais_vira_so_o_texto() -> None:
    limpo = limpar_html("<div>" * (MARCAS + 1) + "a &lt;b&gt; c<script>")
    assert "a &lt;b&gt; c" in limpo and "<" not in limpo


def test_mensagem_e_documento_muito_aninhados_abrem(ana: Navegador) -> None:
    fundo = "<div>" * 2000 + "oi" + "</div>" * 2000
    for aberta in (
        ana("SystemMessageFormView", "on_view", id=mensagem(message=fundo)),
        ana(LISTA, "on_view", id=documento("Fundo", content=fundo, content_type="html")),
    ):
        assert ana.status == 200 and not erros(aberta) and "oi" in texto_da(aberta)


# --- 5: imagem de outro site -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "endereco",
    [
        "https://fora.com/x.png",
        "HTTP://fora.com/x.png",
        "//fora.com/x.png",
        "/\\fora.com/x.png",
        "/\t/fora.com/x",
    ],
)
def test_imagem_de_outro_site_vira_link(endereco: str) -> None:
    limpo = limpar_html(f'<p><img src="{endereco}" alt="Foto"></p>')
    assert "<img" not in limpo and "fora.com" in limpo and ">Imagem de outro site: Foto</a>" in limpo
    assert limpar_html(limpo) == limpo
    dentro = limpar_html(f'<a href="https://a.com"><img src="{endereco}"></a>')
    assert "<img" not in dentro and dentro.count("<a") == 1 and "Imagem de outro site: fora.com" in dentro


def test_imagem_embutida_ou_do_sistema_continua() -> None:
    for endereco in ("data:image/png;base64,iVBORw0=", "/fotos/x.png", "fotos/x.png"):
        assert f'src="{endereco}"' in limpar_html(f'<img src="{endereco}">')


def test_imagem_de_fora_nao_chega_como_imagem_a_quem_le(ana: Navegador) -> None:
    html = '<p>Oi</p><img src="https://fora.com/x.png?quem=ana">'
    id = mensagem(message=html)
    for aberta in (
        ana("SystemMessageFormView", "on_view", id=id),
        ana("SystemMessageForm", "on_reply", id=id),
        ana("SystemMessageForm", "on_forward", id=id),
        ana(LISTA, "on_view", id=documento("Fora", content=html, content_type="html")),
    ):
        texto = texto_da(aberta)
        assert not erros(aberta) and "Imagem de outro site: fora.com" in texto
        assert "<img" not in texto and '"tag": "img"' not in texto


# --- 1: código que se repete e o que fica de quem sai ------------------------------------------------------


def _excluir(classe: Any, id: int) -> None:
    with TTransaction.open("permission"):
        classe(id).delete()


def _entrar_como_admin(tela: Navegador) -> None:
    tela("LoginForm", "on_logout", static="1")
    tela.entrar()
    tela.casca()


def _ligar(classe: Any, **dados: Any) -> None:
    with TTransaction.open("communication"):
        classe.create(dados)


def test_quem_chega_nao_herda_o_que_era_de_quem_saiu(ana: Navegador) -> None:
    documento("Holerite", dono=3)
    da_bia, do_admin = pasta("Notas", dono=3), documento("Plano", dono=1)
    dentro = documento("Dentro", dono=3, mae=da_bia)
    lixo = documento("Lixo", dono=3, in_trash="Y")
    _ligar(SystemDocumentUser, document_id=do_admin, system_user_id=3)
    _ligar(SystemDocumentUser, document_id=dentro, system_user_id=2)
    recebida, mandada = mensagem(system_user_to_id=3, system_user_id=2), mensagem()
    aviso(3)
    _entrar_como_admin(ana)
    assert not erros(ana("SystemUserList", "delete", id=3, key=3, static="1"))
    assert criar("caio") > 3
    abrir_como(ana, "caio")
    for visao in ("my", "shared", "trash"):
        assert ver(ana, visao) == []
    assert linhas(ana("SystemMessageList", "filter_inbox")) == []
    assert erros(ana("SystemMessageFormView", "on_view", id=recebida))
    with TTransaction.open("communication"):
        assert SystemNotification.count() == 0 and SystemDocumentUser.count() == 1
        assert (SystemMessage(recebida).system_user_id, SystemMessage(recebida).system_user_to_id) == (
            2,
            None,
        )
        assert (SystemMessage(mandada).system_user_id, SystemMessage(mandada).system_user_to_id) == (None, 2)
    # os documentos passaram para quem excluiu, em uma pasta com o nome dela
    _entrar_como_admin(ana)
    assert ver(ana) == ["Arquivos de Bia", "Plano"] and ver(ana, "trash") == ["Lixo"]
    [nova] = [p for p in _todas(SystemFolder) if p.name == "Arquivos de Bia"]
    assert ver(ana, path=nova.id) == ["Voltar", "Notas", "Holerite"]
    assert ler(SystemDocument, lixo).system_user_id == 1
    # a Ana continua com o que era dela: as mensagens e o que a Bia compartilhou
    abrir_como(ana, "ana")
    assert ver(ana, "shared") == ["Dentro"]
    for id in (recebida, mandada):
        assert not erros(ana("SystemMessageFormView", "on_view", id=id))
    assert len(linhas(ana("SystemMessageList", "filter_sent"))) == 1


def _todas(modelo: Any) -> list[Any]:
    with TTransaction.open("communication"):
        return list(modelo.order_by("id").load())


def test_a_mensagem_e_o_anexo_saem_quando_os_dois_saem(ana: Navegador) -> None:
    [campo] = nos(ana("SystemMessageForm", "on_clear")["page"], "TMultiFile")
    envio = ana.cliente.post(
        f"/engine/upload?class={campo['props']['service']['class']}",
        files={"file": ("nota.txt", b"x")},
        data={"name": "attachments", "params": json.dumps(campo["props"]["service"]["params"])},
        headers={"X-Requested-With": "nucleo", "X-CSRF-Token": ana.csrf},
    ).json()["data"]
    dados = {"system_user_to_id": ["1", "3"], "subject": "A", "message": "B", "attachments": [envio]}
    assert not erros(ana("SystemMessageForm", "on_send", static="1", **dados))
    arquivo = Path(_todas(SystemMessage)[0].attachments)
    _excluir(SystemUser, 2)
    assert len(_todas(SystemMessage)) == 2 and arquivo.is_file()
    _excluir(SystemUser, 3)
    [resta] = _todas(SystemMessage)
    assert resta.system_user_to_id == 1 and arquivo.is_file()


def test_grupo_novo_nao_ve_o_que_era_do_excluido(ana: Navegador) -> None:
    with TTransaction.open("permission"):
        diretoria = SystemGroup.create({"name": "Diretoria"}).id
    contratos, plano = pasta("Contratos", dono=1), documento("Plano", dono=1)
    _ligar(SystemFolderGroup, system_folder_id=contratos, system_group_id=diretoria)
    _ligar(SystemDocumentGroup, document_id=plano, system_group_id=diretoria)
    _excluir(SystemGroup, diretoria)
    assert _todas(SystemFolderGroup) == _todas(SystemDocumentGroup) == []
    with TTransaction.open("permission"):
        novo = SystemGroup.create({"name": "Estagiários"})
        assert novo.id > diretoria
        novo.add_system_user(SystemUser(2))
    abrir_como(ana, "ana")
    assert ver(ana, "shared") == []


def test_noticia_e_wiki_de_quem_saiu_continuam_abrindo(ana: Navegador) -> None:
    with TTransaction.open("communication"):
        for modelo, parte, coluna in (
            (SystemPost, SystemPostShareGroup, "system_post_id"),
            (SystemWikiPage, SystemWikiShareGroup, "system_wiki_page_id"),
        ):
            item = modelo.create({"title": "Aviso", "content": "<p>Oi</p>", "active": "Y", "searchable": "Y"})
            onde(modelo, id=item.id).update({"system_user_id": 3, "updated_by": 3})
            parte.create({coluna: item.id, "system_group_id": 1})
    _excluir(SystemUser, 3)
    _entrar_como_admin(ana)
    for tela, metodo in (
        ("SystemPostList", "on_reload"),
        ("SystemWikiList", "on_reload"),
        ("SystemPostFeedView", ""),
        ("SystemWikiSearchList", "on_reload"),
    ):
        aberta = ana(tela, metodo)
        assert not erros(aberta) and "Aviso" in texto_da(aberta), tela
    assert not erros(ana("SystemWikiView", "on_load", key=1))
