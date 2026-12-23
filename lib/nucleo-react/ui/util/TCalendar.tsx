// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import type { Acao, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { nomeDoDia, nomeDoMes } from '../../util/dia.ts';
import { medida } from '../form/TField.tsx';

interface Props { year?: number; month?: number; selected_days?: number[]; highlight_weekend?: boolean; width?: string | number; height?: string | number; action?: Acao }

export function TCalendar({ no }: { no: No }) {
  const { executar } = useMotor();
  const p = (no.props ?? {}) as Props;
  const hoje = new Date();
  const [ano, mes] = [Number(p.year) || hoje.getFullYear(), Number(p.month) || hoje.getMonth() + 1];
  const antes = new Date(ano, mes - 1, 1).getDay();
  const total = new Date(ano, mes, 0).getDate();
  const escolhidos = new Set(p.selected_days?.map(Number));
  const semanas = Array.from({ length: Math.ceil((antes + total) / 7) }, (_, s) => Array.from({ length: 7 }, (_, d) => s * 7 + d - antes + 1));
  const celula = (dia: number) => {
    const classe = `dia ${escolhidos.has(dia) ? 'escolhido' : ''}`;
    return p.action
      ? <button type="button" className={classe} aria-pressed={escolhidos.has(dia)} disabled={p.action.disabled} onClick={() => void executar({ ...p.action, params: { ...p.action!.params, year: ano, month: mes, day: dia } })}>{dia}</button>
      : <span className={classe}>{dia}</span>;
  };
  return (
    <table id={no.id} className="calendario" style={{ width: medida(p.width) ?? '400px', height: medida(p.height) ?? '300px' }}>
      <caption>{nomeDoMes(mes - 1)} {ano}</caption>
      <thead><tr>{[0, 1, 2, 3, 4, 5, 6].map(nomeDoDia).map((d) => <th key={d} scope="col" abbr={d}>{d[0]}</th>)}</tr></thead>
      <tbody>{semanas.map((s, i) => <tr key={i}>{s.map((dia, d) => <td key={d} className={p.highlight_weekend && d % 6 === 0 ? 'fim-de-semana' : undefined}>{dia > 0 && dia <= total && celula(dia)}</td>)}</tr>)}</tbody>
    </table>
  );
}
