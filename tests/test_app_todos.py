"""`from nucleo.todos import *` e `from app.todos import *`: completos, sem ciclo e conhecidos pelo mypy."""

from __future__ import annotations

import builtins
import importlib
import pkgutil
import subprocess
import sys
import types
from pathlib import Path

import pytest

import app.todos as do_app
import nucleo
import nucleo.todos as do_nucleo
from nucleo.core import AdiantiApplicationLoader, AdiantiClassMap
from nucleo.core.excecoes import NucleoError
from tests.apoio_app import APP, bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, erros, navegador

RAIZ = APP.parent


def python(codigo: str) -> str:
    """Em outro processo, sem nada importado antes."""
    caminhos = f"import sys; sys.path[:0] = [{str(RAIZ)!r}, {str(RAIZ / 'lib')!r}]\n"
    feito = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", caminhos + codigo],
        cwd=RAIZ,
        capture_output=True,
        encoding="utf-8",
        timeout=120,
    )
    assert feito.returncode == 0, feito.stderr
    return feito.stdout.strip()


def test_nucleo_traz_todas_as_classes() -> None:
    publicas = set(AdiantiClassMap.get_map())
    for pacote in pkgutil.walk_packages(nucleo.__path__, "nucleo."):
        if pacote.ispkg:
            modulo = importlib.import_module(pacote.name)
            publicas |= {n for n in getattr(modulo, "__all__", ()) if isinstance(getattr(modulo, n), type)}
    excecoes = vars(importlib.import_module("nucleo.core.excecoes"))
    publicas |= {n for n, v in excecoes.items() if isinstance(v, type) and issubclass(v, NucleoError)}
    assert publicas - set(do_nucleo.__all__) == set()
    assert set(do_nucleo.__all__) - publicas == {"Any", "abre_por_link"}
    assert do_nucleo.TPage is importlib.import_module("nucleo.control").TPage


def test_app_traz_modelos_servicos_e_a_classe_e_a_mesma() -> None:
    assert {"SystemUser", "SystemPost", "SystemPasswordService", "TMail", "_t"} <= set(do_app.__all__)
    for nome in do_app.__all__:
        valor = getattr(do_app, nome)
        assert nome == "_t" or (isinstance(valor, type) and valor.__name__ == nome), nome
    from app.model.admin.SystemUser import SystemUser

    assert do_app.SystemUser is SystemUser


def test_os_dois_nao_brigam_por_nome() -> None:
    assert not set(do_app.__all__) & set(do_nucleo.__all__)
    assert not {*do_app.__all__, *do_nucleo.__all__} & set(dir(builtins))


def test_app_todos_nao_traz_tela() -> None:
    telas = {arquivo.stem for arquivo in (APP / "control").rglob("*.py")} - {"__init__"}
    assert not telas & set(do_app.__all__)


def test_nome_errado_da_erro_normal() -> None:
    with pytest.raises(AttributeError, match="NaoExiste"):
        do_app.NaoExiste  # noqa: B018
    with pytest.raises(ImportError):
        exec("from app.todos import NaoExiste", {})


def test_o_arquivo_de_tipos_esta_em_dia() -> None:
    assert (APP / "todos.pyi").read_text("utf-8") == do_app.tipos(), "rode python -m app.todos"


def test_so_importa_o_que_foi_pedido() -> None:
    """Pedir uma classe não carrega as outras, e o Núcleo não depende do atalho."""
    assert (
        python("""
import app.todos
antes = [m for m in sys.modules if m.startswith(("app.model.", "app.service."))]
app.todos.SystemMessageTag
print(antes, "app.model.communication.messages.SystemMessageTag" in sys.modules)
print("app.service.system.SystemPhotoService" in sys.modules)
""")
        == "[] True\nFalse"
    )
    assert python("import nucleo.engine; print('nucleo.todos' in sys.modules)") == "False"


@pytest.mark.parametrize(
    "primeiro",
    [
        "app.todos",
        "app.control.admin.SystemUserList",
        "app.control.admin.SystemUnitUsersList",
        "app.model.admin.SystemUser",
        "app.service.auth.ApplicationAuthenticationService",
        "app.lib.casca",
    ],
)
def test_sem_import_circular_por_qualquer_porta(primeiro: str) -> None:
    codigo = f"import {primeiro}\nfrom app.todos import *\nfrom nucleo.todos import *\n"
    assert (
        python(codigo + "import app.control.admin.SystemUserList as t; print(t.SystemUser is SystemUser)")
        == "True"
    )


def test_modelo_que_usa_o_atalho_recebe_erro_claro(monkeypatch: pytest.MonkeyPatch) -> None:
    pela_metade = types.ModuleType("modelo_pela_metade")
    monkeypatch.setitem(sys.modules, "modelo_pela_metade", pela_metade)
    monkeypatch.setitem(do_app._MODULOS, "Novo", "modelo_pela_metade")
    with pytest.raises(ImportError, match="usam o import de cada classe"):
        do_app.Novo  # noqa: B018


def test_a_lista_base_nao_abre_pela_rede(navegador: Navegador) -> None:
    """O atalho não muda o que o navegador alcança: a base não é achada pelo nome."""
    AdiantiApplicationLoader.set_root(APP)
    assert AdiantiApplicationLoader.autoload("SystemStandardList") is None
    navegador.entrar()
    assert erros(navegador("SystemStandardList"))
    assert not erros(navegador("SystemUserList"))


def test_mypy_conhece_os_nomes(tmp_path: Path) -> None:
    tela = tmp_path / "tela.py"
    tela.write_text(
        "from app.todos import *\nfrom nucleo.todos import *\n\n\n"
        "class Tela(TPage):\n"
        "    def on_x(self, param: Any) -> None:\n"
        "        reveal_type(SystemUser.new_from_login(_t('a')))\n"
        "        SystemUsuario\n",
        "utf-8",
    )
    comando = [sys.executable, "-m", "mypy", "--config-file", str(RAIZ / "pyproject.toml"), str(tela)]
    saida = subprocess.run(comando, cwd=RAIZ, capture_output=True, encoding="utf-8", timeout=180).stdout
    assert "app.model.admin.SystemUser.SystemUser | None" in saida, saida
    assert 'tela.py:8: error: Name "SystemUsuario" is not defined' in saida, saida
    assert "Found 1 error" in saida, saida
