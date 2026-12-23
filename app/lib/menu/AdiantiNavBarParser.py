"""Barra do topo e do rodapé: lê o XML e devolve links e listas prontos para desenhar.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Collection, Iterable
from pathlib import Path
from typing import Any

from app.model.admin.SystemPermission import SystemPermission
from nucleo.widget.menu import TMenu
from nucleo.widget.menu.arquivo_xml import filho, ler_menu, rotulo, submenu
from nucleo.widget.util import TActionLink, TDropDown, THyperLink


class AdiantiNavBarParser:
    CHECK_PERMISSION = staticmethod(SystemPermission.check_permission)

    @classmethod
    def parse(cls, file: str | Path, hidden: Collection[str] = ()) -> list[dict[str, Any]]:
        """Nós do que a pessoa da sessão pode abrir. Sem o arquivo, lista vazia. `hidden`: classes de fora.

        `<mobile>N</mobile>` esconde no celular e `<title>` é a dica. Submenu vira título na mesma lista.
        """
        if not Path(file).is_file():
            return []
        nos = [cls._peca(elemento, hidden) for elemento in ler_menu(file).findall("menuitem")]
        return [no for no in nos if no]

    @classmethod
    def _peca(cls, elemento: ET.Element, hidden: Collection[str]) -> dict[str, Any] | None:
        dados = cls._dados(elemento, hidden)
        texto, icone, dica = rotulo(filho(elemento, "label")), dados.get("icon"), dados.get("title")
        texto = dados.get("label") or texto
        peca: TDropDown | THyperLink | TActionLink
        if submenu(elemento):
            peca = TDropDown(texto, icone)
            for item in cls._itens(submenu(elemento), hidden):
                peca.add_item(item)
            if not peca.get_items():
                return None
        elif dados.get("url"):
            peca = THyperLink(texto, dados["url"], icon=icone)
        elif dados.get("action"):
            peca = TActionLink(texto, icon=icone)
        else:
            return None
        no = peca.show() or {}
        if dados.get("action") and isinstance(peca, TActionLink):
            no["props"]["action"] = dados["action"]
        atributos = {
            "class": "hide-mobile" if filho(elemento, "mobile") == "N" else "",
            "title": dica if dica and dica != texto else "",
        }
        atributos = {nome: valor for nome, valor in atributos.items() if valor}
        if not atributos:
            return no
        return {"type": "TElement", "props": {"tag": "span", "attributes": atributos}, "children": [no]}

    @classmethod
    def _itens(cls, elementos: Iterable[ET.Element], hidden: Collection[str]) -> list[dict[str, Any]]:
        itens: list[dict[str, Any]] = []
        for elemento in elementos:
            dados = cls._dados(elemento, hidden)
            if submenu(elemento):
                dentro = cls._itens(submenu(elemento), hidden)
                if dentro:
                    itens += [{"kind": "header", "label": dados.get("label", "")}, *dentro]
            elif dados.get("action") or dados.get("url"):
                itens.append({"kind": "action", **dados})
        return itens

    @classmethod
    def _dados(cls, elemento: ET.Element, hidden: Collection[str]) -> dict[str, Any]:
        """O TMenu confere a permissão e lê ação, ícone e endereço. Vazio se a pessoa não pode abrir."""
        aceitos = TMenu([elemento], cls.CHECK_PERMISSION).get_menu_items()
        if not aceitos:
            return {}
        props = (aceitos[0].show() or {})["props"]
        if (props.get("action") or {}).get("class") in hidden:
            return {}
        dados = {nome: props.get(nome) for nome in ("label", "icon", "action", "url")}
        dados["title"] = rotulo(filho(elemento, "title"))
        return {nome: valor for nome, valor in dados.items() if valor}
