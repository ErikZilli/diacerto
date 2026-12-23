from __future__ import annotations

from typing import Any

import pytest

from nucleo.control import TAction, TPage, TWindow
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader, AdiantiCoreApplication
from nucleo.core.contexto import escopo_requisicao
from nucleo.core.excecoes import NucleoError
from nucleo.util.std_class import StdClass
from nucleo.widget.base import TElement

chamadas: list[str] = []


class Tela(TPage):
    def on_ver(self, param: Any) -> None:
        chamadas.append("on_ver")
        self.add(f"id {param.get('id')}")

    @staticmethod
    def on_mudar(param: Any) -> None:
        chamadas.append("on_mudar")

    def on_abrir(self, param: Any) -> None:
        janela = Janela.create("Detalhe", 0.5, 300)
        janela.add("dentro")
        janela.show()


class Externa(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.add(Tela(param))


class Janela(TWindow):
    pass


@pytest.fixture(autouse=True)
def paginas(monkeypatch: pytest.MonkeyPatch) -> None:
    chamadas.clear()
    for classe in (Tela, Externa, Janela):
        monkeypatch.setitem(AdiantiApplicationLoader._carregadas, classe.__name__, classe)
    config = {"general": {"debug": "1"}, "permission": {"public_classes": ["Tela", "Externa", "Janela"]}}
    AdiantiApplicationConfig.load(config)


def rodar(**params: Any) -> dict[str, Any]:
    with escopo_requisicao(params):
        return AdiantiCoreApplication.run()


def test_acao_no_formato_do_contrato() -> None:
    acao = TAction([Tela, "on_ver"], {"id": 3, "class": "Outra", "static": None})
    assert acao.to_json() == {
        "class": "Tela",
        "method": "on_ver",
        "params": {"id": 3},
        "static": False,
        "post": False,
    }
    assert TAction([Tela, "on_mudar"]).to_json(post=True)["static"] is True
    acao.set_post()
    acao.disable_state()
    assert acao.to_json()["post"] is True and acao.to_json()["register_state"] is False


@pytest.mark.parametrize(
    "ruim", [None, "on_ver", [Tela, "nada"], [Tela, "set_property"], ["Nada", "x"], [Tela, 1]]
)
def test_acao_que_nao_existe(ruim: Any) -> None:
    with pytest.raises(NucleoError):
        TAction(ruim)


def test_prepare_troca_campos_e_mantem_o_tipo() -> None:
    acao = TAction([Tela, "on_ver"], {"id": "{id}", "texto": "{id}: {nome}", "fixo": "x"})
    pronta = acao.prepare(StdClass(id=7, nome="{id} Ana"))
    assert pronta.get_parameters() == {"id": 7, "texto": "7: {id} Ana", "fixo": "x"}
    assert acao.get_parameters()["id"] == "{id}", "a original não muda"
    todos = TAction([Tela, "on_ver"], {"*": "1"}).prepare(StdClass(id=7, nome="{id}"))
    assert todos.get_parameters() == {"id": 7, "nome": "{id}"}, "dado do registro não é lido como modelo"


def test_serialize() -> None:
    assert (
        TAction([Tela, "on_mudar"], {"a": "b c"}).serialize() == "/?class=Tela&method=on_mudar&a=b+c&static=1"
    )


def test_pagina_roda_o_metodo_uma_vez() -> None:
    envelope = rodar(**{"class": "Tela", "method": "on_ver", "id": "<b>"})
    assert envelope["page"]["tree"] == {"type": "TPage", "children": ["id <b>"]}
    assert envelope["page"]["layout"] == "shell" and chamadas == ["on_ver"]


def test_pagina_dentro_de_outra_nao_roda_o_metodo() -> None:
    assert rodar(**{"class": "Externa"})["page"]["tree"]["children"] == [{"type": "TPage"}]
    assert chamadas == []


def test_estatico_nao_devolve_pagina() -> None:
    assert rodar(**{"class": "Tela", "method": "on_mudar", "static": "1"})["page"] is None
    assert chamadas == ["on_mudar"]


def test_janela_pedida_e_janela_aberta_por_metodo() -> None:
    pagina = rodar(**{"class": "Janela"})["page"]
    assert (pagina["target"], pagina["window"]) == ("window", {"width": 1000, "height": 500})
    [comando] = rodar(**{"class": "Tela", "method": "on_abrir"})["commands"]
    assert comando["command"] == "open_window"
    assert comando["page"]["title"] == "Detalhe" and comando["page"]["window"]["width"] == "50%"
    assert comando["page"]["tree"]["children"] == ["dentro"]


def test_janela_nao_aceita_container() -> None:
    with pytest.raises(NucleoError):
        Janela().set_target_container("x")


def test_pagina_sem_construtor_avisa() -> None:
    class Torta(TPage):
        def __init__(self) -> None:
            self._hidden = False
            self._wrapped = True

    with pytest.raises(NucleoError, match="TPage"):
        Torta().show()


def test_elemento_texto_e_sempre_texto() -> None:
    no = TElement.tag("p", ["<script>", TElement.tag("b", "x")], {"class": "c", "id": "i"}).show()
    assert no == {
        "type": "TElement",
        "id": "i",
        "props": {"tag": "p", "attributes": {"class": "c", "id": "i"}},
        "children": [
            "<script>",
            {"type": "TElement", "props": {"tag": "b", "attributes": {}}, "children": ["x"]},
        ],
    }
