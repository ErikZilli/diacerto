import { describe, expect, it } from 'vitest';
import { aplicarMascara, aplicarMascaraNumerica, dataParaIso, isoParaData, lerNumero, numeroDaMascara } from '../../lib/nucleo-react/util/mascara.ts';
import { lerIcone } from '../../lib/nucleo-react/util/icone.ts';
import { urlSegura } from '../../lib/nucleo-react/util/url.ts';
import { acaoDaUrl, urlDaAcao, usarRotas } from '../../lib/nucleo-react/engine/endereco.ts';

describe('máscara', () => {
  it('aplica dígitos com caracteres fixos', () => {
    expect(aplicarMascara('12345678901', '999.999.999-99')).toBe('123.456.789-01');
    expect(aplicarMascara('123', '999.999.999-99')).toBe('123');
    expect(aplicarMascara('1234', '999.999.999-99')).toBe('123.4');
    expect(aplicarMascara('(48) 90000-0327', '(99) 99999-9999')).toBe('(48) 90000-0327');
  });
  it('descarta o que não cabe na máscara', () => {
    expect(aplicarMascara('1a2b', '99/99')).toBe('12');
    expect(aplicarMascara('ab1', 'SSS')).toBe('ab');
    expect(aplicarMascara('a-1', 'AA')).toBe('a1');
  });
  it('não perde o valor que começa com o caractere fixo da máscara', () => {
    expect(aplicarMascara('48', '+55 (99)')).toBe('+55 (48');
    expect(aplicarMascara('+55 (48', '+55 (99)')).toBe('+55 (48');
  });
  it('repete sem limite com !', () => {
    expect(aplicarMascara('12a34', '9!')).toBe('1234');
    expect(aplicarMascara('ab-1', 'A!')).toBe('ab1');
  });
  it('formata número com milhar e decimal', () => {
    const br = { decimals: 2, decimal_separator: ',', thousand_separator: '.' };
    expect(aplicarMascaraNumerica('5', br)).toBe('0,05');
    expect(aplicarMascaraNumerica('123456', br)).toBe('1.234,56');
    expect(aplicarMascaraNumerica('-123456', br)).toBe('-1.234,56');
    expect(aplicarMascaraNumerica('-1', { ...br, allow_negative: false })).toBe('0,01');
    expect(aplicarMascaraNumerica('', br)).toBe('');
    expect(aplicarMascaraNumerica('-', br)).toBe('-');
    expect(aplicarMascaraNumerica('0,05-', br)).toBe('-0,05');
    expect(aplicarMascaraNumerica('-0,05-', br)).toBe('0,05');
    expect(aplicarMascaraNumerica('1234', { ...br, decimals: 0 })).toBe('1.234');
  });
  it('converte data entre a máscara e o ISO', () => {
    expect(dataParaIso('22/12/2026', 'dd/mm/yyyy')).toBe('2026-12-22');
    expect(dataParaIso('31/02/2026', 'dd/mm/yyyy')).toBe('');
    expect(dataParaIso('22/12', 'dd/mm/yyyy')).toBe('');
    expect(isoParaData('2026-12-22', 'dd/mm/yyyy')).toBe('22/12/2026');
    expect(isoParaData('2026-12-22', 'yyyy-mm-dd')).toBe('2026-12-22');
    expect(dataParaIso('22/12/2026 14:30', 'dd/mm/yyyy hh:ii')).toBe('2026-12-22T14:30');
    expect(dataParaIso('22/12/2026 24:30', 'dd/mm/yyyy hh:ii')).toBe('');
    expect(isoParaData('2026-12-22T14:30:00', 'dd/mm/yyyy hh:ii')).toBe('22/12/2026 14:30');
    expect(isoParaData('2026-12-22', 'dd/mm/yyyy hh:ii')).toBe('22/12/2026 00:00');
    expect(dataParaIso('14:30', 'hh:ii')).toBe('14:30');
    expect(dataParaIso('14:61', 'hh:ii')).toBe('');
    expect(isoParaData('14:30:15', 'hh:ii')).toBe('14:30');
  });
  it('lê o número do servidor e mostra na máscara, sem perder precisão', () => {
    const br = { decimals: 2, decimal_separator: ',', thousand_separator: '.' };
    expect(lerNumero('1234.5', br)).toBe('1.234,50');
    expect(lerNumero(7, br)).toBe('7,00');
    expect(lerNumero('-0.005', br)).toBe('-0,01');
    expect(lerNumero('0.999', br)).toBe('1,00');
    expect(lerNumero('12345678901234567890.12', br)).toBe('12.345.678.901.234.567.890,12');
    expect(lerNumero('1.234,56', br)).toBe('1.234,56');
    expect(lerNumero(null, br)).toBe('');
    expect(lerNumero('1234', { ...br, decimals: 0 })).toBe('1.234');
    expect(numeroDaMascara('1.234,56', br)).toBe(1234.56);
    expect(numeroDaMascara('', br)).toBe(0);
  });
});

describe('ícone', () => {
  it('lê prefixo, nome e cor', () => {
    expect(lerIcone('fa:search')).toEqual({ classe: 'fa fa-search', cor: undefined });
    expect(lerIcone('far:edit blue')).toEqual({ classe: 'far fa-edit cor-blue', cor: undefined });
    expect(lerIcone('fas:plus #1d8a55')).toEqual({ classe: 'fas fa-plus', cor: '#1d8a55' });
    expect(lerIcone('fas:sliders fa-fw')).toEqual({ classe: 'fas fa-sliders fa-fw', cor: undefined });
  });
  it('recusa o que não é ícone', () => {
    expect(lerIcone('x')).toBeNull();
    expect(lerIcone(null)).toBeNull();
  });
});

describe('url segura', () => {
  it.each(['/a', 'https://x.com', 'http://x.com', 'mailto:a@b.c', 'tel:+55', '#a', '?class=X'])('aceita %s', (u) => {
    expect(urlSegura(u)).toBe(u);
  });
  it.each(['javascript:alert(1)', ' java\nscript:alert(1)', 'data:text/html,x', 'vbscript:x'])('recusa %s', (u) => {
    expect(urlSegura(u)).toBeUndefined();
  });
});

describe('endereço da tela', () => {
  it('vai e volta', () => {
    const url = urlDaAcao({ class: 'AssinanteForm', method: 'on_edit', params: { id: 603 } });
    expect(url).toBe('/?class=AssinanteForm&method=on_edit&id=603');
    expect(acaoDaUrl(url.slice(1))).toEqual({ class: 'AssinanteForm', method: 'on_edit', params: { id: '603' } });
  });
  it('sem classe não há ação', () => {
    expect(acaoDaUrl('?id=1')).toBeNull();
  });
});

describe('endereço curto', () => {
  it('monta e lê as rotas da casca, e volta ao comum sem elas', () => {
    usarRotas({ 'system-user-list': { class: 'SystemUserList', method: 'on_reload' }, 'system-user-edit': { class: 'SystemUserForm', method: 'on_edit' } });
    expect(urlDaAcao({ class: 'SystemUserList' })).toBe('/system-user-list');
    expect(urlDaAcao({ class: 'SystemUserForm', method: 'on_edit', params: { key: 2 } })).toBe('/system-user-edit?key=2');
    expect(urlDaAcao({ class: 'SystemUserForm', method: 'on_clear' })).toBe('/?class=SystemUserForm&method=on_clear');
    expect(acaoDaUrl('?key=2', '/system-user-edit')).toEqual({ class: 'SystemUserForm', method: 'on_edit', params: { key: '2' } });
    expect(acaoDaUrl('?class=X', '/')).toEqual({ class: 'X', params: {} });
    expect(acaoDaUrl('', '/constructor')).toBeNull();
    usarRotas(undefined);
    expect(urlDaAcao({ class: 'SystemUserList' })).toBe('/?class=SystemUserList');
    expect(acaoDaUrl('?key=2', '/system-user-edit')).toBeNull();
  });
});
