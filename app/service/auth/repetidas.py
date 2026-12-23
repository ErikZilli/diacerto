"""Login e senha que acabaram de ser recusados, para a mesma senha errada contar uma tentativa só.

A tela confere a senha ao sair do campo e de novo no botão de entrar. Fica na memória deste processo: com
mais de um, a repetição pode cair em outro e contar de novo, o que só deixa o limite mais rígido.

Escrito por Erik Zilli em 2026.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta
from threading import Lock

from nucleo.core.relogio import agora

PRAZO = timedelta(minutes=5)
VEZES = 5  # repetições de graça por par: sem isto, repetir o mesmo sem fim gastaria o processador
TETO = 10_000  # pares guardados. Cheio, sai o mais antigo, que volta a contar


class Repetidas:
    def __init__(self) -> None:
        self._chave = secrets.token_bytes(32)  # não sai do processo: o hash não ajuda a achar a senha
        self._trava = Lock()
        self._pares: dict[str, tuple[datetime, int]] = {}  # hash do par: até quando e quantas vezes

    def guardar(self, login: str, senha: str, endereco: str) -> None:
        """Só depois de a tentativa ser contada, conferida e recusada. Guardar a que o bloqueio barrou faria a
        segunda passar por ele."""
        par, momento = self._hash(login, senha, endereco), agora()
        with self._trava:
            self._pares.pop(par, None)  # volta para o fim da fila
            self._pares[par] = (momento + PRAZO, VEZES)
            while self._pares:  # o prazo é igual para todos: o primeiro é sempre o que vence antes
                primeiro = next(iter(self._pares))
                if len(self._pares) <= TETO and self._pares[primeiro][0] > momento:
                    break
                del self._pares[primeiro]

    def gastar(self, login: str, senha: str, endereco: str) -> bool:
        """É repetição de uma tentativa já contada? Gasta uma das vezes."""
        par = self._hash(login, senha, endereco)
        with self._trava:
            vence, vezes = self._pares.get(par, (None, 0))
            if vence is None or vence <= agora() or vezes < 1:
                return False
            self._pares[par] = (vence, vezes - 1)
            return True

    def _hash(self, *partes: str) -> str:
        # em JSON, "ab" com "c" não dá o mesmo que "a" com "bc"
        return hmac.new(self._chave, json.dumps(partes).encode(), hashlib.sha256).hexdigest()
