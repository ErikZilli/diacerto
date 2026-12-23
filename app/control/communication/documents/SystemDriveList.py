"""Documentos: meus, compartilhados comigo, favoritos e lixeira, em pastas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from functools import partial
from typing import Any

from app.lib.control.communication.documents.acesso import (
    eh_html,
    eh_texto,
    extensao,
    icone_do,
    ler_texto,
    meu,
    minha_pasta,
    no_lixo,
    que_vejo,
    quem_sou,
)
from app.lib.control.communication.pecas import TextoRico, duas_colunas, lista_de_links
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import codigo_do_pedido, eh_o_usuario_da_sessao, onde, usuario_da_sessao
from app.model.communication.documents.SystemDocument import SystemDocument
from app.model.communication.documents.SystemDocumentBookmark import SystemDocumentBookmark
from app.model.communication.documents.SystemDocumentGroup import SystemDocumentGroup
from app.model.communication.documents.SystemDocumentUser import SystemDocumentUser
from app.model.communication.documents.SystemFolder import SystemFolder
from app.model.communication.documents.SystemFolderBookmark import SystemFolderBookmark
from app.model.communication.documents.SystemFolderGroup import SystemFolderGroup
from app.model.communication.documents.SystemFolderUser import SystemFolderUser
from app.service.system.SystemDocumentUploaderService import IMAGES
from nucleo.control import TAction, TPage
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.arquivos import url_do_anexo
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import NaoEncontradoError, NucleoError, PermissaoNegadaError
from nucleo.core.permissao import abre_por_link
from nucleo.database import TTransaction
from nucleo.registry import TSession
from nucleo.util.std_class import StdClass
from nucleo.widget.base import TElement
from nucleo.widget.container import THBox, TPanelGroup
from nucleo.widget.dialog import TQuestion, TToast
from nucleo.widget.form import TButton, TEntry, TForm
from nucleo.widget.util import TActionLink, TBreadCrumb, TDropDown, TIconView

_LUGAR = "SystemDriveList_lugar"
_VISOES = {
    "my": ("My documents", "fas:box-archive"),
    "shared": ("Shared with me", "fas:share-nodes"),
    "bookmark": ("Bookmarks", "far:star"),
    "trash": ("Trash", "far:trash-can"),
}
_FAVORITOS = {
    "file": (SystemDocumentBookmark, "system_document_id"),
    "folder": (SystemFolderBookmark, "system_folder_id"),
}
_COMPARTILHADOS = {
    "file": (SystemDocumentUser, SystemDocumentGroup, "document_id"),
    "folder": (SystemFolderUser, SystemFolderGroup, "system_folder_id"),
}


def _cabe(metodo: str, do_dono: bool, da_lixeira: bool, objeto: Any) -> bool:
    """A opção aparece no menu deste item?"""
    if objeto.type == "folder_back" or objeto.lixo != da_lixeira or (do_dono and not objeto.meu):
        return False
    return {"on_bookmark": not objeto.favorito, "on_remove_bookmark": bool(objeto.favorito)}.get(metodo, True)


class SystemDriveList(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Documents"))

    def show(self, param: Any = None) -> dict[str, Any] | None:
        if not requisicao_atual().params.get("method"):
            self.on_reload(param)
        return super().show(param)

    # --- onde estou ---

    def on_reload(self, param: Any = None) -> None:
        """Onde a pessoa estava. A pasta pode ter sumido nesse meio tempo."""
        visao, pasta, nome = TSession.get_value(_LUGAR) or ("my", None, "")
        try:
            self._mostrar(visao, pasta, nome)
        except NaoEncontradoError:
            self._mostrar(visao)

    @abre_por_link
    def on_load(self, param: Any = None) -> None:
        pedido = param or {}
        visao = pedido.get("filter") or (TSession.get_value(_LUGAR) or ("my",))[0]
        self._mostrar(str(visao), codigo_do_pedido(pedido, "path") if pedido.get("path") else None)

    def on_search(self, param: Any = None) -> None:
        """Procura no título, em todas as pastas da visão aberta."""
        visao = (TSession.get_value(_LUGAR) or ("my",))[0]
        self._mostrar(visao, None, str((param or {}).get("name") or "").strip())

    def _mostrar(self, visao: str, id_da_pasta: int | None = None, nome: str = "") -> None:
        visao = visao if visao in _VISOES else "my"
        with TTransaction.open("communication"):
            pasta = que_vejo("folder", id_da_pasta) if id_da_pasta else None
            if pasta is not None and no_lixo(pasta):
                raise NaoEncontradoError(_t("Record not found"))
            visiveis = SystemFolder.get_folders(*quem_sou())
            itens = [
                item
                for modelo in (SystemFolder, SystemDocument)
                for item in self._procurar(modelo, visao, pasta, nome, visiveis)
            ]
            objetos = self._objetos(itens)
            caminho = self._caminho(visao, pasta, nome, visiveis)
        TSession.set_value(_LUGAR, [visao, pasta.id if pasta else None, nome])
        if pasta is not None:
            volta = StdClass(
                type="folder_back", id=pasta.id, titulo=_t("Back"), icone="fas:chevron-left gray", lixo=False
            )
            objetos.insert(0, self._com_modelo(volta))
        minha = pasta.id if pasta is not None and eh_o_usuario_da_sessao(pasta.system_user_id) else None
        painel = TPanelGroup(_t("Documents"))
        painel.add_header_widget(self._busca(nome))
        painel.add(caminho)
        if objetos:
            painel.add(self._icones(objetos, pode_mover=visao == "my" and not nome))
        if not itens:
            painel.add(TElement.tag("p", _t("No files here"), {"class": "nada-aqui"}))
        self.clear_children()
        self.add(duas_colunas(self._lateral(visao, minha), painel))

    # --- o que aparece ---

    @staticmethod
    def _procurar(modelo: Any, visao: str, pasta: Any, nome: str, visiveis: dict[Any, str]) -> list[Any]:
        eu, grupos = quem_sou()
        tipo, mae, titulo = (
            ("file", "system_folder_id", "title")
            if modelo is SystemDocument
            else ("folder", "system_folder_parent_id", "name")
        )
        if pasta is not None:
            itens = onde(modelo, **{mae: pasta.id}).load()
        elif visao == "bookmark":
            favorito, coluna = _FAVORITOS[tipo]
            ids = onde(favorito, system_user_id=eu).get_indexed_array(coluna)
            itens = [i for i in onde(modelo, id=list(ids)).load() if i.has_permission(eu, grupos)]
        elif visao == "shared":
            pessoa, grupo, coluna = _COMPARTILHADOS[tipo]
            ids = onde(pessoa, system_user_id=eu).get_indexed_array(coluna)
            ids |= onde(grupo, system_group_id=grupos).get_indexed_array(coluna)
            itens = onde(modelo, id=list(ids)).load()
            if nome:  # procurando, vale também o que está dentro das pastas
                itens += onde(modelo, **{mae: list(visiveis)}).load()
            unicos = {i.id: i for i in itens if i.system_user_id != eu}.values()
            itens = [i for i in unicos if i.has_permission(eu, grupos)]  # ainda dividem uma unidade?
        else:
            itens = onde(modelo, system_user_id=eu).load()
            if visao == "my" and not nome:
                itens = [i for i in itens if i[mae] is None]
        if visao == "trash" and pasta is None:
            itens = [i for i in itens if i.in_trash == "Y"]
        else:
            itens = [i for i in itens if not no_lixo(i)]
        if nome:
            itens = [i for i in itens if nome.casefold() in str(i[titulo] or "").casefold()]
        return sorted(itens, key=lambda i: str(i[titulo] or "").casefold())

    def _objetos(self, itens: Iterable[Any]) -> list[Any]:
        eu = usuario_da_sessao()
        saida = []
        for item in itens:
            arquivo = isinstance(item, SystemDocument)
            objeto = StdClass(
                type="file" if arquivo else "folder",
                id=item.id,
                titulo=str((item.title if arquivo else item.name) or ""),
                icone=icone_do(item) if arquivo else "fas:folder orange",
                lixo=item.in_trash == "Y",
                meu=eh_o_usuario_da_sessao(item.system_user_id),
                favorito=item.is_bookmark(eu),
            )
            saida.append(self._com_modelo(objeto))
        return saida

    def _com_modelo(self, objeto: Any) -> Any:
        """O ícone que abre com um clique. O que está na lixeira não abre."""
        acao = TAction([self, "on_open"], {"static": "1", "type": objeto.type, "id": objeto.id})
        link = TActionLink(objeto.titulo, None if objeto.lixo else acao, icon=objeto.icone)
        link.add_style_class("icone-que-abre")
        objeto.modelo = link
        return objeto

    def _icones(self, objetos: list[Any], pode_mover: bool) -> TIconView:
        visao = TIconView()
        visao.set_icon_attribute("icone")
        visao.set_label_attribute("titulo")
        visao.set_template_attribute("modelo")
        visao.set_info_attributes(["type", "id"])
        if pode_mover:
            visao.enable_move_action(
                TAction([self, "on_drag_move"], {"static": "1"}),
                {"type": ["file", "folder"]},
                {"type": ["folder", "folder_back"]},
            )
        for rotulo, metodo, icone, grava, do_dono, da_lixeira in (
            (_t("Open"), "on_open", "far:folder-open", False, False, False),
            (_t("Restore from trash"), "on_remove_trash", "fas:trash-arrow-up blue", True, True, True),
            (_t("Set bookmark"), "on_bookmark", "fas:star orange", True, False, False),
            (_t("Remove from bookmark"), "on_remove_bookmark", "far:star orange", True, False, False),
            (_t("Share"), "on_share", "fas:share-nodes green", False, True, False),
            (_t("Properties"), "on_properties", "fas:gear blue", False, False, False),
            (_t("Send to trash"), "on_trash", "far:trash-can red", True, True, False),
            (_t("Permanently delete"), "on_permanently_delete", "fas:xmark red", False, True, True),
        ):
            acao = TAction([self, metodo], {"static": "1"})
            if grava:
                acao.set_post()
            quando = partial(_cabe, metodo, do_dono, da_lixeira)
            visao.add_context_menu_option(rotulo, acao, icone, quando)
        for objeto in objetos:
            propriedades: Any = visao.add_item(objeto)
            propriedades.id = f"{objeto.type}_{objeto.id}"
        return visao

    def _caminho(self, visao: str, pasta: Any, nome: str, visiveis: dict[Any, str]) -> TBreadCrumb:
        caminho = TBreadCrumb()
        inicio = TAction([self, "on_load"], {"filter": visao})
        caminho.add_item(_t(_VISOES[visao][0]), not pasta and not nome, inicio)
        if nome:
            caminho.add_item(_t("Search: ^1", nome), True)
        elif pasta is not None:
            degraus = []
            for degrau in pasta.daqui_para_cima():
                if degrau.id not in visiveis:
                    break  # a de fora não foi compartilhada: nem o nome aparece
                degraus.append(degrau)
            for degrau in reversed(degraus):
                acao = TAction([self, "on_load"], {"path": degrau.id})
                caminho.add_item(str(degrau.name), degrau.id == pasta.id, acao)
        return caminho

    def _busca(self, nome: str) -> TForm:
        campo = TEntry("name")
        campo.set_property("aria-label", _t("Search"))
        campo.set_property("placeholder", _t("Search"))
        campo.set_size(170)
        campo.set_value(nome)
        procurar = TButton.create("find", [self, "on_search"], "", "fas:search")
        procurar.set_tip(_t("Find"))
        procurar.set_default()
        form = TForm("form_document_list")
        form.add_field(campo)
        form.add_field(procurar)
        form.add(THBox.pack(campo, procurar))
        return form

    def _lateral(self, visao: str, pasta: Any) -> TElement:
        """Os botões gravam na pasta aberta, se ela for da pessoa. Senão, na raiz dela."""
        lugar = {"path": pasta or ""}
        enviar = TActionLink(
            _t("Upload file"), TAction(["SystemDriveDocumentUploadForm", "on_new"], lugar), icon="fas:upload"
        )
        enviar.add_style_class("btn btn-primary")
        nova = TActionLink(
            _t("New folder"), TAction(["SystemFolderForm", "on_load"], lugar), icon="fas:folder-plus"
        )
        nova.add_style_class("btn btn-default")
        escrever = TDropDown(_t("New document"), "fas:plus")
        for rotulo, formato, icone in (
            (_t("Plain text"), "text", "far:file-lines"),
            (_t("Formatted text"), "html", "far:file-code"),
        ):
            acao = TAction(["SystemDriveDocumentCreateForm", "on_new"], {**lugar, "content_type": formato})
            escrever.add_action(rotulo, acao, icone)
        painel = TPanelGroup(_t("Files"))
        painel.add(
            enviar,
            nova,
            escrever,
            lista_de_links(
                (_t(rotulo), icone, TAction([self, "on_load"], {"filter": chave}), chave == visao)
                for chave, (rotulo, icone) in _VISOES.items()
            ),
        )
        coluna = TElement.tag("div", None, {"class": "coluna-lateral"})
        coluna.add(painel)
        return coluna

    # --- abrir ---

    def on_open(self, param: Any) -> None:
        tipo, id = str(param.get("type")), codigo_do_pedido(param)
        with TTransaction.open("communication"):
            item = que_vejo("folder" if tipo == "folder_back" else tipo, id)
            if tipo == "folder_back":
                AdiantiCoreApplication.load_page("SystemDriveList", "on_load", {"path": self._de_fora(item)})
            elif tipo == "folder":
                AdiantiCoreApplication.load_page("SystemDriveList", "on_load", {"path": id})
            elif eh_texto(item) or extensao(item) in IMAGES:
                AdiantiCoreApplication.load_page("SystemDriveList", "on_view", {"id": id})
            else:
                TPage.open_page(self._endereco(item))

    @staticmethod
    def _de_fora(pasta: SystemFolder) -> Any:
        """A pasta de fora, se a pessoa pode ver."""
        mae = pasta.get_system_folder_parent()
        return mae.id if mae is not None and mae.has_permission(*quem_sou()) else ""

    @staticmethod
    def _endereco(documento: SystemDocument) -> str:
        """Só para quem pediu, por uma hora e enquanto tiver acesso."""
        conferir = ("SystemDriveList", "conferir_download", documento.id)
        endereco = url_do_anexo(str(documento.filename), conferir)
        if endereco is None or documento.get_file() is None:
            raise NaoEncontradoError(_t("File not found"))
        return endereco

    @staticmethod
    def conferir_download(param: Any) -> None:
        """Roda a cada download: parar de compartilhar derruba o link que a pessoa já tinha."""
        with TTransaction.open("communication"):
            que_vejo("file", codigo_do_pedido(param))

    def on_view(self, param: Any) -> None:
        """O conteúdo ao lado: texto ou imagem. O resto é baixado."""
        self.set_target_container("adianti_right_panel")
        with TTransaction.open("communication"):
            documento = que_vejo("file", codigo_do_pedido(param))
        self.set_page_title(_t("Document"))
        painel = TPanelGroup(str(documento.title or ""))
        if eh_o_usuario_da_sessao(documento.system_user_id) and eh_texto(documento):
            editar = TAction(["SystemTextDocumentEditor", "on_edit"], {"id": documento.id})
            painel.add_header_action_link(_t("Edit"), editar, "far:pen-to-square")
        if documento.filename:
            baixar = TElement.tag("a", _t("Download"), {"href": self._endereco(documento), "class": "link"})
            painel.add_header_widget(baixar)
        if extensao(documento) in IMAGES:
            atributos = {"src": self._endereco(documento), "alt": str(documento.title or "")}
            painel.add(TElement.tag("img", None, {**atributos, "class": "imagem-aberta"}))
        elif eh_texto(documento):
            texto = ler_texto(documento)
            corpo = TextoRico(texto) if eh_html(documento) else TElement.tag("pre", texto)
            painel.add(corpo)
        else:
            painel.add(TElement.tag("p", _t("Download the file to see it"), {"class": "nada-aqui"}))
        self.add(painel)

    def on_properties(self, param: Any) -> None:
        self._abrir_janela(param, "SystemDocumentFormWindow", "SystemFolderFormView")

    def on_share(self, param: Any) -> None:
        self._abrir_janela(param, "SystemDocumentShareForm", "SystemFolderShareForm")

    @staticmethod
    def _abrir_janela(param: Any, do_arquivo: str, da_pasta: str) -> None:
        tela = da_pasta if param.get("type") == "folder" else do_arquivo
        AdiantiCoreApplication.load_page(tela, "on_edit", {"id": codigo_do_pedido(param)})

    # --- mudar ---

    @staticmethod
    def _recarregar(aviso: str) -> None:
        TToast.show("success", aviso)
        AdiantiCoreApplication.load_page("SystemDriveList", "on_reload")

    def on_bookmark(self, param: Any) -> None:
        self._favoritar(param, True)

    def on_remove_bookmark(self, param: Any) -> None:
        self._favoritar(param, False)

    def _favoritar(self, param: Any, por: bool) -> None:
        with TTransaction.open("communication"):
            item = que_vejo(param.get("type"), codigo_do_pedido(param))
            modelo, coluna = _FAVORITOS[str(param["type"])]
            chave = {coluna: item.id, "system_user_id": usuario_da_sessao()}
            onde(modelo, **chave).delete()  # dois cliques não deixam dois
            if por:
                modelo.create(chave)
        self._recarregar(_t("Added to bookmarks") if por else _t("Removed from bookmarks"))

    def on_trash(self, param: Any) -> None:
        with TTransaction.open("communication"):
            item = meu(param.get("type"), codigo_do_pedido(param))
            item.in_trash = "Y"
            item.store()
        self._recarregar(_t("Sent to trash"))

    def on_remove_trash(self, param: Any) -> None:
        """Volta para a pasta de antes. Se ela também está na lixeira, volta para a raiz."""
        with TTransaction.open("communication"):
            item = meu(param.get("type"), codigo_do_pedido(param))
            item.in_trash = "N"
            if no_lixo(item):
                item["system_folder_id" if param["type"] == "file" else "system_folder_parent_id"] = None
            item.store()
        self._recarregar(_t("Restored"))

    def on_permanently_delete(self, param: Any) -> None:
        with TTransaction.open("communication"):
            self._na_lixeira(param)
        pergunta = _t("Do you really want to delete ?")
        if param["type"] == "folder":
            pergunta += " " + _t("This will remove all the contents of the folder")
        chave = {"static": "1", "type": param["type"], "id": param["id"]}
        excluir = TAction([self, "permanently_delete"], chave)
        excluir.set_post()
        TQuestion(pergunta, excluir)

    def permanently_delete(self, param: Any) -> None:
        with TTransaction.open("communication"):
            self._na_lixeira(param).delete()
        self._recarregar(_t("Record deleted"))

    @staticmethod
    def _na_lixeira(param: Any) -> Any:
        item = meu(param.get("type"), codigo_do_pedido(param))
        if item.in_trash != "Y":
            raise PermissaoNegadaError(_t("Permission denied"))
        return item

    def on_drag_move(self, param: Any) -> None:
        """Para dentro de uma pasta, ou para fora da pasta aberta. Só entre as da própria pessoa."""
        with TTransaction.open("communication"):
            item = meu(param.get("source_type"), codigo_do_pedido(param, "source_id"))
            alvo = meu("folder", codigo_do_pedido(param, "target_id"))
            mae = alvo.get_system_folder_parent() if param.get("target_type") == "folder_back" else alvo
            destino = minha_pasta(mae.id if mae else None)
            if isinstance(item, SystemFolder):
                if mae is not None and item.id in [p.id for p in mae.daqui_para_cima()]:
                    raise NucleoError(_t("This operation is not allowed"))
                item.system_folder_parent_id = destino
            else:
                item.system_folder_id = destino
            item.store()
        self._recarregar(_t("Sent to ^1", mae.name if mae else _t("My documents")))
