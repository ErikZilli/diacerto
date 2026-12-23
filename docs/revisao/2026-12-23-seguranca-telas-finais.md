# Revisão de segurança: telas finais e demonstração do template

- Data: 2026-12-23. Revisor: Lupa (jet-revisor). Base: commit `f507759`, em uma cópia fora do repositório. As telas são as do `ad8f2f0`.
- Intenção do código revisado: a busca só leva aonde a pessoa já pode ir, o chamado só vai para o endereço de suporte, e a demonstração abre com um comando sem expor nada além deste computador.
- Escopo: `SearchBox`, `SystemSupportForm`, `SystemPermissionController`, o que o `ad8f2f0` mudou em volta delas (casca, migração `0007`, log de requisições), `rodar-template.ps1` e `backend/demonstracao/`.
- Fora: os outros commits entre `da58325` e `f507759`, e as mudanças ainda sem commit. Estas mexem no próprio `rodar-template.ps1` e trazem `demonstracao/postgres.py`: **o script novo precisa de outra passada**, principalmente a porta e a senha do PostgreSQL.
- Caminhos relativos a `backend/`, menos o do script, que está na raiz.

## Resumo

| Severidade | Quantidade |
|---|---|
| Crítico | 0 |
| Alto | 0 |
| Médio | 1 |
| Baixo | 2 |

- **Segurança:** pode mostrar a demonstração. Ela não ficou visível na rede local, e a senha não ficou em arquivo. Corrigir o item 1 antes de usar o chamado com gente de verdade.
- **Conformidade:** o que o mapa de classes diz das três telas (`docs/framework/mapa-de-classes.md:560-562`) foi cumprido, menos a opção `has_support_form`, que só esconde o menu (item 2).
- **Pior problema:** o chamado não tem limite de quantidade nem de espaço (item 1).

**Como foi provado:** "Reproduzido" quer dizer que executei. As telas foram atacadas pela rede em SQLite e PostgreSQL temporários, com o mesmo resultado. Para a demonstração, subi outra em pasta temporária, com outras portas e os mesmos comandos do script, reaproveitando a tela já montada. Não executei o `rodar-template.ps1` inteiro, porque havia uma demonstração aberta, e não mexi nela. "Por leitura" quer dizer que não executei. Os testes do projeto para as três telas passaram nos dois bancos. Não rodei a suíte inteira nem testei no navegador.

## Médio

### 1. Chamado de suporte sem limite
- **Onde:** `app/control/admin/SystemSupportForm.py:64-82`.
- **O que acontece:** a mensagem comum tem limite de 30 por hora. O chamado não passa por `conferir_ritmo` nem por `conferir_cota`, e nada no sistema limpa a caixa de saída.
- **Reproduzido:** uma usuária comum mandou 150 chamados seguidos, todos aceitos. Outros 40, de quase 1 MB cada, gravaram 39,6 MB em até 3 segundos.
- **Impacto:** qualquer usuário comum pode encher o disco do banco. Quando o envio de e-mail for de verdade, também enche a caixa do suporte e pode levar o endereço do sistema para listas de spam.
- **Correção:**
  1. Limitar por pessoa e por hora, por exemplo 5 chamados. Contar em tabela própria ou guardar na caixa de saída quem pediu: hoje ela não tem essa coluna.
  2. Limitar o texto do chamado, por exemplo a 50 KB, e a quantidade de anexos.
  3. Apagar o que é antigo da caixa de saída, com uma tarefa agendada.
  4. Teste: o chamado seguinte ao limite é recusado e não grava nada.

## Baixo

### 2. Desligar o chamado só esconde o menu
- **Onde:** `app/casca.py:64`, `app/control/admin/SystemSupportForm.py:64`.
- **Reproduzido:** com `has_support_form = "0"`, a tela abriu pelo endereço e o chamado foi gravado.
- **Impacto:** quem desliga a opção por causa de abuso acha que fechou a porta. Quem tira o programa do grupo ou apaga o e-mail de suporte fecha de verdade.
- **Correção:** conferir a opção também ao abrir e em `on_send`, como já é feito com `reset_password`.

### 3. Rodando neste computador, dá para inventar o endereço de quem entra
- **Onde:** `rodar-template.ps1:102` e `README.md:82`.
- **O que acontece:** o `uvicorn` confia no cabeçalho `X-Forwarded-For` quando o pedido vem de `127.0.0.1`. O Vite, que fica na frente, repassa o cabeçalho que o navegador mandou.
- **Reproduzido na demonstração:** sem o cabeçalho, a oitava senha errada deu "Muitas tentativas". Trocando o cabeçalho a cada pedido, as oito foram conferidas sem bloqueio.
- **Impacto:** pequeno, porque só quem já está neste computador chega às portas. O bloqueio por tentativas deixa de valer e o log de acesso guarda um endereço falso. Vira sério se alguém publicar o sistema com esses mesmos comandos atrás de um proxy que não troca o cabeçalho.
- **Correção:** acrescentar `--no-proxy-headers` ao `uvicorn` no script e no README. Em produção continua valendo a orientação que já está em `application.toml`.

## O que está certo

**Testado agora: as três telas**
- Sem entrar: 401 no chamado. Sem o programa: 403, e o item não aparece no menu.
- Por link (GET), que outro site pode provocar: buscar, recarregar permissões e enviar chamado dão 403.
- O destinatário não muda: `to` e `mail_support` mandados no pedido foram ignorados. Quebra de linha no assunto virou espaço, sem criar cabeçalho novo.
- Nome falso no pedido (`username`) foi ignorado. Na conta de outra pessoa, o chamado diz quem abriu.
- Anexo: caminho do servidor, arquivo inventado, envio repetido no mesmo chamado e envio de outra sessão foram recusados.
- Imagem de outro site no chamado vira link.
- Recarregar permissões dentro da conta de outra pessoa mantém o aviso, o botão de voltar e só o acesso dessa pessoa.
- O texto do chamado não apareceu em "Dados do banco", com os logs de requisições e de SQL ligados.

**Testado agora: a demonstração**
- As duas portas escutam só em `127.0.0.1`. Pelo endereço deste computador na rede local, nenhuma respondeu. A demonstração que já estava aberta também escuta só ali.
- Pedido com outro nome de site no endereço (`Host`) é recusado: 403 na tela e 400 no servidor. Isso impede que uma página da internet fale com ela.
- Pela tela não saem `seed.txt`, os bancos nem arquivos do projeto: dez endereços, inclusive com `..` e `/@fs/`, devolveram só a página inicial.
- A senha aparece no terminal e não ficou em nenhum arquivo da pasta, nem nos bancos e registros, depois de uma entrada certa.
- `-Novo` não apaga o que está fora da pasta: com atalhos de pasta (junction) dentro dela, só o atalho saiu. Testei o mesmo comando em pasta temporária.

**Testado pelos testes do projeto, que rodei**
- A busca não leva a tela que a pessoa não pode abrir, e quem perde o programa perde a busca na hora.
- `SearchBox` e `SystemPermissionController` não aparecem no cadastro de programas.
- Nome de pessoa com HTML sai escapado no chamado.

**Por leitura**
- `.demo-template` está no `.gitignore`: bancos, senha cifrada e `seed.txt` não vão para o GitHub.
- A senha é sorteada com `secrets`, tem 16 caracteres e muda a cada partida. As pessoas e os e-mails são fictícios, em `exemplo.com.br`.
- O script só encerra os processos que ele mesmo abriu.
- A migração `0007` dá a tela só aos grupos que já abrem o próprio perfil.

**Observação, sem contar como achado:** `SearchBox.get_programs` pode ser chamado pelo navegador e dá erro 500. Não mostra nada. Basta renomear para `_programas`.

## Ordem sugerida
1. Item 1.
2. Item 2, na mesma mudança.
3. Item 3, junto com o script novo, que ainda está sem commit.
