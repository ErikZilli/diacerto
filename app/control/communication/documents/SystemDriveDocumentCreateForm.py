"""Documento escrito aqui dentro: texto simples ou com formatação.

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
from app.model.communication.cota import conferir_cota, tamanho
from app.model.communication.documents.SystemDocument import SystemDocument
from nucleo.core.permissao import abre_por_link
from nucleo.core.relogio import agora_texto
from nucleo.database import TTransaction
from nucleo.util.std_class import StdClass
from nucleo.validator import TRequiredValidator
from nucleo.widget.form import THidden, THtmlEditor, TText


class SystemDriveDocumentCreateForm(JanelaDeDocumentos):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._formato = "html" if (param or {}).get("content_type") == "html" else "text"
        self._preparar(_t("New document"), 800)
        conteudo = THtmlEditor("content") if self._formato == "html" else TText("content")
        conteudo.set_size("100%", 300)
        conteudo.add_validation(_t("Content"), TRequiredValidator())
        self.form.add_fields([THidden("system_folder_id"), THidden("content_type")])
        empilhar(self.form, _t("Title"), texto("title", _t("Title"), True))
        empilhar(self.form, _t("Content"), conteudo)
        self._salvar()
        self.add(self.form)

    @abre_por_link
    def on_new(self, param: Any = None) -> None:
        self.form.set_data(StdClass(system_folder_id=(param or {}).get("path"), content_type=self._formato))

    def on_save(self, param: Any = None) -> None:
        self.form.validate()
        dados = self.form.get_data()
        with TTransaction.open("communication"):
            pasta = minha_pasta(dados.system_folder_id)
            conferir_cota(tamanho(dados.content))
            SystemDocument.create(
                {
                    "title": dados.title,
                    "content": dados.content,
                    "content_type": self._formato,
                    "system_folder_id": pasta,
                    "system_user_id": usuario_da_sessao(),
                    "submission_date": agora_texto(),
                    "in_trash": "N",
                }
            )
        voltar_para_a_lista(filter="my", path=pasta or "")
