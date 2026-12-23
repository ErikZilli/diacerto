"""Troca e recuperação de senha.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import hashlib
import logging
import secrets
from datetime import timedelta
from urllib.parse import urlencode, urlsplit

from app.lib.util.ApplicationTranslator import _t
from app.lib.util.EmailTemplate import EmailTemplate
from app.lib.util.MailService import MailService
from app.lib.util.segundo_plano import depois
from app.lib.util.senha import SENHAS_PADRAO, conferir
from app.lib.validator.TStrongPasswordValidator import TStrongPasswordValidator
from app.model.admin.SystemPasswordReset import SystemPasswordReset
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserOldPassword import SystemUserOldPassword
from app.model.apoio import onde
from app.service.auth.SystemLoginAttemptService import BloqueadoError, SystemLoginAttemptService
from app.service.log.SystemAuthLogService import AuthEvent, SystemAuthLogService
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.excecoes import BancoError, NaoAutenticadoError, NucleoError, ValidacaoError
from nucleo.core.relogio import agora, agora_texto
from nucleo.database import TTransaction
from nucleo.registry import TSession
from nucleo.validator import TEmailValidator

_log = logging.getLogger("app.auth")
SENHA_PADRAO = "senha_padrao"  # na sessão: entrou com ela, e a casca lembra de trocar
_FORMATO = "%Y-%m-%d %H:%M:%S"


class SystemPasswordService:
    @staticmethod
    def check_new(password1: str, password2: str) -> None:
        """Regras da senha nova que não dependem do usuário."""
        if not password1:
            raise NucleoError(_t("The field ^1 is required", _t("Password")))
        if password1 != password2:
            raise NucleoError(_t("The passwords do not match"))
        if password1 in SENHAS_PADRAO:
            raise NucleoError(_t("This is a default password. Choose another one"))
        geral = AdiantiApplicationConfig.get().get("general", {})
        if str(geral.get("validate_strong_pass", "1")) == "1":
            TStrongPasswordValidator().validate(_t("Password"), password1)

    @staticmethod
    def set_password(user: SystemUser, password: str) -> None:
        """Grava na transação atual. As sessões abertas com a senha antiga caem (ver check_session) e os
        links de recuperação que ainda valiam deixam de valer."""
        SystemUserOldPassword.validate(user.id, password)
        SystemUserOldPassword.register(user.id, password)
        user.password = SystemUser.password_hash(password)
        user.store()
        _anular_links(user.id)
        SystemAuthLogService.register(AuthEvent.PASSWORD_CHANGED, user.id)

    @classmethod
    def change(cls, current: str, password1: str, password2: str) -> None:
        """Troca pela própria pessoa, já dentro do sistema. As outras sessões dela caem."""
        from app.service.auth.ApplicationAuthenticationService import marca_da_senha

        if not TSession.get_value("logged"):
            raise NaoAutenticadoError(_t("Your session has expired"))
        cls.check_new(password1, password2)
        login = str(TSession.get_value("login"))
        SystemLoginAttemptService.register("troca", login)
        with TTransaction.open("permission"):
            usuario = SystemUser.authenticate(login, current)
            cls.set_password(usuario, password1)
        TSession.set_value("password_mark", marca_da_senha(usuario))
        TSession.del_value(SENHA_PADRAO)
        SystemLoginAttemptService.clear("troca", login)

    # --- senha padrão --------------------------------------------------------------------------------

    @staticmethod
    def is_default(password: str) -> bool:
        """É a senha com que o sistema nasce? Com `permission.auth_service` a senha não é daqui."""
        externo = AdiantiApplicationConfig.get().get("permission", {}).get("auth_service")
        return password in SENHAS_PADRAO and not externo

    @staticmethod
    def default_allowed() -> bool:
        """Em desenvolvimento (`general.debug`) e na demonstração entra-se com a senha padrão, e a tela só
        lembra. Em produção a primeira entrada manda trocar."""
        geral = AdiantiApplicationConfig.get().get("general", {})
        return AdiantiApplicationConfig.is_debug() or str(geral.get("demo")) == "1"

    @staticmethod
    def default_accounts() -> list[str]:
        """Logins ativos ainda com a senha padrão. Só olha as contas iniciais, mesmo que renomeadas, e quem
        tem o login delas: conferir todas demoraria na partida. Na entrada, `is_default` vale para todos."""
        with TTransaction.open("permission") as conn:
            TTransaction.set_logger(None)
            contas = conn.query(
                "SELECT login, password FROM system_users "
                "WHERE active = 'Y' AND (id <= 2 OR login IN ('admin', 'user')) ORDER BY id"
            ).fetch_all()
        return [c["login"] for c in contas if any(conferir(senha, c["password"]) for senha in SENHAS_PADRAO)]

    @classmethod
    def warn_default_accounts(cls) -> None:
        """Na partida do servidor."""
        try:
            contas = cls.default_accounts()
        except BancoError:  # os bancos ainda não foram criados, ou estão fora do ar
            return
        if contas:
            _log.warning(
                "Ainda com a senha padrão: %s. Entre e troque antes de publicar o sistema", ", ".join(contas)
            )

    # --- recuperação ---------------------------------------------------------------------------------

    @staticmethod
    def reset_enabled() -> bool:
        return str(AdiantiApplicationConfig.get().get("permission", {}).get("reset_password") or "0") == "1"

    @classmethod
    def check_reset_enabled(cls) -> None:
        if not cls.reset_enabled():
            raise NucleoError(_t("The password reset is disabled"))

    @classmethod
    def void_links_if_disabled(cls) -> None:
        """Na partida do servidor: ligar a recuperação de novo não traz de volta os links já enviados."""
        if cls.reset_enabled():
            return
        try:
            with TTransaction.open("permission") as conn:
                conn.prepare("UPDATE system_password_reset SET used_at = ? WHERE used_at IS NULL").execute(
                    [agora_texto()]
                )
        except BancoError:  # os bancos ainda não foram criados, ou estão fora do ar
            _log.warning("Não deu para anular os links de senha. Reinicie o servidor com os bancos no ar")

    @classmethod
    def request_reset(cls, login: str) -> str:
        """Manda o link por e-mail e devolve o texto para a tela.

        O texto é o mesmo para login que existe, que não existe, inativo, sem e-mail ou acima do limite. O
        tempo também: procurar o login e mandar o e-mail ficam para depois da resposta.
        """
        config = AdiantiApplicationConfig.get()
        permissao = config.get("permission", {})
        cls.check_reset_enabled()
        # falta de configuração vale para todos e aparece antes de procurar o login
        base = _endereco_do_sistema()
        MailService.get_sender()
        resposta = _t(
            "If the login exists and has an e-mail, you will receive a link to create a new password"
        )
        try:
            SystemLoginAttemptService.register("recuperar", login)
        except BloqueadoError:
            return resposta
        depois(cls._mandar_link, login, base, max(int(permissao.get("password_reset_minutes") or 60), 1))
        return resposta

    @staticmethod
    def _mandar_link(login: str, base: str, minutos: int) -> None:
        codigo = secrets.token_urlsafe(32)
        with TTransaction.open("permission"):
            usuario = SystemUser.new_from_login(login)
            if usuario is None or usuario.active != "Y" or not _email_valido(usuario.email):
                _log.info("Recuperação de senha pedida para um login sem envio possível")
                return
        # Gravar em outra transação: no SQLite, quem já leu não espera a vez, e o link se perderia
        with TTransaction.open("permission"):
            # o pedido novo não anula os anteriores: um estranho cancelaria o link da pessoa
            SystemPasswordReset.create(
                {
                    "system_user_id": usuario.id,
                    "token_hash": _hash(codigo),
                    "created_at": agora_texto(),
                    "expires_at": (agora() + timedelta(minutes=minutos)).strftime(_FORMATO),
                }
            )
        consulta = urlencode({"class": "SystemPasswordResetForm", "method": "on_load", "token": codigo})
        texto = _t(
            "Hello, ^1. To create a new password, open the link below. It works only once and expires in ^2 "
            "minutes. If you did not ask for it, ignore this message",
            usuario.name,
            minutos,
        )
        assunto = _t("Reset password")
        corpo = EmailTemplate.render(
            "system/admin/reset_password.html", assunto, {"content": texto, "link": f"{base}/?{consulta}"}
        )
        MailService.send([usuario.email], assunto, corpo, "html", secret=codigo)

    @classmethod
    def reset(cls, token: str, password1: str, password2: str) -> None:
        """Troca a senha pelo link. Se a senha for recusada, o link continua valendo."""
        cls.check_reset_enabled()
        cls.check_new(password1, password2)
        with TTransaction.open("permission") as conn:
            # uma instrução só: dois pedidos juntos não usam o mesmo link
            usado = conn.prepare(
                "UPDATE system_password_reset SET used_at = ? "
                "WHERE token_hash = ? AND used_at IS NULL AND expires_at > ?"
            ).execute([agora_texto(), _hash(token), agora_texto()])
            pedido = onde(SystemPasswordReset, token_hash=_hash(token)).first()
            usuario = SystemUser.find(pedido.system_user_id) if usado.row_count == 1 and pedido else None
            if usuario is None or usuario.active != "Y":
                raise NucleoError(_t("This link is invalid or has expired"))
            cls.set_password(usuario, password1)
        SystemLoginAttemptService.unlock("entrada", str(usuario.login))


def _hash(codigo: str) -> str:
    return hashlib.sha256(str(codigo).encode()).hexdigest()


def _anular_links(user_id: int) -> None:
    conn = TTransaction.get()
    assert conn is not None
    conn.prepare(
        "UPDATE system_password_reset SET used_at = ? WHERE system_user_id = ? AND used_at IS NULL"
    ).execute([agora_texto(), user_id])


def _email_valido(email: str | None) -> bool:
    try:
        TEmailValidator().validate("E-mail", email or "-")
        return True
    except ValidacaoError:
        return False


def _endereco_do_sistema() -> str:
    """Só da configuração: o cabeçalho Host é de quem chama, e um link de senha iria para o site dele."""
    url = str(AdiantiApplicationConfig.get().get("general", {}).get("url") or "").rstrip("/")
    if urlsplit(url).scheme not in ("http", "https") or not urlsplit(url).hostname:
        raise NucleoError(_t("The system address is not configured (general.url)"))
    return url
