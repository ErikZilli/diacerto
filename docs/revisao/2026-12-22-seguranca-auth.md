# Revisão de segurança: autenticação do template

- Data: 2026-12-22. Revisor: Lupa (jet-revisor). Base: commit `0c47b48`, em uma cópia fora do repositório, porque o código estava sendo mexido durante a revisão. Repeti os itens 1 a 6 no `1e04333`, com o mesmo resultado.
- Intenção do código revisado: entrar em etapas sem a senha voltar ao navegador, com bloqueio por tentativas, segundo fator, recuperação por link e logs sem segredo.
- Escopo: `app/service/auth/`, `nucleo/core/assinatura.py`, o CSRF em `nucleo/engine/app.py` e os logs em `app/service/log/`. Segui o dado até `app/model/admin/SystemUser.py`, `app/lib/util/`, `nucleo/registry/tsession.py` e `nucleo/database/tsql_statement.py`.
- Caminhos relativos a `backend/`.

## Resumo

| Severidade | Quantidade |
|---|---|
| Crítico | 0 |
| Alto | 1 |
| Médio | 4 |
| Baixo | 8 |

- **Segurança:** a base é boa. Não achei como entrar sem a senha nem pular etapa. Corrigir o item 1 antes de publicar, e o item 2 antes de ligar o log de SQL.
- **Conformidade:** quase toda. Divergem do que o código ou a documentação dizem os itens 1, 2, 7 e 9.
- **Pior problema:** uma pessoa de fora, em um endereço só, bloqueia o login de qualquer usuário (item 1).

**Como foi provado:** "Reproduzido" quer dizer que rodei um script contra o código real, com SQLite temporário fora do repositório. As telas de login ainda não existem, então usei páginas mínimas que só chamam os serviços. "Por leitura" quer dizer que não executei. Rodei também os testes de entrada (SQLite e PostgreSQL), logs, sessão e assinatura do projeto, e todos passaram. Não rodei a suíte inteira, e meus ataques não rodaram em PostgreSQL.

## Alto

### 1. Um endereço só bloqueia o login de qualquer pessoa
- **Onde:** `app/service/auth/SystemLoginAttemptService.py:59-63`, com os limites em `:47`.
- **O que acontece:** cada tentativa soma nas três contas, mesmo quando a dupla login e endereço já está bloqueada. O atacante para na 5ª, mas os pedidos recusados seguem enchendo a conta do login, que vale para todos os endereços.
- **Reproduzido:** 21 pedidos de um endereço com o login `ana` e senha errada. De outro endereço, com a senha certa, a Ana recebeu "Muitas tentativas".
- **Impacto:** qualquer visitante deixa o `admin`, ou qualquer login conhecido, do lado de fora. Bastam 21 pedidos a cada 15 minutos, sem senha.
- **Conformidade:** contraria a própria classe (`:34-36`), que promete impedir isso.
- **Correção:**
  1. Contar primeiro a dupla e o endereço. Se um deles passou do limite, recusar sem somar na conta do login. A contagem continua antes da senha e em uma transação só.
  2. Isso faz o ataque precisar de pelo menos 5 endereços. Para quem tem muitos, a conta do login pode atrasar a resposta em vez de bloquear, ou liberar um aparelho que já entrou antes.
  3. Teste: 50 erros de um endereço não bloqueiam outro.

## Médio

### 2. O link de senha aparece inteiro no log de SQL e na fila de e-mail
- **Onde:** `app/service/auth/SystemPasswordService.py:119`, `app/lib/util/TMail.py:97-104`, `nucleo/database/tsql_statement.py:22` e `:79-81`.
- **O que acontece:** o banco de permissão guarda só o hash do código, mas o e-mail vai para `system_mail_outbox` com o link no corpo. O log de SQL esconde pelo nome da coluna, e `body` não está na lista.
- **Reproduzido:** liguei o `SystemSqlLogService` no banco `communication` e pedi a recuperação. O link estava no `system_sql_log`, e com ele troquei a senha da pessoa.
- **Impacto:** quem lê o log de SQL ou a fila toma a conta de quem pediu, por até 60 minutos. Quem tem segundo fator ainda fica protegido por ele.
- **Condição:** o log de SQL vem desligado. A cópia na fila existe sempre.
- **Conformidade:** o mapa de classes diz que senha, token e segredo aparecem como `[REDACTED]`.
- **Correção:** não registrar o conteúdo de `system_mail_outbox` no log de SQL. Na fila, apagar o corpo depois do envio e marcar a mensagem como sigilosa, para nenhuma tela mostrar.

### 3. Tirar programa ou unidade de alguém não vale até a pessoa sair
- **Onde:** `app/service/auth/ApplicationAuthenticationService.py:286-307`, com os dados gravados em `:216-226`.
- **O que acontece:** a cada pedido o sistema confere se a conta está ativa e se a senha mudou. Programas, métodos e unidade ficam como estavam no login. `reload_permissions` só recarrega a sessão de quem chama.
- **Reproduzido:** a Bia entrou na unidade 2. Tirei dela o programa e a unidade no banco. A sessão continuou abrindo a tela, na unidade 2.
- **Impacto:** acesso retirado segue valendo. A sessão vence com 8 horas parada, mas não tem limite total: quem usa todo dia não perde nunca.
- **Correção:** guardar um número de versão das permissões e somar 1 sempre que mudar grupo, programa, papel ou unidade. `check_session` já lê o usuário: se a versão mudou, recarrega. Se a unidade atual saiu, derruba a sessão. Definir também um limite total, como 12 horas.

### 4. Ligar o segundo fator não pede a senha e não derruba as outras sessões
- **Onde:** `app/service/auth/SystemTwoFactorService.py:45-68`.
- **Reproduzido:** com duas sessões da mesma pessoa, a segunda ligou o segundo fator sem informar a senha. A primeira continuou dentro. No login seguinte, a dona da conta caiu no pedido de código, que só o outro aparelho tem.
- **Impacto:** quem pega uma sessão aberta por um minuto tranca a dona do lado de fora. Só o comando `sem-2fa` resolve. No sentido oposto, quem liga o segundo fator por desconfiar de invasão não expulsa o invasor.
- **Correção:** pedir a senha atual em `begin`, contada como tentativa. Ao ligar ou desligar, derrubar as outras sessões, incluindo o estado do segundo fator em `marca_da_senha`. Avisar por e-mail.

### 5. Um estranho impede a recuperação de senha de outra pessoa
- **Onde:** `app/service/auth/SystemPasswordService.py:92-94` e `:103`.
- **O que acontece:** são dois caminhos. Cada pedido novo anula o link anterior. E a conta do login enche do mesmo jeito do item 1.
- **Reproduzido:** a Ana pediu o link, um estranho pediu outro para o login dela, e o link da Ana parou de valer. Em outro teste, depois de 21 pedidos do estranho, o pedido da Ana mostrou a mensagem normal e nenhum e-mail saiu.
- **Impacto:** a pessoa fica sem recuperar a senha e sem saber por quê. Junto com o item 1, perde os dois caminhos de entrada.
- **Correção:** deixar valer os últimos 3 links dentro do prazo e anular todos quando a senha mudar, o que `set_password` já faz. Aplicar aqui a contagem do item 1.

## Baixo

### 6. O código da sessão não muda depois da senha certa
- **Onde:** `app/service/auth/ApplicationAuthenticationService.py:59` e `:161`. A troca só acontece em `:170`.
- **Reproduzido:** com a entrada parada na escolha de unidade, outro navegador com o mesmo cookie escolheu a unidade e ficou logado. A dona foi recusada.
- **Impacto:** depende de o atacante conhecer o cookie antes do login, por exemplo plantando o dele no navegador da vítima. Com segundo fator pendente, ainda falta o código.
- **Correção:** chamar `TSession.regenerate()` em `login`, logo depois de `authenticate`.

### 7. Segredo com outro nome passa no log de requisições
- **Onde:** `app/service/log/SystemRequestLogService.py:21-24` e `:76-84`.
- **Reproduzido:** ficam visíveis os campos `current`, `pwd`, `pin`, `cvv`, `card_number`, `auth_code`, `codigo_2fa`, `verification_code`, `cookie` e `authorization`, e o JSON que chega dentro de um texto. O campo `login` também fica visível, e às vezes a pessoa digita a senha nele.
- **Conformidade:** a tabela de tentativas guarda só o hash justamente por causa da senha digitada no login (`SystemLoginAttemptService.py:87`). O log de requisições desfaz esse cuidado.
- **Impacto:** segredo legível para quem abre a tela de logs. O log vem desligado.
- **Correção:** ampliar a lista (`pwd|pin|cvv|card|cartao|auth|cookie|code|codigo|current`) e, em página pública, gravar só os nomes dos campos. Esse segundo passo resolve o login. Usar a mesma lista no log de SQL.

### 8. O tempo da recuperação entrega se o login existe
- **Onde:** `app/service/auth/SystemPasswordService.py:98-120`.
- **Reproduzido:** em 40 medidas alternadas, a mediana foi de 15,6 ms para login existente e 4,3 ms para inventado. A medida foi feita dentro do servidor; pela rede fica mais difícil.
- **Impacto:** descobrir logins válidos, que servem ao item 1. A mensagem é igual nos dois casos.
- **Correção:** responder primeiro e fazer a busca e o e-mail em segundo plano.

### 9. A casca ainda mostra os dados de quem foi desativado
- **Onde:** `nucleo/engine/app.py:196` e `:275-279`.
- **O que acontece:** nome e avisos são montados antes de a sessão ser conferida.
- **Reproduzido:** desativei a Ana com a sessão aberta. O `/engine/shell` devolveu nome, e-mail e contagem de avisos. O menu veio vazio, e o pedido seguinte já deu 401.
- **Impacto:** uma resposta a mais, com dados da própria pessoa.
- **Correção:** conferir a sessão antes de chamar `casca()`. O Núcleo pode oferecer um gancho para isso, ligado em `app/partida.py`.

### 10. Senha de 6 caracteres é aceita como forte
- **Onde:** `app/lib/validator/TStrongPasswordValidator.py:26`.
- **Reproduzido:** `Senha@1`, com 7 caracteres, passou.
- **Impacto:** o bloqueio segura o ataque pela tela. Se o banco vazar, senha curta e comum cai rápido, mesmo com scrypt.
- **Correção:** mínimo de 10 caracteres e recusa de senhas comuns, por uma lista local.

### 11. Tentativa errada e bloqueio não ficam registrados
- **Onde:** `app/service/auth/SystemLoginAttemptService.py:53-68`, `ApplicationAuthenticationService.py:189-207`.
- **Por leitura:** só a entrada certa vai para o log de acesso. A tabela de tentativas guarda hash e é limpa no próximo login certo.
- **Impacto:** ninguém percebe um ataque em andamento, nem consegue investigar depois.
- **Correção:** registrar bloqueio e troca de senha com data, endereço e id do usuário, quando ele existir. Não gravar o texto digitado.

### 12. Tentativas de endereço bloqueado seguem gravando linhas, e o endereço depende do proxy
- **Onde:** `app/service/auth/SystemLoginAttemptService.py:59-63` e `:81`.
- **Reproduzido:** um endereço já bloqueado mandou mais logins inventados, e cada um gravou 2 linhas novas. As vencidas só saem quando alguém acerta o login.
- **Por leitura:** atrás de proxy sem `--forwarded-allow-ips`, todos têm o mesmo endereço. Aí 50 erros de qualquer pessoa bloqueiam todo mundo. O mapa de classes não avisa.
- **Correção:** a contagem do item 1 já para de gravar. Limpar as vencidas na agenda. Documentar a opção do proxy junto de `general.url`.

### 13. Login com caractere inválido dá erro 500
- **Onde:** `app/service/auth/SystemLoginAttemptService.py:88`.
- **Reproduzido:** login com `\ud800`, metade de um caractere, que o JSON aceita. Resposta 500 e o erro completo no log do servidor.
- **Impacto:** só sujeira no log. Nada é liberado.
- **Correção:** recusar com 400 em `_filtrar` o texto que não vira UTF-8. Assim vale para o sistema todo.

## O que está certo

**Testado agora**
- Pular o segundo fator indo direto para a unidade: 401. Repetir um código já usado: recusado.
- Unidade que não é da pessoa: 403, e ela não entra.
- Tempo do login igual para quem existe e quem não existe (222 e 224 ms).
- `signed`: recusado em outra sessão do mesmo login, depois de sair e entrar, e com a conta desativada. Fecha o item 12 da F2 e o item 2 da F3.
- CSRF com login: sem código, errado, com acento ou do login anterior, tudo 403. Vale também no upload. Fecha o item 9 da F3.
- Senha, `signed` e cookie não aparecem no log de requisições com os nomes usuais.

**Por leitura**
- O link de recuperação tem 256 bits, só o hash vai para a tabela dele, serve uma vez e não usa o cabeçalho `Host`.
- Trocar a senha derruba as outras sessões e os links pendentes.
- O segundo fator tem conta própria de tentativas, que a senha certa não zera.
- Falha ao registrar o acesso não deixa a pessoa logada.
- A assinatura cobre serviço, método, campo, login, unidade, sessão, página e prazo de 2 horas.

**Corrigido durante a revisão:** no `0c47b48`, a chave do segundo fator ficava em texto no banco. O commit `1e04333` passou a cifrar (`app/lib/util/cifra.py`). Conferi que a chave não aparece mais em texto e que a entrada com código funciona. Não contei como achado. Cópias antigas do banco continuam com a chave em texto.

## Ordem sugerida
1. Itens 1, 5 e 12, na mesma mudança da contagem.
2. Item 2, antes de ligar o log de SQL ou o envio de e-mail.
3. Itens 3 e 4, que mexem em `check_session`.
4. Itens 6, 7 e 9, junto com a tela de login.
5. Itens 8, 10, 11 e 13.
