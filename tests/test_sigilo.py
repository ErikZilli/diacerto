"""Item 5 de docs/revisao/2026-12-23-seguranca-reteste.md: nome de segredo escrito junto.

E o achado 3 de 2026-12-23-seguranca-paridade-servidor.md: o React esconde os mesmos nomes. Se o último teste
falhar por mudança de propósito, rode com `NUCLEO_GRAVAR_EXEMPLO=1` e depois os testes do React.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from nucleo.core.sigilo import REGRAS_DO_REACT, nome_secreto

RAIZ = Path(__file__).parents[1]
SEGREDOS = (
    "accesskey restkey encryptionkey signingkey masterkey secretkey privatekey publickey sshkey apikey"
    " chaveapi chaveprivada chavesecreta chaveacesso chavepix ACCESSKEY AccessKey Access-Key access.key"
    " my_accesskey accesskey2 bearer bearer_value pfx arquivo_pfx certificado certificate pincode"
    " cardnumber numerocartao numerocartão authcode clientsecret"
).split()
COMUNS = (
    "primarykey foreignkey foreign_id forest_keyword keyboard monkey hotkeyword chaveiro shopping_list"
    " shop_in map_index spin author authored shipping capital postcard_title certame perfil_exibido"
).split()
# os do achado, e os que põem à prova maiúscula, acento e palavra inteira
OUTROS = (
    "code codes otp pin api_key apiKey cvv cartao cartão chave_pix codigo código senhaNova HTTPAuthToken"
    " XMLKey cardNumber two_factor signed hash hashtag key keys current seed dsn connection_string"
    " connectionstring id nome class method static system_user_id codinome description PINado é"
).split()


@pytest.mark.parametrize("nome", SEGREDOS)
def test_5_segredo_escrito_junto(nome: str) -> None:
    assert nome_secreto(nome)


@pytest.mark.parametrize("nome", COMUNS)
def test_5_nome_comum_continua_visivel(nome: str) -> None:
    assert not nome_secreto(nome)


@pytest.mark.parametrize("nome", "code otp pin api_key cvv cartao chave_pix codigo código".split())
def test_3_nomes_do_achado(nome: str) -> None:
    assert nome_secreto(nome)


def test_3_o_react_usa_as_mesmas_regras() -> None:
    nomes = {nome: nome_secreto(nome) for nome in (*SEGREDOS, *COMUNS, *OUTROS)}
    for caminho, gerado in (
        ("lib/nucleo-react/util/sigilo.json", REGRAS_DO_REACT),
        ("tests/nucleo-react/do-python-sigilo.json", nomes),
    ):
        arquivo = RAIZ / caminho
        if os.environ.get("NUCLEO_GRAVAR_EXEMPLO"):
            texto = json.dumps(gerado, ensure_ascii=False, indent=1)
            arquivo.write_text(f"{texto}\n", "utf-8", newline="\n")
        assert json.loads(arquivo.read_text("utf-8")) == gerado
