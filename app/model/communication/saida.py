"""O que uma pessoa ou um grupo deixa na Comunicação ao ser excluído.

Escrito por Erik Zilli em 2026: não existe na origem.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.administradores import ids_de
from app.model.apoio import onde, transacao, usuario_da_sessao
from app.model.communication.alcance import administra
from app.model.communication.documents.SystemDocument import SystemDocument
from app.model.communication.documents.SystemDocumentBookmark import SystemDocumentBookmark
from app.model.communication.documents.SystemDocumentGroup import SystemDocumentGroup
from app.model.communication.documents.SystemDocumentUser import SystemDocumentUser
from app.model.communication.documents.SystemFolder import SystemFolder
from app.model.communication.documents.SystemFolderBookmark import SystemFolderBookmark
from app.model.communication.documents.SystemFolderGroup import SystemFolderGroup
from app.model.communication.documents.SystemFolderUser import SystemFolderUser
from app.model.communication.messages.SystemMessage import SystemMessage
from app.model.communication.messages.SystemMessageTag import SystemMessageTag
from app.model.communication.pages.SystemWikiPage import SystemWikiPage
from app.model.communication.pages.SystemWikiShareGroup import SystemWikiShareGroup
from app.model.communication.posts.SystemPost import SystemPost
from app.model.communication.posts.SystemPostComment import SystemPostComment
from app.model.communication.posts.SystemPostLike import SystemPostLike
from app.model.communication.posts.SystemPostShareGroup import SystemPostShareGroup
from app.model.communication.SystemNotification import SystemNotification
from nucleo.core.arquivos import esquecer_anexo, nome_do_anexo
from nucleo.database import TFilter

_SO_DELA = (
    SystemDocumentUser,
    SystemDocumentBookmark,
    SystemFolderUser,
    SystemFolderBookmark,
    SystemPostComment,
    SystemPostLike,
)
_DO_GRUPO = (SystemDocumentGroup, SystemFolderGroup, SystemPostShareGroup, SystemWikiShareGroup)


def tirar_grupo(id: Any) -> None:
    """O que era só desse grupo volta a ser só do dono."""
    with transacao("communication"):
        for ligacao in _DO_GRUPO:
            onde(ligacao, system_group_id=id).delete()


def tirar_pessoa(id: Any, nome: Any, unidades: str, administrava: bool = False) -> None:
    """Apaga o que é pessoal, passa pastas e documentos para o administrador e deixa o que é dos outros.

    `unidades` são as que a pessoa tinha (`unidades_de`): o que ela compartilhou continua só para elas.
    A mensagem é uma linha só para quem mandou e quem recebeu: some quando os dois saem.
    """
    herdeiro = _herdeiro(id)
    with transacao("communication"):
        for modelo in _SO_DELA:
            onde(modelo, system_user_id=id).delete()
        onde(SystemNotification, system_user_to_id=id).delete()
        onde(SystemNotification, system_user_id=id).update({"system_user_id": None})
        _mensagens(id)
        for publicado in (SystemPost, SystemWikiPage):
            for coluna in ("system_user_id", "updated_by"):
                onde(publicado, **{coluna: id}).update({coluna: None})
        _documentos(id, nome, herdeiro, unidades, administrava)


def _herdeiro(id: Any) -> Any:
    """Quem está excluindo, se administra. Senão, o primeiro administrador ativo."""
    atual = usuario_da_sessao()
    if atual is not None and str(atual) == str(id):
        atual = None
    if atual is not None and administra(atual):
        return atual
    with transacao("permission"):
        administradores = onde("SystemUserGroup", system_group_id=ids_de("admin_groups")).load()
        ids = {ligacao.system_user_id for ligacao in administradores} - {id}
        primeiro = onde(SystemUser, id=ids, active="Y").order_by("id").first()
    return primeiro.id if primeiro else atual


def _mensagens(id: Any) -> None:
    for mensagem in onde(SystemMessage, system_user_to_id=id).load():
        onde(SystemMessageTag, system_message_id=mensagem.id).delete()  # marcador é de quem recebe
    for minha, outra in (("system_user_to_id", "system_user_id"), ("system_user_id", "system_user_to_id")):
        for mensagem in onde(SystemMessage, **{minha: id}).load():
            if mensagem[outra] not in (None, id):
                onde(SystemMessage, id=mensagem.id).update({minha: None})
                continue
            mensagem.delete()
            _anexos(mensagem.attachments)


def _anexos(caminhos: Any) -> None:
    """Os arquivos são os mesmos para todos os que receberam: saem com a última mensagem."""
    if not caminhos or onde(SystemMessage, attachments=caminhos).count():
        return
    for caminho in str(caminhos).split(","):
        if nome_do_anexo(caminho) is not None:  # só o que foi enviado por aqui
            esquecer_anexo(caminho)
            Path(caminho).unlink(missing_ok=True)


def _documentos(id: Any, nome: Any, herdeiro: Any, unidades: str, administrava: bool) -> None:
    """Vão para uma pasta com o nome da pessoa. O que foi compartilhado continua, preso às unidades dela."""
    pastas, documentos = (onde(modelo, system_user_id=id) for modelo in (SystemFolder, SystemDocument))
    if not pastas.count() and not documentos.count():
        return
    _prender(id, unidades, administrava)
    pasta = SystemFolder.create(
        {"name": _t("Files of ^1", str(nome or id))[:256], "system_user_id": herdeiro, "in_trash": "N"}
    )
    for modelo, mae in ((SystemFolder, "system_folder_parent_id"), (SystemDocument, "system_folder_id")):
        for item in onde(modelo, system_user_id=id).load():
            soltos = item[mae] is None and item.in_trash != "Y"  # o da lixeira vai para a lixeira do herdeiro
            onde(modelo, id=item.id).update(
                {"system_user_id": herdeiro, **({mae: pasta.id} if soltos else {})}
            )


def _prender(id: Any, unidades: str, administrava: bool) -> None:
    """O que já estava preso, de um dono anterior, fica como está.

    Quem administra escolheu a pessoa entre todas as unidades: essa ligação direta continua valendo.
    """
    for modelo, coluna, grupo, pessoa in (
        (SystemDocument, "document_id", SystemDocumentGroup, SystemDocumentUser),
        (SystemFolder, "system_folder_id", SystemFolderGroup, SystemFolderUser),
    ):
        ids = list(onde(modelo, system_user_id=id).get_indexed_array("id"))
        for ligacao in (grupo,) if administrava else (grupo, pessoa):
            soltas = onde(ligacao, **{coluna: ids})
            soltas.add_filter(TFilter("system_unit_ids", "IS", None))
            soltas.update({"system_unit_ids": unidades})
