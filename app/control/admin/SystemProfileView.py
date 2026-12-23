"""Os dados da própria pessoa, só para ler.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.usuarios import EXTRAS, com_extras
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import usuario_da_sessao
from app.service.system.SystemPhotoService import SystemPhotoService
from nucleo.control import TAction, TPage
from nucleo.core.permissao import abre_por_link
from nucleo.database import TTransaction
from nucleo.widget.form import TLabel
from nucleo.wrapper import BootstrapFormBuilder


class SystemProfileView(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Profile"))
        self.set_target_container("adianti_right_panel")
        with TTransaction.open("permission"):
            usuario = SystemUser(usuario_da_sessao())
            campos = [
                (_t("Name"), usuario["name"]),
                (_t("Login name"), usuario.login),
                (_t("Email"), usuario.email),
                *[(_t(rotulo), usuario[nome]) for nome, rotulo in EXTRAS if com_extras()],
                (_t("Groups"), usuario.get_system_user_group_names().replace(",", ", ")),
                (_t("Front page"), usuario.get_frontpage_name()),
                (_t("Two factor authentication"), _t("On") if usuario.otp_secret else _t("Off")),
            ]
        ficha = BootstrapFormBuilder("form_profile_view")
        ficha.add_content([SystemPhotoService.get_image(usuario.id, "grande")])
        for rotulo, valor in campos:
            ficha.add_fields([TLabel(rotulo)], [TLabel(str(valor or "-"))])
        ficha.add_action_link(_t("Edit"), TAction(["SystemProfileForm", "on_edit"]), "far:edit")
        ficha.add_action_link(
            _t("Two factor authentication"), TAction(["SystemProfile2FAForm", "on_load"]), "fas:shield-halved"
        )
        self.add(ficha)

    @abre_por_link
    def on_load(self, param: Any = None) -> None:
        """Só abre a tela."""
