// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import { useSyncExternalStore } from 'react';
import type { Acao, Filho, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { Filhos } from '../Desenho.tsx';
import { useForm } from '../form/EstadoDoForm.tsx';

interface Coluna {
  name: string; label: string; align?: 'left' | 'center' | 'right'; width?: string | number | null;
  sorted?: 'asc' | 'desc' | null; auto_hide?: number; visible?: boolean; action?: Acao | null;
}
interface AcaoDaGrade { label: string; icon?: string; class?: string; use_button?: boolean }
interface Props {
  columns?: Coluna[]; actions?: AcaoDaGrade[]; action_side?: 'left' | 'right';
  rows?: { id?: string | number; class?: string; cells: Record<string, Filho>; actions?: (Acao | null)[] }[];
  footer?: Record<string, Filho> | null; empty_message?: string | null;
}

const ouvirJanela = (avisar: () => void) => {
  window.addEventListener('resize', avisar);
  return () => window.removeEventListener('resize', avisar);
};

export function TDataGrid({ no }: { no: No }) {
  const { executar } = useMotor();
  const form = useForm()?.form;
  const p = (no.props ?? {}) as Props;
  const largura = useSyncExternalStore(ouvirJanela, () => window.innerWidth);
  const colunas = (p.columns ?? []).filter((c) => c.visible !== false && !(c.auto_hide && largura <= c.auto_hide));
  const acoes = p.actions ?? [];
  const linhas = p.rows ?? [];
  const aDireita = p.action_side === 'right';
  const cabecaDasAcoes = acoes.length > 0 && <th className="grade-acoes"><span className="so-leitor">Ações</span></th>;

  return (
    <div className="grade-rolagem" id={no.id}>
      <table className="tabela">
        <thead>
          <tr>
            {!aDireita && cabecaDasAcoes}
            {colunas.map((c) => (
              <th key={c.name} scope="col" className={`al-${c.align ?? 'left'}`} style={c.width ? { width: c.width } : undefined}
                aria-sort={c.sorted ? (c.sorted === 'asc' ? 'ascending' : 'descending') : undefined}>
                {c.action
                  ? <button type="button" disabled={c.action.disabled} onClick={() => void executar(c.action, form)}>
                      {c.label}{c.sorted && <TIcon icone={c.sorted === 'asc' ? 'fas:caret-up gray' : 'fas:caret-down gray'} />}
                    </button>
                  : c.label}
              </th>
            ))}
            {aDireita && cabecaDasAcoes}
          </tr>
        </thead>
        <tbody>
          {linhas.map((linha, i) => {
            const celulaDasAcoes = acoes.length > 0 && (
              <td className="grade-acoes">
                {acoes.map((a, j) => {
                  const acao = linha.actions?.[j];
                  return acao && (
                    <button key={j} type="button" className={`${a.use_button ? 'botao' : 'botao-icone'} ${a.class ?? ''}`} title={a.label}
                      aria-label={a.label} disabled={acao.disabled} onClick={() => void executar(acao, form)}>
                      <TIcon icone={a.icon} />{a.use_button && a.label}
                    </button>
                  );
                })}
              </td>
            );
            return (
              <tr key={linha.id ?? i} className={linha.class}>
                {!aDireita && celulaDasAcoes}
                {colunas.map((c) => <td key={c.name} className={`al-${c.align ?? 'left'}`}><Filhos nos={[linha.cells[c.name] ?? null]} /></td>)}
                {aDireita && celulaDasAcoes}
              </tr>
            );
          })}
          {!linhas.length && (
            <tr><td className="vazio" colSpan={colunas.length + (acoes.length ? 1 : 0)}>
              {p.empty_message ?? 'Nenhum registro encontrado. Mude o filtro e busque de novo.'}
            </td></tr>
          )}
        </tbody>
        {p.footer && linhas.length > 0 && (
          <tfoot><tr>
            {!aDireita && acoes.length > 0 && <td />}
            {colunas.map((c) => <td key={c.name} className={`al-${c.align ?? 'left'}`}><Filhos nos={[p.footer![c.name] ?? null]} /></td>)}
            {aDireita && acoes.length > 0 && <td />}
          </tr></tfoot>
        )}
      </table>
    </div>
  );
}
