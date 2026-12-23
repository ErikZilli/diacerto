"""Bloqueio depois de muitas tentativas erradas."""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta

from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import onde, transacao
from app.model.log.SystemAccessLog import SystemAccessLog
from app.service.auth.repetidas import Repetidas
from app.service.log.SystemAuthLogService import SystemAuthLogService
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import MuitosPedidosError
from nucleo.core.rede import rede_de
from nucleo.core.relogio import agora
from nucleo.database import TTransaction

_FORMATO = "%Y-%m-%d %H:%M:%S"
# Vencida, a conta recomeça do um. O prazo corre da primeira tentativa e recomeça na que chega ao limite: um
# erro de vez em quando não acumula para sempre. Com o limite cheio não muda nada e não volta linha.
_CONTAR = """
INSERT INTO system_login_attempt (id, attempts, expires_at) VALUES (:id, 1, :vence)
ON CONFLICT (id) DO UPDATE SET
    attempts = CASE WHEN system_login_attempt.expires_at <= :agora THEN 1
        ELSE system_login_attempt.attempts + 1 END,
    expires_at = CASE WHEN system_login_attempt.expires_at <= :agora
        OR system_login_attempt.attempts + 1 >= :limite
        THEN excluded.expires_at ELSE system_login_attempt.expires_at END
WHERE system_login_attempt.expires_at <= :agora OR system_login_attempt.attempts < :limite
RETURNING attempts"""


class BloqueadoError(MuitosPedidosError):
    """Passou do limite de tentativas."""


class SystemLoginAttemptService:
    """A tentativa conta ANTES de conferir a senha: muitos pedidos ao mesmo tempo não furam o limite.

    São três contas, nesta ordem: a dupla login e endereço (o limite), o endereço com qualquer login (10
    vezes, porque um escritório inteiro sai pelo mesmo) e o login vindo de qualquer lugar (4 vezes). A
    tentativa recusada em uma não soma em nenhuma. Assim um endereço só gasta, no login de outra pessoa, o
    que cabe na dupla, e nunca enche a conta dele. Contra vários endereços juntos, a conta do login não vale
    para o endereço de onde a pessoa já entrou nos últimos 90 dias.

    Na entrada, a mesma senha errada repetida em poucos minutos conta uma vez (`is_repeated`).
    """

    repetidas = Repetidas()

    @staticmethod
    def _config(nome: str, padrao: int) -> int:
        valor = AdiantiApplicationConfig.get().get("permission", {}).get(nome)
        return max(int(valor or padrao), 1)

    @classmethod
    def _contas(cls, tipo: str, login: str) -> list[tuple[str, str, int]]:
        limite, ip, login = cls._config("login_max_attempts", 5), _rede(), login.strip().lower()
        do_ip = [("ip", _chave(tipo, "ip", ip), limite * 10)] if ip else []
        return [
            ("dupla", _chave(tipo, "dupla", login, ip), limite),
            *do_ip,
            ("login", _chave(tipo, "login", login), limite * 4),
        ]

    @classmethod
    def register(cls, tipo: str, login: str) -> None:
        """Conta uma tentativa. Lança BloqueadoError se passou do limite, exista o login ou não."""
        try:
            cls._contar(tipo, login)
        except BloqueadoError:
            with transacao("permission"):
                usuario = (
                    SystemUser.find(int(login))
                    if tipo == "2fa"
                    else SystemUser.new_from_login(login.strip(), case_sensitive=False)
                )
            SystemAuthLogService.register_block(
                usuario.id if usuario else None, cls._config("login_lock_minutes", 15)
            )
            raise

    @classmethod
    def is_repeated(cls, login: str, password: str) -> bool:
        """Este login com esta senha já contou e foi recusado agora há pouco, deste endereço? Então não conta
        de novo. Quem chama confere a senha do mesmo jeito: ela pode ter sido trocada por essa."""
        return cls.repetidas.gastar(login.strip().lower(), password, _rede())

    @classmethod
    def remember_refused(cls, login: str, password: str) -> None:
        cls.repetidas.guardar(login.strip().lower(), password, _rede())

    @classmethod
    def _contar(cls, tipo: str, login: str) -> None:
        momento = agora().replace(tzinfo=None)
        vence = momento + timedelta(minutes=cls._config("login_lock_minutes", 15))
        with TTransaction.open("permission") as conn:
            for nome, chave, limite in cls._contas(tipo, login):
                valores = {"id": chave, "limite": limite, "agora": _texto(momento), "vence": _texto(vence)}
                if conn.prepare(_CONTAR).execute(valores).fetch_all():
                    continue
                if nome == "login" and _ja_entrou_daqui(login, momento):
                    continue
                [linha] = conn.prepare("SELECT expires_at FROM system_login_attempt WHERE id = ?").execute(
                    [chave]
                )
                falta = datetime.strptime(linha["expires_at"], _FORMATO) - momento
                minutos = max(1, -(-int(falta.total_seconds()) // 60))
                # dentro da transação: o erro desfaz o que esta tentativa somou nas contas de antes
                raise BloqueadoError(
                    _t("Too many attempts. Try again in ^1 minute(s)", minutos), minutos * 60
                )

    @classmethod
    def clear(cls, tipo: str, login: str, counted: bool = True) -> None:
        """Acertou: zera as contas do login. A do endereço só perde esta tentativa, senão quem tem uma conta
        no sistema zeraria o limite para atacar as outras. Se ela não somou (`counted`), não perde nada."""
        cls.unlock(tipo, login)
        with TTransaction.open("permission") as conn:
            for nome, chave, _ in cls._contas(tipo, login):
                if nome == "ip" and counted:
                    conn.prepare(
                        "UPDATE system_login_attempt SET attempts = attempts - 1 "
                        "WHERE id = ? AND attempts > 0"
                    ).execute([chave])
        cls.purge()

    @classmethod
    def unlock(cls, tipo: str, login: str) -> None:
        """Libera o login sem que tenha havido uma tentativa: senha trocada pelo link ou pelo comando."""
        with TTransaction.open("permission") as conn:
            for nome, chave, _ in cls._contas(tipo, login):
                if nome != "ip":
                    conn.prepare("DELETE FROM system_login_attempt WHERE id = ?").execute([chave])

    @staticmethod
    def purge() -> None:
        """Apaga as contas vencidas. O agendador também chama, para o banco não crescer sob ataque."""
        with TTransaction.open("permission") as conn:
            conn.prepare("DELETE FROM system_login_attempt WHERE expires_at <= ?").execute([_texto(agora())])


def _texto(momento: datetime) -> str:
    return momento.strftime(_FORMATO)


def _rede() -> str:
    return rede_de(requisicao_atual().ip)


def _ja_entrou_daqui(login: str, momento: datetime) -> bool:
    ip = requisicao_atual().ip
    if not ip:
        return False
    with transacao("log"):
        acesso = (
            onde(SystemAccessLog, login=login.strip(), access_ip=ip, impersonated="N")
            .order_by("id", "desc")
            .first()
        )
    return acesso is not None and str(acesso.login_time) >= _texto(momento - timedelta(days=90))


def _chave(*partes: str) -> str:
    """Hash: há quem digite a senha no campo do login, e ela não pode ficar no banco."""
    return hashlib.sha256("\0".join(partes).encode()).hexdigest()
