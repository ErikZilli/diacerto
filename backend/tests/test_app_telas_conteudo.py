"""Wiki, notícias e agenda, pela rede: cadastro, quem vê o quê, curtidas, comentários e tarefas."""

from __future__ import annotations

import json
from typing import Any

import pytest

from app.model.communication.pages.SystemWikiPage import SystemWikiPage
from app.model.communication.pages.SystemWikiShareGroup import SystemWikiShareGroup
from app.model.communication.posts.SystemPost import SystemPost
from app.model.communication.posts.SystemPostComment import SystemPostComment
from app.model.communication.posts.SystemPostLike import SystemPostLike
from app.model.communication.posts.SystemPostShareGroup import SystemPostShareGroup
from app.model.communication.schedule.SystemSchedule import SystemSchedule
from app.model.log.SystemScheduleLog import SystemScheduleLog
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, comandos, config_do_app, destino, erros, navegador, nos, textos
from tests.test_app_telas_admin import admin, criar, linhas
from tests.test_app_telas_comunicacao import abrir_como, texto_da

PARTES = {SystemWikiPage: SystemWikiShareGroup, SystemPost: SystemPostShareGroup}


def publicar(modelo: Any, titulo: str, grupos: tuple[int, ...] = (2,), **dados: Any) -> int:
    with TTransaction.open("communication"):
        padrao = {"title": titulo, "content": f"<p>Texto de {titulo}</p>", "active": "Y"}
        if modelo is SystemWikiPage:
            padrao["searchable"] = "Y"
        id = int(modelo.create({**padrao, **dados}).id)
        coluna = "system_wiki_page_id" if modelo is SystemWikiPage else "system_post_id"
        for grupo in grupos:
            PARTES[modelo].create({coluna: id, "system_group_id": grupo})
        return id


@pytest.fixture
def ana(admin: Navegador) -> Navegador:
    criar("ana")
    return abrir_como(admin, "ana")


def campo(envelope: dict[str, Any], tipo: str, nome: str) -> Any:
    [no] = [n for n in nos(envelope["page"], tipo) if n["props"]["name"] == nome]
    return no["props"].get("value")


# --- cadastro de páginas e de notícias -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("cadastro", "lista", "modelo"),
    [("SystemWikiForm", "SystemWikiList", SystemWikiPage), ("SystemPostForm", "SystemPostList", SystemPost)],
)
def test_cadastro_de_conteudo(admin: Navegador, cadastro: str, lista: str, modelo: Any) -> None:
    dados = {"title": "Férias", "content": "<p>Peça até dia 10</p><script>x()</script>", "active": "Y"}
    dados |= {"searchable": "Y"} if modelo is SystemWikiPage else {}
    resposta = admin(cadastro, "on_save", **dados, group_list=["2"], tags=["rh", " rh ", ""])
    assert not erros(resposta) and destino(resposta)["class"] == lista
    with TTransaction.open("communication"):
        [feito] = modelo.all()
        assert feito.content == "<p>Peça até dia 10</p>" and feito.system_user_id == 1
        assert list(feito.get_tags()) == ["rh"]
        assert PARTES[modelo].count() == 1
    ficha = admin(cadastro, "on_edit", key=feito.id)
    assert campo(ficha, "TMultiEntry", "tags") == ["rh"]
    assert [str(id) for id in campo(ficha, "TCheckList", "group_list")] == ["2"]
    linha = json.dumps(linhas(admin(lista)), ensure_ascii=False)
    assert "Peça até dia 10" in linha and "Administrador" in linha and "<p>" not in linha
    assert not erros(admin(cadastro, "on_save", **dados, id=feito.id, group_list=[], tags=[]))
    with TTransaction.open("communication"):
        assert modelo.count() == 1 and PARTES[modelo].count() == 0
    for falta in ("title", "content"):
        assert erros(admin(cadastro, "on_save", **{**dados, falta: ""}))


def test_editar_a_noticia_nao_apaga_curtida_nem_comentario(admin: Navegador) -> None:
    id = publicar(SystemPost, "Festa", (1, 2))
    admin("SystemPostFeedView", "on_like", key=id, static="1")
    admin("SystemPostCommentForm", "on_save", static="1", system_post_id=id, comment="Oba")
    dados = {"id": id, "title": "Festa", "content": "<p>Nova</p>", "active": "Y", "group_list": ["2"]}
    assert not erros(admin("SystemPostForm", "on_save", **dados))
    with TTransaction.open("communication"):
        assert (SystemPostLike.count(), SystemPostComment.count()) == (1, 1)
    admin("SystemPostList", "delete", key=id, id=id)
    with TTransaction.open("communication"):
        assert (SystemPost.count(), SystemPostLike.count(), SystemPostComment.count()) == (0, 0, 0)


# --- wiki ----------------------------------------------------------------------------------------------


def test_escolher_a_pagina_para_o_link(admin: Navegador) -> None:
    id = publicar(SystemWikiPage, "Manual")
    publicar(SystemWikiPage, "Parada", active="N")
    janela = json.dumps(admin("SystemWikiPagePicker", "on_show"), ensure_ascii=False)
    assert "Manual" in janela and "Parada" not in janela
    resposta = admin("SystemWikiPagePicker", "on_apply", static="1", page=id, label="<b>o</b> manual")
    [comando] = comandos(resposta, "insert_content")
    assert (comando["form"], comando["field"]) == ("form_SystemWikiPage", "content")
    assert f"key={id}" in comando["content"] and "&lt;b&gt;o" in comando["content"]


def test_quem_ve_cada_pagina(ana: Navegador) -> None:
    vista = publicar(SystemWikiPage, "Vista")
    fora_da_busca = publicar(SystemWikiPage, "Discreta", searchable="N")
    escondidas = [
        publicar(SystemWikiPage, "De outro grupo", (1,)),
        publicar(SystemWikiPage, "Sem grupo", ()),
        publicar(SystemWikiPage, "Parada", active="N"),
    ]
    busca = json.dumps(linhas(ana("SystemWikiSearchList")), ensure_ascii=False)
    assert "Vista" in busca
    assert not any(titulo in busca for titulo in ("Discreta", "De outro grupo", "Sem grupo", "Parada"))
    for id in (vista, fora_da_busca):
        assert "Texto de" in texto_da(ana("SystemWikiView", "on_load", from_url=True, key=id))
    for id in (*escondidas, 999, "x"):
        ana("SystemWikiView", "on_load", key=id)
        assert ana.status == 404, id
    for metodo in ("on_delete", "delete", "delete_collection"):
        ana("SystemWikiSearchList", metodo, key=vista, id=vista)
        assert ana.status == 403


def test_busca_no_titulo_ou_no_texto(ana: Navegador) -> None:
    publicar(SystemWikiPage, "Reembolso")
    publicar(SystemWikiPage, "Viagens", content="<p>Peça o REEMBOLSO em dez dias</p>")
    publicar(SystemWikiPage, "Outra")
    publicar(SystemWikiPage, "Reembolso da diretoria", (1,))
    assert len(linhas(ana("SystemWikiSearchList", "on_search", search="reembolso"))) == 2


def test_quem_administra_ve_qualquer_pagina(admin: Navegador) -> None:
    id = publicar(SystemWikiPage, "Rascunho", (), active="N")
    assert "Texto de Rascunho" in texto_da(admin("SystemWikiView", "on_load", key=id))


# --- notícias ------------------------------------------------------------------------------------------


def test_noticias_curtir_e_comentar(ana: Navegador) -> None:
    id = publicar(SystemPost, "Festa")
    publicar(SystemPost, "Da diretoria", (1,))
    publicar(SystemPost, "Rascunho", active="N")

    def cartoes() -> list[dict[str, Any]]:
        itens: list[dict[str, Any]] = nos(ana("SystemPostFeedView")["page"], "TCardView")[0]["props"]["items"]
        return itens

    [item] = cartoes()
    assert "Texto de Festa" in json.dumps(item) and [bool(a) for a in item["actions"]] == [True, False, True]
    assert item["actions"][0]["post"] is True
    ana("SystemPostFeedView", "on_like", from_url=True, key=id)
    assert ana.status == 403
    ana("SystemPostFeedView", "on_like", static="1", key=id)
    [item] = cartoes()
    assert "Curtidas: 1" in json.dumps(item) and [bool(a) for a in item["actions"]] == [False, True, True]
    ana("SystemPostFeedView", "on_like", static="1", key=id)
    assert "Curtidas: 0" in json.dumps(cartoes())
    resposta = ana("SystemPostCommentForm", "on_save", static="1", system_post_id=id, comment="<b>Vou</b>")
    assert destino(resposta)["class"] == "SystemPostFeedView"
    comentarios = ana("SystemPostCommentList", "on_reload", system_post_id=id)
    assert comentarios["page"]["container"] == "adianti_right_panel"
    assert "<b>Vou</b>" in texto_da(comentarios) and "Ana" in texto_da(comentarios)
    assert erros(ana("SystemPostCommentForm", "on_save", static="1", system_post_id=id, comment=""))


def test_noticia_que_nao_e_da_pessoa(ana: Navegador) -> None:
    for id in (publicar(SystemPost, "Outra", (1,)), publicar(SystemPost, "Parada", active="N")):
        for classe, metodo, dados in (
            ("SystemPostFeedView", "on_like", {"key": id}),
            ("SystemPostCommentList", "on_reload", {"system_post_id": id}),
            ("SystemPostCommentForm", "on_save", {"system_post_id": id, "comment": "oi"}),
        ):
            assert "Texto de" not in json.dumps(ana(classe, metodo, static="1", **dados))
            assert ana.status == 404, (classe, metodo)
    with TTransaction.open("communication"):
        assert (SystemPostLike.count(), SystemPostComment.count()) == (0, 0)


# --- agenda --------------------------------------------------------------------------------------------

TAREFA = {"title": "Contar", "class_method": "MyExampleJob.run", "active": "Y"}


def fechados(envelope: dict[str, Any]) -> set[str]:
    return {c["field"] for c in envelope["commands"] if c.get("state") == "disable"}


def test_agendar_editar_e_rodar(admin: Navegador) -> None:
    dados = {**TAREFA, "schedule_type": "W", "weekday": "1", "hour": "08", "minute": "05", "monthday": "31"}
    resposta = admin("SystemScheduleForm", "on_save", **dados)
    assert not erros(resposta) and destino(resposta)["class"] == "SystemScheduleList"
    with TTransaction.open("communication"):
        [tarefa] = SystemSchedule.all()
    assert (tarefa.class_name, tarefa["method"], tarefa.monthday) == ("MyExampleJob", "run", None)
    ficha = admin("SystemScheduleForm", "on_edit", key=tarefa.id)
    assert campo(ficha, "TCombo", "class_method") == "MyExampleJob.run"
    assert campo(ficha, "TCombo", "weekday") == "1" and fechados(ficha) == {"monthday"}
    lista = json.dumps(linhas(admin("SystemScheduleList")), ensure_ascii=False)
    assert "Uma vez por semana, Domingo, 08:05" in lista and "MyExampleJob::run()" in lista
    admin("SystemScheduleList", "on_turn_on_off", id=tarefa.id)
    assert "Tarefa concluída" in textos(admin("SystemScheduleList", "on_execute", id=tarefa.id))
    with TTransaction.open("communication"):
        assert SystemSchedule(tarefa.id).active == "N"
    with TTransaction.open("log"):
        assert [linha.status for linha in SystemScheduleLog.all()] == ["Y"]
    for metodo in ("on_turn_on_off", "on_execute"):
        admin("SystemScheduleList", metodo, from_url=True, id=tarefa.id)
        assert admin.status == 403


def test_agendamento_invalido(admin: Navegador) -> None:
    certo = {**TAREFA, "schedule_type": "D", "hour": "08", "minute": "05"}
    for errado in (
        {"hour": ""},
        {"minute": "61"},
        {"class_method": "SystemUser.delete"},
        {"class_method": ""},
        {"schedule_type": "Z"},
        {"title": ""},
    ):
        assert erros(admin("SystemScheduleForm", "on_save", **{**certo, **errado})), errado
    with TTransaction.open("communication"):
        assert SystemSchedule.count() == 0


@pytest.mark.parametrize(
    ("tipo", "esperado"),
    [
        ("M", {"weekday"}),
        ("W", {"monthday"}),
        ("D", {"monthday", "weekday"}),
        ("H", {"monthday", "weekday", "hour"}),
        ("F", {"monthday", "weekday", "hour", "minute"}),
    ],
)
def test_o_tipo_fecha_os_campos_que_nao_usa(admin: Navegador, tipo: str, esperado: set[str]) -> None:
    assert fechados(admin("SystemScheduleForm", "on_change_type", static="1", schedule_type=tipo)) == esperado


def test_tarefa_que_falha_mostra_o_erro_e_vai_para_o_log(admin: Navegador) -> None:
    with TTransaction.open("communication"):
        id = SystemSchedule.create({**TAREFA, "class_name": "SystemUser", "method": "delete"}).id
    assert "SystemUser" in str(erros(admin("SystemScheduleList", "on_execute", id=id)))
    with TTransaction.open("log"):
        assert [linha.status for linha in SystemScheduleLog.all()] == ["N"]
