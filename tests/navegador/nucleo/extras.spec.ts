import { expect, test } from '@playwright/test';

// Seção 19 do contrato. A tela de exemplo só existe no servidor falso.
test.skip(!!process.env.NUCLEO_BACKEND, 'só com o servidor falso');
test.beforeEach(async ({ page }) => {
  page.on('pageerror', (e) => { throw e; });
  await page.goto('/?class=ExemploExtras');
});

test('formulário: sugestões, máscara, linha escondida, linhas da lista e recolher', async ({ page }) => {
  const clicar = (nome: string) => page.getByRole('button', { name: nome, exact: true }).click();
  await page.getByLabel('Cidade').pressSequentially('Içara, cri');
  await page.getByRole('option', { name: 'Criciúma' }).click();
  await expect(page.getByLabel('Cidade')).toHaveValue('Içara, Criciúma');
  await clicar('Usar CNPJ');
  await expect(page.getByLabel('Documento')).toHaveValue('12.345.678/901');
  await expect(page.getByLabel('Responsável')).toBeHidden();
  await clicar('Mostrar responsável');
  await expect(page.getByLabel('Responsável')).toBeVisible();
  const linhas = page.getByRole('group', { name: 'Horários' }).getByRole('button', { name: 'Tirar linha' });
  await clicar('Mais dois horários');
  await expect(linhas).toHaveCount(3);
  await clicar('Limpar horários');
  await expect(linhas).toHaveCount(1);
  await clicar('Mostrar campos');
  await expect(page.getByLabel('Cidade')).toBeHidden();
});

test('janela fecha pelo botão e manda os dados', async ({ page }) => {
  await page.getByRole('button', { name: 'Cancelar pedido' }).click();
  await page.getByRole('dialog').getByLabel('Motivo').fill('Mudou de cidade');
  const pedido = page.waitForRequest((r) => r.url().includes('on_motivo'));
  await page.getByRole('button', { name: 'Confirmar' }).click();
  expect((await pedido).postDataJSON().form).toEqual({ name: 'form_motivo', data: { motivo: 'Mudou de cidade' } });
  await expect(page.getByRole('dialog')).toHaveCount(0);
  await expect(page.getByText('Pedido cancelado')).toBeVisible();
});

test('grade: linhas pelo servidor e título fixo na rolagem', async ({ page }) => {
  for (const nome of ['Incluir', 'Trocar o 1', 'Tirar o 2']) await page.getByRole('button', { name: nome }).click();
  const grade = page.locator('#grade_extras');
  await expect(grade.getByText('Ana Prado Lima')).toBeVisible();
  await expect(grade.getByText('Bruno Reis')).toHaveCount(0);
  await grade.getByText('Iara Campos').scrollIntoViewIfNeeded();
  const [caixa, titulo] = [await grade.boundingBox(), await grade.getByRole('columnheader', { name: 'Nome' }).boundingBox()];
  expect(Math.abs(titulo!.y - caixa!.y)).toBeLessThan(3);
});
