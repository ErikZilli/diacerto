# Diacerto

Plataforma de assinaturas brasileira (multiempresa, Pix Automático simulado, régua de cobrança, painel de MRR) construída sobre o **Núcleo**, um framework em **Python + React** que traz as classes e o jeito de programar do Adianti Framework 8.7 (PHP).

> **Em construção.** Ordem: (1) Núcleo, (2) template administrativo completo, (3) Diacerto. Projeto de portfólio: dados fictícios, nenhum dinheiro real, sem vínculo com o Banco Central.

## Andamento
| Etapa | Situação |
|---|---|
| Núcleo F1: banco, sessão, log, validadores (48 classes) | pronta, 335 testes em SQLite e PostgreSQL 16 |
| Núcleo F2: TPage, TAction, TStandardList/Form, engine, permissão | pronta, 503 testes no total |
| Núcleo F3: componentes de tela (95 classes) | React pronto, Python em andamento |
| Núcleo F4: calendário, kanban, gráficos, árvore | em andamento |
| Template (administração, logs, comunicação) | dados prontos (41 modelos, migrações, menu, e-mail simulado); telas a fazer |
| Diacerto (planos, assinantes, faturas, Pix, régua, simulador) | documentado, a fazer |

Classe por classe: [`docs/framework/mapa-de-classes.md`](docs/framework/mapa-de-classes.md).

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

Detalhes em [`docs/framework/README.md`](docs/framework/README.md) e no contrato entre Python e React em [`docs/framework/contrato-json.md`](docs/framework/contrato-json.md).

## Documentação do produto
- [Visão](docs/01-visao.md) · [Requisitos e regras](docs/02-requisitos.md) · [Modelo de dados](docs/03-modelo-de-dados.md) · [Fluxos](docs/04-fluxos.md) · [Arquitetura](docs/05-arquitetura.md)
- Decisões técnicas em [`docs/adr/`](docs/adr/) · Pesquisa de originalidade e regras do Pix Automático em [`docs/pesquisa.md`](docs/pesquisa.md)
- Desenho das telas em [`design/`](design/)

## Rodar
```sh
# backend (Python 3.12)
cd backend && py -3.12 -m venv .venv && .venv/Scripts/python -m pip install -e ".[dev]"
sh testar.sh                         # testes em SQLite e PostgreSQL embutido
.venv/Scripts/python demo/demo_f1.py # gera demo/demo_f1.html
.venv/Scripts/python -m app.database # cria os bancos do template e mostra a senha do admin, uma vez

# frontend
cd frontend && npm install && npm run dev   # http://127.0.0.1:5180
```

### Vitrine: o Núcleo inteiro no navegador
Páginas Python de verdade, com SQLite e dados fictícios, no menu **Vitrine**. Dois terminais do PowerShell:
```powershell
# 1. servidor Python
cd C:\Users\KAUA\Documents\Projetos\assinaturas-br\backend
.venv\Scripts\python -m uvicorn exemplo.servidor:app --port 8017

# 2. tela
cd C:\Users\KAUA\Documents\Projetos\assinaturas-br\frontend
$env:NUCLEO_BACKEND = "http://127.0.0.1:8017"
npm run dev        # abra http://127.0.0.1:5180
```
Para voltar os dados ao começo, pare o servidor e apague `backend/exemplo/exemplo.db`. `npm run vitrine` testa tudo no navegador e refaz os prints de `design/prints-vitrine/`.

### Demonstração do template: um comando só
Na raiz do projeto, no PowerShell:
```powershell
powershell -ExecutionPolicy Bypass -File rodar-template.ps1
```
Instala o que faltar, cria os bancos SQLite na pasta `.demo-template` (fora do git), aplica as migrações, preenche com dados fictícios (2 unidades, usuários, mensagens, documentos, wiki, notícias e agendamentos), mostra a senha do `admin` e abre `http://localhost:5190`. Porta ocupada: usa a próxima livre e mostra qual.
- A senha é nova a cada partida e só aparece no terminal. A mesma entra como `ana` (gestora da unidade), `bruno`, `carla`, `davi` e `elisa`.
- `Ctrl+C` encerra. Rodar de novo mantém os dados. Com `-Novo`, apaga a demonstração e começa outra.
- A gestora já cuida dos usuários comuns da loja dela: é o padrão de `allowed_unit_groups`. Quem ganhar outro grupo ou um papel sai da lista dela.
- Nada sai para a internet: os e-mails ficam em `.demo-template/emails` por uma hora.

### Template: login, Administração e Logs
```powershell
# 1. servidor Python (guarde o seed: as chaves do 2FA e a senha do SMTP são cifradas com ele)
cd C:\Users\KAUA\Documents\Projetos\assinaturas-br\backend
$env:DIACERTO_SEED = "<32 caracteres ou mais>"   # .venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))"
.venv\Scripts\python -m app.database              # só na primeira vez: mostra a senha do admin
.venv\Scripts\python -m uvicorn app.servidor:app --port 8019

# 2. tela
cd C:\Users\KAUA\Documents\Projetos\assinaturas-br\frontend
$env:NUCLEO_BACKEND = "http://127.0.0.1:8019"
npm run dev        # abra http://127.0.0.1:5180
```
`npm run app` testa as telas no navegador, com bancos temporários, e refaz os prints de `design/prints-app/`.

## Créditos e licença
- O Núcleo é **derivado do Adianti Framework** (Adianti Solutions Ltd.). Licença de origem em [`LICENSE-ORIGEM`](LICENSE-ORIGEM); cada arquivo portado traz o aviso. O Núcleo vive dentro deste projeto e não é distribuído como ferramenta separada.
- Infraestrutura inspirada no [fastapi-async-sqlmodel-starter](https://github.com/joaoflaviosantos/fastapi-async-sqlmodel-starter) de João Flávio (MIT).

Erik Zilli · 2026
