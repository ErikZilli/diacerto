# Revisão de segurança: reteste do gestor de unidade e do que entrou depois do `efad888`

- Data: 2026-12-23. Revisor: Lupa (jet-revisor). Base: commit `da58325`, em uma cópia fora do repositório.
- Intenção do código revisado: o gestor só alcança quem é da unidade dele e não ganha acesso por outra pessoa. As correções novas fecham os achados das ferramentas do servidor e parte dos da Comunicação.
- Escopo: achados 1 a 4 de `2026-12-22-seguranca-telas.md` e os sete commits de código depois do `efad888`: `cfd764f`, `0dd2896`, `41374fc`, `a34fa86`, `4c63390`, `82ff761` e `da58325`.
- Fora: as mudanças ainda sem commit em `backend/` (código de usuário sem repetir, `numeracao.py`, migração `0005`). Estavam em andamento durante a revisão e precisam de outra passada.
- Caminhos relativos a `backend/`.

## Resumo

| Severidade | Quantidade |
|---|---|
| Crítico | 0 |
| Alto | 1 |
| Médio | 3 |
| Baixo | 2 |

- **Achados 1 a 4 das telas:** os ataques originais não funcionam mais. Sobraram dois caminhos laterais, os itens 2 e 4 abaixo.
- **Segurança:** corrigir o item 1 antes de abrir a Comunicação para usuários, e o item 2 antes de liberar o papel de gestor.
- **Conformidade:** as regras do gestor em `docs/framework/mapa-de-classes.md:608-610` foram cumpridas nas telas. O item 4 pede uma decisão sobre a regra.
- **Pior problema:** uma mensagem de 37 KB fez a limpeza de HTML ocupar 771 MB de memória (item 1).

**Como foi provado:** "Reproduzido" quer dizer que ataquei as telas pela rede, em SQLite e PostgreSQL temporários, com o mesmo resultado nos dois, salvo quando o item diz outra coisa. "Por leitura" quer dizer que não executei. Rodei dez arquivos de teste do projeto, os das áreas mexidas, nos dois bancos: só falharam os cinco testes do item 6. Não rodei a suíte inteira nem testei no navegador.

## Situação dos achados 1 a 4

| Achado | Situação | O que testei agora |
|---|---|---|
| 1. Tomar a conta de quem administra | Corrigido. Sobra o item 2 | Quem administra por grupo 1, outro grupo, programa direto ou papel: fora da lista e recusado em 8 ações (teste do projeto) |
| 2. Dar a si grupos e papéis | Corrigido. Sobra o item 4 | Mandei grupos, papéis, programas, unidades, gestão, unidade principal e `active` a mais, ao editar e ao criar: nada mudou. A cópia da própria gestora saiu sem grupo nem gestão |
| 3. Alcançar outra unidade | Corrigido | Administrador, pessoa da unidade 2 e pessoa nas duas unidades, com o código escrito de 9 formas (espaço, zero à esquerda, lista, SQL) em 7 ações: as três contas ficaram iguais |
| 4. Gestor de uma vira gestor de todas | Corrigido | Entrando pela unidade em que é só membro: lista e gravação recusadas, mesmo com `manager` no pedido |

## Alto

### 1. Uma mensagem pequena pode derrubar o servidor
- **Onde:** `nucleo/util/html_seguro.py:43-51`.
- **O que acontece:** o limite de 20.000 marcas e o de 100 níveis não seguram este caso. Marcas de formatação abertas e nunca fechadas (`<b title="1"><b title="2">...`) são repetidas pela limpeza dentro de cada parágrafo seguinte. O corte de 100 níveis só acontece depois, com tudo já na memória.
- **Medido, chamando a função direto:**

| Marcas `<b>` | Parágrafos | Entrada | Tempo | Pico de memória |
|---|---|---|---|---|
| 800 | 800 | 18 KB | 1,1 s | 206 MB |
| 800 | 1.600 | 25 KB | 2,3 s | 393 MB |
| 1.600 | 1.600 | 37 KB | 4,7 s | 771 MB |

- **Reproduzido pela rede:** uma usuária comum enviou a mensagem de 18 KB. Foi aceita, e o pedido levou 2,4 s, contra 0,03 s ou menos de uma mensagem normal.
- **Por conta, não executado:** o consumo acompanha marcas vezes parágrafos. O limite de 20.000 deixa passar 10.000 de cada, cerca de 39 vezes o último caso.
- **Impacto:** qualquer pessoa com acesso a mensagens pode deixar o servidor sem memória com um pedido só. Vale para todo campo com editor de texto.
- **Conformidade:** o commit `41374fc` diz que o HTML aninhado não prende mais o servidor. Isso vale para blocos (`<div>`), não para formatação.
- **Correção:**
  1. Antes de chamar `nh3.clean`, contar as marcas de formatação abertas ao mesmo tempo (`a`, `b`, `code`, `em`, `i`, `s`, `strike`, `strong`, `u`). A lista precisa incluir as que o leitor de HTML trata assim mesmo fora de `_TAGS`, como `font`, `big`, `small`, `tt` e `nobr`. Passou de 100, ficar só com o texto, como já se faz acima de `MARCAS`.
  2. Baixar `MARCAS` e limitar o tamanho do texto da mensagem.
  3. Teste com 800 por 800 e um teto de tempo.

## Médio

### 2. Quem está na conta de outra pessoa ganha o que ela ganhar
- **Onde:** `app/service/auth/ApplicationAuthenticationService.py:344-350` e `:390-396`.
- **O que acontece:** o alcance do gestor só é conferido ao entrar na conta. Depois, a sessão recarrega as permissões da pessoa sozinha. A única conferência sobre quem abriu é se está ativo e com a mesma senha.
- **Reproduzido:**
  - A gestora entrou como Bia, uma usuária comum, e o cadastro de usuários deu 403. Um administrador pôs a Bia no grupo 1. No pedido seguinte a gestora abriu o cadastro e se colocou no grupo 1.
  - A gestora entrou como Bia e perdeu todos os acessos dela, inclusive a gestão. Continuou usando a conta da Bia.
- **Impacto:** o gestor vira administrador do sistema inteiro. Também não basta tirar a gestão de alguém para tirar essa pessoa das contas dos outros.
- **Condição:** a promoção ou a retirada acontecer com a sessão aberta, que dura até 12 horas. O log guarda quem abriu a conta.
- **Correção:** a cada pedido, conferir de novo se quem abriu ainda pode entrar naquela conta. Para o gestor, isso é `SystemUnitManagerService.check` com os dados de quem abriu, e não os da sessão. Para o administrador, se ainda tem `SystemUserList`. Se não puder, encerrar a sessão. Um teste para cada um dos dois casos acima.

### 3. "Dados do banco" ainda mostra mensagem particular
- **Onde:** `app/control/admin/SystemDataBrowser.py:40` e `:88`, `app/service/log/SystemRequestLogService.py:63`, `app/service/log/SystemSqlLogService.py:21` e `:38`.
- **O que acontece:** a tela esconde o conteúdo pelo nome do banco, `communication`. O mesmo texto aparece por outros caminhos.
- **Reproduzido, três caminhos:**
  - **Banco único:** com os três nomes apontando para o mesmo banco, `communication.system_message` ficou protegida, mas `permission.system_message` e `log.system_message` mostraram o texto. `app/database/migracoes.py:44` diz que esse arranjo é aceito no PostgreSQL.
  - **Log de requisições ligado:** o corpo da mensagem enviada aparece em `log.system_request_log`.
  - **Log de SQL ligado no banco de Comunicação:** o texto aparece em `log.system_sql_log`.
- **Impacto:** a tela promete que o conteúdo é particular, e não é nesses casos. A abertura da tabela fica registrada, mas com o nome da tabela de log.
- **Condição:** banco único, ou um dos dois logs ligado. De fábrica, os bancos são separados e os logs vêm desligados.
- **Correção:**
  1. Decidir pelo nome da tabela, e não do banco: esconder toda tabela que as migrações de `communication` criam, em qualquer banco.
  2. Nos dois logs, trocar por `[REDACTED]` o texto de mensagens, documentos e avisos, como já é feito com `system_mail_outbox`.

### 4. Gestor usa grupo que não pode dar, pela conta de quem tem
- **Onde:** `app/service/auth/SystemUnitManagerService.py:57-70`.
- **O que acontece:** o alcance só exclui quem administra. Um grupo fora de `allowed_unit_groups`, como "Financeiro", não impede o gestor de trocar a senha da pessoa ou entrar como ela.
- **Reproduzido:** com `allowed_unit_groups` vazio, a gestora trocou a senha de uma colega do grupo "Financeiro" e entrou com a conta dela.
- **Impacto:** a lista de grupos permitidos limita o que o gestor dá, mas não o que ele alcança. Pesa mais quando um sistema tiver telas de cobrança e Pix.
- **Conformidade:** falta decidir. O mapa só exclui quem administra, então o código segue a regra escrita.
- **Correção:** se não for de propósito, recusar senha, e-mail, login e personificação quando a pessoa tiver grupo, papel ou programa direto que o gestor não possa dar nem tenha. Ver, ativar e desativar podem continuar. Se for de propósito, escrever no mapa e no comentário de `application.toml`.

## Baixo

### 5. Nome de segredo escrito junto ainda passa
- **Onde:** `nucleo/core/sigilo.py:7-15`.
- **Testado na função:** `rest_key` e `chave_api` agora são escondidos. `accesskey`, `restkey`, `encryptionkey`, `chaveapi`, `bearer`, `pfx` e `certificado` não são.
- **Impacto:** uma coluna com esse nome aparece em "Dados do banco" e no log de SQL. Nas tabelas do template não achei nenhuma.
- **Correção:** incluir `(access|rest|encryption|signing|master)_?key`, `chave_?(api|privada|secreta)`, `bearer`, `pfx` e `certificado`. Para o que é de cada sistema, declarar as colunas secretas no próprio modelo, com o `get_secret_columns` que já existe.

### 6. Cinco testes falham no último commit
- **Onde:** `nucleo/util/html_seguro.py:91`, `tests/test_app_revisao_comunicacao.py:56-59`.
- **Reproduzido:** os cinco casos de `test_imagem_de_outro_site_vira_link` falham, também rodando sozinhos. Não dependem de banco.
- **O que acontece:** o link que troca a imagem sai sem `rel="noopener noreferrer"`. Ao limpar de novo, o `nh3` acrescenta, e o resultado muda.
- **Impacto:** a suíte fica vermelha e pode esconder uma falha de verdade. Não há risco na tela: o front põe o `rel` nos links para outro site.
- **Correção:** escrever o `rel` já em `_imagem`.

## O que está certo

**Testado agora**
- Imagem de outro site vira link em sete formas de escrever o endereço, inclusive `//`, `\\`, `/\` e quebra de linha no meio. Aspas e marcas no texto da imagem saem escapadas.
- HTML com mais de 20.000 marcas vira só texto, sem script. Blocos `<div>` muito aninhados: 19.000 em 0,85 s.
- Imagem apontando para o próprio sistema não desconecta ninguém: `on_logout` por link dá 403.
- "Dados do banco" com bancos separados: a tabela de mensagens não mostra o texto.
- Gestora levou 403 em cadastro e lista de usuários, cadastro de grupos, Preferências e "Dados do banco".

**Testado pelos testes do projeto, que rodei**
- Recuperação desligada: o link já enviado não abre nem troca a senha, e não volta a valer quando a opção é religada.
- Banco fora do ar: a tela mostra aviso, sem endereço nem usuário do banco.
- `IDPOLICY` desconhecida dá erro.

**Por leitura**
- O registro de "Tabela aberta" é gravado antes da leitura: sem registro, ninguém vê os dados.
- O pedido de link de senha em duas transações não muda a resposta nem o tempo para quem pede.
- Todos os modelos do template dizem a própria `IDPOLICY`, então a troca do padrão não muda nenhum deles.

**Ainda aberto neste commit:** o achado 1 da Comunicação, pessoa nova que herda o código de quem saiu. `SystemUser` segue com `IDPOLICY = "max"` (`app/model/admin/SystemUser.py:42`). A correção parece estar nas mudanças sem commit.

## Ordem sugerida
1. Item 1.
2. Item 2.
3. Item 6, que é uma linha e deixa a suíte verde.
4. Item 3.
5. Decidir o item 4 antes das telas de cobrança.
6. Item 5.
