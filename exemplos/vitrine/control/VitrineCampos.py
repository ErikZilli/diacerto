import json
from typing import Any

from nucleo.control import TAction, TPage
from nucleo.core import AdiantiCoreApplication
from nucleo.core.excecoes import ValidacaoError
from nucleo.util.std_class import StdClass
from nucleo.validator import (
    TCNPJValidator,
    TCPFValidator,
    TEmailValidator,
    TMaxValueValidator,
    TMinLengthValidator,
    TRequiredValidator,
)
from nucleo.widget.dialog import TMessage, TToast
from nucleo.widget.form import (
    TArrowStep,
    TCheckButton,
    TCheckGroup,
    TCheckList,
    TColor,
    TCombo,
    TDate,
    TDateTime,
    TEntry,
    TFieldList,
    TFile,
    TFormSeparator,
    THidden,
    THtmlEditor,
    TIcon,
    TLabel,
    TLikertScale,
    TMultiCombo,
    TMultiEntry,
    TMultiFile,
    TMultiSearch,
    TNumeric,
    TPassword,
    TRadioGroup,
    TSelect,
    TSlider,
    TSortList,
    TSpinner,
    TText,
    TTime,
    TUniqueSearch,
)
from nucleo.wrapper import BootstrapFormBuilder

DIAS = {"seg": "Segunda", "ter": "Terça", "qua": "Quarta", "qui": "Quinta", "sex": "Sexta"}
CIDADES = {"sc": {"1": "Criciúma", "2": "Içara"}, "pr": {"3": "Curitiba", "4": "Londrina"}}


class VitrineCampos(TPage):
    """Todos os campos em um formulário só, com abas e validação no servidor."""

    def __init__(self, param: Any = None) -> None:
        super().__init__()
        self.set_page_title("Campos do formulário")
        self.form = BootstrapFormBuilder("form_vitrine_campos")
        self.form.set_form_title("Campos do formulário")
        self._texto()
        self._numeros_e_datas()
        self._escolha()
        self._listas()
        self._arquivos()
        self._itens()
        salvar = self.form.add_action("Salvar", TAction([self, "on_save"]), "fas:floppy-disk")
        salvar.add_style_class("btn-primary")
        self.form.add_action("Preencher", TAction([self, "on_preencher"]), "fas:wand-magic-sparkles blue")
        self.form.add_action_link("Limpar", TAction([self, "on_clear"]), "fas:eraser red")
        self.add(self.form)

    def _linha(self, *pares: tuple[str, Any]) -> None:
        self.form.add_fields(*[parte for rotulo, campo in pares for parte in ([TLabel(rotulo)], [campo])])

    def _texto(self) -> None:
        self.form.append_page("Texto")
        nome, email, cpf, cnpj = (TEntry(n) for n in ("nome", "email", "cpf", "cnpj"))
        fone, codigo, busca = (TEntry(n) for n in ("fone", "codigo", "bairro"))
        senha, chave = TPassword("senha"), TEntry("chave")
        nome.add_validation("Nome", TRequiredValidator())
        nome.add_validation("Nome", TMinLengthValidator(), [3])
        nome.set_inner_icon("fas:user gray", "left")
        nome.set_tip("Obrigatório, com 3 letras ou mais")
        email.add_validation("E-mail", TEmailValidator())
        cpf.set_mask("999.999.999-99")
        cpf.add_validation("CPF", TCPFValidator())
        for campo in (cpf, cnpj):  # os validadores recusam o campo vazio, como na origem
            campo.set_tip("Obrigatório")
        cnpj.set_mask("99.999.999/9999-99")
        cnpj.add_validation("CNPJ", TCNPJValidator())
        fone.set_mask("(99) 99999-9999")
        codigo.force_upper_case()
        busca.set_completion(["Centro", "Jaqueline", "Presidente Vargas", "Primeiro de Maio"])
        chave.enable_toggle_visibility()
        recado = TText("recado")
        recado.set_size("100%", 90)
        self._linha(("Nome", nome), ("E-mail", email))
        self._linha(("CPF *", cpf), ("CNPJ *", cnpj))
        self._linha(("Telefone", fone), ("Código (maiúsculas)", codigo))
        self._linha(("Bairro (com sugestões)", busca), ("Senha", senha))
        self._linha(("Chave escondida", chave), ("Recado", recado))

    def _numeros_e_datas(self) -> None:
        self.form.append_page("Números e datas")
        valor = TNumeric("valor", 2, ",", ".", True)
        valor.add_validation("Valor", TMaxValueValidator(), [5000])
        valor.set_tip("Até 5.000,00")
        clientes, desconto = TSpinner("clientes"), TSlider("desconto")
        clientes.set_range(1, 20, 1)
        desconto.set_range(0, 100, 5)
        nascimento, visita = TDate("nascimento"), TDateTime("visita")
        nascimento.set_mask("dd/mm/yyyy")
        nascimento.set_database_mask("yyyy-mm-dd")
        visita.set_mask("dd/mm/yyyy hh:ii")
        visita.set_database_mask("yyyy-mm-dd hh:ii")
        self._linha(("Valor", valor), ("Clientes", clientes))
        self._linha(("Desconto", desconto), ("Nascimento", nascimento))
        self._linha(("Compromisso", visita), ("Horário", TTime("horario")))

    def _escolha(self) -> None:
        self.form.append_page("Escolha")
        estado, cidade = TCombo("estado"), TCombo("cidade")
        estado.add_items({"sc": "Santa Catarina", "pr": "Paraná"})
        estado.set_change_action(TAction([VitrineCampos, "on_estado"]))
        pacote, dias = TRadioGroup("pacote"), TCheckGroup("dias")
        pacote.add_items({"e": "Essencial", "c": "Completo", "s": "Exclusivo"})
        pacote.set_layout("horizontal")
        dias.add_items(DIAS)
        dias.set_layout("horizontal")
        aceito, avisos = TCheckButton("aceito"), TCheckButton("avisos")
        aceito.set_index_value("S")
        avisos.set_index_value("S")
        avisos.set_use_switch(True)
        nota, etapa = TLikertScale("nota"), TArrowStep("etapa")
        nota.add_items({str(n): str(n) for n in range(1, 6)})
        etapa.add_items({"1": "Contato", "2": "Proposta", "3": "Fechado"})
        self._linha(("Estado", estado), ("Cidade (muda com o estado)", cidade))
        self._linha(("Pacote", pacote))
        self._linha(("Dias", dias))
        self._linha(("Aceito os termos", aceito), ("Receber avisos", avisos))
        self._linha(("Nota", nota))
        self._linha(("Etapa", etapa))

    def _listas(self) -> None:
        self.form.append_page("Listas")
        varios, fechado = TSelect("varios"), TMultiCombo("fechado")
        um, muitos, ordem = TUniqueSearch("um"), TMultiSearch("muitos"), TSortList("ordem")
        for campo in (varios, fechado, um, muitos, ordem):
            campo.add_items(DIAS)
        for busca in (um, muitos):
            busca.set_min_length(0)
        varios.set_size("100%", 130)
        ordem.set_value(list(DIAS))
        self._linha(("Vários", varios), ("Vários, fechado", fechado))
        self._linha(("Busca de um", um), ("Busca de vários", muitos))
        self._linha(("Etiquetas livres", TMultiEntry("etiquetas")), ("Ordem (arraste)", ordem))

    def _arquivos(self) -> None:
        self.form.append_page("Arquivos e aparência")
        foto, documentos = TFile("foto"), TMultiFile("documentos")
        foto.set_allowed_extensions(["png", "jpg", "jpeg"])
        foto.enable_image_gallery()
        documentos.set_limit_upload_size(5)
        texto = THtmlEditor("texto")
        texto.set_size("100%", 160)
        self._linha(("Foto", foto), ("Documentos", documentos))
        self._linha(("Cor", TColor("cor")), ("Ícone", TIcon("icone")))
        self._linha(("Texto com formato", texto))

    def _itens(self) -> None:
        self.form.append_page("Itens")
        self.itens = TFieldList("itens")
        produto, valor = TEntry("produto"), TNumeric("preco", 2, ",", ".", True)
        produto.add_validation("Produto", TRequiredValidator())
        produto.set_size("100%")
        valor.set_size("100%")
        self.itens.add_field("Código", THidden("codigo"), {"uniqid": True})
        self.itens.add_field("Produto", produto, {"width": "60%"})
        self.itens.add_field("Preço", valor, {"width": "40%", "sum": True})
        self.itens.add_header()
        self.itens.enable_sorting()
        self.itens.add_clone_action()
        self.itens.set_value(
            [StdClass(produto="Produto A", preco=120.5), StdClass(produto="Produto B", preco=35)]
        )
        self.form.add_content([TFormSeparator("Produtos, com soma e ordem")])
        self.form.add_fields([self.itens])
        clientes = TCheckList("lista_clientes")
        clientes.add_column("id", "Código", "center", "20%")
        clientes.add_column("nome", "Cliente", "left", "80%")
        nomes = ("Ana Prado", "Bruno Reis", "Carla Dias")
        clientes.add_items([StdClass(id=i, nome=nome) for i, nome in enumerate(nomes, 1)])
        self.form.add_content([TFormSeparator("Clientes")])
        self.form.add_fields([clientes])

    @staticmethod
    def on_estado(param: Any) -> None:
        """Troca as cidades sem recarregar a página."""
        TCombo.reload("form_vitrine_campos", "cidade", CIDADES.get(param.get("estado") or "", {}), True)

    def on_save(self, param: Any = None) -> None:
        """Valida tudo no servidor e mostra o que o Python recebeu."""
        dados = self.form.get_data()
        self.form.set_data(dados)
        try:
            self.form.validate()
        except ValidacaoError as erro:
            AdiantiCoreApplication.mostrar_erro(erro)
            return
        recebidos = {nome: valor for nome, valor in dados if valor not in (None, "", []) and nome != "senha"}
        TMessage("info", _resumo(recebidos), None, "O Python recebeu")

    def on_preencher(self, param: Any = None) -> None:
        self.form.set_data(
            StdClass(
                nome="Marina Couto",
                email="marina@exemplo.com.br",
                cpf="529.982.247-25",
                cnpj="11.222.333/0001-81",
                fone="(48) 90000-0327",
                valor=1234.5,
                clientes=4,
                desconto=15,
                nascimento="1994-03-08",
                visita="2027-01-11 18:30",
                pacote="c",
                dias=["seg", "qua"],
                nota="4",
                etapa="2",
                cor="#2b6cb0",
                texto="<p>Cliente <b>desde 2024</b>.</p>",
            )
        )
        TToast.show("success", "Formulário preenchido")

    def on_clear(self, param: Any = None) -> None:
        self.form.clear()


def _resumo(dados: dict[str, Any]) -> str:
    """Mensagem é sempre texto: nada aqui vira HTML."""
    return "\n".join(f"{n}: {json.dumps(v, ensure_ascii=False, default=_simples)}" for n, v in dados.items())


def _simples(valor: Any) -> Any:
    return vars(valor) if isinstance(valor, StdClass) else str(valor)
