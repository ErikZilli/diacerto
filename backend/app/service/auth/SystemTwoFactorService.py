"""Segundo fator por aplicativo autenticador (TOTP).

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from app.lib.util import totp
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import usuario_da_sessao
from app.service.auth.SystemLoginAttemptService import SystemLoginAttemptService
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.excecoes import NaoAutenticadoError, NucleoError
from nucleo.core.relogio import agora
from nucleo.database import TTransaction
from nucleo.registry import TSession

_PENDENTE = "otp_pendente"


class SystemTwoFactorService:
    @staticmethod
    def verify(user: SystemUser, code: str) -> None:
        """Confere o código. Cada código só entra uma vez, e as tentativas são contadas."""
        SystemLoginAttemptService.register("2fa", str(user.id))
        passo = totp.passo_do_codigo(str(user.otp_secret or ""), code, agora().timestamp())
        with TTransaction.open("permission") as conn:
            aceito = passo is not None and (
                conn.prepare(
                    "UPDATE system_users SET otp_last_step = ? "
                    "WHERE id = ? AND (otp_last_step IS NULL OR otp_last_step < ?)"
                )
                .execute([passo, user.id, passo])
                .row_count
                == 1
            )
        if not aceito:
            raise NucleoError(_t("Invalid authentication code"))
        SystemLoginAttemptService.clear("2fa", str(user.id))

    @staticmethod
    def begin() -> dict[str, str]:
        """Segredo novo e o conteúdo do QR code. Só passa a valer em `enable`, com um código certo."""
        login = TSession.get_value("login")
        if not TSession.get_value("logged") or not login:
            raise NaoAutenticadoError(_t("Your session has expired"))
        segredo = totp.novo_segredo()
        TSession.set_value(_PENDENTE, segredo)
        geral = AdiantiApplicationConfig.get().get("general", {})
        emissor = str(geral.get("title") or geral.get("application") or "")
        return {"secret": segredo, "uri": totp.endereco(segredo, login, emissor)}

    @classmethod
    def enable(cls, code: str) -> None:
        """O segredo vem da sessão, nunca do formulário."""
        segredo, usuario = TSession.get_value(_PENDENTE), _usuario()
        if not segredo:
            raise NucleoError(_t("Invalid authentication code"))
        if usuario.otp_secret:  # trocar de aparelho passa por desligar, que pede o código do atual
            raise NucleoError(_t("Two factor authentication is already enabled"))
        passo = totp.passo_do_codigo(segredo, code, agora().timestamp())
        if passo is None:
            raise NucleoError(_t("Invalid authentication code"))
        _gravar(usuario.id, segredo, passo)
        TSession.del_value(_PENDENTE)

    @classmethod
    def disable(cls, code: str) -> None:
        usuario = _usuario()
        if usuario.otp_secret:
            cls.verify(usuario, code)
            _gravar(usuario.id, None, None)


def _usuario() -> SystemUser:
    if not TSession.get_value("logged"):
        raise NaoAutenticadoError(_t("Your session has expired"))
    with TTransaction.open("permission"):
        return SystemUser(usuario_da_sessao())


def _gravar(id: int, segredo: str | None, passo: int | None) -> None:
    with TTransaction.open("permission"):
        usuario = SystemUser(id)
        usuario.otp_secret, usuario.otp_last_step = segredo, passo
        usuario.store()
