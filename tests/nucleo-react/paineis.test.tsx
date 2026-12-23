import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import jsQR from 'jsqr';
import { describe, expect, it, vi } from 'vitest';
import type { No, Resposta } from '../../lib/nucleo-react/engine/contrato.ts';
import { faixa, reduzir } from '../../lib/nucleo-react/ui/chart/escala.ts';
import { corSegura, tintaSobre } from '../../lib/nucleo-react/util/estilo.ts';
import { diasEntre, isoHora, lerDia, somarDias } from '../../lib/nucleo-react/util/dia.ts';
import { abrir, no, pagina, soComandos } from './apoio.tsx';

const x = (method: string, extra = {}) => ({ class: 'X', method, static: true, ...extra });
const ultimo = (t: ReturnType<typeof abrir>) => t.pedidos.at(-1)!;
async function mostrar(peca: No, ...respostas: Resposta[]) {
  const t = abrir(pagina([peca, no('TElement', { tag: 'p' }, ['pronto'])]), ...respostas, soComandos());
  await screen.findByText('pronto');
  return t;
}
const dataTransfer = { setData: vi.fn(), effectAllowed: '' };
const arrastar = (de: Element, para: Element) => { fireEvent.dragStart(de, { dataTransfer }); fireEvent.drop(para, { dataTransfer }); };

describe('ajudas', () => {
  it('cor, dia e escala', () => {
    expect([corSegura('#2b6cd0'), corSegura('red'), corSegura('url(//x)'), corSegura('red;top:0')]).toEqual(['#2b6cd0', 'red', undefined, undefined]);
    expect([tintaSobre('#ffc63d'), tintaSobre('#235bb3'), tintaSobre('#fff')]).toEqual(['#191919', '#fff', '#191919']);
    expect(isoHora(lerDia('2026-12-22 14:30:00')!)).toBe('2026-12-22T14:30:00');
    expect(lerDia('ontem')).toBeNull();
    expect(diasEntre(lerDia('2026-02-27')!, somarDias(lerDia('2026-02-27')!, 5))).toBe(5);
    expect(faixa([3, 97]).marcas).toEqual([0, 20, 40, 60, 80, 100]);
    expect(faixa([-12, 30]).marcas[0]).toBeLessThanOrEqual(-12);
    expect(faixa([0.02, 0.05]).marcas.at(-1)).toBeGreaterThanOrEqual(0.05);
    expect(faixa([]).marcas.length).toBeGreaterThan(1);
    expect(reduzir(Array.from({ length: 10 }, (_, i) => ({ name: `f${i}`, value: 1 })))).toHaveLength(8);
  });
});

describe('códigos', () => {
  it('QR lido de volta dá o mesmo texto', async () => {
    const texto = 'https://exemplo.com.br/pagar?id=Olá+çã';
    await mostrar(no('TQRCodeDisplay', { value: texto, height: 200 }));
    const svg = await screen.findByRole('img', { name: `QR Code: ${texto}` });
    const lado = Number(svg.getAttribute('viewBox')!.split(' ')[2]);
    const escala = 4;
    const pixels = new Uint8ClampedArray((lado * escala) ** 2 * 4).fill(255);
    for (const m of svg.querySelector('path')!.getAttribute('d')!.matchAll(/M(\d+) (\d+)h(\d+)/g)) {
      const [cx, cy, w] = m.slice(1).map(Number) as [number, number, number];
      for (let py = cy * escala; py < (cy + 1) * escala; py++) for (let px = cx * escala; px < (cx + w) * escala; px++) pixels.fill(0, (py * lado * escala + px) * 4, (py * lado * escala + px) * 4 + 3);
    }
    expect(jsQR(pixels, lado * escala, lado * escala)?.data).toBe(texto);
  });

  it.each([['ean13', '7891234567895'], ['code128', 'ABC-123'], ['code39', 'ABC123'], ['inter25', '123456'], ['codabar', 'A12345B'], ['upca', '123456789012'], ['pharma', '1234']])('código de barras %s', async (barcode_type, value) => {
    await mostrar(no('TBarcodeDisplay', { value, barcode_type }));
    expect((await screen.findByRole('img', { name: `Código de barras: ${value}` })).querySelector('path')!.getAttribute('d')!.length).toBeGreaterThan(50);
  });

  it('valor inválido vira aviso', async () => {
    await mostrar(no('TBarcodeDisplay', { value: 'abc', barcode_type: 'ean13' }));
    expect(await screen.findByText(/não serve para ean13/)).toBeInTheDocument();
  });
});

describe('gráficos', () => {
  const comum = { title: 'Receita', number_prefix: 'R$', numeric_mask: { decimals: 2, decimal_separator: ',', thousand_separator: '.' } };

  it.each(['TBarChart', 'TLineChart'])('%s: legenda, tabela com todos os valores e sem dado diferente de zero', async (tipo) => {
    const t = await mostrar(no(tipo, { ...comum, x_labels: ['Out', 'Nov'], datasets: [{ name: 'Pix', data: ['1234.5', null] }, { name: 'Cartão', data: [0, 10] }] }));
    const figura = screen.getByRole('figure', { name: 'Receita' });
    expect(within(figura).getByRole('list', { name: 'Séries' })).toHaveTextContent('PixCartão');
    await t.usuario.click(within(figura).getByRole('button', { name: 'Ver tabela' }));
    const linhas = within(figura).getAllByRole('row').map((r) => [...r.children].map((c) => c.textContent));
    expect(linhas).toEqual([['', 'Pix', 'Cartão'], ['Out', 'R$ 1.234,50', 'R$ 0,00'], ['Nov', 'sem dado', 'R$ 10,00']]);
  });

  it('dica pelo teclado mostra o valor de cada série', async () => {
    await mostrar(no('TLineChart', { ...comum, x_labels: ['Out', 'Nov'], datasets: [{ name: 'Pix', data: [1, 2] }, { name: 'Cartão', data: [3, 4] }] }));
    const area = screen.getByRole('group', { name: /setas/ });
    fireEvent.focus(area);
    fireEvent.keyDown(area, { key: 'ArrowRight' });
    expect(screen.getByRole('status', { name: 'Valores' })).toHaveTextContent('NovPixR$ 2,00CartãoR$ 4,00');
  });

  it('passou de 8 séries, avisa e a tabela mostra todas', async () => {
    const t = await mostrar(no('TBarChart', { title: 'Muitas', x_labels: ['A'], datasets: Array.from({ length: 10 }, (_, i) => ({ name: `S${i}`, data: [i] })) }));
    expect(screen.getByText(/8 de 10 séries/)).toBeInTheDocument();
    await t.usuario.click(screen.getByRole('button', { name: 'Ver tabela' }));
    expect(screen.getAllByRole('columnheader')).toHaveLength(10);
  });

  it('TPieChart mostra parte e total; TNumericIndicator formata', async () => {
    const { container } = await mostrar(no('TVBox', {}, [
      no('TPieChart', { title: 'Pacotes', donut: true, slices: [{ name: 'A', value: 3 }, { name: 'B', value: 1 }, { name: 'C', value: 0 }] }),
      no('TPieChart', { title: 'Um só', slices: [{ name: 'A', value: 3 }] }),
      no('TNumericIndicator', { ...comum, value: '1234.5', icon: 'fas:coins' }),
    ]));
    expect(screen.getByRole('figure', { name: 'Pacotes' })).toHaveTextContent('75%');
    expect(container.querySelectorAll('.fatia')).toHaveLength(3);
    expect(screen.getByText('R$ 1.234,50')).toBeInTheDocument();
  });

  it('sem dado nenhum não quebra', async () => {
    await mostrar(no('TVBox', {}, [no('TBarChart', { title: 'Vazio' }), no('TPieChart', { title: 'Vazia', slices: [{ name: 'A', value: 0 }] })]));
    expect(screen.getAllByText('Sem dados para mostrar.')).toHaveLength(2);
  });
});

describe('TKanban', () => {
  const quadro = (extra = {}) => no('TKanban', {
    stages: [
      { id: 'a', title: 'Contato', items: [{ id: 1, title: 'Joana', children: ['x'], actions: [x('on_edit', { params: { id: 1 } })] }, { id: 2, title: 'Pedro', actions: [null] }], shortcuts: [{ label: 'Novo', action: x('on_novo') }], actions: [{ label: 'Renomear', action: x('on_ren') }] },
      { id: 'b', title: 'Fechado', items: [{ id: 3, title: 'Lia' }] },
    ],
    item_actions: [{ label: 'Editar', icon: 'far:edit' }], item_drop_action: x('on_item'), stage_drop_action: x('on_etapa'), ...extra,
  });
  const etapa = (nome: string) => screen.getByRole('region', { name: nome });

  it('arrasta cartão entre etapas e manda a ordem nova', async () => {
    const t = await mostrar(quadro());
    arrastar(screen.getByText('Joana').closest('li')!, screen.getByText('Lia').closest('li')!);
    await waitFor(() => expect(ultimo(t).corpo.params).toEqual({ id: '1', key: '1', stage_id: 'b', order: ['1', '3'] }));
    expect(within(etapa('Fechado')).getByText('Joana')).toBeInTheDocument();
    arrastar(screen.getByText('Pedro').closest('li')!, etapa('Fechado'));
    await waitFor(() => expect(ultimo(t).corpo.params).toMatchObject({ order: ['1', '3', '2'] }));
  });

  it('move cartão pelo menu e etapa por arraste', async () => {
    const t = await mostrar(quadro());
    await t.usuario.click(screen.getByRole('button', { name: 'Mover Joana' }));
    await t.usuario.click(screen.getByRole('button', { name: 'Fechado' }));
    await waitFor(() => expect(ultimo(t).corpo.params).toMatchObject({ stage_id: 'b', order: ['3', '1'] }));
    arrastar(within(etapa('Fechado')).getByRole('heading', { name: 'Fechado' }).closest('header')!, etapa('Contato'));
    await waitFor(() => expect(ultimo(t).corpo.params).toEqual({ id: 'b', key: 'b', stage_id: 'b', order: ['b', 'a'] }));
  });

  it('ações do cartão, da etapa e atalho', async () => {
    const t = await mostrar(quadro());
    expect(screen.getAllByRole('button', { name: 'Editar' })).toHaveLength(1);
    await t.usuario.click(screen.getByRole('button', { name: 'Novo' }));
    await waitFor(() => expect(ultimo(t).method).toBe('on_novo'));
    await t.usuario.click(screen.getByRole('button', { name: 'Ações de Contato' }));
    await t.usuario.click(screen.getByRole('button', { name: 'Renomear' }));
    await waitFor(() => expect(ultimo(t).method).toBe('on_ren'));
  });

  it('sem ação de soltar, nada arrasta', async () => {
    await mostrar(quadro({ item_drop_action: null, stage_drop_action: null }));
    expect(document.querySelector('.kanban [draggable]')).toBeNull();
    expect(screen.queryByRole('button', { name: 'Mover Joana' })).toBeNull();
  });
});

describe('TFullCalendar', () => {
  const agenda = (extra = {}) => no('TFullCalendar', {
    current_date: '2026-12-22', event_click_action: x('on_evento'), day_click_action: x('on_dia'), event_update_action: x('on_mudar'),
    events: [{ id: 1, title: 'Visita', start: '2026-12-22T14:00:00', end: '2026-12-22T15:00:00', color: '#1d7f50' }, { id: 2, title: 'Recesso', start: '2026-12-24', end: '2026-12-26' }], ...extra,
  });

  it('mês: clica no evento e no dia, e arrasta mantendo a hora', async () => {
    const t = await mostrar(agenda());
    expect(screen.getByRole('heading', { name: 'Dezembro 2026' })).toBeInTheDocument();
    await t.usuario.click(screen.getByRole('button', { name: /^Visita/ }));
    await waitFor(() => expect(ultimo(t).corpo.params).toEqual({ id: 1, key: 1, view: 'month' }));
    await t.usuario.click(screen.getByRole('button', { name: '10 de dezembro de 2026' }));
    await waitFor(() => expect(ultimo(t).corpo.params).toEqual({ date: '2026-12-10', view: 'month' }));
    arrastar(screen.getByRole('button', { name: /^Visita/ }), screen.getByRole('button', { name: '29 de dezembro de 2026' }).closest('.dia-do-mes')!);
    await waitFor(() => expect(ultimo(t).corpo.params).toEqual({ id: 1, key: 1, start_time: '2026-12-29T14:00:00', end_time: '2026-12-29T15:00:00' }));
  });

  it('semana: teclado move e estica; clique no horário manda data e hora', async () => {
    const t = await mostrar(agenda({ default_view: 'agendaWeek', min_time: '08:00:00', max_time: '20:00:00' }));
    const visita = screen.getByRole('button', { name: /^Visita/ });
    fireEvent.keyDown(visita, { key: 'ArrowDown', altKey: true });
    await waitFor(() => expect(ultimo(t).corpo.params).toMatchObject({ start_time: '2026-12-22T14:30:00', end_time: '2026-12-22T15:30:00' }));
    fireEvent.keyDown(screen.getByRole('button', { name: /^Visita/ }), { key: 'ArrowDown', altKey: true, shiftKey: true });
    await waitFor(() => expect(ultimo(t).corpo.params).toMatchObject({ start_time: '2026-12-22T14:30:00', end_time: '2026-12-22T16:00:00' }));
    await t.usuario.click(screen.getByRole('button', { name: '23 de dezembro de 2026, 09:00' }));
    await waitFor(() => expect(ultimo(t).corpo.params).toEqual({ date: '2026-12-23T09:00:00', view: 'agendaWeek' }));
  });

  it('reload_action busca o intervalo e troca ao avançar; dias desligados somem', async () => {
    const lista = (title: string): Resposta => ({ version: 1, page: null, commands: [], errors: null, data: [{ id: 9, title, start: '2026-12-08T10:00:00' }] });
    const t = await mostrar(agenda({ reload_action: { class: 'X', method: 'on_eventos' }, enabled_days: [1, 2, 3, 4, 5] }), lista('Do servidor'), soComandos());
    await screen.findByRole('button', { name: /^Do servidor/ });
    expect(ultimo(t).corpo.params).toEqual({ start: '2026-11-29', end: '2027-01-03' });
    expect(screen.queryByText('Visita')).toBeNull();
    expect(screen.getAllByRole('columnheader')).toHaveLength(5);
    await t.usuario.click(screen.getByRole('button', { name: 'Próximo' }));
    await waitFor(() => expect(ultimo(t).corpo.params).toMatchObject({ start: '2026-12-27' }));
    expect(screen.getByRole('heading', { name: 'Janeiro 2027' })).toBeInTheDocument();
  });

  it('lista da semana e recusa de mover', async () => {
    const t = await mostrar(agenda({ default_view: 'listWeek', event_update_action: null }));
    expect(screen.getByText('14:00 às 15:00')).toBeInTheDocument();
    fireEvent.keyDown(screen.getByRole('button', { name: /^Visita/ }), { key: 'ArrowRight', altKey: true });
    expect(t.pedidos).toHaveLength(1);
  });
});

describe('TGantt', () => {
  const gantt = (extra = {}) => no('TGantt', {
    title: 'Salas', view_mode: 'MODE_DAYS', size: 'md', start_date: '2026-12-21', end_date: '2026-12-31', rows: [{ id: 's1', title: 'Sala 1' }, { id: 's2', title: 'Sala 2' }],
    events: [{ id: 5, row_id: 's1', title: 'Reforma', start_time: '2026-12-22T00:00:00', end_time: '2026-12-24T00:00:00', percent: 40 }],
    navigation: { previous: x('on_reload', { params: { d: 'a' } }), next: x('on_reload', { params: { d: 'p' } }) },
    day_click_action: x('on_dia'), event_click_action: x('on_evento'), event_update_action: x('on_mudar'), ...extra,
  });

  it('posição, clique, navegação e teclado', async () => {
    const t = await mostrar(gantt());
    const barra = screen.getByRole('button', { name: /^Reforma/ });
    expect(barra).toHaveStyle({ left: '120px', width: '240px' });
    expect(barra).toHaveAccessibleName(/40%/);
    await t.usuario.click(barra);
    await waitFor(() => expect(ultimo(t).corpo.params).toEqual({ id: 5, key: 5 }));
    fireEvent.keyDown(barra, { key: 'ArrowRight', altKey: true });
    await waitFor(() => expect(ultimo(t).corpo.params).toEqual({ id: 5, key: 5, start_time: '2026-12-23T00:00:00', end_time: '2026-12-25T00:00:00' }));
    fireEvent.keyDown(barra, { key: 'ArrowLeft', altKey: true, shiftKey: true });
    await waitFor(() => expect(ultimo(t).corpo.params).toMatchObject({ end_time: '2026-12-24T00:00:00' }));
    await t.usuario.click(screen.getByRole('button', { name: 'Próximo período' }));
    await waitFor(() => expect(ultimo(t).corpo.params).toEqual({ d: 'p' }));
  });

  it('clique no espaço vazio manda dia e linha', async () => {
    const t = await mostrar(gantt());
    fireEvent.click(document.querySelector('[data-linha="s2"]')!, { clientX: 250 });
    await waitFor(() => expect(ultimo(t).corpo.params).toEqual({ start_time: '2026-12-23T00:00:00', group_id: 's2', group_title: 'Sala 2' }));
  });

  it('meses mostram uma coluna por mês e barra com fim fora do período é cortada', async () => {
    await mostrar(gantt({ view_mode: 'MODE_MONTHS', start_date: '2026-11-01', end_date: '2027-01-31', events: [{ id: 5, row_id: 's1', title: 'Longa', start_time: '2026-12-01', end_time: '2027-06-01' }] }));
    expect(screen.getAllByText(/^(Nov|Dez|Jan)/)).toHaveLength(3);
    expect(screen.getByRole('button', { name: /^Longa/ })).toHaveStyle({ left: '120px', width: '240px' });
  });
});
