"""Caixa de mensagens, com pastas e marcadores.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.control.communication.messages.pastas import coluna_das_pastas, criterio_da_pasta
from app.control.communication.pecas import duas_colunas, so_texto
from app.control.lista import ListaDoTemplate
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import data_e_hora
from nucleo.control import TAction
from nucleo.core.excecoes import PermissaoNegadaError
from nucleo.core.permissao import abre_por_link
from nucleo.registry import TSession
from nucleo.widget.base import TElement
from nucleo.widget.form import TEntry
from nucleo.widget.util import TActionLink, TImage

_PASTA = "SystemMessageList_pasta"


class SystemMessageList(ListaDoTemplate):
    _busca_rapida = "subject"

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar("communication", "SystemMessage", _t("Messages"), "id", "desc")
        self._filtro(_t("Subject"), TEntry("subject"))
        self._filtro(_t("Message"), TEntry("message"))
        self._coluna("system_user_id", _t("User"), "left", 160, ordena=False, transformador=self._pessoa)
        self._coluna("subject", _t("Message"), ordena=False, transformador=self._resumo)
        self._coluna("dt_message", _t("Date"), "center", 150, some_em=500, transformador=data_e_hora)
        self._acao(_t("Open"), ["SystemMessageFormView", "on_view"], "far:envelope-open blue")
        self._montar()
        painel = self.get_children()[-1]
        self.clear_children()
        self._lateral = TElement("div")
        self.add(duas_colunas(self._lateral, painel))
        self._abrir(*(TSession.get_value(_PASTA) or ("inbox", None)))

    def _abrir(self, pasta: str, marcador: str | None = None) -> None:
        TSession.set_value(_PASTA, [pasta, marcador])
        self.set_criteria(criterio_da_pasta(pasta, marcador))
        self._lateral.clear_children()
        self._lateral.add(coluna_das_pastas(pasta, marcador))

    @staticmethod
    def _destaque(mensagem: Any, texto: Any) -> TElement:
        return TElement.tag("span" if mensagem.viewed == "Y" else "b", texto)

    def _pessoa(self, valor: Any, mensagem: Any) -> TElement:
        pessoa = mensagem.get_user_mixed()
        return self._destaque(mensagem, str(pessoa.name) if pessoa else _t("Removed user"))

    def _resumo(self, assunto: Any, mensagem: Any) -> TElement:
        abrir = TActionLink(
            str(assunto or ""), TAction(["SystemMessageFormView", "on_view"], {"id": mensagem.id})
        )
        caixa = TElement.tag("div", self._destaque(mensagem, abrir), {"class": "resumo"})
        if mensagem.attachments:
            caixa.add(TImage("fas:paperclip"))
        caixa.add(TElement.tag("small", so_texto(mensagem.message, 140)))
        return caixa

    # --- pastas ---

    @abre_por_link
    def filter_inbox(self, param: Any = None) -> None:
        self._filtrar("inbox", param)

    @abre_por_link
    def filter_sent(self, param: Any = None) -> None:
        self._filtrar("sent", param)

    @abre_por_link
    def filter_archived(self, param: Any = None) -> None:
        self._filtrar("archived", param)

    @abre_por_link
    def filter_trash(self, param: Any = None) -> None:
        self._filtrar("trash", param)

    @abre_por_link
    def filter_tag(self, param: Any) -> None:
        self._filtrar("tag", param, str((param or {}).get("tag") or ""))

    def _filtrar(self, pasta: str, param: Any, marcador: str | None = None) -> None:
        self._abrir(pasta, marcador)
        self.on_reload(param)

    # --- excluir de vez não existe: a mensagem também é de quem enviou ---

    def on_delete(self, param: Any = None) -> None:
        raise PermissaoNegadaError(_t("Permission denied"))

    def delete(self, param: Any = None) -> None:
        raise PermissaoNegadaError(_t("Permission denied"))

    def on_delete_collection(self, param: Any = None) -> None:
        raise PermissaoNegadaError(_t("Permission denied"))

    def delete_collection(self, param: Any = None) -> None:
        raise PermissaoNegadaError(_t("Permission denied"))
