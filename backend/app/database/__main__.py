"""Prepara os bancos da aplicação. Rodar na pasta backend:

python -m app.database                    cria ou atualiza os três bancos
python -m app.database nova-senha LOGIN   troca a senha de um usuário e mostra a nova
python -m app.database sem-2fa LOGIN      desliga o segundo fator de quem perdeu o celular
"""

from __future__ import annotations

import sys

from app.database.dados_iniciais import ADMIN, semear
from app.database.migracoes import BANCOS, migrar
from app.lib.util.senha import senha_aleatoria
from app.model.admin.SystemUser import SystemUser
from app.service.auth.SystemLoginAttemptService import SystemLoginAttemptService
from app.service.auth.SystemPasswordService import SystemPasswordService
from app.service.auth.SystemTwoFactorService import SystemTwoFactorService
from nucleo.core.excecoes import NucleoError
from nucleo.database import TTransaction


def preparar() -> str | None:
    """Migra os três bancos e semeia o de permissão. Devolve a senha do administrador só na primeira vez."""
    for banco in BANCOS:
        with TTransaction.open(banco):
            TTransaction.set_logger(None)  # com `slog` ligado, a tabela do log de SQL ainda não existe
            for arquivo in migrar(banco):
                print(f"{banco}: {arquivo}")
    # só com os três prontos: gravar um usuário escreve também no log de alterações
    with TTransaction.open("permission"):
        TTransaction.set_logger(None)
        if cifrados := SystemTwoFactorService.encrypt_stored():
            print(f"permission: {cifrados} chave(s) do segundo fator cifrada(s)")
        senha = semear()
    return senha


def nova_senha(login: str) -> str:
    senha = senha_aleatoria()
    with TTransaction.open("permission"):
        usuario = SystemUser.new_from_login(login)
        if usuario is None:
            raise NucleoError(f"Usuário não encontrado: {login}")
        SystemPasswordService.set_password(usuario, senha)
    SystemLoginAttemptService.unlock("entrada", login)
    return senha


def sem_2fa(login: str) -> None:
    with TTransaction.open("permission"):
        usuario = SystemUser.new_from_login(login)
        if usuario is None:
            raise NucleoError(f"Usuário não encontrado: {login}")
        usuario.otp_secret = usuario.otp_last_step = None
        usuario.store()


def _mostrar(login: str, senha: str) -> None:
    print(f"\nLogin: {login}\nSenha: {senha}\nAnote agora: ela não fica guardada e não aparece de novo.")


def main(argumentos: list[str]) -> int:
    match argumentos:
        case []:
            senha = preparar()
            if senha:
                _mostrar(ADMIN, senha)
            else:
                print("Bancos em dia.")
        case ["nova-senha", login]:
            _mostrar(login, nova_senha(login))
        case ["sem-2fa", login]:
            sem_2fa(login)
            print(f"Segundo fator desligado: {login}")
        case _:
            print(__doc__)
            return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except NucleoError as erro:
        sys.exit(f"Erro: {erro}")
