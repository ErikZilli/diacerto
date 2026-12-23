"""Exige senha com 10 caracteres, maiúscula, minúscula, número e caractere especial, e recusa as comuns.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from nucleo.core.excecoes import ValidacaoError
from nucleo.validator import TFieldValidator

_EXIGIDOS = (r"[A-Z]", r"[a-z]", r"[0-9]", r"[^A-Za-z0-9_]")
_MINIMO = 10
_COMUNS = Path(__file__).resolve().parents[2] / "config" / "senhas-comuns.txt"
_TROCAS = str.maketrans("@4031!$57", "aaoeiisst")
_REPETIDA = re.compile(r"(.+?)\1+")


@cache
def _comuns() -> frozenset[str]:
    linhas = _COMUNS.read_text("utf-8").splitlines()
    return frozenset(linha.strip() for linha in linhas if linha.strip() and not linha.startswith("#"))


def senha_comum(senha: str) -> bool:
    """`Senha@1234`, `P@ssw0rd!2` e `BrasilBrasil#1` são uma palavra comum com enfeite."""
    minuscula = senha.lower()
    miolo = re.sub(r"^[^a-z]+|[^a-z]+$", "", minuscula)
    formas = {re.sub(r"[^a-z]", "", minuscula), re.sub(r"[^a-z]", "", miolo.translate(_TROCAS))}
    formas |= {repetida[1] for forma in formas if (repetida := _REPETIDA.fullmatch(forma))}
    return not formas.isdisjoint(_comuns())


class TStrongPasswordValidator(TFieldValidator):
    def validate(self, label: str, value: Any, parameters: Any = None) -> None:
        """Vazio passa: quem exige é o TRequiredValidator."""
        senha = str(value or "")
        if not senha:
            return
        if len(senha) < _MINIMO or not all(re.search(exigido, senha) for exigido in _EXIGIDOS):
            raise ValidacaoError(
                _t(
                    "Password should be at least 10 characters and include at least one upper case letter, "
                    "one lower case letter, one number, and one special character"
                )
            )
        if senha_comum(senha):
            raise ValidacaoError(_t("This password is too common and easy to guess. Choose another one"))
