"""Menu, tradutor, validadores, e-mail simulado e arquivos de configuração do template."""

from __future__ import annotations

import json
import os
import socket
from pathlib import Path
from typing import Any

import pytest

from app.lib.menu import MENUS
from app.lib.menu.AdiantiMenuBuilder import AdiantiMenuBuilder
from app.lib.menu.AdiantiNavBarParser import AdiantiNavBarParser
from app.lib.util.AdiantiTemplateTranslator import AdiantiTemplateTranslator
from app.lib.util.ApplicationTranslator import ApplicationTranslator
from app.lib.util.MailService import MailService
from app.lib.util.TMail import TMail
from app.lib.validator.TDateValidator import TDateValidator
from app.lib.validator.TStrongPasswordValidator import TStrongPasswordValidator
from app.model.admin.SystemPreference import SystemPreference
from app.model.communication.SystemMailOutbox import SystemMailOutbox
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader, NucleoError, ValidacaoError
from nucleo.core.adianti_core_translator import IDIOMAS, AdiantiCoreTranslator
from nucleo.database import TConnection, TTransaction
from nucleo.registry import TSession
from nucleo.widget.menu.arquivo_xml import rotulo
from tests.apoio_app import APP, bancos, bancos_vazios

CONFIG = APP / "config"


@pytest.fixture
def aplicacao() -> Any:
    AdiantiApplicationLoader.set_root(APP)
    yield
    AdiantiApplicationLoader.set_root("app")


# --- menu ----------------------------------------------------------------------------------------------


def entrar(*programas: str) -> None:
    TSession.set_value("logged", True)
    TSession.set_value("programs", dict.fromkeys(programas, True))


def test_menu_so_mostra_o_que_a_pessoa_pode(aplicacao: Any) -> None:
    assert AdiantiMenuBuilder.parse(MENUS / "menu.xml") == []
    entrar("SystemUserList", "SystemPreferenceForm", "CommonPage")
    menu = AdiantiMenuBuilder.parse(MENUS / "menu.xml")
    assert menu == [
        {
            "label": "Administração",
            "icon": "fas:sliders",
            "items": [
                {"label": "Usuários", "icon": "fas:user", "action": {"class": "SystemUserList"}},
                {
                    "label": "Preferências",
                    "icon": "fas:cog",
                    "action": {"class": "SystemPreferenceForm", "method": "on_edit"},
                },
            ],
        },
        {
            "label": "Páginas comuns",
            "icon": "fas:file",
            "items": [{"label": "Página comum", "icon": "far:file", "action": {"class": "CommonPage"}}],
        },
    ]


def test_todo_menu_aponta_para_programa_que_existe_e_tem_traducao(aplicacao: Any) -> None:
    from app.database.dados_iniciais import PROGRAMAS
    from nucleo.widget.menu import TMenuParser

    conhecidos = {classe for _, _, classe in PROGRAMAS}
    publicos = {"LoginForm", "SystemRegistrationForm", "SystemRequestPasswordResetForm"}
    for arquivo in MENUS.glob("menu*.xml"):
        programas = TMenuParser(arquivo).get_indexed_programs()
        assert set(programas) <= (publicos if "public" in arquivo.name else conhecidos), arquivo.name
        assert "Message not found" not in str(programas)


def test_barra_do_topo(aplicacao: Any) -> None:
    assert AdiantiMenuBuilder.parse_nav_bar(MENUS / "nao-existe.xml") == []
    assert AdiantiMenuBuilder.parse_nav_bar(MENUS / "menu-top.xml") == []
    [entrada] = AdiantiMenuBuilder.parse_nav_bar(MENUS / "menu-top-public.xml")
    assert entrada["type"] == "TActionLink"
    assert entrada["props"] == {
        "value": "Entrar",
        "icon": "fas:sign-in-alt",
        "action": {"class": "LoginForm"},
    }
    entrar("SystemAdministrationDashboard")
    [atalhos] = AdiantiMenuBuilder.parse_nav_bar(MENUS / "menu-top.xml")
    assert atalhos["props"]["attributes"] == {"class": "hide-mobile"}
    [lista] = atalhos["children"]
    assert (lista["type"], lista["props"]["label"]) == ("TDropDown", "Atalhos")
    assert lista["props"]["items"][0]["title"] == "Painel"


def test_barra_com_submenu_link_de_fora_e_item_escondido(aplicacao: Any, tmp_path: Path) -> None:
    arquivo = tmp_path / "menu.xml"
    arquivo.write_text(
        """<menu>
        <menuitem label="Ajuda"><icon>fas:book fa-fw</icon><menu>
          <menuitem label="Manual"><action>https://exemplo.com.br/manual</action></menuitem>
          <menuitem label="Mais"><menu>
            <menuitem label="Tela"><action>TelaLivre#method=on_ver</action></menuitem>
            <menuitem label="Fechada"><action>TelaFechada</action></menuitem>
          </menu></menuitem>
          <menuitem label="Vazio"><menu>
            <menuitem label="X"><action>TelaFechada</action></menuitem></menu></menuitem>
        </menu></menuitem>
        <menuitem label="Site"><action>https://exemplo.com.br</action><title>Abre o site</title></menuitem>
        <menuitem label="Conta"><action>TelaLivre</action></menuitem>
        <menuitem label="Só vazio"><menu>
            <menuitem label="X"><action>TelaFechada</action></menuitem></menu></menuitem>
        </menu>""",
        "utf-8",
    )
    entrar("TelaLivre")
    ajuda, site, conta = AdiantiNavBarParser.parse(arquivo)
    itens = [(i["kind"], i.get("label"), i.get("url")) for i in ajuda["props"]["items"]]
    assert itens == [
        ("action", "Manual", "https://exemplo.com.br/manual"),
        ("header", "Mais", None),
        ("action", "Tela", None),
    ]
    assert ajuda["props"]["items"][2]["action"] == {"class": "TelaLivre", "method": "on_ver"}
    assert site["props"]["attributes"] == {"title": "Abre o site"}
    assert site["children"][0]["props"]["href"] == "https://exemplo.com.br"
    assert conta["props"]["value"] == "Conta"
    assert len(AdiantiNavBarParser.parse(arquivo, hidden=["TelaLivre"])) == 2


def test_rotulo_escrito_no_idioma_da_aplicacao(aplicacao: Any) -> None:
    assert rotulo("_tf{Usuários}") == "Usuários"
    ApplicationTranslator.set_language("en")
    assert rotulo("_tf{Usuários}") == "Users"


def test_arquivo_de_menu_que_nao_existe(aplicacao: Any, tmp_path: Path) -> None:
    with pytest.raises(NucleoError, match="Arquivo não encontrado"):
        AdiantiMenuBuilder.parse(tmp_path / "x.xml")


# --- tradutor ------------------------------------------------------------------------------------------


def test_tradutor() -> None:
    traduzir = ApplicationTranslator.translate
    assert traduzir("Users") == "Usuários"
    assert traduzir("Permission denied") == AdiantiCoreTranslator.translate("Permission denied")
    assert traduzir("Usuários", source_language="pt") == "Usuários"
    ApplicationTranslator.set_language("es")
    assert ApplicationTranslator.get_language() == "es"
    assert (
        traduzir("The field ^1 is not a valid date (^2)", "F", "M")
        == "El campo F no tiene una fecha válida (M)"
    )
    ApplicationTranslator.set_language("en")
    assert traduzir("Users") == "Users"


def test_traduzir_modelo(aplicacao: Any) -> None:
    texto = "<p>_t{Users}: _tf{Usuários, pt}, {$nome}</p>"
    assert ApplicationTranslator.translate_template(texto) == "<p>Usuários: Usuários, {$nome}</p>"
    ApplicationTranslator.set_language("en")
    assert ApplicationTranslator.translate_template(texto) == "<p>Users: Users, {$nome}</p>"


def test_tradutor_do_template_nao_inventa() -> None:
    traduzir = AdiantiTemplateTranslator.translate
    assert traduzir("Users") == "Usuários"
    assert traduzir("Usuários", source_language="pt") == "Usuários"
    assert traduzir("The field ^1 is not a valid date (^2)", "F", "M") == traduzir(
        "The field ^1 is not a valid date (^2)"
    ).replace("^1", "F").replace("^2", "M")  # type: ignore[union-attr]
    assert traduzir("Isto não existe") is None
    assert AdiantiTemplateTranslator.translate_template("_t{Users}") == "Usuários"


def test_mensagem_da_aplicacao_vence_a_do_template(monkeypatch: Any, tmp_path: Path) -> None:
    arquivo = tmp_path / "translations-app.json"
    arquivo.write_text(
        '[{"en": "Users", "pt": "Alunos", "es": "Alumnos"}, {"en": "Classroom", "pt": "Sala de aula"}]',
        "utf-8",
    )
    monkeypatch.setattr(ApplicationTranslator, "ARQUIVO", arquivo)
    assert ApplicationTranslator.translate("Users") == "Alunos"
    assert ApplicationTranslator.translate_template("_t{Classroom}: _t{Groups}") == "Sala de aula: Grupos"
    assert AdiantiTemplateTranslator.translate("Users") == "Usuários"
    ApplicationTranslator.set_language("es")
    assert ApplicationTranslator.translate("Classroom") == "Classroom"  # sem o idioma, fica o original
    monkeypatch.setattr(ApplicationTranslator, "ARQUIVO", tmp_path / "nao-existe.json")
    assert ApplicationTranslator.translate("Users") == "Usuarios"


@pytest.mark.parametrize("arquivo", ["translations.json", "translations-app.json"])
def test_traducoes_completas_e_sem_repeticao(arquivo: str) -> None:
    mensagens = json.loads((CONFIG / arquivo).read_text("utf-8"))
    assert all(set(m) == set(IDIOMAS) and all(m.values()) for m in mensagens)
    assert len({m["en"] for m in mensagens}) == len(mensagens)


# --- validadores ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("senha", ["", None, "Abc1#xyzkw", "Ação#12lua", "Cavalo-verde7"])
def test_senha_forte(senha: Any) -> None:
    TStrongPasswordValidator().validate("Senha", senha)


@pytest.mark.parametrize(
    "senha", ["Abc1#xyzk", "abc1#xyzkw", "ABC1#XYZKW", "Abcd#xyzkw", "Abc1xyz9kw", "Abc_1xyzkw"]
)
def test_senha_fraca(senha: str) -> None:
    with pytest.raises(ValidacaoError, match="pelo menos 10 caracteres"):
        TStrongPasswordValidator().validate("Senha", senha)


@pytest.mark.parametrize(
    ("valor", "mascara"),
    [
        ("29/02/2028", None),
        ("", None),
        (None, None),
        ("2026-12-31", "yyyy-mm-dd"),
        ("31/12/2026 23:59", "dd/mm/yyyy hh:ii"),
    ],
)
def test_data_valida(valor: Any, mascara: str | None) -> None:
    TDateValidator().validate("Data", valor, [mascara] if mascara else None)


@pytest.mark.parametrize(
    ("valor", "mascara"),
    [
        ("29/02/2026", None),
        ("31-12-2026", None),
        ("31/12/26", None),
        ("31/12/2026x", None),
        ("31/12/2026\n", None),
        ("00/00/0000", None),
        ("31/12/2026", "yyyy-mm-dd"),
        ("31/12/2026 24:00", "dd/mm/yyyy hh:ii"),
        ("٣١/12/2026", None),
    ],
)
def test_data_invalida(valor: str, mascara: str | None) -> None:
    with pytest.raises(ValidacaoError, match="O campo Data não tem uma data válida"):
        TDateValidator().validate("Data", valor, [mascara] if mascara else None)


# --- e-mail simulado -----------------------------------------------------------------------------------


@pytest.fixture
def sem_rede(monkeypatch: pytest.MonkeyPatch) -> None:
    def proibido(*_: Any, **__: Any) -> None:
        raise AssertionError("e-mail simulado não pode abrir conexão")

    monkeypatch.setattr(socket.socket, "connect", proibido)
    monkeypatch.setattr(socket, "getaddrinfo", proibido)


def test_mail_service_grava_na_caixa_de_saida(
    bancos: Any, relogio: Any, tmp_path: Path, request: Any
) -> None:
    if bancos["type"] == "sqlite":  # no PostgreSQL a própria gravação usa um socket
        request.getfixturevalue("sem_rede")
    with pytest.raises(NucleoError, match="origem não configurado"):
        MailService.send("a@x.com", "Oi", "Texto")
    with TTransaction.open("permission"):
        SystemPreference.set_preference("mail_from", " sistema@x.com ")
    AdiantiApplicationConfig.get()["general"]["title"] = "Pylar"
    anexo = tmp_path / "nota.txt"
    anexo.write_text("1234")
    MailService.send(
        "a@x.com, Bia <b@x.com>;", "Oi\r\nBcc: c@x.com", "<b>T</b>", "html", [(str(anexo), "n.txt")]
    )
    with TTransaction.open("communication"):
        [email] = SystemMailOutbox.all()
        assert (email.sender, email.body, email.body_type) == ("Pylar <sistema@x.com>", "<b>T</b>", "html")
        assert json.loads(email.recipients) == ["a@x.com", "Bia <b@x.com>"]
        assert email.subject == "Oi  Bcc: c@x.com"
        assert json.loads(email.attachments) == [{"name": "n.txt", "size": 4}]
        assert email.created_at == "2026-12-22 10:30:00"


def test_tmail(bancos: Any) -> None:
    mail = TMail()
    with pytest.raises(NucleoError, match="origem"):
        mail.send()
    mail.set_from("eu@x.com")
    with pytest.raises(NucleoError, match="sem destinatário"):
        mail.send()
    for ruim in ("nada", "", "Ana <>", "a@x.com\nBcc: b@x.com"):
        with pytest.raises(ValidacaoError):
            mail.add_address(ruim)
    mail.add_cc("c@x.com", "Cê")
    mail.add_bcc("d@x.com")
    mail.set_reply_to("r@x.com")
    mail.set_text_body("oi")
    with pytest.raises(NucleoError, match="Arquivo não encontrado: x.txt"):
        mail.add_attach("/pasta/secreta/x.txt")
    assert mail.send()
    with TTransaction.open("communication"):
        email = SystemMailOutbox.first()
        assert email is not None
        assert [json.loads(email[c]) for c in ("recipients", "cc", "bcc", "reply_to")] == [
            [],
            ["Cê <c@x.com>"],
            ["d@x.com"],
            ["r@x.com"],
        ]


# --- configuração --------------------------------------------------------------------------------------


def test_os_nomes_antigos_das_variaveis_ainda_valem_com_aviso(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """As chaves do 2FA são cifradas com ele: quem só atualizou o código não pode perder o acesso."""
    from partida import aceitar_nomes_antigos

    monkeypatch.delenv("PYLAR_SEED", raising=False)
    monkeypatch.setenv("DIACERTO_SEED", "a" * 32)
    monkeypatch.setenv("PYLAR_DEMO_BANCO", "apagar")  # para o monkeypatch desfazer no fim
    monkeypatch.delenv("PYLAR_DEMO_BANCO")
    monkeypatch.setenv("DIACERTO_DEMO_BANCO", "postgres")
    aceitar_nomes_antigos()
    assert os.environ["PYLAR_SEED"] == "a" * 32 and os.environ["PYLAR_DEMO_BANCO"] == "postgres"
    assert "PYLAR_SEED" in caplog.text and "a" * 32 not in caplog.text
    caplog.clear()
    monkeypatch.setenv("PYLAR_SEED", "n" * 32)  # com os dois, vale o novo, sem aviso
    aceitar_nomes_antigos()
    assert os.environ["PYLAR_SEED"] == "n" * 32 and not caplog.text


def test_application_toml(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PYLAR_SEED", raising=False)
    with pytest.raises(KeyError, match="PYLAR_SEED"):
        AdiantiApplicationConfig.start(CONFIG / "application.toml")
    monkeypatch.setenv("PYLAR_SEED", "s" * 32)
    AdiantiApplicationConfig.start(CONFIG / "application.toml")
    config = AdiantiApplicationConfig.get()
    assert config["general"]["seed"] == "s" * 32
    assert not AdiantiApplicationConfig.is_debug()
    assert set(config["general"]["lang_options"]) == set(IDIOMAS)


def test_config_dos_bancos(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(TConnection, "_cache", {})
    monkeypatch.setattr(TConnection, "_config_path", CONFIG)
    for nome in ("permission", "communication", "log"):
        info = TConnection.get_database_info(nome)
        assert info is not None and (info["type"], info["name"]) == ("sqlite", f"app/database/{nome}.db")


def test_nenhum_segredo_no_repositorio() -> None:
    import re

    for arquivo in CONFIG.glob("*.toml"):
        for linha in arquivo.read_text("utf-8").splitlines():
            achado = re.match(r"#?\s*(seed|rest_key|pass|key|secret|user|host)\s*=\s*\"([^\"]*)\"", linha)
            assert achado is None or achado[2] == "" or achado[2].startswith("${"), f"{arquivo.name}: {linha}"
