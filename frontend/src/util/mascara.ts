// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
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

export const mascaraDaData = (formato: string): string => formato.replace(/[dmy]/g, '9');

/** Lê a data na máscara da tela e devolve AAAA-MM-DD, ou vazio se não for uma data real. */
export function dataParaIso(valor: string, formato: string): string {
  if (valor.length !== formato.length) return '';
  const parte = (letra: string) => {
    const a = formato.indexOf(letra);
    return a < 0 ? '' : valor.slice(a, formato.lastIndexOf(letra) + 1);
  };
  const [ano, mes, dia] = [parte('y'), parte('m'), parte('d')];
  if (!/^\d{4}$/.test(ano) || !/^\d{2}$/.test(mes) || !/^\d{2}$/.test(dia)) return '';
  const iso = `${ano}-${mes}-${dia}`;
  const data = new Date(`${iso}T00:00:00Z`);
  return !Number.isNaN(data.getTime()) && data.toISOString().startsWith(iso) ? iso : '';
}

export function isoParaData(iso: string, formato: string): string {
  const [ano = '', mes = '', dia = ''] = iso.split('-');
  return iso && formato.replace('yyyy', ano).replace('mm', mes).replace('dd', dia);
}
