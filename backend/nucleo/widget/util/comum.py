"""O que as peças de widget/util têm em comum: ação de item, modelo de item, balão, ícone e data."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import date, datetime
from pathlib import Path
from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.util.adianti_template_handler import AdiantiTemplateHandler
from nucleo.util.endereco import endereco_seguro
from nucleo.util.std_class import StdClass, ler_propriedade, to_text
from nucleo.widget.base.telement import desenhar, texto_do_no
from nucleo.widget.template.leitor import ler_html

_t = AdiantiCoreTranslator.translate

Condicao = Callable[[Any], Any] | None


def compacto(props: Mapping[str, Any]) -> dict[str, Any]:
    """Tira o que é igual ao padrão do cliente: None, False, texto e lista vazios. Zero fica."""
    return {k: v for k, v in props.items() if v is not None and v is not False and v not in ("", [], {})}


def simples(valor: Any) -> Any:
    """Valor de propriedade: número e texto como vieram, o resto em texto."""
    return valor if valor is None or type(valor) in (int, float, str) else to_text(valor)


def parametro_invalido(valor: Any, onde: str) -> NucleoError:
    return NucleoError(_t("Invalid parameter (^1) in ^2", to_text(valor), onde))


# --- ações -------------------------------------------------------------------------------------------


def visivel(condicao: Condicao, objeto: Any) -> bool:
    return condicao is None or bool(condicao(objeto))


def acao_json(
    acao: TAction | None, objeto: Any = None, parametros: Mapping[str, Any] | None = None, post: bool = False
) -> dict[str, Any] | None:
    """Ação pronta para o item. A original não muda: ela serve para todos os itens."""
    if acao is None:
        return None
    pronta = acao if objeto is None else acao.prepare(objeto)
    return pronta.clone_with_parameters(parametros).to_json(post)


def exigir_estatica(acao: TAction, onde: str) -> TAction:
    if not acao.is_static():
        raise NucleoError(_t("Action (^1) must be static to be used in ^2", acao.to_string(), onde))
    return acao


def acao_que_grava(acao: TAction | None) -> dict[str, Any] | None:
    """Arrastar, mover e esticar: sempre por POST e sem trocar a tela, nunca pelo endereço."""
    if acao is None:
        return None
    pronta = acao.to_json()
    return pronta if pronta.get("disabled") else {**pronta, "post": True, "static": True}


def icone(valor: Any) -> str | None:
    """Aceita o texto do ícone ou um TImage."""
    from nucleo.widget.util.timage import TImage

    return valor.get_icon() if isinstance(valor, TImage) else valor or None


def item_de_menu(
    rotulo: str, acao: Any, imagem: Any = None, dica: str | None = None, post: bool = False
) -> dict[str, Any]:
    """`acao` é um TAction ou o nome de uma função registrada no cliente."""
    item = compacto({"kind": "action", "label": rotulo, "icon": icone(imagem), "title": dica})
    if isinstance(acao, TAction):
        item["action"] = acao.to_json(post)
    elif acao:
        item["function"] = str(acao)
    return item


# --- modelo de item ----------------------------------------------------------------------------------


def texto(modelo: Any, objeto: Any) -> str:
    """Texto com `{campo}` trocado. Marcação que o modelo tiver some, o valor fica como está."""
    modelo = to_text(modelo)
    if "<" not in modelo:
        return AdiantiTemplateHandler.replace(modelo, objeto)
    return "".join(texto_do_no(no) for no in conteudo(modelo, objeto))


def conteudo(modelo: Any, objeto: Any = None, metodos: bool = False) -> list[Any]:
    """Nós de um componente, de uma lista ou de um texto de modelo com `{campo}`.

    O modelo é escrito pelo programador. A marcação dele é lida antes da troca, então valor digitado por
    pessoa nunca vira marcação: para isso ele tem que entrar por `{campo}`, não somado ao texto.
    """
    if modelo is None or modelo == "":
        return []
    if isinstance(modelo, list | tuple):
        return [no for parte in modelo for no in conteudo(parte, objeto, metodos)]
    if hasattr(modelo, "show"):
        return desenhar([modelo])
    return preencher(ler_html(to_text(modelo)), objeto, metodos)


def conteudo_do_arquivo(caminho: str | Path, objeto: Any) -> list[Any]:
    """Modelo em arquivo. Só a seção `main` aparece, como na origem."""
    from nucleo.widget.template.thtml_renderer import THtmlRenderer

    modelo = THtmlRenderer(caminho)
    modelo.enable_section("main")
    modelo.enable_translation()
    return preencher(modelo.show()["props"]["template"], objeto)


def preencher(nos: list[Any], objeto: Any, metodos: bool = False) -> list[Any]:
    def trocar(modelo: str) -> str:
        return modelo if objeto is None else AdiantiTemplateHandler.replace(modelo, objeto, None, metodos)

    saida: list[Any] = []
    for no in nos:
        if isinstance(no, str):
            saida += filter(None, [trocar(no)])
        elif no["type"] == "TSection":
            saida += preencher(no.get("children", []), objeto, metodos)
        else:
            atributos = {nome: trocar(valor) for nome, valor in no["props"]["attributes"].items()}
            for nome in ("href", "src"):
                if nome in atributos and not endereco_seguro(atributos[nome], nome == "src"):
                    del atributos[nome]
            pronto = {**no, "props": {**no["props"], "attributes": atributos}}
            if "children" in no:
                pronto["children"] = preencher(no["children"], objeto, metodos)
            saida.append(pronto)
    return saida


def balao(
    titulo: Any, corpo: Any, objeto: Any = None, lado: str | None = None, metodos: bool = False
) -> dict[str, Any]:
    if isinstance(corpo, str):
        corpo = corpo.replace("\n", "<br>")
    return compacto(
        {
            "title": texto(titulo, objeto or StdClass()),
            "content": conteudo(corpo, objeto, metodos),
            "side": lado,
        }
    )


def chave_do_objeto(objeto: Any) -> Any:
    chave = getattr(objeto, "get_primary_key_value", None)
    return simples(chave() if callable(chave) else ler_propriedade(objeto, "id"))


# --- data --------------------------------------------------------------------------------------------


def ler_data(valor: Any, onde: str) -> datetime:
    """Data ou data e hora, do banco ou do cliente, sem fuso."""
    if isinstance(valor, datetime):
        return valor.replace(tzinfo=None)
    try:
        return datetime.fromisoformat(
            valor.isoformat() if isinstance(valor, date) else to_text(valor)
        ).replace(tzinfo=None)
    except ValueError:
        raise parametro_invalido(valor, onde) from None


def data_iso(valor: Any, onde: str) -> str | None:
    """Formato do contrato: `2026-12-22` ou `2026-12-22T14:30:00`."""
    if valor in (None, ""):
        return None
    so_dia = len(to_text(valor)) <= 10
    lida = ler_data(valor, onde)
    return lida.date().isoformat() if so_dia else lida.isoformat(timespec="seconds")
