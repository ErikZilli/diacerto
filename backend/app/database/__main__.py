"""Prepara os bancos da aplicação. Rodar na pasta backend:

python -m app.database                    cria ou atualiza os três bancos
python -m app.database nova-senha LOGIN   troca a senha de um usuário e mostra a nova
"""

from __future__ import annotations

import sys

from app.database.dados_iniciais import ADMIN, semear
from app.database.migracoes import BANCOS, migrar
from app.lib.util.senha import gerar_hash, senha_aleatoria
from app.model.admin.SystemUser import SystemUser
from nucleo.core.excecoes import NucleoError
from nucleo.database import TTransaction


def preparar() -> str | None:
    """Migra os três bancos e semeia o de permissão. Devolve a senha do administrador só na primeira vez."""
    senha = None
    for banco in BANCOS:
        with TTransaction.open(banco):
            for arquivo in migrar(banco):
                print(f"{banco}: {arquivo}")
            if banco == "permission":
                senha = semear()
    return senha


def nova_senha(login: str) -> str:
    senha = senha_aleatoria()
    with TTransaction.open("permission"):
        usuario = SystemUser.new_from_login(login)
        if usuario is None:
            raise NucleoError(f"Usuário não encontrado: {login}")
        usuario.password = gerar_hash(senha)
        usuario.store()
    return senha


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
        case _:
            print(__doc__)
            return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except NucleoError as erro:
        sys.exit(f"Erro: {erro}")
