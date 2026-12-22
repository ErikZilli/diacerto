# Revisão de segurança: ferramentas do servidor e páginas públicas

- Data: 2026-12-22. Revisor: Lupa (jet-revisor). Base: commit `efad888`, em uma cópia fora do repositório. O código das telas é o do `3d9645b`.
- Intenção do código revisado: só o administrador vê o servidor por dentro, nada grava e nenhum segredo aparece. A página pública não entrega nada a quem não entrou.
- Escopo: `SystemInformationView`, `SystemDataBrowser`, `SystemFilesDiff`, os serviços delas, o resto do `3d9645b` e as páginas públicas que existem nesse commit: `PublicView`, `SystemInvalidAccessView`, `SystemConcurrentAccessView`, cadastro e as três de senha.
- Fora: o que entrar depois do `efad888`. O `cfd764f` (link de senha no SQLite) e as mudanças sem commit não foram revisados. Página pública nova precisa de outra passada.
- Caminhos relativos a `backend/`.

## Resumo

| Severidade | Quantidade |
|---|---|
| Crítico | 0 |
| Alto | 0 |
| Médio | 2 |
| Baixo | 2 |

- **Segurança:** quem não é administrador não abriu nenhuma das três telas. Nenhuma lê arquivo escolhido por quem pede. As senhas, os links de senha e os cookies de teste não apareceram. Corrigir o item 1 antes de ligar aqui o banco de outro sistema.
- **Conformidade:** as quatro regras do mapa de classes (`docs/framework/mapa-de-classes.md:623-626`) foram cumpridas para as tabelas do template. O item 2 bate de frente com a regra de documentos e pede decisão.
- **Pior problema:** a lista de nomes que esconde segredo não conhece `chave_api`, `private_key` e parecidos (item 1).

**Como foi provado:** "Reproduzido" quer dizer que ataquei as telas pela rede, em SQLite e PostgreSQL temporários, com o mesmo resultado. "Por leitura" quer dizer que não executei. Os testes do projeto para as telas do servidor e da entrada passaram nos dois bancos. Não rodei a suíte inteira nem testei no navegador.

## Médio

### 1. "Dados do banco" mostra segredo com nome fora da lista
- **Onde:** `nucleo/core/sigilo.py:7-13`, usada em `app/control/admin/SystemDataBrowser.py:74`.
- **O que acontece:** a tela esconde a coluna pelo nome. A lista cobre `senha`, `token`, `secret` e `api_key`, mas não cobre `chave_api`, `chave_privada`, `private_key`, `access_key`, `rest_key`, `encryption_key`, `webhook_url`, `connection_string` nem `hash`.
- **Reproduzido:** criei uma tabela com `chave_api`, `private_key` e `rest_key`. Os três valores apareceram inteiros.
- **Impacto:** a tela mostra toda tabela de todo banco configurado, inclusive as do sistema feito em cima do template. A chave de um serviço de pagamento, por exemplo, ficaria visível, pesquisável e em qualquer print da tela. Por leitura, o log de SQL usa a mesma lista (`nucleo/database/tsql_statement.py:79`) e gravaria o valor.
- **Condição:** existir uma coluna assim. Nas tabelas do template não achei nenhuma.
- **Correção:**
  1. Incluir na lista `chave`, `private`, `key` como palavra inteira, `hash`, `salt`, `seed`, `webhook`, `dsn` e `connection_string`. Antes, conferir o que mais passa a ser escondido, como `primarykey` no log de alterações.
  2. Aproveitar o `get_secret_columns` que os modelos já têm, para cada tabela dizer o que é segredo sem depender do nome.
  3. Mais seguro: a tela mostra só os bancos e tabelas de uma lista na configuração.

### 2. O administrador lê mensagens e documentos particulares, sem deixar registro
- **Onde:** `app/control/admin/SystemDataBrowser.py:41-45` e `:94-95`.
- **O que acontece:** a tela inclui as tabelas de mensagens e de documentos. As telas de Comunicação só deixam ler quem é dono ou recebeu acesso.
- **Reproduzido:** o administrador abriu uma mensagem que uma pessoa mandou, da qual ele não participava, com assunto e texto. O log de segurança continuou vazio depois disso. O log de requisições registraria, mas vem desligado.
- **Impacto:** quem usa não sabe que a conversa pode ser lida, e ninguém consegue saber depois quem leu. A busca procura no texto inteiro de todas as mensagens.
- **Conformidade:** a regra "ler exige acesso" dos documentos não vale aqui. Falta decidir se é de propósito.
- **Correção:** esconder o conteúdo de `system_message`, `system_document`, `system_notification` e `system_mail_outbox`, mostrando só as colunas de controle. E gravar no log de segurança quem abriu qual tabela. Se for de propósito, escrever isso no mapa e nos termos de uso.

## Baixo

### 3. Um banco fora do ar derruba a tela "Dados do banco"
- **Onde:** `app/control/admin/SystemDataBrowser.py:41-45`.
- **O que acontece:** a tela lista as tabelas de todos os bancos ao abrir. Se um não responde, ela inteira falha.
- **Reproduzido:** com um quarto banco configurado e fora do ar, a tela deu 500. "Informações do servidor" continuou abrindo e mostrou "sem conexão". Nenhuma das duas mostrou endereço, usuário ou senha do banco.
- **Impacto:** a ferramenta some justo quando há problema.
- **Correção:** pular o banco que falhou, com um aviso, como `SystemInformationView.py:101-107` já faz.

### 4. Desligar a recuperação de senha não desliga os links já enviados
- **Onde:** `app/control/admin/SystemPasswordResetForm.py:41-45`, `app/service/auth/SystemPasswordService.py`, em `reset`.
- **Reproduzido:** pedi um link, mudei `reset_password` para `0` e usei o link. A senha foi trocada e entrei com a nova.
- **Impacto:** pequeno. O link vale uma hora e só uma vez. Mas quem desliga a opção por causa de um incidente, como um e-mail invadido, acha que fechou a porta.
- **Correção:** conferir a opção também em `reset` e na abertura da tela, com o mesmo aviso das outras duas páginas.

## O que está certo

**Testado agora**
- Acesso: sem entrar, 401 em todas as chamadas. Uma usuária comum que recebeu os três programas por engano foi recusada em 11 métodos, por link e por ação. Quem saiu do grupo de administradores perdeu o acesso no pedido seguinte.
- Segredos: usei o sistema com os logs de SQL, alterações e requisições ligados. Depois procurei 13 valores conhecidos em 690 páginas de todas as tabelas, sem o corte de 200 letras: senhas, senha do SMTP, senha digitada errada, links de senha, cookie de sessão, código contra CSRF e os hashes de senha. Nenhum desses apareceu. Um valor comum, usado como controle, foi achado.
- A única sobra dos 13 foi o hash da sessão. A tela o esconde em `system_users`, mas ele aparece nos logs, onde serve para ligar os registros. Ele não permite entrar: o cookie não sai dele. Não contei como achado.
- "Dados do banco": tabela e ordem inventadas, em lista ou com SQL dentro, recusadas. HTML guardado sai como texto.
- "Arquivos alterados": mostra só nome e situação. Não mostra conteúdo nem o caminho completo, e ignora caminho mandado no pedido.
- Páginas públicas: as de aviso não repetem texto vindo do link. A `PublicView` pede login de fábrica. Cadastro desligado recusa também a gravação.
- `application.toml`, `/docs` e `/openapi.json`: 404.

**Por leitura**
- "Informações do servidor" monta a página por uma lista do que pode aparecer, e não do que esconder.
- O painel SQL e o explorador de banco não têm classe nem programa. A migração `0004` tira o que já estava gravado.
- Se o registro de arquivos estiver estragado, a tela dá erro 500 sem detalhe (este eu reproduzi). Basta rodar `python -m app.arquivos` de novo.

**Limite que o código já declara:** "Arquivos alterados" serve para achar mudança esquecida, não invasão. Quem troca um arquivo troca o registro junto.

## Ordem sugerida
1. Item 1, antes de guardar chave de serviço em tabela.
2. Decidir o item 2.
3. Item 4, que é uma linha em dois lugares.
4. Item 3.
