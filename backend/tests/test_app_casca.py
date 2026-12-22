"""O topo da casca: sino e envelope, só para quem pode abrir as telas deles."""

from __future__ import annotations

from app.model.admin.SystemUserGroup import SystemUserGroup
from app.model.apoio import onde
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, navegador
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
