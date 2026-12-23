"""Quem pode executar o quê. Padrão: negar.

São duas perguntas separadas:
1. O método é público? Método de classe do framework só é se estiver marcado com `metodo_web`. Sem isso
   qualquer um chamaria `set_criteria` ou `export_to_csv` pelo navegador. O que a página da aplicação
   escreve é público, menos nome que começa com `_` (docs/adr/0006).
2. O usuário tem permissão? Vale a da sessão (`programs` e `methods`), a mesma regra do SystemPermission
   do template de origem. `AdiantiCoreApplication.set_action_verification` troca essa regra.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from typing import Any

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.adianti_class_map import AdiantiClassMap
from nucleo.core.contexto import requisicao_atual

METODOS_DE_LEITURA = frozenset({"", "on_reload", "on_edit", "on_view", "on_show", "on_clear"})


def metodo_web[F: Callable[..., Any]](funcao: F) -> F:
    """Marca um método do framework que o navegador pode chamar."""
    funcao.__nucleo_web__ = True  # type: ignore[attr-defined]
    return funcao


def exige_permissao_de[F: Callable[..., Any]](*metodos: str) -> Callable[[F], F]:
    """O método só roda para quem também pode rodar `metodos`: quem não pode on_delete não pode delete."""

    def marcar(funcao: F) -> F:
        funcao.__nucleo_exige__ = metodos  # type: ignore[attr-defined]
        return metodo_web(funcao)

    return marcar


def abre_por_link[F: Callable[..., Any]](funcao: F) -> F:
    """Marca um método que só lê e pode ser aberto por um endereço (`from_url`)."""
    funcao.__nucleo_link__ = True  # type: ignore[attr-defined]
    return metodo_web(funcao)


def _definicoes(classe: type, metodo: str) -> list[tuple[type, Any]]:
    """Cada classe da herança que define o método, da mais específica para a mais geral."""
    return [(base, base.__dict__[metodo]) for base in classe.__mro__ if metodo in base.__dict__]


def _marca(classe: type, metodo: str, nome: str) -> Any:
    for _, definicao in _definicoes(classe, metodo):
        valor = getattr(getattr(definicao, "__func__", definicao), nome, None)
        if valor is not None:
            return valor
    return None


def metodo_publico(classe: type, metodo: str) -> bool:
    """Pode ser chamado pelo navegador? Não olha o usuário."""
    if not metodo.isidentifier() or metodo.startswith("_"):
        return False
    definicoes = _definicoes(classe, metodo)
    if not definicoes:
        return False
    primeira = definicoes[0][1]
    if not (inspect.isfunction(primeira) or isinstance(primeira, staticmethod | classmethod)):
        return False
    do_framework = any(base.__module__.split(".")[0] == "nucleo" for base, _ in definicoes)
    return not do_framework or bool(_marca(classe, metodo, "__nucleo_web__"))


def pode_abrir_por_link(classe: type, metodo: str) -> bool:
    return metodo in METODOS_DE_LEITURA or bool(_marca(classe, metodo, "__nucleo_link__"))


def permissoes_exigidas(classe: type, metodo: str) -> tuple[str, ...]:
    return _marca(classe, metodo, "__nucleo_exige__") or ()


def classe_de_login() -> str:
    return str(AdiantiApplicationConfig.get().get("permission", {}).get("login_class") or "LoginForm")


def classe_publica(classe: str) -> bool:
    config = AdiantiApplicationConfig.get()
    if requisicao_atual().rest:  # as telas abertas a qualquer um não valem no REST, nem o contrário
        return classe in (config.get("rest", {}).get("public_classes") or ())
    publicas = config.get("permission", {}).get("public_classes") or ()
    return classe == classe_de_login() or classe in publicas


def permissao_da_sessao(classe: str, metodo: str = "") -> bool:
    """Regra padrão. `programs` libera a classe; `methods[classe][metodo] = False` tira um método dela."""
    from nucleo.registry.tsession import TSession

    liberada = classe_publica(classe)
    if not liberada and TSession.get_value("logged"):
        programas = TSession.get_value("programs") or {}
        liberada = bool(programas.get(classe)) or classe in AdiantiClassMap.get_allowed_classes()
    restricao = ((TSession.get_value("methods") or {}).get(classe) or {}).get(metodo)
    return liberada and (restricao is None or bool(restricao))
