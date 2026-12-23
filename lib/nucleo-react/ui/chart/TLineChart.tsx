// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import type { No } from '../../engine/contrato.ts';
import { faixa, formatarMarca, numero } from './escala.ts';
import { corDaSerie, GraficoDeSeries, larguraDoTexto, RotulosEmbaixo, type PropsDoGrafico, type Serie } from './Moldura.tsx';

const [TOPO, PE] = [12, 26];

export function TLineChart({ no }: { no: No }) {
  const p = (no.props ?? {}) as PropsDoGrafico;
  const altura = Number(p.height) || 300;
  const total = Math.max(p.x_labels?.length ?? 0, ...(p.datasets ?? []).map((s) => s.data?.length ?? 0));
  const medidas = (series: Serie[], largura: number) => {
    const valores = series.flatMap((s) => (s.data ?? []).map(numero)).filter((v) => v !== null);
    const [menor, maior] = [Math.min(...valores), Math.max(...valores)];
    // Linha mostra variação: só larga o zero quando ele esmagaria o desenho.
    const e = faixa(valores, menor <= 0 || (maior - menor) / maior >= 0.3 || maior === menor);
    const marca = formatarMarca(e.marcas);
    const y = (n: number) => altura - PE - ((n - e.min) / (e.max - e.min)) * (altura - PE - TOPO);
    // Nome na ponta da linha, quando as pontas ficam longe uma da outra.
    const pontas = series.map((s) => (s.data ?? []).map(numero).findLast((v) => v !== null) ?? null);
    const nomes = Math.max(0, ...series.map((s) => larguraDoTexto(s.name)));
    const ordenadas = pontas.filter((v) => v !== null).map(y).sort((a, b) => a - b);
    const nomear = series.length > 1 && series.length <= 4 && largura > 480 && nomes < 130 && ordenadas.every((v, i) => !i || v - ordenadas[i - 1]! >= 16);
    const x0 = Math.max(...e.marcas.map((m) => larguraDoTexto(marca(m)))) + 12;
    const x1 = largura - (nomear ? nomes + 16 : 14);
    const folga = total > 1 ? 10 : 0;
    const passo = total > 1 ? (x1 - x0 - folga * 2) / (total - 1) : 0;
    return { e, marca, y, x0, x1, passo, nomear, x: (i: number) => (total > 1 ? x0 + folga + i * passo : (x0 + x1) / 2) };
  };
  return (
    <GraficoDeSeries no={no} altura={altura} acharIndice={(x, _, largura) => {
      const m = medidas((p.datasets ?? []).slice(0, 8), largura);
      return m.passo ? Math.max(0, Math.min(total - 1, Math.round((x - m.x(0)) / m.passo))) : 0;
    }}>
      {({ series, rotulos, largura, ativo }) => {
        const { e, marca, x, y, x0, x1, passo, nomear } = medidas(series, largura);
        return (
          <>
            {e.marcas.map((m, i) => <g key={m}><line className={i ? 'guia' : 'base'} x1={x0} x2={x1} y1={y(m)} y2={y(m)} /><text x={x0 - 8} y={y(m) + 4} textAnchor="end">{marca(m)}</text></g>)}
            <RotulosEmbaixo rotulos={rotulos} x={x} espaco={passo || largura} y={altura - 7} />
            {ativo !== null && <line className="mira" x1={x(ativo)} x2={x(ativo)} y1={TOPO} y2={altura - PE} />}
            {series.map((s, n) => {
              const pontos = rotulos.map((_, i) => numero(s.data?.[i]));
              // Falta de dado interrompe a linha.
              const d = pontos.map((v, i) => (v === null ? '' : `${i && pontos[i - 1] !== null ? 'L' : 'M'}${x(i)} ${y(v)}`)).join('');
              const fim = pontos.findLastIndex((v) => v !== null);
              const cor = corDaSerie(n, p.colors);
              return (
                <g key={n}>
                  <path d={d} fill="none" stroke={cor} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
                  {pontos.map((v, i) => {
                    const sozinho = pontos[i - 1] == null && pontos[i + 1] == null;
                    return v !== null && (i === fim || i === ativo || sozinho) && <circle key={i} className="ponto" cx={x(i)} cy={y(v)} r={i === ativo ? 6 : 5} fill={cor} />;
                  })}
                  {nomear && fim >= 0 && <text x={x(fim) + 10} y={y(pontos[fim]!) + 4}>{s.name}</text>}
                </g>
              );
            })}
          </>
        );
      }}
    </GraficoDeSeries>
  );
}
