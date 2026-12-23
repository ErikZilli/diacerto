// Tira os prints de design/prints-nucleo. Uso: npm run dev em um terminal, npm run prints em outro.
import { chromium } from '@playwright/test';

const destino = new URL('../../../design/prints-nucleo/', import.meta.url);
const base = process.env.URL_DO_APP ?? 'http://127.0.0.1:5180';
const navegador = await chromium.launch();
const nome = (arquivo) => decodeURIComponent(new URL(arquivo, destino).pathname).replace(/^\/(\w:)/, '$1');

async function abrir(viewport, deviceScaleFactor, sufixo) {
  const page = await navegador.newPage({ viewport, deviceScaleFactor });
  // A janela cresce até o tamanho da página: assim o menu lateral, que é fixo, ocupa o print inteiro.
  const foto = async (n, inteira = true) => {
    await page.evaluate(() => document.fonts.ready);
    if (inteira) await page.setViewportSize({ width: viewport.width, height: Math.max(viewport.height, await page.evaluate(() => document.documentElement.scrollHeight)) });
    await page.screenshot({ path: nome(`${n}${sufixo}.png`) });
    await page.setViewportSize(viewport);
  };
  const ir = async (url, titulo) => { await page.goto(base + url); await page.getByRole('heading', { name: titulo, exact: true }).waitFor(); };
  return { page, foto, ir };
}

// Computador e celular ao mesmo tempo.
await Promise.all([[{ width: 1440, height: 900 }, 1.5, ''], [{ width: 390, height: 844 }, 2, '-celular']].map(async ([viewport, escala, sufixo]) => {
  const { page, foto, ir } = await abrir(viewport, escala, sufixo);
  await ir('/', 'Clientes');
  await foto('01-lista');
  await ir('/?class=ClienteForm&method=on_edit&id=327', 'Editar cliente');
  await foto('02-formulario');
  await page.getByRole('textbox', { name: 'E-mail' }).fill('');
  await page.getByRole('button', { name: 'Salvar' }).click();
  await page.getByText(/O campo E-mail é obrigatório/).waitFor();
  await foto('03-validacao');
  await ir('/?class=ExemploComponentes', 'Campos');
  await foto('04-componentes');
  await page.getByRole('button', { name: 'Toasts' }).click();
  await page.getByRole('button', { name: 'Pergunta' }).click();
  await page.getByRole('dialog').waitFor();
  await foto('05-pergunta-e-toasts', false);
  for (const [n, classe, titulo] of [['07-campos', 'ExemploCampos', 'Todos os campos'], ['08-listas', 'ExemploListas', 'Venda'], ['09-datagrid', 'ExemploGrade', 'Vendas por pacote'], ['10-recipientes', 'ExemploRecipientes', 'Recipientes']]) {
    await ir(`/?class=${classe}`, titulo);
    if (n === '10-recipientes') await page.frameLocator('iframe').getByText('Subtotal').first().waitFor();
    await foto(n);
    if (n === '07-campos') {
      await page.getByRole('combobox', { name: 'Cidade' }).click();
      await foto('07b-combo', false);
      await page.keyboard.press('Escape');
      await page.getByRole('button', { name: 'Procurar' }).click();
      await page.getByRole('dialog').waitFor();
      await foto('07c-seek', false);
      await page.getByRole('button', { name: 'Fechar janela' }).click();
      await page.getByRole('tab', { name: 'Texto e número' }).click();
      await foto('07d-texto');
    }
    if (n === '09-datagrid') {
      await page.getByRole('row', { name: /Elisa/ }).getByRole('button', { name: 'Ações' }).click();
      await foto('09b-acoes', false);
    }
  }
  for (const [n, classe, texto] of [['11-pecas', 'ExemploPecas', 'Peças simples'], ['12-quadro', 'ExemploQuadro', 'Contato'], ['13-agenda', 'ExemploAgenda', 'Dezembro 2026'], ['14-graficos', 'ExemploGraficos', null], ['15-extras', 'ExemploExtras', 'Dados do cadastro']]) {
    if (texto) await ir(`/?class=${classe}`, texto);
    else { await page.goto(`${base}/?class=${classe}`); await page.getByRole('figure').first().waitFor(); }
    if (n === '11-pecas') await page.getByRole('img', { name: /Código de barras/ }).waitFor();
    await foto(n);
    if (n === '12-quadro') { await page.getByRole('button', { name: 'Mover Joana Prates' }).click(); await foto('12b-mover', false); }
    if (n === '13-agenda') { await page.getByRole('button', { name: 'Semana', exact: true }).click(); await foto('13b-semana', false); await page.getByRole('button', { name: 'Lista', exact: true }).click(); await foto('13c-lista', false); }
    if (n === '15-extras') {
      await page.getByLabel('Cidade').pressSequentially('Içara, fo');
      await page.getByRole('option', { name: 'Forquilhinha' }).waitFor();
      await foto('15b-sugestoes', false);
      await page.keyboard.press('Escape');
      await page.getByRole('combobox', { name: 'Outro setor' }).click();
      await foto('15c-grupos', false);
      await page.keyboard.press('Escape');
    }
    if (n === '14-graficos') { await page.getByRole('group', { name: /Receita por pacote/ }).hover(); await foto('14b-dica', false); }
    const largo = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    if (largo > 0) console.warn(`${n}: rolagem horizontal de ${largo}px${sufixo}`);
  }
  if (sufixo) {
    await ir('/', 'Clientes');
    await page.getByRole('button', { name: 'Abrir ou fechar o menu' }).click();
    await foto('06-menu', false);
  }
  const sobra = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  if (sobra > 0) console.warn(`Rolagem horizontal de ${sobra}px${sufixo}`);
}));
await navegador.close();
