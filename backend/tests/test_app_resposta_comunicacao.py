"""Responder sempre é permitido, mesmo a outra unidade. Mensagem nova segue a regra das unidades.

Ana (2) e Bia (3) são da unidade 1, e Caio (4) é da 2. O administrador (1) está nas duas.
"""

from __future__ import annotations

from typing import Any

from app.model.communication.messages.SystemMessage import SystemMessage
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, erros, navegador, nos
from tests.test_app_telas_admin import admin
from tests.test_app_telas_comunicacao import mensagem, texto_da
from tests.test_app_telas_documentos import ana
from tests.test_app_unidades_comunicacao import duas, entrar, mandar


def responder(tela: Navegador, id: int, *para: Any) -> dict[str, Any]:
    dados = {"system_user_to_id": list(para), "subject": "RE: A", "message": "B", "reply_to_id": str(id)}
    return tela("SystemMessageForm", "on_send", static="1", **dados)


def escolhidos(envelope: dict[str, Any]) -> list[str]:
    [campo] = nos(envelope["page"], "TMultiSearch")
    return sorted(str(v) for v in campo["props"]["value"])


def ultima(para: int) -> SystemMessage:
    with TTransaction.open("communication"):
        achada = SystemMessage.where("system_user_to_id", "=", para).order_by("id", "desc").first()
        assert achada is not None
        return achada


def do_admin_para_ana_e_caio(tela: Navegador) -> tuple[int, int]:
    entrar(tela, "admin")
    assert not erros(mandar(tela, "2", "4"))
    return ultima(2).id, ultima(4).id


def test_quem_recebeu_responde_ao_remetente_de_outra_unidade(duas: Navegador) -> None:
    id = mensagem(system_user_id=4)
    aberta = duas("SystemMessageForm", "on_reply", id=id)
    assert not erros(aberta) and escolhidos(aberta) == ["4"] and "Caio" in texto_da(aberta)
    assert not erros(responder(duas, id, "4")) and ultima(4).system_user_id == 2
    assert erros(mandar(duas, "4"))  # mensagem nova continua não podendo


def test_responder_a_todos_da_conversa(duas: Navegador) -> None:
    da_ana, _ = do_admin_para_ana_e_caio(duas)
    entrar(duas, "ana")
    vista = texto_da(duas("SystemMessageFormView", "on_view", id=da_ana))
    assert "Responder a todos" in vista and "Ana, Caio" in vista
    aberta = duas("SystemMessageForm", "on_reply_all", id=da_ana)
    assert escolhidos(aberta) == ["1", "4"] and "Caio" in texto_da(aberta)
    assert not erros(responder(duas, da_ana, "1", "4", "3"))  # a Bia é da unidade da Ana
    # o Caio recebeu a resposta com a Bia na conversa: pode responder aos três
    resposta = ultima(4)
    entrar(duas, "caio", 2)
    assert escolhidos(duas("SystemMessageForm", "on_reply_all", id=resposta.id)) == ["1", "2", "3"]
    assert not erros(responder(duas, resposta.id, "2", "3"))


def test_conversa_de_dois_nao_mostra_responder_a_todos(duas: Navegador) -> None:
    assert "Responder a todos" not in texto_da(duas("SystemMessageFormView", "on_view", id=mensagem()))


def test_a_resposta_nao_abre_caminho_para_quem_nao_estava(duas: Navegador) -> None:
    com_bia = mensagem(system_user_id=3)
    assert erros(responder(duas, com_bia, "4")) and erros(responder(duas, com_bia, "3", "4"))
    # mensagem que não é dela, que não existe, ou código que não é número
    alheia = mensagem(system_user_id=4, system_user_to_id=3)
    for id in (alheia, 999, "x"):
        assert erros(responder(duas, id, "4"))  # type: ignore[arg-type]


def test_a_que_eu_mandei_nao_vale_como_recebida(duas: Navegador) -> None:
    mandada = mensagem(system_user_id=2, system_user_to_id=4)  # de quando dividiam uma unidade
    assert erros(duas("SystemMessageForm", "on_reply", id=mandada)) and erros(responder(duas, mandada, "4"))
    com_bia = mensagem(system_user_id=2, system_user_to_id=3)
    assert escolhidos(duas("SystemMessageForm", "on_reply", id=com_bia)) == ["3"]


def test_encaminhar_segue_a_regra_das_unidades(duas: Navegador) -> None:
    id = mensagem(system_user_id=4)
    aberta = duas("SystemMessageForm", "on_forward", id=id)
    [campo] = nos(aberta["page"], "THidden")
    assert not campo["props"].get("value")


def test_remetente_desativado_ou_excluido_nao_recebe(duas: Navegador) -> None:
    id, sem_dono = mensagem(system_user_id=4), mensagem(system_user_id=None)
    with TTransaction.open("permission") as conn:
        conn.query("UPDATE system_users SET active = 'N' WHERE id = 4")
    assert erros(duas("SystemMessageForm", "on_reply", id=id)) and erros(responder(duas, id, "4"))
    assert erros(duas("SystemMessageForm", "on_reply", id=sem_dono))


def test_envios_diferentes_nao_se_misturam(duas: Navegador) -> None:
    entrar(duas, "admin")
    mandar(duas, "2")
    da_ana = ultima(2).id
    mandar(duas, "4")
    entrar(duas, "ana")
    assert "Responder a todos" not in texto_da(duas("SystemMessageFormView", "on_view", id=da_ana))
    assert erros(responder(duas, da_ana, "4"))
