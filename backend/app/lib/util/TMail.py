"""E-mail simulado: `send()` grava na caixa de saída e nada vai para a internet.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import transacao
from app.model.communication.SystemMailOutbox import SystemMailOutbox
from nucleo.core.excecoes import NucleoError, ValidacaoError
from nucleo.validator import TEmailValidator

_CONTROLE = re.compile(r"[\x00-\x1f\x7f]")


class TMail:
    def __init__(self) -> None:
        self._de = ""
        self._para: list[str] = []
        self._cc: list[str] = []
        self._bcc: list[str] = []
        self._responder: list[str] = []
        self._assunto = ""
        self._corpo = ""
        self._tipo = "text"
        self._anexos: list[dict[str, Any]] = []

    def set_from(self, from_: str, name: str | None = None) -> None:
        self._de = self._endereco(from_, name or "")

    def set_reply_to(self, address: str, name: str = "") -> None:
        self._responder.append(self._endereco(address, name))

    def set_subject(self, subject: str) -> None:
        self._assunto = _uma_linha(subject)

    def set_text_body(self, body: str) -> None:
        self._corpo, self._tipo = body, "text"

    def set_html_body(self, html: str) -> None:
        self._corpo, self._tipo = html, "html"

    def add_address(self, address: str, name: str = "") -> None:
        """Aceita também `Nome <email@dominio.com>`."""
        self._para.append(self._endereco(address, name))

    def add_cc(self, address: str, name: str = "") -> None:
        self._cc.append(self._endereco(address, name))

    def add_bcc(self, address: str, name: str = "") -> None:
        self._bcc.append(self._endereco(address, name))

    def add_attach(self, path: str | Path, name: str | None = None) -> None:
        """Guarda nome e tamanho. O conteúdo não é copiado para a caixa de saída."""
        arquivo = Path(path)
        if not arquivo.is_file():
            raise NucleoError(f"{_t('File not found')}: {arquivo.name}")
        self._anexos.append({"name": _uma_linha(name or arquivo.name), "size": arquivo.stat().st_size})

    @staticmethod
    def parse_mail(fullmail: str) -> tuple[str, str]:
        """`Ana <ana@x.com>` vira `("ana@x.com", "Ana")`."""
        nome, abre, resto = fullmail.partition("<")
        return (resto.strip().removesuffix(">").strip(), nome.strip()) if abre else (fullmail.strip(), "")

    @classmethod
    def _endereco(cls, endereco: str, nome: str) -> str:
        if not nome:
            endereco, nome = cls.parse_mail(endereco)
        if not endereco:
            raise ValidacaoError(_t("The field ^1 contains an invalid e-mail", "E-mail"))
        TEmailValidator().validate("E-mail", endereco)
        nome = _uma_linha(nome)
        return f"{nome} <{endereco.strip()}>" if nome else endereco.strip()

    def send(self) -> bool:
        if not self._de:
            raise NucleoError(_t("No e-mail sender configured"))
        if not (self._para or self._cc or self._bcc):
            raise NucleoError(_t("No e-mail recipient"))
        listas = {
            "recipients": self._para,
            "cc": self._cc,
            "bcc": self._bcc,
            "reply_to": self._responder,
            "attachments": self._anexos,
        }
        with transacao("communication"):
            SystemMailOutbox.create(
                {
                    "sender": self._de,
                    "subject": self._assunto,
                    "body": self._corpo,
                    "body_type": self._tipo,
                    **{coluna: json.dumps(lista, ensure_ascii=False) for coluna, lista in listas.items()},
                }
            )
        return True


def _uma_linha(texto: str) -> str:
    """Quebra de linha em assunto ou nome criaria um cabeçalho novo no e-mail."""
    return _CONTROLE.sub(" ", texto).strip()
