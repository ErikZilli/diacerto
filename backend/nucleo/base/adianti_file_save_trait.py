"""Grava os arquivos enviados pelos campos TFile e TMultiFile, em pasta ou dentro do banco.

O campo devolve `{file_name, upload_id}` para arquivo novo, `{file_id, file_name}` para o que não mudou
e None para o que foi tirado. A origem confia nos caminhos que o navegador manda, inclusive no do
arquivo a apagar. Aqui o caminho antigo é sempre lido do banco.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import base64
import secrets
import shutil
from pathlib import Path
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.arquivos import (
    codigo_do_servidor,
    conferir_pasta_de_anexos,
    consumir_envio,
    esquecer_anexo,
    id_do_arquivo,
    nome_do_anexo,
    nome_seguro,
    pasta_dos_arquivos_do_banco,
    registrar_anexo,
)
from nucleo.core.excecoes import NucleoError
from nucleo.database import TCriteria, TDatabase, TFilter, TTransaction
from nucleo.database.trecord import resolver_classe
from nucleo.util.std_class import StdClass

_t = AdiantiCoreTranslator.translate


class AdiantiFileSaveTrait:
    # --- em pasta ------------------------------------------------------------------------------------

    def save_file(self, object: Any, data: Any, input_name: str, target_path: str) -> StdClass | None:
        """Um arquivo, com o caminho em uma coluna do próprio registro."""
        if not _veio(data, input_name):
            return None
        valor = _dados(data, input_name)
        pasta = f"{target_path.rstrip('/')}/{_pasta_da_chave(object)}"
        antigo = _colunas(object, input_name)[input_name]
        novo = antigo if valor else None
        if valor and valor.get("upload_id"):
            novo = _mover(valor["upload_id"], input_name, pasta)
        elif valor and (not antigo or valor.get("file_id") != id_do_arquivo(antigo)):
            raise NucleoError(_t("File not found"))  # código inventado, ou o arquivo já mudou em outra tela
        _gravar(object, {input_name: novo})
        if antigo and antigo != novo:
            _apagar(antigo, pasta)
        setattr(object, input_name, novo)
        setattr(data, input_name, _para_o_campo(novo, id_do_arquivo(novo)) if novo else None)
        return StdClass({object.get_primary_key(): object.get_primary_key_value(), input_name: novo})

    def save_files(
        self,
        object: Any,
        data: Any,
        input_name: str,
        target_path: str,
        model_files: Any,
        file_field: str,
        foreign_key: str,
    ) -> list[Any]:
        """Vários arquivos, um registro de `model_files` para cada. O que saiu da lista é apagado."""
        if not _veio(data, input_name):
            return []
        modelo = resolver_classe(model_files)
        id_mestre = object.get_primary_key_value()
        pasta = f"{target_path.rstrip('/')}/{_pasta_da_chave(object)}"
        atuais = {str(o.get_primary_key_value()): o for o in modelo.where(foreign_key, "=", id_mestre).load()}
        finais = []
        for valor in _lista(data, input_name):
            if valor.get("upload_id"):
                registro = modelo()
                setattr(registro, file_field, _mover(valor["upload_id"], input_name, pasta))
                setattr(registro, foreign_key, id_mestre)
                registro.store()
                finais.append(registro)
            elif str(valor.get("file_id")) in atuais:  # de outro registro: ignora
                finais.append(atuais.pop(str(valor["file_id"])))
        _conferir_se_sobrou(data, input_name, finais)
        for tirado in atuais.values():
            caminho = getattr(tirado, file_field)
            tirado.delete()
            if caminho:
                _apagar(caminho, pasta)
        campos = [_para_o_campo(getattr(o, file_field), str(o.get_primary_key_value())) for o in finais]
        setattr(data, input_name, campos)
        return finais

    def save_files_by_comma(self, object: Any, data: Any, input_name: str, target_path: str) -> None:
        """Vários arquivos, com os caminhos em uma coluna só, separados por vírgula."""
        if not _veio(data, input_name):
            return
        pasta = f"{target_path.rstrip('/')}/{_pasta_da_chave(object)}"
        texto = _colunas(object, input_name)[input_name] or ""
        atuais = {id_do_arquivo(caminho): caminho for caminho in texto.split(",") if caminho}
        finais = []
        for valor in _lista(data, input_name):
            if valor.get("upload_id"):
                finais.append(_mover(valor["upload_id"], input_name, pasta))
            elif valor.get("file_id") in atuais:
                finais.append(atuais.pop(valor["file_id"]))
        _conferir_se_sobrou(data, input_name, finais)
        novo = ",".join(finais) or None
        _gravar(object, {input_name: novo})
        for caminho in atuais.values():
            _apagar(caminho, pasta)
        setattr(object, input_name, novo)
        setattr(data, input_name, [_para_o_campo(caminho, id_do_arquivo(caminho)) for caminho in finais])

    # --- dentro do banco (texto em base64, como na origem) --------------------------------------------

    def save_binary_file(
        self, object: Any, data: Any, attr_file: str, attr_file_name: str
    ) -> StdClass | None:
        """Conteúdo em `attr_file` e nome em `attr_file_name`, no próprio registro."""
        if not _veio(data, attr_file):
            return None
        valor = _dados(data, attr_file)
        if valor and valor.get("upload_id"):
            conteudo, nome = _ler_envio(valor["upload_id"], attr_file)
            _gravar(object, {attr_file: conteudo, attr_file_name: nome})
        elif valor:
            nome = _colunas(object, attr_file_name)[attr_file_name]
            if not nome or valor.get("file_id") != str(object.get_primary_key_value()):
                raise NucleoError(_t("File not found"))
        else:
            nome = None
            _gravar(object, {attr_file: None, attr_file_name: None})
        setattr(object, attr_file_name, nome)
        id_ = object.get_primary_key_value()
        setattr(data, attr_file, _para_o_campo(nome, str(id_)) if nome else None)
        return StdClass({object.get_primary_key(): id_, attr_file_name: nome})

    def save_binary_files(
        self,
        object: Any,
        data: Any,
        attr_file_data: str,
        model_files: Any,
        attr_file_name: str,
        file_field: str,
        foreign_key: str,
    ) -> list[Any]:
        if not _veio(data, attr_file_data):
            return []
        modelo = resolver_classe(model_files)
        id_mestre = object.get_primary_key_value()
        atuais = {str(o.get_primary_key_value()): o for o in modelo.where(foreign_key, "=", id_mestre).load()}
        finais = []
        for valor in _lista(data, attr_file_data):
            if valor.get("upload_id"):
                registro = modelo()
                conteudo, nome = _ler_envio(valor["upload_id"], attr_file_data)
                registro.from_array({file_field: conteudo, attr_file_name: nome, foreign_key: id_mestre})
                registro.store()
                finais.append(registro)
            elif str(valor.get("file_id")) in atuais:
                finais.append(atuais.pop(str(valor["file_id"])))
        _conferir_se_sobrou(data, attr_file_data, finais)
        for tirado in atuais.values():
            tirado.delete()
        campos = [_para_o_campo(getattr(o, attr_file_name), str(o.get_primary_key_value())) for o in finais]
        setattr(data, attr_file_data, campos)
        return finais

    def load_binary_file(self, object: Any, attr_file: str, attr_file_name: str) -> str | None:
        """Põe o conteúdo em um arquivo temporário e devolve o caminho dele."""
        linha = _colunas(object, attr_file, attr_file_name)
        if not linha[attr_file]:
            return None
        caminho = _escrever(object, linha[attr_file_name], linha[attr_file])
        setattr(object, attr_file, caminho)
        return caminho

    def load_binary_files(
        self, object: Any, model_files: Any, attr_file_name: str, file_field: str, foreign_key: str
    ) -> dict[Any, str]:
        """O mesmo, para vários. Devolve `{id: caminho}`."""
        modelo = resolver_classe(model_files)
        caminhos = {}
        for registro in modelo.where(foreign_key, "=", object.get_primary_key_value()).load():
            conteudo = getattr(registro, file_field)
            if conteudo:
                caminho = _escrever(registro, getattr(registro, attr_file_name), conteudo)
                caminhos[registro.get_primary_key_value()] = caminho
        setattr(object, attr_file_name, caminhos)
        return caminhos


# --- valor do campo ----------------------------------------------------------------------------------


def _veio(data: Any, nome: str) -> bool:
    """O campo veio no pedido? Texto vazio é o que o TField devolve quando não veio: nada muda."""
    return nome in dict(iter(data)) and getattr(data, nome) != ""


def _conferir(valor: Any) -> dict[str, Any]:
    if not isinstance(valor, dict):
        raise NucleoError(_t("Invalid request"))
    return valor


def _dados(data: Any, nome: str) -> dict[str, Any] | None:
    valor = getattr(data, nome)
    return None if valor is None else _conferir(valor)


def _lista(data: Any, nome: str) -> list[dict[str, Any]]:
    valor = getattr(data, nome)
    if valor is not None and not isinstance(valor, list):
        raise NucleoError(_t("Invalid request"))
    return [_conferir(item) for item in valor or ()]


def _conferir_se_sobrou(data: Any, nome: str, finais: list[Any]) -> None:
    """Só com códigos inventados a lista passaria por preenchida e gravaria vazia."""
    if _lista(data, nome) and not finais:
        raise NucleoError(_t("File not found"))


def _para_o_campo(caminho: str, id_: str) -> dict[str, str]:
    return {"file_id": id_, "file_name": nome_do_anexo(caminho) or str(caminho).rsplit("/", 1)[-1]}


# --- banco -------------------------------------------------------------------------------------------


def _criterio(objeto: Any) -> TCriteria:
    criterio = TCriteria()
    criterio.add(TFilter(objeto.get_primary_key(), "=", objeto.get_primary_key_value(), literal=True))
    return criterio


def _colunas(objeto: Any, *nomes: str) -> dict[str, Any]:
    """Valor gravado agora no banco: o do objeto já pode ter sido trocado pelo formulário."""
    conn = TTransaction.get()
    if conn is None:
        raise NucleoError(_t("No active transactions"))
    linha = TDatabase.get_row_data(conn, objeto.get_entity(), _criterio(objeto)) or {}
    return {nome: linha.get(nome) for nome in nomes}


def _gravar(objeto: Any, valores: dict[str, Any]) -> None:
    conn = TTransaction.get()
    if conn is None:
        raise NucleoError(_t("No active transactions"))
    TDatabase.update_data(conn, objeto.get_entity(), valores, _criterio(objeto))


# --- disco -------------------------------------------------------------------------------------------


def _pasta_da_chave(objeto: Any) -> str:
    return nome_seguro(str(objeto.get_primary_key_value()))


def _mover(upload_id: Any, campo: str, pasta: str) -> str:
    """Tira o arquivo da área de envio e registra como anexo.

    O nome no disco leva um código sorteado: sem ele, quem grava a coluna como texto acertaria o caminho do
    anexo de outro registro.
    """
    conferir_pasta_de_anexos(pasta)
    origem, nome = consumir_envio(upload_id, campo)
    Path(pasta).mkdir(parents=True, exist_ok=True)
    destino = f"{pasta}/{secrets.token_hex(8)}_{nome}"
    shutil.move(origem, destino)
    registrar_anexo(destino, nome)
    return destino


def _apagar(caminho: str, pasta: str) -> None:
    """Só apaga dentro da pasta do registro, qualquer que seja o caminho gravado."""
    arquivo = Path(caminho).resolve()
    if arquivo.parent == Path(pasta).resolve():
        esquecer_anexo(caminho)
        arquivo.unlink(missing_ok=True)


def _ler_envio(upload_id: Any, campo: str) -> tuple[str, str]:
    origem, nome = consumir_envio(upload_id, campo)
    conteudo = base64.b64encode(origem.read_bytes()).decode()
    origem.unlink(missing_ok=True)
    return conteudo, nome


def _escrever(objeto: Any, nome: Any, conteudo: Any) -> str:
    """O mesmo registro vai sempre para o mesmo lugar, que só o servidor sabe calcular."""
    nome = nome_seguro(str(nome or "arquivo"))
    chave = f"{objeto.get_entity()}/{objeto.get_primary_key_value()}"
    pasta = pasta_dos_arquivos_do_banco() / nome_seguro(objeto.get_entity()) / codigo_do_servidor(chave)
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = (pasta / nome).as_posix()
    Path(caminho).write_bytes(base64.b64decode(conteudo))
    registrar_anexo(caminho, nome)
    return caminho
