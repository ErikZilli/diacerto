"""Texto com formatação.

O HTML é limpo ao receber: script, evento e estilo que não seja de texto não chegam ao banco.
A origem só avisa o editor.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from html import escape
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import emitir_comando
from nucleo.core.excecoes import NucleoError
from nucleo.util.html_seguro import TAMANHO, limpar_html
from nucleo.widget.form.tfield import TField


class THtmlEditor(TField):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._height: Any = None
        self._toolbar = True
        self._max_bytes: int | None = None

    def set_size(self, width: Any, height: Any = None) -> None:
        self._size = width
        if height:
            self._height = height

    def get_size(self) -> tuple[Any, Any]:
        return self._size, self._height

    def set_max_length(self, length: int) -> None:
        self._max_length = length if length > 0 else None

    def set_max_bytes(self, size: int) -> None:
        """Limite do HTML gravado, com a formatação e as imagens. O editor avisa antes de enviar."""
        self._max_bytes = size if size > 0 else None

    def disable_toolbar(self) -> None:
        self._toolbar = False

    def get_post_data(self) -> Any:
        valor = super().get_post_data()
        if len(str(valor or "")) > TAMANHO:  # a limpeza cortaria, e a pessoa só veria depois de gravar
            raise NucleoError(AdiantiCoreTranslator.translate("The text is too large. Use smaller images"))
        limpo = limpar_html(valor)
        if self._max_bytes and len(limpo.encode()) > self._max_bytes:
            mensagem = "The text is too large: the limit is ^1 KB, counting images"
            raise NucleoError(AdiantiCoreTranslator.translate(mensagem, self._max_bytes // 1024))
        return limpo

    @staticmethod
    def insert_text(form_name: str, field: str, content: str) -> None:
        """Põe o texto na posição do cursor, sem ler como HTML."""
        emitir_comando("insert_content", form=form_name, field=field, content=escape(content))

    @staticmethod
    def insert_html(form_name: str, field: str, content: str) -> None:
        emitir_comando("insert_content", form=form_name, field=field, content=limpar_html(content))

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "value": limpar_html(self._value) or None,
            "height": self._height,
            "max_length": self._max_length,
            "max_bytes": self._max_bytes,
            "toolbar": None if self._toolbar else False,
        }
