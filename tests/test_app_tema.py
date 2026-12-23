"""Modo claro ou escuro da tela e do menu, por pessoa, e o que a configuração decide."""

from __future__ import annotations

from typing import Any

from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserTheme import SystemUserTheme
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, navegador
from tests.test_app_telas_admin import criar


def _trocar(quem: Navegador, **modo: str) -> int:
    quem("SystemThemeController", "on_save", static="1", **modo)
    return quem.status


def test_a_escolha_fica_com_a_pessoa(navegador: Navegador) -> None:
    navegador.entrar()
    tema = navegador.casca()["theme"]
    assert (tema["main_mode"], tema["menu_mode"]) == ("light", "dark")
    assert tema["main_mode_switch"] and tema["menu_mode_switch"] and tema["stylesheet"] == "/temas/custom.css"
    assert _trocar(navegador, main_mode="dark") == 200
    assert _trocar(navegador, menu_mode="light") == 200
    navegador("LoginForm", "on_logout", static="1")
    tema = navegador.casca()["theme"]
    assert (tema["main_mode"], tema["menu_mode"]) == ("light", "dark") and "main_mode_switch" not in tema
    navegador.entrar()
    tema = navegador.casca()["theme"]
    assert (tema["main_mode"], tema["menu_mode"]) == ("dark", "light")
    _trocar(navegador, main_mode="roxo", menu_mode="")
    assert navegador.casca()["theme"] == tema


def test_na_conta_de_outra_pessoa_a_troca_nao_e_guardada(navegador: Navegador) -> None:
    navegador.entrar()
    ana = criar("ana")
    navegador("SystemUserList", "on_impersonation", id=ana)
    assert navegador.casca()["user"]["role"] == "ana"
    assert _trocar(navegador, main_mode="dark") == 200
    assert navegador.casca()["theme"]["main_mode"] == "light"
    with TTransaction.open("permission"):
        assert SystemUserTheme.count_objects() == 0


def test_sem_o_botao_vale_o_da_configuracao(navegador: Navegador, config_do_app: dict[str, Any]) -> None:
    navegador.entrar()
    _trocar(navegador, main_mode="dark")
    config_do_app["template"]["navbar"]["has_main_mode_switch"] = "0"
    tema = navegador.casca()["theme"]
    assert tema["main_mode"] == "light" and "main_mode_switch" not in tema and tema["menu_mode_switch"]


def test_quem_nao_entrou_ve_o_login_mode_e_nao_grava(
    navegador: Navegador, config_do_app: dict[str, Any]
) -> None:
    config_do_app["template"]["theme"]["login_mode"] = "dark"
    assert navegador.casca()["theme"]["main_mode"] == "dark"
    _trocar(navegador, main_mode="dark")
    with TTransaction.open("permission"):
        assert SystemUserTheme.count_objects() == 0


def test_cores_caixa_e_css_proprio(navegador: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["template"]["theme"].update(
        menu_dark_color="rgb(29 45 83)", menu_light_color="red; } body { display: none", box_layout="1"
    )
    config_do_app["general"]["theme"] = "cliente"
    assert navegador.casca()["theme"]["centered_dialogs"] is True  # de fábrica, como na origem
    config_do_app["template"]["dialogs"]["use_swal"] = "0"
    tema = navegador.casca()["theme"]
    assert tema["menu_dark_color"] == "rgb(29 45 83)" and "menu_light_color" not in tema
    assert tema["box_layout"] is True and "centered_dialogs" not in tema
    assert tema["stylesheet"] == "/temas/cliente.css"
    config_do_app["general"]["theme"] = "../segredo"
    assert "stylesheet" not in navegador.casca()["theme"]


def test_animacoes_so_param_se_a_config_pedir(navegador: Navegador, config_do_app: dict[str, Any]) -> None:
    assert "respect_reduced_motion" not in navegador.casca()["theme"]  # de fábrica rodam sempre
    config_do_app["template"]["respect_reduced_motion"] = "1"
    assert navegador.casca()["theme"]["respect_reduced_motion"] is True


def test_excluir_a_pessoa_leva_a_escolha(navegador: Navegador) -> None:
    navegador.entrar()
    criar("ana")
    with TTransaction.open("permission"):
        tema = SystemUserTheme()
        tema["system_user_id"], tema["main_mode"] = 2, "dark"
        tema.store()
    with TTransaction.open("permission"):
        SystemUser(2).delete()
    with TTransaction.open("permission"):
        assert SystemUserTheme.count_objects() == 0
