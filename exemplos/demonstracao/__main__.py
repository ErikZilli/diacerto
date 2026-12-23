"""Prepara a pasta da demonstração e mostra as contas. Rodar na raiz do projeto:

python -m exemplos.demonstracao PASTA

Na primeira vez cria os bancos e os dados fictícios, com a senha de cada conta igual ao login. Nas outras
mantém tudo, também as senhas trocadas. Com PYLAR_DEMO_BANCO=postgres usa o PostgreSQL embutido, que fica
ligado para o servidor da demonstração: python -m exemplos.demonstracao --parar PASTA desliga.
"""

from __future__ import annotations

import sys
from pathlib import Path

from app.database.__main__ import preparar
from app.database.dados_iniciais import ADMIN, CONTAS, USUARIO, criar_conta
from app.lib.util.senha import conferir
from app.model.admin.SystemUser import SystemUser
from app.service.auth.SystemPasswordService import SystemPasswordService
from exemplos.demonstracao.ambiente import ligar
from exemplos.demonstracao.dados import GESTORA, PESSOAS, semear_demonstracao
from exemplos.demonstracao.postgres import parar
from nucleo.core.excecoes import NucleoError
from nucleo.database import TTransaction


def main(argumentos: list[str]) -> int:
    if len(argumentos) == 2 and argumentos[0] == "--parar":
        parar(Path(argumentos[1]))
        return 0
    if len(argumentos) != 1:
        print(__doc__)
        return 2
    ligar(Path(argumentos[0]).resolve())
    pessoas = [pessoa.login for pessoa in PESSOAS if pessoa.ativa]
    if preparar():
        semear_demonstracao()
        _senhas_iguais_ao_login(pessoas)
        print("Dados fictícios criados.")
    else:
        _atualizar_a_antiga(pessoas)
    print("\n  Login / senha")
    for login, senha in _senhas([ADMIN, USUARIO, *pessoas]):
        print(f"  {login} / {senha}{' (gestora da unidade)' if login == GESTORA else ''}")
    print("\n  Trocou uma senha e esqueceu? Abra com -Novo, que apaga esta demonstração e começa outra.")
    return 0


def _senhas_iguais_ao_login(logins: list[str]) -> None:
    with TTransaction.open("permission"):
        for login in logins:
            if usuario := SystemUser.new_from_login(login):
                SystemPasswordService.set_password(usuario, login)


def _atualizar_a_antiga(pessoas: list[str]) -> None:
    """Demonstração de antes da conta `user`: a senha era sorteada a cada partida, e ninguém mais a tem."""
    with TTransaction.open("permission"):
        if SystemUser.new_from_login(USUARIO) is not None:
            return
        criar_conta(*next(conta for conta in CONTAS if conta[0] == USUARIO))
    _senhas_iguais_ao_login([ADMIN, *pessoas])


def _senhas(logins: list[str]) -> list[tuple[str, str]]:
    with TTransaction.open("permission"):
        contas = [conta for login in logins if (conta := SystemUser.new_from_login(login))]
        return [
            (c.login, c.login if conferir(c.login, c.password) else "a que você escolheu") for c in contas
        ]


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except NucleoError as erro:
        sys.exit(f"Erro: {erro}")
