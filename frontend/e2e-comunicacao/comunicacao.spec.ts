import { fileURLToPath } from 'node:url';
import { expect, test, type Page } from '@playwright/test';

const pasta = new URL('../../design/prints-comunicacao/', import.meta.url);
const senha = process.env.APP_E2E_SENHA!;

const foto = async (page: Page, nome: string) => {
  await page.waitForLoadState('networkidle');
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: fileURLToPath(new URL(`${nome}.png`, pasta)), animations: 'disabled' });
  const sobra = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  expect.soft(sobra, `${nome}: rolagem horizontal`).toBeLessThanOrEqual(0);
};
const vigiar = (page: Page) => {
  const falhas: string[] = [];
  page.on('pageerror', (e) => falhas.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error' && !m.text().includes('401')) falhas.push(m.text()); });
  return falhas;
};
const entrar = async (page: Page) => {
  await page.goto('/');
  await page.getByRole('textbox', { name: 'Login' }).fill('admin');
  await page.locator('input[type=password]').fill(senha);
  await page.getByRole('button', { name: 'Entrar' }).click();
  const unidade = page.getByRole('dialog', { name: 'Escolha a unidade' });
  await unidade.getByRole('combobox').selectOption({ label: 'Unidade A' });
  await unidade.getByRole('button', { name: 'Entrar' }).click();
  await expect(unidade).toHaveCount(0);
};
const TELAS = [
  ['01-avisos', 'SystemNotificationList&method=on_reload'], ['02-aviso', 'SystemNotificationFormView&method=on_view&id=1'],
  ['03-mensagens', 'SystemMessageList'], ['04-mensagem', 'SystemMessageFormView&method=on_view&id=3'],
  ['05-escrever', 'SystemMessageForm&method=on_clear'], ['06-contatos', 'SystemContactsList&method=on_reload'],
  ['10-paginas', 'SystemWikiList'], ['11-pagina-cadastro', 'SystemWikiForm&method=on_edit&key=1'], ['12-busca-de-paginas', 'SystemWikiSearchList'],
  ['13-pagina', 'SystemWikiView&method=on_load&key=1'], ['14-noticias-cadastradas', 'SystemPostList'], ['15-noticias', 'SystemPostFeedView'],
  ['16-comentarios', 'SystemPostCommentList&method=on_reload&system_post_id=1'], ['17-agendamentos', 'SystemScheduleList'],
  ['18-agendamento-cadastro', 'SystemScheduleForm&method=on_edit&key=2'],
] as const;

for (const [tamanho, sufixo] of [[{ width: 1440, height: 900 }, ''], [{ width: 390, height: 844 }, '-celular']] as const) {
  test(`todas as telas abrem${sufixo}`, async ({ page }) => {
    const falhas = vigiar(page);
    await page.setViewportSize(tamanho);
    await entrar(page);
    for (const [arquivo, endereco] of TELAS) {
      await page.goto(`/?class=${endereco}`);
      await expect(page.locator('main, [role=dialog]').first()).toBeVisible();
      await foto(page, arquivo + sufixo);
      await expect.soft(page.getByRole('alertdialog'), arquivo).toHaveCount(0);
    }
    expect(falhas).toEqual([]);
  });
}

test('escreve, abre, marca, arquiva e acha na pasta', async ({ page }) => {
  const falhas = vigiar(page);
  await page.setViewportSize({ width: 1440, height: 900 });
  await entrar(page);
  await page.goto('/?class=SystemMessageList');
  await page.getByRole('link', { name: 'Reunião de quinta' }).click();
  await expect(page.getByText('Agenda de janeiro')).toBeVisible();
  await page.getByRole('link', { name: 'Marcadores' }).or(page.getByRole('button', { name: 'Marcadores' })).first().click();
  const janela = page.getByRole('dialog', { name: 'Marcadores' });
  await janela.getByRole('combobox').fill('agenda');
  await janela.getByRole('combobox').press('Enter');
  await foto(page, '07-marcadores');
  await janela.getByRole('button', { name: 'Salvar' }).click();
  await expect(page.getByRole('link', { name: 'agenda', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Arquivar' }).or(page.getByRole('link', { name: 'Arquivar' })).first().click();
  await expect(page.getByRole('cell', { name: /Contrato da Unidade B/ })).toBeVisible();
  await expect(page.getByText('Reunião de quinta')).toHaveCount(0);
  await page.getByRole('link', { name: 'Arquivadas' }).click();
  await expect(page.getByText('Reunião de quinta')).toBeVisible();
  await foto(page, '08-arquivadas');
  expect(falhas).toEqual([]);
});

test('põe o link de outra página, curte e comenta', async ({ page }) => {
  const falhas = vigiar(page);
  await page.setViewportSize({ width: 1440, height: 900 });
  await entrar(page);
  await page.goto('/?class=SystemWikiList');
  await page.getByRole('button', { name: 'Novo' }).or(page.getByRole('link', { name: 'Novo' })).first().click();
  await page.getByRole('textbox', { name: 'Título' }).last().fill('Regras da casa');
  await page.getByText('Pôr link de página').click();
  const janela = page.getByRole('dialog', { name: 'Pôr link de página' });
  await janela.getByRole('combobox').first().click();
  await page.getByRole('option', { name: 'Como pedir férias' }).click();
  await janela.getByRole('textbox').last().fill('veja as férias');
  await foto(page, '19-escolher-pagina');
  await janela.getByRole('button', { name: 'Aplicar' }).click();
  await expect(janela).toHaveCount(0);
  await expect(page.locator('[contenteditable=true]')).toContainText('veja as férias');
  await page.getByRole('tab', { name: 'Grupos' }).click();
  await foto(page, '20-pagina-grupos');
  await page.getByRole('button', { name: 'Salvar' }).click();
  await page.getByRole('link', { name: 'Regras da casa' }).click();
  await page.getByRole('link', { name: 'veja as férias' }).click();
  await expect(page.getByText('Combine a data com a equipe.')).toBeVisible();

  await page.goto('/?class=SystemPostFeedView');
  const noticia = page.locator('.cartao').filter({ hasText: 'Nova unidade' });
  await noticia.getByRole('button', { name: 'Curtir' }).click();
  await expect(noticia.getByText('Curtidas: 2')).toBeVisible();
  await noticia.getByText('Comentários', { exact: true }).click();
  await expect(page.getByText('Boa notícia!')).toBeVisible();
  await foto(page, '21-comentarios-ao-lado');
  await page.getByText('Comentar', { exact: true }).click();
  await page.locator('textarea').fill('Parabéns a todos');
  await page.getByRole('button', { name: 'Salvar' }).click();
  await expect(noticia.getByText('Comentários: 2')).toBeVisible();
  expect(falhas).toEqual([]);
});
