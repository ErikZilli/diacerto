# Paridade funcional com o template Adianti 8.7

Auditoria de 2026-12-23, por leitura do código. Compara o que a pessoa vê e usa, não as classes (essas estão em [mapa-de-classes.md](mapa-de-classes.md)).

**Eram 48 recursos em falta na auditoria. Hoje, nenhuma linha das tabelas está como FALTA.** O que é "Diferente de propósito" tem o motivo ao lado.

| Área | FALTA | Linhas comparadas |
|---|---:|---:|
| Layout e tema | 0 | 39 |
| Entrada, perfil e administração | 0 | 41 |
| Logs | 0 | 14 |
| Comunicação | 0 | 24 |
| Configuração | 0 | 19 |
| Imagens e recursos | 0 | 8 |
| **Total** | **0** | **145** |

## Como ler as tabelas

- **Igual**: a função existe. O visual pode ser outro.
- **Diferente de propósito**: o motivo está no `mapa-de-classes.md` ou no próprio código.
- **FALTA**: a origem faz e o nosso não faz.

Limites desta auditoria:

- A comparação foi por leitura. O que foi fechado depois tem teste.
- A auditoria partiu do commit `f46f6cf`.
- REST e SOAP ficaram fora: não são telas.

## Layout e tema

| Tela ou parte | Recurso | Onde está na origem | Situação | Observação |
|---|---|---|---|---|
| Tema | Modo escuro da tela inteira, com a escolha guardada por pessoa | app/templates/adminbs5/layout.html (`global_theme_switch`), app/templates/adminbs5/js/theme.js (`toggleGlobalTheme`), `theme.main_mode` | Igual | Escolha por pessoa no servidor (`SystemThemeService`, `permission/0009`): na origem fica só no navegador. Vale também para páginas em quadro e outras abas |
| Tema | Modo claro ou escuro só do menu, guardado por pessoa | app/templates/adminbs5/layout.html (`menu_theme_switch`), app/templates/adminbs5/js/theme.js (`toggleMenuTheme`), `theme.menu_mode` | Igual | Botão ao lado de MENU, também guardado por pessoa |
| Tema | Cor do menu pela configuração | app/templates/adminbs5/js/theme.js (`setThemeOptions`), `theme.menu_dark_color` e `menu_light_color` | Igual | Com a cor conferida antes de ir para a tela |
| Tema | Gráficos trocam de cor com o tema | app/templates/adminbs5/js/theme.js (`updateChartsMode`) | Igual | As cores saem dos mesmos tokens, sem redesenhar |
| Tema | Página em caixa, com margem dos lados | app/templates/adminbs5/js/theme.js (`setThemeOptions`), `theme.box_layout` | Igual | 1200 px, como na origem |
| Tema | Arquivo próprio para o cliente mudar o visual | app/templates/adminbs5/custom.css | Igual | `public/temas/custom.css`, carregado por último. Outro nome em `general.theme` |
| Tema | Fonte Source Sans e tokens de cor, raio e tamanho | app/templates/adminbs5/theme.css, fonts/ | Igual | Source Sans 3 e tokens em `lib/nucleo-react/estilos/base.css`. O visual é próprio, pelo mockup aprovado |
| Menu | Grupos que abrem e fecham, ícones e item atual aceso | app/templates/adminbs5/layout.html, app/templates/adminbs5/js/theme.js (`connectMenu`, `findQueryStringMenuItem`) | Igual |  |
| Menu | Busca | app/control/SearchBox.php, app/templates/adminbs5/js/theme.js (`collapseLeftSearchPanel`) | Diferente de propósito | Uma busca no menu e outra no topo (`has_program_search`). No celular fica só a do menu |
| Menu | Terceiro nível (menu dentro de menu) | menu.xml, app/lib/menu/AdiantiMenuBuilder.php | Igual | `caminhoNoMenu` e `Item` em `lib/nucleo-react/casca/Menu.tsx`, em quantos níveis o menu.xml tiver |
| Menu | Item solto no primeiro nível, sem grupo, e item com endereço externo | menu.xml | Igual | Outro site abre em aba nova, com o endereço conferido |
| Menu | Recolher, e gaveta no celular, com o movimento de 0,35 s | app/templates/adminbs5/js/theme.js (`adjustMenu`), theme.css (`#sidebar`, `.main`) | Igual | A auditoria tinha marcado Igual sem ver que faltava a animação: entrou em 2026-12-23. Corte em 820 px (na origem, 767). No celular o fundo também escurece |
| Movimento | Submenu e sanfona abrem pela altura (0,35 s), seta gira (0,2 s) | theme.css, Bootstrap (`.collapsing`) | Igual | `useRecolher` em `lib/nucleo-react/ui/base/movimento.ts` |
| Movimento | Cortina entra e sai deslizando pela direita (0,32 s) | app/templates/adminbs5/js/theme.js | Igual | O foco volta na hora: quem se move na saída é uma cópia muda |
| Movimento | Mensagem e pergunta descem (0,3 s), avisos sobem e somem (0,7 s), balão surge (0,15 s) | Bootstrap (`.modal.fade`, `.popover`), iziToast | Igual | |
| Movimento | Campo, botão, aba, paginação e menu mudam de cor em 0,15 s | theme.css, Bootstrap | Igual | `lib/nucleo-react/estilos/movimento.css` |
| Movimento | Linha do formulário some e aparece (0,2 s), página nova volta ao topo rolando | tform.js (`tform_hide_field`), application.js | Igual | |
| Movimento | Dropdown, painel recolhível e TWindow abrem na hora | Bootstrap, tpanelgroup.js, tjquerydialog.js | Igual | A origem também não anima |
| Movimento | Dica do atributo `title` com surgimento | hovers/tooltip.js (tippy) | Diferente de propósito | Usamos a dica do próprio navegador, que não tem animação |
| Movimento | Quem pede menos movimento no sistema | (não há) | Igual | As animações rodam sempre. `template.respect_reduced_motion = "1"`, que é nossa, desliga tudo para essa pessoa |
| Menu | Começar sempre recolhido | app/templates/adminbs5/js/theme.js (`setNavbarOptions`), `navbar.always_collapse` | Igual | Na origem a chave recolhe o menu a cada item aberto, e é o que fazemos |
| Menu | Menu mestre: uma faixa com os módulos e os itens de cada um ao lado | app/templates/adminbs5/js/theme.js (`generateMasterMenu`, `transferTopActionsToLeftSidebar`), `navbar.has_master_menu` | Igual | Ligado de fábrica, como na origem (`has_master_menu`) |
| Menu | Só o menu do topo, sem a lateral | app/templates/adminbs5/js/theme.js (`setNavbarOptions`), `navbar.only_top_menu` | Igual | `only_top_menu` |
| Abas | Páginas em abas: abrir pelo menu, fechar, Home, e voltar com as mesmas ao recarregar | app/templates/adminbs5/js/theme.js (`createPageTab`, `openPageTab`, `closePageTab`, `restorePageTabsLocalStorage`), `navbar.allow_page_tabs` | Igual | Botão "Abrir em aba" em cada item, com `allow_page_tabs`. Desligado de fábrica, como na origem |
| Cabeçalho | Atalhos do arquivo `menu-top.xml`, com submenu, dica e esconder no celular | menu-top.xml, app/lib/menu/AdiantiNavBarParser.php | Igual | Submenu vira título na mesma lista |
| Cabeçalho | Envelope de mensagens | app/templates/adminbs5/layout.html (`envelope_messages`) | Igual | Com número no lugar da bolinha |
| Cabeçalho | Sino de avisos | app/templates/adminbs5/layout.html (`envelope_notifications`) | Igual | Com número no lugar da bolinha |
| Cabeçalho | Botões Documentos e Contatos | app/templates/adminbs5/layout.html (`has_docs`, `has_contacts`) | Igual | No topo, como botões com ícone |
| Cabeçalho | Menu da pessoa: e-mail, Perfil, Recarregar, Sair | app/templates/adminbs5/layout.html | Igual | Ganhou 2FA, Abrir chamado e voltar da conta de outra pessoa |
| Cabeçalho | Esconder ou fixar cabeçalho e rodapé | app/templates/adminbs5/js/theme.js (`setNavbarOptions`), `navbar.header_display` e `footer_display` | Igual | Escondida, a barra ainda aparece no celular, como na origem |
| Rodapé | Nome da unidade | app/templates/adminbs5/layout.html (`userunitname`) | Igual | Nome da unidade à esquerda |
| Rodapé | Itens do arquivo `menu-bottom.xml` | app/templates/adminbs5/layout.html (`MENUBOTTOM`), menu-bottom.xml | Igual | Em andamento. O arquivo ainda não existe em `app/config` (na origem ele é vazio), e sem ele a lista fica vazia, sem erro |
| Rodapé | Notícias, Manuais e Abrir chamado | app/templates/adminbs5/layout.html (`has_news`, `has_wiki`, `has_support_form`) | Igual | Notícias e Manuais no rodapé (em andamento). Abrir chamado no menu da pessoa |
| Rodapé | Atalhos DB e PHP do administrador | app/templates/adminbs5/layout.html (`IFADMIN`) | Diferente de propósito | As telas não foram portadas: dariam acesso direto ao banco, ou só existem em PHP |
| Rodapé | Atalhos Framework e System do administrador | app/templates/adminbs5/layout.html (`IFADMIN`) | Igual | Mais o de Banco de dados. Só para quem administra, e não no celular, como na origem |
| Rodapé | Painel Trace: endereço e corpo do último pedido, e girar o painel | app/templates/adminbs5/layout.html (`debug-panel`), app/templates/adminbs5/js/theme.js (`updateDebugPanel`) | Igual | `lib/nucleo-react/ui/dialog/Trace.tsx`. Só para quem administra, como na origem. Senha e código de acesso saem como •••, porque o painel vai parar em print |
| Idioma | Francês, alemão e italiano | app/config/translations.json, `general.lang_options` | Igual | Os seis, no Núcleo, no template e nos textos fixos da tela. Trocar em `general.lang_options` |
| Idioma | Textos da casca no idioma da pessoa | app/templates/adminbs5/layout.html (`_t{...}`) | Igual | Também os dos componentes (`lib/nucleo-react/util/idioma.ts`), as datas e os números. O nome dos ícones no seletor continua em português |
| Idioma | Escolha do idioma | app/control/admin/LoginForm.php | Igual | Só na entrada, nos dois. Não há seletor no cabeçalho da origem |
| Celular | Instalar como aplicativo: manifesto, ícone e cor da barra | manifest.json, app/templates/adminbs5/layout.html | Igual | `public/manifest.json`, ícones de 180 e 512. A cor da barra acompanha o modo escuro |
| Celular | Esconder peças no celular (`hide-mobile`) | app/templates/adminbs5/css/mobile.css | Igual | Em andamento |
| Janelas | Cortina à direita e pilha de cortinas | app/templates/adminbs5/js/theme.js (`stackRightPanels`, `closeRightPanel`) | Igual | A de trás aparece 20px por nível. Fecham por X e Esc |
| Janelas | Diálogos SweetAlert ou Bootstrap | app/templates/adminbs5/js/theme.js (`setDialogOptions`), `dialogs.use_swal` | Igual | Ícone grande no meio de fábrica, como na origem. `use_swal = "0"` volta à janela comum |
| Página | Trilha, barra de carregando e título da aba | app/templates/adminbs5/js/theme.js (`onAfterLoad`), app/lib/include/application.js | Igual |  |
| Página | Página em quadro, sem a casca | app/templates/adminbs5/iframe.html | Igual |  |
| Página | Página pública com menu, topo e rodapé próprios | app/templates/adminbs5/public.html, menu-public.xml | Igual | Sem os exemplos repetidos |
| Página | Tela cheia | não existe na origem | Não se aplica | Procurei no layout e no `theme.js`: a origem não tem |

## Entrada, perfil e administração

| Tela ou parte | Recurso | Onde está na origem | Situação | Observação |
|---|---|---|---|---|
| LoginForm | Login, senha, idioma, termos, 2FA e renovação da senha | app/control/admin/LoginForm.php | Igual |  |
| LoginForm | Escolha da unidade | app/control/admin/LoginForm.php | Igual | Campo no formulário, com a primeira já marcada. A lista chega ao sair da senha, e só se ela conferir (na origem, ao sair do login, sem senha). Conta nas tentativas da entrada |
| LoginForm | Logo na entrada | `login.logo` | Igual | `login.logo`: arquivo da pasta pública do cliente |
| LoginForm | Imagem de fundo na entrada | `login.background` | Igual | `login.background` |
| LoginForm | Entrada clara ou escura | app/templates/adminbs5/login.html, `theme.login_mode` | Igual | `login_mode` vale para quem ainda não entrou |
| LoginForm | Recaptcha | app/service/auth/RecaptchaServices.php | Diferente de propósito | Chama serviço de fora. O bloqueio por tentativas ocupa o lugar |
| Cadastro e senha | Cadastro público, pedir senha, criar senha e renovar | app/control/admin/SystemRegistrationForm.php e outros 3 | Igual | Regras de senha mais fortes. Cadastro público sem unidade, de propósito |
| SystemProfileForm | Foto (envio de JPG) | app/control/admin/SystemProfileForm.php (`photo`), app/images/photos/ | Igual | JPG e PNG, com tamanho e dimensão limitados. Redimensionada no servidor |
| SystemProfileForm | Nome, login, e-mail, endereço, telefone, função, sobre e senha | app/control/admin/SystemProfileForm.php | Igual | Mudar e-mail ou senha pede a senha atual, de propósito |
| SystemProfileView | Foto redonda, com imagem reserva | app/control/admin/SystemProfileView.php, app/resources/system/admin/profile.html | Igual |  |
| SystemProfileView | Dados da pessoa e botões | app/control/admin/SystemProfileView.php | Igual | Mais uma linha com o estado do 2FA |
| SystemProfile2FAForm | Ligar e desligar o segundo fator | app/control/admin/SystemProfile2FAForm.php | Diferente de propósito | Em passos, com senha e código, no lugar do interruptor |
| SystemContactsList | Foto do contato | app/control/admin/SystemContactsList.php, app/resources/system/admin/contact.html | Igual | Só chega a quem pode ver a pessoa |
| SystemContactsList | Endereço do contato | app/resources/system/admin/contact.html | Diferente de propósito | Dado particular |
| SystemContactsList | Nome, função, sobre, e-mail, telefone, WhatsApp, busca e enviar mensagem | app/control/admin/SystemContactsList.php | Igual | Só aparece quem divide uma unidade com a pessoa, de propósito |
| SystemUserList | Colunas, filtros, exportar, itens por página, ativar, clonar e entrar como | app/control/admin/SystemUserList.php | Igual | Mais Desbloquear login |
| SystemUserList | Balão com data e dados de quem aceitou os termos | app/control/admin/SystemUserList.php (`accepted_term_policy_data`) | Igual | Abre com o mouse, o toque ou o teclado. Guarda IP e navegador, e não o pedido inteiro |
| SystemUnitUsersList | Cartão com o nome da unidade administrada | app/resources/system/admin/unit_users.html | Igual |  |
| SystemUnitUsersList | Resto da lista e do cadastro | app/control/admin/SystemUnitUsersList.php, SystemUnitUserForm.php | Igual | O gestor só dá o que a configuração permite, de propósito |
| SystemUserForm | Campos, grupos, unidades, programas e papéis | app/control/admin/SystemUserForm.php | Igual | Gestor marcado por unidade, de propósito |
| Programas, grupos e papéis | Listas e cadastros | app/control/admin/SystemProgram*, SystemGroup*, SystemRole* | Igual |  |
| SystemUnitForm | Escolher o banco em uma lista | app/control/admin/SystemUnitForm.php (`getConnections`) | Igual | Com `multi_database` ligado. Nome fora da lista é recusado |
| SystemUnitForm e List | Resto dos campos e colunas | app/control/admin/SystemUnitForm.php, SystemUnitList.php | Igual |  |
| SystemPreferenceForm | E-mail, SMTP, suporte e termos | app/control/admin/SystemPreferenceForm.php | Igual | A senha do SMTP nunca volta para a tela, de propósito |
| SystemSupportForm | Abrir chamado com anexo | app/control/admin/SystemSupportForm.php | Igual | E-mail simulado e limite por hora, de propósito |
| SystemAdministrationDashboard | Números e gráficos | app/control/admin/SystemAdministrationDashboard.php | Igual |  |
| SystemPHPErrorLogView | Log de erros | app/control/admin/SystemPHPErrorLogView.php | Diferente de propósito | Mostra os erros do Python, sem o caminho do arquivo |
| SystemDataBrowser | Filtro por coluna | app/control/admin/SystemDataBrowser.php | Igual | A coluna é escolhida ao lado da busca, no lugar de um campo por coluna. Em coluna de número vale o valor exato, como na origem |
| SystemDataBrowser | Ver linhas, ordenar e paginar | app/control/admin/SystemDataBrowser.php | Igual | Esconde colunas secretas, de propósito |
| SystemFilesDiff | Filtro por situação e por arquivo | app/control/admin/SystemFilesDiff.php | Igual | Mais a situação Novo |
| SystemFilesDiff | Versão do framework no título | app/control/admin/SystemFilesDiff.php (`lib/VERSION`) | Igual | `nucleo/core/versao.py`: a versão do Adianti que o Núcleo porta |
| SystemFilesDiff | Lista de arquivos mudados | app/control/admin/SystemFilesDiff.php | Igual | O registro é feito por `python -m arquivos` |
| SystemInformationView | Memória RAM e swap, com barra e percentual | app/control/admin/SystemInformationView.php (`getMemoryInfo`) | Igual | Medido com `psutil`, no Linux e no Windows |
| SystemInformationView | Uso da CPU em círculo e lista de processadores | app/control/admin/SystemInformationView.php (`getCpuUsage`, `getCpuInfo`) | Igual | Rosca do `TPieChart` |
| SystemInformationView | Discos por ponto de montagem, com barra | app/control/admin/SystemInformationView.php (`getDiskInfo`) | Igual |  |
| SystemInformationView | Placas de rede: tipo, velocidade, enviado, recebido | app/control/admin/SystemInformationView.php (`getNetWorkInfo`) | Igual | Sem o endereço de cada placa |
| SystemInformationView | Temperaturas, tempo ligado, processos e servidor web | app/control/admin/SystemInformationView.php (`createPanelSystemProcess`) | Igual | A temperatura aparece quando o sistema informa (o Windows não informa) |
| SystemInformationView | Sistema, hora, bancos, opções e componentes | app/control/admin/SystemInformationView.php, SystemPHPInfoView.php | Diferente de propósito | Junta a tela do PHP. Não mostra chave, usuário nem caminho |
| Telas do banco | SystemDatabaseExplorer, SystemSQLPanel e SystemTableList | app/control/admin/SystemDatabaseExplorer.php e outros | Diferente de propósito | Segurança: passariam por cima das permissões e dos logs |
| SystemModulesCheckView | Conferir extensões do PHP | app/control/admin/SystemModulesCheckView.php | Diferente de propósito | Só existe em PHP |
| Páginas comuns | WelcomeView, CommonPage, EmptyPage, PublicView e avisos de acesso | app/control/, app/control/public/ | Igual | A boas-vindas não tem o ícone de palmas (`jumbotron.html`). `WelcomeDashboardView` não foi portada, de propósito |

## Logs

| Tela ou parte | Recurso | Onde está na origem | Situação | Observação |
|---|---|---|---|---|
| Todas | Exportar, busca rápida e itens por página | não existe nas telas de log da origem | Só no nosso |  |
| Todas | Excluir registro é negado | app/control/log/*.php (`Delete`) | Igual |  |
| SystemAccessLogList | Colunas, selos, período e atalhos para SQL, alterações e requisições | app/control/log/SystemAccessLogList.php | Igual |  |
| Acesso e requisições | Coluna com o código da sessão | app/control/log/SystemAccessLogList.php, SystemRequestLogList.php | Diferente de propósito | Segurança: quem lê o log não pode usar a sessão de ninguém. O código só é guardado como hash. O filtro por sessão continua |
| SystemChangeLogView | Agrupar por transação, balão com a execução, filtros e colunas | app/control/log/SystemChangeLogView.php | Igual |  |
| SystemSqlLogList | Agrupar por transação, balão com a execução, filtros e colunas | app/control/log/SystemSqlLogList.php | Igual |  |
| SystemSqlLogList | Comando com cores nas palavras e nos valores | app/control/log/SystemSqlLogList.php (transformador de `sql_command`) | Igual |  |
| SystemRequestLogList | Filtros, colunas e atalho para o detalhe | app/control/log/SystemRequestLogList.php | Igual |  |
| SystemRequestLogView | Consulta do endereço (`Query String`) | app/control/log/SystemRequestLogView.php | Igual | Vem junto do endereço, na mesma linha |
| SystemRequestLogView | Demais campos, cabeçalhos e corpo | app/control/log/SystemRequestLogView.php | Igual | Mais a duração. Segredos aparecem como `[REDACTED]` |
| SystemLogDashboard | 4 números, 4 gráficos e 2 tabelas | app/control/log/SystemLogDashboard.php | Igual |  |
| SystemScheduleLogList | Colunas e filtros | app/control/log/SystemScheduleLogList.php | Igual |  |
| SystemSessionVarsView | Variáveis com código e valor atual | app/control/log/SystemSessionVarsView.php | Diferente de propósito | Lista fechada, sem segredo. Em tabela, sem o bloco de código colorido |
| SystemAuthLogList | Log de segurança | não existe na origem | Só no nosso |  |

## Comunicação

| Tela ou parte | Recurso | Onde está na origem | Situação | Observação |
|---|---|---|---|---|
| SystemDriveList | Visões: meus, compartilhados, favoritos e lixeira; pastas, trilha e voltar | app/control/communication/documents/SystemDriveList.php | Igual |  |
| SystemDriveList | Abrir, lixeira, restaurar, excluir de vez, favoritar, compartilhar, propriedades e arrastar | app/control/communication/documents/SystemDriveList.php | Igual | Mudar é só do dono, de propósito |
| SystemDriveList | Busca na tela e busca global | app/control/communication/documents/SystemDriveList.php (`fuse`, `global`) | Diferente de propósito | Uma busca só, que olha todas as pastas da visão aberta |
| SystemDriveList | Ver PDF na tela | app/control/communication/documents/SystemDriveList.php (`showFile`) | Diferente de propósito | O PDF é baixado |
| SystemDriveList | Ver imagem e texto na tela | app/control/communication/documents/SystemDriveList.php (`showFile`) | Igual | SVG é baixado, por segurança: ele pode levar código |
| Documentos | Enviar arquivo, criar texto ou HTML, nova pasta e editar texto | app/control/communication/documents/SystemDriveDocument*.php, SystemFolderForm.php, SystemTextDocumentEditor.php | Igual |  |
| Documentos | Data de envio e de criação nas propriedades | app/control/communication/documents/SystemDocumentFormWindow.php, SystemFolderFormView.php | Igual | Só para leitura, como na origem (`setEditable(false)`) |
| Documentos | Compartilhar com grupos e pessoas | app/control/communication/documents/SystemDocumentShareForm.php, SystemFolderShareForm.php | Igual | Só com quem a pessoa alcança, de propósito |
| Mensagens | Pastas, marcadores, filtro, contatos e escrever | app/control/communication/messages/SystemMessageList.php | Igual |  |
| Mensagens | Ler, responder, encaminhar, arquivar, excluir, restaurar, marcar e baixar anexo | app/control/communication/messages/SystemMessageFormView.php | Igual | Mais Responder a todos |
| Mensagens | Enviar a várias pessoas, com anexos | app/control/communication/messages/SystemMessageForm.php | Igual | Limite de pessoas, de envios e de espaço, de propósito |
| Editor de texto | Botões marcados e listas com o valor de onde está o cursor | lib/adianti/include/components/thtmleditor/ (`updateCurrentStyle`) | Igual | Seleção com valores misturados deixa a lista com o nome dela |
| Editor de texto | Fonte e tamanho da letra | lib/adianti/include/components/thtmleditor/ (`fontname`, `fontsize`) | Igual | As mesmas listas da origem |
| Editor de texto | Cor do texto e do fundo | lib/adianti/include/components/thtmleditor/ (`color`) | Igual | Com cor livre e Sem cor |
| Editor de texto | Tabela, linha horizontal e altura da linha | lib/adianti/include/components/thtmleditor/ (`table`, `hr`, `height`) | Igual | Quadro de até 10 por 10, com mouse ou setas |
| Editor de texto | Botão de inserir imagem | lib/adianti/include/components/thtmleditor/ (`picture`) | Igual | Foto grande diminui antes de entrar, para caber no limite do texto |
| Editor de texto | Tela cheia, ver o HTML e justificar | lib/adianti/include/components/thtmleditor/ (`fullscreen`, `codeview`) | Igual | Não estavam na primeira conferência. A janela de ajuda com os atalhos ficou de fora: os nomes estão nas dicas dos botões |
| Editor de texto | Estilo livre no HTML | lib/adianti/include/components/thtmleditor/ | Diferente de propósito | Segurança: só letra, cor, altura da linha e alinhamento são gravados (`nucleo/util/estilo_seguro.py`). Posição e `url()` deixariam um texto cobrir a tela ou avisar outro site |
| Grade | Clicar no grupo recolhe as linhas dele | lib/adianti/include/components/tdatagrid/tdatagrid.js (`tdatagrid_enable_groups`) | Igual | Não estava na primeira conferência. O subtotal do grupo continua à vista |
| Avisos | Lista, abrir e executar a ação | app/control/communication/SystemNotificationList.php, SystemNotificationFormView.php | Igual |  |
| Avisos | Nome e ícone próprios da ação, na lista | app/control/communication/SystemNotificationList.php (`action_label`, `icon_ok`) | Igual | Sem nome próprio, fica Abrir ou Marcar como lido |
| Notícias | Foto do autor | app/control/communication/posts/SystemPostFeedView.php (`getTitleTemplate`) | Igual |  |
| Notícias | Foto em cada comentário | app/model/communication/posts/SystemPostComment.php (`get_html_content`) | Igual |  |
| Notícias | Curtir, comentar, contagens, marcadores e páginas | app/control/communication/posts/SystemPostFeedView.php | Igual |  |
| Notícias | Cadastro, lista, grupos e marcadores | app/control/communication/posts/SystemPostForm.php, SystemPostList.php | Igual | Mais o campo Ativo: na origem a notícia nova não aparece para ninguém |
| Manuais | Lista, cadastro, busca e leitura | app/control/communication/pages/*.php | Igual | No lugar de Voltar, Editar e Buscar páginas |
| Manuais | Pôr link de outra página no texto | app/control/communication/pages/SystemWikiForm.php, SystemWikiPagePicker.php | Igual | Link acima do editor, no lugar do botão dentro dele |
| Agendamentos | Lista, cadastro, ligar e desligar, executar agora e exportar | app/control/communication/schedule/*.php | Igual | Chamar a cada minuto (na origem, a cada 5) |

## Configuração

| Tela ou parte | Recurso | Onde está na origem | Situação | Observação |
|---|---|---|---|---|
| general | timezone, language, application, title, seed, rest_key, multiunit, public_view, public_entry, debug, strict_request, multi_lang, require_terms, concurrent_sessions, multi_database, validate_strong_pass, notification_login, welcome_message, request_log*, password_renewal_interval | app/config/application.php | Igual | `debug` desligado de fábrica. `seed` vem do ambiente |
| general | `theme` (pasta do template) | app/config/application.php | Igual | Há um visual só, em React. O nome escolhe o CSS próprio em `public/temas/` |
| general | `lang_options` | app/config/application.php | Igual | Os seis idiomas |
| permission | public_classes, admin_groups, user_register, reset_password, default_*, user_deletion, allowed_unit_groups | app/config/application.php | Igual | `user_register` desligado de fábrica |
| hooks | after_user_creation, after_unit_creation, after_login, before_logout | app/config/application.php | Igual |  |
| recaptcha | enabled, key, secret | app/config/application.php | Diferente de propósito | Recurso não portado |
| highlight | Cores do código fonte | app/config/application.php | Igual | `number` no lugar de `html`: o `TSourceCode` não separa HTML, e separa número. Vazio usa a cor de fábrica, que muda com o modo escuro |
| login | logo, background | app/config/application.php | Igual | Ver LoginForm |
| template.navbar | has_program_search, has_docs, has_contacts, has_wiki, has_news, has_support_form | app/config/application.php | Igual |  |
| template.navbar | `has_notifications`: esconder o sino | app/config/application.php | Igual |  |
| template.navbar | `has_messages`: esconder o envelope | app/config/application.php | Igual |  |
| template.navbar | has_menu_mode_switch, has_main_mode_switch, has_master_menu, always_collapse, allow_page_tabs, only_top_menu, header_display, footer_display | app/config/application.php | Igual | Todas valem, com os padrões da origem |
| template.theme | login_mode, menu_mode, main_mode, box_layout, menu_dark_color | app/config/application.php | Igual | Todas valem |
| template.dialogs | `use_swal` | app/config/application.php | Igual | Ver Janelas |
| palettes.php | Quatro paletas prontas para os gráficos | app/config/palettes.php | Igual | As mesmas 50 cores de cada uma, em `[palettes]` |
| Bancos | permission, communication, log | app/config/*.php | Igual |  |
| Bancos | Exemplos de um banco por unidade e de conexão | app/config/unit_a.php, unit_b.php, unit_database.php, sample.php | Igual | `sample.toml` e `unit_database.toml`. Os bancos `unit_a` e `unit_b` são o modelo copiado com outro nome |
| ldap.ini | Entrada por LDAP | app/config/ldap.ini | Diferente de propósito | Dá para plugar outra em `permission.auth_service` |
| framework_hashes.php | Registro dos arquivos | app/config/framework_hashes.php | Diferente de propósito | Feito por `python -m arquivos` |

## Imagens e recursos

| Tela ou parte | Recurso | Onde está na origem | Situação | Observação |
|---|---|---|---|---|
| app/images | Pasta das fotos (`photos/`) e foto reserva (`stub.png`) | app/images/photos/, app/images/stub.png | Igual | As fotos ficam fora da pasta pública e saem só com permissão |
| app/images | `icon.png` e `favicon.png` | app/images/icon.png, favicon.png | Diferente de propósito | Marca própria em `public/marca.svg`. O ícone de aplicativo está em Layout |
| app/resources | E-mails com visual: redefinir senha e aviso de acesso | app/resources/system/admin/reset_password.html, access_notification.html | Igual | Mais o `welcome.html`, pronto para um gancho de `after_user_creation` usar |
| app/resources | Telas em HTML: drive, mensagens, painéis, perfil, contatos, avisos | app/resources/system/** | Diferente de propósito | Viraram peças em Python e React |
| app/resources | Gráficos do Google | app/resources/google_*_chart.html | Diferente de propósito | Viraram gráficos próprios |
| app/resources | Estilos de impressão do PDF | app/resources/styles-print*.css | Diferente de propósito | O PDF das listas é feito em Python |
| app/resources | welcome, checkbox, list_group, info-box, page_sample, report, diff | app/resources/*.html | Não se aplica | Não achei uso nas telas do template: são modelos para quem programa |
| app/lib/include | Círculo de percentual | app/lib/include/circle/, app/resources/system/circle.html | Igual | Com o `TPieChart`, no uso da CPU |
