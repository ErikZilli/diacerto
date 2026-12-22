"""O que TCardView, TKanban, TTimeline, TFullCalendar e TGantt repetem na origem."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from nucleo.database import TTransaction
from nucleo.widget.base.telement import TElement
from nucleo.widget.util.comum import conteudo, conteudo_do_arquivo


class ComModelo(TElement):
    """Conteúdo de cada item por arquivo, por texto com `{campo}` ou por função."""

    def __init__(self) -> None:
        super().__init__("div")
        self._template_path: str | Path | None = None
        self._item_template: Any = None
        self._item_template_callback: Callable[[Any], Any] | None = None
        self._item_database: str | None = None

    def set_template_path(self, path: str | Path) -> None:
        self._template_path = path

    def set_item_template(self, template: Any) -> None:
        self._item_template = template

    def set_item_template_callback(self, callback: Callable[[Any], Any]) -> None:
        """A função recebe o objeto e devolve um componente ou um texto de modelo com `{campo}`."""
        self._item_template_callback = callback

    def set_item_database(self, database: str) -> None:
        """Banco aberto enquanto os itens são desenhados, para `{cidade->nome}` poder ler."""
        self._item_database = database

    @contextmanager
    def _transacao(self) -> Iterator[None]:
        if not self._item_database:
            yield
            return
        with TTransaction.open(self._item_database):
            yield

    def _pelo_modelo(self, objeto: Any) -> list[Any] | None:
        """None se nenhum modelo foi definido."""
        if self._template_path:
            return conteudo_do_arquivo(self._template_path, objeto)
        if self._item_template_callback:
            return conteudo(self._item_template_callback(objeto), objeto)
        return conteudo(self._item_template, objeto) if self._item_template else None


class ComFormularios(TElement):
    """Formulários de busca e de edição ligados à peça, e dados livres para os controles."""

    def __init__(self, tagname: str = "div") -> None:
        super().__init__(tagname)
        self._search_form: Any = None
        self._edit_form: Any = None
        self._metadata: dict[str, Any] = {}

    def set_search_form(self, search_form: Any) -> None:
        self._search_form = search_form

    def get_search_form(self) -> Any:
        return self._search_form

    def set_edit_form(self, edit_form: Any) -> None:
        self._edit_form = edit_form

    def get_edit_form(self) -> Any:
        return self._edit_form

    def set_metadata(self, metadata: str, value: Any) -> None:
        self._metadata[metadata] = value

    def get_metadata(self, metadata: str) -> Any:
        return self._metadata.get(metadata)
