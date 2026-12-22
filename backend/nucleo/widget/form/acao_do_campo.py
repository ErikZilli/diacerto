"""Regra das ações de campo: rodam sem redesenhar a página, então o método é estático."""

from __future__ import annotations

from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError


def exigir_estatica(action: TAction, metodo: str) -> TAction:
    if not action.is_static():
        mensagem = "Action (^1) must be static to be used in ^2"
        raise NucleoError(AdiantiCoreTranslator.translate(mensagem, action.to_string(), metodo))
    return action


def nome_de_funcao(nome: str) -> str:
    """Só nome de função registrada no React. Código em texto é recusado."""
    if not nome.isidentifier():
        raise NucleoError(f"{AdiantiCoreTranslator.translate('Invalid name')}: {nome[:40]}")
    return nome


def acao_json(action: TAction | None) -> dict[str, Any] | None:
    """Ação de campo manda os dados do formulário."""
    return action.to_json(post=True) if action else None
