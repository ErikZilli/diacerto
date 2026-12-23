"""Com quem o documento ou a pasta foi compartilhado: grupos e pessoas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.cadastro import lista_de_marcar, marcados
from app.lib.control.communication.documents.acesso import meu, voltar_para_a_lista
from app.lib.control.communication.documents.janela import JanelaDeDocumentos
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import codigo_do_pedido, eh_o_usuario_da_sessao, onde
from app.model.communication.alcance import quem_alcanco
from nucleo.database import TTransaction
from nucleo.util.std_class import StdClass
from nucleo.widget.form import THidden


class Compartilhar(JanelaDeDocumentos):
    _tipo_do_item: str
    _grupo: Any
    _pessoa: Any
    _ligacao: str

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar(_t("Share"), 640)
        with TTransaction.open("permission"):
            grupos = SystemGroup.order_by("name").load()
            alcanco = quem_alcanco()
            alcanco.set_property("order", "name")
            pessoas = [p for p in SystemUser.get_objects(alcanco) if not eh_o_usuario_da_sessao(p.id)]
        colunas = (("id", "Id", "center", "14%"), ("name", _t("Name"), "left", "86%"))
        self._grupos = lista_de_marcar("group_list", colunas, grupos)
        self._pessoas = lista_de_marcar("user_list", colunas, pessoas)
        self._existem = {g.id for g in grupos}, {p.id for p in pessoas}
        self.form.append_page(_t("Groups"))
        self.form.add_fields([THidden("id")])
        self.form.add_fields([self._grupos])
        self.form.append_page(_t("Users"))
        self.form.add_fields([self._pessoas])
        self._salvar()
        self.add(self.form)

    def on_edit(self, param: Any) -> None:
        with TTransaction.open("communication"):
            item = meu(self._tipo_do_item, codigo_do_pedido(param))
            grupos, pessoas = list(item.get_system_groups()), list(item.get_system_users())
        self.form.set_data(StdClass(id=item.id, group_list=grupos, user_list=pessoas))

    def on_save(self, param: Any = None) -> None:
        with TTransaction.open("communication"):
            item = meu(self._tipo_do_item, codigo_do_pedido(param))
            for ligacao, coluna, campo, existem in (
                (self._grupo, "system_group_id", self._grupos, self._existem[0]),
                (self._pessoa, "system_user_id", self._pessoas, self._existem[1]),
            ):
                atuais = onde(ligacao, **{self._ligacao: item.id})
                presas = atuais.get_indexed_array(coluna, "system_unit_ids")
                atuais.delete()
                for id in sorted(existem.intersection(marcados(campo))):
                    # o que veio de quem foi excluído continua só para as unidades daquela pessoa
                    ligacao.create({self._ligacao: item.id, coluna: id, "system_unit_ids": presas.get(id)})
        voltar_para_a_lista()
