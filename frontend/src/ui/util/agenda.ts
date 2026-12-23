// Contas da agenda (TFullCalendar) e do TGantt, sem desenho.
import { curta, hora, inicioDoDia, lerDia, minutosDoDia, somarDias } from '../../util/dia.ts';
import type { Popover } from '../base/balao.tsx';
import { _t } from '../../util/idioma.ts';

export type Visao = 'month' | 'agendaWeek' | 'agendaDay' | 'listWeek';
export interface EventoDoServidor { id: string | number; title?: string; start: string; end?: string | null; url?: string | null; color?: string | null; popover?: Popover | null }
export interface Evento extends EventoDoServidor { ini: Date; fim: Date; diaInteiro: boolean }

export function lerEventos(lista: unknown): Evento[] {
  return (Array.isArray(lista) ? (lista as EventoDoServidor[]) : []).flatMap((e) => {
    const ini = lerDia(e?.start);
    if (!ini) return [];
    const diaInteiro = !/\d[T ]\d/.test(e.start);
    const fim = lerDia(e.end);
    return [{ ...e, ini, diaInteiro, fim: fim && fim > ini ? fim : diaInteiro ? somarDias(ini, 1) : somarDias(ini, 0, 60) }];
  });
}

/** Primeiro dia e o dia seguinte ao último que a tela mostra. */
export function intervaloDe(visao: Visao, data: Date): [Date, Date] {
  const dia = inicioDoDia(data);
  if (visao === 'agendaDay') return [dia, somarDias(dia, 1)];
  if (visao !== 'month') { const dom = somarDias(dia, -dia.getDay()); return [dom, somarDias(dom, 7)]; }
  const [primeiro, ultimo] = [new Date(dia.getFullYear(), dia.getMonth(), 1), new Date(dia.getFullYear(), dia.getMonth() + 1, 0)];
  return [somarDias(primeiro, -primeiro.getDay()), somarDias(ultimo, 7 - ultimo.getDay())];
}

export const noDia = (e: Evento, dia: Date) => e.ini < somarDias(dia, 1) && e.fim > dia;
export const horario = (e: Evento) => (e.diaInteiro ? _t('Dia inteiro') : _t('^1 às ^2', hora(e.ini), hora(e.fim)));
export const nomeDoEvento = (e: Evento) => `${e.title ?? _t('Sem título')}, ${curta(e.ini)}, ${horario(e)}`;
export const minutosDe = (v: string | undefined, padrao: number) => { const m = /^(\d+):(\d\d)/.exec(v ?? ''); return m ? Math.min(1440, Number(m[1]) * 60 + Number(m[2])) : padrao; };

/** Reparte em raias o que acontece ao mesmo tempo. `raias` é quantas o bloco em conflito precisa. */
export function emRaias<T>(itens: T[], de: (t: T) => number, ate: (t: T) => number): { item: T; raia: number; raias: number }[] {
  const saida: { item: T; raia: number; raias: number }[] = [];
  let bloco: typeof saida = [];
  let fins: number[] = [];
  const fechar = () => { bloco.forEach((b) => { b.raias = fins.length; }); bloco = []; fins = []; };
  for (const item of [...itens].sort((a, b) => de(a) - de(b) || ate(b) - ate(a))) {
    if (fins.length && de(item) >= Math.max(...fins)) fechar();
    const livre = fins.findIndex((f) => f <= de(item));
    const raia = livre < 0 ? fins.length : livre;
    fins[raia] = ate(item);
    const posto = { item, raia, raias: 1 };
    bloco.push(posto);
    saida.push(posto);
  }
  fechar();
  return saida;
}

/** Pedaço do evento que cai no dia, em minutos. */
export const trecho = (e: Evento, dia: Date): [number, number] => [e.ini < dia ? 0 : minutosDoDia(e.ini), e.fim >= somarDias(dia, 1) ? 1440 : minutosDoDia(e.fim)];
