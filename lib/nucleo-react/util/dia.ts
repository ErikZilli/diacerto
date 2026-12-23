// Datas de agenda: tudo em hora local e ISO sem fuso, como o servidor manda.
import { local } from './idioma.ts';

const comMaiuscula = (t: string) => t.charAt(0).toUpperCase() + t.slice(1);
/** Janeiro é 0, como em getMonth. */
export const nomeDoMes = (mes: number) => comMaiuscula(new Date(2023, mes, 1).toLocaleDateString(local(), { month: 'long' }));
/** Domingo é 0, como em getDay. Em português sai "Segunda", sem o "-feira". */
export const nomeDoDia = (dia: number) => comMaiuscula(new Date(2023, 0, dia + 1).toLocaleDateString(local(), { weekday: 'long' }).split('-')[0]!);
const dois = (n: number) => String(n).padStart(2, '0');

/** Aceita "2026-12-22", "2026-12-22T14:30" e "2026-12-22 14:30:00". */
export function lerDia(v: unknown): Date | null {
  const m = /^(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d):(\d\d)(?::(\d\d))?)?/.exec(String(v ?? ''));
  if (!m) return null;
  const n = m.slice(1).map((x) => Number(x ?? 0));
  return new Date(n[0]!, n[1]! - 1, n[2], n[3], n[4], n[5]);
}
export const isoDia = (d: Date) => `${d.getFullYear()}-${dois(d.getMonth() + 1)}-${dois(d.getDate())}`;
export const hora = (d: Date) => `${dois(d.getHours())}:${dois(d.getMinutes())}`;
export const isoHora = (d: Date) => `${isoDia(d)}T${hora(d)}:${dois(d.getSeconds())}`;
/** Pelo calendário, e não por 24 horas: assim o horário de verão não desloca o dia. */
export const somarDias = (d: Date, dias: number, minutos = 0) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + dias, d.getHours(), d.getMinutes() + minutos, d.getSeconds());
export const inicioDoDia = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
export const diasEntre = (a: Date, b: Date) => Math.round((inicioDoDia(b).getTime() - inicioDoDia(a).getTime()) / 864e5);
export const minutosDoDia = (d: Date) => d.getHours() * 60 + d.getMinutes();
export const porExtenso = (d: Date) => d.toLocaleDateString(local(), { day: 'numeric', month: 'long', year: 'numeric' });
export const diaEMes = (d: Date) => d.toLocaleDateString(local(), { day: 'numeric', month: 'long' });
export const curta = (d: Date) => `${dois(d.getDate())}/${dois(d.getMonth() + 1)}`;
