"""Entrada no sistema, em etapas, e as variáveis da sessão.

A senha é conferida uma vez, e o que falta fica guardado na sessão do servidor. A origem devolve a senha para
o navegador dentro do botão da etapa seguinte. A pessoa só fica `logged` depois da última etapa.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import hashlib
from datetime import timedelta
from enum import StrEnum
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemPreference import SystemPreference
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserOldPassword import SystemUserOldPassword
from app.model.apoio import transacao
from app.service.auth.SystemLoginAttemptService import SystemLoginAttemptService
from app.service.auth.SystemPasswordService import SystemPasswordService
from app.service.auth.SystemTwoFactorService import SystemTwoFactorService
from app.service.log.SystemAccessLogService import SystemAccessLogService
from app.service.log.SystemAccessNotificationLogService import SystemAccessNotificationLogService
from app.service.system.SystemHookService import SystemHookService
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.core.contexto import estado_requisicao, requisicao_atual
from nucleo.core.excecoes import NaoAutenticadoError, NucleoError, PermissaoNegadaError
from nucleo.core.permissao import classe_publica, permissao_da_sessao
from nucleo.core.relogio import agora, agora_texto
from nucleo.database import TTransaction
from nucleo.registry import TSession

_PENDENTE = "login_pendente"
_PRAZO = timedelta(minutes=10)  # entre a senha e a última etapa
_conferida = estado_requisicao("app_sessao_conferida")


class LoginStep(StrEnum):
    """O que falta para entrar."""

    TWO_FACTOR = "two_factor"  # confirm_code(codigo)
    TERMS = "terms"  # get_terms() e accept_terms()
    RENEW_PASSWORD = "renew_password"  # renew_password(senha, repetida)
    UNIT = "unit"  # get_unit_options() e choose_unit(id)
    DONE = "done"


class ApplicationAuthenticationService:
    # --- etapas da entrada ---------------------------------------------------------------------------

    @classmethod
    def login(cls, login: str, password: str, unit_id: Any = None, lang_id: str | None = None) -> LoginStep:
        """Confere a senha e devolve a próxima etapa. `LoginStep.DONE`: já entrou."""
        TSession.free_session()
        usuario = cls.authenticate(login, password, False)
        pendente = {
            "userid": usuario.id,
            "marca": marca_da_senha(usuario),
            "vence": (agora() + _PRAZO).timestamp(),
            "unit_id": unit_id or None,
            "lang_id": lang_id,
            "codigo": False,
        }
        return cls._avancar(pendente)

    @classmethod
    def confirm_code(cls, code: str) -> LoginStep:
        pendente, usuario = cls._pendente()
        if usuario.otp_secret:
            SystemTwoFactorService.verify(usuario, code)
        return cls._avancar({**pendente, "codigo": True})

    @classmethod
    def get_terms(cls) -> str:
        with transacao("permission"):
            return str(SystemPreference.get_preference("term_policy") or "")

    @classmethod
    def accept_terms(cls) -> LoginStep:
        pendente, _ = cls._pendente(LoginStep.TERMS)
        requisicao = requisicao_atual()
        with TTransaction.open("permission"):
            usuario = SystemUser(pendente["userid"])
            usuario.accepted_term_policy = "Y"
            usuario.accepted_term_policy_at = agora_texto()
            # a origem guarda todo o $_SERVER, com os cookies
            usuario.accepted_term_policy_data = (
                f"ip={requisicao.ip} user_agent={requisicao.headers.get('User-Agent', '')[:500]}"
            )
            usuario.store()
        return cls._avancar(pendente)

    @classmethod
    def renew_password(cls, password1: str, password2: str) -> LoginStep:
        """Senha vencida. Trocou, segue para a próxima etapa."""
        pendente, _ = cls._pendente(LoginStep.RENEW_PASSWORD)
        SystemPasswordService.check_new(password1, password2)
        with TTransaction.open("permission"):
            usuario = SystemUser(pendente["userid"])
            SystemPasswordService.set_password(usuario, password1)
        return cls._avancar({**pendente, "marca": marca_da_senha(usuario)})

    @classmethod
    def get_unit_options(cls) -> dict[int, str]:
        """Unidades para escolher. Só depois da senha: a origem mostra as de qualquer login digitado."""
        _, usuario = cls._pendente(LoginStep.UNIT)
        with transacao("permission"):
            return {unidade.id: unidade.name for unidade in usuario.get_system_user_units()}

    @classmethod
    def choose_unit(cls, unit_id: Any) -> LoginStep:
        pendente, _ = cls._pendente(LoginStep.UNIT)
        return cls._avancar({**pendente, "unit_id": unit_id})

    @classmethod
    def logout(cls) -> None:
        if TSession.get_value("logged"):
            SystemHookService.on_before_logout()
            SystemAccessLogService.register_logout()
        TSession.free_session()
        TSession.regenerate()

    @classmethod
    def _pendente(cls, etapa: LoginStep | None = None) -> tuple[dict[str, Any], SystemUser]:
        """A entrada em andamento. Com `etapa`, exige que seja essa a vez: ninguém pula o segundo fator."""
        pendente = TSession.get_value(_PENDENTE)
        if pendente and agora().timestamp() <= pendente["vence"]:
            with transacao("permission"):
                usuario = SystemUser.find(pendente["userid"])
                if (
                    usuario is not None
                    and usuario.active == "Y"
                    and marca_da_senha(usuario) == pendente["marca"]
                    and etapa in (None, cls._falta(usuario, pendente))
                ):
                    return pendente, usuario
        TSession.del_value(_PENDENTE)
        raise NaoAutenticadoError(_t("Your session has expired"))

    @classmethod
    def _falta(cls, usuario: SystemUser, pendente: dict[str, Any]) -> LoginStep:
        if usuario.otp_secret and not pendente["codigo"]:
            return LoginStep.TWO_FACTOR
        exige_termos = _geral("require_terms") == "1" and SystemPreference.get_preference("term_policy")
        if exige_termos and usuario.accepted_term_policy != "Y":
            return LoginStep.TERMS
        if SystemUserOldPassword.need_renewal(usuario.id):
            return LoginStep.RENEW_PASSWORD
        if _geral("multiunit") == "1" and not pendente["unit_id"]:
            if len(usuario.get_system_user_unit_ids()) > 1:
                return LoginStep.UNIT
        return LoginStep.DONE

    @classmethod
    def _avancar(cls, pendente: dict[str, Any]) -> LoginStep:
        TSession.set_value(_PENDENTE, pendente)
        with TTransaction.open("permission"):
            _, usuario = cls._pendente()
            falta = cls._falta(usuario, pendente)
            if falta is not LoginStep.DONE:
                return falta
            try:
                # outro código de sessão e nada do que havia antes: ninguém entra em uma sessão preparada
                TSession.free_session()
                TSession.regenerate()
                cls.load_session_vars(usuario)
                cls.set_unit(pendente["unit_id"])
                cls.set_lang(pendente["lang_id"])
            except Exception:
                TSession.free_session()
                raise
        try:
            SystemHookService.on_after_login()
            SystemAccessLogService.register_login()
            SystemAccessNotificationLogService.register_login()
        except Exception:
            TSession.free_session()  # sem o registro do acesso ninguém entra
            raise
        return LoginStep.DONE

    # --- peças da origem -----------------------------------------------------------------------------

    @classmethod
    def authenticate(cls, login: str, password: str, load_session_vars: bool = True) -> SystemUser:
        """Confere login e senha, contando as tentativas. Não passa pelas outras etapas: para entrar pela
        tela use `login`. `permission.auth_service` troca quem confere a senha (LDAP, por exemplo)."""
        login, password = str(login or ""), str(password or "")
        SystemLoginAttemptService.register("entrada", login)
        nome = AdiantiApplicationConfig.get().get("permission", {}).get("auth_service")
        with TTransaction.open("permission"):
            if nome:
                servico: Any = AdiantiApplicationLoader.autoload(nome)
                if servico is None:
                    raise NucleoError(_t("Class ^1 not found", nome))
                servico.authenticate(login, password)
                usuario = SystemUser.validate(login)
            else:
                usuario = SystemUser.authenticate(login, password)
            if load_session_vars:
                cls.load_session_vars(usuario)
        SystemLoginAttemptService.clear("entrada", login)
        return usuario

    @classmethod
    def load_session_vars(cls, user: SystemUser, open_transaction: bool = False) -> None:
        """Marca a pessoa como dentro do sistema, com os programas e métodos dela."""
        if open_transaction:
            with transacao("permission"):
                return cls.load_session_vars(user)
        cls.load_mini_session_vars(user)
        for nome, valor in {
            "logged": True,
            "usergroupids": user.get_system_user_group_ids(),
            "userunitids": user.get_system_user_unit_ids(),
            "userroleids": user.get_system_user_role_ids(),
            "userroles": user.get_system_user_role_codes(),
            "programs": {**user.get_programs(), "LoginForm": True},
            "methods": user.get_methods(),
            "password_mark": marca_da_senha(user),
        }.items():
            TSession.set_value(nome, valor)
        conn = TTransaction.get()
        assert conn is not None
        conn.prepare("UPDATE system_users SET session_hash = ? WHERE id = ?").execute([_sessao(), user.id])

    @classmethod
    def load_mini_session_vars(cls, user: SystemUser, open_transaction: bool = False) -> None:
        """Só a identificação, sem marcar como dentro do sistema."""
        if open_transaction:
            with transacao("permission"):
                return cls.load_mini_session_vars(user)
        TSession.set_value("login", user.login)
        TSession.set_value("userid", user.id)
        TSession.set_value("username", user["name"])
        TSession.set_value("usermail", user.email)
        TSession.set_value("usercustomcode", user.custom_code)
        if user.unit:
            cls.load_unit_mini_session_vars(user.unit)

    @staticmethod
    def load_unit_mini_session_vars(unit: SystemUnit) -> None:
        TSession.set_value("userunitid", unit.id)
        TSession.set_value("userunitname", unit["name"])
        TSession.set_value("userunitcustomcode", unit.custom_code)

    @classmethod
    def set_unit(cls, unit_id: Any) -> None:
        """Troca a unidade da sessão. Sem `unit_id`, quem tem uma unidade só fica nela."""
        if _geral("multiunit") != "1":
            return
        with transacao("permission"):
            usuario = SystemUser(TSession.get_value("userid"))
            permitidas = {str(id): id for id in usuario.get_system_user_unit_ids()}
            if not unit_id:
                if len(permitidas) != 1:
                    return
                [unit_id] = permitidas
            if str(unit_id) not in permitidas:
                raise PermissaoNegadaError(_t("Unauthorized access to that unit"))
            unidade = SystemUnit(permitidas[str(unit_id)])
            cls.load_unit_mini_session_vars(unidade)
            if _geral("multi_database") == "1":
                TSession.set_value("unit_database", unidade.connection_name)

    @staticmethod
    def set_lang(lang_id: str | None) -> None:
        opcoes = AdiantiApplicationConfig.get().get("general", {}).get("lang_options") or {}
        if _geral("multi_lang") == "1" and lang_id in opcoes:
            TSession.set_value("user_language", lang_id)

    # --- a cada requisição ---------------------------------------------------------------------------

    @classmethod
    def check_action(cls, class_name: str, method: str = "") -> bool:
        """Regra do engine: `AdiantiCoreApplication.set_action_verification(...check_action)`."""
        if not classe_publica(class_name):
            cls.check_session()
        return permissao_da_sessao(class_name, method)

    @classmethod
    def check_session(cls) -> bool:
        """Derruba a sessão de quem foi desativado, trocou a senha em outro lugar ou, com
        `concurrent_sessions = "0"`, entrou de novo em outro aparelho. Consulta o banco uma vez por
        requisição."""
        if not TSession.get_value("logged"):
            return False
        if _conferida.get():
            return True
        with transacao("permission"):
            usuario = SystemUser.find(TSession.get_value("userid"))
        valida = (
            usuario is not None
            and usuario.active == "Y"
            and marca_da_senha(usuario) == TSession.get_value("password_mark")
            and (_geral("concurrent_sessions", "1") == "1" or usuario.session_hash == _sessao())
        )
        if valida:
            _conferida.set(True)
        else:
            SystemAccessLogService.register_logout()
            TSession.free_session()
        return valida


def marca_da_senha(usuario: SystemUser) -> str:
    """Muda quando a senha muda. É o hash do hash: a sessão não guarda nada que sirva para atacar a senha."""
    return hashlib.sha256(str(usuario.password or "").encode()).hexdigest()


def _sessao() -> str:
    return hashlib.sha256(TSession.get_id().encode()).hexdigest()


def _geral(nome: str, padrao: str = "0") -> str:
    return str(AdiantiApplicationConfig.get().get("general", {}).get(nome) or padrao)
