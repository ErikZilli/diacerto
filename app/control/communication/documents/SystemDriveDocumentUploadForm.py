"""Envio de arquivo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.cadastro import texto
from app.lib.control.communication.documents.acesso import minha_pasta, voltar_para_a_lista
from app.lib.control.communication.documents.janela import JanelaDeDocumentos
from app.lib.control.communication.pecas import empilhar
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import usuario_da_sessao
from app.model.communication.cota import conferir_cota, dos_envios, tamanho
from app.model.communication.documents.SystemDocument import PASTA, SystemDocument
from app.service.system.SystemDocumentUploaderService import SystemDocumentUploaderService
from nucleo.base import AdiantiFileSaveTrait
from nucleo.core.permissao import abre_por_link
from nucleo.core.relogio import agora_texto
from nucleo.database import TTransaction
from nucleo.util.std_class import StdClass
from nucleo.validator import TRequiredValidator
from nucleo.widget.form import TFile, THidden, TText


class SystemDriveDocumentUploadForm(AdiantiFileSaveTrait, JanelaDeDocumentos):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar(_t("Upload file"))
        arquivo = TFile("filename")
        arquivo.set_allowed_extensions(SystemDocumentUploaderService.EXTENSIONS)
        arquivo.add_validation(_t("File"), TRequiredValidator())
        descricao = TText("description")
        descricao.set_size("100%", 90)
        self.form.add_fields([THidden("system_folder_id")])
        empilhar(self.form, _t("File"), arquivo)
        titulo = texto("title", _t("Title"))
        titulo.set_property("placeholder", _t("Empty uses the file name"))
        empilhar(self.form, _t("Title"), titulo)
        empilhar(self.form, _t("Description"), descricao)
        self._salvar()
        self.add(self.form)

    @abre_por_link
    def on_new(self, param: Any = None) -> None:
        self.form.set_data(StdClass(system_folder_id=(param or {}).get("path")))

    def on_save(self, param: Any = None) -> None:
        self.form.validate()
        dados = self.form.get_data()
        with TTransaction.open("communication"):
            pasta = minha_pasta(dados.system_folder_id)
            conferir_cota(dos_envios(dados.filename) + tamanho(dados.description))
            documento = SystemDocument.create(
                {
                    "title": dados.title or "-",
                    "description": dados.description,
                    "system_folder_id": pasta,
                    "system_user_id": usuario_da_sessao(),
                    "submission_date": agora_texto(),
                    "in_trash": "N",
                }
            )
            self.save_file(documento, dados, "filename", PASTA.as_posix())
            if not dados.title:
                documento.title = str(documento.get_file_name())[:200]
                documento.store()
        voltar_para_a_lista(filter="my", path=pasta or "")
