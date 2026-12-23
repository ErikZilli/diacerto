# Pylar

Molde para sistemas administrativos em **Python + React**: um framework e um template prontos, com o jeito de programar do Adianti Framework 8.7 (PHP). Você clona, troca o nome e escreve só as telas do seu negócio.

Já vem com login e verificação em duas etapas, usuários, grupos, papéis e unidades, logs, mensagens, documentos, wiki, notícias, agenda, REST e seis idiomas.

| Parte | O que é | Situação |
|---|---|---|
| **Núcleo** (`lib/`) | o framework: banco, sessão, páginas, permissão e os componentes de tela | pronto |
| **Template** (`app/`) | entrada, administração, logs e comunicação | das 78 telas de origem, 73 portadas |

Tudo é testado em SQLite e em PostgreSQL 16, e as telas também no navegador. Os dados dos exemplos são fictícios.

Para ver funcionando, na raiz do projeto, no PowerShell, com Python 3.12 e Node.js instalados:
```powershell
powershell -ExecutionPolicy Bypass -File rodar-template.ps1
```

O primeiro sistema feito com o Pylar é o **Diacerto**, que fica em outro repositório.

## Para quem vem do Adianti
As classes têm o mesmo nome. Os métodos trocam `onReload` por `on_reload`.

| No Adianti (PHP) | No Pylar |
|---|---|
| `class ClienteList extends TPage` | `class ClienteList(TPage):` |
| `$this->form->addFields(...)` | `self.form.add_fields(...)` |
| `new TAction([$this, 'onSearch'])` | `TAction([self, "on_search"])` |
| `TTransaction::open('demo')` … `close()` | `with TTransaction.open("demo"):`, que grava no fim ou desfaz se der erro |
| telas sem `use`, pelo `AdiantiCoreLoader` | telas sem `import` |
| `app/config/application.php` e os bancos em `app/config` | `app/config/application.toml` e um `.toml` por banco |
| `engine.php?class=X&method=onY` | `/engine?class=X&method=on_y` |
| `cmd.php`, `rest.php` | `python -m comando`, `/rest` |
| o servidor devolve HTML | o servidor devolve JSON, e o React desenha |

Classe por classe: [`docs/framework/mapa-de-classes.md`](docs/framework/mapa-de-classes.md). Função por função: [`docs/framework/paridade-funcional.md`](docs/framework/paridade-funcional.md).

## Criar um sistema a partir do Pylar
1. Clone com o nome do sistema e guarde o Pylar como o remote `pylar`:
   ```sh
   git clone https://github.com/ErikZilli/pylar.git meu-sistema
   cd meu-sistema
   git remote rename origin pylar
   git remote add origin <endereço do repositório novo>
   git push -u origin main
   ```
2. Troque o que é do sistema:

   | Onde | O quê |
   |---|---|
   | `app/config/application.toml` | `application` e `title`: o nome na tela, nos e-mails e no aplicativo de duas etapas |
   | `index.html`, `public/manifest.json` | o nome na aba e no celular |
   | `public/marca.svg`, `public/icone-*.png`, `lib/nucleo-react/casca/Marca.tsx` | o logo |
   | `public/temas/custom.css` | cores e ajustes de visual |
   | `pyproject.toml`, `package.json`, este README | nome e descrição |
3. Gere um `PYLAR_SEED` só dele e guarde: as chaves da verificação em duas etapas são cifradas com esse valor.
4. Escreva o negócio em `app/control`, `app/model` e `app/service`, com os bancos em `app/database` e os itens no `menu.xml`. Depois cadastre cada tela em **Programas** e dê a um grupo.

Para trazer as melhorias do Pylar mais tarde:
```sh
git fetch pylar
git merge pylar/main
```
Quanto menos o sistema mexer em `lib/`, menos conflito aparece aqui. Melhoria que serve para todos entra no Pylar primeiro. Mantenha `LICENSE`, `LICENSE-ORIGEM` e os avisos dos arquivos.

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

### Telas sem nenhum import
Como no Adianti, uma tela não importa nada. Este é o padrão das telas:

```python
class ClienteList(SystemStandardList):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar("demo", "Cliente", _t("Customers"))
```

- **Classe nova entra sozinha:** basta o arquivo ter o nome dela (`app/control/ClienteList.py`). Vale para telas, modelos e serviços, e também para `_t` e `Any`.
- **Nome repetido é erro na partida**, assim como nome igual a um do Python. Nunca uma classe esconde a outra.
- **O editor conhece os nomes.** O Pylance lê o `__builtins__.pyi`, na raiz: completa, mostra os tipos e acusa o que não existe. Abra a pasta no VS Code e aceite as extensões recomendadas.
- **Esse arquivo se atualiza sozinho** com o servidor em desenvolvimento, a cada classe criada ou renomeada:
  ```powershell
  .venv\Scripts\python -m uvicorn servidor:app --port 8019 --reload --no-proxy-headers
  ```
  À mão: `python -m comando gerar-tipos`. Um teste falha se ele ficar para trás. Vai para o Git, junto com a lista de nomes do `ruff` no `pyproject.toml`.
- **Import explícito continua valendo** em qualquer lugar, e é como estão as outras telas, os modelos e os serviços. O Núcleo (`lib/nucleo`) sempre importa o que usa. Exemplo convertido: [`SystemUserList`](app/control/admin/SystemUserList.py).
- Duas telas podem citar uma à outra dentro das funções. Só não podem herdar uma da outra, e o erro diz isso.

Como funciona: [`lib/nucleo/core/globais.py`](lib/nucleo/core/globais.py).

### Conferir o código
```powershell
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m basedpyright
```

Detalhes em [`docs/framework/README.md`](docs/framework/README.md) e no contrato entre Python e React em [`docs/framework/contrato-json.md`](docs/framework/contrato-json.md).

## Onde fica cada coisa
As pastas são as do Adianti:

| Pasta ou arquivo | O que tem | Na origem |
|---|---|---|
| `app/control`, `app/model`, `app/service` | telas, tabelas e serviços | iguais |
| `app/__init__.py`, `lib/nucleo/core/globais.py` | as classes em todo lugar, sem import | `AdiantiCoreLoader` |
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

## Decisões técnicas
Em [`docs/adr/`](docs/adr/). Prints das telas em [`design/`](design/).

## Rodar
```sh
# Python 3.12, na raiz do projeto
py -3.12 -m venv .venv && .venv/Scripts/python -m pip install -e ".[dev]"
sh testar.sh                         # testes em SQLite e PostgreSQL embutido
.venv/Scripts/python exemplos/base/demo_f1.py # gera exemplos/base/demo_f1.html
.venv/Scripts/python -m app.database # cria os bancos do template, com as contas admin e user

# React
npm install && npm run dev   # http://127.0.0.1:5180, com o servidor falso
```

### Vitrine: o Núcleo inteiro no navegador
Páginas Python de verdade, com SQLite e dados fictícios, no menu **Vitrine**. Dois terminais do PowerShell, na raiz do projeto:
```powershell
# 1. servidor Python
.venv\Scripts\python -m uvicorn exemplos.vitrine.servidor:app --port 8017 --no-proxy-headers

# 2. tela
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
Instala o que faltar, cria os bancos, preenche com dados fictícios, mostra as contas no terminal e abre `http://localhost:5190`. Porta ocupada: usa a próxima livre e mostra qual.

Entre com **admin / admin**. Em todas as contas a senha é igual ao login.

| Conta | Quem é | Loja |
|---|---|---|
| `admin` | administra tudo | as duas |
| `user` | conta comum, como na origem | as duas |
| `ana` | gestora | Papelaria Centro |
| `bruno` | vendedor | Papelaria Centro |
| `carla` | compras | as duas |
| `davi` | vendedor | Papelaria Praia |
| `elisa` | caixa | Papelaria Praia |
| `fabio` | estoque, conta desativada: não entra | Papelaria Centro |

- A demonstração não obriga a trocar a senha: uma faixa no alto lembra que ela é a padrão. Quem trocar fica com a sua nas próximas vezes. Esqueceu? Use `-Novo`.
- `Ctrl+C` encerra. Rodar de novo mantém os dados. Com `-Novo`, apaga aquela demonstração e começa outra.
- Cada banco tem a sua pasta, fora do git: `.demo-template` e `.demo-template-postgres`. As duas podem ficar abertas juntas.
- No SQLite só uma gravação acontece por vez: a outra espera até 5 segundos, e só depois disso dá erro. Para muita gente gravando junta, use `-Postgres`.
- O PostgreSQL vem do pacote `pgserver`: não precisa instalar nada, e ele só atende este computador. `Ctrl+C` desliga tudo. Se a janela for fechada no X, a tela e o servidor param, e o banco continua ligado até a próxima vez que o comando rodar com `-Postgres`: ele é desligado, e a demonstração abre com o que já estava gravado. Se o banco for cortado no meio (o computador desligou), ele se recupera sozinho ao abrir.
- A gestora já cuida dos usuários comuns da loja dela: é o padrão de `allowed_unit_groups`. Quem ganhar outro grupo ou um papel sai da lista dela.
- Nenhum e-mail sai para a internet: eles ficam por uma hora na pasta `emails` da demonstração.

### Primeiro acesso: admin / admin
Como no Adianti, o sistema nasce com duas contas:

| Login | Senha | Quem é |
|---|---|---|
| `admin` | `admin` | administra tudo |
| `user` | `user` | conta comum |

| Onde | O que acontece ao entrar com a senha padrão |
|---|---|
| Produção (`debug = "0"`, que é como vem) | A tela pede uma senha nova, uma vez, e só depois deixa seguir. Pelo REST é recusada. |
| Desenvolvimento (`debug = "1"` em `app/config/application.toml`) e `rodar-template.ps1` | Entra direto. Uma faixa no alto lembra que a senha é a padrão, com o botão para trocar. |

- **Antes de publicar, entre com as duas contas e troque as senhas**, ou desative a `user`. Até lá, quem chegar primeiro ao endereço troca no seu lugar e fica com a conta.
- Ao ligar, o servidor avisa no log (`tmp/erros.log`, ou a tela **Log de erros**) enquanto uma dessas contas tiver a senha padrão.
- O servidor só ouve este computador (`127.0.0.1`). Para a internet, ponha um proxy na frente.
- Nunca publique com `debug = "1"`: além de aceitar a senha padrão, ele mostra detalhes dos erros.
- Esqueceu a senha? `python -m app.database nova-senha LOGIN` cria outra e mostra.
- Banco que já existia não muda: a conta `user` só nasce em instalação nova.

### Template: login, Administração e Logs
```powershell
# em dois terminais, na raiz do projeto
# 1. servidor Python (guarde o seed: as chaves do 2FA e a senha do SMTP são cifradas com ele)
$env:PYLAR_SEED = "<32 caracteres ou mais>"   # .venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))"
.venv\Scripts\python -m app.database              # só na primeira vez: cria os bancos e as contas
.venv\Scripts\python -m uvicorn servidor:app --port 8019 --no-proxy-headers

# 2. tela
$env:NUCLEO_BACKEND = "http://127.0.0.1:8019"
npm run dev        # abra http://127.0.0.1:5180
```
Já usava as variáveis com o nome antigo, `DIACERTO_*`? Elas ainda valem por um tempo, com aviso no log. Troque só o nome: os valores continuam os mesmos.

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

## Licença
O Pylar é **derivado do Adianti Framework**, da Adianti Solutions Ltd. (<http://www.adianti.com.br>). Não é um produto da Adianti nem tem vínculo com ela.

- É distribuído nos **mesmos termos da licença de origem**, como pede a cláusula 7 dela para quem publica um framework derivado. O texto está em [`LICENSE`](LICENSE), igual ao de [`LICENSE-ORIGEM`](LICENSE-ORIGEM), o nome citado nos avisos dos arquivos.
- Cada arquivo portado traz o aviso de copyright da origem, o que mudou e quem mudou. Ao copiar ou alterar, mantenha.
- O nome de um produto derivado não pode ter "Adianti" sem autorização por escrito da Adianti Solutions (cláusula 6). Um sistema feito com o Pylar também precisa dizer, na documentação, que deriva do Adianti Framework (cláusula 5).
- O software vem como está, sem garantia.

Infraestrutura inspirada no [fastapi-async-sqlmodel-starter](https://github.com/joaoflaviosantos/fastapi-async-sqlmodel-starter), de João Flávio (MIT).

Erik Zilli · 2026
