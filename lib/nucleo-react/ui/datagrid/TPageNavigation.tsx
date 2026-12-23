// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import { useId } from 'react';
import type { Acao, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { _t } from '../../util/idioma.ts';

interface Props { count?: number; limit?: number; page?: number; order?: string; direction?: string; action?: Acao; limits?: number[]; hidden?: boolean; counters?: boolean }
const VISIVEIS = 5;
const BLOCO = 10; // a origem agrupa as páginas de 10 em 10 em first_page

export function TPageNavigation({ no }: { no: No }) {
  const { executar } = useMotor();
  const id = useId();
  const p = (no.props ?? {}) as Props;
  if (p.hidden) return null;
  const total = Number(p.count ?? 0);
  const limite = Number(p.limit) || 10;
  const paginas = Math.max(1, Math.ceil(total / limite));
  const atual = Math.min(Math.max(1, Number(p.page) || 1), paginas);
  const inicio = Math.max(1, Math.min(atual - 2, paginas - VISIVEIS + 1));
  const lista = Array.from({ length: Math.min(VISIVEIS, paginas) }, (_, i) => inicio + i);
  const de = (atual - 1) * limite;

  const ir = (pagina: number, novoLimite = limite) => {
    if (!p.action) return;
    void executar({ ...p.action, params: {
      ...p.action.params, offset: (pagina - 1) * novoLimite, limit: novoLimite, page: pagina,
      first_page: Math.floor((pagina - 1) / BLOCO) * BLOCO + 1, order: p.order, direction: p.direction,
    } });
  };
  return (
    <div className="paginacao" id={no.id}>
      {p.counters !== false && <span>{total ? _t('^1 a ^2 de ^3 registros', de + 1, Math.min(de + limite, total), total) : _t('0 registros')}</span>}
      {p.limits && (
        <span className="por-pagina">
          <label htmlFor={id}>{_t('por página')}</label>
          <select id={id} className="entrada" value={limite} onChange={(e) => ir(1, Number(e.target.value))}>
            {[...new Set([...p.limits, limite])].sort((a, b) => a - b).map((n) => <option key={n}>{n}</option>)}
          </select>
        </span>
      )}
      <nav aria-label={_t('Páginas')}>
        <button type="button" aria-label={_t('Página anterior')} disabled={atual === 1} onClick={() => ir(atual - 1)}><TIcon icone="fas:angle-left" /></button>
        {lista.map((n) => (
          <button key={n} type="button" aria-label={_t('Página ^1', n)} aria-current={n === atual ? 'page' : undefined} onClick={() => ir(n)}>{n}</button>
        ))}
        <button type="button" aria-label={_t('Próxima página')} disabled={atual === paginas} onClick={() => ir(atual + 1)}><TIcon icone="fas:angle-right" /></button>
      </nav>
    </div>
  );
}
