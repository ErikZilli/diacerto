"""Troca o endereço de uma tela pelo endereço curto de app/config/routes.toml.

Na origem as rotas saem do .htaccess do Apache. Aqui o servidor lê o arquivo e a casca manda as rotas para o
cliente, que monta e lê os endereços (`lib/nucleo-react/engine/endereco.ts` segue a mesma regra).

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import html
import re
import tomllib
from functools import cache
from pathlib import Path
from urllib.parse import parse_qsl, urlencode

_ARQUIVO = Path(__file__).resolve().parents[2] / "config" / "routes.toml"
_PADRAO = ("", "on_reload", "on_show")  # métodos que só abrem a tela
_LINK = re.compile(r'"/?(?:index\.php)?\?(class=[^"]+)"')


class AdiantiRouteTranslator:
    @staticmethod
    @cache
    def parse_routes() -> dict[str, dict[str, str]]:
        """`{endereço curto: {class, method}}`."""
        return {
            rota: dict(parse_qsl(acao)) for rota, acao in tomllib.loads(_ARQUIVO.read_text("utf-8")).items()
        }

    @classmethod
    def translate(cls, url: str, format: bool = True) -> str:
        """`class=X&method=y&key=1` vira `/rota?key=1`. Sem rota, `/?class=...`, ou `url` sem `format`."""
        pares = parse_qsl(url, keep_blank_values=True)
        partes = dict(pares)
        rota = cls._rota(partes.get("class", ""), partes.get("method", ""))
        if rota is None:
            return f"/?{url}" if format else url
        resto = urlencode([par for par in pares if par[0] not in ("class", "method")])
        return f"/{rota}?{resto}" if resto else f"/{rota}"

    @classmethod
    def translate_template(cls, template: str) -> str:
        """Troca os links de tela (`href="/?class=..."`) de um modelo."""

        def trocar(achado: re.Match[str]) -> str:
            return f'"{html.escape(cls.translate(html.unescape(achado[1])))}"'

        return _LINK.sub(trocar, template)

    @classmethod
    def _rota(cls, classe: str, metodo: str) -> str | None:
        da_classe = [(r, a.get("method", "")) for r, a in cls.parse_routes().items() if a["class"] == classe]
        for rota, seu in da_classe:
            if seu == metodo:
                return rota
        if metodo in _PADRAO:
            return next((rota for rota, seu in da_classe if seu in _PADRAO), None)
        return None
