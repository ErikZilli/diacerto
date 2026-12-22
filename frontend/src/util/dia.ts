// Datas de agenda: tudo em hora local e ISO sem fuso, como o servidor manda.
export const MESES = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'];
export const DIAS = ['Domingo', 'Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado'];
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
export const porExtenso = (d: Date) => `${d.getDate()} de ${MESES[d.getMonth()]!.toLowerCase()} de ${d.getFullYear()}`;
export const curta = (d: Date) => `${dois(d.getDate())}/${dois(d.getMonth() + 1)}`;
