"""Regra de CSS montada em Python: `estilo.background_color = "red"`.

O contrato não aceita `style` nem folha de estilo vinda do servidor: na tela, use as classes do React.
Serve para documento gerado no servidor (e-mail, HTML para impressão).

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any, ClassVar


class TStyle:
    _styles: ClassVar[dict[str, TStyle]] = {}

    def __init__(self, name: str) -> None:
        self.__dict__.update(_name=name, _properties={})

    def __setattr__(self, nome: str, valor: Any) -> None:
        self._properties[nome.replace("_", "-")] = valor

    def __getattr__(self, nome: str) -> Any:
        if nome.startswith("_"):
            raise AttributeError(nome)
        return self._properties.get(nome.replace("_", "-"))

    def get_name(self) -> str:
        return str(self._name)

    def has_content(self) -> bool:
        return bool(self._properties)

    def get_inline(self) -> str:
        return "".join(f"{nome}: {valor};" for nome, valor in self._properties.items())

    def get_content(self) -> str:
        linhas = "".join(f"  {nome}: {valor};\n" for nome, valor in self._properties.items())
        return f".{self._name} {{\n{linhas}}}\n"

    def get_contents(self) -> str:
        return f"<style>\n{self.get_content()}</style>\n"
