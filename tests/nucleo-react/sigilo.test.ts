import { expect, it } from 'vitest';
import { nomeSecreto, semSegredo } from '../../lib/nucleo-react/util/sigilo.ts';
import nomes from './do-python-sigilo.json';

it('esconde os mesmos nomes que o servidor', () => {
  expect(Object.keys(nomes).length).toBeGreaterThan(70);
  expect(Object.fromEntries(Object.keys(nomes).map((n) => [n, nomeSecreto(n)]))).toEqual(nomes);
});

it('esconde em qualquer nível, dentro de lista e de JSON em texto, e deixa o número do registro', () => {
  expect(semSegredo({ key: 7, code: '123456', nome: 'Ana', vazio: { otp: '' }, itens: [{ chave_pix: 'a@b' }], cartao: { numero: 4 }, json: '{"cvv":"999","id":1}', texto: '[aviso' })).toEqual(
    { key: 7, code: '•••', nome: 'Ana', vazio: { otp: '' }, itens: [{ chave_pix: '•••' }], cartao: '•••', json: '{"cvv":"•••","id":1}', texto: '[aviso' });
  expect(semSegredo({ key: 'abc' })).toEqual({ key: '•••' });
});
