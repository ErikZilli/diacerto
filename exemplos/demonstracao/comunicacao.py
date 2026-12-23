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
_COTACAO = (
    "Fornecedor;Item;Quantidade;Preço;Prazo em dias\n"
    "Fornecedor A;Caderno 96 folhas;400;7,90;12\n"
    "Fornecedor B;Caderno 96 folhas;400;8,20;5\n"
)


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


# Admin tem duas não lidas. O inventário junta as duas lojas: a Ana pode responder ao Davi, que é da outra.
_ENVIOS = (
    Envio(
        "ana",
        (ADMIN,),
        "Contrato do aluguel",
        "<p>O contrato novo já está em <b>Contratos</b>. Falta a sua assinatura.</p>",
        12,
        novas=(ADMIN,),
        marcador="contratos",
    ),
    Envio(
        "carla",
        (ADMIN,),
        "Pedido de cadernos",
        "<p>Chegaram duas cotações, na planilha:</p><ul><li>Fornecedor A: 12 dias</li>"
        "<li>Fornecedor B: 5 dias</li></ul><p>Posso fechar com o B?</p>",
        95,
        novas=(ADMIN,),
        marcador="compras",
        anexo=("cotacao-cadernos.csv", _COTACAO),
    ),
    Envio(
        ADMIN,
        ("ana", "carla", "davi"),
        "Inventário de janeiro",
        "<p>Vamos contar o estoque das duas lojas no <b>dia 10</b>, antes de abrir.</p>"
        "<p>Quem pode ajudar?</p>",
        _DIA + 5 * _HORA,
        marcador="estoque",
    ),
    Envio(
        "davi",
        (ADMIN, "ana", "carla"),
        "RE: Inventário de janeiro",
        "<p>Eu e a Elisa cuidamos da loja Praia. Ana, você manda a planilha do ano passado?</p>",
        _DIA + 3 * _HORA,
        novas=("ana",),
        marcador="estoque",
    ),
    Envio("davi", (ADMIN,), "Troca de turno", "<p>Posso trocar o sábado com a Elisa?</p>", 1500),
    Envio(ADMIN, ("davi",), "RE: Troca de turno", "<p>Pode, se a Elisa concordar.</p>", 1440, ("davi",)),
    Envio(
        "elisa",
        (ADMIN,),
        "Fechamento do caixa",
        "<p>O caixa de ontem fechou certo.</p>",
        2 * _DIA,
        marcador="financeiro",
    ),
    Envio(ADMIN, ("ana",), "Reunião de quinta", "<p>Confirmada às 14h, na loja Centro.</p>", 300),
    Envio(
        "bruno",
        ("ana",),
        "Vitrine de volta às aulas",
        "<p>Separei as mochilas para a vitrine.</p>",
        40,
        ("ana",),
    ),
    Envio(
        "carla",
        (ADMIN,),
        "Entrega de novembro conferida",
        "<p>Veio tudo certo, nada faltou.</p>",
        20 * _DIA,
        marcador="compras",
        pasta="archived",
    ),
    Envio("bruno", (ADMIN,), "Teste", "<p>Só testando.</p>", 25 * _DIA, pasta="trash"),
)
# (para, assunto, texto, ícone, há quantos minutos, lido, tela, botão)
_AVISOS = (
    (
        ADMIN,
        "Contrato para assinar",
        "Ana Prado pediu a sua assinatura.",
        "fas:file-signature",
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
        "O administrador compartilhou a tabela de preços.",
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
        "Como pedir férias",
        "ana",
        ("rh",),
        "<h3>Antes de pedir</h3><p>Combine a data com a equipe.</p>"
        "<ol><li>Fale com a gerente da loja</li><li>Mande o pedido por mensagem</li><li>Espere</li></ol>",
    ),
    (
        "Manual de atendimento",
        "ana",
        ("atendimento",),
        "<p>Responda em até <b>um dia útil</b>.</p>"
        "<h3>Troca de produto</h3><p>Com a nota, em até 30 dias.</p>",
    ),
    (
        "Abertura da loja",
        "ana",
        ("rotina", "atendimento"),
        "<ol><li>Ligar o caixa</li><li>Conferir o troco</li><li>Abrir a porta às 8h</li></ol>",
    ),
    (
        "Como receber mercadoria",
        "carla",
        ("estoque", "rotina"),
        "<p>Confira a nota <b>antes</b> de assinar o recebimento.</p>"
        "<table><thead><tr><th>Situação</th><th>O que fazer</th></tr></thead><tbody>"
        "<tr><td>Caixa amassada</td><td>Abrir na frente do entregador</td></tr>"
        "<tr><td>Faltou item</td><td>Anotar na nota e avisar Compras</td></tr></tbody></table>",
    ),
)
# (título, autora, marcador, texto, há quantos dias, quem curtiu, comentários)
_NOTICIAS = (
    (
        "Loja Praia de cara nova",
        "ana",
        "novidades",
        "<p>A reforma terminou. Obrigado a todos que ajudaram.</p>",
        9,
        ("bruno", "carla", "davi", "elisa"),
        (("carla", "Ficou ótima!"), ("elisa", "O caixa novo ajudou muito.")),
    ),
    (
        "Chegou o material de volta às aulas",
        "carla",
        "estoque",
        "<p>Mochilas, cadernos e estojos já estão nas duas lojas.</p>"
        "<blockquote>Os kits prontos ficam perto do caixa.</blockquote>",
        3,
        ("ana", "bruno"),
        (("bruno", "Já montei os primeiros kits."),),
    ),
    (
        "Horário de fim de ano",
        "ana",
        "avisos",
        "<p>As duas lojas fecham nos dias <b>25 e 1º</b>.</p>"
        "<ul><li>Dias 24 e 31: até as 14h</li><li>Volta normal no dia 2</li></ul>",
        1,
        ("bruno", "carla"),
        (("carla", "Boa, já avisei a equipe."),),
    ),
)
# (nome, dona, pasta de cima)
_PASTAS = (
    ("Contratos", ADMIN, None),
    ("2026", ADMIN, "Contratos"),
    ("Modelos", ADMIN, None),
    ("Escalas", "ana", None),
    ("Compras", "carla", None),
)
# (título, dona, pasta, formato, texto, na lixeira)
_DOCUMENTOS = (
    (
        "Roteiro de abertura",
        ADMIN,
        None,
        "html",
        "<h3>Antes das 8h</h3><ul><li>Ligar o caixa</li></ul>",
        False,
    ),
    ("Lista de compras", ADMIN, None, "text", "Papel A4\nCaneta azul\nFita adesiva", False),
    ("Resposta de orçamento", ADMIN, "Modelos", "text", "Olá! Segue o orçamento pedido.", False),
    ("Rascunho antigo", ADMIN, None, "text", "Nada por aqui.", True),
    ("Escala de janeiro", "ana", "Escalas", "text", "Ana: manhã\nBruno: tarde", False),
    ("Metas da equipe", "ana", None, "text", "Vender 200 kits escolares até o dia 31.", False),
)
# (título, dona, pasta, nome do arquivo, conteúdo). PDF: um parágrafo por linha
_ARQUIVOS = (
    (
        "Aluguel da loja Centro",
        ADMIN,
        "2026",
        "aluguel-loja-centro.pdf",
        "Contrato fictício, só para demonstração\nPrazo: 30 meses\nReajuste: uma vez por ano",
    ),
    (
        "Tabela de preços",
        ADMIN,
        None,
        "tabela-de-precos.csv",
        "Produto;Preço\nCaderno 96 folhas;14,90\nCaneta azul;2,50\nMochila;129,00\n",
    ),
    ("Cotação de cadernos", "carla", "Compras", "cotacao-cadernos.csv", _COTACAO),
)
_COMPARTILHADOS = (("Metas da equipe", ADMIN), ("Tabela de preços", "ana"))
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
    SystemFolderBookmark.create({"system_folder_id": pastas["Contratos"], "system_user_id": ids[ADMIN]})
    for nome in ("Escalas", "Compras"):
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
        {"system_document_id": criados["Tabela de preços"], "system_user_id": ids[ADMIN]}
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
