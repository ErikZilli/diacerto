"""Troca de e-mail de um usuário. É por ele que se recupera a senha, então a troca é registrada e avisada."""

from __future__ import annotations

import logging

from app.lib.util.ApplicationTranslator import _t
from app.lib.util.MailService import MailService
from app.model.admin.SystemUser import SystemUser
from app.service.log.SystemAuthLogService import AuthEvent, SystemAuthLogService
from nucleo.core.excecoes import NucleoError

_log = logging.getLogger("app.auth")


class SystemEmailService:
    @staticmethod
    def check(user: SystemUser, email: str | None) -> None:
        """Um e-mail é de uma pessoa só, com maiúscula ou não."""
        dono = SystemUser.new_from_email(email, False) if email else None
        if dono is not None and dono.id != user.id:
            raise NucleoError(_t("An user with this e-mail is already registered"))

    @staticmethod
    def register_change(user: SystemUser, old: str | None) -> None:
        """Chame depois de gravar. O aviso vai para o endereço antigo e não diz qual é o novo."""
        SystemAuthLogService.register(AuthEvent.EMAIL_CHANGED, user.id)
        if not old:
            return
        texto = _t(
            "Hello, ^1. The e-mail of your account was changed, and this address no longer receives its "
            "messages. If you did not ask for it, talk to the system administrator",
            user.name,
        )
        try:
            MailService.send([old], _t("Your e-mail was changed"), texto)
        except NucleoError:  # sem remetente configurado a troca vale, e o registro já ficou
            _log.warning("Troca de e-mail do usuário %s sem aviso: o envio não está configurado", user.id)
