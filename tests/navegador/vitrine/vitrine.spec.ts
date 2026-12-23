import { fileURLToPath } from 'node:url';
import { expect, test, type Page } from '@playwright/test';

const pasta = new URL('../../../design/prints-vitrine/', import.meta.url);

/** Print da página inteira. A janela cresce para o menu fixo ocupar tudo. */
const foto = async (page: Page, nome: string, inteira = true) => {
  const antes = page.viewportSize()!;
  await page.evaluate(() => document.fonts.ready);
  await page.getByText('Carregando').waitFor({ state: 'hidden' });
  if (inteira) await page.setViewportSize({ width: antes.width, height: Math.max(antes.height, await page.evaluate(() => document.documentElement.scrollHeight)) });
  await page.screenshot({ path: fileURLToPath(new URL(`${nome}.png`, pasta)), animations: 'disabled' });
  await page.setViewportSize(antes);
};
const semRolagem = async (page: Page, nome: string) =>
  expect.soft(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), `${nome}: rolagem horizontal`).toBeLessThanOrEqual(0);
const vigiar = (page: Page) => {
  const falhas: string[] = [];
  page.on('pageerror', (e) => falhas.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') falhas.push(m.text()); });
  return falhas;
};
const PAGINAS = [
  ['01-campos', 'Campos'], ['02-banco', 'Campos do banco'], ['03-datagrid', 'Datagrid'], ['04-dialogos', 'Diálogos'],
  ['05-kanban', 'Kanban'], ['06-agenda-e-gantt', 'Agenda e Gantt'], ['07-timeline-e-arvore', 'Timeline e árvore'], ['08-graficos', 'Gráficos'],
] as const;

for (const [tamanho, sufixo] of [[{ width: 1440, height: 900 }, ''], [{ width: 390, height: 844 }, '-celular']] as const) {
  test(`todas as páginas abrem pelo menu${sufixo}`, async ({ page }) => {
    const falhas = vigiar(page);
    await page.setViewportSize(tamanho);
    await page.goto('/');
    for (const [arquivo, rotulo] of PAGINAS) {
      if (sufixo) await page.getByRole('button', { name: 'Abrir ou fechar o menu' }).click();
      const link = page.getByRole('link', { name: rotulo, exact: true });
      const grupo = page.getByRole('button', { name: 'Vitrine' });
      await expect(grupo).toBeVisible(); // antes de o menu chegar, o link também falta, e o clique fecharia o grupo
      if (!(await link.isVisible())) await grupo.click();
      const resposta = page.waitForResponse((r) => r.url().includes('class=Vitrine'));
      await link.click();
      await resposta;
      await page.waitForLoadState('networkidle');
      await foto(page, arquivo + sufixo);
      await semRolagem(page, arquivo + sufixo);
    }
    expect(falhas).toEqual([]);
  });
}

test('formulário, banco, datagrid, diálogos e kanban de ponta a ponta', async ({ page }) => {
  const falhas = vigiar(page);
  await page.setViewportSize({ width: 1440, height: 1000 });
  const dialogo = page.getByRole('dialog');

  await page.goto('/?class=VitrineCampos');
  await page.getByRole('button', { name: 'Salvar' }).click();
  await expect(page.getByText(/O campo Nome é obrigatório/)).toBeVisible();
  await foto(page, '01b-validacao');
  await page.getByRole('button', { name: 'Preencher' }).click();
  await expect(page.getByRole('textbox', { name: 'Nome' })).toHaveValue('Marina Couto');
  for (const [i, aba] of ['Números e datas', 'Escolha', 'Listas', 'Arquivos e aparência', 'Itens'].entries()) {
    await page.getByRole('tab', { name: aba }).click();
    if (aba === 'Escolha') {
      await page.getByLabel('Estado', { exact: true }).selectOption('Santa Catarina');
      await expect(page.getByLabel('Cidade (muda com o estado)')).toContainText('Içara');
    }
    await foto(page, `01${'cdefg'[i]}-aba-${i + 2}`);
  }
  await page.getByRole('button', { name: 'Salvar' }).click();
  await expect(dialogo).toContainText('Marina Couto');
  await expect(dialogo).toContainText('Tapete');
  await foto(page, '01h-o-python-recebeu', false);

  await page.goto('/?class=VitrineBanco');
  await page.getByRole('button', { name: 'Procurar' }).click();
  await dialogo.getByRole('row', { name: /Curitiba/ }).getByRole('button').first().click();
  await expect(dialogo).toBeHidden();
  await expect(page.locator('input[name="nome_da_cidade"]')).toHaveValue('Curitiba');
  await page.getByRole('combobox', { name: 'Cliente (busca)' }).fill('marina couto');
  await page.getByRole('option', { name: 'Marina Couto' }).click();
  await foto(page, '02b-preenchido');
  await page.getByRole('button', { name: 'Enviar' }).click();
  await expect(dialogo).toContainText('327');

  await page.goto('/?class=VitrineVendas');
  await page.getByRole('row', { name: /^.*\b7\b.*Helena Vieira/ }).getByRole('button', { name: 'Mais' }).click();
  await foto(page, '03b-acoes', false);
  await page.getByRole('button', { name: 'Abrir ao lado' }).click();
  await expect(dialogo).toContainText('Pacote Essencial, vendido por');
  await foto(page, '03c-painel-ao-lado', false);
  await page.keyboard.press('Escape');
  await expect(dialogo).toBeHidden();
  await page.getByRole('button', { name: 'Exportar' }).click();
  const baixado = page.waitForEvent('download');
  await page.getByRole('button', { name: 'CSV' }).click();
  expect((await baixado).suggestedFilename()).toMatch(/\.csv$/);
  await page.getByRole('row', { name: /Elisa Ramos/ }).first().getByText('Elisa Ramos').click();
  await page.keyboard.press('Control+A');
  await page.keyboard.type('Elisa Ramos Lima');
  await page.keyboard.press('Enter');
  await expect(page.getByText('Elisa Ramos Lima')).toBeVisible();

  await page.goto('/?class=VitrineDialogos');
  await page.getByRole('button', { name: 'Quando a cobrança sai?' }).click();
  await expect(page.getByText('No dia do vencimento')).toBeVisible();
  await foto(page, '04d-sanfona');
  await page.getByRole('link', { name: 'Pergunta' }).click();
  await foto(page, '04b-pergunta', false);
  await dialogo.getByRole('button', { name: 'Sim' }).click();
  await expect(page.getByText('Resposta: sim')).toBeVisible();
  await page.getByRole('link', { name: 'Pedir um dado' }).click();
  await dialogo.getByRole('textbox').fill('Nina');
  await dialogo.getByRole('button', { name: 'Confirmar' }).click();
  await expect(page.getByText('Olá, Nina!')).toBeVisible();
  await dialogo.getByRole('button', { name: 'OK' }).click();
  await page.getByRole('link', { name: 'Janela', exact: true }).click();
  await expect(dialogo).toContainText('Detalhes da venda');
  await foto(page, '04c-janela', false);
  await dialogo.getByRole('link', { name: 'Fechar', exact: true }).click();
  await expect(dialogo).toBeHidden();

  await page.goto('/?class=VitrineKanban');
  const gravou = page.waitForResponse((r) => r.url().includes('on_mover'));
  await page.getByRole('listitem').filter({ hasText: 'Quer visita à noite' }).first().dragTo(page.getByRole('listitem').filter({ hasText: 'Helena Vieira' }));
  await gravou;
  await page.reload();
  await expect(page.getByRole('region', { name: 'Fechado' })).toContainText('Quer visita à noite');
  expect(falhas).toEqual([]);
});
