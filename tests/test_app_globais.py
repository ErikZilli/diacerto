"""As telas sem nenhum import: registro em `builtins`, repetidos, ciclos e o que o editor lê."""

from __future__ import annotations

import ast
import builtins
import importlib
import json
import pkgutil
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

import app
import comando
import nucleo
import partida
from nucleo.core import AdiantiApplicationLoader, AdiantiClassMap, globais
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


# --- o que é registrado ----------------------------------------------------------------------------------


def test_o_nucleo_inteiro_esta_no_mapa() -> None:
    publicas = set(AdiantiClassMap.get_map())
    for pacote in pkgutil.walk_packages(nucleo.__path__, "nucleo."):
        if pacote.ispkg:
            modulo = importlib.import_module(pacote.name)
            publicas |= {n for n in getattr(modulo, "__all__", ()) if isinstance(getattr(modulo, n), type)}
    excecoes = vars(importlib.import_module("nucleo.core.excecoes"))
    publicas |= {n for n, v in excecoes.items() if isinstance(v, type) and issubclass(v, NucleoError)}
    assert {nome for nome, _ in globais.do_nucleo()} - publicas == {"Any", "abre_por_link"}
    assert publicas <= set(globais.nomes())


def test_registra_telas_modelos_e_servicos_e_a_classe_e_a_mesma() -> None:
    globais.registrar_tudo()
    for nome, modulo in globais.nomes().items():
        valor = getattr(builtins, nome)
        assert valor is getattr(importlib.import_module(modulo), nome), nome
        assert nome in {"Any", "_t", "abre_por_link"} or isinstance(valor, type), nome
    arquivos = {
        a.stem
        for p in ("control", "model", "service")
        for a in (APP / p).rglob("*.py")
        if a.stem[0].isupper()
    }
    assert arquivos <= set(globais.nomes())


def test_nome_repetido_ou_do_python_e_erro() -> None:
    with pytest.raises(NucleoError, match=r"TPage existe em nucleo\S+ e em app.control.TPage"):
        globais.juntar([*globais.do_nucleo(), ("TPage", "app.control.TPage")])
    with pytest.raises(
        NucleoError, match="ValueError, de app.model.ValueError, tem o nome de algo do Python"
    ):
        globais.juntar([("ValueError", "app.model.ValueError")])
    assert not set(globais.nomes()) & globais._DO_PYTHON


# --- import sob demanda ----------------------------------------------------------------------------------


@pytest.fixture
def pacote(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Uma aplicação à parte, chamada `mini`. No fim, tudo volta ao que era."""
    raiz = tmp_path / "mini"
    (raiz / "control").mkdir(parents=True)
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(sys, "meta_path", list(sys.meta_path))
    antes = set(vars(builtins))
    yield raiz
    for nome in set(vars(builtins)) - antes:
        delattr(builtins, nome)
    for nome in [m for m in sys.modules if m.split(".")[0] == "mini"]:
        del sys.modules[nome]
    globais._adiados.clear()
    globais.ligar(APP, "app", app._AVULSOS)


def tela(raiz: Path, nome: str, codigo: str) -> None:
    (raiz / "control" / f"{nome}.py").write_text(codigo, "utf-8")


def test_uma_tela_cita_a_outra_que_cita_a_primeira(pacote: Path) -> None:
    tela(pacote, "Aa", "class Aa(TPage):\n    def outra(self, p: Any = None):\n        return Bb\n")
    tela(
        pacote,
        "Bb",
        "class Bb(Aa):\n    vizinhas = [n for n in (1,)]\n    def outra(self):\n        return Aa\n",
    )
    globais.ligar(pacote, "mini", {})
    primeira = importlib.import_module("mini.control.Aa").Aa
    segunda = primeira.outra(None)
    assert segunda.__name__ == "Bb" and issubclass(segunda, primeira) and segunda.outra(None) is primeira


def test_duas_telas_que_herdam_uma_da_outra_recebem_erro_claro(pacote: Path) -> None:
    tela(pacote, "Cc", "class Cc(Dd): ...\n")
    tela(pacote, "Dd", "class Dd(Cc): ...\n")
    globais.ligar(pacote, "mini", {})
    with pytest.raises(ImportError, match="precisam um do outro para começar"):
        importlib.import_module("mini.control.Cc")


def test_import_explicito_e_nome_proprio_valem_mais(pacote: Path) -> None:
    """O nome do arquivo ganha do registrado: quem define ou importa não recebe outro."""
    tela(pacote, "Ee", "from decimal import Decimal as TPage\nclass Ee(TPage): ...\n")
    globais.ligar(pacote, "mini", {})
    assert importlib.import_module("mini.control.Ee").Ee.__mro__[1].__name__ == "Decimal"


def test_arquivo_sem_a_classe_e_erro_na_partida(pacote: Path) -> None:
    tela(pacote, "Ff", "class Outra: ...\n")
    globais.ligar(pacote, "mini", {})
    with pytest.raises(NucleoError, match="Sem classe com o nome do arquivo: Ff"):
        globais.registrar_tudo()


@pytest.mark.parametrize(
    "primeiro",
    [
        "app.control.admin.SystemUserList",
        "app.control.admin.SystemUnitUsersList",
        "app.model.admin.SystemUser",
        "app.service.auth.ApplicationAuthenticationService",
        "app.lib.casca",
        "partida",
    ],
)
def test_sem_import_circular_por_qualquer_porta(primeiro: str) -> None:
    codigo = f"import {primeiro}\nfrom nucleo.core import globais\nglobais.registrar_tudo()\n"
    assert (
        python(codigo + "print(SystemUserList.__name__, SystemUser.__name__)") == "SystemUserList SystemUser"
    )


def test_o_nucleo_sozinho_nao_registra_nada() -> None:
    assert python("import builtins, nucleo.engine; print(hasattr(builtins, 'TPage'))") == "False"


# --- a tela convertida -----------------------------------------------------------------------------------


def test_a_lista_de_usuarios_nao_tem_nenhum_import(navegador: Navegador) -> None:
    arvore = ast.parse((APP / "control/admin/SystemUserList.py").read_text("utf-8"))
    assert not [no for no in ast.walk(arvore) if isinstance(no, ast.Import | ast.ImportFrom)]
    AdiantiApplicationLoader.set_root(APP)
    navegador.entrar()
    assert not erros(navegador("SystemUserList"))
    # estar em builtins não muda o que o navegador alcança: a base não é achada pelo nome
    assert AdiantiApplicationLoader.autoload("SystemStandardList") is None
    assert erros(navegador("SystemStandardList"))


# --- o que o editor lê -----------------------------------------------------------------------------------


def test_os_arquivos_gerados_estao_em_dia() -> None:
    aviso = "rode python -m comando gerar-tipos"
    assert (RAIZ / "__builtins__.pyi").read_text("utf-8") == globais.texto_dos_tipos(), aviso
    pyproject = (RAIZ / "pyproject.toml").read_text("utf-8")
    assert pyproject == globais.texto_do_ruff(pyproject), aviso


def test_gera_so_o_que_mudou(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "pyproject.toml").write_text("a = 1\n# <globais>\n# </globais>\nb = 2\n", "utf-8")
    assert globais.gerar_tipos(tmp_path) == ["__builtins__.pyi", "pyproject.toml"]
    assert globais.gerar_tipos(tmp_path) == []
    monkeypatch.setitem(globais._mapa, "ClienteList", "app.control.ClienteList")
    assert globais.gerar_tipos(tmp_path) == ["__builtins__.pyi", "pyproject.toml"]
    linha = "from app.control.ClienteList import ClienteList as ClienteList"
    assert linha in (tmp_path / "__builtins__.pyi").read_text("utf-8").splitlines()
    pyproject = (tmp_path / "pyproject.toml").read_text("utf-8")
    assert (
        '    "ClienteList",\n' in pyproject
        and pyproject.startswith("a = 1\n")
        and pyproject.endswith("b = 2\n")
    )
    (tmp_path / "pyproject.toml").write_text("a = 1\n", "utf-8")
    with pytest.raises(NucleoError, match="Faltam as marcas"):
        globais.gerar_tipos(tmp_path)


@pytest.mark.parametrize(
    ("argumentos", "debug", "gera"), [([], "0", 0), (["--reload"], "0", 1), ([], "1", 1)]
)
def test_o_servidor_de_desenvolvimento_gera_na_partida(
    argumentos: list[str],
    debug: str,
    gera: int,
    config_do_app: dict[str, object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pedidos: list[Path] = []
    monkeypatch.setattr(sys, "argv", ["uvicorn", "servidor:app", *argumentos])
    monkeypatch.setattr(globais, "gerar_tipos", lambda raiz: pedidos.append(raiz) or [])
    monkeypatch.setattr(partida.AdiantiApplicationConfig, "start", lambda caminho: None)
    config_do_app["general"]["debug"] = debug  # type: ignore[index]
    partida.iniciar()
    assert pedidos == [RAIZ] * gera


def test_comando_gera_sem_partida(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("PYLAR_SEED", raising=False)
    monkeypatch.setattr(globais, "gerar_tipos", lambda raiz: ["__builtins__.pyi"])
    assert comando.main(["gerar-tipos"]) == 0
    assert capsys.readouterr().out == "__builtins__.pyi\n"


def test_o_editor_conhece_os_nomes_e_acusa_os_errados(tmp_path: Path) -> None:
    (tmp_path / "__builtins__.pyi").write_text(globais.texto_dos_tipos(), "utf-8")
    config = {"extraPaths": [str(RAIZ), str(RAIZ / "lib")], "typeCheckingMode": "standard"}
    (tmp_path / "pyrightconfig.json").write_text(json.dumps(config), "utf-8")
    (tmp_path / "tela.py").write_text(
        "class Tela(SystemStandardList):\n"
        "    def on_x(self, param: Any) -> None:\n"
        "        reveal_type(SystemUser.new_from_login(_t('a')))\n"
        "        SystemUsuario()\n"
        "        TEntry(1)\n",
        "utf-8",
    )
    comando_ = [sys.executable, "-m", "basedpyright", "--outputjson", "--pythonpath", sys.executable]
    feito = subprocess.run(comando_, cwd=tmp_path, capture_output=True, encoding="utf-8", timeout=180)
    avisos = [
        (a["range"]["start"]["line"] + 1, a["message"])
        for a in json.loads(feito.stdout)["generalDiagnostics"]
    ]
    assert [linha for linha, _ in avisos if linha > 2] == [3, 4, 5], avisos
    assert "SystemUser | None" in avisos[0][1] and '"SystemUsuario" is not defined' in avisos[1][1], avisos
