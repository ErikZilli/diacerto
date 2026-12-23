from typing import Any

from nucleo.control import TAction, TPage
from nucleo.validator import TRequiredValidator
from nucleo.widget.container import TAccordion, TExpander, TFrame, THBox, TNotebook, TPanelGroup, TVBox
from nucleo.widget.dialog import TAlert, TInputDialog, TMessage, TQuestion, TToast
from nucleo.widget.form import TEntry, TLabel
from nucleo.widget.util import TActionLink
from nucleo.wrapper import BootstrapFormBuilder, BootstrapNotebookWrapper


class VitrineDialogos(TPage):
    """Mensagens, perguntas, janelas e recipientes."""

    def __init__(self, param: Any = None) -> None:
        super().__init__()
        self.set_page_title("Diálogos e recipientes")
        botoes: tuple[tuple[str, str, dict[str, Any], str], ...] = (
            ("Informação", "on_mensagem", {"tipo": "info"}, "fas:circle-info blue"),
            ("Aviso", "on_mensagem", {"tipo": "warning"}, "fas:triangle-exclamation orange"),
            ("Erro", "on_mensagem", {"tipo": "error"}, "fas:circle-xmark red"),
            ("Pergunta", "on_pergunta", {}, "far:circle-question"),
            ("Toast", "on_toast", {}, "far:bell"),
            ("Pedir um dado", "on_entrada", {}, "fas:keyboard"),
        )
        links = [self._botao(rotulo, [self, metodo], dados, icone) for rotulo, metodo, dados, icone in botoes]
        links.append(self._botao("Janela", ["VitrineJanela", "on_ver"], {"key": 1}, "far:window-restore"))
        links.append(
            self._botao("Painel ao lado", ["VitrineCortina", "on_ver"], {"key": 1}, "fas:table-columns")
        )
        abas = BootstrapNotebookWrapper(TNotebook())
        abas.append_page("Primeira", TLabel("Conteúdo da primeira aba"))
        abas.append_page("Segunda", TLabel("Conteúdo da segunda aba"))
        moldura = TFrame()
        moldura.set_legend("Moldura com título")
        moldura.add(TLabel("Conteúdo da moldura"))
        expansor = TExpander("Mais opções")
        expansor.add(TLabel("Só aparece quando a pessoa abre"))
        sanfona = TAccordion()
        sanfona.append_page("Quando a cobrança sai?", TLabel("No dia do vencimento, às 8 horas."))
        sanfona.append_page("Posso trocar de pacote?", TLabel("Pode, a qualquer momento."))
        self.add(
            TPanelGroup.pack("Diálogos", THBox.pack(*links)),
            TPanelGroup.pack(
                "Recipientes",
                TVBox.pack(
                    TAlert("success", "Pagamento confirmado."),
                    TAlert("warning", "A fatura vence amanhã."),
                    abas,
                    moldura,
                    sanfona,
                    expansor,
                ),
            ),
        )

    @staticmethod
    def _botao(rotulo: str, alvo: list[Any], dados: dict[str, Any], icone: str) -> TActionLink:
        parametros = dados if isinstance(alvo[0], str) else {**dados, "static": "1"}
        link = TActionLink(rotulo, TAction(alvo, parametros), icon=icone)
        link.add_style_class("btn btn-default")
        return link

    @staticmethod
    def on_mensagem(param: Any) -> None:
        tipo = param.get("tipo") if param.get("tipo") in ("info", "warning", "error") else "info"
        TMessage(tipo, "Mensagem criada no Python com TMessage.")

    @staticmethod
    def on_pergunta(param: Any) -> None:
        sim = TAction([VitrineDialogos, "on_resposta"], {"resposta": "sim", "static": "1"})
        nao = TAction([VitrineDialogos, "on_resposta"], {"resposta": "nao", "static": "1"})
        TQuestion("Quer continuar?", sim, nao)

    @staticmethod
    def on_resposta(param: Any) -> None:
        TToast.show("info", "Resposta: sim" if param.get("resposta") == "sim" else "Resposta: não")

    @staticmethod
    def on_toast(param: Any) -> None:
        TToast.show("success", "Tudo certo", "top right", "far:circle-check")

    @staticmethod
    def on_entrada(param: Any) -> None:
        nome = TEntry("apelido")
        nome.add_validation("Apelido", TRequiredValidator())
        form = BootstrapFormBuilder("form_apelido")
        form.add_fields([TLabel("Apelido")], [nome])
        form.add_action(
            "Confirmar", TAction([VitrineDialogos, "on_apelido"], {"static": "1"}), "fas:check green"
        )
        TInputDialog("Como quer ser chamado?", form)

    @staticmethod
    def on_apelido(param: Any) -> None:
        TMessage("info", f"Olá, {param.get('apelido') or 'visitante'}!")
