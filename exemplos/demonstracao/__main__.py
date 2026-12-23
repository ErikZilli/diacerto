"""Prepara a pasta da demonstração e mostra a senha. Rodar na raiz do projeto:

python -m exemplos.demonstracao PASTA

Na primeira vez cria os bancos e os dados fictícios. Nas outras mantém tudo e só troca a senha, que não fica
guardada em lugar nenhum além do hash. Com DIACERTO_DEMO_BANCO=postgres usa o PostgreSQL embutido, que fica
ligado para o servidor da demonstração: python -m exemplos.demonstracao --parar PASTA desliga.
"""

from __future__ import annotations

import sys
from pathlib import Path

from app.database.__main__ import preparar
from app.database.dados_iniciais import ADMIN
from app.lib.util.senha import senha_aleatoria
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
    if preparar():
        semear_demonstracao()
        print("Dados fictícios criados.")
    senha = senha_aleatoria()
    logins = [ADMIN, *(pessoa.login for pessoa in PESSOAS if pessoa.ativa)]
    with TTransaction.open("permission"):
        for login in logins:
            if usuario := SystemUser.new_from_login(login):
                SystemPasswordService.set_password(usuario, senha)
    print(f"\n  Login: {ADMIN}\n  Senha: {senha}\n")
    print(f"  A mesma senha entra como {', '.join(logins[1:])} ({GESTORA} é gestora da unidade).")
    print("  Ela muda a cada vez que a demonstração abre.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except NucleoError as erro:
        sys.exit(f"Erro: {erro}")
