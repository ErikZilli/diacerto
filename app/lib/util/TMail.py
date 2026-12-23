"""E-mail simulado: `send()` grava na caixa de saída e nada vai para a internet.

A caixa de saída fica no banco, então a mensagem com segredo (link de senha) entra nela sem ele. A mensagem
inteira, que seria a enviada, vai para um arquivo em `general.mail_dir` e dura uma hora.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import json
import re
import secrets
import time
from email.message import EmailMessage
from pathlib import Path
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import transacao
from app.model.communication.SystemMailOutbox import SystemMailOutbox
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.excecoes import NucleoError, ValidacaoError
from nucleo.validator import TEmailValidator

_CONTROLE = re.compile(r"[\x00-\x1f\x7f]")
_OCULTO = "[REDACTED]"
_VALIDADE_DO_ARQUIVO = 60 * 60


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
        self._segredos: list[str] = []
        self._quem_abriu: Any = None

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

    def add_secret(self, secret: str) -> None:
        """Trecho do corpo que só o destinatário pode ler: não vai para o banco nem para log nenhum."""
        self._segredos.append(secret)

    def set_ticket_owner(self, user_id: Any) -> None:
        """Quem abriu o chamado. Conta no limite por hora."""
        self._quem_abriu = user_id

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
        corpo = self._corpo
        for segredo in self._segredos:
            corpo = corpo.replace(segredo, _OCULTO)
        with transacao("communication"):
            SystemMailOutbox.create(
                {
                    "sender": self._de,
                    "subject": self._assunto,
                    "body": corpo,
                    "body_type": self._tipo,
                    "system_user_id": self._quem_abriu,
                    **{coluna: json.dumps(lista, ensure_ascii=False) for coluna, lista in listas.items()},
                }
            )
        if self._segredos:
            self._gravar_arquivo()
        return True

    def _gravar_arquivo(self) -> None:
        mensagem = EmailMessage()
        mensagem["From"], mensagem["Subject"] = self._de, self._assunto
        mensagem["To"] = ", ".join([*self._para, *self._cc, *self._bcc])
        mensagem.set_content(self._corpo, subtype="html" if self._tipo == "html" else "plain", cte="8bit")
        pasta = Path(AdiantiApplicationConfig.get().get("general", {}).get("mail_dir") or "tmp/emails")
        pasta.mkdir(parents=True, exist_ok=True)
        for antigo in pasta.glob("*.eml"):
            if antigo.stat().st_mtime < time.time() - _VALIDADE_DO_ARQUIVO:
                antigo.unlink(missing_ok=True)
        arquivo = pasta / f"{time.time_ns()}-{secrets.token_hex(4)}.eml"
        arquivo.touch(mode=0o600)
        arquivo.write_bytes(mensagem.as_bytes())


def _uma_linha(texto: str) -> str:
    """Quebra de linha em assunto ou nome criaria um cabeçalho novo no e-mail."""
    return _CONTROLE.sub(" ", texto).strip()
