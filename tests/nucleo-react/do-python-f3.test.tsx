// O JSON vem do Python (tests/test_exemplo_f3.py), não de um exemplo escrito aqui.
import { readFileSync } from 'node:fs';
import { screen, waitFor } from '@testing-library/react';
import { expect, it } from 'vitest';
import type { No } from '../../lib/nucleo-react/engine/contrato.ts';
import { abrir, pagina, soComandos } from './apoio.tsx';

const nos = JSON.parse(readFileSync('tests/nucleo-react/do-python-f3.json', 'utf-8')) as No[];

it('desenha a F3 com o JSON que o Python gera e devolve o que o Python espera', async () => {
  const t = abrir(pagina(nos), soComandos());
  await screen.findByText('Um aviso');
  const textos = ['dentro da moldura', 'Mais filtros', 'Aba dois', 'Entrar no sistema', 'Esqueceu a senha?', 'Formulário rápido', 'Painel da grade', 'Todos os campos',
    'Estado: RS', 'Ana <b>', /1\.234,50/, 'Total', /45/, 'Busca de um', 'Escala'];
  for (const texto of textos) expect(screen.getAllByText(texto).length, String(texto)).toBeGreaterThan(0);
  expect(screen.queryByText(/não existe|desconhecid|não foi possível desenhar/i)).toBeNull();

  await t.usuario.click(screen.getAllByRole('button', { name: /Salvar/ })[0]!);
  await waitFor(() => expect(t.pedidos.at(-1)).toMatchObject({ class: 'ExemploF3', method: 'on_ver' }));
  const enviado = t.pedidos.at(-1)!.corpo.form!;
  expect(enviado.name).toBe('form_f3');
  expect(enviado.data).toMatchObject({
    combo: 'a', radio: 'a', varias: ['a'], marcar: ['a'], clientes: ['2'], etiquetas: ['um', 'dois'], texto: 'Duas\nlinhas', arquivos: [],
    itens: [{ codigo: 'a', produto: 'Tapete', valor: '1.200,50' }, { codigo: 'b', produto: 'Faixa', valor: '10,00' }],
  });
});
