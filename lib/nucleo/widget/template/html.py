"""HTML de um THtmlRenderer já montado. Faz no servidor a mesma troca que o cliente faz na tela."""

from __future__ import annotations

import re
from html import escape
from typing import Any

from nucleo.util.endereco import endereco_seguro
from nucleo.util.std_class import to_text
from nucleo.widget.base.telement import texto_do_no
from nucleo.widget.template.leitor import TAGS, VAZIAS, atributos_permitidos

_VARIAVEL = re.compile(r"\{\{([\w.]+)\}\}")
_Escopos = list[tuple[dict[str, Any], str]]


def montar_html(props: dict[str, Any]) -> str:
    componentes = props.get("components", {})

    def ler(nome: str, escopos: _Escopos) -> Any:
        primeiro, *resto = nome.split(".")
        valor = next((v[primeiro] for v, _ in escopos if primeiro in v), None)
        for parte in resto:
            valor = valor.get(parte) if isinstance(valor, dict) else None
        return valor

    def trocar(texto: str, escopos: _Escopos) -> str:
        def valor(achado: re.Match[str]) -> str:
            lido = ler(achado[1], escopos)
            return "" if isinstance(lido, dict | list) else to_text(lido)

        return _VARIAVEL.sub(valor, texto)

    def montar(nos: list[Any], escopos: _Escopos) -> str:
        return "".join(montar_no(no, escopos) for no in nos)

    def montar_no(no: Any, escopos: _Escopos) -> str:
        if isinstance(no, str):
            sozinha = _VARIAVEL.fullmatch(no)
            for _, caminho in escopos if sozinha else ():
                componente = componentes.get(f"{caminho}{sozinha[1]}")  # type: ignore[index]
                if componente:
                    return _html_do_componente(componente)
            return escape(trocar(no, escopos))
        filhos = no.get("children", [])
        if no["type"] != "TSection":
            atributos = no["props"].get("attributes", {})
            trocados = {nome: trocar(valor, escopos) for nome, valor in atributos.items()}
            return _marca(no, trocados, montar(filhos, escopos))
        nome = no["props"]["name"]
        valor, base = ler(nome, escopos), f"{escopos[0][1]}{nome}."
        if isinstance(valor, list):
            return "".join(montar(filhos, [(item, f"{base}{i}."), *escopos]) for i, item in enumerate(valor))
        if isinstance(valor, dict):
            return montar(filhos, [(valor, base), *escopos])
        return montar(filhos, escopos) if valor is True else ""

    return montar(props["template"], [(props.get("data", {}), "")])


def _html_do_componente(no: Any) -> str:
    """Elemento simples sai com a marca. Componente (tabela, campo) vira só o texto dele."""
    if isinstance(no, dict) and no["type"] == "THtmlRenderer":
        return montar_html(no["props"])
    if isinstance(no, dict) and no["type"] == "TElement" and no["props"]["tag"] in TAGS:
        filhos = "".join(_html_do_componente(filho) for filho in no.get("children", []))
        return _marca(no, no["props"].get("attributes", {}), filhos)
    return escape(texto_do_no(no))


def _marca(no: dict[str, Any], atributos: dict[str, Any], conteudo: str) -> str:
    tag = no["props"]["tag"]
    textos = "".join(
        f' {nome}="{escape(valor)}"'
        for nome, valor in atributos_permitidos(atributos).items()
        if _vale(nome, valor)
    )
    return f"<{tag}{textos}>" if tag in VAZIAS else f"<{tag}{textos}>{conteudo}</{tag}>"


def _vale(nome: str, valor: str) -> bool:
    return nome not in ("href", "src") or endereco_seguro(valor, nome == "src") is not None
