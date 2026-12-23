"""Lista de campos: mestre e detalhe no mesmo formulário.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from copy import copy
from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import com_params, emitir_comando, requisicao_atual
from nucleo.core.excecoes import NucleoError, ValidacaoError
from nucleo.util.std_class import StdClass, ler_propriedade
from nucleo.widget.form.acao_do_campo import acao_json, exigir_estatica, nome_de_funcao
from nucleo.widget.form.tfield import TField

_t = AdiantiCoreTranslator.translate


class TFieldList(TField):
    """O valor é uma lista de objetos, um por linha.

    O nome da lista vai no construtor e é a chave do `get_data`. Os campos de dentro são de cada linha, então
    não entram no formulário.
    """

    def __init__(self, name: str = "fieldlist") -> None:
        super().__init__(name)
        self._fields: dict[str, TField] = {}
        self._labels: dict[str, str] = {}
        self._fields_properties: dict[str, dict[str, Any]] = {}
        self._rows: list[dict[str, Any]] = []
        self._field_prefix = ""
        self._header = False
        self._sorting = False
        self._removable = True
        self._clonable = False
        self._allow_post_empty = True
        self._empty_rows = 0
        self._max_rows = 500
        self._height: Any = None
        self._row_actions: list[dict[str, Any]] = []
        self._sort_action: TAction | None = None
        self._remove_action: TAction | None = None
        self._clone_action: TAction | None = None
        self._total_update_action: TAction | None = None
        self._metadata: dict[str, Any] = {}

    # --- montagem ------------------------------------------------------------------------------------

    def add_field(self, label: Any, field: TField, properties: Mapping[str, Any] | None = None) -> None:
        """`properties` aceita `width`, `sum` (total no rodapé) e `uniqid` (código único na linha nova)."""
        nome = field.get_name()
        if self._field_prefix and not nome.startswith(self._field_prefix):
            nome = f"{self._field_prefix}_{nome}"
            field.set_name(nome)
        if nome in self._fields:
            raise NucleoError(_t('You have already added a field called "^1" inside the form', nome))
        self._labels[nome] = label.get_value() if hasattr(label, "get_value") else label or ""
        field.set_label(self._labels[nome])
        field.set_form_name(self._form_name)
        self._fields[nome] = field
        self._fields_properties[nome] = dict(properties or {})

    def get_fields(self) -> dict[str, TField]:
        return self._fields

    def set_form_name(self, name: str) -> None:
        super().set_form_name(name)
        for campo in self._fields.values():
            campo.set_form_name(name)

    def set_field_prefix(self, prefix: str) -> None:
        """Vai no nome dos campos na tela. O objeto de cada linha vem sem ele."""
        self._field_prefix = prefix

    def get_field_prefix(self) -> str:
        return self._field_prefix

    def add_header(self) -> None:
        """Mostra a linha de títulos."""
        self._header = True

    def make_scrollable(self, height: Any) -> None:
        """As linhas rolam dentro desta altura."""
        self._height = height

    def enable_sorting(self) -> None:
        """Deixa arrastar as linhas."""
        self._sorting = True

    def disable_remove_button(self) -> None:
        self._removable = False

    def enable_clone_button(self) -> None:
        """Botão que inclui uma linha no fim."""
        self._clonable = True

    def enable_empty_rows(self, rows: int) -> None:
        """Quantas linhas vazias mostrar quando não há nenhum item."""
        self._empty_rows = rows

    def set_max_rows(self, rows: int) -> None:
        """Quantas linhas o servidor aceita receber. O padrão é 500."""
        self._max_rows = rows

    def disable_post_empty_row(self) -> None:
        """Linha sem nada preenchido não chega ao programa."""
        self._allow_post_empty = False

    def set_metadata(self, metadata: str, value: Any) -> None:
        self._metadata[metadata] = value

    def get_metadata(self, metadata: str) -> Any:
        return self._metadata.get(metadata)

    # --- ações ---------------------------------------------------------------------------------------
    # Todas recebem _row_id, _row_index, _row_data e _field_name.

    def set_sort_action(self, action: TAction) -> None:
        self._sort_action = exigir_estatica(action, "TFieldList.set_sort_action")

    def set_remove_action(self, action: TAction) -> None:
        """Roda depois de tirar uma linha."""
        self._remove_action = exigir_estatica(action, "TFieldList.set_remove_action")

    def set_clone_action(self, clone_action: TAction | None) -> None:
        self._clone_action = clone_action and exigir_estatica(clone_action, "TFieldList.set_clone_action")

    def add_clone_action(self, clone_action: TAction | None = None) -> None:
        """Botão de incluir linha, com uma ação que roda junto."""
        self.enable_clone_button()
        self.set_clone_action(clone_action)

    def set_total_update_action(self, action: TAction) -> None:
        """Roda quando um total muda."""
        self._total_update_action = exigir_estatica(action, "TFieldList.set_total_update_action")

    def add_button_action(self, action: TAction, icon: str, title: str) -> None:
        """Botão em cada linha."""
        exigir_estatica(action, "TFieldList.add_button_action")
        self._row_actions.append({"title": title, "icon": icon, "action": action})

    def add_button_function(self, function: str, icon: str, title: str) -> None:
        """Botão em cada linha, com uma função registrada no React."""
        self._row_actions.append({"title": title, "icon": icon, "function": nome_de_funcao(function)})

    # --- linhas --------------------------------------------------------------------------------------

    def add_detail(self, item: Any, callback: Callable[[TField], Any] | None = None) -> None:
        """Uma linha. `callback(campo)` pode trocar o valor de cada campo antes de ir para a tela."""
        linha = {}
        for nome, campo in self._fields.items():
            copia = copy(campo)
            copia.set_value(self._valor_da_linha(item, nome))
            if callback is not None:
                callback(copia)
            linha[nome] = copia
        self._rows.append(linha)

    def _valor_da_linha(self, item: Any, nome: str) -> Any:
        valor = ler_propriedade(item, nome)
        return ler_propriedade(item, self._sem_prefixo(nome)) if valor is None else valor

    def set_value(self, value: Any) -> None:
        """Lista de objetos ou de dicionários. Troca todas as linhas."""
        self._rows = []
        itens = list(value or ())
        for nome, campo in self._fields.items():
            ler_rotulos = getattr(campo, "ler_rotulos", None)
            if ler_rotulos:  # uma consulta para a coluna inteira, não uma por linha
                ler_rotulos([self._valor_da_linha(item, nome) for item in itens])
        for item in itens:
            self.add_detail(item)
        super().set_value(value)

    def get_value(self) -> list[StdClass]:
        """Objeto de cada linha, com os valores que estão nos campos."""
        linhas = [{self._sem_prefixo(n): c.get_value() for n, c in linha.items()} for linha in self._rows]
        return [StdClass(**linha) for linha in linhas]

    def _sem_prefixo(self, nome: str) -> str:
        return nome.removeprefix(f"{self._field_prefix}_") if self._field_prefix else nome

    def _enviadas(self) -> list[Mapping[str, Any]]:
        enviado = requisicao_atual().params.get(self._name)
        if not isinstance(enviado, list):
            return []
        if len(enviado) > self._max_rows:  # antes de criar um campo por célula
            nome = self._label or self._name
            raise NucleoError(_t("The list ^1 accepts up to ^2 rows", nome, self._max_rows))
        return [linha for linha in enviado if isinstance(linha, Mapping)]

    def get_post_data(self) -> list[StdClass]:
        """Objeto de cada linha, na ordem da tela. Só entram os campos da lista."""
        linhas = []
        for enviada in self._enviadas():
            with com_params(enviada):
                dados = {self._sem_prefixo(n): campo.get_post_data() for n, campo in self._fields.items()}
            if self._allow_post_empty or self._preenchida(dados):
                linhas.append(StdClass(**dados))
        return linhas

    def _preenchida(self, dados: Mapping[str, Any]) -> bool:
        unicos = {self._sem_prefixo(n) for n, p in self._fields_properties.items() if p.get("uniqid")}
        return any(valor not in (None, "", []) for nome, valor in dados.items() if nome not in unicos)

    def get_row_count(self, field_name: str | None = None) -> int:
        """Linhas enviadas com este campo preenchido. Sem nome, vale o primeiro."""
        nome = field_name or next(iter(self._fields), None)
        if nome is None:
            return 0
        return sum(1 for linha in self._enviadas() if linha.get(nome) not in (None, ""))

    def validate(self) -> None:
        """Valida a lista e cada campo. O erro de linha vem como `itens.0.valor`."""
        super().validate()
        erros: dict[str, list[str]] = {}
        for posicao, linha in enumerate(self._rows):
            for nome, campo in linha.items():
                try:
                    campo.validate()
                except ValidacaoError as erro:
                    erros[f"{self._name}.{posicao}.{nome}"] = [f"{erro} ({_t('Row ^1', posicao + 1)})"]
        if erros:
            raise ValidacaoError("\n".join(m for lista in erros.values() for m in lista), campos=erros)

    # --- lista que já está na tela -------------------------------------------------------------------

    @staticmethod
    def add_rows(name: str, rows: int, form_name: str | None = None) -> None:
        """Inclui `rows` linhas vazias."""
        _comando(form_name, name, op="add_rows", rows=rows)

    @staticmethod
    def clear_rows(name: str, start: int = 0, length: int = 0, form_name: str | None = None) -> None:
        """Tira `length` linhas a partir de `start`. Zero vai até o fim."""
        _comando(form_name, name, op="clear_rows", start=start, length=length or None)

    @staticmethod
    def send_data(form_name: str, name: str, rows: Iterable[Any] | Mapping[str, list[Any]]) -> None:
        """Troca todas as linhas. Aceita lista de objetos ou, como na origem, uma lista por coluna."""
        if isinstance(rows, Mapping):
            tamanho = max((len(coluna) for coluna in rows.values()), default=0)
            linhas = [{n: c[i] for n, c in rows.items() if i < len(c)} for i in range(tamanho)]
        else:
            linhas = [_dados_da_linha(linha) for linha in rows]
        emitir_comando("send_data", form=form_name, data={name: linhas})

    # --- JSON ----------------------------------------------------------------------------------------

    def _coluna(self, nome: str, campo: TField) -> dict[str, Any]:
        propriedades = self._fields_properties[nome]
        no = campo.show() or {}
        if no.get("props", {}).get("service"):  # a busca remota precisa do rótulo do que já está escolhido
            itens = {}
            for linha in self._rows:
                itens.update(dict((linha[nome].show() or {})["props"].get("items") or ()))
            no["props"]["items"] = [[chave, rotulo] for chave, rotulo in itens.items()]
        coluna = {
            "label": self._labels[nome],
            "width": propriedades.get("width"),
            "sum": bool(propriedades.get("sum")) or None,
            "uniqid": bool(propriedades.get("uniqid")) or None,
            "field": no,
        }
        return {chave: valor for chave, valor in coluna.items() if valor is not None}

    def _props(self) -> dict[str, Any]:
        if not self._rows and self._empty_rows:
            for _ in range(self._empty_rows):
                self.add_detail({})
        linhas = [{n: (c.show() or {})["props"].get("value") for n, c in x.items()} for x in self._rows]
        botoes = [
            {**botao, "action": acao_json(botao["action"])} if "action" in botao else botao
            for botao in self._row_actions
        ]
        return {
            **super()._props(),
            "value": None,
            "fields": [self._coluna(nome, campo) for nome, campo in self._fields.items()],
            "rows": linhas,
            "sortable": self._sorting,
            "removable": self._removable,
            "clonable": self._clonable,
            "header": self._header,
            "height": self._height,
            "row_actions": botoes or None,
            "remove_action": acao_json(self._remove_action),
            "sort_action": acao_json(self._sort_action),
            "clone_action": acao_json(self._clone_action),
            "total_update_action": acao_json(self._total_update_action),
        }


def _dados_da_linha(linha: Any) -> dict[str, Any]:
    return dict(linha) if isinstance(linha, Mapping) else dict(iter(linha))


def _comando(form_name: str | None, name: str, **campos: Any) -> None:
    dados = {"form": form_name, "field": name, **campos}
    emitir_comando("field_list", **{chave: valor for chave, valor in dados.items() if valor is not None})
