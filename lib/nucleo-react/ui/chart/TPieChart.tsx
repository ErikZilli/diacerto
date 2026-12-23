// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import { useState } from 'react';
import type { No } from '../../engine/contrato.ts';
import { formatar, numero, reduzir, type Fatia } from './escala.ts';
import { corDaSerie, Legenda, Moldura, type PropsDoGrafico } from './Moldura.tsx';
import { _t, local } from '../../util/idioma.ts';

const [RAIO, FURO] = [100, 62];

function arco(de: number, ate: number, furo: number): string {
  // Volta inteira não existe em arco de SVG: vira duas metades.
  if (ate - de > 0.9999) return arco(0, 0.5, furo) + arco(0.5, 0.99999, furo);
  const em = (f: number, r: number) => `${Math.sin(f * 2 * Math.PI) * r} ${-Math.cos(f * 2 * Math.PI) * r}`;
  const maior = ate - de > 0.5 ? 1 : 0;
  return `M${em(de, RAIO)}A${RAIO} ${RAIO} 0 ${maior} 1 ${em(ate, RAIO)}L${em(ate, furo)}${furo ? `A${furo} ${furo} 0 ${maior} 0 ${em(de, furo)}` : ''}Z`;
}

export function TPieChart({ no }: { no: No }) {
  const p = (no.props ?? {}) as PropsDoGrafico & { slices?: Fatia[]; donut?: boolean; center?: { value: string; label?: string } };
  const [ativa, setAtiva] = useState<number | null>(null);
  const todas = p.slices ?? [];
  const fatias = reduzir(todas).map((f) => ({ ...f, n: Math.max(0, numero(f.value) ?? 0) }));
  const total = fatias.reduce((t, f) => t + f.n, 0);
  const parte = (n: number) => new Intl.NumberFormat(local(), { style: 'percent', maximumFractionDigits: 1 }).format(total ? n / total : 0);
  const altura = Math.min(Number(p.height) || 260, 420);
  let andou = 0;
  const f = ativa === null ? null : fatias[ativa];
  return (
    <Moldura no={no} vazio={!total} tabela={{ colunas: [_t('Valor'), _t('Parte')], linhas: todas.map((x) => ({ nome: x.name, valores: [formatar(x.value, p), parte(Math.max(0, numero(x.value) ?? 0))] })) }}>
      <div className="grafico-pizza">
        <div style={{ width: altura, maxWidth: '100%' }}>
          <svg viewBox={`-${RAIO + 2} -${RAIO + 2} ${RAIO * 2 + 4} ${RAIO * 2 + 4}`} aria-hidden="true">
            {fatias.map((x, i) => {
              if (!x.n) return null;
              const de = andou;
              andou += x.n / total;
              return <path key={i} className={`fatia ${ativa !== null && ativa !== i ? 'apagada' : ''}`} d={arco(de, andou, p.donut ? FURO : 0)} fill={corDaSerie(i, p.colors)}
                strokeWidth={x.n === total ? 0 : 2} onPointerEnter={() => setAtiva(i)} onPointerLeave={() => setAtiva(null)} />;
            })}
          </svg>
          {p.donut && <p className="grafico-centro"><b>{!f && p.center ? p.center.value : formatar(f ? f.n : total, p)}</b><span>{f ? f.name : p.center ? p.center.label : _t('Total')}</span></p>}
        </div>
        <Legenda rotulo={_t('Fatias')} itens={fatias.map((x, i) => ({ nome: x.name, cor: corDaSerie(i, p.colors), valor: `${formatar(x.n, p)} · ${parte(x.n)}` }))} />
      </div>
    </Moldura>
  );
}
