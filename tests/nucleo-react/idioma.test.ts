import { afterEach, describe, expect, it } from 'vitest';
import { nomeDoDia, nomeDoMes, porExtenso } from '../../lib/nucleo-react/util/dia.ts';
import { _t, usarIdioma } from '../../lib/nucleo-react/util/idioma.ts';
import traducoes from '../../lib/nucleo-react/util/traducoes.json';

const fontes = import.meta.glob<string>('../../lib/nucleo-react/**/*.{ts,tsx}', { query: '?raw', import: 'default', eager: true });

afterEach(() => usarIdioma('pt'));

describe('idioma da tela', () => {
  it('troca os textos, os parâmetros e o lang da página', async () => {
    expect(_t('Fechar ^1', 'X')).toBe('Fechar X');
    await usarIdioma('fr');
    expect(_t('Fechar ^1', 'X')).toBe('Fermer X');
    expect(document.documentElement.lang).toBe('fr-FR');
    expect(_t('texto sem tradução')).toBe('texto sem tradução');
    await usarIdioma('xx');
    expect([_t('Hoje'), document.documentElement.lang]).toEqual(['Hoje', 'pt-BR']);
  });

  it('escreve datas no idioma', async () => {
    const dia = new Date(2026, 11, 22);
    expect([nomeDoMes(2), nomeDoDia(1), nomeDoDia(0), porExtenso(dia)]).toEqual(['Março', 'Segunda', 'Domingo', '22 de dezembro de 2026']);
    await usarIdioma('de');
    expect([nomeDoMes(2), nomeDoDia(1), porExtenso(dia)]).toEqual(['März', 'Montag', '22. Dezember 2026']);
  });

  it('todo texto traduzível tem as cinco traduções', () => {
    const usados = new Set(Object.entries(fontes).filter(([f]) => !f.endsWith('idioma.ts')).flatMap(([, s]) => [...s.matchAll(/\b_t\('([^']+)'/g)].map((m) => m[1]!)));
    expect(usados.size).toBeGreaterThan(120);
    expect([...usados].filter((t) => !(t in traducoes))).toEqual([]);
    expect(Object.values(traducoes).filter((l) => l.length !== 5 || l.some((x) => !x))).toEqual([]);
  });
});
