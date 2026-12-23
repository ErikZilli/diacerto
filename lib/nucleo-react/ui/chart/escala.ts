// Contas dos gráficos, sem desenho.
import { lerNumero, type MascaraNumerica } from '../../util/mascara.ts';
import { _t, local } from '../../util/idioma.ts';

export type Valor = number | string | null | undefined;
export const MAXIMO_DE_SERIES = 8;

/** null continua null: "sem dado" não é zero. */
export function numero(v: Valor): number | null {
  if (v === null || v === undefined || v === '') return null;
  const n = Number(v);
  return Number.isFinite(n) ? n : null;
}

/** Limites e marcas redondas do eixo. Com `zero`, o eixo sempre passa pelo zero. */
export function faixa(valores: number[], zero = true): { min: number; max: number; marcas: number[] } {
  const base = zero || !valores.length ? [0, ...valores] : valores;
  const menor = Math.min(...base);
  const maior = Math.max(...base, menor === 0 && base.every((v) => v === 0) ? 1 : -Infinity);
  const bruto = ((maior - menor) || Math.abs(maior) || 1) / 5;
  const potencia = 10 ** Math.floor(Math.log10(bruto));
  const passo = [1, 2, 5, 10].map((m) => m * potencia).find((p) => p >= bruto * 0.999)!;
  const [de, ate] = [Math.floor(menor / passo + 1e-9), Math.ceil(maior / passo - 1e-9)];
  const marcas = Array.from({ length: ate - de + 1 }, (_, i) => Number(((de + i) * passo).toPrecision(12)));
  return { min: marcas[0]!, max: marcas.at(-1)!, marcas };
}

export interface Fatia { name: string; value: Valor }
/** Pizza com fatia demais: as que passam da sétima viram "Outros". */
export function reduzir(fatias: Fatia[]): Fatia[] {
  if (fatias.length <= MAXIMO_DE_SERIES) return fatias;
  const resto = fatias.slice(MAXIMO_DE_SERIES - 1);
  return [...fatias.slice(0, MAXIMO_DE_SERIES - 1), { name: _t('Outros (^1)', resto.length), value: resto.reduce((t, f) => t + Math.max(0, numero(f.value) ?? 0), 0) }];
}

export interface Formato { number_prefix?: string; numeric_mask?: MascaraNumerica }
const escrever = (n: number, opcoes: Intl.NumberFormatOptions) => new Intl.NumberFormat(local(), opcoes).format(n);

export function formatar(v: Valor, { number_prefix, numeric_mask }: Formato): string {
  const n = numero(v);
  if (n === null) return 'sem dado';
  const texto = numeric_mask ? lerNumero(typeof v === 'string' ? v : Number.isInteger(n) ? n : n.toFixed(Math.min(20, numeric_mask.decimals + 6)), numeric_mask) : escrever(n, { maximumFractionDigits: 2 });
  return number_prefix ? `${number_prefix} ${texto}` : texto;
}
/** Marca do eixo: inteira até 10 mil, curta dali em diante, um jeito só por eixo. */
export const formatarMarca = (marcas: number[]) => (Math.max(...marcas.map(Math.abs)) >= 1e4 ? (n: number) => escrever(n, { notation: 'compact', maximumFractionDigits: 1 }) : (n: number) => escrever(n, { maximumFractionDigits: 6 }));
