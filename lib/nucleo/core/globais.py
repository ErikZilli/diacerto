"""Todas as classes do Núcleo e da aplicação à mão, sem import, como o AdiantiCoreLoader da origem faz.

Lá o PHP pede cada classe ao carregador na hora do uso. Em Python o nome precisa já existir, então:

- cada módulo da aplicação, ao ser importado, recebe em `builtins` os nomes que usa e não importa. As bases
  das classes chegam antes de ele rodar; o que só aparece dentro das funções chega depois. Assim uma tela
  pode citar outra que cita a primeira;
- `registrar_tudo`, na partida, põe o resto. Dali em diante todo nome vale em qualquer lugar.

Nome repetido, ou igual a um do Python, é erro na partida: nunca um esconde o outro.

O Núcleo não usa isto: ele importa o que precisa. Quem usa é `app/`, em `app/__init__.py`.
"""

from __future__ import annotations

import builtins
import dis
import sys
from collections.abc import Iterable, Iterator, Mapping, Sequence
from importlib import import_module
from importlib.abc import MetaPathFinder
from importlib.machinery import ModuleSpec, PathFinder, SourceFileLoader
from pathlib import Path
from types import CodeType, ModuleType
from typing import Any

from nucleo.core.adianti_application_loader import AdiantiApplicationLoader
from nucleo.core.adianti_class_map import AdiantiClassMap
from nucleo.core.excecoes import NucleoError

# Do Núcleo e fora do mapa de classes, porque a origem não tem ou porque não são classes
_AVULSOS = {
    "Any": "typing",
    "abre_por_link": "nucleo.core.permissao",
    "BancoError": "nucleo.core.excecoes",
    "MuitosPedidosError": "nucleo.core.excecoes",
    "NaoAutenticadoError": "nucleo.core.excecoes",
    "NaoEncontradoError": "nucleo.core.excecoes",
    "NucleoError": "nucleo.core.excecoes",
    "PedidoInvalidoError": "nucleo.core.excecoes",
    "PermissaoNegadaError": "nucleo.core.excecoes",
    "ValidacaoError": "nucleo.core.excecoes",
    "CacheBackend": "nucleo.registry",
    "FileSessionHandler": "nucleo.registry",
    "MemoryCacheBackend": "nucleo.registry",
    "MemorySessionHandler": "nucleo.registry",
    "SessionHandler": "nucleo.registry",
    "Connection": "nucleo.database",
    "Result": "nucleo.database",
    "StdClass": "nucleo.util",
}
_DO_PYTHON = frozenset(dir(builtins))
_NA_HORA = ("<lambda>", "<listcomp>", "<setcomp>", "<dictcomp>", "<genexpr>")

_mapa: dict[str, str] = {}  # {nome: módulo}
_adiados: set[str] = set()


def do_nucleo() -> list[tuple[str, str]]:
    """`(nome, módulo)` de tudo o que o Núcleo oferece."""
    classes = [(nome, caminho.partition(":")[0]) for nome, caminho in AdiantiClassMap.get_map().items()]
    return [*classes, *_AVULSOS.items()]


def juntar(pares: Iterable[tuple[str, str]]) -> dict[str, str]:
    """`{nome: módulo}`. Nome em dois módulos, ou igual a um do Python, é erro."""
    mapa: dict[str, str] = {}
    for nome, modulo in pares:
        if nome in _DO_PYTHON:
            raise NucleoError(f"{nome}, de {modulo}, tem o nome de algo do Python. Troque o nome da classe.")
        if nome in mapa:
            raise NucleoError(f"{nome} existe em {mapa[nome]} e em {modulo}. Troque o nome de uma das duas.")
        mapa[nome] = modulo
    return mapa


def ligar(raiz: Path, pacote: str, avulsos: Mapping[str, str]) -> None:
    """Chamar no `__init__.py` do pacote da aplicação. `avulsos`: o que não tem o nome do arquivo."""
    da_aplicacao = AdiantiApplicationLoader.list_classes(raiz, pacote)
    mapa = juntar([*do_nucleo(), *da_aplicacao, *avulsos.items()])
    _mapa.clear()
    _mapa.update(mapa)
    sys.meta_path[:] = [achador for achador in sys.meta_path if not isinstance(achador, _Achador)]
    sys.meta_path.insert(0, _Achador(pacote))


def nomes() -> dict[str, str]:
    """`{nome: módulo}`, em ordem de nome."""
    return dict(sorted(_mapa.items()))


def registrar_tudo() -> None:
    """Importa todas as classes. Tela com erro de escrita para a partida, e não o primeiro acesso."""
    for nome in _mapa:
        _trazer(nome)
    if faltam := sorted(nome for nome in _mapa if nome not in vars(builtins)):
        raise NucleoError(f"Sem classe com o nome do arquivo: {', '.join(faltam)}")


def _trazer(nome: str) -> bool:
    if nome in vars(builtins):
        return True
    valor = getattr(import_module(_mapa[nome]), nome, None)
    if valor is None:  # o módulo ainda está no meio do próprio import
        _adiados.add(nome)
        return False
    setattr(builtins, nome, valor)
    _adiados.discard(nome)
    return True


class _Carregador(SourceFileLoader):
    def exec_module(self, module: ModuleType) -> None:
        codigo = self.get_code(module.__name__)
        antes, depois = _pedidos(codigo) if codigo else (set(), set())
        for nome in sorted(antes):
            if not _trazer(nome):
                raise ImportError(
                    f"{module.__name__} e {_mapa[nome]} precisam um do outro para começar. "
                    f"Um dos dois tem de usar {nome} só dentro de uma função."
                )
        super().exec_module(module)
        for nome in sorted(depois | _adiados):
            _trazer(nome)


class _Achador(MetaPathFinder):
    def __init__(self, pacote: str) -> None:
        self._inicio = f"{pacote}."

    def find_spec(
        self, fullname: str, path: Sequence[str] | None, target: ModuleType | None = None
    ) -> ModuleSpec | None:
        if not fullname.startswith(self._inicio):
            return None
        spec = PathFinder.find_spec(fullname, path, target)
        if spec is not None and type(spec.loader) is SourceFileLoader:
            spec.loader = _Carregador(fullname, spec.loader.path)
        return spec


def _pedidos(codigo: CodeType) -> tuple[set[str], set[str]]:
    """Os nomes do mapa que o módulo usa sem definir: `(para começar, só dentro de funções)`."""
    proprios = {i.argval for i in dis.get_instructions(codigo) if i.opname in ("STORE_NAME", "STORE_GLOBAL")}
    antes: set[str] = set()
    depois: set[str] = set()
    for parte, na_hora in _partes(codigo, True):
        if not _mapa.keys() & set(parte.co_names) - proprios:
            continue
        lidos = {i.argval for i in dis.get_instructions(parte) if i.opname in ("LOAD_NAME", "LOAD_GLOBAL")}
        (antes if na_hora else depois).update(lidos & _mapa.keys() - proprios)
    return antes, depois - antes


def _partes(codigo: CodeType, na_hora: bool) -> Iterator[tuple[CodeType, bool]]:
    """Cada trecho do módulo, e se ele roda já no import: o corpo das classes roda, o das funções não."""
    yield codigo, na_hora
    for parte in codigo.co_consts:
        if isinstance(parte, CodeType):
            funcao = bool(parte.co_flags & 0x2) and parte.co_name not in _NA_HORA  # CO_NEWLOCALS
            yield from _partes(parte, na_hora and not funcao)


# --- o que o editor e o ruff leem ------------------------------------------------------------------------

_MARCAS = ("# <globais>", "# </globais>")


def texto_dos_tipos() -> str:
    """O `__builtins__.pyi`, que o Pylance e o pyright leem da raiz do projeto."""
    linhas = sorted(f"from {modulo} import {nome} as {nome}" for nome, modulo in _mapa.items())
    return "\n".join(["# Gerado por `python -m comando gerar-tipos`. Não editar.", *linhas, ""])


def texto_do_ruff(pyproject: str) -> str:
    """O `pyproject.toml` com a lista `builtins` em dia, entre as duas marcas."""
    comeco, fim = _MARCAS
    antes, _, resto = pyproject.partition(comeco)
    _, achou, depois = resto.partition(fim)
    if not achou:
        raise NucleoError(f"Faltam as marcas {comeco} e {fim} no pyproject.toml")
    lista = "".join(f'    "{nome}",\n' for nome in nomes())
    return f"{antes}{comeco}\nbuiltins = [\n{lista}]\n{fim}{depois}"


def gerar_tipos(raiz: Path) -> list[str]:
    """Refaz os dois arquivos, só se algo mudou. Devolve os nomes dos que mudaram."""
    mudaram = []
    pyproject = raiz / "pyproject.toml"
    novos: dict[Path, Any] = {
        raiz / "__builtins__.pyi": texto_dos_tipos(),
        pyproject: texto_do_ruff(_ler(pyproject)),
    }
    for arquivo, texto in novos.items():
        if _ler(arquivo) != texto:
            arquivo.write_text(texto, "utf-8", newline="\n")
            mudaram.append(arquivo.name)
    return mudaram


def _ler(arquivo: Path) -> str:
    return arquivo.read_text("utf-8") if arquivo.exists() else ""  # sem se importar com o fim de linha
