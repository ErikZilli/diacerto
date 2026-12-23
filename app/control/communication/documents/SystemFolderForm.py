"""Pasta nova.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.cadastro import texto
from app.lib.control.communication.documents.acesso import conferir_nome, minha_pasta, voltar_para_a_lista
from app.lib.control.communication.documents.janela import JanelaDeDocumentos
from app.lib.control.communication.pecas import empilhar
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import usuario_da_sessao
from app.model.communication.documents.SystemFolder import SystemFolder
from nucleo.core.permissao import abre_por_link
from nucleo.database import TTransaction
from nucleo.util.std_class import StdClass
from nucleo.widget.form import THidden


class SystemFolderForm(JanelaDeDocumentos):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar(_t("New folder"))
        self.form.add_fields([THidden("system_folder_parent_id")])
        empilhar(self.form, _t("Name"), texto("name", _t("Name"), True))
        self._salvar(_t("Create"))
        self.add(self.form)

    @abre_por_link
    def on_load(self, param: Any = None) -> None:
        self.form.set_data(StdClass(system_folder_parent_id=(param or {}).get("path")))

    def on_save(self, param: Any = None) -> None:
        self.form.validate()
        dados = self.form.get_data()
        with TTransaction.open("communication"):
            mae = minha_pasta(dados.system_folder_parent_id)
            conferir_nome(dados.name, mae)
            SystemFolder.create(
                {
                    "name": dados.name,
                    "system_folder_parent_id": mae,
                    "system_user_id": usuario_da_sessao(),
                    "in_trash": "N",
                }
            )
        voltar_para_a_lista(filter="my", path=mae or "")
