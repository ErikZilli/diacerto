"""Regras de negócio dos modelos do template, nos dois bancos."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

import app.model.communication.documents.SystemDocument as modulo_documento
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemPermission import SystemPermission
from app.model.admin.SystemPreference import SystemPreference
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemRole import SystemRole
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserGroup import SystemUserGroup
from app.model.admin.SystemUserOldPassword import SystemUserOldPassword
from app.model.apoio import transacao
from app.model.communication.documents.SystemDocument import SystemDocument
from app.model.communication.documents.SystemDocumentBookmark import SystemDocumentBookmark
from app.model.communication.documents.SystemDocumentGroup import SystemDocumentGroup
from app.model.communication.documents.SystemDocumentUser import SystemDocumentUser
from app.model.communication.documents.SystemFolder import SystemFolder
from app.model.communication.documents.SystemFolderBookmark import SystemFolderBookmark
from app.model.communication.documents.SystemFolderGroup import SystemFolderGroup
from app.model.communication.documents.SystemFolderUser import SystemFolderUser
from app.model.communication.messages.SystemMessage import SystemMessage
from app.model.communication.messages.SystemMessageTag import SystemMessageTag
from app.model.communication.pages.SystemWikiPage import SystemWikiPage
from app.model.communication.pages.SystemWikiTag import SystemWikiTag
from app.model.communication.posts.SystemPost import SystemPost
from app.model.communication.posts.SystemPostComment import SystemPostComment
from app.model.communication.posts.SystemPostLike import SystemPostLike
from app.model.communication.posts.SystemPostTag import SystemPostTag
from app.model.communication.SystemNotification import SystemNotification
from app.model.log.SystemChangeLog import SystemChangeLog
from app.model.log.SystemChangeLogTrait import SystemChangeLogTrait
from app.model.log.SystemRequestLog import SystemRequestLog
from nucleo.control import TAction, TPage
from nucleo.core import AdiantiApplicationConfig, NucleoError
from nucleo.core.excecoes import PermissaoNegadaError
from nucleo.database import TRecord, TTransaction
from nucleo.registry import TSession
from tests.apoio_app import bancos, bancos_vazios

pytestmark = pytest.mark.usefixtures("bancos")


def usuario(login: str = "ana", **dados: Any) -> SystemUser:
    return SystemUser.create({"name": login.title(), "login": login, "active": "Y", **dados})


# --- entrada -------------------------------------------------------------------------------------------


def test_authenticate() -> None:
    with TTransaction.open("permission"):
        ana = usuario(password=SystemUser.password_hash("Certa#1"))
        assert SystemUser.authenticate("ana", "Certa#1").id == ana.id
        usuario("semsenha")
        mensagens = set()
        for login, senha in (
            ("ana", "errada"),
            ("ninguem", "Certa#1"),
            ("semsenha", ""),
            ("", ""),
            ("ANA", "Certa#1"),
        ):
            with pytest.raises(NucleoError) as erro:
                SystemUser.authenticate(login, senha)
            mensagens.add(str(erro.value))
        assert mensagens == {"Usuário não encontrado ou senha incorreta"}


def test_usuario_inativo_nao_entra_e_so_sabe_disso_quem_acerta_a_senha() -> None:
    with TTransaction.open("permission"):
        usuario(password=SystemUser.password_hash("Certa#1"), active="N")
        with pytest.raises(NucleoError, match="Usuário inativo"):
            SystemUser.authenticate("ana", "Certa#1")
        with pytest.raises(NucleoError, match="senha incorreta"):
            SystemUser.authenticate("ana", "errada")
        with pytest.raises(NucleoError, match="Usuário inativo"):
            SystemUser.validate("ana")


def test_hash_antigo_e_refeito_na_entrada(monkeypatch: pytest.MonkeyPatch) -> None:
    import app.lib.util.senha as senha

    with TTransaction.open("permission"):
        with monkeypatch.context() as antigo:  # `undo` desfaria também os bancos do teste
            antigo.setattr(senha, "_P", 1)
            antigo.setattr(senha, "_PREFIXO", "$scrypt$16384$8$1$")
            fraco = senha.gerar_hash("Certa#1")
        ana = usuario(password=fraco)
        SystemUser.authenticate("ana", "Certa#1")
        novo = SystemUser(ana.id).password
        assert novo != fraco and novo.startswith("$scrypt$16384$8$5$")


@pytest.mark.parametrize(
    "guardado", ["", "Certa#1", "$2y$10$abc", "0cc175b9c0f1b6a831c399e269772661", "$scrypt$x$8$5$a$b"]
)
def test_hash_de_outro_tipo_nunca_confere(guardado: str) -> None:
    with TTransaction.open("permission"):
        usuario(password=guardado)
        with pytest.raises(NucleoError, match="senha incorreta"):
            SystemUser.authenticate("ana", "a")


@pytest.mark.parametrize("texto", ["(SELECT login FROM system_users)", "NOESC:login", "{session.userid}"])
def test_login_digitado_nunca_vira_sql(texto: str) -> None:
    with TTransaction.open("permission"):
        usuario()
        assert SystemUser.new_from_login(texto) is None
        assert SystemUser.new_from_email(texto, case_sensitive=False) is None


def test_procurar_usuario() -> None:
    with TTransaction.open("permission"):
        ana = usuario(email="Ana@X.com", custom_code="A1")
        assert SystemUser.new_from_login("ANA") is None
        assert SystemUser.new_from_login("ANA", case_sensitive=False).id == ana.id
        assert SystemUser.new_from_email("ana@x.com") is None
        assert SystemUser.new_from_email("ana@x.com", case_sensitive=False).id == ana.id
        assert SystemUser.new_from_custom_code("A1").id == ana.id
        assert SystemUser.new_from_custom_code("") is None


def test_login_e_unico() -> None:
    with pytest.raises(NucleoError), TTransaction.open("permission"):
        usuario()
        usuario()


# --- grupos, papéis e permissão ------------------------------------------------------------------------


def acessos() -> tuple[SystemUser, dict[str, Any]]:
    ana = usuario()
    vendas, fiscal = (SystemGroup.create({"name": n}) for n in ("Vendas", "Fiscal"))
    a, b, c = (
        SystemProgram.create({"name": n, "controller": k})
        for n, k in (("Zeta", "AList"), ("Beta", "BList"), ("Alfa", "CList"))
    )
    vendas.add_system_program(a)
    fiscal.add_system_program(a)
    fiscal.add_system_program(b)
    ana.add_system_user_group(vendas)
    ana.add_system_user_group(fiscal)
    ana.add_system_user_program(c)
    return ana, {"vendas": vendas, "fiscal": fiscal, "a": a, "b": b, "c": c}


def test_programas_do_usuario() -> None:
    with TTransaction.open("permission"):
        ana, _ = acessos()
        assert ana.get_programs() == {"AList": True, "BList": True, "CList": True}
        assert list(ana.get_programs_list().items()) == [
            ("CList", "Alfa"),
            ("BList", "Beta"),
            ("AList", "Zeta"),
        ]
        assert [p.controller for p in ana.get_all_programs()] == ["AList", "BList", "CList"]  # sem repetir
        assert usuario("bia").get_programs() == {}


def test_metodo_restrito_por_papel() -> None:
    with TTransaction.open("permission"):
        ana, x = acessos()
        gerente, caixa = (SystemRole.create({"name": n, "custom_code": n[0]}) for n in ("Gerente", "Caixa"))
        x["a"].add_system_method_role("on_delete", gerente)
        x["a"].add_system_method_role("on_edit", gerente)
        x["a"].add_system_method_role("on_edit", caixa)
        ana.add_system_user_role(caixa)
        assert ana.get_methods() == {"AList": {"on_delete": False, "on_edit": True}, "BList": {}, "CList": {}}
        assert ana.get_system_user_role_ids() == [caixa.id]
        assert ana.get_system_user_role_codes(as_string=True) == "C"
        TSession.set_value("logged", True)
        TSession.set_value("programs", ana.get_programs())
        TSession.set_value("methods", ana.get_methods())
    assert SystemPermission.check_permission("AList")
    assert SystemPermission.check_permission("AList", "on_edit")
    assert not SystemPermission.check_permission("AList", "on_delete")
    assert not SystemPermission.check_permission("OutraList")
    assert SystemPermission.check_permission("LoginForm")


def test_grupos_do_usuario() -> None:
    with TTransaction.open("permission"):
        ana, x = acessos()
        bia = usuario("bia")
        bia.add_system_user_group(x["vendas"])
        assert ana.check_in_group(x["fiscal"]) and not bia.check_in_group(x["fiscal"])
        assert [u.login for u in SystemUser.get_in_groups([x["vendas"], x["fiscal"]])] == ["ana", "bia"]
        assert SystemUser.get_in_groups([]) == []
        assert ana.get_system_user_group_names() == "Vendas,Fiscal"
        assert ana.get_system_user_group_ids(as_string=True) == "1,2"
        assert [u.login for u in x["vendas"].get_system_users()] == ["ana", "bia"]
        assert [g.name for g in x["a"].get_system_groups()] == ["Vendas", "Fiscal"]
        assert SystemProgram.find_by_controller("BList").id == x["b"].id
        assert SystemProgram.find_by_controller("Nada") is None


def test_clonar_usuario_leva_os_acessos_e_nao_a_senha() -> None:
    with TTransaction.open("permission"):
        ana, x = acessos()
        ana.add_system_user_unit(SystemUnit.create({"name": "A"}))
        ana.password, ana.otp_secret, ana.accepted_term_policy = SystemUser.password_hash("Certa#1"), "S", "Y"
        ana.store()
        original = ana.id
        ana.clone_user()
        assert ana.id != original
        copia = SystemUser(ana.id)
        assert (copia.name, copia.login) == ("Ana (clone)", "ana-clone")
        assert (copia.password, copia.otp_secret, copia.accepted_term_policy) == (None, None, None)
        assert copia.get_programs() == SystemUser(original).get_programs()
        assert copia.get_system_user_unit_ids() == [1]
        outra = SystemUser(original)
        outra.clone_user()
        assert outra.login == "ana-clone-2"


def test_clonar_grupo_e_apagar() -> None:
    with TTransaction.open("permission"):
        ana, x = acessos()
        copia = SystemGroup(x["fiscal"].id)
        copia.clone_group()
        assert copia.name == "Fiscal (clone)"
        assert [p.controller for p in copia.get_system_programs()] == ["AList", "BList"]
        assert [u.login for u in copia.get_system_users()] == ["ana"]
        x["vendas"].delete()
        SystemProgram().delete(x["c"].id)
        assert ana.get_programs() == {"AList": True, "BList": True}
        ana.delete()
        assert SystemUser.count() == SystemUserGroup.count() == 0


def test_dados_calculados_do_usuario() -> None:
    with TTransaction.open("permission"):
        programa = SystemProgram.create({"name": "Início", "controller": "Home"})
        unidade = SystemUnit.create({"name": "Matriz"})
        ana = usuario(phone="(48) 9 0000-1111", frontpage_id=programa.id, system_unit_id=unidade.id)
        assert (ana.phone_trim, ana.frontpage_name, ana.unit.name) == ("48900001111", "Início", "Matriz")
        bia = usuario("bia")
        assert (bia.phone_trim, bia.frontpage, bia.frontpage_name, bia.unit) == ("", None, None, None)


def test_preferencias() -> None:
    with TTransaction.open("permission"):
        assert SystemPreference.get_preference("mail_from") is None
        SystemPreference.set_preference("mail_from", "a@x.com")
        SystemPreference.set_preference("mail_from", "b@x.com")
        SystemPreference.set_preference("term_policy", "...")
        assert SystemPreference.get_all_preferences() == {"mail_from": "b@x.com", "term_policy": "..."}


def test_senhas_anteriores(relogio: Any) -> None:
    with TTransaction.open("permission"):
        ana = usuario(password=SystemUser.password_hash("Atual#1"))
        SystemUserOldPassword.register(ana.id, "Atual#1")
        assert SystemUserOldPassword.count() == 0  # desligado
        assert not SystemUserOldPassword.need_renewal(ana.id)
        SystemUserOldPassword.validate(ana.id, "Atual#1")

        AdiantiApplicationConfig.get()["general"]["password_renewal_interval"] = 30
        assert SystemUserOldPassword.need_renewal(ana.id)  # nunca trocou
        SystemUserOldPassword.register(ana.id, "Velha#1")
        assert "Velha#1" not in SystemUserOldPassword.first().password
        for repetida in ("Atual#1", "Velha#1"):
            with pytest.raises(NucleoError, match="já usou"):
                SystemUserOldPassword.validate(ana.id, repetida)
        SystemUserOldPassword.validate(ana.id, "Nova#1")
        relogio.momento = datetime(2027, 1, 21, 10, 29)
        assert not SystemUserOldPassword.need_renewal(ana.id)
        relogio.momento = datetime(2027, 1, 21, 10, 30)
        assert SystemUserOldPassword.need_renewal(ana.id)
        ana.delete()
        assert SystemUserOldPassword.count() == 0


# --- comunicação ---------------------------------------------------------------------------------------


@pytest.fixture
def pessoas(bancos: Any) -> tuple[SystemUser, SystemUser]:
    with TTransaction.open("permission"):
        dupla = usuario("ana"), usuario("bia")
    TSession.set_value("userid", dupla[0].id)
    return dupla


def test_mensagem(pessoas: tuple[SystemUser, SystemUser]) -> None:
    ana, bia = pessoas
    with TTransaction.open("communication"):
        enviada = SystemMessage.create(
            {"system_user_id": ana.id, "system_user_to_id": bia.id, "dt_message": "2026-12-22 10:30:00"}
        )
        recebida = SystemMessage.create({"system_user_id": bia.id, "system_user_to_id": ana.id})
        assert (enviada.user_from.login, enviada.user_to.login) == ("ana", "bia")
        assert enviada.user_mixed.login == recebida.user_mixed.login == "bia"
        assert (enviada.date, recebida.date) == ("22/12/2026 10:30", "")
        recebida.check_permission()
        with pytest.raises(PermissaoNegadaError):
            enviada.check_permission()
        for mensagem, tag in ((enviada, "dela"), (recebida, "b"), (recebida, "a")):
            SystemMessageTag.create({"system_message_id": mensagem.id, "tag": tag})
        assert SystemMessageTag.get_tag_list() == [{"tag": "a"}, {"tag": "b"}]
        recebida.delete()
        assert SystemMessageTag.get_tag_list() == []


def test_sem_sessao_ninguem_e_dono() -> None:
    with TTransaction.open("communication"):
        with pytest.raises(PermissaoNegadaError):
            SystemMessage.create({"subject": "x"}).check_permission()
        with pytest.raises(PermissaoNegadaError):
            SystemDocument.create({"title": "x"}).check_permission()


class Caixa(TPage):
    def on_reload(self, param: Any = None) -> None: ...


def test_notificacao(pessoas: tuple[SystemUser, SystemUser], relogio: Any) -> None:
    ana, bia = pessoas
    acao = TAction([Caixa, "on_reload"], {"id": 3})
    SystemNotification.register(bia.id, "Oi", "Texto", acao, "Ver", "far fa-bell")
    with TTransaction.open("communication"):
        SystemNotification.register(bia.id, "Outra", "Texto", "class=X", "Ver", date="2026-01-01 00:00:00")
        primeira, segunda = SystemNotification.order_by("id").load()
        assert primeira.system_user_id == ana.id
        assert primeira.action_url == "class=Caixa&method=on_reload&id=3"
        assert (primeira.dt_message, segunda.dt_message) == ("2026-12-22 10:30:00", "2026-01-01 00:00:00")
        assert (primeira.icon_ok, segunda.icon_ok, primeira.check_style) == ("far:bell", "", "")
        primeira.checked = "Y"
        assert "line-through" in primeira.check_style


def test_transacao_reaproveita_a_do_mesmo_banco() -> None:
    with TTransaction.open("communication") as conn:
        with transacao("communication"):
            assert TTransaction.get() is conn
        with transacao("permission"):
            assert TTransaction.get_database() == "permission"
        assert TTransaction.get() is conn


def test_pagina_e_noticia(pessoas: tuple[SystemUser, SystemUser], relogio: Any) -> None:
    ana, bia = pessoas
    with TTransaction.open("communication"):
        pagina = SystemWikiPage.create({"title": "T", "content": "C"})
        SystemWikiTag.create({"system_wiki_page_id": pagina.id, "tag": "x"})
        pagina = SystemWikiPage(pagina.id)
        assert (pagina.active, pagina.searchable) == ("Y", "Y")
        assert (pagina.author.login, pagina.updater) == ("ana", None)
        assert pagina.date_created == pagina.date_updated == "22/12/2026 10:30"
        assert pagina.get_tags() == {"x": "x"}
        TSession.set_value("userid", bia.id)
        relogio.momento = datetime(2026, 12, 23, 8, 0)
        pagina.store()
        pagina = SystemWikiPage(pagina.id)
        assert (pagina.author.login, pagina.updater.login) == ("ana", "bia")
        assert pagina.date_updated == "23/12/2026 08:00"
        pagina.delete()
        assert SystemWikiPage.count() == SystemWikiTag.count() == 0

        post = SystemPost(SystemPost.create({"title": "T", "content": "C"}).id)
        SystemPostTag.create({"system_post_id": post.id, "tag": "<b>"})
        SystemPostLike.create({"system_post_id": post.id, "system_user_id": bia.id})
        comentario = SystemPostComment.create(
            {"system_post_id": post.id, "system_user_id": ana.id, "comment": "<i>oi</i>"}
        )
        assert (post.count_likes, post.count_comments, post.liked, post.get_liked(ana.id)) == (
            1,
            1,
            True,
            False,
        )
        assert [t.get_children() for t in post.get_tags_formatted()] == [["<b>"]]
        assert comentario.system_post.id == post.id
        data, nome, texto = comentario.get_html_content().get_children()[1].get_children()
        assert nome.get_children() == ["Ana"] and texto == "<i>oi</i>"  # sem interpretar a marcação
        post.delete()
        assert SystemPostLike.count() == SystemPostComment.count() == SystemPostTag.count() == 0


def test_pastas(pessoas: tuple[SystemUser, SystemUser]) -> None:
    ana, bia = pessoas
    with TTransaction.open("communication"):

        def pasta(nome: str, dono: Any, mae: Any = None, **dados: Any) -> SystemFolder:
            return SystemFolder.create(
                {"name": nome, "system_user_id": dono.id, "system_folder_parent_id": mae and mae.id, **dados}
            )

        raiz = pasta("Raiz", ana)
        filha = pasta("Filha", ana, raiz)
        neta = pasta("Neta", bia, filha)
        lixo = pasta("Lixo", ana, in_trash="Y")
        no_lixo = pasta("Dentro", ana, lixo)
        assert SystemFolder.get_folders() == {
            raiz.id: "Raiz",
            filha.id: "Raiz/Filha",
            neta.id: "Raiz/Filha/Neta",
        }
        # sem grupo nenhum a pessoa vê só o que é dela, e não tudo
        assert SystemFolder.get_folders(bia.id, []) == {neta.id: "Raiz/Filha/Neta"}
        assert list(SystemFolder.get_folders(ana.id, [])) == [raiz.id, filha.id, neta.id]
        assert not filha.has_permission(bia.id, [7]) and not neta.is_shared(ana.id, [7])
        SystemFolderGroup.create({"system_folder_id": raiz.id, "system_group_id": 7})
        assert neta.is_shared(99, [7]) and neta.has_permission(99, [7]) and not neta.has_permission(99, [])
        assert list(SystemFolder.get_folders(99, [7])) == [raiz.id, filha.id, neta.id]
        SystemFolderUser.create({"system_folder_id": lixo.id, "system_user_id": 99})
        assert not no_lixo.is_shared(99, []) and no_lixo.is_trashed() and not neta.is_trashed()
        assert raiz.get_system_groups() == {7: 7} and lixo.get_system_users() == {99: 99}
        SystemFolderBookmark.create({"system_folder_id": raiz.id, "system_user_id": bia.id})
        assert raiz.is_bookmark(bia.id) and not raiz.is_bookmark(ana.id)
        assert neta.system_user.login == "bia" and neta.system_folder_parent.id == filha.id

        documento = SystemDocument.create(
            {"title": "D", "system_folder_id": neta.id, "system_user_id": bia.id}
        )
        assert documento.has_permission(99, [7]) and not documento.has_permission(99, [])
        SystemFolder().delete(raiz.id)
        assert [p.id for p in SystemFolder.order_by("id").load()] == [lixo.id, no_lixo.id]
        assert SystemDocument.count() == SystemFolderGroup.count() == SystemFolderBookmark.count() == 0


def test_pasta_dentro_de_si_mesma_nao_trava(pessoas: Any) -> None:
    with TTransaction.open("communication"):
        a = SystemFolder.create({"name": "A"})
        b = SystemFolder.create({"name": "B", "system_folder_parent_id": a.id})
        a.system_folder_parent_id = b.id
        a.store()
        assert not b.is_trashed() and not b.has_permission(1, [1])


def test_documento(
    pessoas: tuple[SystemUser, SystemUser], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ana, bia = pessoas
    monkeypatch.setattr(modulo_documento, "PASTA", tmp_path / "documentos")
    with TTransaction.open("communication"):
        doc = SystemDocument.create({"title": "D", "system_user_id": ana.id, "filename": "a.txt"})
        doc.check_permission()
        assert doc.has_permission(ana.id, []) and not doc.has_permission(bia.id, [])
        assert doc.system_folder is None and doc.system_user.login == "ana"
        SystemDocumentUser.create({"document_id": doc.id, "system_user_id": bia.id})
        SystemDocumentGroup.create({"document_id": doc.id, "system_group_id": 3})
        SystemDocumentBookmark.create({"system_document_id": doc.id, "system_user_id": bia.id})
        assert doc.has_permission(bia.id, []) and doc.has_permission(99, [3]) and doc.is_bookmark(bia.id)
        assert (doc.get_system_users(), doc.get_system_groups()) == ({bia.id: bia.id}, {3: 3})
        arquivo = tmp_path / f"documentos/{doc.id}/a.txt"
        arquivo.parent.mkdir(parents=True)
        arquivo.write_text("x")
        assert SystemDocument().delete(doc.id) == 1
        assert not arquivo.exists() and SystemDocumentUser.count() == SystemDocumentGroup.count() == 0
        fora = tmp_path / "documentos/fora.txt"
        fora.write_text("x")
        SystemDocument.create({"title": "D", "filename": "../fora.txt"}).delete()
        assert fora.exists() and SystemDocument().delete(99) == 0


# --- log -----------------------------------------------------------------------------------------------


class Vigiado(SystemChangeLogTrait, TRecord):
    TABLENAME = "system_users"
    IDPOLICY = "serial"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in ("name", "login", "password", "phone"):
            self.add_attribute(coluna)


def test_log_de_alteracoes(relogio: Any) -> None:
    TSession.set_value("login", "ana")
    with TTransaction.open("permission"):
        x = Vigiado.create({"name": "A", "login": "a", "password": "segredo-1"})
        x.name, x.password = "B", "segredo-2"
        x.store()
        x.store()  # nada mudou, nada gravado
        x.delete()
    with TTransaction.open("log"):
        linhas = SystemChangeLog.order_by("id").load()
        resumo = [(n.operation, n.columnname, n.oldvalue, n.newvalue) for n in linhas]
        assert set(resumo[:4]) == {
            ("created", "id", None, "1"),
            ("created", "name", None, "A"),
            ("created", "login", None, "a"),
            ("created", "password", None, "[REDACTED]"),
        }
        assert resumo[4:6] == [
            ("changed", "name", "A", "B"),
            ("changed", "password", "[REDACTED]", "[REDACTED]"),
        ]
        assert {n[0] for n in resumo[6:]} == {"deleted"} and len(resumo) == 10
        assert "segredo" not in str(resumo)
        ultima = linhas[-1]
        assert (ultima.login, ultima.tablename, ultima.pkvalue, ultima.logdate) == (
            "ana",
            "system_users",
            "1",
            "2026-12-22 10:30:00",
        )
        assert (ultima.log_year, ultima.log_month, ultima.log_day, ultima.php_sapi) == (
            "2026",
            "12",
            "22",
            "cli",
        )
        assert linhas[0].transaction_id == ultima.transaction_id
        assert "tests/test_app_modelos.py" in ultima.log_trace


def test_rastro_destaca_as_paginas() -> None:
    linha = SystemChangeLog()
    linha.log_trace = "#0 nucleo/x.py(1): a\n#1 app/control/P.py(2): <b>"
    destaque = linha.log_trace_formatted.find("b")
    assert [d.get_children() for d in destaque] == [["#1 app/control/P.py(2): <b>"]]
    pedido = SystemRequestLog()
    assert pedido.class_method_formatted == ""
    pedido.class_method = "on_save"
    assert pedido.class_method_formatted == "::on_save()"
