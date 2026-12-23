"""Os dados fictícios: uma rede de papelaria inventada, com duas unidades. Ninguém aqui existe."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemPreference import SystemPreference
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.model.communication.documents.SystemDocument import SystemDocument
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
from app.model.log.SystemAccessLog import SystemAccessLog
from nucleo.core.relogio import agora
from nucleo.database import TTransaction

ADMINISTRADORES, USUARIOS = 1, 2
UNIDADES = ("Papelaria Centro", "Papelaria Praia")
GESTORA = "ana"


@dataclass(frozen=True)
class Pessoa:
    nome: str
    funcao: str
    unidades: tuple[int, ...]
    ativa: bool = True

    @property
    def login(self) -> str:
        return self.nome.split()[0].lower().replace("á", "a")


PESSOAS = (
    Pessoa("Ana Prado", "Gerente da loja Centro", (1,)),
    Pessoa("Bruno Reis", "Vendedor", (1,)),
    Pessoa("Carla Dias", "Compras", (1, 2)),
    Pessoa("Davi Lopes", "Vendedor", (2,)),
    Pessoa("Elisa Moura", "Caixa", (2,)),
    Pessoa("Fábio Nunes", "Estoque", (1,), ativa=False),
)

# (de, para, assunto, texto, há quantos minutos, lida, marcador)
_MENSAGENS = (
    (
        "ana",
        "admin",
        "Contrato do aluguel",
        "<p>O contrato novo já está em <b>Contratos</b>. Falta a sua assinatura.</p>",
        12,
        False,
        "contratos",
    ),
    (
        "carla",
        "admin",
        "Pedido de cadernos",
        "<p>Chegaram duas cotações:</p><ul><li>Fornecedor A: 12 dias</li>"
        "<li>Fornecedor B: 5 dias</li></ul><p>Posso fechar com o B?</p>",
        95,
        False,
        "compras",
    ),
    ("davi", "admin", "Troca de turno", "<p>Posso trocar o sábado com a Elisa?</p>", 1500, True, None),
    (
        "elisa",
        "admin",
        "Fechamento do caixa",
        "<p>O caixa de ontem fechou certo.</p>",
        2900,
        True,
        "financeiro",
    ),
    ("admin", "ana", "Reunião de quinta", "<p>Confirmada às 14h, na loja Centro.</p>", 300, True, None),
    (
        "bruno",
        "ana",
        "Vitrine de volta às aulas",
        "<p>Separei as mochilas para a vitrine.</p>",
        40,
        False,
        None,
    ),
)
_AVISOS = (
    ("Contrato para assinar", "Ana Prado pediu a sua assinatura.", "fas:file-signature", 10, False),
    ("Rotina concluída", "A limpeza semanal terminou sem erros.", "fas:check", 200, False),
    ("Bem-vindo", "Esta é uma demonstração com dados fictícios.", "fas:hand", 2900, True),
)
_PAGINAS = (
    (
        "Como pedir férias",
        "rh",
        "<h3>Antes de pedir</h3><p>Combine a data com a equipe.</p>"
        "<ol><li>Fale com a gerente da loja</li><li>Mande o pedido por mensagem</li><li>Espere</li></ol>",
    ),
    (
        "Manual de atendimento",
        "atendimento",
        "<p>Responda em até <b>um dia útil</b>.</p>"
        "<h3>Troca de produto</h3><p>Com a nota, em até 30 dias.</p>",
    ),
    (
        "Abertura da loja",
        "rotina",
        "<ol><li>Ligar o caixa</li><li>Conferir o troco</li><li>Abrir a porta às 8h</li></ol>",
    ),
)
_NOTICIAS = (
    (
        "Horário de fim de ano",
        "avisos",
        "<p>As duas lojas fecham nos dias <b>25 e 1º</b>.</p>"
        "<ul><li>Dias 24 e 31: até as 14h</li><li>Volta normal no dia 2</li></ul>",
        "Boa, já avisei a equipe.",
    ),
    (
        "Loja Praia de cara nova",
        "novidades",
        "<p>A reforma terminou. Obrigado a todos que ajudaram.</p>",
        "Ficou ótima!",
    ),
)
# (nome, dona, pasta de cima)
_PASTAS = (
    ("Contratos", "admin", None),
    ("2026", "admin", "Contratos"),
    ("Modelos", "admin", None),
    ("Escalas", "ana", None),
)
# (título, dona, pasta, formato, texto, na lixeira)
_DOCUMENTOS = (
    (
        "Roteiro de abertura",
        "admin",
        None,
        "html",
        "<h3>Antes das 8h</h3><ul><li>Ligar o caixa</li></ul>",
        False,
    ),
    ("Lista de compras", "admin", None, "text", "Papel A4\nCaneta azul\nFita adesiva", False),
    ("Aluguel da loja Centro", "admin", "2026", "text", "Contrato fictício. Prazo de 30 meses.", False),
    ("Resposta de orçamento", "admin", "Modelos", "text", "Olá! Segue o orçamento pedido.", False),
    ("Rascunho antigo", "admin", None, "text", "Nada por aqui.", True),
    ("Escala de janeiro", "ana", "Escalas", "text", "Ana: manhã\nBruno: tarde", False),
    ("Metas da equipe", "ana", None, "text", "Vender 200 kits escolares até o dia 31.", False),
)
_AGENDAMENTOS = (
    ("Avisar acessos", "SystemAccessNotificationJob", "D", None, "Y"),
    ("Contar usuários", "MyExampleJob", "W", "2", "Y"),
    ("Contar usuários à noite", "MyExampleJob", "D", None, "N"),
)


def semear_demonstracao() -> None:
    ids = _pessoas()
    with TTransaction.open("communication"):
        _mensagens(ids)
        _conteudo(ids)
        _documentos(ids)
        for titulo, tarefa, tipo, dia, ativo in _AGENDAMENTOS:
            quando = {"schedule_type": tipo, "weekday": dia, "hour": "07", "minute": "30", "active": ativo}
            SystemSchedule.create({"title": titulo, "class_name": tarefa, "method": "run", **quando})
    _acessos()


def _pessoas() -> dict[str, int]:
    with TTransaction.open("permission"):
        SystemPreference.set_preference("mail_from", "sistema@exemplo.com.br")
        SystemPreference.set_preference("mail_support", "suporte@exemplo.com.br")
        for id, nome in enumerate(UNIDADES, start=1):
            unidade = SystemUnit(id)
            unidade["name"] = nome
            unidade.store()
        inicial = SystemProgram.find_by_controller("WelcomeView")
        assert inicial is not None
        ids = {"admin": 1}
        for pessoa in PESSOAS:
            usuario = SystemUser.create(
                {
                    "name": pessoa.nome,
                    "login": pessoa.login,
                    "email": f"{pessoa.login}@exemplo.com.br",
                    "function_name": pessoa.funcao,
                    "active": "Y" if pessoa.ativa else "N",
                    "system_unit_id": pessoa.unidades[0],
                    "frontpage_id": inicial.id,
                }
            )
            usuario.add_system_user_group(SystemGroup(USUARIOS))
            for codigo in pessoa.unidades:
                usuario.add_system_user_unit(SystemUnit(codigo), pessoa.login == GESTORA)
            ids[pessoa.login] = usuario.id
        for classe in ("SystemUnitUsersList", "SystemUnitUserForm"):
            tela = SystemProgram.find_by_controller(classe)
            assert tela is not None
            SystemUser(ids[GESTORA]).add_system_user_program(tela)
    return ids


def _mensagens(ids: dict[str, int]) -> None:
    for de, para, assunto, texto, minutos, lida, marcador in _MENSAGENS:
        mensagem = SystemMessage.create(
            {
                "system_user_id": ids[de],
                "system_user_to_id": ids[para],
                "subject": assunto,
                "message": texto,
                "dt_message": _ha(minutos),
                "checked": "N",
                "removed": "N",
                "viewed": "Y" if lida else "N",
            }
        )
        if marcador:
            SystemMessageTag.create({"system_message_id": mensagem.id, "tag": marcador})
    for assunto, texto, icone, minutos, lido in _AVISOS:
        SystemNotification.create(
            {
                "system_user_id": ids["ana"],
                "system_user_to_id": ids["admin"],
                "subject": assunto,
                "message": texto,
                "dt_message": _ha(minutos),
                "action_url": "class=SystemMessageList&method=filter_inbox",
                "action_label": "Ver mensagens",
                "icon": icone,
                "checked": "Y" if lido else "N",
            }
        )


def _conteudo(ids: dict[str, int]) -> None:
    """Wiki e notícias. O `create` usa quem está na sessão, e aqui não há ninguém: a autora vai depois."""
    for titulo, marcador, html in _PAGINAS:
        pagina = SystemWikiPage.create(
            {"title": titulo, "description": titulo, "content": html, "active": "Y", "searchable": "Y"}
        )
        pagina.system_user_id = ids["ana"]
        pagina.store()
        SystemWikiTag.create({"system_wiki_page_id": pagina.id, "tag": marcador})
        for grupo in (ADMINISTRADORES, USUARIOS):
            SystemWikiShareGroup.create({"system_wiki_page_id": pagina.id, "system_group_id": grupo})
    for titulo, marcador, html, comentario in _NOTICIAS:
        noticia = SystemPost.create({"title": titulo, "content": html, "active": "Y"})
        noticia.system_user_id = ids["ana"]
        noticia.store()
        SystemPostTag.create({"system_post_id": noticia.id, "tag": marcador})
        for grupo in (ADMINISTRADORES, USUARIOS):
            SystemPostShareGroup.create({"system_post_id": noticia.id, "system_group_id": grupo})
        for login in ("bruno", "carla"):
            SystemPostLike.create({"system_post_id": noticia.id, "system_user_id": ids[login]})
        SystemPostComment.create(
            {"system_post_id": noticia.id, "system_user_id": ids["carla"], "comment": comentario}
        )


def _documentos(ids: dict[str, int]) -> None:
    pastas: dict[str | None, int | None] = {None: None}
    for nome, dona, mae in _PASTAS:
        dados = {"system_user_id": ids[dona], "name": nome, "in_trash": "N"}
        pastas[nome] = SystemFolder.create({**dados, "system_folder_parent_id": pastas[mae]}).id
    SystemFolderBookmark.create({"system_folder_id": pastas["Contratos"], "system_user_id": ids["admin"]})
    SystemFolderGroup.create({"system_folder_id": pastas["Escalas"], "system_group_id": USUARIOS})
    for titulo, dona, pasta, formato, texto, lixo in _DOCUMENTOS:
        documento = SystemDocument.create(
            {
                "system_user_id": ids[dona],
                "title": titulo,
                "content_type": formato,
                "content": texto,
                "system_folder_id": pastas[pasta],
                "submission_date": _ha(300),
                "in_trash": "Y" if lixo else "N",
            }
        )
        if titulo == "Metas da equipe":
            SystemDocumentUser.create({"document_id": documento.id, "system_user_id": ids["admin"]})


def _acessos() -> None:
    """Duas semanas de entradas, para o painel de logs não abrir vazio."""
    logins = ["admin", *(pessoa.login for pessoa in PESSOAS if pessoa.ativa)]
    with TTransaction.open("log"):
        for dia in range(14, 0, -1):
            for vez, login in enumerate(logins):
                if (dia * (vez + 2) + vez) % 5 in (0, dia % 4):  # nem todo mundo entra todo dia
                    continue
                entrada = (agora() - timedelta(days=dia)).replace(hour=8 + vez, minute=7 * vez, second=0)
                SystemAccessLog.create(
                    {
                        "login": login,
                        "login_time": _texto(entrada),
                        "login_year": f"{entrada:%Y}",
                        "login_month": f"{entrada:%m}",
                        "login_day": f"{entrada:%d}",
                        "logout_time": _texto(entrada + timedelta(hours=4)),
                        "impersonated": "N",
                        "access_ip": "127.0.0.1",
                    }
                )


def _ha(minutos: int) -> str:
    return _texto(agora() - timedelta(minutes=minutos))


def _texto(momento: datetime) -> str:
    return momento.strftime("%Y-%m-%d %H:%M:%S")
