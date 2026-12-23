"""Item 5 de docs/revisao/2026-12-23-seguranca-reteste.md: nome de segredo escrito junto."""

from __future__ import annotations

import pytest

from nucleo.core.sigilo import nome_secreto


@pytest.mark.parametrize(
    "nome",
    "accesskey restkey encryptionkey signingkey masterkey secretkey privatekey publickey sshkey apikey"
    " chaveapi chaveprivada chavesecreta chaveacesso chavepix ACCESSKEY AccessKey Access-Key access.key"
    " my_accesskey accesskey2 bearer bearer_value pfx arquivo_pfx certificado certificate pincode"
    " cardnumber numerocartao numerocartão authcode clientsecret".split(),
)
def test_5_segredo_escrito_junto(nome: str) -> None:
    assert nome_secreto(nome)


@pytest.mark.parametrize(
    "nome",
    "primarykey foreignkey foreign_id forest_keyword keyboard monkey hotkeyword chaveiro shopping_list"
    " shop_in map_index spin author authored shipping capital postcard_title certame perfil_exibido".split(),
)
def test_5_nome_comum_continua_visivel(nome: str) -> None:
    assert not nome_secreto(nome)
