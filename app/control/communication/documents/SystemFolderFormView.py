"""Propriedades da pasta. Só o dono muda o nome.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.cadastro import texto
from app.lib.control.communication.documents.acesso import conferir_nome, meu, que_vejo, voltar_para_a_lista
from app.lib.control.communication.documents.janela import JanelaDeDocumentos
from app.lib.control.communication.pecas import empilhar, ficha
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import codigo_do_pedido, data_e_hora, eh_o_usuario_da_sessao
from nucleo.database import TTransaction
from nucleo.widget.form import THidden


class SystemFolderFormView(JanelaDeDocumentos):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar(_t("Properties"))
        self.form.add_fields([THidden("id")])
        empilhar(self.form, _t("Name"), texto("name", _t("Name"), True))
        self.add(self.form)

    def on_edit(self, param: Any) -> None:
        with TTransaction.open("communication"):
            pasta = que_vejo("folder", codigo_do_pedido(param))
            self.form.set_data(pasta)
            dono = pasta.get_system_user()
        self.form.add_content(
            [
                ficha(
                    (_t("Owner"), dono.name if dono else ""),
                    (_t("Created at"), data_e_hora(pasta.created_at)),
                )
            ]
        )
        if eh_o_usuario_da_sessao(pasta.system_user_id):
            self._salvar()
        else:
            self.form.set_editable(False)

    def on_save(self, param: Any = None) -> None:
        self.form.validate()
        dados = self.form.get_data()
        with TTransaction.open("communication"):
            pasta = meu("folder", codigo_do_pedido(param))
            conferir_nome(dados.name, pasta.system_folder_parent_id, pasta.id)
            pasta.name = dados.name
            pasta.store()
        voltar_para_a_lista()
