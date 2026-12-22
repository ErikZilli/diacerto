import { expect, test } from '@playwright/test';

test('lista, busca, edita com validação, salva e exclui', async ({ page }) => {
  const falhas: string[] = [];
  page.on('pageerror', (e) => falhas.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') falhas.push(m.text()); });

  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Assinantes' })).toBeVisible();
  await expect(page.getByText('1 a 10 de 603 registros')).toBeVisible();

  // Página 2 e ordenação
  await page.getByRole('button', { name: 'Página 2' }).click();
  await expect(page.getByText('11 a 20 de 603 registros')).toBeVisible();
  await page.getByRole('columnheader', { name: 'Id' }).getByRole('button').click();
  await expect(page.getByRole('columnheader', { name: 'Id' })).toHaveAttribute('aria-sort', 'ascending');

  // Busca com Enter
  await page.getByRole('textbox', { name: 'Nome' }).fill('marina couto');
  await page.getByRole('textbox', { name: 'Nome' }).press('Enter');
  await expect(page.getByText('1 a 1 de 1 registros')).toBeVisible();

  // Edita: o erro aparece no campo e nada se perde
  await page.getByRole('row', { name: /Marina Couto/ }).getByRole('button', { name: 'Editar' }).click();
  await expect(page.getByRole('heading', { name: 'Editar assinante' })).toBeVisible();
  await expect(page.getByRole('textbox', { name: 'Cadastro' })).toHaveValue('23/05/2026');
  await page.getByRole('textbox', { name: 'Nome' }).fill('Marina Couto Lima');
  await page.getByRole('textbox', { name: 'E-mail' }).fill('');
  await page.getByRole('tab', { name: 'Assinatura' }).click();
  await page.getByRole('button', { name: 'Salvar' }).click();
  await expect(page.getByRole('textbox', { name: 'E-mail' })).toBeFocused();
  await expect(page.getByText('O campo E-mail é obrigatório.')).toBeVisible();
  await page.getByRole('textbox', { name: 'E-mail' }).fill('marina@exemplo.com.br');
  await page.getByRole('textbox', { name: 'Telefone' }).fill('48911112222');
  await expect(page.getByRole('textbox', { name: 'Telefone' })).toHaveValue('(48) 91111-2222');
  await page.getByRole('button', { name: 'Salvar' }).click();
  await expect(page.getByText('Registro salvo.')).toBeVisible();

  // O filtro continua na sessão e a mudança aparece
  const linha = page.getByRole('row', { name: /Marina Couto Lima/ });
  await expect(linha).toBeVisible();

  // Voltar e recarregar reabrem o formulário pelo endereço
  await page.goBack();
  await expect(page.getByRole('textbox', { name: 'Nome' })).toHaveValue('Marina Couto Lima');
  await page.reload();
  await expect(page.getByRole('textbox', { name: 'Telefone' })).toHaveValue('(48) 91111-2222');
  await page.getByRole('button', { name: 'Voltar' }).click();

  // Exclui com pergunta
  await linha.getByRole('button', { name: 'Excluir' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Não' }).click();
  await expect(linha).toBeVisible();
  await linha.getByRole('button', { name: 'Excluir' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Excluir' }).click();
  await expect(page.getByText('Registro excluído.')).toBeVisible();
  await expect(page.getByText(/Nenhum registro encontrado/)).toBeVisible();
  expect(falhas).toEqual([]);
});
