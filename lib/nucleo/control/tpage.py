"""Página: a classe que o navegador pede e que monta a tela.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Self

from nucleo.control.adianti_controller import AdiantiController
from nucleo.control.adianti_page_control_trait import AdiantiPageControlTrait
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.arquivos import url_de_download
from nucleo.core.contexto import emitir_comando, requisicao_atual
from nucleo.core.excecoes import NucleoError
from nucleo.widget.base.telement import TElement

_CELULARES = (
    "android",
    "iphone",
    "ipad",
    "ipod",
    "mobile",
    "blackberry",
    "opera mini",
    "symbian",
    "windows ce",
)


class TPage(AdiantiPageControlTrait, TElement, AdiantiController):
    LAYOUT = "shell"
    """`shell` tem o menu em volta. `blank` é para login e página pública."""

    def __init__(self, param: Any = None) -> None:
        super().__init__("div")
        self._constructed = True
        self._target_container: str | None = None
        self._curtain_width: str | None = None

    @classmethod
    def create(cls) -> Self:
        """Instância para pôr dentro de outra página: não executa o método da requisição."""
        pagina = cls()
        pagina.set_is_wrapped(True)
        return pagina

    @staticmethod
    def set_page_title(title: str) -> None:
        requisicao_atual().titulo = title

    def set_target_container(self, container: str | None) -> None:
        self._target_container = container

    def get_target_container(self) -> str | None:
        return self._target_container

    def set_curtain_width(self, width: str) -> None:
        self._curtain_width = width

    @staticmethod
    def open_file(file: str | Path, basename: str | None = None) -> None:
        """Baixa um arquivo do servidor. O navegador recebe um endereço assinado, nunca o caminho."""
        emitir_comando("redirect", url=url_de_download(file, basename))

    @staticmethod
    def open_page(page: str) -> None:
        emitir_comando("redirect", url=page)

    @staticmethod
    def is_mobile() -> bool:
        cabecalhos = requisicao_atual().headers
        if "X-Wap-Profile" in cabecalhos or "Profile" in cabecalhos:
            return True
        navegador = cabecalhos.get("User-Agent", "").lower()
        return any(nome in navegador for nome in _CELULARES)

    def get_page_info(self) -> dict[str, Any]:
        opcionais = {"container": self._target_container, "container_width": self._curtain_width}
        return {"layout": self.LAYOUT, **{k: v for k, v in opcionais.items() if v is not None}}

    def _tipo(self) -> str:
        return "TPage"

    def show(self, param: Any = None) -> dict[str, Any] | None:
        if not getattr(self, "_constructed", False):
            raise NucleoError(AdiantiCoreTranslator.translate("You must call ^1 constructor", "TPage"))
        if not self.get_is_wrapped():
            self.run()
        return super().show(param)
