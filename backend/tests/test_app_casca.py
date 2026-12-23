"""O topo da casca: sino e envelope, só para quem pode abrir as telas deles."""

from __future__ import annotations

from typing import Any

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


def test_rodape_leva_as_telas_da_comunicacao(ana: Navegador, config_do_app: dict[str, Any]) -> None:
    assert _rodape(ana.casca()) == ["Documentos", "Contatos", "Notícias", "Manuais"]
    config_do_app["template"]["navbar"].update(has_docs="0", has_wiki="0")
    assert _rodape(ana.casca()) == ["Contatos", "Notícias"]
    with TTransaction.open("permission"):
        onde(SystemUserGroup, system_user_id=2).delete()
    assert _rodape(ana.casca()) == []


def test_rodape_publico_so_oferece_conta_nova_com_o_cadastro_ligado(
    navegador: Navegador, config_do_app: dict[str, Any]
) -> None:
    config_do_app["general"].update(public_view="1", public_entry="PublicView")
    assert _rodape(navegador.casca()) == []
    config_do_app["permission"]["user_register"] = "1"
    assert _rodape(navegador.casca()) == ["Criar conta"]
