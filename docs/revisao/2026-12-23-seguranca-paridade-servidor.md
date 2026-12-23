# Revisão de segurança: paridade do Bigorna (servidor)

- Data: 2026-12-23. Revisor: Lupa (jet-revisor). Base: commit `fe47361`, em uma cópia fora do repositório.
- Intenção do código revisado: completar o que a origem tem (foto, visual da entrada e dos e-mails, medidas do servidor, filtros) sem mostrar segredo nem abrir tela de administrador.
- Escopo: foto de perfil (`9c764e9`, que entrou antes do `0b22180`), logo e fundo da entrada, e-mails com visual, Informações do servidor, filtro por coluna em Dados do banco, Arquivos alterados, balão dos termos e banco da unidade em lista. Dos outros commits desde `0b22180`, olhei o painel Trace, a limpeza de estilo no texto, as abas e o log de SQL colorido.
- Fora: idiomas, gráficos, prints, uso no celular e servidor publicado.
- Caminhos relativos a `backend/`, menos onde dito.

## Resumo

| Severidade | Quantidade |
|---|---|
| Crítico | 0 |
| Alto | 0 |
| Médio | 1 |
| Baixo | 3 |

- **Segurança:** quem não é administrador não abre as três ferramentas, mesmo com o programa dado a ele. Coluna secreta não filtra nem ordena. Nome digitado por pessoa não vira marcação no e-mail.
- **Conformidade:** cumprida, com duas diferenças. O endereço físico da placa pode aparecer pelo nome dela (item 4). O `mapa-de-classes.md` diz que Informações do servidor não mostra "caminho de pasta", mas a tela mostra o ponto de montagem dos discos, de propósito.
- **Pior problema:** uma foto de 123 KB ocupa 460 MB de memória do servidor enquanto é reduzida (item 1).

**Como foi provado:** "Reproduzido" quer dizer que executei, em SQLite e PostgreSQL temporários. "Por leitura" quer dizer que não executei. Os testes do projeto para foto, unidade e e-mails, telas do servidor, modelos e ferramentas passaram. Não rodei a suíte inteira, nem os testes do cliente (`frontend/`), nem abri as telas em um navegador.

## Médio

### 1. Uma foto pequena no envio ocupa 460 MB de memória
- **Onde:** `app/service/system/SystemPhotoService.py:32` (`_MAIS_PONTOS`) e `:100`.
- **O que acontece:** o limite é de 40 milhões de pontos. O comentário conta 3 bytes por ponto, mas a imagem é girada e convertida inteira para 4 bytes antes de reduzir, com mais de uma cópia na memória. O JPEG já abre reduzido; o PNG não.
- **Reproduzido:** um PNG liso de 8000 x 5000, com 123 KB, levou 0,4 s e somou 462 MB. No PostgreSQL, quatro pessoas ao mesmo tempo somaram 1.852 MB. Uma pessoa sozinha não multiplica: quatro envios dela ficaram em 464 MB.
- **Impacto:** poucas contas comuns derrubam um servidor pequeno por falta de memória, com arquivos que passam no limite de 5 MB.
- **Agravante:** a redução roda dentro da transação que grava o perfil (`app/control/admin/SystemProfileForm.py:100`). No SQLite, outra gravação esperou 0,43 s.
- **Condição:** ter login.
- **Correção:**
  1. Reduzir primeiro e só depois girar e converter.
  2. Baixar o limite do PNG para perto de 16 milhões de pontos. A foto de celular é JPEG e continua passando.
  3. Reduzir uma foto por vez no processo, com uma trava.
  4. Conferir e reduzir antes de abrir a transação.
  5. Teste com PNG de muitos pontos e poucos bytes.

## Baixo

### 2. A gestora de unidade vê o IP e o navegador das pessoas
- **Onde:** `app/control/admin/usuarios.py:161` (`_aceite`), usado pelas duas listas de usuários.
- **O que acontece:** o balão dos termos mostra data, IP e navegador. Antes era só a data. A lista da unidade usa a mesma função.
- **Reproduzido nos dois bancos:** com `require_terms = "1"`, a gestora recebeu o IP e o navegador de uma pessoa da unidade dela.
- **Impacto:** dado pessoal, guardado como prova do aceite, chega a quem não administra o sistema.
- **Correção:** na lista da unidade, mandar só a data. O servidor não deve enviar o resto, em vez de só esconder na tela.

### 3. O Trace esconde menos segredos do que o servidor
- **Onde:** `frontend/src/ui/dialog/Trace.tsx:9`.
- **O que acontece:** o painel mostra o último formulário e troca o segredo por `•••`, para print e chamado. A lista dele só conhece `pass`, `senha`, `token`, `secret` e `segredo`. A do servidor (`nucleo/core/sigilo.py`) é bem maior.
- **Reproduzido, só a expressão:** `code`, `otp`, `pin`, `api_key`, `cvv`, `cartao` e `chave_pix` não são escondidos. O campo do segundo fator se chama `code`.
- **Impacto:** pequeno hoje, porque só o administrador vê o painel, com os próprios dados. Cresce em um sistema com cadastro de chave ou cartão.
- **Correção:** usar no cliente as mesmas regras de `nome_secreto`, com um teste que compare as duas listas.

### 4. O nome da placa de rede pode trazer o endereço físico
- **Onde:** `app/service/system/SystemServerInformationService.py:81`.
- **O que acontece:** a tela promete não mostrar IP nem MAC (o endereço físico da placa). No Linux, placas USB costumam se chamar `enx` seguido do MAC.
- **Reproduzido com uma placa simulada:** `enx001122334455` saiu inteiro em `name`.
- **Impacto:** pequeno, só para administrador.
- **Correção:** trocar por `enx...` o que vier depois do prefixo.

## Observações, sem contar como achado

- **Foto depois de perder o acesso:** quem abriu Contatos continua baixando aquela foto até o link vencer, em uma hora, mesmo se a pessoa for desativada. O código já avisa que é assim. Para cortar na hora, usar o `conferir` de `url_de_download`.
- **Exclusão desfeita perde a foto:** `SystemUser.delete` apaga o arquivo antes do fim da transação de quem chamou (`app/model/admin/SystemUser.py:158`). Desfiz a transação e a pessoa voltou sem foto. Não achei uma tela que caia nisso.
- **Salvar perfil ao mesmo tempo no SQLite:** com quatro pessoas salvando no mesmo instante, 12 de 16 receberam "Erro", com ou sem foto. Então não nasceu com a foto. No PostgreSQL, nenhuma falha.
- **Banco da unidade:** a lista oferece `permission`, `log` e `communication`, e a gravação aceita. Uma classe que use `unit_database` gravaria no banco do próprio sistema. Vale tirar os três da lista ou avisar.
- **Logo e fundo em outro site:** esse site fica sabendo o IP de quem abre a entrada. A tela de senha nova tem o código no endereço, e o sistema não manda `Referrer-Policy`. Os navegadores atuais só repassam o domínio, mas `Referrer-Policy: same-origin` garante. Melhor usar arquivo de `frontend/public`.
- **Endereço dentro do nome:** `Veja https://mau.com` como nome sai como texto no e-mail, mas alguns programas transformam endereço em link sozinhos. O texto do `EmailTemplate` promete um pouco mais do que dá para garantir.

## O que está certo

**Testado agora, nos dois bancos**
- **Ferramentas de administrador:** pessoa comum com o programa dado direto a ela recebe "Permissão negada" em Informações do servidor, Dados do banco e Arquivos alterados. Não recebe o Trace nem os atalhos do rodapé.
- **Filtro por coluna:** `password`, `otp_secret`, maiúsculas, SQL no nome, lista e objeto foram recusados. Byte nulo e número de 500 dígitos não deram erro.
- **Arquivos alterados:** filtro com lista, objeto ou situação inventada não quebra a tela.
- **Banco da unidade:** `../x`, `LOG`, `log ` com espaço e `application` foram recusados na gravação.
- **E-mail:** marca HTML no nome sai escapada, e `{{link}}` ou `_t{x}` dentro do texto não são trocados.
- **Foto:** `GET` não remove a foto. A resposta sai sem cache e com `nosniff`.
- **Estilo no texto:** posição, `url()`, `var()`, `expression()` e letra de tamanho zero são barrados. Um milhão de caracteres levou menos de 0,1 s.
- **Log de SQL colorido:** 200 mil aspas levaram 0,02 s.

**Testado pelos testes do projeto, que rodei**
- O link da foto não serve para outra pessoa nem sem login. O arquivo é desenhado de novo, sem localização nem sobra do original. Arquivo que não é JPG ou PNG é recusado, mesmo com a extensão certa.
- Excluir a pessoa apaga a foto.
- Tabelas da Comunicação mostram só a contagem. Segredos aparecem como `[REDACTED]`.
- Informações do servidor não traz chave nem endereço do banco.

**Por leitura**
- Processos: só a quantidade, sem nome nem usuário. Rede: sem IP.
- Contatos só mostra a foto de quem a pessoa já alcança.
- O código do link de senha não vai para o banco no e-mail novo: é trocado antes de gravar.
- O navegador das pessoas no balão dos termos é escrito como texto. O tamanho é cortado em 500.
- A limpeza de estilo no cliente segue as mesmas regras do servidor.
- As abas guardam no navegador só nome e endereço da tela, e só abrem endereço do próprio sistema.

## Ordem sugerida

1. Item 1.
2. Item 2.
3. Itens 3 e 4.
