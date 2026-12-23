# Plano: pastas iguais às do Adianti

- Data: 2026-12-23. Base: commit `c57beeb`. **Feito**, no ramo `pastas-do-adianti`. O que saiu diferente do plano está no fim.
- Objetivo: quem conhece o Adianti 8.7 abre o projeto e acha tudo no lugar de sempre: `app/`, `lib/`, menus e entradas na raiz.
- Tamanho: 1.063 arquivos no git. O nome dos pacotes `nucleo` e `app` não muda, então as cerca de 2.100 linhas que importam `nucleo` ficam como estão.

"Provado" quer dizer que executei em uma pasta temporária. O resto é leitura do código.

## Decisões que valem um olhar antes

1. **`cmd.py` não pode ir para a raiz com esse nome.** Provado: ele entra no lugar do módulo `cmd` do Python, e `import pdb` para de funcionar (o pytest usa o `pdb`). Na raiz ele se chama `comando.py`.
2. **O Vite não pode ter a raiz do projeto sem trava.** Provado: com a raiz e o padrão dele, `npm run dev` entregou `app/database/permission.db` e o `seed.txt` da demonstração a quem pediu pelo endereço. Com `server.fs.allow` limitado, os dois deram 403. A trava entra no mesmo commit, com teste.
3. **O carregador de classes não aceita pasta dentro de pasta.** Provado: com a vitrine em `exemplos/vitrine`, a mesma classe é carregada duas vezes, como `vitrine.model.Venda` e `exemplos.vitrine.model.Venda`, e uma não é igual à outra. `AdiantiApplicationLoader.set_root` ganha o nome do pacote.
4. **O apoio das telas vai para `app/lib/control/`**, com as mesmas subpastas de hoje. Assim, a troca é uma só (`app.control.X` vira `app.lib.control.X`), e os dois `acesso.py` não se chocam.
5. **O `.venv` é criado de novo, não movido:** ele guarda caminhos completos dentro.

## Árvore final

```
assinaturas-br/
  app/                    = app/ do Adianti
    config/               .toml, traduções e senhas comuns (sem os menus)
    control/              só telas: admin, communication, log, public, CommonPage, SearchBox, WelcomeView
    database/             migrações e bancos SQLite
    lib/
      control/            apoio das telas (lista, cadastro, painéis, peças...)
      menu/  util/  validator/
      casca.py            o que fica em volta da página
    model/  resources/  service/
    output/               gerado, fora do git
  lib/
    nucleo/               = lib/adianti, em Python
    nucleo-react/         = lib/adianti, em React
      casca/  engine/  estilos/  ui/  util/  App.tsx  main.tsx
  exemplos/
    vitrine/              o Núcleo inteiro no navegador
    demonstracao/         dados fictícios do template (rodar-template.ps1)
    base/                 demo_f1.py
    servidor-falso/       respostas do Vite sem Python
  tests/
    test_*.py, apoio_*.py, servidor_*.py, conftest.py
    nucleo-react/         testes do React
    navegador/            nucleo, app, comunicacao, vitrine
  public/                 ícones, manifest.json, temas/
  files/  tmp/            gerados, fora do git
  docs/  design/
  menu.xml  menu-top.xml  menu-public.xml  menu-top-public.xml  menu-bottom-public.xml
  servidor.py             = index.php
  partida.py              = init.php
  comando.py              = cmd.php
  arquivos.py             registro da tela Arquivos alterados
  index.html  vite.config.ts  tsconfig.json  package.json  package-lock.json  playwright*.config.ts
  pyproject.toml  testar.sh  rodar-template.ps1
  README.md  LICENSE-ORIGEM  .gitignore
```

`engine.php`, `download.php` e `rest.php` não ganham arquivo próprio: são rotas do Núcleo (`/engine`, `/engine/download` e `/rest`), ligadas no `servidor.py`.

## De-para

### Python
| Hoje | Depois |
|---|---|
| `backend/nucleo/` | `lib/nucleo/` |
| `backend/app/` | `app/`, menos as linhas abaixo |
| `backend/app/servidor.py`, `partida.py`, `arquivos.py` | raiz, mesmo nome |
| `backend/app/cmd.py` | `comando.py` |
| `backend/app/casca.py` | `app/lib/casca.py` |
| `backend/app/config/menu*.xml` (5) | raiz |
| `backend/exemplo/` | `exemplos/vitrine/` |
| `backend/demonstracao/` | `exemplos/demonstracao/` |
| `backend/demo/demo_f1.py` | `exemplos/base/demo_f1.py` |
| `backend/tests/` | `tests/` |
| `backend/pyproject.toml`, `testar.sh` | raiz |

### Apoio que sai de `app/control` (18 arquivos)
Conferido: nenhum deles importa uma tela, então não nasce import em círculo.

| De `app/control/` | Para `app/lib/control/` |
|---|---|
| `lista.py`, `paineis.py` | mesmo nome |
| `admin/`: `cadastro`, `entrada`, `etapas`, `senha_nova`, `so_administrador`, `usuarios` | `admin/` |
| `communication/`: `conteudo`, `pecas` | `communication/` |
| `communication/documents/`: `acesso`, `compartilhar`, `janela` | `communication/documents/` |
| `communication/messages/pastas`, `posts/acesso`, `schedule/textos` | `communication/`, nas mesmas subpastas |
| `log/lista_de_log` | `log/` |
| `public/aviso` | `public/` |

Cada subpasta nova leva um `__init__.py`. Regra que continua valendo: arquivo de apoio não tem o nome da classe que traz (`lista.py` traz `ListaDoTemplate`). É isso que impede abrir a classe base pelo endereço.

### React
| Hoje | Depois |
|---|---|
| `frontend/src/` | `lib/nucleo-react/` |
| `frontend/public/` | `public/` |
| `frontend/index.html` e os arquivos de configuração | raiz |
| `frontend/mock/` | `exemplos/servidor-falso/` |
| `frontend/testes/` | `tests/nucleo-react/` |
| `frontend/e2e/` | `tests/navegador/nucleo/` |
| `frontend/e2e-app/`, `e2e-comunicacao/`, `e2e-vitrine/` | `tests/navegador/app/`, `comunicacao/`, `vitrine/` |
| `frontend/README.md` | uma seção do `README.md`, e o arquivo sai |

### Fora do git, só nesta máquina
| Hoje | O que fazer |
|---|---|
| `backend/app/database/*.db` (com `-wal` e `-shm`), `backend/app/output/` | vão junto quando `git mv` move a pasta `app` inteira. Conferir depois |
| `backend/files/`, `backend/tmp/` | mover à mão para a raiz: há fotos e anexos |
| `backend/exemplo/exemplo.db` | vai junto com a pasta |
| `backend/.venv/`, `frontend/node_modules/` | criar de novo na raiz e só depois apagar os antigos |
| `.demo-template/`, `.demo-template-postgres/` | ficam onde estão |

## Impacto

### Imports do Python
| Troca | Linhas hoje |
|---|---|
| `nucleo.*` | nenhuma muda |
| apoio: `app.control.X` para `app.lib.control.X` | cerca de 130, em cerca de 70 arquivos |
| `app.casca` para `app.lib.casca`; `app.servidor`, `app.partida`, `app.arquivos` para `servidor`, `partida`, `arquivos`; `app.cmd` para `comando` | 11 |
| `exemplo.*` para `exemplos.vitrine.*` | 36 |
| `demonstracao.*` para `exemplos.demonstracao.*` | 13 |

Também há nomes em texto, que o import não acusa: `monkeypatch.setattr("app....")`, o rótulo `"app.cmd"` em `SystemRequestLogService.py`, os `python -m app.arquivos` das mensagens e o código em texto de `test_demonstracao.py` e `test_app_banco.py`.

### Caminhos no código
`app/` continua um nível abaixo da raiz do sistema, então os `parents[3]` e a maioria dos `parents[2]` seguem certos. Mudam:

| Onde | O que muda |
|---|---|
| `casca.py` (`_MENUS`), `SearchBox.py` e `lista.py` (`_MENU`) | os menus agora estão na raiz. Uma constante só, em `app/lib/menu/` |
| `partida.py` | `_AQUI / "config"` vira `_AQUI / "app/config"`, e `set_root(_AQUI / "app")` |
| `AdiantiFileHashGeneratorService` | `PASTAS = ("app", "nucleo")` vira `("app", "lib")` mais os arquivos da raiz. O registro salvo precisa ser refeito com `python -m arquivos`, ou tudo aparece como removido e novo |
| `model/log/rastro.py` | nada no código. Nos registros novos, o caminho passa a ser `lib/nucleo/...`; os antigos ficam como foram gravados |
| `AdiantiApplicationLoader.set_root` | recebe o pacote (decisão 3) |
| `exemplo/servidor.py` e testes da vitrine | `set_root(pasta, "exemplos.vitrine")` |
| `tests/test_exemplo_f3.py`, `test_exemplo_f4.py`, `test_sigilo.py` | `parents[2] / "frontend/..."` vira `parents[1]` com as pastas novas |
| `test_app_lib.py`, `test_app_telas_servidor.py`, `test_app_busca_e_suporte.py`, `test_demonstracao.py`, `apoio_app.py`, `test_engine.py`, `test_vitrine.py` | menus na raiz e pasta do projeto |

Os padrões relativos (`app/config`, `app/output`, `app/database/*.db`, `files/`, `tmp/`) passam a valer a partir da raiz, como na origem.

### `pyproject.toml`
```toml
[tool.setuptools.packages.find]
where = ["lib"]
include = ["nucleo", "nucleo.*"]  # "nucleo*" poderia pegar também nucleo-react

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = [".", "lib"]

[tool.ruff]
src = [".", "lib"]
extend-exclude = ["exemplos/base"]

[tool.mypy]
mypy_path = "lib"
```
- **`src` do ruff:** provado que, sem ele, o ruff trata `nucleo` como biblioteca de fora e quer reordenar os imports. Seriam centenas de arquivos mudados à toa.
- **`include`:** é precaução, não testei, porque o `.venv` não tem o `setuptools`. Conferir com `pip install -e .` e `import nucleo` fora da raiz.
- As dependências e o `per-file-ignores` só trocam o caminho `nucleo/core/_mensagens.py` por `lib/nucleo/core/_mensagens.py`.

### Vite, TypeScript e Playwright
```ts
server: {
  // ...o que já existe
  fs: { strict: true, allow: ['index.html', 'lib/nucleo-react', 'exemplos/servidor-falso', 'public', 'node_modules'] },
  watch: { ignored: ['**/.venv/**', '**/.demo-template*/**', '**/app/**', '**/lib/nucleo/**', '**/files/**', '**/tmp/**', '**/design/**'] },
},
test: { include: ['tests/nucleo-react/**/*.test.{ts,tsx}'], setupFiles: ['tests/nucleo-react/preparo.ts'] },
```
- `index.html` aponta para `/lib/nucleo-react/main.tsx`.
- `vite.config.ts` importa `./exemplos/servidor-falso/plugin.ts`.
- Teste novo: sobe o Vite e pede um `.db` e um `seed.txt` de mentira. Tem de dar 403.
- `tsconfig.json`: `include` passa a `lib/nucleo-react`, `exemplos/servidor-falso`, `tests/nucleo-react`, `tests/navegador` e `*.ts`. Hoje só `e2e` é conferido; as outras três pastas do navegador entram e podem mostrar erro de tipo antigo.
- Imports `../src/...` dos testes viram `../../lib/nucleo-react/...`; no servidor falso, a mesma troca.
- Prints: `../../design/` vira `../../../design/` nos quatro roteiros.
- Playwright: novos `testDir`; o `cwd: '../backend'` sai; `exemplo.servidor:app` vira `exemplos.vitrine.servidor:app`.

### Scripts
- **`testar.sh`:** só muda de lugar. `tests/test_*.py` e `.venv` continuam ao lado dele.
- **`rodar-template.ps1`:** `$backend` e `$frontend` viram `$raiz`; `-m demonstracao` vira `-m exemplos.demonstracao`; `demonstracao.servidor:app` vira `exemplos.demonstracao.servidor:app`. Na primeira vez ele cria o `.venv` e o `node_modules` da raiz sozinho.
- **`.gitignore`:** tirar `backend/` de `demo_f1.html`, `tmp/`, `files/` e `app/output/`. Usar `/tmp/` e `/files/`, com a barra na frente, para não pegar pasta de mesmo nome lá dentro.

### Documentos
- `README.md`: comandos (`cd backend` e `cd frontend` somem), caminhos e a seção do React.
- `inventario-template.md`: a coluna "Aqui" inteira. `mapa-de-classes.md`, `contrato-json.md`, `framework/README.md` e `05-arquitetura.md` (hoje no repositório do primeiro sistema): caminhos citados.
- `docs/revisao/`: **não muda.** São registros datados. O README ganha uma linha avisando que os caminhos antigos estão no de-para deste plano.

## Ordem, em um commit só

**Antes**
1. Bigorna e Mosaico sem nada pendente, e a suíte verde. Anotar os números para comparar: Python nos dois bancos, React e navegador.
2. Quem abriu servidor, `npm run dev` ou demonstração encerra o seu. No Windows, pasta em uso não se move.
3. Criar o ramo local `pastas-do-adianti`. Copiar `backend/files`, `backend/tmp` e os `.db` para fora do projeto.

**Mover, sem editar nada**
4. `git mv backend/app app`, `backend/tests tests`, `backend/pyproject.toml .` e `backend/testar.sh .`
5. `lib/`: `git mv backend/nucleo lib/nucleo` e `git mv frontend/src lib/nucleo-react`.
6. `exemplos/`, `public/`, testes do React e do navegador, arquivos de configuração.
7. Menus e entradas de `app/` para a raiz, `casca.py` e os 18 de apoio.
8. Mover à mão o que está fora do git (tabela acima).

**Ajustar**
9. Imports, com um script de troca por nome completo de módulo. Conferir o diff.
10. Decisões 1, 2 e 3, com o teste escrito antes e falhando.
11. Caminhos, `pyproject.toml`, Vite, TypeScript, Playwright, scripts e `.gitignore`.
12. Criar o `.venv` e o `node_modules` da raiz.
13. Documentos.

**Conferir**
14. `ruff check`, `ruff format --check`, `mypy`, `sh testar.sh`, `npm run typecheck`, `npm test` e os quatro roteiros do navegador. Mesma quantidade de testes do passo 1, mais os novos.
15. `rodar-template.ps1` nos dois bancos, com a demonstração que já existia: os dados têm de estar lá.
16. Esta busca só pode achar `docs/revisao` e este plano:
    `git grep -nE "backend/|frontend/|app\.(cmd|casca|partida|servidor|arquivos)\b|from exemplo\b|from demonstracao\b"`
17. `git diff --cached -M --stat`: os arquivos têm de aparecer como renomeados. Se algum aparecer como apagado e novo, repetir com `-c diff.renameLimit=2000`.
18. Commit único: `refactor: pastas iguais às do Adianti (app, lib, exemplos, tests e entradas na raiz)`.
19. Só depois, apagar `backend/` e `frontend/`, que devem ter apenas `.venv`, `node_modules` e caches. Olhar o conteúdo antes.

**Se der errado:** o ramo principal não foi tocado. Voltar para ele e devolver as cópias do passo 3.

## Quem faz
- **Bigorna:** passos 3 a 5, 7 a 10 (Python), `pyproject.toml`, scripts e documentos do servidor.
- **Mosaico:** passo 6 (React), Vite com a trava e o teste dela, TypeScript, Playwright e a seção do React no README.
- Na mesma pasta e no mesmo commit, um de cada vez: primeiro toda a movimentação, depois os ajustes, cada um nos seus arquivos.

## Fica de fora
- Mudar o nome de classe, de método ou de pacote.
- Os apoios soltos de `app/model` (`apoio.py`, `ligacoes.py`, `administradores.py`): o pedido é só sobre `control`.
- Os módulos de cada sistema: nascem depois, já em `app/control`, `app/model` e `app/service`.

## O que saiu diferente
- **Vite:** `exemplos/servidor-falso` não entrou em `server.fs.allow`: o navegador nunca lê essa pasta, só o próprio Vite. Entrou `optimizeDeps.entries = ['index.html']`, para ele não procurar dependências nos `.html` das demonstrações.
- **`test_sigilo.py`** grava em dois lugares, `lib/nucleo-react/util` e `tests/nucleo-react`, a partir da raiz.
- **`mypy`** também confere `servidor`, `partida`, `comando` e `arquivos`, que saíram do pacote `app`.
- **Arquivos alterados** acompanha `app/`, `lib/`, os `.py` e os menus da raiz, menos o `egg-info` que o `pip` gera em `lib/`.
- **`npm run comunicacao`** é novo: era o único roteiro do navegador sem atalho.
- **Versões:** o `.venv` da raiz foi criado com as mesmas versões do antigo.
