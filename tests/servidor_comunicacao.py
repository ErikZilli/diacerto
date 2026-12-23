"""O servidor de `servidor_app`, com mensagens e avisos, para os prints das telas de Comunicação."""

from __future__ import annotations

from datetime import timedelta

from app.model.communication.documents.SystemDocument import SystemDocument
from app.model.communication.documents.SystemFolder import SystemFolder
from app.model.communication.documents.SystemFolderBookmark import SystemFolderBookmark
from app.model.communication.documents.SystemFolderUser import SystemFolderUser
from app.model.communication.messages.SystemMessage import SystemMessage
from app.model.communication.messages.SystemMessageTag import SystemMessageTag
from app.model.communication.pages.SystemWikiPage import SystemWikiPage
from app.model.communication.pages.SystemWikiShareGroup import SystemWikiShareGroup
from app.model.communication.pages.SystemWikiTag import SystemWikiTag
from app.model.communication.posts.SystemPost import SystemPost
from app.model.communication.posts.SystemPostComment import SystemPostComment
from app.model.communication.posts.SystemPostLike import SystemPostLike
from app.model.communication.posts.SystemPostShareGroup import SystemPostShareGroup
from app.model.communication.posts.SystemPostTag import SystemPostTag
from app.model.communication.schedule.SystemSchedule import SystemSchedule
from app.model.communication.SystemNotification import SystemNotification
from nucleo.core.relogio import agora
from nucleo.database import TTransaction
from tests.servidor_app import app


def _ha(minutos: int) -> str:
    return (agora() - timedelta(minutes=minutos)).strftime("%Y-%m-%d %H:%M:%S")


_MENSAGENS = (
    (7, "Troca de turno", "<p>Posso trocar o sábado com o Bruno?</p>", 4500),
    (5, "Planilha de dezembro", "<p>Segue a planilha conferida.</p>", 1500),
    (4, "Reunião de quinta", "<p>Confirma às 14h?</p><ul><li>Metas</li><li>Agenda de janeiro</li></ul>", 95),
    (
        3,
        "Contrato da Unidade B",
        "<p>O contrato novo já está na pasta. <b>Falta a sua assinatura.</b></p>",
        12,
    ),
)
with TTransaction.open("communication"):
    for _i, (_de, _assunto, _texto, _minutos) in enumerate(_MENSAGENS):
        _mensagem = SystemMessage.create(
            {
                "system_user_id": _de,
                "system_user_to_id": 1,
                "subject": _assunto,
                "message": _texto,
                "dt_message": _ha(_minutos),
                "checked": "N",
                "removed": "N",
                "viewed": "Y" if _i < 2 else "N",
            }
        )
        if _i in (1, 3):
            SystemMessageTag.create(
                {"system_message_id": _mensagem.id, "tag": "contratos" if _i == 3 else "financeiro"}
            )
    for _assunto, _texto, _url, _rotulo, _icone, _lido, _minutos in (
        ("Senha trocada", "Sua senha foi trocada.", "", "", "fas:lock", "Y", 2900),
        ("Rotina concluída", "A limpeza semanal terminou sem erros.", "", "", "fas:check", "N", 200),
        (
            "Contrato para assinar",
            "Ana Prado pediu a sua assinatura.",
            "class=SystemMessageFormView&method=on_view&id=4",
            "Ver mensagem",
            "fas:file-signature",
            "N",
            10,
        ),
    ):
        SystemNotification.create(
            {
                "system_user_id": 1,
                "system_user_to_id": 1,
                "subject": _assunto,
                "message": _texto,
                "dt_message": _ha(_minutos),
                "action_url": _url,
                "action_label": _rotulo,
                "icon": _icone,
                "checked": _lido,
            }
        )
    for _titulo, _html, _tag in (
        (
            "Como pedir férias",
            "<h3>Antes de pedir</h3><p>Combine a data com a equipe.</p>"
            "<ol><li>Abra o pedido</li><li>Espere o aviso</li></ol>",
            "rh",
        ),
        ("Manual de atendimento", "<p>Responda em até <b>um dia útil</b>.</p>", "atendimento"),
    ):
        _pagina = SystemWikiPage.create(
            {"title": _titulo, "content": _html, "active": "Y", "searchable": "Y", "system_user_id": 3}
        )
        _pagina.system_user_id = 3  # o create usa quem está na sessão, e aqui não há ninguém
        _pagina.store()
        SystemWikiTag.create({"system_wiki_page_id": _pagina.id, "tag": _tag})
        SystemWikiShareGroup.create({"system_wiki_page_id": _pagina.id, "system_group_id": 1})
    for _titulo, _html, _tag in (
        (
            "Feriado de fim de ano",
            "<p>A Unidade A fecha nos dias <b>24 e 31</b>.</p>"
            "<ul><li>Plantão com o Bruno</li><li>Volta no dia 2</li></ul>",
            "avisos",
        ),
        (
            "Nova unidade",
            "<p>A Unidade B já está atendendo. Obrigado a todos que ajudaram na mudança.</p>",
            "novidades",
        ),
    ):
        _post = SystemPost.create({"title": _titulo, "content": _html, "active": "Y", "system_user_id": 4})
        _post.system_user_id = 4
        _post.store()
        SystemPostTag.create({"system_post_id": _post.id, "tag": _tag})
        SystemPostShareGroup.create({"system_post_id": _post.id, "system_group_id": 1})
        SystemPostLike.create({"system_post_id": _post.id, "system_user_id": 5})
        SystemPostComment.create({"system_post_id": _post.id, "system_user_id": 5, "comment": "Boa notícia!"})
    for _titulo, _tarefa, _tipo, _dia in (
        ("Avisar acessos", "SystemAccessNotificationJob", "D", None),
        ("Contar usuários", "MyExampleJob", "W", "2"),
    ):
        SystemSchedule.create(
            {
                "title": _titulo,
                "class_name": _tarefa,
                "method": "run",
                "schedule_type": _tipo,
                "weekday": _dia,
                "hour": "07",
                "minute": "30",
                "active": "Y",
            }
        )
    _pastas = {}
    for _dono, _nome, _mae in (
        (1, "Contratos", None),
        (1, "Modelos", None),
        (1, "2026", "Contratos"),
        (3, "Escalas", None),
    ):
        _pasta = {"system_user_id": _dono, "name": _nome, "in_trash": "N"}
        _pastas[_nome] = SystemFolder.create({**_pasta, "system_folder_parent_id": _pastas.get(_mae)}).id
    SystemFolderUser.create({"system_folder_id": _pastas["Escalas"], "system_user_id": 1})
    SystemFolderBookmark.create({"system_folder_id": _pastas["Contratos"], "system_user_id": 1})
    for _dono, _titulo, _formato, _texto, _nome, _lixo in (
        (
            1,
            "Roteiro de abertura",
            "html",
            "<h3>Antes das 8h</h3><ul><li>Ligar o caixa</li></ul>",
            None,
            "N",
        ),
        (1, "Lista de compras", "text", "Papel\nCaneta\nFita", None, "N"),
        (1, "Cláusulas padrão", "text", "Prazo de 30 dias.", "Contratos", "N"),
        (1, "Rascunho antigo", "text", "Nada.", None, "Y"),
        (3, "Escala de janeiro", "text", "Ana: manhã\nBruno: tarde", "Escalas", "N"),
    ):
        SystemDocument.create(
            {
                "system_user_id": _dono,
                "title": _titulo,
                "content_type": _formato,
                "content": _texto,
                "system_folder_id": _pastas.get(_nome),
                "submission_date": _ha(300),
                "in_trash": _lixo,
            }
        )

__all__ = ["app"]
