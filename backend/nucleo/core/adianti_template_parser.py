"""Troca as marcas de um modelo HTML (login, e-mail, página externa) pelos dados da aplicação.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import json
import re
from html import escape
from typing import Any

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import requisicao_atual
from nucleo.core.relogio import fuso_atual
from nucleo.util.std_class import to_text

_DA_SESSAO = ("login", "username", "usermail", "frontpage", "userunitid", "userunitname")


class AdiantiTemplateParser:
    @staticmethod
    def parse(content: str) -> str:
        """Dados de sessão e de requisição entram escapados (a origem insere cru)."""
        from nucleo.registry.tsession import TSession

        ini = AdiantiApplicationConfig.get()
        geral = ini.get("general", {})
        modelo = ini.get("template", {})
        requisicao = requisicao_atual()
        idioma = AdiantiCoreTranslator.get_language()
        login = to_text(TSession.get_value("login"))

        if login != "admin":
            content = _comentar(content, "IFADMIN")
        if str(modelo.get("navbar", {}).get("only_top_menu", "0")) == "1":
            content = _comentar(content, "SIDEBAR")

        opcoes = {
            "timezone": fuso_atual(),
            "language": idioma,
            "application": geral.get("application", ""),
            "title": geral.get("title", ""),
            "theme": geral.get("theme", ""),
            "login": login,
            "debug": geral.get("debug", "0"),
        }
        trocas = {
            "class": requisicao.params.get("class"),
            "template": geral.get("theme"),
            "lang": idioma,
            "debug": geral.get("debug", "0"),
            "title": geral.get("title"),
            "application": geral.get("application"),
            "query_string": requisicao.query_string,
            **{nome: TSession.get_value(nome) for nome in _DA_SESSAO},
        }
        textos = {f"{{{nome}}}": escape(to_text(valor)) for nome, valor in trocas.items()}
        textos["{template_options}"] = _json(modelo)
        textos["{adianti_options}"] = _json(opcoes)
        return _trocar_de_uma_vez(content, textos)


def _comentar(content: str, bloco: str) -> str:
    return content.replace(f"<!--[{bloco}]-->", "<!--").replace(f"<!--[/{bloco}]-->", "-->")


def _json(valor: Any) -> str:
    """JSON que pode ficar dentro de <script> sem fechar a tag."""
    return json.dumps(valor, ensure_ascii=False).replace("<", "\\u003c")


def _trocar_de_uma_vez(content: str, textos: dict[str, str]) -> str:
    """Uma passada só: um valor que contenha `{login}` não é trocado de novo."""
    padrao = "|".join(re.escape(marca) for marca in textos)
    return re.sub(padrao, lambda achado: textos[achado[0]], content)
