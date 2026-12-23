"""Detalhe de uma requisição. Os segredos já chegam ocultos ao log.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import json
from textwrap import wrap
from typing import Any

from app.lib.control.log.lista_de_log import momento, quem_fez
from app.lib.util.ApplicationTranslator import _t
from app.model.log.SystemRequestLog import SystemRequestLog
from nucleo.control import TPage
from nucleo.core.excecoes import NucleoError
from nucleo.core.permissao import abre_por_link
from nucleo.database import TTransaction
from nucleo.widget.form import TLabel
from nucleo.widget.util import TSourceCode
from nucleo.wrapper import BootstrapFormBuilder


class SystemRequestLogView(TPage):
    @abre_por_link
    def on_load(self, param: Any = None) -> None:
        self.set_page_title(_t("Request Log"))
        self.set_target_container("adianti_right_panel")
        with TTransaction.open("log"):
            registro = SystemRequestLog.find((param or {}).get("id"))
        if registro is None:
            raise NucleoError(_t("Record not found"))
        ficha = BootstrapFormBuilder("form_request_log")
        for rotulo, valor in (
            ("Endpoint", str(registro.endpoint or "").upper()),
            (_t("Time"), momento(registro.logdate)),
            (_t("Session"), " ".join(wrap(registro.session_id or "", 32))),
            (_t("Login name"), quem_fez(registro.login, registro)),
            ("IP", registro.access_ip),
            (_t("Program"), f"{registro.class_name}{registro.get_class_method_formatted()}"),
            (_t("Host"), registro.http_host),
            (_t("Port"), registro.server_port),
            (_t("Address"), registro.request_uri),
            (_t("Method"), registro.request_method),
            (_t("Status"), registro.response_status),
            (f"{_t('Duration')} (ms)", registro.request_duration),
        ):
            ficha.add_fields([TLabel(rotulo)], [TLabel(str(valor if valor not in (None, "") else "-"))])
        for rotulo, texto in (
            (_t("Request headers"), registro.request_headers),
            (_t("Request body"), registro.request_body),
        ):
            codigo = TSourceCode()
            codigo.load_string(_arrumar(texto))
            ficha.add_content([TLabel(rotulo)])
            ficha.add_content([codigo])
        self.add(ficha)


def _arrumar(texto: Any) -> str:
    """O corpo grande é cortado na gravação e deixa de ser JSON: aí mostra como está."""
    try:
        return json.dumps(json.loads(texto or "{}"), indent=2, ensure_ascii=False)
    except ValueError:
        return str(texto)
