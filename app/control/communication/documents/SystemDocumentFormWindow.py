"""Propriedades do documento. Só o dono muda.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.cadastro import texto
from app.lib.control.communication.documents.acesso import meu, que_vejo, voltar_para_a_lista
from app.lib.control.communication.documents.janela import JanelaDeDocumentos
from app.lib.control.communication.pecas import empilhar, ficha
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import codigo_do_pedido, data_e_hora, eh_o_usuario_da_sessao
from app.model.communication.cota import conferir_cota, tamanho
from nucleo.database import TTransaction
from nucleo.widget.form import THidden, TText


class SystemDocumentFormWindow(JanelaDeDocumentos):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar(_t("Properties"))
        descricao = TText("description")
        descricao.set_size("100%", 110)
        self.form.add_fields([THidden("id")])
        empilhar(self.form, _t("Title"), texto("title", _t("Title"), True))
        empilhar(self.form, _t("Description"), descricao)
        self.add(self.form)

    def on_edit(self, param: Any) -> None:
        with TTransaction.open("communication"):
            documento = que_vejo("file", codigo_do_pedido(param))
            self.form.set_data(documento)
            dono = documento.get_system_user()
        self.form.add_content(
            [
                ficha(
                    (_t("File"), documento.get_file_name()),
                    (_t("Owner"), dono.name if dono else ""),
                    (_t("Submission date"), data_e_hora(documento.submission_date)),
                )
            ]
        )
        if eh_o_usuario_da_sessao(documento.system_user_id):
            self._salvar()
        else:
            self.form.set_editable(False)

    def on_save(self, param: Any = None) -> None:
        self.form.validate()
        dados = self.form.get_data()
        with TTransaction.open("communication"):
            documento = meu("file", codigo_do_pedido(param))
            conferir_cota(tamanho(dados.description) - tamanho(documento.description))
            documento.title, documento.description = dados.title, dados.description
            documento.store()
        voltar_para_a_lista()
