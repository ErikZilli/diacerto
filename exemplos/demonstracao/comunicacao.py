"""Os dados fictícios da Comunicação: mensagens, avisos, wiki, notícias, documentos e agenda."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate

from app.database.dados_iniciais import ADMIN
from app.model.apoio import onde
from app.model.communication.documents.SystemDocument import PASTA, SystemDocument
from app.model.communication.documents.SystemDocumentBookmark import SystemDocumentBookmark
from app.model.communication.documents.SystemDocumentUser import SystemDocumentUser
from app.model.communication.documents.SystemFolder import SystemFolder
from app.model.communication.documents.SystemFolderBookmark import SystemFolderBookmark
from app.model.communication.documents.SystemFolderGroup import SystemFolderGroup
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
from nucleo.core.arquivos import registrar_anexo
from nucleo.core.relogio import agora
from nucleo.database import TTransaction

ADMINISTRADORES, USUARIOS = 1, 2
_HORA, _DIA = 60, 24 * 60
_PLANILHA = "Item;Quantidade;Situação\nItem A;10;Concluído\nItem B;5;Pendente\n"


@dataclass(frozen=True)
class Envio:
    """Uma mensagem para uma ou mais pessoas. `novas`: quem ainda não leu."""

    de: str
    para: tuple[str, ...]
    assunto: str
    texto: str
    minutos: int
    novas: tuple[str, ...] = ()
    marcador: str | None = None
    anexo: tuple[str, str] | None = None
    pasta: str = "inbox"


# Admin tem duas não lidas. A reunião junta as duas unidades: a Ana pode responder ao Davi, que é da outra.
_ENVIOS = (
    Envio(
        "ana",
        (ADMIN,),
        "Documento para conferir",
        "<p>O documento novo já está na pasta <b>Geral</b>. Você confere as datas?</p>",
        12,
        novas=(ADMIN,),
        marcador="documentos",
    ),
    Envio(
        "carla",
        (ADMIN,),
        "Planilha de exemplo",
        "<p>Segue a planilha:</p><ul><li>Item A: concluído</li><li>Item B: pendente</li></ul>"
        "<p>Posso seguir com o item B?</p>",
        95,
        novas=(ADMIN,),
        marcador="relatórios",
        anexo=("planilha-exemplo.csv", _PLANILHA),
    ),
    Envio(
        ADMIN,
        ("ana", "carla", "davi"),
        "Reunião de janeiro",
        "<p>A reunião das duas unidades será no <b>dia 10</b>, às 9h.</p><p>Quem pode participar?</p>",
        _DIA + 5 * _HORA,
        marcador="reuniões",
    ),
    Envio(
        "davi",
        (ADMIN, "ana", "carla"),
        "RE: Reunião de janeiro",
        "<p>Eu e a Elisa vamos pela Unidade 2. Ana, você manda a pauta?</p>",
        _DIA + 3 * _HORA,
        novas=("ana",),
        marcador="reuniões",
    ),
    Envio("davi", (ADMIN,), "Troca de horário", "<p>Posso trocar a sexta com a Elisa?</p>", 1500),
    Envio(ADMIN, ("davi",), "RE: Troca de horário", "<p>Pode, se a Elisa concordar.</p>", 1440, ("davi",)),
    Envio(
        "elisa",
        (ADMIN,),
        "Relatório semanal",
        "<p>O relatório da semana está pronto.</p>",
        2 * _DIA,
        marcador="relatórios",
    ),
    Envio(ADMIN, ("ana",), "Reunião de quinta", "<p>Confirmada às 14h, na Unidade 1.</p>", 300),
    Envio("bruno", ("ana",), "Dúvida no cadastro", "<p>Qual grupo eu escolho?</p>", 40, ("ana",)),
    Envio(
        "carla",
        (ADMIN,),
        "Relatório de novembro",
        "<p>Conferido, sem pendências.</p>",
        20 * _DIA,
        marcador="relatórios",
        pasta="archived",
    ),
    Envio("bruno", (ADMIN,), "Teste", "<p>Só testando.</p>", 25 * _DIA, pasta="trash"),
)
# (para, assunto, texto, ícone, há quantos minutos, lido, tela, botão)
_AVISOS = (
    (
        ADMIN,
        "Mensagem nova",
        "Ana Prado mandou uma mensagem.",
        "fas:envelope",
        10,
        False,
        "class=SystemMessageList&method=filter_inbox",
        "Ver mensagens",
    ),
    (
        ADMIN,
        "Rotina concluída",
        "A limpeza semanal terminou sem erros.",
        "fas:check",
        200,
        False,
        "class=SystemScheduleList",
        "Ver agendamentos",
    ),
    (
        ADMIN,
        "Bem-vindo",
        "Esta é uma demonstração com dados fictícios.",
        "fas:hand",
        2 * _DIA,
        True,
        "class=SystemWikiSearchList&method=on_reload",
        "Abrir a wiki",
    ),
    (
        "ana",
        "Documento compartilhado",
        "O administrador compartilhou a planilha de exemplo.",
        "fas:share-nodes",
        400,
        False,
        "class=SystemDriveList",
        "Ver documentos",
    ),
)
# (título, autora, marcadores, texto)
_PAGINAS = (
    (
        "Primeiros passos",
        "ana",
        ("ajuda",),
        "<h3>Para começar</h3><ol><li>Confira o seu perfil</li><li>Troque a sua senha</li>"
        "<li>Conheça o menu</li></ol>",
    ),
    (
        "Perguntas frequentes",
        "ana",
        ("ajuda",),
        "<h3>Como troco a senha?</h3><p>No menu da pessoa, em <b>Perfil</b>.</p>"
        "<h3>Como mudo de unidade?</h3><p>Saia e entre de novo, escolhendo a outra.</p>",
    ),
    (
        "Como enviar uma mensagem",
        "ana",
        ("ajuda", "rotina"),
        "<ol><li>Abra Mensagens</li><li>Escolha quem recebe</li><li>Escreva e envie</li></ol>",
    ),
    (
        "Como organizar os documentos",
        "carla",
        ("documentos", "rotina"),
        "<p>Use um nome <b>claro</b> e a pasta certa.</p>"
        "<table><thead><tr><th>Pasta</th><th>O que guardar</th></tr></thead><tbody>"
        "<tr><td>Geral</td><td>Documentos de todos</td></tr>"
        "<tr><td>Modelos</td><td>Textos prontos para copiar</td></tr></tbody></table>",
    ),
)
# (título, autora, marcador, texto, há quantos dias, quem curtiu, comentários)
_NOTICIAS = (
    (
        "Boas-vindas ao sistema",
        "ana",
        "novidades",
        "<p>As notícias das duas unidades aparecem aqui.</p>",
        9,
        ("bruno", "carla", "davi", "elisa"),
        (("carla", "Ficou ótimo!"), ("elisa", "Obrigada pelo aviso.")),
    ),
    (
        "Novas páginas de ajuda",
        "carla",
        "ajuda",
        "<p>A wiki tem páginas novas para quem está começando.</p>"
        "<blockquote>Comece por Primeiros passos.</blockquote>",
        3,
        ("ana", "bruno"),
        (("bruno", "Já li, ajudou bastante."),),
    ),
    (
        "Horário de fim de ano",
        "ana",
        "avisos",
        "<p>A Unidade 1 e a Unidade 2 fecham nos dias <b>25 e 1º</b>.</p>"
        "<ul><li>Dias 24 e 31: até as 14h</li><li>Volta normal no dia 2</li></ul>",
        1,
        ("bruno", "carla"),
        (("carla", "Boa, já avisei a equipe."),),
    ),
)
# (nome, dona, pasta de cima)
_PASTAS = (
    ("Geral", ADMIN, None),
    ("2026", ADMIN, "Geral"),
    ("Modelos", ADMIN, None),
    ("Equipe", "ana", None),
    ("Relatórios", "carla", None),
)
# (título, dona, pasta, formato, texto, na lixeira)
_DOCUMENTOS = (
    (
        "Roteiro de reunião",
        ADMIN,
        None,
        "html",
        "<h3>Pauta</h3><ul><li>Assuntos da semana</li><li>Próximos passos</li></ul>",
        False,
    ),
    ("Lista de tarefas", ADMIN, None, "text", "Tarefa 1\nTarefa 2\nTarefa 3", False),
    ("Modelo de resposta", ADMIN, "Modelos", "text", "Olá! Recebemos a sua mensagem.", False),
    ("Rascunho antigo", ADMIN, None, "text", "Nada por aqui.", True),
    ("Escala de janeiro", "ana", "Equipe", "text", "Ana: manhã\nBruno: tarde", False),
    ("Metas da equipe", "ana", None, "text", "Concluir as tarefas do mês até o dia 31.", False),
)
# (título, dona, pasta, nome do arquivo, conteúdo). PDF: um parágrafo por linha
_ARQUIVOS = (
    (
        "Documento de exemplo",
        ADMIN,
        "2026",
        "documento-exemplo.pdf",
        "Documento fictício, só para demonstração\nPrimeira linha de exemplo\nSegunda linha de exemplo",
    ),
    ("Planilha de exemplo", ADMIN, None, "planilha-exemplo.csv", _PLANILHA),
    ("Relatório de exemplo", "carla", "Relatórios", "relatorio-exemplo.csv", _PLANILHA),
)
_COMPARTILHADOS = (("Metas da equipe", ADMIN), ("Planilha de exemplo", "ana"))
_AGENDAMENTOS = (
    ("Avisar acessos", "SystemAccessNotificationJob", "D", None, "Y"),
    ("Contar usuários", "MyExampleJob", "W", "2", "Y"),
    ("Contar usuários à noite", "MyExampleJob", "D", None, "N"),
)


def semear_comunicacao(ids: dict[str, int]) -> None:
    """`ids`: o código de cada pessoa, pelo login."""
    with TTransaction.open("communication"):
        for envio in sorted(_ENVIOS, key=lambda e: -e.minutos):  # as telas ordenam pelo código
            _enviar(envio, ids)
        _avisar(ids)
        _wiki(ids)
        _noticias(ids)
        _documentos(ids)
        for titulo, tarefa, tipo, dia, ativo in _AGENDAMENTOS:
            quando = {"schedule_type": tipo, "weekday": dia, "hour": "07", "minute": "30", "active": ativo}
            SystemSchedule.create({"title": titulo, "class_name": tarefa, "method": "run", **quando})


def _enviar(envio: Envio, ids: dict[str, int]) -> None:
    anexo = primeira = None
    for login in envio.para:
        mensagem = SystemMessage.create(
            {
                "system_user_id": ids[envio.de],
                "system_user_to_id": ids[login],
                "subject": envio.assunto,
                "message": envio.texto,
                "dt_message": ha(envio.minutos),
                "checked": "Y" if envio.pasta == "archived" else "N",
                "removed": "Y" if envio.pasta == "trash" else "N",
                "viewed": "N" if login in envio.novas else "Y",
                "attachments": anexo,
                "sending_id": primeira,
            }
        )
        if primeira is None:
            primeira = mensagem.id
            if envio.anexo:
                anexo = _arquivo(Path("files/system/messages") / str(primeira), *envio.anexo)
            mensagem.sending_id, mensagem.attachments = primeira, anexo
            mensagem.store()
        if envio.marcador:
            SystemMessageTag.create({"system_message_id": mensagem.id, "tag": envio.marcador})


def _avisar(ids: dict[str, int]) -> None:
    for para, assunto, texto, icone, minutos, lido, tela, botao in sorted(_AVISOS, key=lambda a: -a[4]):
        SystemNotification.create(
            {
                "system_user_id": ids["ana" if para == ADMIN else ADMIN],
                "system_user_to_id": ids[para],
                "subject": assunto,
                "message": texto,
                "dt_message": ha(minutos),
                "action_url": tela,
                "action_label": botao,
                "icon": icone,
                "checked": "Y" if lido else "N",
            }
        )


def _wiki(ids: dict[str, int]) -> None:
    """O `create` da wiki e das notícias usa quem está na sessão. Aqui não há ninguém: a autora vai depois."""
    for titulo, autora, marcadores, html in _PAGINAS:
        pagina = SystemWikiPage.create(
            {"title": titulo, "description": titulo, "content": html, "active": "Y", "searchable": "Y"}
        )
        pagina.system_user_id = ids[autora]
        pagina.store()
        for marcador in marcadores:
            SystemWikiTag.create({"system_wiki_page_id": pagina.id, "tag": marcador})
        for grupo in (ADMINISTRADORES, USUARIOS):
            SystemWikiShareGroup.create({"system_wiki_page_id": pagina.id, "system_group_id": grupo})


def _noticias(ids: dict[str, int]) -> None:
    for titulo, autora, marcador, html, dias, curtiram, comentarios in _NOTICIAS:
        noticia = SystemPost.create({"title": titulo, "content": html, "active": "Y"})
        noticia.system_user_id = ids[autora]
        noticia.store()
        _datar(noticia, dias * _DIA)
        SystemPostTag.create({"system_post_id": noticia.id, "tag": marcador})
        for grupo in (ADMINISTRADORES, USUARIOS):
            SystemPostShareGroup.create({"system_post_id": noticia.id, "system_group_id": grupo})
        for login in curtiram:
            SystemPostLike.create({"system_post_id": noticia.id, "system_user_id": ids[login]})
        for vez, (login, texto) in enumerate(comentarios, start=1):
            comentario = SystemPostComment.create(
                {"system_post_id": noticia.id, "system_user_id": ids[login], "comment": texto}
            )
            _datar(comentario, dias * _DIA - 40 * vez)


def _datar(registro: SystemPost | SystemPostComment, minutos: int) -> None:
    """O `store` não regrava a data de criação."""
    onde(type(registro), id=registro.id).update({"created_at": ha(minutos)})


def _documentos(ids: dict[str, int]) -> None:
    pastas: dict[str | None, int | None] = {None: None}
    for nome, dona, mae in _PASTAS:
        dados = {"system_user_id": ids[dona], "name": nome, "in_trash": "N"}
        pastas[nome] = SystemFolder.create({**dados, "system_folder_parent_id": pastas[mae]}).id
    SystemFolderBookmark.create({"system_folder_id": pastas["Geral"], "system_user_id": ids[ADMIN]})
    for nome in ("Equipe", "Relatórios"):
        SystemFolderGroup.create({"system_folder_id": pastas[nome], "system_group_id": USUARIOS})
    criados: dict[str, int] = {}
    for titulo, dona, pasta, formato, texto, lixo in _DOCUMENTOS:
        criados[titulo] = SystemDocument.create(
            {
                "system_user_id": ids[dona],
                "title": titulo,
                "content_type": formato,
                "content": texto,
                "system_folder_id": pastas[pasta],
                "submission_date": ha(300),
                "in_trash": "Y" if lixo else "N",
            }
        ).id
    for titulo, dona, pasta, nome, conteudo in _ARQUIVOS:
        documento = SystemDocument.create(
            {
                "system_user_id": ids[dona],
                "title": titulo,
                "system_folder_id": pastas[pasta],
                "submission_date": ha(_DIA),
                "in_trash": "N",
            }
        )
        documento.filename = _arquivo(PASTA / str(documento.id), nome, conteudo)
        documento.store()
        criados[titulo] = documento.id
    for titulo, login in _COMPARTILHADOS:
        SystemDocumentUser.create({"document_id": criados[titulo], "system_user_id": ids[login]})
    SystemDocumentBookmark.create(
        {"system_document_id": criados["Planilha de exemplo"], "system_user_id": ids[ADMIN]}
    )


def _arquivo(pasta: Path, nome: str, conteudo: str) -> str:
    """Grava como o envio de uma tela gravaria: com código no nome e registrado como anexo."""
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"{secrets.token_hex(8)}_{nome}"
    if destino.suffix == ".pdf":
        titulo, *linhas = conteudo.split("\n")
        estilos = getSampleStyleSheet()
        partes = [Paragraph(titulo, estilos["Title"]), *(Paragraph(li, estilos["Normal"]) for li in linhas)]
        SimpleDocTemplate(str(destino), title=titulo).build(partes)
    else:
        destino.write_text(conteudo, "utf-8-sig", newline="\r\n")  # o Excel só lê os acentos com a marca
    registrar_anexo(destino, nome)
    return destino.as_posix()


def ha(minutos: int) -> str:
    return em_texto(agora() - timedelta(minutes=minutos))


def em_texto(momento: datetime) -> str:
    return momento.strftime("%Y-%m-%d %H:%M:%S")
