# Contrato JSON entre o Núcleo (Python) e o React

- Status: v1 aprovada pelo backend (Bigorna) e pelo frontend (Mosaico) em 2026-12-22
- Quem produz: `nucleo.control` (engine) e os `to_json()` dos componentes. Quem consome: `frontend/src`.

O servidor monta a página e devolve uma árvore de componentes. O React desenha e devolve ações. **Nenhum HTML e nenhum JavaScript cru viajam no JSON.** Texto é sempre texto.

Convenções: chaves em snake_case, iguais aos setters do Python (`set_max_length` vira `max_length`). Propriedade ausente ou `null` significa "padrão". O cliente ignora propriedade que não conhece.

## 1. Pedido

`POST /engine?class=AssinanteList&method=on_reload` (mais `&static=1` quando a ação for estática)

```json
{
  "params": { "page": 2, "limit": 10, "offset": 10 },
  "form": { "name": "form_busca", "data": { "nome": "ana", "status": "" } }
}
```

- Cabeçalhos: `Content-Type: application/json` e `X-Requested-With: nucleo`. Sessão em cookie HttpOnly, mesma origem. O servidor recusa POST sem o cabeçalho (proteção contra CSRF).
- `method` ausente: só constrói e mostra a página (o `show()` da origem).
- `form` só vai quando a ação tem `post: true`. Caso contrário é `null`.
- O `param` do método Python é a união, com a direita vencendo: `params`, depois `form.data`. É a mesma ordem do `$_REQUEST` (POST vence GET). `class`, `method` e `static` só valem se vierem da query string.
- Valores de campo são texto, na máscara da tela (`"22/12/2026"`, `"1.234,56"`). Converter para o formato do banco é do servidor (`get_post_data`), como na origem. Campo de múltipla escolha manda lista de textos.
- Campo desabilitado **vai** no `data`, mas o servidor não deve confiar nele.
- `from_url: true` entra no corpo quando o pedido nasceu do endereço do navegador (link aberto, recarregar, voltar). Ver a regra na seção 8.

## 2. Resposta

O envelope é o mesmo em qualquer status HTTP:

```json
{
  "version": 1,
  "request_id": "9f2c1a7e",
  "page": {
    "class": "AssinanteList",
    "title": "Assinantes",
    "layout": "shell",
    "breadcrumb": [ { "label": "Cadastros" }, { "label": "Assinantes" } ],
    "tree": { "type": "TPage", "children": [] }
  },
  "commands": [],
  "errors": null
}
```

| Campo | Regra |
|---|---|
| `request_id` | Texto que identifica o pedido no log. O React mostra na mensagem quando o status é 500 |
| `page` | `null` = fica na tela atual, com o que o usuário digitou. Método estático sempre devolve `null` |
| `page.layout` | `shell` (padrão, com menu) ou `blank` (login, página pública) |
| `page.breadcrumb` | Lista de `{label, action?}`. Ausente: o cliente deduz pelo menu |
| `commands` | Executados em ordem, depois de a página ser desenhada |
| `errors` | `{ "form": "form_x", "fields": { "nome": ["O campo Nome é obrigatório"] } }`. Mostrado embaixo de cada campo, com foco no primeiro; se o campo estiver em outra aba, ela abre |

| HTTP | Quando |
|---|---|
| 200 | Pedido tratado, inclusive com `errors` de validação ou `TMessage` de erro |
| 401 | Sessão expirou. Envelope com `load_page` para o login |
| 403 | Sem permissão. Envelope com `message` |
| 404 | Classe ou método não existe, ou não é público. Envelope com `message` |
| 500 | Exceção não tratada. Envelope com `message` genérica, sem detalhe interno |

## 3. Ação (`TAction`)

```json
{ "class": "AssinanteForm", "method": "on_edit", "params": { "id": 603 }, "static": false, "post": false }
```

- `post: true` manda os dados do formulário em volta. Padrão por componente: `TButton` (`add_action`) `true`; `TActionLink`, `TDataGridAction`, colunas e paginação `false`; ações de campo (`change_action`, `exit_action`) `true`, e devem ser estáticas.
- `{campo}` em parâmetro já chega resolvido (o `prepare()` roda no servidor).
- `register_state: false` não grava no histórico do navegador.
- Ação sem permissão chega como `{ "disabled": true }`, e o botão aparece desabilitado.
- Endereço da tela: ação com `post: false` que devolve página vira `/?class=X&method=Y&id=603`. Com `post: true` vira `/?class=X`. Abrir ou recarregar esse endereço repete o pedido como POST com os mesmos `params`. Por isso, **método que grava deve ser chamado com `post: true` ou `static: true`**, nunca por ação comum.

### Tipos dos valores
Vale para `cells`, `value`, `send_data` e `params`:

| No Python | No JSON |
|---|---|
| `Decimal` | texto com ponto: `"599.00"` |
| data, data e hora | texto ISO: `"2026-12-22"`, `"2026-12-22T14:30:00"` |
| inteiro acima de 2^53 | texto |
| demais números, booleano, `None` | número, booleano, `null` |

O React não formata: quem deixa `"599.00"` como `"R$ 599,00"` é o `transformer`, no servidor. Única exceção: o `TDate` recebe ISO (ou já na máscara), mostra na máscara e **devolve na máscara**.

## 4. Nó

```json
{ "type": "TEntry", "id": "tentry_1", "props": {}, "children": [] }
```

`type` é o nome da classe. `id` é opcional e único na página. `children` só em recipientes. Tipo desconhecido vira um aviso visível no lugar do componente, sem derrubar a página.

### Ícone
Texto no formato da origem: `fa:search`, `far:edit blue`, `fas:plus #1d8a55`. Prefixos `fa`, `fas`, `far`, `fab`. Cor por nome (`blue`, `red`, `green`, `orange`, `gray`) ou `#hex`.

### Recipientes
| Tipo | `props` |
|---|---|
| `TPage`, `TVBox`, `THBox` | nenhuma; usa `children` |
| `TElement` | `tag`, `attributes` (`class`, `title`, `href`, `src`, `alt`, `role`, `colspan`, `rowspan`, `aria-*`, `data-*`), `action?`. `children` aceita texto e nós. Tags fora da lista permitida viram `span`; atributos `on*` e `style` são descartados; `href` só http, https, mailto, tel ou relativo |
| `TPanelGroup` | `title`, `header_actions: [nó]`, `footer: [nó]`, `collapsible`, `collapsed`; corpo em `children` |
| `TNotebook` | `pages: [{title, children}]`, `current_page` (0 é a primeira), `tabs_visible`, `tabs_sensitive`, `tab_action` (recebe `current_page` em `params`) |

Etiquetas de status usam `TElement` com classe `label label-success`, `label-danger`, `label-warning`, `label-info` ou `label-default`.

### Formulário
**`TForm`**: `name`; conteúdo em `children`.

**`BootstrapFormBuilder`**:
```json
{
  "type": "BootstrapFormBuilder",
  "props": {
    "name": "form_assinante",
    "title": "Editar assinante",
    "current_page": 0,
    "field_sizes": null,
    "tab_action": null,
    "header_actions": [],
    "pages": [
      { "title": "Dados", "rows": [
        { "kind": "fields", "layout": null, "slots": [
          [ { "type": "TLabel", "props": { "value": "Nome" } } ],
          [ { "type": "TEntry", "props": { "name": "nome", "value": "Marina", "required": true } } ]
        ] }
      ] }
    ],
    "actions": [
      { "type": "TButton", "props": { "name": "btn_salvar", "label": "Salvar", "icon": "fa:save", "class": "btn-primary",
        "action": { "class": "AssinanteForm", "method": "on_save", "params": {}, "post": true } } }
    ]
  }
}
```
- Sem abas: uma página com `title: null`.
- Cada linha tem `slots` (um por argumento de `add_fields`), e cada slot é uma lista de nós. `kind`: `fields` ou `content`. Opcionais: `id`, `class`, `hidden`.
- `layout` é a lista de classes do `row.layout` (`["col-sm-6", "col-sm-6"]`), em grade de 12. `null` usa o padrão por número de slots: 2 = rótulo e campo; 4 = dois pares.
- `BootstrapFormBuilder` dentro de outro formulário não abre outro `<form>`: os campos pertencem ao de fora.
- Rótulo sozinho no slot é ligado ao primeiro campo do slot seguinte.

**Comum a todo campo (`TField`)**: `name`, `value`, `label`, `editable` (padrão `true`), `required` (só visual, quem valida é o servidor), `size` (`"100%"`, `"200"` ou número em px), `tip`, `placeholder`.

| Tipo | `props` próprias |
|---|---|
| `TEntry` | `mask`, `numeric_mask: {decimals, decimal_separator, thousand_separator, allow_negative}`, `max_length`, `min_length`, `input_type`, `force_case` (`upper` ou `lower`), `completion: [texto]`, `autocomplete` (bool), `inner_icon: {icon, side}`, `exit_action` |
| `TPassword` | `max_length`, `toggle_visibility` (padrão `true`), `autocomplete`, `inner_icon`, `exit_action`. O servidor nunca devolve `value` |
| `TCombo` | `items: [[chave, rótulo]]` (lista, para manter a ordem), `default_option` (texto da opção vazia, `false` para não ter), `search`, `change_action` |
| `TDate` | `mask` (padrão `dd/mm/yyyy`), `change_action`, `exit_action`. `value` em ISO ou já na máscara |
| `THidden` | nenhuma |
| `TLabel` | `value`, `color`, `font_size`, `decoration` (`b`, `i`, `u` combinados), `for` |
| `TButton` | `label`, `icon`, `class`, `action`, `function` (nome registrado, ver `script`), `tip`, `form` (nome, se estiver fora do formulário) |

Máscara de `TEntry`: `9` dígito, `A` letra ou dígito, `S` letra, demais caracteres fixos; `9!`, `A!` e `S!` repetem sem limite.

### Datagrid
**`TDataGrid`** e **`BootstrapDatagridWrapper`** (mesmas `props`):
```json
{
  "id": "datagrid_assinantes",
  "columns": [
    { "name": "id", "label": "Id", "align": "center", "width": 50, "sorted": "desc", "auto_hide": 820,
      "action": { "class": "AssinanteList", "method": "on_reload", "params": { "order": "id", "direction": "asc" } } }
  ],
  "actions": [ { "label": "Editar", "icon": "far:edit blue" } ],
  "action_side": "left",
  "rows": [
    { "id": "603", "cells": { "id": 603, "nome": "Tatiana Esteves" },
      "actions": [ { "class": "AssinanteForm", "method": "on_edit", "params": { "id": 603 } } ] }
  ],
  "footer": { "valor": "R$ 599,00" },
  "empty_message": null
}
```
- `cells[nome]`: texto, número, `null` ou nó. O `transformer` roda no servidor; se devolver marcação, devolve `TElement`.
- `rows[].actions` tem a mesma ordem e tamanho de `actions`. `null` = condição de exibição falsa.
- `columns[].action.params` já traz a próxima direção da ordenação; `sorted` é a atual (`asc`, `desc`, `null`).
- `auto_hide`: some quando a janela tem essa largura ou menos. `visible: false` não desenha.
- Ação de linha: `label`, `icon`, `class`, `use_button` (mostra o texto).

**`TPageNavigation`**: `count`, `limit`, `page`, `order`, `direction`, `action`, `limits` (ex.: `[10, 20, 50]`; ausente esconde o seletor), `hidden`. O cliente chama `action` somando `offset`, `limit`, `page`, `first_page`, `order` e `direction` aos `params`.

## 5. Comandos

| `command` | Campos | Origem |
|---|---|---|
| `message` | `kind` (`info`, `warning`, `error`), `text`, `title?`, `action?` (ao fechar) | `TMessage` |
| `question` | `text`, `title?`, `action_yes?`, `action_no?`, `label_yes?`, `label_no?` | `TQuestion` |
| `toast` | `kind` (`show`, `info`, `success`, `warning`, `error`), `text`, `place?` (padrão `bottom center`), `icon?` | `TToast` |
| `load_page` | `action`, `form?` (com `action.post: true`, manda os dados desse formulário) | `loadPage`, `gotoPage`, `postData`, `postExec` e `loadPageSimple` (este com `register_state: false`) |
| `redirect` | `url` (http, https ou relativa) | endereço fora do Núcleo |
| `reload` | nenhum; repete o pedido que abriu a tela atual | |
| `send_data` | `form`, `data` | `TForm::sendData` |
| `reload_combo` | `form`, `field`, `items`, `default_option?` | `TCombo::reload` |
| `field_state` | `form`, `field`, `state` (`enable`, `disable`, `clear`) | `enableField`, `disableField`, `clearField` |
| `script` | `function`, `args: []` | `TScript` |
| `dump` | `title?`, `text`, `time`. Só em modo debug, texto puro | `a_dump` |

Exemplo: `{ "command": "toast", "kind": "success", "text": "Registro salvo" }`. No texto, `\n` quebra linha.

**`script` não recebe código.** `function` é um nome registrado no React com `registrarFuncao('nome', fn)`. Nome não registrado é ignorado com aviso no console. É a maior diferença para a origem, e é de propósito: o `TScript::create` da origem concatena texto e abre XSS.

`TMessage` e `TQuestion` se enfileiram: o segundo só abre quando o primeiro fecha, e um `load_page`, `redirect` ou `reload` depois deles espera a fila. Os demais comandos não esperam. Fechar uma pergunta com Esc não chama nenhuma ação.

## 6. Casca

`GET /engine/shell` devolve o que fica em volta das páginas. É pedido ao abrir o app e depois de um login (troca de `layout` de `blank` para `shell`).

```json
{
  "app": { "name": "Diacerto" },
  "company": { "name": "Estúdio Fôlego", "subtitle": "Pilates e ioga online" },
  "home": { "class": "AssinanteList" },
  "menu": [
    { "label": "Cadastros", "icon": "fas:folder-open", "items": [
      { "label": "Assinantes", "icon": "fas:users", "action": { "class": "AssinanteList" }, "related": ["AssinanteForm"] }
    ] }
  ],
  "menu_note": "Demonstração com dados fictícios.",
  "toolbar": [],
  "notifications": { "count": 20, "items": [ { "label": "Joana Prates", "text": "Suspensa", "action": {} } ] },
  "user": { "name": "Renata Sales", "email": "renata@exemplo.com.br", "role": "Administradora", "menu": [] },
  "footer": { "left": "Estúdio Fôlego", "right": "Diacerto, demonstração." }
}
```
A rota responde 200 também sem login: nesse caso `menu` vem vazio e `home` aponta para a tela de login. `menu` já vem filtrado por permissão. `related` são as classes que mantêm o item aceso. `toolbar` é uma lista de nós. `user.menu` é uma lista de `{label, icon, action}`.

## 7. Fora da v1
`TWindow`, edição na célula, busca na coluna, grupos e popover do datagrid, `TDataGridActionGroup`, `search` do `TCombo` (por enquanto aparece como combo comum), upload de arquivo e os demais campos. Entram como novos tipos ou novas props, sem mudar `version`. Mudança que quebra o cliente sobe `version`.

## 8. Segurança no servidor
Todo `params` e todo `form.data` vêm do cliente e **não são confiáveis**, mesmo os que o próprio servidor escreveu na ação.

- A permissão de classe e método é conferida em cada chamada. Esconder ou desabilitar o botão é só visual.
- `order` só aceita nome de coluna, com `asc` ou `desc` opcional. `direction` só aceita `asc` ou `desc`.
- Texto que começa com `(SELECT` ou `NOESC:` chega vazio ao método, como na origem.
- Com `from_url: true`, o servidor só roda métodos de leitura: nenhum método, `on_reload`, `on_edit`, `on_view`, `on_show`, `on_clear`, ou os marcados na classe como abertos por link. Os demais respondem 403. Sem isso, um link `/?class=X&method=on_delete&id=5` enviado a alguém logado apagaria o registro.
