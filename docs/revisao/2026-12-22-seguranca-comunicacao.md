# Revisão de segurança: telas de Comunicação

- Data: 2026-12-22. Revisor: Lupa (jet-revisor). Base: commit `fed7826`, em uma cópia fora do repositório.
- Intenção do código revisado: cada pessoa lê e muda só o que é dela ou foi compartilhado com ela, e o HTML escrito por alguém não roda nada na tela de outro.
- Escopo: `app/control/communication/` (documentos, mensagens, avisos, wiki, notícias, agendamentos), `app/control/admin/SystemContactsList.py` e `app/model/communication/`. Segui o dado até `nucleo/core/arquivos.py`, `nucleo/util/html_seguro.py` e a limpeza de HTML do front.
- Fora: as telas de informações do servidor, dados do banco e arquivos alterados, que entraram no `3d9645b` durante a revisão.
- Caminhos relativos a `backend/`.

## Resumo

| Severidade | Quantidade |
|---|---|
| Crítico | 0 |
| Alto | 1 |
| Médio | 2 |
| Baixo | 3 |

- **Segurança:** o controle de acesso por id está bom. Nenhuma troca de código no pedido abriu ou mudou o que era de outra pessoa. Nenhum script passou pelo HTML guardado. Corrigir o item 1 antes de usar com gente de verdade.
- **Conformidade:** as regras escritas no mapa de classes para documentos, wiki e notícias foram cumpridas. O mapa não diz se a Comunicação deve ser separada por unidade (item 2).
- **Pior problema:** quem entra no lugar de uma pessoa excluída pode receber os documentos e as mensagens dela (item 1).

**Como foi provado:** "Reproduzido" quer dizer que ataquei as telas reais pela rede, em SQLite e PostgreSQL temporários, com o mesmo resultado. "Por leitura" quer dizer que não executei. Os testes do projeto para documentos, conteúdo e comunicação passaram nos dois bancos. Não rodei a suíte inteira nem testei no navegador: a parte do front foi só lida.

## Alto

### 1. Pessoa nova herda documentos e mensagens de quem foi excluído
- **Onde:** `nucleo/database/trecord.py:407`, `app/model/admin/SystemUser.py:124-131`, `app/model/admin/SystemGroup.py:67-71`.
- **O que acontece:** o código de usuário e de grupo é o maior existente mais 1. Se o último for excluído, o próximo cadastro recebe o mesmo código. A exclusão limpa o banco de permissões, mas não toca no de comunicação. Documentos, mensagens, avisos e compartilhamentos continuam apontando para aquele código.
- **Reproduzido:**
  - Pessoa: o administrador excluiu a Bia, código 3, e cadastrou um novato, que virou o 3. Ele abriu o "Holerite da Bia", leu uma mensagem particular dela, viu o que foi compartilhado com ela e mudou o título do documento como dono.
  - Grupo: a pasta de contratos era compartilhada com o grupo "Diretoria". O grupo foi excluído, e o "Estagiários" criado depois ficou com o código dele. Quem está em "Estagiários" passou a ver a pasta.
- **Impacto:** vazamento de dados sem ninguém atacar. É o caso comum de trocar uma pessoa por outra. Os logs que guardam o código também passam a apontar para a pessoa errada.
- **Condição:** o excluído ser o de maior código, ou seja, o último cadastrado.
- **Correção:**
  1. Nunca repetir código: usar `serial` em `SystemUser`, `SystemGroup`, `SystemUnit` e `SystemRole`, com uma migração que comece acima do maior código já usado em qualquer dos três bancos. No SQLite, a tabela precisa de `AUTOINCREMENT`, senão ele também repete.
  2. Ao excluir pessoa ou grupo, apagar os compartilhamentos, avisos e favoritos ligados ao código.
  3. Decidir o destino dos documentos e mensagens de quem sai: passar para outra pessoa ou apagar. Até lá, preferir desativar a excluir.
  4. Teste: excluir o último, criar outro e conferir que o código é novo.

## Médio

### 2. Comunicação não separa as unidades
- **Onde:** `app/control/admin/SystemContactsList.py:32-34` e `:62-79`, `app/control/communication/documents/compartilhar.py:33-36`, `app/control/communication/messages/SystemMessageForm.py:38-40`.
- **Reproduzido:** uma usuária comum da unidade 1 viu nos Contatos o e-mail, o telefone e o endereço de uma pessoa só da unidade 2, e também o e-mail do administrador. Compartilhou um documento com ela e com o grupo de administração, e mandou mensagem.
- **Impacto:** se cada unidade for um cliente ou uma empresa, uma vê a lista de pessoas da outra. O endereço aparece para todos, mesmo dentro de uma empresa só. Se o cadastro público for ligado, qualquer um que se cadastre vê essa lista.
- **Conformidade:** falta decidir. O mapa de classes não diz se é de propósito.
- **Correção:** escrever a regra. Se as unidades forem separadas, limitar contatos, destinatários e compartilhamento a quem tem unidade em comum com a pessoa, conferindo de novo ao gravar. Nos dois casos, tirar o endereço dos Contatos ou deixar cada um escolher o que mostra.

### 3. Uma pessoa pode encher o disco e a caixa dos outros
- **Onde:** `app/control/communication/documents/SystemDriveDocumentUploadForm.py:49-68`, `app/control/communication/messages/SystemMessageForm.py:99-120`.
- **O que acontece:** existe limite por arquivo e por envios ainda não gravados. Depois de gravar, não há limite de espaço nem de quantidade. O envio de mensagem aceita qualquer número de destinatários, inclusive o mesmo repetido.
- **Reproduzido:** um pedido só, com o mesmo destinatário 3.000 vezes, criou 3.000 mensagens para ele. Doze arquivos de 2 MB seguidos foram aceitos sem aviso. Não tentei encher o disco.
- **Impacto:** qualquer usuário comum pode parar o sistema por falta de espaço ou tornar a caixa de alguém inútil.
- **Correção:** tirar destinatários repetidos e pôr um máximo por mensagem, como 50. Criar uma cota de espaço por pessoa, somando documentos e anexos, e um limite de mensagens por hora.

## Baixo

### 4. O link de download continua valendo depois de tirar o acesso
- **Onde:** `app/control/communication/documents/SystemDriveList.py:318-323`, `nucleo/core/arquivos.py`, em `arquivo_para_baixar`.
- **Reproduzido:** a Bia abriu um documento compartilhado. A Ana parou de compartilhar e a tela passou a dar 404 para a Bia, mas o link que ela já tinha baixou o arquivo. O mesmo com o documento na lixeira. Só parou quando ele foi excluído de vez.
- **Impacto:** pequeno, porque ela já podia ter baixado antes. O link só vale na sessão dela e por até uma hora. Se a dona editar o texto nesse tempo, a Bia ainda lê a versão nova.
- **Correção:** conferir o acesso na hora de baixar, por uma ação da tela que recebe o id do documento e chama `que_vejo`. Mais simples: reduzir a validade para poucos minutos.

### 5. Imagem de fora na mensagem avisa quem mandou que ela foi aberta
- **Onde:** `nucleo/util/html_seguro.py:19-24`, `app/control/communication/pecas.py`, em `TextoRico`.
- **Reproduzido:** uma imagem com endereço de outro site passou pela limpeza na mensagem e no documento HTML, e chegou à tela de quem lê.
- **Por leitura:** o front também aceita. Ao abrir, o navegador da pessoa busca a imagem e entrega o endereço de rede dela e a hora da leitura.
- **Impacto:** rastreio de leitura entre usuários. Não roda código.
- **Correção:** em mensagem, documento e notícia, aceitar só imagem embutida ou do próprio sistema. Reforçar com `img-src 'self' data:` na política de conteúdo (CSP) da página.

### 6. Mensagem com HTML muito aninhado dá erro 500 em quem abre
- **Onde:** `app/control/communication/pecas.py`, em `TextoRico.show`; `nucleo/widget/template/leitor.py:47-51`.
- **Reproduzido:** uma mensagem com 2.000 blocos, um dentro do outro, foi aceita no envio. A destinatária recebeu 500 ao abrir. A caixa de entrada continuou funcionando, e ela conseguiu excluir a mensagem sem abrir.
- **Impacto:** só aquela mensagem não abre. Uma notícia assim atingiria todos os leitores, mas só quem administra publica.
- **Correção:** limitar a profundidade em `limpar_html`, por exemplo 100 níveis, e recusar ao gravar.

## O que está certo

**Testado agora**
- Documentos: usar o envio de outra pessoa deu 403, e mandar o caminho de um arquivo no lugar do envio foi recusado.
- Download: o link não funciona em outra sessão, nem de outro login nem do mesmo. Tudo sai como anexo, inclusive SVG, então nada abre como página.
- Envio: `.php` recusado e nome com `../` reduzido ao nome do arquivo.
- HTML com script, evento, `javascript:` disfarçado, `iframe`, `svg`, `math` e formulário: limpo no documento enviado, na mensagem, na resposta e na wiki.
- Aviso de outra pessoa: 404.
- Usuário comum levou 403 nas 7 telas de cadastro de wiki, notícias e agendamentos.
- Contatos: ordenar por `password` ou `otp_secret` foi recusado.

**Testado pelos testes do projeto, que rodei**
- Documento e pasta de outra pessoa: abrir, mudar, favoritar, mover para dentro, compartilhar e excluir, tudo recusado. Compartilhado só lê.
- Pasta dentro dela mesma: recusado.
- Mensagem dos outros: ninguém lê nem mexe.
- Wiki e notícias de outro grupo ou inativas não abrem, e a busca não as mostra.

**Por leitura**
- Marcadores e exclusão de mensagem são só do destinatário.
- O comentário de notícia entra como texto, não como HTML.
- O agendamento só aceita tarefa da lista do servidor e confere de novo ao rodar.
- O front limpa o HTML com a mesma lista do servidor e confere os endereços de link e imagem.

## Ordem sugerida
1. Item 1, antes de cadastrar gente de verdade: a migração fica mais difícil depois.
2. Decidir a regra do item 2.
3. Item 3.
4. Itens 5 e 6, os dois em `limpar_html`.
5. Item 4.
