"""Os dados fictícios: uma rede de papelaria inventada, com duas unidades. Ninguém aqui existe."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemPreference import SystemPreference
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.model.log.SystemAccessLog import SystemAccessLog
from exemplos.demonstracao.comunicacao import USUARIOS, em_texto, semear_comunicacao
from nucleo.core.relogio import agora
from nucleo.database import TTransaction

UNIDADES = ("Papelaria Centro", "Papelaria Praia")
GESTORA = "ana"


@dataclass(frozen=True)
class Pessoa:
    nome: str
    funcao: str
    unidades: tuple[int, ...]
    ativa: bool = True

    @property
    def login(self) -> str:
        return self.nome.split()[0].lower().replace("á", "a")


PESSOAS = (
    Pessoa("Ana Prado", "Gerente da loja Centro", (1,)),
    Pessoa("Bruno Reis", "Vendedor", (1,)),
    Pessoa("Carla Dias", "Compras", (1, 2)),
    Pessoa("Davi Lopes", "Vendedor", (2,)),
    Pessoa("Elisa Moura", "Caixa", (2,)),
    Pessoa("Fábio Nunes", "Estoque", (1,), ativa=False),
)


def semear_demonstracao() -> None:
    semear_comunicacao(_pessoas())
    _acessos()


def _pessoas() -> dict[str, int]:
    with TTransaction.open("permission"):
        SystemPreference.set_preference("mail_from", "sistema@exemplo.com.br")
        SystemPreference.set_preference("mail_support", "suporte@exemplo.com.br")
        for id, nome in enumerate(UNIDADES, start=1):
            unidade = SystemUnit(id)
            unidade["name"] = nome
            unidade.store()
        inicial = SystemProgram.find_by_controller("WelcomeView")
        assert inicial is not None
        ids = {"admin": 1}
        for pessoa in PESSOAS:
            usuario = SystemUser.create(
                {
                    "name": pessoa.nome,
                    "login": pessoa.login,
                    "email": f"{pessoa.login}@exemplo.com.br",
                    "function_name": pessoa.funcao,
                    "active": "Y" if pessoa.ativa else "N",
                    "system_unit_id": pessoa.unidades[0],
                    "frontpage_id": inicial.id,
                }
            )
            usuario.add_system_user_group(SystemGroup(USUARIOS))
            for codigo in pessoa.unidades:
                usuario.add_system_user_unit(SystemUnit(codigo), pessoa.login == GESTORA)
            ids[pessoa.login] = usuario.id
        for classe in ("SystemUnitUsersList", "SystemUnitUserForm"):
            tela = SystemProgram.find_by_controller(classe)
            assert tela is not None
            SystemUser(ids[GESTORA]).add_system_user_program(tela)
    return ids


def _acessos() -> None:
    """Duas semanas de entradas, para o painel de logs não abrir vazio."""
    logins = ["admin", *(pessoa.login for pessoa in PESSOAS if pessoa.ativa)]
    with TTransaction.open("log"):
        for dia in range(14, 0, -1):
            for vez, login in enumerate(logins):
                if (dia * (vez + 2) + vez) % 5 in (0, dia % 4):  # nem todo mundo entra todo dia
                    continue
                entrada = (agora() - timedelta(days=dia)).replace(hour=8 + vez, minute=7 * vez, second=0)
                SystemAccessLog.create(
                    {
                        "login": login,
                        "login_time": em_texto(entrada),
                        "login_year": f"{entrada:%Y}",
                        "login_month": f"{entrada:%m}",
                        "login_day": f"{entrada:%d}",
                        "logout_time": em_texto(entrada + timedelta(hours=4)),
                        "impersonated": "N",
                        "access_ip": "127.0.0.1",
                    }
                )
