"""Cartão e banco da unidade, balão do aceite dos termos e e-mails com visual."""

from __future__ import annotations

from typing import Any

from app.lib.util.EmailTemplate import EmailTemplate
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, erros, navegador, nos
from tests.test_app_revisao_telas import gestora
from tests.test_app_telas_admin import admin, criar, linhas

__all__ = ["admin", "bancos", "bancos_vazios", "config_do_app", "gestora", "navegador"]


def test_unidade_escolhe_o_banco_de_uma_lista(admin: Navegador, config_do_app: dict[str, Any]) -> None:
    def bancos_da_tela() -> list[Any]:
        pagina = admin("SystemUnitForm", "on_edit")["page"]
        return [n["props"] for n in nos(pagina, "TCombo") if n["props"]["name"] == "connection_name"]

    assert not bancos_da_tela()
    config_do_app["general"].update(multi_database="1")
    [campo] = bancos_da_tela()
    chaves = [item[0] for item in campo["items"]]
    assert {"communication", "log", "permission"} <= set(chaves)
    assert not {"application", "sample", "unit_database"} & set(chaves)
    ruim = admin("SystemUnitForm", "on_save", name="Praia", connection_name="../segredo")
    assert erros(ruim)
    assert not erros(admin("SystemUnitForm", "on_save", name="Praia", connection_name="log"))
    with TTransaction.open("permission"):
        assert [u.connection_name for u in SystemUnit.where("name", "=", "Praia").load()] == ["log"]


def test_aceite_dos_termos_mostra_data_e_dados(admin: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["general"].update(require_terms="1")
    with TTransaction.open("permission"):
        pessoa = SystemUser(1)
        pessoa.accepted_term_policy, pessoa.accepted_term_policy_at = "Y", "2026-12-22 10:30:00"
        pessoa.accepted_term_policy_data = "ip=10.0.0.1 user_agent=Firefox <b>150</b>"
        pessoa.store()
    celulas = {linha["cells"]["id"]: linha["cells"] for linha in linhas(admin("SystemUserList"))}
    selo = celulas[1]["accepted_term_policy"]
    assert [n["children"][0] for n in selo["props"]["popover"]["content"]] == [
        "Data: 22/12/2026 10:30",
        "IP: 10.0.0.1",
        "Navegador: Firefox <b>150</b>",
    ]


def test_email_escapa_o_que_a_pessoa_digitou() -> None:
    nome = '<a href="https://mau.com">{{url}}</a>'
    dados = {"user_name": nome, "url": 'https://x.com/?a=1&b="2'}
    html = EmailTemplate.render("welcome.html", "Bem-vinda <x>", dados)
    assert "<title>Bem-vinda &lt;x&gt;</title>" in html
    assert "&lt;a href=&quot;https://mau.com&quot;&gt;{{url}}&lt;/a&gt;" in html
    assert 'href="https://x.com/?a=1&amp;b=&quot;2"' in html
    assert "_t{" not in html and "sua conta foi criada" in html


def test_cartao_diz_qual_e_a_unidade(admin: Navegador, config_do_app: dict[str, Any]) -> None:
    from app.control.admin.SystemUnitUsersList import _CARTAO
    from nucleo.widget.template import THtmlRenderer

    cartao = THtmlRenderer(_CARTAO)
    cartao.enable_translation()
    cartao.enable_section("main", {"unit_name": "Matriz <1>"})
    html = cartao.get_contents()
    assert "Administração da unidade" in html and "Matriz &lt;1&gt;" in html


def test_gestora_da_unidade_ve_so_a_data_do_aceite(gestora: Navegador, config_do_app: dict[str, Any]) -> None:
    """O endereço e o navegador nem saem do servidor: não basta esconder na tela."""
    config_do_app["general"].update(require_terms="1")
    bia = criar("bia")
    with TTransaction.open("permission"):
        for codigo in (bia, SystemUser.where("login", "=", "gestora").load()[0].id):
            pessoa = SystemUser(codigo)
            pessoa.accepted_term_policy, pessoa.accepted_term_policy_at = "Y", "2026-12-22 10:30:00"
            pessoa.accepted_term_policy_data = "ip=10.0.0.1 user_agent=Firefox"
            pessoa.store()
    resposta = gestora("SystemUnitUsersList")
    [celulas] = [linha["cells"] for linha in linhas(resposta) if linha["cells"]["login"] == "bia"]
    balao = celulas["accepted_term_policy"]["props"]["popover"]["content"]
    assert [n["children"][0] for n in balao] == ["Data: 22/12/2026 10:30"]
    assert "10.0.0.1" not in str(resposta) and "Firefox" not in str(resposta)
