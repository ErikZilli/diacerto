"""Bloqueio depois de muitas tentativas erradas."""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta

from app.lib.util.ApplicationTranslator import _t
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import NucleoError
from nucleo.core.relogio import agora
from nucleo.database import TTransaction

_FORMATO = "%Y-%m-%d %H:%M:%S"
# Tentativas vencidas recomeçam do um. Quem já passou do limite não empurra o prazo para a frente.
_CONTAR = """
INSERT INTO system_login_attempt (id, attempts, expires_at) VALUES (?, 1, ?)
ON CONFLICT (id) DO UPDATE SET
    attempts = CASE WHEN system_login_attempt.expires_at <= ? THEN 1
        ELSE system_login_attempt.attempts + 1 END,
    expires_at = CASE WHEN system_login_attempt.expires_at > ? AND system_login_attempt.attempts >= ?
        THEN system_login_attempt.expires_at ELSE excluded.expires_at END
RETURNING attempts, expires_at"""


class BloqueadoError(NucleoError):
    """Passou do limite de tentativas."""


class SystemLoginAttemptService:
    """A tentativa conta ANTES de conferir a senha: muitos pedidos ao mesmo tempo não furam o limite.

    São três contas, para uma pessoa de fora não bloquear o login de outra com facilidade: a dupla login e
    endereço (o limite), o login vindo de qualquer lugar (4 vezes o limite) e o endereço com qualquer login
    (10 vezes, porque um escritório inteiro sai pelo mesmo).
    """

    @staticmethod
    def _config(nome: str, padrao: int) -> int:
        valor = AdiantiApplicationConfig.get().get("permission", {}).get(nome)
        return max(int(valor or padrao), 1)

    @classmethod
    def _contas(cls, tipo: str, login: str) -> list[tuple[str, int]]:
        limite, ip, login = cls._config("login_max_attempts", 5), requisicao_atual().ip, login.strip().lower()
        contas = [(_chave(tipo, "dupla", login, ip), limite), (_chave(tipo, "login", login), limite * 4)]
        if ip:
            contas.append((_chave(tipo, "ip", ip), limite * 10))
        return contas

    @classmethod
    def register(cls, tipo: str, login: str) -> None:
        """Conta uma tentativa. Lança BloqueadoError se passou do limite, exista o login ou não."""
        momento = agora().replace(tzinfo=None)
        texto = momento.strftime(_FORMATO)
        vence = (momento + timedelta(minutes=cls._config("login_lock_minutes", 15))).strftime(_FORMATO)
        bloqueado_ate = ""
        with TTransaction.open("permission") as conn:
            for chave, limite in cls._contas(tipo, login):
                [linha] = conn.prepare(_CONTAR).execute([chave, vence, texto, texto, limite])
                if linha["attempts"] > limite:
                    bloqueado_ate = max(bloqueado_ate, linha["expires_at"])
        # fora da transação: o erro desfaria a contagem
        if bloqueado_ate:
            falta = datetime.strptime(bloqueado_ate, _FORMATO) - momento
            minutos = max(1, -(-int(falta.total_seconds()) // 60))
            raise BloqueadoError(_t("Too many attempts. Try again in ^1 minute(s)", minutos))

    @classmethod
    def clear(cls, tipo: str, login: str) -> None:
        """Acertou: zera as contas do login. A do endereço só perde esta tentativa, senão quem tem uma conta
        no sistema zeraria o limite para atacar as outras."""
        with TTransaction.open("permission") as conn:
            for chave, _ in cls._contas(tipo, login)[:2]:
                conn.prepare("DELETE FROM system_login_attempt WHERE id = ?").execute([chave])
            for chave, _ in cls._contas(tipo, login)[2:]:
                conn.prepare(
                    "UPDATE system_login_attempt SET attempts = attempts - 1 WHERE id = ? AND attempts > 0"
                ).execute([chave])
            conn.prepare("DELETE FROM system_login_attempt WHERE expires_at <= ?").execute(
                [agora().strftime(_FORMATO)]
            )


def _chave(*partes: str) -> str:
    """Hash: há quem digite a senha no campo do login, e ela não pode ficar no banco."""
    return hashlib.sha256("\0".join(partes).encode()).hexdigest()
