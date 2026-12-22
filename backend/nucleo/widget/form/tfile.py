"""Envio de um arquivo.

O navegador manda o arquivo antes, para o serviço, e o formulário leva só o código do envio. A origem
confia no caminho que volta do navegador; aqui caminho que veio de fora é recusado.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.arquivos import id_do_arquivo, nome_do_anexo, tamanho_maximo, url_do_anexo
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import NucleoError
from nucleo.util.std_class import to_text
from nucleo.widget.form.acao_do_campo import acao_json, exigir_estatica
from nucleo.widget.form.tfield import TField

_DE_ENVIO = "AdiantiUploaderService"

_DO_CLIENTE = ("file_id", "file_name", "upload_id")


class CampoDeArquivo(TField):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._service: str = _DE_ENVIO
        self._extensions: list[str] | None = None
        self._limit_size: float | None = None
        self._gallery: dict[str, Any] | None = None
        self._popover: dict[str, Any] | None = None
        self._complete_action: TAction | None = None
        self._error_action: TAction | None = None

    def set_service(self, service: str | type) -> None:
        self._service = service if isinstance(service, str) else service.__name__

    def set_allowed_extensions(self, extensions: Iterable[str]) -> None:
        self._extensions = [extensao.lstrip(".").lower() for extensao in extensions]

    def set_limit_upload_size(self, limit: float) -> None:
        """Em MB."""
        self._limit_size = limit

    def enable_image_gallery(self, width: Any = None, height: Any = 100) -> None:
        """Mostra as imagens em miniatura."""
        self._gallery = {nome: valor for nome, valor in (("width", width), ("height", height)) if valor}

    def enable_popover(self, title: str | None = None, content: str = "") -> None:
        """Mostra a imagem maior ao passar o mouse."""
        self._popover = {nome: v for nome, v in (("title", title), ("content", content)) if v}

    def set_complete_action(self, action: TAction) -> None:
        self._complete_action = exigir_estatica(action, f"{type(self).__name__}.set_complete_action")

    def set_error_action(self, action: TAction) -> None:
        self._error_action = exigir_estatica(action, f"{type(self).__name__}.set_error_action")

    def _servico(self) -> dict[str, Any]:
        from nucleo.core.adianti_core_loader import AdiantiCoreLoader

        servico: Any = AdiantiCoreLoader.autoload(self._service)
        if servico is None:
            raise NucleoError(AdiantiCoreTranslator.translate("Class ^1 not found", self._service))
        assinado = servico.assinar(self._name, self._extensions, self._limit_size)
        # o servidor confere a permissão da página do campo, a mesma que está dentro de `signed`
        pagina = str(requisicao_atual().params.get("class") or "")
        classe = pagina if self._service == _DE_ENVIO else self._service
        return {"class": classe, "params": {"signed": assinado}}

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "service": self._servico() if self._editable else None,
            "extensions": self._extensions,
            "limit_size": self._limit_size or tamanho_maximo() // (1024 * 1024),
            "gallery": self._gallery,
            "popover": self._popover,
            "complete_action": acao_json(self._complete_action),
            "error_action": acao_json(self._error_action),
        }


def recebido(valor: Any) -> dict[str, str] | None:
    """O que o navegador mandou, só com as chaves do contrato. Texto (um caminho) é recusado."""
    if valor is None:
        return None
    if not isinstance(valor, dict):
        raise NucleoError(AdiantiCoreTranslator.translate("Invalid request"))
    return {chave: to_text(valor[chave]) for chave in _DO_CLIENTE if valor.get(chave)}


def guardado(valor: Any, id_: Any = None) -> dict[str, Any] | None:
    """O que o campo mostra. `valor` é o caminho gravado no banco ou um valor já no formato do contrato.

    Sem `url` se o caminho não for de um anexo que o envio registrou: a coluna pode ter sido gravada como
    texto por outra tela.
    """
    if not valor or isinstance(valor, Mapping):
        return dict(valor) if valor else None
    caminho = to_text(valor)
    nome = nome_do_anexo(caminho) or caminho.replace("\\", "/").rsplit("/", 1)[-1]
    identificador = id_do_arquivo(caminho) if id_ is None else to_text(id_)
    campo = {"file_id": identificador, "file_name": nome}
    url = url_do_anexo(caminho)
    return {**campo, "url": url} if url else campo


class TFile(CampoDeArquivo):
    def set_value(self, value: Any) -> None:
        """Caminho do arquivo no servidor, ou `{file_id, file_name, url?}`."""
        super().set_value(guardado(value))

    def get_post_data(self) -> Any:
        valor = super().get_post_data()
        return valor if valor == "" else recebido(valor)
