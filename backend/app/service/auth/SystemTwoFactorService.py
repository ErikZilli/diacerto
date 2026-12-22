"""Segundo fator por aplicativo autenticador (TOTP).

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import logging

from app.lib.util import cifra, totp
from app.lib.util.ApplicationTranslator import _t
from app.lib.util.MailService import MailService
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import usuario_da_sessao
from app.service.auth.SystemLoginAttemptService import SystemLoginAttemptService
from app.service.log.SystemAuthLogService import AuthEvent, SystemAuthLogService
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.excecoes import NaoAutenticadoError, NucleoError
from nucleo.core.relogio import agora
from nucleo.database import TTransaction
from nucleo.registry import TSession

_PENDENTE = "otp_pendente"
_log = logging.getLogger("app.auth")


class SystemTwoFactorService:
    @staticmethod
    def verify(user: SystemUser, code: str) -> None:
        """Confere o código. Cada código só entra uma vez, e as tentativas são contadas."""
        SystemLoginAttemptService.register("2fa", str(user.id))
        segredo = cifra.decifrar(str(user.otp_secret or ""), contexto(user.id))
        passo = totp.passo_do_codigo(segredo, code, agora().timestamp())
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
    def begin(password: str) -> dict[str, str]:
        """Segredo novo e o conteúdo do QR code. Só passa a valer em `enable`, com um código certo.

        Pede a senha atual: quem achou a tela aberta não pode ligar o segundo fator e trancar o dono fora.
        """
        from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService

        login = ApplicationAuthenticationService.confirm_password(password).login
        segredo = totp.novo_segredo()
        TSession.set_value(_PENDENTE, cifra.cifrar(segredo, contexto(usuario_da_sessao())))
        geral = AdiantiApplicationConfig.get().get("general", {})
        emissor = str(geral.get("title") or geral.get("application") or "")
        return {"secret": segredo, "uri": totp.endereco(segredo, login, emissor)}

    @classmethod
    def enable(cls, code: str) -> None:
        """O segredo vem da sessão, nunca do formulário. As outras sessões da pessoa caem."""
        cifrado, usuario = TSession.get_value(_PENDENTE), _usuario()
        if not cifrado:
            raise NucleoError(_t("Invalid authentication code"))
        if usuario.otp_secret:  # trocar de aparelho passa por desligar, que pede o código do atual
            raise NucleoError(_t("Two factor authentication is already enabled"))
        segredo = cifra.decifrar(cifrado, contexto(usuario.id))
        passo = totp.passo_do_codigo(segredo, code, agora().timestamp())
        if passo is None:
            raise NucleoError(_t("Invalid authentication code"))
        _gravar(usuario.id, cifrado, passo)
        TSession.del_value(_PENDENTE)
        _avisar(usuario, "Two factor authentication was turned on in your account at ^1")

    @classmethod
    def disable(cls, code: str) -> None:
        """As outras sessões da pessoa caem."""
        usuario = _usuario()
        if usuario.otp_secret:
            cls.verify(usuario, code)
            _gravar(usuario.id, None, None)
            _avisar(usuario, "Two factor authentication was turned off in your account at ^1")

    @staticmethod
    def encrypt_stored() -> int:
        """Cifra os segredos gravados em texto por versões antigas. Usa a transação atual."""
        conn = TTransaction.get()
        assert conn is not None
        em_texto = [
            (linha["id"], linha["otp_secret"])
            for linha in conn.query("SELECT id, otp_secret FROM system_users WHERE otp_secret <> ''")
            if not cifra.esta_cifrado(linha["otp_secret"])
        ]
        troca = conn.prepare("UPDATE system_users SET otp_secret = ? WHERE id = ? AND otp_secret = ?")
        for id, segredo in em_texto:
            troca.execute([cifra.cifrar(segredo, contexto(id)), id, segredo])
        return len(em_texto)


def contexto(id: object) -> str:
    return f"system_users.otp_secret:{id}"


def _usuario() -> SystemUser:
    if not TSession.get_value("logged"):
        raise NaoAutenticadoError(_t("Your session has expired"))
    with TTransaction.open("permission"):
        return SystemUser(usuario_da_sessao())


def _gravar(id: int, segredo: str | None, passo: int | None) -> None:
    from app.service.auth.ApplicationAuthenticationService import marca_da_senha

    with TTransaction.open("permission"):
        usuario = SystemUser(id)
        usuario.otp_secret, usuario.otp_last_step = segredo, passo
        usuario.store()
        SystemAuthLogService.register(AuthEvent.TWO_FACTOR_ON if segredo else AuthEvent.TWO_FACTOR_OFF, id)
    TSession.set_value("password_mark", marca_da_senha(usuario))


def _avisar(usuario: SystemUser, texto: str) -> None:
    """A mudança já valeu: falta de remetente ou e-mail inválido não pode virar erro na tela."""
    if not usuario.email:
        return
    geral = AdiantiApplicationConfig.get().get("general", {})
    aviso = _t("If it was not you, change your password and contact technical support")
    try:
        MailService.send(
            [usuario.email], _t("Account security"), f"{_t(texto, geral.get('title') or '')}. {aviso}"
        )
    except NucleoError as erro:
        _log.warning("Aviso do segundo fator não enviado: %s", erro)
