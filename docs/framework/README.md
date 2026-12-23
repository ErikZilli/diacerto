# Núcleo: o framework em Python + React

O Núcleo é a camada base do Diacerto. Ele traz para Python + React as classes, os métodos e o jeito de programar do Adianti Framework 8.7 (PHP). Depois, o template padrão (administração, logs, comunicação) é refeito em cima dele. O Diacerto vem por último, como módulo de negócio.

> Derivado do Adianti Framework (Adianti Solutions Ltd.), conforme a licença dele: crédito mantido, nome próprio (não usa "Adianti"), e o Núcleo vive dentro deste projeto, não é distribuído como ferramenta separada.

## Como funciona (UI dirigida pelo servidor)
No PHP, a página é uma classe que monta componentes e o servidor devolve HTML. No Núcleo, a página continua sendo uma classe Python, com os mesmos nomes, e o servidor devolve a árvore de componentes em JSON. O React só desenha.

```python
class SystemUserList(TPage):
    def __init__(self, param=None):
        super().__init__()
        self.form = BootstrapFormBuilder("form_search_SystemUser")
        self.form.set_form_title("Usuários")
        name = TEntry("name")
        self.form.add_fields([TLabel("Nome")], [name])
        self.form.add_action("Buscar", TAction([self, "on_search"]), "fa:search")

        self.datagrid = BootstrapDatagridWrapper(TDataGrid())
        self.datagrid.add_column(TDataGridColumn("id", "Id", "center", 50))
        self.datagrid.add_column(TDataGridColumn("name", "Nome", "left"))
        self.datagrid.add_action(
            TDataGridAction(["SystemUserForm", "on_edit"], {"id": "{id}"}), "Editar", "far:edit blue"
        )
        self.datagrid.create_model()

        self.page_navigation = TPageNavigation()
        self.page_navigation.set_action(TAction([self, "on_reload"]))
        self.add(self.form, self.datagrid, self.page_navigation)

    def on_reload(self, param=None):
        with TTransaction.open("permission"):
            repo = TRepository(SystemUser)
            criteria = TCriteria()
            criteria.set_properties(param)
            criteria.set_property("limit", 10)
            for user in repo.load(criteria):
                self.datagrid.add_item(user)
```

- **Rota única** `/engine?class=SystemUserList&method=on_reload`, como o `engine.php`.
- **`TAction`** vira uma chamada ao engine com os dados do formulário.
- **`TMessage`, `TQuestion`, `TToast`, `TScript`** viram comandos que o React executa.
- **Nomes:** classes iguais (`TRecord`, `TDataGrid`); métodos em snake_case do Python (`add_column`, `on_reload`), com a tabela de equivalência no mapa.

## Pacotes
| Pacote | Origem | O que é |
|---|---|---|
| `nucleo.core` | core | Carregador, configuração, tradutor (pt, en, es), helpers |
| `nucleo.database` | database | `TTransaction`, `TConnection`, `TRecord`, `TRepository`, `TCriteria`, `TFilter`, `TExpression`, `TSql*` (PostgreSQL e SQLite) |
| `nucleo.registry` | registry | `TSession` (sessão no servidor), cache |
| `nucleo.log` | log | `TLogger` e saídas (TXT, HTML, STD) |
| `nucleo.validator` | validator | `TRequiredValidator`, `TEmailValidator`, `TCPFValidator`, `TCNPJValidator` e os demais |
| `nucleo.control` | control | `TPage`, `TWindow`, `TAction`, engine |
| `nucleo.base` | base | `TStandardList`, `TStandardForm`, `TStandardFormList`, `TStandardSeek` e os traits como mixins |
| `nucleo.widget.*` + `ui/` (React) | widget | 120 componentes: form, datagrid, container, dialog, menu, util, chart |
| `nucleo.wrapper` + `ui/wrapper` | wrapper | `BootstrapFormBuilder`, `BootstrapDatagridWrapper`, `BootstrapNotebookWrapper` |
| `nucleo.service` | service | REST, autocomplete, upload, jobs |

## Fases
1. **F1 · base (48 classes):** core, database, registry, log, validator, util, http. Testes contra PostgreSQL e SQLite.
2. **F2 · controle (17):** `TPage`, `TAction`, engine, `TStandard*` e traits.
3. **F3 · componentes (95):** form, datagrid, container, dialog, menu, wrapper. Python + React, com o visual do template adminbs5 refeito em CSS próprio.
4. **F4 · utilitários (35):** calendário, kanban, timeline, gráficos, árvore, serviços.
5. **Template:** Administração, Logs, Comunicação, conta do usuário e ferramentas de admin (~80 telas).
6. **Diacerto:** planos, assinantes, faturas, Pix Automático, régua, painel e simulador.

Status classe por classe em [`mapa-de-classes.md`](mapa-de-classes.md). Regra de pronto: a classe tem os métodos públicos da origem e um teste para cada comportamento.
