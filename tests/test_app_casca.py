"""O topo da casca: sino e envelope, só para quem pode abrir as telas deles."""

from __future__ import annotations

from typing import Any

from app.lib.casca import _arrumar
from app.model.admin.SystemUserGroup import SystemUserGroup
from app.model.apoio import onde
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, navegador, nos
from tests.test_app_telas_comunicacao import ana, aviso, mensagem


def test_sino_e_envelope(ana: Navegador) -> None:
    aviso(subject="Prazo")
    mensagem(subject="Oi")
    casca = ana.casca()
    assert [item["label"] for item in casca["notifications"]["items"]] == ["Prazo"]
    assert casca["messages"]["count"] == 1 and "Oi" in casca["messages"]["items"][0]["text"]
    with TTransaction.open("permission"):
        onde(SystemUserGroup, system_user_id=2).delete()
    casca = ana.casca()
    assert "notifications" not in casca and "messages" not in casca


def _rodape(casca: dict[str, Any]) -> list[str]:
    return [no["props"]["value"] for no in nos(casca["footer"].get("items"), "TActionLink")]


def _atalhos(casca: dict[str, Any]) -> list[str]:
    return [atalho["label"] for atalho in casca["shortcuts"]]


def test_topo_e_rodape_levam_as_telas_da_comunicacao(ana: Navegador, config_do_app: dict[str, Any]) -> None:
    casca = ana.casca()
    assert _atalhos(casca) == ["Documentos", "Contatos"]
    assert _rodape(casca) == ["Notícias", "Manuais"] and casca["footer"]["left"] == casca["company"]["name"]
    config_do_app["template"]["navbar"].update(has_docs="0", has_wiki="0")
    casca = ana.casca()
    assert _atalhos(casca) == ["Contatos"] and _rodape(casca) == ["Notícias"]
    with TTransaction.open("permission"):
        onde(SystemUserGroup, system_user_id=2).delete()
    casca = ana.casca()
    assert _atalhos(casca) == [] and _rodape(casca) == []


def test_quem_administra_tem_atalhos_no_rodape(navegador: Navegador) -> None:
    navegador.entrar()
    casca = navegador.casca()
    assert _rodape(casca) == ["Banco de dados", "Framework", "Sistema", "Notícias", "Manuais"]
    estilos = [no["props"].get("class") for no in nos(casca["footer"]["items"], "TActionLink")]
    assert estilos[:3] == ["hide-mobile"] * 3 and not any(estilos[3:])


def test_disposicao_vem_da_configuracao(navegador: Navegador, config_do_app: dict[str, Any]) -> None:
    assert "trace" not in navegador.casca()["layout"]
    navegador.entrar()
    assert navegador.casca()["layout"] == {"master_menu": True, "trace": True}  # de fábrica, como na origem
    config_do_app["template"]["navbar"].update(
        has_master_menu="0", always_collapse="1", allow_page_tabs="1", only_top_menu="1"
    )
    config_do_app["template"]["navbar"].update(header_display="hidden", footer_display="hidden")
    ligadas = dict.fromkeys(("always_collapse", "only_top_menu", "page_tabs", "trace"), True)
    assert navegador.casca()["layout"] == {**ligadas, "header": "hidden", "footer": "hidden"}


def test_menu_em_tres_niveis_mantem_o_item_da_lista_aceso() -> None:
    fundo = {"label": "C", "action": {"class": "SystemUserList"}}
    fora = {"label": "D", "action": {"class": "SystemRegistrationForm"}}
    menu = [
        {"label": "A", "items": [{"label": "B", "items": [fundo, fora]}]},
        {"label": "E", "url": "https://x"},
    ]
    arrumado = _arrumar(menu, {"SystemRegistrationForm"})
    assert [i["label"] for i in arrumado[0]["items"][0]["items"]] == ["C"]
    assert fundo["related"] == ["SystemUserForm"] and arrumado[1]["url"] == "https://x"


def test_rodape_publico_so_oferece_conta_nova_com_o_cadastro_ligado(
    navegador: Navegador, config_do_app: dict[str, Any]
) -> None:
    config_do_app["general"].update(public_view="1", public_entry="PublicView")
    assert _rodape(navegador.casca()) == []
    config_do_app["permission"]["user_register"] = "1"
    assert _rodape(navegador.casca()) == ["Criar conta"]


def test_sino_e_envelope_se_escondem_pela_configuracao(ana: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["template"]["navbar"]["has_notifications"] = "0"
    casca = ana.casca()
    assert "notifications" not in casca and "messages" in casca
    config_do_app["template"]["navbar"].update(has_notifications="1", has_messages="0")
    casca = ana.casca()
    assert "notifications" in casca and "messages" not in casca


def test_logo_e_fundo_da_entrada(navegador: Navegador, config_do_app: dict[str, Any]) -> None:
    assert not nos(navegador("LoginForm"), "TImage")
    config_do_app["login"].update({"logo": "/marca.svg", "background": "https://exemplo.com.br/fundo.jpg"})
    tela = navegador("LoginForm")
    assert [no["props"] for no in nos(tela, "TImage")] == [
        {"src": "https://exemplo.com.br/fundo.jpg", "alt": ""},
        {"src": "/marca.svg", "alt": "Diacerto"},  # o nome do sistema, para quem usa leitor de tela
    ]
    assert not nos(tela, "TModalForm")[0]["props"].get("title")
    config_do_app["login"].update({"logo": "javascript:alert(1)", "background": "javascript:alert(1)"})
    assert "javascript" not in str(navegador("LoginForm"))
