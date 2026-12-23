"""Comportamento comum de TPage e TWindow: executar o método pedido na requisição.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.core.contexto import requisicao_atual
from nucleo.core.permissao import metodo_publico


class AdiantiPageControlTrait:
    _wrapped: bool

    def run(self) -> None:
        """Executa o método da requisição, se ela for para esta classe.

        A origem cria outra instância quando a classe é outra, o que roda o método duas vezes se uma
        página contém a outra. Aqui quem não é o destino não faz nada.
        """
        params = requisicao_atual().params
        metodo = str(params.get("method") or "")
        if metodo and params.get("class") == self.get_class_name() and metodo_publico(type(self), metodo):
            getattr(self, metodo)(params)

    def set_page_name(self, name: str) -> None:
        self._page_name = name

    def set_page_type(self, type: str) -> None:
        self._page_type = type

    def get_class_name(self) -> str:
        return type(self).__name__

    def set_is_wrapped(self, bool: bool) -> None:
        self._wrapped = bool

    def call_if_exists(self, method: str, param: Any) -> None:
        metodo = getattr(self, method, None)
        if callable(metodo):
            metodo(param)

    def get_page_info(self) -> dict[str, Any]:
        """Campos de `page` no envelope, fora a árvore."""
        return {}
