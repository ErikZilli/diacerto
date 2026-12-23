# Revisão de segurança: API REST

- Data: 2026-12-23. Revisor: Lupa (jet-revisor). Base: commit `b7ef731`, em uma cópia fora do repositório.
- Intenção do código revisado: outro sistema troca login e senha por um código de acesso com prazo e faz só o que a pessoa pode, sem passar pela sessão do navegador.
- Escopo: rota `/rest` (`nucleo/engine/rest.py`), `ApplicationAuthenticationRestService`, `SystemRestTokenService`, `create_token` e `from_token`, `AdiantiRecordService`, `RecordServiceExample`, limite de pedidos e migração `permission/0008`.
- Fora: o que entrou depois do `b7ef731`, HTTPS, proxy e servidor com vários processos.
- Caminhos relativos a `backend/`.

## Resumo

| Severidade | Quantidade |
|---|---|
| Crítico | 0 |
| Alto | 0 |
| Médio | 3 |
| Baixo | 5 |

- **Segurança:** não consegui entrar sem senha, usar código vencido ou revogado, pular o segundo fator nem chamar o que a pessoa não pode. Os três médios estão no cadastro por REST, e não no código de acesso. Corrigir antes de criar serviços a partir do exemplo.
- **Conformidade:** a seção REST de `docs/framework/mapa-de-classes.md` e o README foram cumpridos, menos em dois pontos: o `POST` também altera (item 2), e o código volta a valer se a conta for reativada (item 7).
- **Pior problema:** quem não tem o papel exigido para apagar apaga do mesmo jeito, usando um filtro (item 1).

**Como foi provado:** "Reproduzido" quer dizer que executei, pela rota `/rest`, em SQLite e PostgreSQL temporários. "Por leitura" quer dizer que não executei. Os testes do projeto para o REST (`test_app_rest.py`, `test_rest.py` e `test_service.py`) passaram. Não rodei a suíte inteira nem abri um servidor de verdade.

## Médio

### 1. Restringir `delete` a um papel não impede apagar por filtro
- **Onde:** `nucleo/service/adianti_record_service.py:77` (`delete_all`) e `:91` (`handle`).
- **O que acontece:** o mesmo `DELETE` vira `delete` quando tem `id` e `delete_all` quando tem filtro. São permissões separadas, e uma não exige a outra.
- **Reproduzido nos dois bancos:** com `delete` restrito a um papel que Ana não tem, `DELETE ...&id=3` deu 403. `DELETE ...&filters=[["id","=",3]]` apagou a unidade. A leitura tem o mesmo furo: `load` restrito deu 403, e `load_all` mostrou tudo.
- **Impacto:** o administrador acha que fechou a exclusão, e ela continua aberta, inclusive para vários registros de uma vez.
- **Condição:** a pessoa tem o programa, e só `delete` (ou só `load`) foi restrito.
- **Correção:**
  1. Marcar `delete_all` com `@exige_permissao_de("delete")`, e `load_all` e `count_all` com a de `load`. A marca já existe.
  2. Em `handle`, conferir também as permissões exigidas pelo método escolhido. Hoje ele só confere o nome do método, então a marca sozinha não vale por esse caminho.
  3. Teste com papel, por `id` e por filtro.

### 2. `POST` com `id` altera o registro que existe, ou cria com o código escolhido
- **Onde:** `nucleo/service/adianti_record_service.py:53` (`store`).
- **Reproduzido:**
  - `POST` com `{"id": 1, "name": "Trocada"}` mudou o nome da unidade 1, nos dois bancos. O README diz que `POST` cria e `PUT` altera.
  - `POST` com um `id` livre criou a unidade com esse código. No PostgreSQL, a criação seguinte falhou com 409, porque a numeração do banco chegou ao mesmo número.
  - No SQLite, com `id` 9223372036854775807, a criação seguinte deu erro 500. Esse é o maior número possível, então a tabela não aceita mais registros até alguém consertar a numeração no banco.
- **Impacto:** quem pode criar consegue parar a criação para todos. Também fura a regra de que um código nunca se repete: dá para recriar o de algo excluído e herdar o que ainda aponta para ele.
- **Condição:** ter o programa e poder chamar `store`.
- **Correção:**
  1. Em `store`, com `id`, exigir que o registro exista (`_achar`) e responder 404 se não existir.
  2. Em `handle`, recusar `POST` com `id`, com 400.
  3. Teste: `POST` com `id` novo e com `id` existente não grava nada.

### 3. Apagar por filtro não deixa registro e não passa pelas regras do modelo
- **Onde:** `nucleo/service/adianti_record_service.py:77`.
- **O que acontece:** `delete_all` manda um `DELETE` direto ao banco. O `delete` do modelo, que grava o log de alterações e aplica as regras dele, não roda.
- **Reproduzido nos dois bancos:** a unidade apagada por `id` ficou como "deleted" no log de alterações. A apagada por filtro não deixou nada.
- **Impacto:** exclusão em massa sem saber quem fez nem o que havia. Por leitura, fica pior em um serviço novo copiado do exemplo: com `SystemUser`, pularia a regra que impede ficar sem administrador e a limpeza da Comunicação.
- **Correção:**
  1. Carregar os registros do filtro e chamar `delete()` em cada um, na mesma transação, com um máximo por pedido.
  2. Teste: o log de alterações tem uma linha por registro apagado.

## Baixo

### 4. Pedido recusado não aparece no log de requisições
- **Onde:** `nucleo/engine/rest.py:126`.
- **O que acontece:** o registro só é feito quando o método termina bem. Nas telas, o erro também é registrado.
- **Reproduzido:** com o log ligado, um 409, um 403, um código inválido e uma senha errada não deixaram linha. Só o pedido certo ficou.
- **Impacto:** quem estiver testando códigos ou permissões não aparece. O bloqueio por tentativas continua no log de segurança.
- **Correção:** registrar também no `except`, com o código HTTP da resposta.

### 5. Entrar pelo REST não gera o aviso de acesso
- **Onde:** `app/service/auth/ApplicationAuthenticationService.py:319` (`create_token`).
- **Reproduzido:** com `notification_login = "1"`, entrar pela tela pôs o aviso por e-mail na fila e uma linha no log de acesso. Criar um código não fez nenhum dos dois. Ficou só `token_created` no log de segurança.
- **Impacto:** quem roubou a senha usa o REST e a pessoa não é avisada.
- **Correção:** pôr o mesmo aviso na fila ao criar o código.

### 6. Pedidos malformados viram erro 500
- **Onde:** `nucleo/service/adianti_record_service.py` (`_filtros`, `_filtro`) e `nucleo/engine/rest.py:181`.
- **Reproduzido:** filtro com 5.000 colchetes abertos, nos dois bancos; 1.500 filtros de uma vez, no SQLite; lista com 70 mil valores em `in`, nos dois; `like` em coluna de número, no PostgreSQL. No SQLite, `offset` enorme respondeu 409, que significa outra coisa.
- **Impacto:** não vaza detalhe, mas cada um grava um erro completo no registro do servidor, e quem integra não sabe o que corrigir.
- **Correção:** limitar a quantidade de filtros (por exemplo 50) e de valores por lista (1.000), limitar `offset`, tratar `RecursionError` junto com `ValueError` e responder 400.

### 7. O código volta a valer quando a mudança é desfeita
- **Onde:** `app/service/auth/ApplicationAuthenticationService.py:350` (`from_token`).
- **Reproduzido:** desativar a pessoa derrubou o código (401). Reativar fez o mesmo código voltar (200). Ligar e desligar o segundo fator teve o mesmo efeito.
- **Impacto:** pequeno, porque o código vale 3 horas. Mas quem desativa uma conta por suspeita espera que os códigos morram ali. Trocar a senha mata de vez.
- **Correção:** apagar os códigos da pessoa ao desativar e ao mudar o segundo fator. Em `from_token`, apagar o que for recusado por esses motivos.

### 8. O exemplo dá todas as unidades a quem recebe o programa
- **Onde:** `app/service/rest/RecordServiceExample.py`.
- **O que acontece:** a tela de unidades é de administração. O serviço mexe nas mesmas unidades, mas só conta como administração se o grupo de administradores também o tiver e ele não estiver no grupo padrão.
- **Reproduzido:** com o programa dado ao grupo "Usuários", Ana altera qualquer unidade. A gestora, que recebe 403 na tela de unidades e no serviço, entrou na conta de Ana e trocou o nome da unidade 2, da qual não é gestora.
- **Condição:** o administrador deu o programa a um grupo comum. De fábrica, ninguém tem.
- **Correção:** avisar no exemplo e no README que ele é de administração. Trocar por um modelo sem esse alcance, ou deixar o exemplo só leitura.

## Observações, sem contar como achado

- O serviço não separa unidade sozinho. O código guarda a unidade e ela vale na sessão, mas quem filtra é o modelo (`PREFILTERS`). Um serviço novo sem isso mostra os dados de todas. Vale uma linha no exemplo.
- O administrador não tem tela para ver ou cancelar códigos de alguém. Hoje precisa trocar a senha da pessoa.
- Quem tem o programa também chama o serviço pelo `/engine`, com a sessão do navegador. A permissão e a proteção contra outros sites são as mesmas.
- A senha e o código passam em texto se o servidor não estiver atrás de HTTPS. O README mostra o exemplo local em `http`; vale dizer que, publicado, só com `https`.

## O que está certo

**Testado agora**
- **Segundo fator:** o mesmo código não entra duas vezes. Depois de quatro erros seguidos, 429.
- **Limite por pessoa:** com teto de 10, 40 pedidos ao mesmo tempo tiveram 10 respostas certas.
- **Máximo de códigos:** cinco criados ao mesmo tempo, com teto de 3, deixaram 3 valendo.
- **Injeção:** `(SELECT ...)` e `NOESC:` viraram texto vazio. Direção de ordenação com SQL foi ignorada. Coluna fora de `ATTRIBUTES` não filtra, não ordena e não grava.
- **GET só lê:** dos métodos do serviço, só `load`, `load_all` e `count_all` abrem por `GET`.
- **Métodos expostos:** na entrada, só `get_token`, `revoke_token` e `revoke_all_tokens`.

**Testado pelos testes do projeto, que rodei nos dois bancos**
- O banco guarda só o hash, e o hash não serve como código. Vencido não entra e é apagado.
- Trocar a senha, ligar o segundo fator, desativar, excluir ou tirar da unidade derruba o código no pedido seguinte.
- Revogar um não derruba os outros, e revogar todos não atinge outra pessoa.
- Senha no endereço ou por `GET` é recusada. Senha errada conta nas mesmas tentativas da tela.
- Unidade alheia: 403. Mais de uma unidade sem dizer qual: 400. Termos por aceitar: 403.
- Tela, modelo e classe inexistente não rodam. Quem não pode recebe a mesma resposta para o que existe e o que não existe.
- O log de requisições não guarda senha nem código. O REST não derruba a sessão do navegador e não usa cookie.
- Limite por endereço vale também sem código. `enabled = "0"` fecha tudo.

**Por leitura**
- O código tem 32 bytes sorteados por `secrets`, o que não dá para adivinhar. O hash simples (SHA-256) basta para um valor assim.
- No IPv6 o limite conta por bloco `/64`, e a lista de endereços na memória é limpa a cada minuto.
- A migração `0008` tem `UNIQUE` no hash, índice por pessoa e ligação com `system_users`. Excluir a pessoa apaga os códigos antes.

## Ordem sugerida

1. Itens 1 e 3 juntos, porque os dois são o `delete_all`.
2. Item 2.
3. Itens 7 e 5, que tratam de conta comprometida.
4. Itens 4, 6 e 8.
