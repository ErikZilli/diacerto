"""Outra página do sistema dentro desta.

A origem carrega o conteúdo na mesma página do navegador, o que mistura os formulários das duas. Aqui sai
como TPageFrame, em um quadro separado.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from nucleo.widget.container.tpage_frame import TPageFrame


class TPageWrapper(TPageFrame):
    pass
