// Tira os prints de design/prints-nucleo. Uso: npm run dev em um terminal, npm run prints em outro.
import { chromium } from '@playwright/test';

const destino = new URL('../../design/prints-nucleo/', import.meta.url);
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

for (const [viewport, escala, sufixo] of [[{ width: 1440, height: 900 }, 1.5, ''], [{ width: 390, height: 844 }, 2, '-celular']]) {
  const { page, foto, ir } = await abrir(viewport, escala, sufixo);
  await ir('/', 'Assinantes');
  await foto('01-lista');
  await ir('/?class=AssinanteForm&method=on_edit&id=327', 'Editar assinante');
  await foto('02-formulario');
  await page.getByRole('textbox', { name: 'E-mail' }).fill('');
  await page.getByRole('button', { name: 'Salvar' }).click();
  await page.getByText('O campo E-mail é obrigatório.').waitFor();
  await foto('03-validacao');
  await ir('/?class=ExemploComponentes', 'Campos');
  await foto('04-componentes');
  await page.getByRole('button', { name: 'Toasts' }).click();
  await page.getByRole('button', { name: 'Pergunta' }).click();
  await page.getByRole('dialog').waitFor();
  await foto('05-pergunta-e-toasts', false);
  if (sufixo) {
    await ir('/', 'Assinantes');
    await page.getByRole('button', { name: 'Abrir ou fechar o menu' }).click();
    await foto('06-menu', false);
  }
  const sobra = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  if (sobra > 0) console.warn(`Rolagem horizontal de ${sobra}px${sufixo}`);
}
await navegador.close();
