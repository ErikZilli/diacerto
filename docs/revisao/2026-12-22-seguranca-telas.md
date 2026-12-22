# Revisão de segurança: telas do template

- Data: 2026-12-22. Revisor: Lupa (jet-revisor). Base: commit `df913a4`, em uma cópia fora do repositório.
- Intenção do código revisado: telas de entrada, Administração, Logs, Preferências, Perfil e segundo fator, com um gestor que cuida só da unidade dele.
- Escopo: `app/control/admin/`, `app/control/log/`, `app/control/public/`, `app/control/lista.py` e `app/casca.py`. Segui o dado até `app/service/auth/`, `app/service/log/`, `app/model/admin/SystemUser.py` e `nucleo/base/`.
- Fora: telas de comunicação e `SystemContactsList`, ainda sem commit.
- Caminhos relativos a `backend/`.

## Resumo

| Severidade | Quantidade |
|---|---|
| Crítico | 0 |
| Alto | 3 |
| Médio | 4 |
| Baixo | 4 |

- **Segurança:** não liberar o papel de gestor de unidade antes de corrigir os itens 1, 2 e 3. Quem não tem tela de Administração ou de gestor não conseguiu passar.
- **Conformidade:** o mapa de classes diz que o gestor só alcança quem é da unidade dele e nunca um administrador. Os itens 1, 2 e 3 contrariam isso. O item 6 contraria a regra de pedir a senha atual.
- **Pior problema:** o gestor vira administrador trocando a senha de quem administra sem estar no grupo 1 (item 1).

**Como foi provado:** "Reproduzido" quer dizer que ataquei as telas reais pela rede, com os dados iniciais do template, em SQLite e PostgreSQL temporários. O resultado foi o mesmo nos dois. "Por leitura" quer dizer que não executei. Os testes do projeto para telas de administração, logs e entrada, e os da revisão de autenticação, passaram nos dois bancos. Não rodei a suíte inteira nem testei no navegador.

## Alto

### 1. Gestor toma a conta de quem administra fora do grupo 1
- **Onde:** `app/control/admin/usuarios.py:268-275`.
- **O que acontece:** a proteção só reconhece administrador pelo grupo em `permission.admin_groups`. Quem recebeu as telas de administração direto no cadastro, ou por outro grupo, não conta.
- **Reproduzido:** um diretor da unidade 1 tinha `SystemUserList` e `SystemUserForm` como programas dele, sem o grupo 1. A gestora trocou a senha dele, entrou como ele e deu o grupo 1 à própria conta. Depois abriu Preferências.
- **Impacto:** o gestor vira administrador do sistema inteiro.
- **Condição:** existir na unidade alguém com tela de administração fora do grupo 1.
- **Correção:** decidir pelo que a pessoa alcança. Recusar o alvo que tenha qualquer programa dos grupos de `admin_groups`, venha de onde vier (`get_all_programs`). A mesma função deve valer no item 2.

### 2. Gestor dá a si mesmo grupos e papéis que ele não tem
- **Onde:** `app/control/admin/SystemUnitUserForm.py:33-39` e `:55-63`.
- **O que acontece:** a tela oferece todos os grupos fora de `admin_groups` e todos os papéis, sem filtro. O gestor também pode editar a própria conta. Existe a chave `allowed_unit_groups` para limitar, mas ela não está no `application.toml` nem na documentação, e sem ela tudo é liberado.
- **Reproduzido:** com um grupo "Suporte" que abre o cadastro de usuários e um papel "Chefe", a gestora marcou os dois para si. Em seguida usou o cadastro para entrar no grupo 1.
- **Impacto:** qualquer grupo criado pelo administrador fica ao alcance do gestor. Os papéis, que existem para restringir métodos, deixam de restringir.
- **Correção:**
  1. Padrão negar: sem `allowed_unit_groups`, oferecer só grupos cujos programas o próprio gestor já tem.
  2. Fazer o mesmo com papéis: só os que ele tem, ou uma lista `allowed_unit_roles`.
  3. Impedir o gestor de mudar os próprios grupos e papéis.
  4. Documentar as chaves.

### 3. Gestor alcança outra unidade por quem está em duas
- **Onde:** `app/control/admin/usuarios.py:272`, `:109-111` e `:146-155`; `app/model/admin/SystemUser.py`, em `clone_user`.
- **O que acontece:** só a unidade principal do alvo é conferida. As outras unidades e os programas diretos dele são ignorados.
- **Reproduzido, três caminhos:**
  - Trocar a senha de um colega que também está na unidade 2 e entrar nela como ele.
  - Clonar esse colega. A cópia leva a unidade 2 e os programas diretos dele. A gestora pôs uma senha na cópia, entrou na unidade 2 e abriu o log de acesso.
  - Excluir o colega. A conta some também da unidade 2.
- **Impacto:** quebra a separação entre unidades. O clone é o pior: cria uma conta nova, e a pessoa copiada não percebe.
- **Correção:**
  1. Se o alvo tem outra unidade além da do gestor, deixar só ver e tirar da unidade. Senha, e-mail, login, clone, personificação, 2FA e exclusão ficam com o administrador.
  2. No clone feito pelo gestor, copiar só a unidade dele e os grupos permitidos no item 2.

## Médio

### 4. Quem é gestor de uma unidade vira gestor de todas em que entra
- **Onde:** `app/control/admin/SystemUserForm.py:79-82`, `app/control/admin/SystemUnitUsersList.py:22`.
- **O que acontece:** "gestor" são dois programas ligados à pessoa, sem dizer de qual unidade. Vale a unidade escolhida na entrada.
- **Reproduzido:** a gestora da unidade 1, membro comum da 2, entrou pela 2, viu os usuários de lá e trocou a senha de um deles.
- **Impacto:** poder que o administrador não quis dar. A tela mostra só "Gestor da unidade", sem avisar.
- **Correção:** guardar a gestão por unidade, por exemplo com uma coluna em `system_user_unit`, e conferir em `exigir_da_unidade` e no critério da lista.

### 5. Tirar a unidade de alguém não tira o acesso
- **Onde:** `app/service/auth/ApplicationAuthenticationService.py:263-264` e `:280-282`, `app/control/admin/SystemUserForm.py:63-64`.
- **O que acontece:** a entrada carrega a unidade principal sem conferir se ela está na lista de unidades da pessoa. O cadastro aceita as duas em desacordo.
- **Reproduzido:** pela tela, tirei todas as unidades de um gestor e deixei a principal. A sessão dele caiu, como esperado. Ele entrou de novo e voltou à mesma unidade, com a lista de usuários dela.
- **Impacto:** o administrador acha que retirou o acesso. Isso anula parte da correção do item 3 da revisão de autenticação.
- **Correção:** em `load_mini_session_vars`, só usar a principal se ela estiver em `get_system_user_unit_ids()`. No cadastro, recusar principal fora da lista. Quem fica sem unidade não deve abrir telas que dependem dela.

### 6. A própria senha e o próprio e-mail mudam sem a senha atual
- **Onde:** `app/control/admin/usuarios.py:214-239`.
- **O que acontece:** o Perfil pede a senha atual, mas o cadastro de usuário aceita a própria conta sem pedir. O código ainda mantém a sessão aberta de propósito (`:237-238`).
- **Reproduzido:** administrador e gestora trocaram a própria senha e o próprio e-mail sem informar a atual. A sessão seguiu, e a senha nova entrou.
- **Impacto:** quem acha a tela de um administrador aberta fica com a conta dele.
- **Conformidade:** contraria a regra escrita em `SystemProfileForm.py:76`.
- **Correção:** na própria conta, recusar e-mail e senha e mandar para o Perfil. Para mudar a senha ou o e-mail de outra pessoa, também vale pedir a senha de quem está fazendo.

### 7. Nada registra quem deu acesso a quem
- **Onde:** `app/model/log/SystemChangeLogTrait.py:15`, sem uso em nenhum modelo de `app/model/`.
- **Reproduzido:** depois de o administrador trocar e-mail, senha e grupos, o log de alterações ficou com zero linhas. O log de segurança guardou só a troca de senha.
- **Impacto:** a tela "Log de alterações" fica vazia, e ninguém descobre quem virou administrador, quando e por ação de quem. Pesa mais por causa dos itens 1 a 3.
- **Correção:** usar o `SystemChangeLogTrait` em `SystemUser`, nas quatro ligações de usuário, em `SystemGroupProgram`, `SystemProgramMethodRole` e `SystemPreference`. Os valores de `SystemPreference` precisam de cuidado: o segredo está na coluna `value`, que o filtro por nome não esconde.

## Baixo

### 8. Dá para apontar a senha do SMTP para outro servidor
- **Onde:** `app/control/admin/SystemPreferenceForm.py:82-87`.
- **Reproduzido:** troquei só o servidor, com a senha em branco. A senha antiga continuou gravada, agora ao lado do servidor novo.
- **Impacto:** quem abre Preferências pode mandar a senha para um servidor próprio, sem nunca vê-la na tela. Hoje o `TMail` não envia nada, então o risco só passa a existir com o envio de verdade. Aí vira médio.
- **Correção:** mudou servidor, porta ou usuário, exigir a senha do SMTP de novo. Recusar conexão sem TLS quando houver senha.

### 9. Personificação em cadeia esconde quem começou
- **Onde:** `app/control/admin/usuarios.py:131-144`, `app/service/log/SystemAuthLogService.py`.
- **Reproduzido:** o `admin` entrou como `caio` e, dali, como `bia`. O log de acesso diz que `bia` foi personificada por `caio`.
- **Por leitura:** o que é feito depois vai para os outros logs com o nome da pessoa personificada. O prazo total da sessão também recomeça.
- **Impacto:** culpa a pessoa errada. Para achar a certa é preciso seguir o log de acesso linha a linha.
- **Correção:** guardar na sessão o id de quem começou, gravar esse id em todos os logs e recusar personificar de dentro de uma personificação. Mostrar um aviso fixo na tela, com botão de voltar.

### 10. Troca de e-mail não avisa ninguém e aceita repetido
- **Onde:** `app/control/admin/usuarios.py:221-222`, `app/control/admin/SystemProfileForm.py:78-85`.
- **Reproduzido:** ao editar, administrador e gestora puseram em outra conta o e-mail do `admin`. A conferência só existe ao criar. A troca de e-mail não aparece no log de segurança.
- **Impacto:** o link de recuperação vai para o e-mail novo, e o dono não fica sabendo. O e-mail repetido não dá acesso, porque a recuperação procura pelo login.
- **Correção:** conferir repetido também na edição, criar o evento `EMAIL_CHANGED` e avisar o endereço antigo.

### 11. O último administrador pode se tirar do grupo
- **Onde:** `app/control/admin/SystemUserForm.py:66-69`.
- **Reproduzido:** o único administrador salvou a própria conta sem o grupo 1, e foi aceito.
- **Impacto:** ninguém mais administra pela tela. A saída é mexer no banco.
- **Correção:** recusar a gravação que deixe o sistema sem nenhum administrador ativo. Vale também em `SystemGroupForm`, `SystemProgramForm` e na exclusão de grupo.

## O que está certo

**Testado agora**
- Usuário comum levou 403 nas 9 telas de administração, gestor e log que tentei, com id na URL.
- Gestora contra pessoa só de outra unidade: editar, salvar, desativar, personificar e excluir foram recusados. O mesmo para salvar, personificar e excluir quem está no grupo 1 (parte disso pelos testes do projeto).
- Chave trocada na exclusão (`id` de um colega, `key` de um administrador): recusada.
- Edição direta na célula (`on_inline_edit`) de senha, e-mail, login e unidade: recusada, inclusive nas listas de log.
- Perfil: `id`, `login`, `active`, unidade e grupos mandados a mais são ignorados. E-mail e 2FA pedem a senha atual. E-mail de outra pessoa é recusado, mesmo com maiúsculas.
- Senha do SMTP: cifrada no banco e fora da tela, até em forma cifrada.
- Lista e cadastro de usuário não devolvem o hash da senha nem a chave do 2FA. Ordenar por `password` é recusado.
- Apagar linha do log de acesso: recusado até para o administrador.

**Por leitura**
- O cadastro público respeita `user_register`, conta tentativas e grava campo a campo.
- A volta para a página pedida depois da entrada só aceita método que abre por link.
- A tela de variáveis da sessão usa uma lista do que pode aparecer, sem as marcas de senha.
- O texto dos termos passa pelo DOMPurify, que limpa HTML perigoso, no front.

## Ordem sugerida
1. Itens 1, 2 e 3 juntos, em uma única função que diga o que o gestor pode fazer com cada pessoa.
2. Itens 4 e 5, que mexem na unidade da sessão.
3. Item 6.
4. Itens 7, 9 e 10, todos de registro.
5. Item 11, e o item 8 antes de ligar o envio de e-mail.
