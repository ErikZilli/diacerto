"""Edição de texto: o escrito aqui dentro e o arquivo `.txt`, `.sql`, `.html`, `.csv` ou `.md`.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.documents.acesso import eh_html, eh_texto, ler_texto, meu
from app.lib.control.communication.pecas import empilhar
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import codigo_do_pedido
from app.model.communication.cota import conferir_cota, tamanho
from app.model.communication.documents.SystemDocument import SystemDocument
from nucleo.control import TAction, TPage, TWindow
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.excecoes import NucleoError
from nucleo.database import TTransaction
from nucleo.util.std_class import StdClass
from nucleo.widget.dialog import TToast
from nucleo.widget.form import THidden, THtmlEditor, TText
from nucleo.wrapper import BootstrapFormBuilder


class SystemTextDocumentEditor(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_target_container("adianti_right_panel")
        self.set_page_title(_t("Edit"))
        self.form = BootstrapFormBuilder("form_text_editor")
        self.form.add_fields([THidden("id")])
        salvar = self.form.add_action(_t("Save"), TAction([self, "on_save"], {"static": "1"}), "fas:check")
        salvar.add_style_class("btn-primary")
        self.add(self.form)

    def _abrir(self, param: Any) -> SystemDocument:
        documento: SystemDocument = meu("file", codigo_do_pedido(param))
        if not eh_texto(documento):
            raise NucleoError(_t("This operation is not allowed"))
        campo = THtmlEditor("text") if eh_html(documento) else TText("text")
        campo.set_size("100%", 460)
        empilhar(self.form, str(documento.title or _t("Content")), campo)
        return documento

    def on_edit(self, param: Any) -> None:
        with TTransaction.open("communication"):
            documento = self._abrir(param)
            self.form.set_data(StdClass(id=documento.id, text=ler_texto(documento)))

    def on_save(self, param: Any = None) -> None:
        with TTransaction.open("communication"):
            documento = self._abrir(param)
            novo = str(self.form.get_data().text or "")
            arquivo = documento.get_file()
            antes = arquivo.stat().st_size if arquivo is not None else tamanho(documento.content)
            conferir_cota(tamanho(novo) - antes)
            if arquivo is not None:
                arquivo.write_bytes(novo.encode("utf-8"))
            else:
                documento.content = novo
                documento.store()
        TToast.show("success", _t("Record saved"))
        for aberta in ("SystemTextDocumentEditor", "SystemDriveList"):  # o editor e a versão antiga
            TWindow.close_window_by_name(aberta)
        AdiantiCoreApplication.load_page("SystemDriveList", "on_view", {"id": documento.id})
