"""Entrada no sistema, em etapas, e as variáveis da sessão.

A senha é conferida uma vez, e o que falta fica guardado na sessão do servidor. A origem devolve a senha para
o navegador dentro do botão da etapa seguinte. A pessoa só fica `logged` depois da última etapa.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemPermission import DE_QUEM_ENTROU
from app.model.admin.SystemPreference import SystemPreference
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserOldPassword import SystemUserOldPassword
from app.model.apoio import transacao
from app.service.auth.SystemLoginAttemptService import SystemLoginAttemptService
from app.service.auth.SystemPasswordService import SENHA_PADRAO, SystemPasswordService
from app.service.auth.SystemRestTokenService import SystemRestTokenService
from app.service.auth.SystemTwoFactorService import SystemTwoFactorService
from app.service.auth.SystemUnitManagerService import SystemUnitManagerService
from app.service.log.acesso import PERSONIFICACAO
from app.service.log.SystemAccessLogService import SystemAccessLogService
from app.service.log.SystemAccessNotificationLogService import SystemAccessNotificationLogService
from app.service.system.SystemHookService import SystemHookService
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.core.contexto import estado_requisicao, requisicao_atual
from nucleo.core.excecoes import (
    BancoError,
    MuitosPedidosError,
    NaoAutenticadoError,
    NucleoError,
    PermissaoNegadaError,
)
from nucleo.core.permissao import classe_publica, permissao_da_sessao
from nucleo.core.relogio import agora, agora_texto
from nucleo.database import TTransaction
from nucleo.registry import TSession

_PENDENTE = "login_pendente"
_PRAZO = timedelta(minutes=10)  # entre a senha e a última etapa
TOKEN_DO_REST = "rest_token"  # na sessão do pedido: qual código foi usado
_conferida = estado_requisicao("app_sessao_conferida")


class LoginStep(StrEnum):
    """O que falta para entrar, na ordem."""

    UNIT = "unit"  # get_unit_options(), e login() de novo com a unidade
    TWO_FACTOR = "two_factor"  # confirm_code(codigo)
    TERMS = "terms"  # get_terms() e accept_terms()
    RENEW_PASSWORD = "renew_password"  # renew_password(senha, repetida)
    DONE = "done"


class ApplicationAuthenticationService:
    # --- etapas da entrada ---------------------------------------------------------------------------

    @classmethod
    def login(cls, login: str, password: str, unit_id: Any = None, lang_id: str | None = None) -> LoginStep:
        """Confere a senha e devolve a próxima etapa. `LoginStep.DONE`: já entrou."""
        TSession.free_session()
        usuario = cls.authenticate(login, password, False)
        # já aqui, e não só no fim: quem plantou um código de sessão não acompanha as etapas seguintes
        TSession.regenerate()
        if _geral("multiunit") == "1" and str(unit_id) not in map(str, cls._unidades(usuario)):
            unit_id = None  # vazia ou de outra pessoa: pede de novo, com a lista dela
        pendente = {
            "userid": usuario.id,
            "marca": marca_da_senha(usuario),
            "vence": (agora() + _PRAZO).timestamp(),
            "unit_id": unit_id or None,
            "lang_id": lang_id,
            "codigo": False,
            "padrao": SystemPasswordService.is_default(password),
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
        """Senha vencida ou padrão. Trocou, segue para a próxima etapa."""
        pendente, _ = cls._pendente(LoginStep.RENEW_PASSWORD)
        SystemPasswordService.check_new(password1, password2)
        with TTransaction.open("permission"):
            usuario = SystemUser(pendente["userid"])
            SystemPasswordService.set_password(usuario, password1)
        return cls._avancar({**pendente, "marca": marca_da_senha(usuario), "padrao": False})

    @staticmethod
    def pending_default_password() -> bool:
        """A troca pedida agora é por causa da senha padrão, e não por ela ter vencido?"""
        return bool((TSession.get_value(_PENDENTE) or {}).get("padrao"))

    @classmethod
    def get_unit_options(cls) -> dict[int, str]:
        """Unidades de quem acertou a senha e não disse a unidade."""
        _, usuario = cls._pendente(LoginStep.UNIT)
        return cls._unidades(usuario)

    @classmethod
    def get_units(cls, login: str, password: str) -> dict[int, str]:
        """Unidades para o formulário de entrada, antes de entrar. A origem mostra as de qualquer login.

        Conta nas tentativas da entrada, não abre a sessão e não explica a recusa: login que não existe, senha
        errada, conta desativada e bloqueio devolvem a mesma lista vazia.
        """
        if _geral("multiunit") != "1" or not login or not password:
            return {}
        try:
            return cls._unidades(cls.authenticate(login, password, False))
        except BancoError:
            raise
        except NucleoError:
            return {}

    @staticmethod
    def _unidades(usuario: SystemUser) -> dict[int, str]:
        with transacao("permission"):
            return {unidade.id: unidade.name for unidade in usuario.get_system_user_units()}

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
        # primeiro, porque é do formulário de entrada: as outras etapas têm tela própria
        if _geral("multiunit") == "1" and not pendente["unit_id"]:
            if len(usuario.get_system_user_unit_ids()) > 1:
                return LoginStep.UNIT
        if usuario.otp_secret and not pendente["codigo"]:
            return LoginStep.TWO_FACTOR
        exige_termos = _geral("require_terms") == "1" and SystemPreference.get_preference("term_policy")
        if exige_termos and usuario.accepted_term_policy != "Y":
            return LoginStep.TERMS
        trocar_padrao = pendente.get("padrao") and not SystemPasswordService.default_allowed()
        if trocar_padrao or SystemUserOldPassword.need_renewal(usuario.id):
            return LoginStep.RENEW_PASSWORD
        return LoginStep.DONE

    @classmethod
    def _avancar(cls, pendente: dict[str, Any]) -> LoginStep:
        TSession.set_value(_PENDENTE, pendente)
        with TTransaction.open("permission") as conn:
            # grava antes de ler: no SQLite, quem lê primeiro perde a vez se outra pessoa estiver entrando
            conn.prepare("UPDATE system_users SET session_hash = session_hash WHERE id = ?").execute(
                [pendente["userid"]]
            )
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
                if pendente.get("padrao"):
                    TSession.set_value(SENHA_PADRAO, True)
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
        return cls._conferir("entrada", str(login or ""), str(password or ""), load_session_vars)

    @classmethod
    def confirm_password(cls, password: str) -> SystemUser:
        """Pede a senha de novo a quem já entrou, antes de uma mudança sensível. Conta as tentativas."""
        login = TSession.get_value("login")
        if not TSession.get_value("logged") or not login:
            raise NaoAutenticadoError(_t("Your session has expired"))
        return cls._conferir("troca", login, str(password or ""), False)

    @classmethod
    def _conferir(cls, tipo: str, login: str, password: str, load_session_vars: bool) -> SystemUser:
        # sair do campo da senha e clicar em entrar conferem o mesmo par: contam uma tentativa só
        conta = tipo != "entrada" or not SystemLoginAttemptService.is_repeated(login, password)
        if conta:
            SystemLoginAttemptService.register(tipo, login)
        try:
            usuario = cls._validar(login, password, load_session_vars)
        except BancoError:
            raise
        except NucleoError:
            if conta and tipo == "entrada":
                SystemLoginAttemptService.remember_refused(login, password)
            raise
        SystemLoginAttemptService.clear(tipo, login, conta)
        return usuario

    @classmethod
    def _validar(cls, login: str, password: str, load_session_vars: bool) -> SystemUser:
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
        return usuario

    @classmethod
    def load_session_vars(cls, user: SystemUser, open_transaction: bool = False) -> None:
        """Marca a pessoa como dentro do sistema, com os programas e métodos dela."""
        if open_transaction:
            with transacao("permission"):
                return cls.load_session_vars(user)
        cls.load_mini_session_vars(user)
        if not TSession.get_value("logged"):  # recarregar as permissões não estica o prazo da sessão
            TSession.set_value("logged_at", agora().timestamp())
        TSession.set_value("logged", True)
        cls._load_permissions(user)
        conn = TTransaction.get()
        assert conn is not None
        conn.prepare("UPDATE system_users SET session_hash = ? WHERE id = ?").execute([_sessao(), user.id])

    @staticmethod
    def _load_permissions(user: SystemUser) -> None:
        """O que a pessoa pode fazer. Usa a transação atual."""
        for nome, valor in {
            "usergroupids": user.get_system_user_group_ids(),
            "userunitids": user.get_system_user_unit_ids(),
            "userroleids": user.get_system_user_role_ids(),
            "userroles": user.get_system_user_role_codes(),
            "programs": {**user.get_programs(), "LoginForm": True, **dict.fromkeys(DE_QUEM_ENTROU, True)},
            "methods": user.get_methods(),
            "password_mark": marca_da_senha(user),
            "permission_mark": marca_das_permissoes(user.id),
        }.items():
            TSession.set_value(nome, valor)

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
        # a principal só vale para quem ainda está nela
        if user.unit and user.unit.id in user.get_system_user_unit_ids():
            cls.load_unit_mini_session_vars(user.unit)
        else:
            for nome in ("userunitid", "userunitname", "userunitcustomcode"):
                TSession.set_value(nome, None)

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

    # --- entrada de outros sistemas (REST) -----------------------------------------------------------

    @classmethod
    def create_token(
        cls, login: str, password: str, code: str = "", unit_id: Any = None
    ) -> tuple[str, datetime]:
        """Confere tudo o que a tela confere e devolve um código de acesso e o prazo dele.

        O que só se resolve na tela (aceitar os termos, trocar a senha vencida ou padrão) é recusado com a
        explicação.
        """
        try:
            usuario = cls.authenticate(login, password, False)
            feito = {"unit_id": unit_id, "padrao": SystemPasswordService.is_default(password)}
            with transacao("permission"):
                falta = cls._falta(usuario, {**feito, "codigo": False})
            if falta is LoginStep.TWO_FACTOR:
                if not code:
                    raise NucleoError(_t("Send the authentication code of the second factor in code"))
                SystemTwoFactorService.verify(usuario, code)
                with transacao("permission"):
                    falta = cls._falta(usuario, {**feito, "codigo": True})
        except (BancoError, MuitosPedidosError):
            raise
        except NucleoError as erro:
            raise NaoAutenticadoError(str(erro)) from None
        if falta is LoginStep.UNIT:
            raise NucleoError(_t("You have more than one unit. Send unit_id"))
        if falta is not LoginStep.DONE:
            raise PermissaoNegadaError(_t("Open the system in the browser first: there is a pending step"))
        cls._sessao_do_pedido(usuario, unit_id)
        SystemAccessNotificationLogService.register_login()  # antes: sem o aviso na fila não há código
        return SystemRestTokenService.create(
            usuario.id, TSession.get_value("userunitid"), marca_da_senha(usuario)
        )

    @classmethod
    def from_token(cls, token: str) -> None:
        """Abre a sessão da pessoa só para este pedido, com as permissões que ela tem agora.

        O código cai junto com a sessão do navegador: senha ou segundo fator trocado, conta desativada ou
        unidade perdida. Recusado, é apagado: não volta a valer se a mudança for desfeita. A troca feita pelas
        telas já o apaga na hora (SystemUser); isto pega a que foi feita direto no banco.
        """
        try:
            cls._abrir_com_codigo(token)
        except NaoAutenticadoError:
            SystemRestTokenService.discard(token)
            raise

    @classmethod
    def _abrir_com_codigo(cls, token: str) -> None:
        with transacao("permission"):
            registro = SystemRestTokenService.find(token)
            usuario = SystemUser.find(registro.system_user_id) if registro else None
            if (
                registro is None
                or usuario is None
                or usuario.active != "Y"
                or marca_da_senha(usuario) != registro.password_mark
            ):
                raise NaoAutenticadoError(_t("Invalid or expired access code"))
            try:
                cls._sessao_do_pedido(usuario, registro.system_unit_id)
            except PermissaoNegadaError:
                raise NaoAutenticadoError(_t("Invalid or expired access code")) from None
        TSession.set_value(TOKEN_DO_REST, registro.id)

    @classmethod
    def _sessao_do_pedido(cls, usuario: SystemUser, unit_id: Any) -> None:
        """Sem `load_session_vars`, que gravaria esta como a sessão da pessoa e derrubaria a do navegador."""
        TSession.free_session()
        with transacao("permission"):
            cls.load_mini_session_vars(usuario)
            cls._load_permissions(usuario)
            cls.set_unit(unit_id)
        TSession.set_value("logged", True)
        _conferida.set(True)  # acabou de sair do banco: check_session não precisa olhar de novo

    # --- a conta de outra pessoa ---------------------------------------------------------------------

    @classmethod
    def start_impersonation(cls, user: SystemUser) -> None:
        """Passa a usar o sistema como `user`. A sessão guarda quem começou, e o prazo dela não recomeça."""
        if TSession.get_value(PERSONIFICACAO):
            raise NucleoError(
                _t("You are already using the account of another person. Go back to yours first")
            )
        abriu = {
            "id": TSession.get_value("userid"),
            "login": TSession.get_value("login"),
            "marca": TSession.get_value("password_mark"),
            "logged_at": TSession.get_value("logged_at"),
            "unidade": TSession.get_value("userunitid"),
        }
        cls._trocar_de_conta(user, abriu["logged_at"])
        TSession.set_value(PERSONIFICACAO, abriu)
        SystemAccessLogService.register_login(True, abriu["login"])

    @classmethod
    def end_impersonation(cls) -> None:
        """Volta para a conta de quem começou. Confere a sessão aqui: a tela de entrada é pública."""
        if not cls.check_session():
            raise NaoAutenticadoError(_t("Your session has expired"))
        abriu = TSession.get_value(PERSONIFICACAO)
        if not abriu:
            raise NucleoError(_t("You are already in your own account"))
        SystemAccessLogService.register_logout()
        with transacao("permission"):
            cls._trocar_de_conta(SystemUser(abriu["id"]), abriu["logged_at"])
        SystemAccessLogService.register_login()

    @classmethod
    def _trocar_de_conta(cls, usuario: SystemUser, desde: Any) -> None:
        with transacao("permission"):
            TSession.free_session()  # nada de uma pessoa passa para a outra
            TSession.regenerate()
            cls.load_session_vars(usuario)
            TSession.set_value("logged_at", desde)
            cls.set_unit(None)

    @staticmethod
    def _quem_abriu_ainda_pode(usuario: SystemUser) -> bool:
        """Confere de novo quem abriu a conta, e se ainda poderia abrir. Sem isto, o gestor ganharia o que a
        pessoa ganhasse depois, até a administração, e continuaria nela depois de perder a gestão."""
        abriu = TSession.get_value(PERSONIFICACAO)
        if not abriu:
            return True
        pessoa = SystemUser.find(abriu["id"])
        if pessoa is None or pessoa.active != "Y" or marca_da_senha(pessoa) != abriu["marca"]:
            return False
        metodos = pessoa.get_methods()

        def pode(tela: str) -> bool:
            return tela in metodos and metodos[tela].get("on_impersonation", True)

        if pode("SystemUserList"):  # administra: entra na conta de qualquer um
            return True
        if abriu.get("unidade") is None or not pode("SystemUnitUsersList"):
            return False
        return usuario.id in SystemUnitManagerService.get_reachable_by(pessoa, int(abriu["unidade"]))

    # --- a cada requisição ---------------------------------------------------------------------------

    @classmethod
    def check_action(cls, class_name: str, method: str = "") -> bool:
        """Regra do engine: `AdiantiCoreApplication.set_action_verification(...check_action)`."""
        if not classe_publica(class_name):
            cls.check_session()
        return permissao_da_sessao(class_name, method)

    @classmethod
    def check_session(cls) -> bool:
        """Derruba a sessão de quem foi desativado, trocou a senha ou o segundo fator em outro lugar ou, com
        `concurrent_sessions = "0"`, entrou de novo em outro aparelho. Também cai quem perdeu a unidade em
        que está ou passou de `permission.session_max_hours`, e a conta aberta por alguém que foi
        desativado, trocou a senha ou não poderia mais abri-la. Outra mudança de grupo, programa, papel ou
        unidade só recarrega as permissões. Consulta o banco uma vez por requisição."""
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
                and agora().timestamp() < (TSession.get_value("logged_at") or 0) + _duracao_maxima()
                and cls._quem_abriu_ainda_pode(usuario)
                and cls._refresh_permissions(usuario)
            )
        if valida:
            _conferida.set(True)
        else:
            SystemAccessLogService.register_logout()
            TSession.free_session()
        return valida

    @classmethod
    def _refresh_permissions(cls, usuario: SystemUser) -> bool:
        """Recarrega o que mudou no banco. Falso se a pessoa saiu da unidade em que está."""
        if marca_das_permissoes(usuario.id) == TSession.get_value("permission_mark"):
            return True
        unidade = TSession.get_value("userunitid")
        cls._load_permissions(usuario)
        return unidade is None or unidade in TSession.get_value("userunitids")


def marca_da_senha(usuario: SystemUser) -> str:
    """Muda quando muda a senha ou o segundo fator, e aí as outras sessões caem. É o hash do hash: a sessão
    não guarda nada que sirva para atacar a senha."""
    return hashlib.sha256(f"{usuario.password or ''}\0{usuario.otp_secret or ''}".encode()).hexdigest()


# Uma consulta só, e não um contador nos modelos: vê a mudança feita por qualquer caminho, inclusive no banco
_PERMISSOES = """
WITH meus AS (
    SELECT system_program_id AS id FROM system_user_program WHERE system_user_id = :id
    UNION SELECT gp.system_program_id FROM system_group_program gp
        JOIN system_user_group ug ON ug.system_group_id = gp.system_group_id WHERE ug.system_user_id = :id
)
SELECT 'programa' AS tipo, p.id AS id, p.controller AS texto, 0 AS papel
    FROM system_program p JOIN meus ON meus.id = p.id
UNION ALL SELECT 'metodo', r.system_program_id, r.method_name, r.system_role_id
    FROM system_program_method_role r JOIN meus ON meus.id = r.system_program_id
UNION ALL SELECT 'grupo', system_group_id, '', 0 FROM system_user_group WHERE system_user_id = :id
UNION ALL SELECT 'unidade', system_unit_id, '', 0 FROM system_user_unit WHERE system_user_id = :id
UNION ALL SELECT 'papel', r.id, r.custom_code, 0
    FROM system_role r JOIN system_user_role ur ON ur.system_role_id = r.id WHERE ur.system_user_id = :id"""


def marca_das_permissoes(user_id: Any) -> str:
    """Muda quando muda qualquer grupo, programa, método restrito, papel ou unidade da pessoa."""
    conn = TTransaction.get()
    assert conn is not None
    linhas = sorted(
        str(tuple(linha.values())) for linha in conn.prepare(_PERMISSOES).execute({"id": user_id})
    )
    return hashlib.sha256("\n".join(linhas).encode()).hexdigest()


def _duracao_maxima() -> float:
    horas = AdiantiApplicationConfig.get().get("permission", {}).get("session_max_hours")
    return float(horas or 12) * 3600


def _sessao() -> str:
    return hashlib.sha256(TSession.get_id().encode()).hexdigest()


def _geral(nome: str, padrao: str = "0") -> str:
    return str(AdiantiApplicationConfig.get().get("general", {}).get(nome) or padrao)
