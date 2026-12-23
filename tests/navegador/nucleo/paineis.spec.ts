import { expect, test, type Page } from '@playwright/test';

// Telas de exemplo só existem no servidor falso.
test.skip(!!process.env.NUCLEO_BACKEND, 'só com o servidor falso');
// Tudo cabe na tela: se a página rola com o botão do mouse apertado, o Chrome não começa o arraste.
test.use({ viewport: { width: 1440, height: 1200 } });
test.beforeEach(({ page }) => { page.on('pageerror', (e) => { throw e; }); });

const puxar = async (page: Page, x: number, y: number, dx: number, dy: number) => {
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + dx / 2, y + dy / 2, { steps: 4 });
  await page.mouse.move(x + dx, y + dy, { steps: 4 });
  await page.mouse.up();
};
const params = async (page: Page, metodo: string, fazer: () => Promise<unknown>) => {
  const pedido = page.waitForRequest((r) => r.url().includes(metodo));
  await fazer();
  return (await pedido).postDataJSON().params;
};

test('kanban: arrasta cartão com o mouse', async ({ page }) => {
  await page.goto('/?class=ExemploQuadro');
  const enviado = await params(page, 'on_item', () => page.getByRole('listitem').filter({ hasText: 'Joana Prates' }).first().dragTo(page.getByRole('listitem').filter({ hasText: 'Rita Moura' })));
  expect(enviado).toEqual({ id: '1', key: '1', stage_id: 'fechado', order: ['1', '6'] });
  await expect(page.getByRole('region', { name: 'Fechado' })).toContainText('Joana Prates');
});

test('agenda: arrasta no mês, move e estica na semana, sem clique fantasma', async ({ page }) => {
  await page.goto('/?class=ExemploAgenda');
  const doMes = await params(page, 'on_mudar', () => page.getByRole('button', { name: /^Avaliação/ }).dragTo(page.getByRole('cell').filter({ has: page.getByRole('button', { name: '30 de dezembro de 2026' }) })));
  expect(doMes).toMatchObject({ id: 2, start_time: '2026-12-30T14:00:00', end_time: '2026-12-30T15:30:00' });

  await page.getByRole('button', { name: 'Semana', exact: true }).click();
  const reuniao = page.getByRole('button', { name: /^Reunião/ });
  const daSemana = await params(page, 'on_mudar', () => reuniao.dragTo(page.getByRole('button', { name: '21 de dezembro de 2026, 11:00' }), { sourcePosition: { x: 20, y: 5 } }));
  expect(daSemana).toMatchObject({ start_time: '2026-12-21T11:00:00', end_time: '2026-12-21T12:30:00' });

  const cliques: string[] = [];
  page.on('request', (r) => { if (/on_evento|on_dia/.test(r.url())) cliques.push(r.url()); });
  const caixa = (await reuniao.boundingBox())!;
  const esticado = await params(page, 'on_mudar', () => puxar(page, caixa.x + 30, caixa.y + caixa.height - 3, 0, 48));
  expect(esticado).toMatchObject({ start_time: '2026-12-21T11:00:00', end_time: '2026-12-21T13:30:00' });
  await expect.poll(async () => Math.round((await reuniao.boundingBox())!.height - caixa.height)).toBe(48);
  expect(cliques).toEqual([]);
});

test('gantt: move e estica a barra', async ({ page }) => {
  await page.goto('/?class=ExemploAgenda');
  const barra = page.getByRole('button', { name: /^Pintura/ });
  await barra.scrollIntoViewIfNeeded();
  const caixa = (await barra.boundingBox())!;
  expect(await params(page, 'on_mudar', () => puxar(page, caixa.x + 100, caixa.y + 10, 118, 0))).toMatchObject({ start_time: '2026-12-24T00:00:00', end_time: '2026-12-29T00:00:00' });
  const nova = (await barra.boundingBox())!;
  expect(nova.x - caixa.x).toBeCloseTo(120, 0);
  expect(await params(page, 'on_mudar', () => puxar(page, nova.x + nova.width - 3, nova.y + 10, -60, 0))).toMatchObject({ start_time: '2026-12-24T00:00:00', end_time: '2026-12-28T00:00:00' });
});

test('gráficos: dica no mouse e tabela', async ({ page }) => {
  await page.goto('/?class=ExemploGraficos');
  const figura = page.getByRole('figure', { name: 'Receita por pacote' });
  const area = figura.getByRole('group');
  const caixa = (await area.boundingBox())!;
  await area.hover({ position: { x: caixa.width * 0.42, y: 120 } });
  await expect(figura.getByRole('status')).toContainText(/Set.*R\$ 17\.900,00.*sem dado/);
  await figura.getByRole('button', { name: 'Ver tabela' }).click();
  await expect(figura.getByRole('row')).toHaveCount(7);
});
