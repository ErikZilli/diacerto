# Pylar

Molde (framework + template administrativo) em **Python + React**, derivado do Adianti Framework 8.7 (PHP): as mesmas classes e o mesmo jeito de programar, com login, 2FA, administração, logs e comunicação prontos. Sistemas novos nascem a partir dele; o primeiro é o **Diacerto**, plataforma de assinaturas recorrentes, que vai morar em repositório próprio.

> Este README ainda está sendo reescrito para o Pylar.

> **Em construção.** O Núcleo e o template administrativo estão prontos; o Diacerto é a próxima etapa. Projeto de portfólio: dados fictícios, nenhum dinheiro real, sem vínculo com o Banco Central.

## Andamento
| Etapa | Situação |
|---|---|
| Núcleo: banco, sessão, log, validadores, páginas, permissão, engine | pronto |
| Núcleo: componentes de tela, calendário, kanban, gráficos, árvore | pronto |
| Template: entrada, administração, logs e comunicação | **completo**: das 78 telas de origem, 73 portadas |
| Diacerto (planos, assinantes, faturas, Pix, régua, simulador) | documentado, a fazer |

Tudo é testado em SQLite e em PostgreSQL 16, e as telas também no navegador.

Classe por classe: [`docs/framework/mapa-de-classes.md`](docs/framework/mapa-de-classes.md).

## As 78 telas do template
| Parte | Origem | Portadas | Telas |
|---|---|---|---|
| Raiz | 3 | 3 | `CommonPage`, `SearchBox`, `WelcomeView` |
| Públicas | 3 | 3 | `PublicView`, `SystemConcurrentAccessView`, `SystemInvalidAccessView` |
| Administração | 35 | 30 | `EmptyPage`, `LoginForm`, `SystemAdministrationDashboard`, `SystemContactsList`, `SystemDataBrowser`, `SystemFilesDiff`, `SystemGroupForm`, `SystemGroupList`, `SystemInformationView`, `SystemPasswordRenewalForm`, `SystemPasswordResetForm`, `SystemPermissionController`, `SystemPHPErrorLogView`, `SystemPreferenceForm`, `SystemProfile2FAForm`, `SystemProfileForm`, `SystemProfileView`, `SystemProgramForm`, `SystemProgramList`, `SystemRegistrationForm`, `SystemRequestPasswordResetForm`, `SystemRoleForm`, `SystemRoleList`, `SystemSupportForm`, `SystemUnitForm`, `SystemUnitList`, `SystemUnitUserForm`, `SystemUnitUsersList`, `SystemUserForm`, `SystemUserList` |
| Logs | 8 | 8 | `SystemAccessLogList`, `SystemChangeLogView`, `SystemLogDashboard`, `SystemRequestLogList`, `SystemRequestLogView`, `SystemScheduleLogList`, `SystemSessionVarsView`, `SystemSqlLogList` |
| Notificações | 3 | 3 | `SystemNotificationDropdown`, `SystemNotificationFormView`, `SystemNotificationList` |
| Mensagens | 5 | 5 | `SystemMessageDropdown`, `SystemMessageForm`, `SystemMessageFormView`, `SystemMessageList`, `SystemMessageTagForm` |
| Documentos | 9 | 9 | `SystemDocumentFormWindow`, `SystemDocumentShareForm`, `SystemDriveDocumentCreateForm`, `SystemDriveDocumentUploadForm`, `SystemDriveList`, `SystemFolderForm`, `SystemFolderFormView`, `SystemFolderShareForm`, `SystemTextDocumentEditor` |
| Wiki | 5 | 5 | `SystemWikiForm`, `SystemWikiList`, `SystemWikiPagePicker`, `SystemWikiSearchList`, `SystemWikiView` |
| Notícias | 5 | 5 | `SystemPostCommentForm`, `SystemPostCommentList`, `SystemPostFeedView`, `SystemPostForm`, `SystemPostList` |
| Agenda | 2 | 2 | `SystemScheduleForm`, `SystemScheduleList` |
| **Total** | **78** | **73** | |

As cinco que ficaram fora são da Administração:

| Tela | Por quê |
|---|---|
| `SystemSQLPanel` | Segurança: roda qualquer SQL pelo navegador. |
| `SystemDatabaseExplorer`, `SystemTableList` | Segurança: abrem qualquer tabela, também as de senhas. Para consultar dados há o `SystemDataBrowser`. |
| `SystemPHPInfoView` | Não se aplica: mostra a configuração do PHP. O equivalente é o `SystemInformationView`. |
| `SystemModulesCheckView` | Não se aplica: confere as extensões do PHP. |

Nova, sem par na origem: `SystemAuthLogList` (entradas e tentativas de entrar).

## Como o Núcleo funciona
A página é uma classe Python, como no framework de origem. O servidor monta a árvore de componentes e devolve JSON; o React desenha.

```python
class ClienteList(TPage):
    def on_reload(self, param=None):
        with TTransaction.open("demo"):
            criteria = TCriteria()
            criteria.add(TFilter("saldo", ">", 100))
            for cliente in TRepository(Cliente).load(criteria):
                self.datagrid.add_item(cliente)
```

### Imports de uma tela: duas linhas
No Adianti as telas não têm `use`, porque o `AdiantiCoreLoader` dá um apelido global a cada classe. Aqui o padrão das telas é:

```python
from app.todos import *  # modelos, serviços, _t e a lista base do template
from nucleo.todos import *  # TPage, TAction, TEntry, TTransaction... e Any


class SystemUserList(SystemStandardList): ...
```

- São imports de verdade: o editor completa os nomes e o `mypy` acusa o que não existe. Nada vai para `builtins`.
- **Só em telas** (`app/control`). Modelo, serviço e o próprio Núcleo usam o import de cada classe: o `import *` de `app.todos` carrega todos os modelos e serviços, então um deles dependeria de si mesmo. A mensagem do erro explica isso.
- O import de cada classe continua valendo em qualquer lugar, e é como estão as outras telas. Exemplo convertido: [`SystemUserList`](app/control/admin/SystemUserList.py).
- Modelo ou serviço novo: `python -m app.todos` refaz o `app/todos.pyi`, que o editor lê. Um teste avisa se faltar.

Detalhes em [`docs/framework/README.md`](docs/framework/README.md) e no contrato entre Python e React em [`docs/framework/contrato-json.md`](docs/framework/contrato-json.md).

## Onde fica cada coisa
As pastas são as do Adianti:

| Pasta ou arquivo | O que tem | Na origem |
|---|---|---|
| `app/control`, `app/model`, `app/service` | telas, tabelas e serviços | iguais |
| `app/todos.py`, `lib/nucleo/todos.py` | os imports das telas em duas linhas | `AdiantiCoreLoader` |
| `app/config`, `app/database`, `app/resources` | configuração, bancos com as migrações, modelos de HTML | iguais |
| `app/lib` | menu, tradutor, validadores e o apoio das telas (`app/lib/control`) | `app/lib` |
| `lib/nucleo` | o Núcleo, em Python | `lib/adianti` |
| `lib/nucleo-react` | o Núcleo, em React | `lib/adianti` e `app/templates` |
| `menu*.xml` | menus da lateral, do topo e da parte pública | iguais |
| `servidor.py`, `partida.py`, `comando.py` | servidor, preparação e linha de comando | `index.php`, `init.php`, `cmd.php` |
| `arquivos.py` | registro usado pela tela Arquivos alterados | |
| `exemplos/` | vitrine, demonstração do template, roteiro da base e servidor falso | |
| `tests/` | testes do Python, do React (`nucleo-react`) e no navegador (`navegador`) | |
| `public/` | ícones, manifesto e o CSS próprio (`temas/`) | raiz e `app/images` |

As revisões de `docs/revisao/` são de antes desta arrumação e citam `backend/` e `frontend/`: o de-para está em [`docs/framework/plano-reorganizacao.md`](docs/framework/plano-reorganizacao.md).

## Documentação do produto
- [Visão](docs/01-visao.md) · [Requisitos e regras](docs/02-requisitos.md) · [Modelo de dados](docs/03-modelo-de-dados.md) · [Fluxos](docs/04-fluxos.md) · [Arquitetura](docs/05-arquitetura.md)
- Decisões técnicas em [`docs/adr/`](docs/adr/) · Pesquisa de originalidade e regras do Pix Automático em [`docs/pesquisa.md`](docs/pesquisa.md)
- Desenho das telas em [`design/`](design/)

## Rodar
```sh
# Python 3.12, na raiz do projeto
py -3.12 -m venv .venv && .venv/Scripts/python -m pip install -e ".[dev]"
sh testar.sh                         # testes em SQLite e PostgreSQL embutido
.venv/Scripts/python exemplos/base/demo_f1.py # gera exemplos/base/demo_f1.html
.venv/Scripts/python -m app.database # cria os bancos do template e mostra a senha do admin, uma vez

# React
npm install && npm run dev   # http://127.0.0.1:5180, com o servidor falso
```

### Vitrine: o Núcleo inteiro no navegador
Páginas Python de verdade, com SQLite e dados fictícios, no menu **Vitrine**. Dois terminais do PowerShell:
```powershell
# 1. servidor Python
cd C:\Users\KAUA\Documents\Projetos\assinaturas-br
.venv\Scripts\python -m uvicorn exemplos.vitrine.servidor:app --port 8017 --no-proxy-headers

# 2. tela
cd C:\Users\KAUA\Documents\Projetos\assinaturas-br
$env:NUCLEO_BACKEND = "http://127.0.0.1:8017"
npm run dev        # abra http://127.0.0.1:5180
```
Para voltar os dados ao começo, pare o servidor e apague `exemplos/vitrine/exemplo.db` e, se existirem, os `exemplo.db-wal` e `exemplo.db-shm` ao lado. `npm run vitrine` testa tudo no navegador e refaz os prints de `design/prints-vitrine/`.

### Demonstração do template: um comando só
Precisa de Python 3.12 e Node.js. Na raiz do projeto, no PowerShell:
```powershell
powershell -ExecutionPolicy Bypass -File rodar-template.ps1            # SQLite
powershell -ExecutionPolicy Bypass -File rodar-template.ps1 -Postgres  # PostgreSQL embutido: várias pessoas gravando juntas
```
Instala o que faltar, cria os bancos, preenche com dados fictícios, mostra a senha no terminal e abre `http://localhost:5190`. Porta ocupada: usa a próxima livre e mostra qual.

| Conta | Quem é | Loja |
|---|---|---|
| `admin` | administra tudo | as duas |
| `ana` | gestora | Papelaria Centro |
| `bruno` | vendedor | Papelaria Centro |
| `carla` | compras | as duas |
| `davi` | vendedor | Papelaria Praia |
| `elisa` | caixa | Papelaria Praia |
| `fabio` | estoque, conta desativada: não entra | Papelaria Centro |

- A senha é a mesma para todas as contas, nova a cada partida, e só aparece no terminal.
- `Ctrl+C` encerra. Rodar de novo mantém os dados. Com `-Novo`, apaga aquela demonstração e começa outra.
- Cada banco tem a sua pasta, fora do git: `.demo-template` e `.demo-template-postgres`. As duas podem ficar abertas juntas.
- No SQLite só uma gravação acontece por vez: a outra espera até 5 segundos, e só depois disso dá erro. Para muita gente gravando junta, use `-Postgres`.
- O PostgreSQL vem do pacote `pgserver`: não precisa instalar nada, e ele só atende este computador. `Ctrl+C` desliga tudo. Se a janela for fechada no X, a tela e o servidor param, e o banco continua ligado até a próxima vez que o comando rodar com `-Postgres`: ele é desligado, e a demonstração abre com o que já estava gravado. Se o banco for cortado no meio (o computador desligou), ele se recupera sozinho ao abrir.
- A gestora já cuida dos usuários comuns da loja dela: é o padrão de `allowed_unit_groups`. Quem ganhar outro grupo ou um papel sai da lista dela.
- Nenhum e-mail sai para a internet: eles ficam por uma hora na pasta `emails` da demonstração.

### Template: login, Administração e Logs
```powershell
# 1. servidor Python (guarde o seed: as chaves do 2FA e a senha do SMTP são cifradas com ele)
cd C:\Users\KAUA\Documents\Projetos\assinaturas-br
$env:DIACERTO_SEED = "<32 caracteres ou mais>"   # .venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))"
.venv\Scripts\python -m app.database              # só na primeira vez: mostra a senha do admin
.venv\Scripts\python -m uvicorn servidor:app --port 8019 --no-proxy-headers

# 2. tela
cd C:\Users\KAUA\Documents\Projetos\assinaturas-br
$env:NUCLEO_BACKEND = "http://127.0.0.1:8019"
npm run dev        # abra http://127.0.0.1:5180
```
### REST: outro sistema usando os dados
O endereço é `/rest`, no servidor Python. Primeiro troca login e senha por um código de acesso, que vale 3 horas; depois manda o código em cada pedido:
```sh
curl -X POST "http://127.0.0.1:8019/rest?class=ApplicationAuthenticationRestService&method=get_token" \
  -H "Content-Type: application/json" -d '{"login": "ana", "password": "..."}'
curl "http://127.0.0.1:8019/rest?class=RecordServiceExample" -H "Authorization: Bearer <código>"
```
- O serviço é uma classe curta: veja `app/service/rest/RecordServiceExample.py`. `GET` lê, `POST` cria (o `id` recebido é ignorado), `PUT` e `PATCH` alteram e `DELETE` apaga. O exemplo só alcança as unidades da própria pessoa: no seu serviço, diga em `get_scope` o que cada um alcança. Sem isso, quem tem o programa mexe na tabela inteira.
- O serviço só atende quem tem o programa: cadastre a classe em **Programas** e dê a um grupo.
- O código faz só o que a pessoa pode, e cai se ela trocar a senha, for desativada, mexer no segundo fator ou sair da unidade, e não volta se a mudança for desfeita. `revoke_token` e `revoke_all_tokens` cancelam na hora.
- Limites e prazo ficam em `[rest]`, no `application.toml`. `enabled = "0"` fecha o `/rest`.
- Publicado, use só com `https`: a senha e o código vão no pedido.

`npm run app` testa as telas no navegador, com bancos temporários, e refaz os prints de `design/prints-app/`.

## Mexer na parte em React
React, TypeScript e Vite. Desenha a árvore JSON que o servidor devolve, conforme o [contrato](docs/framework/contrato-json.md).
```sh
npm run dev         # com o servidor falso de exemplos/servidor-falso, sem Python
npm test            # Vitest
npm run typecheck
npm run e2e         # no navegador, com o servidor falso
npm run vitrine     # no navegador, com a vitrine em Python
npm run app         # no navegador, com o template
npm run comunicacao # no navegador, com a Comunicação
npm run prints      # atualiza design/prints-nucleo, com o npm run dev ligado
```

| Em `lib/nucleo-react` | O que tem |
|---|---|
| `engine` | contrato em tipos, cliente do `/engine`, ações e comandos, funções registradas |
| `ui` | um componente por classe da origem, nas mesmas pastas (`form`, `datagrid`, `container`, `dialog`, `wrapper`) |
| `casca` | menu, barra, trilha e rodapé |

Componente novo: crie o arquivo em `ui/<pacote>/`, com teste em `tests/nucleo-react`, e ligue o nome em `ui/registro.ts`.

O `npm run dev` só entrega o que é da tela. Pasta nova que o navegador precise ler entra em `server.fs.allow`, no `vite.config.ts`: na raiz também ficam os bancos e os anexos.

## Créditos e licença
- O Núcleo é **derivado do Adianti Framework** (Adianti Solutions Ltd.). Licença de origem em [`LICENSE-ORIGEM`](LICENSE-ORIGEM); cada arquivo portado traz o aviso. O Núcleo vive dentro deste projeto e não é distribuído como ferramenta separada.
- Infraestrutura inspirada no [fastapi-async-sqlmodel-starter](https://github.com/joaoflaviosantos/fastapi-async-sqlmodel-starter) de João Flávio (MIT).

Erik Zilli · 2026
