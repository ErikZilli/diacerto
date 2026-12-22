// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import { useEffect, useMemo, type ReactNode } from 'react';
import type { Acao, No } from '../../engine/contrato.ts';
import { aplicarMascara, aplicarMascaraNumerica, lerNumero, type MascaraNumerica } from '../../util/mascara.ts';
import { TIcon } from '../base/TIcon.tsx';
import { publicarBusca } from '../datagrid/busca.ts';
import { CaixaDoCampo, texto, useCampo, useCursor } from './TField.tsx';

export interface PropsDeEntrada {
  mask?: string; numeric_mask?: MascaraNumerica; max_length?: number; min_length?: number; input_type?: string;
  force_case?: 'upper' | 'lower'; completion?: string[]; autocomplete?: boolean; exit_on_enter?: boolean;
  inner_icon?: { icon: string; side?: 'left' | 'right' }; exit_action?: Acao;
}
const TIPOS = new Set(['text', 'email', 'tel', 'url', 'search', 'number', 'color']);

export function formatarTexto(v: string, p: Pick<PropsDeEntrada, 'force_case' | 'max_length'>): string {
  const t = p.force_case === 'upper' ? v.toUpperCase() : p.force_case === 'lower' ? v.toLowerCase() : v;
  return p.max_length ? t.slice(0, p.max_length) : t;
}

export const TEntry = ({ no }: { no: No }) => <Entrada no={no} />;
const NUMERO: MascaraNumerica = { decimals: 2, decimal_separator: ',', thousand_separator: '.' };
export const TNumeric = ({ no }: { no: No }) => <Entrada no={{ ...no, props: { ...no.props, numeric_mask: { ...NUMERO, ...(no.props?.numeric_mask as object) } } }} />;

/** `depois` recebe se o campo está travado e desenha algo colado nele (TSeekButton). */
export function Entrada({ no, depois }: { no: No; depois?: (travado: boolean) => ReactNode }) {
  const p = (no.props ?? {}) as PropsDeEntrada;
  const ler = useMemo(() => (v: unknown) => (p.numeric_mask ? lerNumero(v, p.numeric_mask) : texto(v)), [p.numeric_mask]);
  const c = useCampo(no, { ler });
  const cursor = useCursor(c.valor);
  const idDaLista = p.completion?.length ? `${c.id}_lista` : undefined;
  const mascarado = !!(p.mask || p.numeric_mask || p.force_case);
  const tipo = !mascarado && p.input_type && TIPOS.has(p.input_type) ? p.input_type : 'text';

  // O datagrid com busca rápida escuta este valor pelo nome do campo.
  useEffect(() => { publicarBusca(c.nome, c.valor); }, [c.nome, c.valor]);
  useEffect(() => () => publicarBusca(c.nome, ''), [c.nome]);

  const formatar = (v: string) => {
    if (p.numeric_mask) v = aplicarMascaraNumerica(v, p.numeric_mask);
    else if (p.mask) v = aplicarMascara(v, p.mask);
    return formatarTexto(v, p);
  };
  const entrada = (
      <span className={p.inner_icon ? `com-icone ${p.inner_icon.side ?? 'right'}` : 'sem-icone'}>
        <input
          ref={cursor.ref} id={c.id} name={c.nome} type={tipo} className={`entrada ${p.numeric_mask ? 'numero' : ''}`}
          value={c.valor} placeholder={c.p.placeholder} disabled={c.travado} maxLength={p.max_length} minLength={p.min_length}
          inputMode={p.numeric_mask || /^[9!\W]+$/.test(p.mask ?? '') ? 'numeric' : undefined}
          autoComplete={p.autocomplete === false ? 'off' : undefined} list={idDaLista} {...c.aria}
          onChange={(e) => { if (mascarado) cursor.guardar(e.target); c.mudar(formatar(e.target.value)); }}
          onKeyDown={(e) => { if (p.exit_on_enter && e.key === 'Enter') { e.preventDefault(); e.currentTarget.blur(); } }}
          onBlur={() => { if (c.valor === '-') c.mudar(''); c.acionar(p.exit_action); }}
        />
        {p.inner_icon && <TIcon icone={p.inner_icon.icon} />}
      </span>
  );
  return (
    <CaixaDoCampo {...c}>
      {depois ? <div className="junto">{entrada}{depois(c.travado)}</div> : entrada}
      {idDaLista && <datalist id={idDaLista}>{p.completion!.map((t) => <option key={t} value={texto(t)} />)}</datalist>}
    </CaixaDoCampo>
  );
}
