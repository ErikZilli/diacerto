"""Modelo HTML com variáveis e seções. O modelo vai em nós permitidos e os valores vão à parte.

Na origem o valor é trocado no HTML pronto. Aqui quem troca é o cliente, em texto: valor digitado por
pessoa nunca vira marcação. Por isso `|raw`, `RAW:` e `disableHtmlConversion` não existem.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

from nucleo.core.adianti_core_loader import AdiantiCoreLoader
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.util.adianti_template_handler import AdiantiTemplateHandler
from nucleo.util.std_class import is_scalar, ler_propriedade, to_text
from nucleo.widget.template.html import montar_html
from nucleo.widget.template.leitor import ler_modelo

_VARIAVEL = re.compile(r"\{\{([\w.]+)\}\}")
_FUNCAO = re.compile(r"\b(?:evaluate|date_format|number_format)\(")
_ATRIBUICAO = re.compile(r"\s*\{%\s*set\s+(\w+)\s*(\+?=)\s*(.*?)\s*%\}\s*", re.DOTALL)
_arquivos: dict[tuple[str, int], str] = {}


class THtmlRenderer:
    def __init__(self, path: str | Path) -> None:
        arquivo = Path(path)
        if not arquivo.is_file():
            raise NucleoError(f"{AdiantiCoreTranslator.translate('File not found')}: {path}")
        chave = (str(arquivo), arquivo.stat().st_mtime_ns)  # arquivo mudado é lido de novo
        if chave not in _arquivos:
            _arquivos[chave] = arquivo.read_text("utf-8")
        self._iniciar(_arquivos[chave])

    def _iniciar(self, modelo: str) -> None:
        self._template = modelo
        self._sections: dict[str, Any] = {}
        self._translation = False
        self._id: str | None = None

    @classmethod
    def create(cls, path: str | Path, replaces: Any = None) -> THtmlRenderer:
        html = cls(path)
        html.enable_section("main", replaces)
        return html

    @classmethod
    def create_from_string(cls, string: str) -> THtmlRenderer:
        """O texto é modelo escrito pelo programador. Dado de pessoa entra por `enable_section`."""
        html = cls.__new__(cls)
        html._iniciar(string)
        return html

    def enable_translation(self) -> None:
        self._translation = True

    def enable_section(self, section_name: str, replacements: Any = None, repeat: bool = False) -> None:
        """`repeat` repete a seção para cada item de `replacements`."""
        self._sections[section_name] = list(replacements or []) if repeat else replacements

    def disable_section(self, section_name: str) -> None:
        self._sections.pop(section_name, None)

    def show(self, param: Any = None) -> dict[str, Any]:
        return {"type": "THtmlRenderer", "props": _Montagem(self._conteudo(), self._sections).props()}

    def get_contents(self) -> str:
        """HTML pronto, com os valores escapados: e-mail, impressão e arquivo."""
        return montar_html(self.show()["props"])

    def _conteudo(self) -> str:
        if not self._translation:
            return self._template
        tradutor: Any = AdiantiCoreLoader.autoload("ApplicationTranslator")
        return tradutor.translate_template(self._template) if tradutor else self._template


class _Escopo:
    """Valores de um nível do modelo e o que dele vai para o cliente."""

    def __init__(self, valores: Any, saida: dict[str, Any], caminho: str = "") -> None:
        self.valores = valores
        self.saida = saida
        self.caminho = caminho

    def achar(self, nome: str) -> tuple[bool, Any]:
        if self.valores is None or is_scalar(self.valores) or isinstance(self.valores, list | tuple):
            return False, None
        if isinstance(self.valores, Mapping):
            return nome in self.valores, self.valores.get(nome)
        valor = ler_propriedade(self.valores, nome)
        return valor is not None or nome in getattr(self.valores, "__dict__", ()), valor


class _Montagem:
    """Junta modelo e valores: `template`, `data` só com o que o modelo cita, e `components`."""

    def __init__(self, conteudo: str, secoes: Mapping[str, Any]) -> None:
        self._secoes = dict(secoes)
        self._funcoes: dict[str, str] = {}
        self._totais: dict[str, Any] = {}
        self._data: dict[str, Any] = {}
        self._componentes: dict[str, Any] = {}
        self._citam_componente: set[str] = set()
        self._mostradas: set[int] = set()

        nos = self._preparar(ler_modelo(conteudo))
        principal = self._secoes.pop("main", None)
        if isinstance(principal, list):
            self._secoes["main"] = principal
            nos = [n for n in nos if _eh_secao(n)]
        else:
            nos = [f for n in nos for f in (n.get("children", []) if _eh_secao(n, "main") else [n])]
            if "main" not in secoes:
                nos = [n for n in nos if _eh_secao(n)]
        self._raiz = _Escopo(principal, self._data)
        self._coletar(nos, [self._raiz])
        self._template = self._podar(nos)

    def props(self) -> dict[str, Any]:
        partes = {"template": self._template, "data": self._data, "components": self._componentes}
        return {nome: parte for nome, parte in partes.items() if parte or nome == "template"}

    # --- modelo ---

    def _preparar(self, nos: list[Any]) -> list[Any]:
        """Tira do texto as contas e os formatos: o servidor calcula e o cliente só mostra o resultado."""
        saida: list[Any] = []
        for no in nos:
            if isinstance(no, str):
                partes = _ATRIBUICAO.split(no)  # texto, variável, operador, conta, texto...
                for i in range(0, len(partes), 4):
                    if partes[i]:
                        saida.append(self._separar_funcoes(partes[i]))
                    if i + 3 < len(partes):
                        saida.append({"type": "", "conta": tuple(partes[i + 1 : i + 4])})
                continue
            atributos = no["props"].get("attributes", {})
            atributos.update({nome: self._separar_funcoes(valor) for nome, valor in atributos.items()})
            if "children" in no:
                no["children"] = self._preparar(no["children"])
            saida.append(no)
        return saida

    def _separar_funcoes(self, texto: str) -> str:
        partes, pos = [], 0
        while achado := _FUNCAO.search(texto, pos):
            fim = _fechamento(texto, achado.end())
            if not fim:
                break
            nome = f"_f{len(self._funcoes) + 1}"
            self._funcoes[nome] = texto[achado.start() : fim]
            partes += [texto[pos : achado.start()], f"{{{{{nome}}}}}"]
            pos = fim
        return "".join(partes) + texto[pos:]

    def _podar(self, nos: list[Any]) -> list[Any]:
        """Seção que não aparece nem sai do servidor. Componente fica sozinho no seu texto."""
        saida: list[Any] = []
        for no in nos:
            if isinstance(no, str):
                saida += self._isolar_componentes(no)
            elif no["type"] and (not _eh_secao(no) or id(no) in self._mostradas):
                if "children" in no:
                    no["children"] = self._podar(no["children"])
                saida.append(no)
        return saida

    def _isolar_componentes(self, texto: str) -> Iterator[str]:
        inicio = 0
        for achado in _VARIAVEL.finditer(texto):
            if achado[1] in self._citam_componente:
                yield from filter(None, (texto[inicio : achado.start()], achado[0]))
                inicio = achado.end()
        if texto[inicio:]:
            yield texto[inicio:]

    # --- valores ---

    def _coletar(self, nos: list[Any], escopos: list[_Escopo]) -> None:
        for no in nos:
            if isinstance(no, str):
                self._citar(no, escopos, True)
            elif "conta" in no:
                nome, operador, conta = no["conta"]
                valor = AdiantiTemplateHandler.evaluate_expression(self._trocar(conta, escopos))
                self._totais[nome] = self._totais.get(nome, 0) + valor if operador == "+=" else valor
            elif _eh_secao(no):
                self._coletar_secao(no, escopos)
            else:
                for valor in no["props"]["attributes"].values():
                    self._citar(valor, escopos, False)
                self._coletar(no.get("children", []), escopos)

    def _coletar_secao(self, no: dict[str, Any], escopos: list[_Escopo]) -> None:
        nome, filhos = no["props"]["name"], no.get("children", [])
        for escopo in escopos:
            achou, valor = escopo.achar(nome)
            if achou and valor is not None:
                break
        else:
            if nome not in self._secoes:
                return
            escopo, valor = self._raiz, self._secoes[nome]
            valor = True if valor is None else valor
        caminho = f"{escopos[0].caminho}{nome}."
        if isinstance(valor, list | tuple):
            itens = escopo.saida.setdefault(nome, [{} for _ in valor])
            for i, item in enumerate(valor):
                self._coletar(filhos, [_Escopo(item, itens[i], f"{caminho}{i}."), *escopos])
            if not valor:
                return
        elif valor is True:
            escopo.saida[nome] = True
            self._coletar(filhos, escopos)
        elif is_scalar(valor):
            return
        else:
            interno = _Escopo(valor, escopo.saida.setdefault(nome, {}), caminho)
            self._coletar(filhos, [interno, *escopos])
        self._mostradas.add(id(no))

    def _procurar(self, nome: str, escopos: list[_Escopo]) -> tuple[_Escopo | None, Any]:
        """O nível que tem a variável, de dentro para fora, e o valor dela."""
        primeiro, *resto = nome.split(".")
        if not resto and primeiro in self._totais:
            return self._raiz, self._totais[primeiro]
        for escopo in escopos:
            achou, valor = escopo.achar(primeiro)
            if achou:
                for parte in resto:
                    valor = None if valor is None or is_scalar(valor) else ler_propriedade(valor, parte)
                return escopo, valor
        return None, None

    def _trocar(self, texto: str, escopos: list[_Escopo]) -> str:
        return _VARIAVEL.sub(lambda m: _texto(self._procurar(m[1], escopos)[1]), texto)

    def _citar(self, texto: str, escopos: list[_Escopo], aceita_componente: bool) -> None:
        for nome in _VARIAVEL.findall(texto):
            if nome in self._funcoes:
                conta = self._trocar(self._funcoes[nome], escopos)
                escopos[0].saida[nome] = AdiantiTemplateHandler.replace_functions(conta)
                continue
            escopo, valor = self._procurar(nome, escopos)
            if escopo is None:
                continue
            if hasattr(valor, "show"):
                chave = escopo.caminho + nome
                if aceita_componente and chave not in self._componentes:
                    desenhado = valor.show()
                    if desenhado is not None:
                        self._componentes[chave] = desenhado
                self._citam_componente.add(nome)
            elif valor is None or is_scalar(valor):
                _guardar(
                    escopo.saida,
                    nome.split("."),
                    valor if type(valor) is int or valor is None else to_text(valor),
                )


def _eh_secao(no: Any, nome: str | None = None) -> bool:
    return isinstance(no, dict) and no["type"] == "TSection" and nome in (None, no["props"]["name"])


def _texto(valor: Any) -> str:
    return to_text(valor) if is_scalar(valor) else ""


def _fechamento(texto: str, abre: int) -> int:
    """Posição depois do parêntese que fecha, ou 0."""
    nivel = 1
    for fim in range(abre, len(texto)):
        nivel += {"(": 1, ")": -1}.get(texto[fim], 0)
        if not nivel:
            return fim + 1
    return 0


def _guardar(saida: dict[str, Any], partes: list[str], valor: Any) -> None:
    for parte in partes[:-1]:
        filho = saida.get(parte)
        if not isinstance(filho, dict):
            filho = saida[parte] = {}
        saida = filho
    saida[partes[-1]] = valor
