import { fileURLToPath } from 'node:url';
import { expect, test, type Page } from '@playwright/test';

const pasta = new URL('../../../design/prints-app/', import.meta.url);
const senha = process.env.APP_E2E_SENHA!;

/** Print da página inteira. A janela cresce para o menu fixo ocupar tudo. */
const foto = async (page: Page, nome: string) => {
  const antes = page.viewportSize()!;
  await page.waitForLoadState('networkidle');
  await page.evaluate(() => document.fonts.ready);
  const altura = await page.evaluate(() => document.documentElement.scrollHeight);
  await page.setViewportSize({ width: antes.width, height: Math.max(antes.height, altura) });
  await page.screenshot({ path: fileURLToPath(new URL(`${nome}.png`, pasta)), animations: 'disabled' });
  await page.setViewportSize(antes);
  const sobra = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  expect.soft(sobra, `${nome}: rolagem horizontal`).toBeLessThanOrEqual(0);
};
const vigiar = (page: Page) => {
  const falhas: string[] = [];
  page.on('pageerror', (e) => falhas.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error' && !m.text().includes('401')) falhas.push(m.text()); });
  return falhas;
};
const entrar = async (page: Page, print = '') => {
  await page.goto('/');
  await expect(page.getByRole('textbox', { name: 'Login' })).toBeVisible();
  if (print) await foto(page, print);
  await page.getByRole('textbox', { name: 'Login' }).fill('admin');
  await page.locator('input[type=password]').fill(senha);
  await page.locator('input[type=password]').blur(); // a lista chega ao sair da senha
  await page.getByRole('combobox', { name: 'Unidade' }).selectOption({ label: 'Unit A' });
  if (print) await foto(page, `${print.replace('01', '01b')}-unidade`);
  await page.getByRole('button', { name: 'Entrar' }).click();
  await expect(page.getByRole('button', { name: 'Administração' }).or(page.getByRole('button', { name: 'Abrir ou fechar o menu' })).first()).toBeVisible();
};
const TELAS = [
  ['02-painel', 'SystemAdministrationDashboard'], ['03-programas', 'SystemProgramList'], ['04-grupos', 'SystemGroupList'],
  ['05-unidades', 'SystemUnitList'], ['06-papeis', 'SystemRoleList'], ['07-usuarios', 'SystemUserList'],
  ['08-usuarios-da-unidade', 'SystemUnitUsersList'], ['09-preferencias', 'SystemPreferenceForm&method=on_edit'],
  ['10-painel-de-logs', 'SystemLogDashboard'], ['11-log-de-acesso', 'SystemAccessLogList'], ['12-log-de-alteracoes', 'SystemChangeLogView'],
  ['13-log-de-sql', 'SystemSqlLogList'], ['14-log-de-requisicoes', 'SystemRequestLogList'], ['15-log-de-agendamentos', 'SystemScheduleLogList'],
  ['16-log-de-erros', 'SystemPHPErrorLogView'], ['17-variaveis-da-sessao', 'SystemSessionVarsView'], ['18-perfil', 'SystemProfileView&method=on_load'], ['19-log-de-seguranca', 'SystemAuthLogList'],
  ['21-informacoes-do-servidor', 'SystemInformationView'], ['22-dados-do-banco', 'SystemDataBrowser&method=on_reload&table=permission.system_users'], ['23-arquivos-alterados', 'SystemFilesDiff'],
  ['20-requisicao', 'SystemRequestLogView&method=on_load&id=2'],
] as const;

for (const [tamanho, sufixo] of [[{ width: 1440, height: 900 }, ''], [{ width: 390, height: 844 }, '-celular']] as const) {
  test(`todas as telas abrem${sufixo}`, async ({ page }) => {
    const falhas = vigiar(page);
    await page.setViewportSize(tamanho);
    await entrar(page, `01-entrada${sufixo}`);
    for (const [arquivo, classe] of TELAS) {
      await page.goto(`/?class=${classe}`);
      await expect(page.locator('main, [role=dialog]').first()).toBeVisible();
      await foto(page, arquivo + sufixo);
      await expect.soft(page.getByRole('alertdialog'), arquivo).toHaveCount(0);
    }
    expect(falhas).toEqual([]);
  });
}

test('cadastra um usuário, busca, edita e filtra', async ({ page }) => {
  const falhas = vigiar(page);
  await page.setViewportSize({ width: 1440, height: 1000 });
  await entrar(page);
  await page.goto('/?class=SystemUserList');
  await page.getByRole('link', { name: 'Novo' }).or(page.getByRole('button', { name: 'Novo' })).first().click();
  const nome = page.getByRole('textbox', { name: /^Nome/ });
  await expect(nome).toBeVisible();
  await foto(page, '07b-usuario-novo');
  await page.getByRole('button', { name: 'Salvar' }).click();
  await expect(page.getByText(/O campo Nome é obrigatório/)).toBeVisible();
  await nome.fill('Gisele Prates');
  await page.getByRole('textbox', { name: /^Login/ }).last().fill('gisele');
  await page.getByRole('textbox', { name: 'E-mail', exact: true }).last().fill('gisele@exemplo.com.br');
  await page.locator('input[type=password]').first().fill(senha);
  await page.locator('input[type=password]').nth(1).fill(senha); // o terceiro é a senha de quem administra
  await page.getByRole('tab', { name: 'Grupos' }).click();
  await foto(page, '07c-usuario-grupos');
  await page.getByRole('button', { name: 'Salvar' }).click();
  await expect(page.getByRole('cell', { name: 'Gisele Prates' })).toBeVisible();

  await page.getByRole('textbox', { name: 'Buscar' }).first().fill('gisele');
  await page.getByRole('textbox', { name: 'Buscar' }).first().press('Enter');
  await expect(page.getByText('Filtros (1)')).toBeVisible();
  await expect(page.getByRole('cell', { name: 'Ana Prado' })).toHaveCount(0);
  await page.getByText('Filtros (1)').click();
  await expect(page.getByRole('dialog', { name: 'Filtros' })).toBeVisible();
  await foto(page, '07d-usuarios-filtros');
  await page.getByRole('button', { name: 'Limpar' }).or(page.getByRole('link', { name: 'Limpar' })).last().click();
  await expect(page.getByRole('cell', { name: 'Ana Prado' })).toBeVisible();

  await page.goto('/?class=SystemProgramForm&method=on_edit&key=5');
  await page.getByRole('tab', { name: 'Métodos restritos' }).click();
  await foto(page, '03b-programa-metodos');
  await page.goto('/?class=SystemGroupForm&method=on_edit&key=2');
  await page.getByRole('tab', { name: 'Programas' }).click();
  await foto(page, '04b-grupo-programas');
  await page.goto('/?class=SystemProfileForm&method=on_edit');
  await foto(page, '18b-perfil-editar');
  await page.goto('/?class=SystemProfile2FAForm&method=on_load');
  await page.locator('input[type=password]').fill(senha);
  await page.getByRole('button', { name: 'Continuar' }).click();
  await expect(page.getByText('Ou digite esta chave')).toBeVisible();
  await foto(page, '18c-duas-etapas');
  expect(falhas).toEqual([]);
});

test('entra como outra pessoa, vê o aviso e volta', async ({ page }) => {
  const falhas = vigiar(page);
  await page.setViewportSize({ width: 1440, height: 1000 });
  await entrar(page);
  await page.goto('/?class=SystemUserForm&method=on_edit&key=1');
  await page.getByRole('tab', { name: 'Unidades' }).click();
  await foto(page, '07e-usuario-unidades');
  await page.goto('/?class=SystemUserList');
  const linha = page.getByRole('row').filter({ hasText: 'Ana Prado' });
  await linha.getByRole('button', { name: 'Entrar como esta pessoa' }).click({ timeout: 10_000 });
  const conta = page.getByRole('button', { name: /aberta por admin/ });
  await expect(conta).toBeVisible();
  const faixa = page.getByRole('region', { name: 'Aviso' });
  await expect(faixa).toBeHidden(); // no computador o nome no topo já avisa
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(faixa).toContainText('Você está na conta de Ana Prado');
  await foto(page, '20c-conta-de-outra-pessoa-celular');
  await page.setViewportSize({ width: 1440, height: 1000 });
  await conta.click();
  await foto(page, '20b-conta-de-outra-pessoa');
  await page.keyboard.press('Escape');
  await page.setViewportSize({ width: 390, height: 844 });
  await faixa.getByRole('button', { name: 'Voltar para a minha conta' }).click();
  await expect(faixa).toHaveCount(0);
  await page.setViewportSize({ width: 1440, height: 1000 });
  await expect(conta).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Administração' }).first()).toBeVisible();
  expect(falhas).toEqual([]);
});

test('busca um programa na barra do topo e abre um chamado', async ({ page }) => {
  const falhas = vigiar(page);
  await page.setViewportSize({ width: 1440, height: 900 });
  await entrar(page);
  const busca = page.getByRole('combobox', { name: 'Buscar programa' });
  await busca.fill('usuarios');
  await expect(page.getByRole('option', { name: 'Usuários', exact: true })).toBeVisible();
  await foto(page, '24-busca-de-programas');
  await page.getByRole('option', { name: 'Usuários', exact: true }).click();
  await expect(page.getByRole('cell', { name: 'Ana Prado' })).toBeVisible();
  await expect(busca).toHaveValue('');
  // de novo, só com o teclado
  await busca.fill('grupos');
  await busca.press('Enter');
  await expect(page).toHaveURL(/SystemGroupList/);

  const pessoa = page.getByRole('button', { name: /^Usuário / });
  await pessoa.click();
  await expect(page.getByRole('button', { name: 'Abrir chamado' })).toHaveCount(0); // falta o endereço
  await page.goto('/?class=SystemPreferenceForm&method=on_edit');
  await page.locator('input[name="mail_support"]').fill('suporte@exemplo.com.br');
  await page.locator('input[name="mail_from"]').fill('sistema@exemplo.com.br');
  await page.getByRole('button', { name: 'Salvar' }).click();
  await expect(page.getByText('Registro salvo')).toBeVisible();
  await page.goto('/?class=WelcomeView');
  await pessoa.click();
  await page.getByRole('button', { name: 'Abrir chamado' }).click();
  await page.locator('input[name="subject"]').fill('A impressora parou');
  await page.locator('[contenteditable="true"]').fill('Não imprime desde ontem.');
  await foto(page, '25-chamado');
  await page.setViewportSize({ width: 390, height: 844 });
  await foto(page, '25-chamado-celular');
  await expect(busca).toBeHidden(); // no celular, a busca é a do menu
  await page.getByRole('button', { name: 'Enviar' }).click();
  await expect(page.getByText('Mensagem enviada')).toBeVisible();
  await expect(page.locator('input[name="subject"]')).toHaveCount(0);
  expect(falhas).toEqual([]);
});

test('manda a foto do perfil, vê no perfil e nos contatos, e tira', async ({ page }) => {
  const falhas = vigiar(page);
  await page.setViewportSize({ width: 1440, height: 900 });
  await entrar(page);
  const desenho = await page.evaluate(() => {
    const tela = Object.assign(document.createElement('canvas'), { width: 900, height: 600 });
    const c = tela.getContext('2d')!;
    const bola = (cor: string, x: number, y: number, r: number) => { c.fillStyle = cor; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); };
    c.fillStyle = '#7fc4a8'; c.fillRect(0, 0, 900, 600);
    bola('#33516b', 450, 700, 270); bola('#4a2f24', 450, 235, 150); bola('#e7b48f', 450, 270, 130);
    return tela.toDataURL('image/png').split(',')[1]!;
  });
  await page.goto('/?class=SystemProfileForm&method=on_edit');
  const envio = page.locator('input[type=file]');
  await envio.setInputFiles({ name: 'eu.png', mimeType: 'image/png', buffer: Buffer.from(desenho, 'base64') });
  await expect(page.getByText('eu.png')).toBeVisible();
  await foto(page, '18d-perfil-foto-enviada');
  await page.getByRole('button', { name: 'Salvar' }).click();
  const retrato = page.locator('.foto-da-pessoa.grande img');
  await expect(retrato).toHaveAttribute('src', /engine\/download/);
  await expect.poll(() => retrato.evaluate((i: HTMLImageElement) => i.naturalWidth)).toBe(256);
  await foto(page, '18e-perfil-com-foto');
  await page.goto('/?class=SystemContactsList');
  await expect(page.locator('.com-foto img[src*=download]')).toHaveCount(1);
  await foto(page, '26-contatos');
  await page.goto('/?class=SystemProfileForm&method=on_edit');
  await page.getByText('Tirar a foto').click();
  await expect(retrato).toHaveAttribute('src', '/stub.png');
  expect(falhas).toEqual([]);
});

/** Aperta e anota por onde a medida passa, quadro a quadro, até parar. */
const caminho = (page: Page, alvo: string, medida: 'x' | 'height', apertar: string) => page.evaluate(async ([a, m, b]) => {
  const passos: number[] = [];
  (document.querySelector(b!) as HTMLElement).click();
  const comeco = performance.now();
  while (performance.now() - comeco < 700) {
    await new Promise((r) => requestAnimationFrame(r));
    const el = document.querySelector(a!);
    if (el) passos.push(Math.round(el.getBoundingClientRect()[m as 'x' | 'height']));
  }
  return passos;
}, [alvo, medida, apertar]);
const noMeio = (passos: number[], a: number, b: number) => passos.filter((p) => p > Math.min(a, b) + 5 && p < Math.max(a, b) - 5).length;

test('com o menu em lista, o submenu abre e fecha pela altura', async ({ page }) => {
  await page.route('**/engine/shell*', async (rota) => { // como has_master_menu = "0"
    const resposta = await rota.fetch();
    const casca = await resposta.json();
    delete casca.layout?.master_menu;
    await rota.fulfill({ response: resposta, json: casca });
  });
  await entrar(page);
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  const itens = page.locator('.menu-grupo ul').first();
  const cheio = (await itens.boundingBox())!.height;
  expect(noMeio(await caminho(page, '.menu-grupo ul', 'height', '.menu-grupo > button'), 0, cheio)).toBeGreaterThan(3);
  await expect(itens).toBeHidden();
  await page.locator('.menu-grupo > button').first().click();
  await expect(itens).toBeVisible();
});

test('o menu, a cortina e os diálogos se movem como na origem', async ({ page }) => {
  await entrar(page);
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  const menu = page.locator('.lateral');
  const area = page.locator('.area');
  const x = async () => Math.round((await area.boundingBox())!.x);

  // computador: a área acompanha o menu, e o menu escondido sai do Tab
  const aberta = await x();
  const recolhendo = await caminho(page, '.area', 'x', '.barra > .barra-botao');
  expect(noMeio(recolhendo, 0, aberta)).toBeGreaterThan(3);
  expect(await x()).toBeLessThanOrEqual(0);
  await expect(menu).toBeHidden();
  expect(noMeio(await caminho(page, '.area', 'x', '.barra > .barra-botao'), 0, aberta)).toBeGreaterThan(3);
  await expect(menu).toBeVisible();
  expect(await x()).toBe(aberta);

  // de fábrica, o menu mestre: o módulo escolhido troca os itens ao lado
  await page.getByRole('navigation', { name: 'Módulos' }).getByRole('button', { name: 'Logs' }).click();
  await expect(page.locator('.menu-titulo')).toContainText('Logs');
  await expect(menu.getByRole('link', { name: 'Log de acesso' })).toBeVisible();
  await expect(menu.getByRole('link', { name: 'Programas' })).toHaveCount(0);

  // celular: gaveta por cima, com o fundo escurecendo
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(menu).toBeHidden();
  expect(noMeio(await caminho(page, '.lateral', 'x', '.barra > .barra-botao'), -276, 0)).toBeGreaterThan(3);
  await expect(menu).toBeInViewport();
  await page.locator('.veu').click({ position: { x: 370, y: 400 } });
  await expect(menu).toBeHidden();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  await page.setViewportSize({ width: 1280, height: 720 });

  // cortina: entra e sai pela direita, e o foco volta sem esperar
  await page.goto('/?class=SystemGroupList');
  const abrir = page.getByRole('link', { name: /Novo|Cadastrar/ }).or(page.getByRole('button', { name: /Novo|Cadastrar/ })).first();
  await abrir.click();
  const cortina = page.locator('dialog.cortina');
  await expect(cortina).toBeVisible();
  expect(await cortina.evaluate((el) => getComputedStyle(el).animationName)).toBe('da-direita');
  await page.waitForTimeout(400);
  await page.getByRole('button', { name: 'Fechar janela' }).click();
  await expect(cortina).toHaveCount(0);
  await expect(page.locator('.cortina.de-saida')).toHaveCount(1);
  await expect(page.locator('.de-saida')).toHaveCount(0);
});

for (const [valor, respeita] of [['0', false], ['1', true]] as const) {
  test(`sistema que pede menos movimento, com respect_reduced_motion = "${valor}"`, async ({ page }) => {
    if (respeita) {
      await page.route('**/engine/shell*', async (rota) => {
        const resposta = await rota.fetch();
        const casca = await resposta.json();
        casca.theme.respect_reduced_motion = true;
        await rota.fulfill({ response: resposta, json: casca });
      });
    }
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await entrar(page);
    expect(await page.evaluate(() => matchMedia('(prefers-reduced-motion: reduce)').matches)).toBe(true);
    const conferir = (passos: number) => (respeita ? expect(passos).toBe(0) : expect(passos).toBeGreaterThan(3));

    // menu: pelo CSS
    const aberta = Math.round((await page.locator('.area').boundingBox())!.x);
    conferir(noMeio(await caminho(page, '.area', 'x', '.barra > .barra-botao'), 0, aberta));
    await expect(page.locator('.lateral')).toBeHidden();

    // cortina: entra pelo CSS e sai pelo JavaScript
    await page.goto('/?class=SystemGroupList');
    await page.getByRole('link', { name: /Novo|Cadastrar/ }).or(page.getByRole('button', { name: /Novo|Cadastrar/ })).first().click();
    const cortina = page.locator('dialog.cortina');
    await expect(cortina).toBeVisible();
    expect(await cortina.evaluate((el) => getComputedStyle(el).animationName)).toBe(respeita ? 'none' : 'da-direita');
    await cortina.evaluate((el) => Promise.all(el.getAnimations().map((a) => a.finished)));
    const saidas = await page.evaluate(async () => {
      (document.querySelector('dialog.cortina [aria-label="Fechar janela"]') as HTMLElement).click();
      let vistas = 0;
      for (let i = 0; i < 10; i++) { await new Promise((r) => requestAnimationFrame(r)); vistas += document.querySelectorAll('.cortina.de-saida').length; }
      return vistas;
    });
    if (respeita) expect(saidas).toBe(0); else expect(saidas).toBeGreaterThan(0);
    await expect(cortina).toHaveCount(0);
    await expect(page.locator('.de-saida')).toHaveCount(0);
  });
}

test('modo escuro da tela e do menu ficam com a pessoa', async ({ page }) => {
  await entrar(page);
  const fundo = (alvo: string) => page.locator(alvo).first().evaluate((el) => getComputedStyle(el).backgroundColor);
  const clara = await fundo('.barra');
  await page.getByRole('switch', { name: 'Modo escuro' }).click();
  await expect(page.getByRole('switch', { name: 'Modo escuro' })).toBeChecked();
  expect(await fundo('.barra')).not.toBe(clara);
  const menuEscuro = await fundo('.lateral');
  await page.getByRole('switch', { name: 'Menu escuro' }).click();
  expect(await fundo('.lateral')).not.toBe(menuEscuro);
  await page.waitForLoadState('networkidle');

  // outro navegador da mesma pessoa: nada guardado nele, vem do servidor
  await page.evaluate(() => localStorage.clear());
  await page.reload();
  await expect(page.getByRole('switch', { name: 'Modo escuro' })).toBeChecked();
  await expect(page.getByRole('switch', { name: 'Menu escuro' })).not.toBeChecked();
  expect(await fundo('.barra')).not.toBe(clara);

  await page.getByRole('switch', { name: 'Modo escuro' }).click();
  await page.getByRole('switch', { name: 'Menu escuro' }).click();
  expect(await fundo('.barra')).toBe(clara);
  await page.waitForLoadState('networkidle');
});

test('filtra os dados do banco por coluna e os arquivos, e vê o servidor', async ({ page }) => {
  const falhas = vigiar(page);
  await entrar(page);
  await page.goto('/?class=SystemDataBrowser&method=on_reload&table=permission.system_program');
  await page.getByRole('textbox', { name: 'Buscar', exact: true }).fill('1');
  await page.getByRole('combobox', { name: 'Na coluna' }).selectOption('id');
  await page.getByRole('button', { name: 'Abrir', exact: true }).click();
  await expect(page.getByText('1 a 1 de 1 registros')).toBeVisible(); // e não o 10, o 11 e o 21

  await page.goto('/?class=SystemFilesDiff');
  await page.getByRole('combobox', { name: 'Situação' }).selectOption({ label: 'Removido' });
  await page.getByRole('button', { name: 'Buscar', exact: true }).last().click();
  await expect(page.getByRole('combobox', { name: 'Situação' })).toHaveValue('R');

  await page.goto('/?class=SystemInformationView');
  for (const parte of ['Memória', 'Uso do processador', 'Discos', 'Placas de rede']) {
    await expect(page.getByText(parte, { exact: true }).first()).toBeVisible();
  }
  expect(falhas).toEqual([]);
});

test('cada gráfico do painel ocupa a coluna inteira, também ao virar tabela e ao estreitar', async ({ page }) => {
  await entrar(page);
  const sobras = () => page.locator('.slot > .grafico').evaluateAll((els) => els.map((el) => {
    const [g, s] = [el.getBoundingClientRect(), el.parentElement!.getBoundingClientRect()];
    return Math.round(Math.abs(g.left - s.left) + Math.abs(g.right - s.right));
  }));
  for (const [classe, quantos] of [['SystemAdministrationDashboard', 2], ['SystemLogDashboard', 4]] as const) {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto(`/?class=${classe}`);
    const alinhados = Array<number>(quantos).fill(0);
    await expect.poll(sobras, classe).toEqual(alinhados);
    await page.setViewportSize({ width: 1000, height: 900 });
    await expect.poll(sobras, `${classe} estreito`).toEqual(alinhados);
    await page.getByRole('button', { name: 'Ver tabela' }).last().click();
    await expect.poll(sobras, `${classe} em tabela`).toEqual(alinhados);
  }
});

test('na grade, blocos de alturas diferentes começam na mesma linha', async ({ page }) => {
  await entrar(page);
  /** Diferença entre os topos dos blocos que dividem uma linha da grade. */
  const degraus = () => page.locator('.linha.grade').evaluateAll((linhas) => linhas.map((l) => [...l.children].filter((s) => s.childElementCount))
    .filter((slots) => slots.length > 1).map((slots) => {
      const topos = slots.map((s) => s.firstElementChild!.getBoundingClientRect().top);
      return Math.round(Math.max(...topos) - Math.min(...topos));
    }));
  for (const classe of ['SystemInformationView', 'SystemLogDashboard']) {
    await page.goto(`/?class=${classe}`);
    await expect(page.locator('.linha.grade').first()).toBeVisible();
    const medidas = await degraus();
    expect(medidas.length, classe).toBeGreaterThan(1);
    expect(medidas, classe).toEqual(medidas.map(() => 0));
  }
});

test('com a senha padrão, em produção, só entra depois de trocar', async ({ page }) => {
  const falhas = vigiar(page);
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/');
  await page.getByRole('textbox', { name: 'Login' }).fill('user');
  await page.locator('input[type=password]').fill('user');
  await page.locator('input[type=password]').blur();
  await expect(page.getByRole('combobox', { name: 'Unidade' }).locator('option').first()).not.toHaveText('');
  await page.getByRole('button', { name: 'Entrar' }).click();
  await expect(page.getByText('Você está usando a senha padrão. Crie a sua para continuar')).toBeVisible();
  await foto(page, '01d-senha-padrao');
  for (const campo of await page.locator('input[type=password]').all()) await campo.fill('Outra#2233');
  await page.getByRole('button', { name: 'Salvar' }).click();
  await expect(page.getByRole('button', { name: 'Usuário Usuário' })).toBeVisible();
  await expect(page.getByRole('region', { name: 'Aviso' })).toHaveCount(0);
  expect(falhas).toEqual([]);
});

test('a unidade fica no formulário de entrada e chega ao sair da senha', async ({ page }) => {
  const falhas = vigiar(page);
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/');
  const campo = page.locator('input[type=password]');
  const unidade = page.getByRole('combobox', { name: 'Unidade' });
  const textos = () => unidade.locator('option').evaluateAll((os) => os.map((o) => o.textContent).filter(Boolean));
  const sair = async () => {
    await campo.focus();
    const [resposta] = await Promise.all([page.waitForResponse((r) => r.url().includes('on_exit_password')), campo.blur()]);
    return resposta;
  };
  const caixas = await Promise.all([campo, unidade, page.getByRole('combobox', { name: 'Idioma' })].map((c) => c.boundingBox()));
  expect(caixas.map((c) => c!.y)).toEqual(caixas.map((c) => c!.y).sort((a, b) => a - b)); // senha, unidade, idioma

  await page.getByRole('textbox', { name: 'Login' }).fill('admin');
  await campo.fill('errada');
  await sair();
  expect(await textos()).toEqual([]);
  await expect(page.locator('dialog[open]')).toHaveCount(0); // senha errada não diz nada aqui

  await campo.fill(senha);
  const resposta = await sair();
  expect(resposta.url()).not.toContain(senha);
  await expect.poll(textos).toEqual(['Unit A', 'Unit B']);
  await expect(unidade.locator('option:checked')).toHaveText('Unit A'); // a primeira já marcada
  await unidade.selectOption({ label: 'Unit B' });
  await sair();
  await expect(unidade.locator('option:checked')).toHaveText('Unit B'); // passar de novo pela senha não troca

  // Enter na senha não sai do campo: o formulário recebe a lista e pede a confirmação
  await page.reload();
  await page.getByRole('textbox', { name: 'Login' }).fill('admin');
  await campo.fill(senha);
  await campo.press('Enter');
  await expect(page.getByText('Escolha a unidade')).toBeVisible();
  await expect(unidade).toBeFocused();
  await expect(unidade.locator('option:checked')).toHaveText('Unit A');
  await foto(page, '01e-unidade-pelo-enter');
  await page.getByRole('button', { name: 'Entrar' }).click();
  await expect(page.getByRole('button', { name: 'Administração' }).first()).toBeVisible();
  await expect(page.getByText('Unit A').first()).toBeVisible();
  expect(falhas).toEqual([]);
});
