import { expect, test } from '@playwright/test';

// Telas de exemplo só existem no servidor falso.
test.skip(!!process.env.NUCLEO_BACKEND, 'só com o servidor falso');

test.beforeEach(({ page }) => {
  page.on('pageerror', (e) => { throw e; });
});

test('campos: busca, seek, editor e envio', async ({ page }) => {
  await page.goto('/?class=ExemploCampos');
  await page.getByRole('combobox', { name: 'Cliente' }).fill('mar');
  await page.getByRole('option', { name: 'Marcos Vieira' }).click();

  await page.getByRole('button', { name: 'Procurar' }).click();
  const janela = page.getByRole('dialog', { name: 'Escolher plano' });
  await janela.getByRole('row', { name: /Completo/ }).getByRole('button', { name: 'Escolher' }).click();
  await expect(janela).toBeHidden();
  await expect(page.getByRole('textbox', { name: 'Nome do plano' })).toHaveValue('Completo');

  await page.getByRole('tab', { name: 'Texto e número' }).click();
  const editor = page.getByRole('textbox', { name: 'Página' });
  await editor.press('Control+End');
  await editor.press('Enter');
  await page.getByRole('button', { name: 'Negrito' }).click();
  await editor.pressSequentially('forte');
  await page.getByRole('button', { name: 'Inserir texto' }).click();
  await expect(editor).toContainText('forte Inserido.');
  await page.getByRole('button', { name: 'Link', exact: true }).click();
  await page.getByRole('textbox', { name: 'Endereço do link' }).fill('exemplo.com.br');
  await page.keyboard.press('Enter');
  await expect(editor.getByRole('link')).toHaveAttribute('href', 'https://exemplo.com.br');

  const envio = page.waitForRequest(/on_save/);
  await page.getByRole('button', { name: 'Salvar' }).click();
  const { data } = (await envio).postDataJSON().form;
  expect(data).toMatchObject({ cidade: '7', cliente: '2', dias: ['seg', 'qua'], plano: '2', valor: '1.234,50', inicio: '22/12/2026 14:30', aceite: '' });
  expect(data.pagina).toMatch(/<b>forte/);
  expect(data.pagina).not.toContain('style');
});

test('listas: linhas, arrastar, arquivo e erro na linha certa', async ({ page }) => {
  await page.goto('/?class=ExemploListas');
  await expect(page.getByText('134,90')).toBeVisible();
  await page.getByRole('button', { name: 'Adicionar linha' }).click();
  await expect(page.getByRole('textbox', { name: 'Produto' }).nth(2)).toBeFocused();
  await page.getByTitle('Arraste para mudar a ordem').nth(2).dragTo(page.getByTitle('Arraste para mudar a ordem').nth(0));
  await expect(page.getByRole('textbox', { name: 'Produto' }).nth(0)).toHaveValue('');
  await page.getByRole('listitem').filter({ hasText: /^Segunda$/ }).dragTo(page.getByRole('listitem').filter({ hasText: /^Quinta$/ }));

  await page.getByLabel('Fotos').setInputFiles({ name: 'foto.png', mimeType: 'image/png', buffer: Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==', 'base64') });
  await expect(page.getByText('foto.png')).toBeVisible();

  await page.getByRole('button', { name: 'Salvar' }).click();
  await expect(page.getByRole('textbox', { name: 'Produto' }).nth(0)).toBeFocused();
  await expect(page.getByText('Informe o produto.')).toBeVisible();
  await page.keyboard.type('Bola');
  const envio = page.waitForRequest(/on_save/);
  await page.getByRole('button', { name: 'Salvar' }).click();
  const { data } = (await envio).postDataJSON().form;
  expect(data.itens.map((i: { produto: string }) => i.produto)).toEqual(['Bola', 'Tapete de ioga', 'Faixa elástica']);
  expect(data).toMatchObject({ contrato: { file_id: 'f1', file_name: 'contrato-assinado.pdf' }, fotos: [{ file_name: 'foto.png' }], livres: ['ter', 'qua'], escolhidos: ['seg', 'qui', 'sex'], permissoes: ['1'] });
});

test('datagrid: edita, filtra e abre o grupo de ações', async ({ page }) => {
  await page.goto('/?class=ExemploGrade');
  await page.getByRole('button', { name: 'Editar Valor: R$ 54,90' }).click();
  await page.keyboard.type('50,00');
  await page.keyboard.press('Enter');
  await expect(page.getByRole('row', { name: /^Subtotal.*109,90/ })).toBeVisible();
  await page.getByRole('row', { name: /Ana Bruno/ }).hover();
  await expect(page.getByRole('tooltip')).toContainText('Cliente desde 2024');
  await page.getByRole('textbox', { name: 'Busca rápida' }).fill('hugo');
  await expect(page.getByRole('row')).toHaveCount(4); // cabeçalho, grupo, registro e total
  await page.getByRole('button', { name: 'Ações' }).click();
  await page.getByRole('button', { name: 'Ver', exact: true }).click();
  await expect(page.getByRole('dialog')).toContainText('Venda 4.');
});

test('recipientes: expansor, menu e página em quadro sem a casca', async ({ page }) => {
  await page.goto('/?class=ExemploRecipientes');
  await page.getByRole('button', { name: 'Filtros' }).click();
  await expect(page.getByPlaceholder('Nome')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByPlaceholder('Nome')).toBeHidden();
  const quadro = page.frameLocator('iframe');
  await expect(quadro.getByRole('heading', { name: 'Vendas por plano' })).toBeVisible();
  await expect(quadro.getByRole('navigation')).toHaveCount(0);
  await page.getByRole('main').getByRole('button', { name: 'Cadastros' }).first().click();
  await page.getByRole('main').getByRole('link', { name: 'Assinantes' }).click();
  await expect(page.getByRole('heading', { name: 'Assinantes' })).toBeVisible();
});

test('campos altos começam na mesma linha, e o rótulo fica na altura do começo do campo', async ({ page }) => {
  await page.goto('/?class=ExemploListas');
  await expect(page.getByText('Escolhidos', { exact: true })).toBeVisible();
  const linhas = await page.locator('.linha.pares-2').evaluateAll((ls) => ls.map((l) => [...l.children].map((s) => s.firstElementChild!.getBoundingClientRect())
    .map((r, i) => (i % 2 ? r.top : r.top + r.height / 2 - 19)))); // 19: metade de um campo comum
  expect(linhas.length).toBeGreaterThan(0);
  for (const topos of linhas) expect(Math.max(...topos) - Math.min(...topos)).toBeLessThanOrEqual(1);
});
