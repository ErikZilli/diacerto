// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Máscaras de TEntry e TDate: 9 dígito, A letra ou dígito, S letra, demais caracteres fixos.

export interface MascaraNumerica {
  decimals: number;
  decimal_separator: string;
  thousand_separator: string;
  allow_negative?: boolean;
}

const CLASSES: Record<string, RegExp> = { '9': /\d/, A: /[\p{L}\d]/u, S: /\p{L}/u };

export function aplicarMascara(valor: string, mascara: string): string {
  const repetida = /^([9AS])!$/.exec(mascara)?.[1];
  if (repetida) return [...valor].filter((c) => CLASSES[repetida]!.test(c)).join('');

  const entrada = [...valor];
  let i = 0;
  let saida = '';
  let fixos = '';
  for (const m of mascara) {
    const classe = CLASSES[m];
    if (!classe) {
      fixos += m;
      if (entrada[i] === m) i++;
      continue;
    }
    while (i < entrada.length && !classe.test(entrada[i]!)) i++;
    if (i >= entrada.length) break;
    // O caractere fixo só aparece quando existe algo digitado depois dele: assim o Backspace funciona.
    saida += fixos + entrada[i++];
    fixos = '';
  }
  return saida;
}

export function aplicarMascaraNumerica(valor: string, m: MascaraNumerica): string {
  // Cada "-" digitado, em qualquer posição, inverte o sinal.
  const sinal = m.allow_negative !== false && (valor.split('-').length - 1) % 2 ? '-' : '';
  const digitos = valor.replace(/\D/g, '').replace(/^0+(?=\d)/, '');
  if (!digitos) return sinal;
  const cheio = digitos.padStart(m.decimals + 1, '0');
  const corte = cheio.length - m.decimals;
  const inteiro = cheio.slice(0, corte).replace(/\B(?=(\d{3})+$)/g, m.thousand_separator);
  return sinal + inteiro + (m.decimals ? m.decimal_separator + cheio.slice(corte) : '');
}

/** Número do servidor (1234.5 ou "1234.5") na máscara da tela. Trabalha com texto para não perder casas. */
export function lerNumero(valor: unknown, m: MascaraNumerica): string {
  const t = valor === null || valor === undefined ? '' : String(valor).trim();
  const partes = /^(-?)(\d+)(?:\.(\d+))?$/.exec(t);
  if (!partes) return t; // vazio ou já na máscara
  const [, sinal, inteiro, fracao = ''] = partes;
  const casas = fracao.padEnd(m.decimals + 1, '0');
  const arredonda = casas[m.decimals]! >= '5' ? 1n : 0n;
  const total = BigInt(inteiro! + casas.slice(0, m.decimals)) + arredonda;
  return aplicarMascaraNumerica(sinal + total.toString().padStart(m.decimals + 1, '0'), m);
}

export function numeroDaMascara(valor: string, m: MascaraNumerica): number {
  return Number(valor.split(m.thousand_separator).join('').replace(m.decimal_separator, '.')) || 0;
}

/** Formato de data da origem: dd, mm, yyyy, hh, ii (minutos) e ss. */
export const mascaraDaData = (formato: string): string => formato.replace(/[dmyhis]/g, '9');

const parteDaData = (valor: string, formato: string, letra: string): string => {
  const a = formato.indexOf(letra);
  return a < 0 ? '' : valor.slice(a, formato.lastIndexOf(letra) + 1);
};

/** Lê o valor na máscara e devolve AAAA-MM-DD, AAAA-MM-DDTHH:MM ou HH:MM. Vazio se não existir no calendário ou no relógio. */
export function dataParaIso(valor: string, formato: string): string {
  if (valor.length !== formato.length) return '';
  const [ano, mes, dia, h, min, seg] = [...'ymdhis'].map((l) => parteDaData(valor, formato, l));
  let data = '';
  if (formato.includes('d')) {
    if (!/^\d{4}$/.test(ano!) || !/^\d{2}$/.test(mes!) || !/^\d{2}$/.test(dia!)) return '';
    data = `${ano}-${mes}-${dia}`;
    const real = new Date(`${data}T00:00:00Z`);
    if (Number.isNaN(real.getTime()) || !real.toISOString().startsWith(data)) return '';
  }
  if (!formato.includes('h')) return data;
  if (!/^([01]\d|2[0-3])$/.test(h!) || !/^[0-5]\d$/.test(min!) || (seg && !/^[0-5]\d$/.test(seg))) return '';
  return `${data && `${data}T`}${h}:${min}${seg && `:${seg}`}`;
}

export function isoParaData(iso: string, formato: string): string {
  const p = /^(?:(\d{4})-(\d{2})-(\d{2}))?(?:[T ]?(\d{2}):(\d{2})(?::(\d{2}))?)?/.exec(iso);
  if (!iso || !p?.[0]) return '';
  const [, ano = '', mes = '', dia = '', h = '00', min = '00', seg = '00'] = p;
  return formato.replace('yyyy', ano).replace('mm', mes).replace('dd', dia).replace('hh', h).replace('ii', min).replace('ss', seg);
}
