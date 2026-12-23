"""Um aviso, e o botão que leva ao que ele pede.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import parse_qsl

from app.lib.control.communication.pecas import ficha
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import codigo_do_pedido, data_e_hora, onde, usuario_da_sessao
from app.model.communication.SystemNotification import SystemNotification
from nucleo.control import TAction, TWindow
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.excecoes import NaoEncontradoError
from nucleo.database import TTransaction
from nucleo.widget.base import TElement, TScript
from nucleo.widget.form import TButton


class SystemNotificationFormView(TWindow):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_size(600, None)
        self.set_min_width(0.9, 600)
        self.set_title(_t("Notification"))

    def on_view(self, param: Any) -> None:
        with TTransaction.open("communication"):
            aviso = _meu(param)
        caixa = TElement.tag("div", None, {"class": "aviso-aberto"})
        caixa.add(
            ficha(
                (_t("Date"), data_e_hora(aviso.dt_message)),
                (_t("Subject"), aviso.subject),
                (_t("Message"), aviso.message),
            )
        )
        if aviso.checked == "N":
            botao = TButton("abrir")
            botao.set_action(
                TAction([self, "on_execute_action"], {"id": aviso.id, "static": "1"}),
                aviso.action_label or _t("Mark as read"),
            )
            botao.set_image(aviso.get_icon_ok() or "fas:check")
            botao.add_style_class("btn-primary")
            caixa.add(botao)
        self.add(caixa)

    @staticmethod
    def on_execute_action(param: Any) -> None:
        """Marca como lido e abre a tela do aviso. Sem tela, fecha a janela ou refaz a lista de avisos."""
        with TTransaction.open("communication"):
            aviso = _meu(param)
            aviso.checked = "Y"
            aviso.store()
        TScript.create("reload_shell")
        destino = dict(parse_qsl(str(aviso.action_url or "").rpartition("?")[2]))
        classe = destino.pop("class", None)
        if classe:
            TWindow.close_window()
            AdiantiCoreApplication.load_page(classe, destino.pop("method", None), destino)
        elif param.get("na_lista"):
            AdiantiCoreApplication.load_page("SystemNotificationList", "on_reload")
        else:
            TWindow.close_window()


def _meu(param: Any) -> SystemNotification:
    """Aviso de outra pessoa responde o mesmo que um que não existe."""
    aviso: SystemNotification | None = onde(
        SystemNotification, id=codigo_do_pedido(param), system_user_to_id=usuario_da_sessao()
    ).first()
    if aviso is None:
        raise NaoEncontradoError(_t("Record not found"))
    return aviso
