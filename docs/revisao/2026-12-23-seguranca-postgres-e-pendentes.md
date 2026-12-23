# Revisão de segurança: demonstração em PostgreSQL, commits pendentes e correções

- Data: 2026-12-23. Revisor: Lupa (jet-revisor). Base: commit `f46f6cf`, em uma cópia fora do repositório.
- Intenção do código revisado: abrir a demonstração em PostgreSQL sem expor nada além deste computador, e fechar os achados das revisões anteriores.
- Escopo: (a) `rodar-template.ps1 -Postgres` e `backend/demonstracao/`; (b) os commits entre `da58325` e `f507759` que ficaram fora da última revisão; (c) o `78fa927` e a trava de código do `a064a10`.
- Fora: o que entrou depois do `f46f6cf` e as mudanças ainda sem commit. O `TAccordion` (`f46f6cf`) só foi lido.
- Caminhos relativos a `backend/`, menos `rodar-template.ps1` e `README.md`, que estão na raiz.

## Resumo

| Severidade | Quantidade |
|---|---|
| Crítico | 0 |
| Alto | 0 |
| Médio | 4 |
| Baixo | 1 |

- **Segurança:** o PostgreSQL da demonstração está fechado para fora e pede senha. As correções do `78fa927` e a trava do `a064a10` funcionam. Os itens 1, 2 e 4 são do template e valem antes de usar com gente de verdade.
- **Conformidade:** o README diz que, fechando a janela no X, o banco continua ligado. Acontece o contrário: ele cai, e a próxima abertura falha (item 3). A separação das unidades (`docs/framework/mapa-de-classes.md`, "A Comunicação separa as unidades") deixa de valer para documento herdado por administrador (item 1).
- **Pior problema:** excluir uma pessoa pode mostrar os documentos dela a outra unidade (item 1).

**Como foi provado:** "Reproduzido" quer dizer que executei. As telas foram atacadas em SQLite e PostgreSQL temporários. Para a demonstração, rodei o `rodar-template.ps1` inteiro na cópia, com outras portas, e encerrei só o que abri. A demonstração que já estava aberta não foi tocada. "Por leitura" quer dizer que não executei. Rodei 13 arquivos de teste das áreas mexidas, nos dois bancos quando usam banco, e todos passaram. Não rodei a suíte inteira nem testei no navegador.

## Médio

### 1. Excluir uma pessoa abre os documentos dela para outras unidades
- **Onde:** `app/model/communication/saida.py:104` (`_documentos`) e `:70` (`_herdeiro`), com `app/model/communication/alcance.py` (`se_alcancam`).
- **O que acontece:** os documentos passam para quem exclui, e os compartilhamentos continuam. O acesso é conferido entre o dono e o leitor. Se o novo dono é administrador, ele alcança todos, e o compartilhamento com um grupo passa a valer em todas as unidades.
- **Reproduzido nos dois bancos:** Bia, da unidade 1, compartilhou "Salarios" com o grupo "Usuários". Caio, da unidade 2, recebia 404. O administrador excluiu Bia, e Caio passou a ver o documento em "Compartilhados comigo" e a ler o texto.
- **Impacto:** vazamento entre unidades, sem aviso para quem excluiu. "Usuários" é o grupo comum, então atinge quase todo mundo.
- **Condição:** documento ou pasta compartilhado com um grupo que existe em mais de uma unidade, e exclusão feita por administrador. Por leitura, vale também para quem recebeu o documento direto e depois saiu da unidade: o acesso cortado volta.
- **Correção:**
  1. Ao herdar, trocar cada compartilhamento com grupo pelas pessoas que tinham acesso naquele momento, e apagar os que já estavam cortados. Mais simples: apagar todos, e o herdeiro compartilha de novo.
  2. Fazer o mesmo com pastas.
  3. Teste: Caio continua com 404 depois da exclusão, e Ana, da unidade 1, segue o que for decidido.

### 2. Uma marca com muitos atributos prende o processador
- **Onde:** `nucleo/util/html_seguro.py:86` (`_pesado`). Vale para todo campo de texto rico, como mensagem e página.
- **O que acontece:** a correção limitou marcas, `&` e formatação repetida, mas não os atributos de uma marca só. O tempo cresce com o quadrado da quantidade deles.
- **Reproduzido:** `<p aaaa aaab aaac ...>oi</p>`:

| Atributos | Tamanho | Tempo de uma limpeza |
|---|---|---|
| 50.000 | 250 KB | 0,6 s |
| 100.000 | 500 KB | 3,2 s |
| 197.000 | 985 KB | 12,6 s |

- Pela rede, na demonstração, uma mensagem assim levou 24 segundos, e foi aceita.
- **Impacto:** cada sessão aberta ocupa um núcleo do processador, e a mesma pessoa pode abrir várias. O estrago tem limite: os pedidos da mesma sessão fazem fila, a memória não sobe e o resto do sistema continuou respondendo em até 0,2 segundo. O texto é gravado já limpo, então abrir a mensagem é rápido.
- **O caso antigo está corrigido:** `<b title=i>` sem fechar, com 1.600 e com 9.000 marcas, leva até 0,01 segundo e não gasta memória.
- **Correção:**
  1. Em `_pesado`, contar os atributos por marca e mandar para `_so_o_texto` acima de um teto, por exemplo 100. Nenhuma marca permitida usa nem perto disso.
  2. Contar também quando a marca não fecha ou tem aspas soltas.
  3. Teste de tempo com 197.000 atributos.

### 3. Fechar a janela no X derruba o PostgreSQL, e a próxima abertura falha
- **Onde:** `demonstracao/postgres.py:34` (`get_server`), `rodar-template.ps1:91` e `README.md:113`.
- **O que acontece:** o PostgreSQL está preso à mesma janela. No X ele é cortado no meio e deixa o `postmaster.pid` para trás. Na volta, ele confere todos os arquivos antes de abrir e espera até 30 segundos pelo próprio `postgres/log`, que está em uso. O `pgserver` desiste em 10 segundos.
- **Reproduzido duas vezes:** depois do X, nenhum processo do banco ficou vivo. A abertura seguinte terminou em "Erro: Não deu certo: Preparando os bancos", aos 37 segundos. A outra, logo depois, abriu normalmente. Com `Ctrl+C` tudo desliga certo e reabre sem erro.
- **Impacto:** quem fecha no X acha que a demonstração quebrou. O que já estava gravado continuou lá. Não sobra nada ligado, o que é bom para a segurança.
- **Correção:**
  1. Deixar o registro do banco fora da pasta de dados. É o que evita a espera de 30 segundos.
  2. Esperar mais que 10 segundos quando houver `postmaster.pid` velho. O `pgserver` não tem essa opção: chamar `pg_ctl` direto, com `-w -t 90`, também resolve o item anterior.
  3. Se a ideia é o banco sobreviver ao X, abrir o processo separado da janela. Se não é, corrigir o README e o comentário do script.
  4. Teste: matar o banco, abrir de novo e conferir que entra de primeira.

### 4. O texto da mensagem não tem limite próprio e é copiado para cada destinatário
- **Onde:** `app/control/communication/messages/SystemMessageForm.py` (`on_send`) e `app/model/communication/cota.py:79`.
- **O que acontece:** a cota não conta o texto, por decisão registrada. O limite é o do editor, 1 MB, e cada destinatário ganha uma cópia inteira.
- **Reproduzido nos dois bancos:** um envio de 990 KB para 50 pessoas gravou 49,5 MB em meio segundo.
- **Impacto:** no limite de 30 mensagens por hora, uma pessoa comum grava cerca de 1,5 GB por hora no banco. É o mesmo problema do chamado, que já foi corrigido com 50 KB.
- **Correção:** limitar o texto da mensagem, por exemplo a 50 KB como no chamado. Isso não muda a decisão: quem encheu a cota continua podendo escrever.

## Baixo

### 5. Envios ao mesmo tempo passam da cota no PostgreSQL
- **Onde:** `app/model/communication/cota.py:79` (`conferir_cota`).
- **O que acontece:** cada envio soma o espaço usado antes de os outros gravarem. A trava que existe em `_na_ultima_hora` não é usada aqui.
- **Reproduzido:** com cota de 1 MB e seis sessões da mesma pessoa mandando 700 KB juntas, o PostgreSQL gravou cinco arquivos. O SQLite gravou um.
- **Impacto:** pequeno. A pessoa passa da cota uma vez, pelo tanto que mandar junto, e depois fica barrada.
- **Correção:** pegar a mesma trava por pessoa antes de somar.

## Observações, sem contar como achado

- O sistema usa o usuário `postgres`, que manda em tudo no banco. Na demonstração serve. Em produção, criar um usuário só com o necessário e dizer isso no README.
- A senha do banco fica em `postgres-senha.txt`. É necessária para reabrir. O arquivo tem as mesmas permissões da pasta do projeto, então outro usuário do Windows com acesso a ela consegue ler.
- O pacote `pgserver` vem sem a base de fusos e escreve um aviso no `postgres/log` a cada conexão. O arquivo cresce sem limite, devagar.
- A gestora que exclui alguém recebe os documentos particulares da pessoa. Está documentado, mas vale avisar na confirmação da exclusão.

## O que está certo

**Testado agora: a demonstração em PostgreSQL (a)**
- Banco, servidor e tela escutam só em `127.0.0.1`. Pelo endereço deste computador na rede local, nenhuma das três portas respondeu.
- O banco recusou entrada sem senha, com senha vazia e com senha errada. A regra é `scram-sha-256` em todas as linhas, inclusive replicação.
- A senha do banco é sorteada com 24 bytes e só está em `postgres-senha.txt`. A do admin não ficou em nenhum arquivo da pasta, nem nos dados do banco.
- `Ctrl+C` desligou tela, servidor e banco, e não sobrou `postmaster.pid`.

**Testado agora: os commits pendentes (b)**
- **Conta de outra pessoa:** Bia virou administradora com a gestora dentro da conta, e a sessão caiu (401). Tirar a gestão também derruba.
- **Grupo fora da lista:** a gestora não troca mais a senha de quem tem o grupo "Financeiro".
- **Logs:** assunto e texto da mensagem não aparecem no log de requisições, nem em "Dados do banco" com os três bancos em um só. Nome de tabela com esquema ou em maiúsculas é recusado.
- **Nomes de segredo:** os sete da revisão anterior agora são escondidos.
- **Senha própria:** trocar senha ou e-mail de outra pessoa sem ela, ou com ela errada, é recusado, inclusive apagando o e-mail ou disfarçando o código. Sem mudar nenhum dos dois, não pede.
- **Resposta:** conversa alheia, mensagem que a própria pessoa mandou e pedido sem conversa não liberam gente de outra unidade.
- **Download:** o link que respondia 200 passou a 404 assim que o compartilhamento foi retirado.

**Testado agora: as correções (c)**
- **Chamados:** 5 aceitos de 12 seguidos, e 5 de 10 mandados ao mesmo tempo, nos dois bancos. Texto acima de 50 KB é recusado.
- **`has_support_form = "0"`:** abrir e enviar dão 403.
- **`--no-proxy-headers`:** trocando `X-Forwarded-For` a cada pedido, o bloqueio de senha funcionou.
- **`get_programs`, `is_available` e `get_support_mail`:** 403 pelo navegador. Nas telas do template, só essas três são recusadas pela regra nova.

**Testado pelos testes do projeto, que rodei**
- **Trava de código (`a064a10`):** seis gravações simultâneas no PostgreSQL, sem código repetido.
- Migrações, numeração depois de exclusão, e-mail único, cota, limite por hora, separação de unidades e limpeza de HTML.

**Por leitura**
- A trava de código vale até o fim da transação e é por tabela. Duas transações que gravem em tabelas diferentes, em ordem trocada, podem se esperar, e o PostgreSQL cancela uma delas. Não encontrei esse caso no template.
- `-Novo` agora desliga o banco antes de apagar a pasta, e só apaga a lista do que a demonstração cria.

## Ordem sugerida

1. Item 1, que é vazamento entre unidades.
2. Item 3, antes de mostrar a demonstração com `-Postgres`. Até lá, encerrar com `Ctrl+C`.
3. Itens 2 e 4, que são limites pequenos.
4. Item 5, junto com o 4.
