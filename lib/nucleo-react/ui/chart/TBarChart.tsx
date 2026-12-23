// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import type { No } from '../../engine/contrato.ts';
import { faixa, formatar, formatarMarca, numero, type Valor } from './escala.ts';
import { corDaSerie, GraficoDeSeries, larguraDoTexto, RotulosEmbaixo, type PropsDoGrafico, type Serie } from './Moldura.tsx';

type Props = PropsDoGrafico & { horizontal?: boolean; stack?: boolean };
const [TOPO, PE, GROSSURA, VAO] = [20, 26, 24, 2];
const LIMITE_DO_ROTULO = 170;

/** Escala vinda dos dados. Empilhado soma positivos e negativos em separado. */
function escalaDe(series: Serie[], total: number, stack?: boolean) {
  const valor = (s: Serie, i: number) => numero(s.data?.[i] as Valor) ?? 0;
  if (!stack) return faixa(series.flatMap((s) => (s.data ?? []).map((v) => numero(v) ?? 0)));
  return faixa(Array.from({ length: total }, (_, i) => [1, -1].map((sinal) => series.reduce((t, s) => t + (valor(s, i) * sinal > 0 ? valor(s, i) : 0), 0))).flat());
}

/** Barra com a ponta do valor arredondada e a base reta. Coordenadas ao longo do valor (a até b) e da largura (c, g). */
function forma(a: number, b: number, c: number, g: number, deitada: boolean, redonda: boolean): string {
  const r = redonda ? Math.min(4, g / 2, Math.abs(b - a)) : 0;
  const s = Math.sign(b - a) || 1;
  const p = (v: number, w: number) => (deitada ? `${v} ${w}` : `${w} ${v}`);
  return `M${p(a, c)}L${p(b - s * r, c)}Q${p(b, c)} ${p(b, c + r)}L${p(b, c + g - r)}Q${p(b, c + g)} ${p(b - s * r, c + g)}L${p(a, c + g)}Z`;
}

export function TBarChart({ no }: { no: No }) {
  const p = (no.props ?? {}) as Props;
  const deitada = !!p.horizontal;
  const altura = Number(p.height) || 300;
  const totalDe = Math.max(p.x_labels?.length ?? 0, ...(p.datasets ?? []).map((s) => s.data?.length ?? 0));
  const maiorRotulo = Math.max(0, ...(p.x_labels ?? []).map((r) => larguraDoTexto(String(r))));
  const medidas = (series: Serie[], largura: number) => {
    const e = escalaDe(series, totalDe, p.stack);
    const marca = formatarMarca(e.marcas);
    const esquerda = (deitada ? Math.min(LIMITE_DO_ROTULO, maiorRotulo, largura * 0.4) : Math.max(...e.marcas.map((m) => larguraDoTexto(marca(m))))) + 12;
    // Deitada com uma série, o valor vai escrito depois da barra: guarda o lugar do mais comprido (negrito ocupa um pouco mais).
    const direita = deitada && series.length === 1 ? Math.max(20, ...(series[0]!.data ?? []).map((x) => larguraDoTexto(formatar(x, p)) * 1.08 + 10)) : deitada ? 20 : 6;
    const area = { x0: esquerda, x1: largura - Math.min(direita, largura * 0.35), y0: deitada ? 4 : TOPO, y1: altura - PE };
    return { e, marca, area, faixaDaCategoria: (deitada ? area.y1 - area.y0 : area.x1 - area.x0) / Math.max(1, totalDe) };
  };
  return (
    <GraficoDeSeries no={no} altura={altura} acharIndice={(x, y, largura) => {
      const { area, faixaDaCategoria } = medidas((p.datasets ?? []).slice(0, 8), largura);
      return Math.floor((deitada ? y - area.y0 : x - area.x0) / faixaDaCategoria);
    }}>
      {({ series, rotulos, largura, ativo }) => {
        const { e, marca, area, faixaDaCategoria: banda } = medidas(series, largura);
        const v = (n: number) => (deitada ? area.x0 + ((n - e.min) / (e.max - e.min)) * (area.x1 - area.x0) : area.y1 - ((n - e.min) / (e.max - e.min)) * (area.y1 - area.y0));
        // Eixo deitado e estreito: pula rótulos para não encostarem.
        const pular = Math.max(1, Math.ceil((Math.max(...e.marcas.map((m) => larguraDoTexto(marca(m)))) + 8) / Math.max(1, Math.abs(v(e.marcas[1] ?? 0) - v(e.marcas[0] ?? 0)))));
        const inicio = deitada ? area.y0 : area.x0;
        const colunas = p.stack ? 1 : series.length;
        const g = Math.max(1, Math.min(GROSSURA, (banda * 0.76 - VAO * (colunas - 1)) / colunas));
        const larguraDoGrupo = g * colunas + VAO * (colunas - 1);
        const comValor = series.length === 1 && (deitada ? banda >= 14 : Math.max(...(series[0]!.data ?? []).map((x) => larguraDoTexto(formatar(x, p)))) + 4 <= banda);
        const letras = Math.floor((area.x0 - 12) / 7);
        return (
          <>
            {e.marcas.map((m, i) => (deitada
              ? <g key={m}><line className={m === 0 ? 'base' : 'guia'} x1={v(m)} x2={v(m)} y1={area.y0} y2={area.y1} />{i % pular === 0 && <text x={v(m)} y={altura - 7} textAnchor="middle">{marca(m)}</text>}</g>
              : <g key={m}><line className={m === 0 ? 'base' : 'guia'} x1={area.x0} x2={area.x1} y1={v(m)} y2={v(m)} /><text x={area.x0 - 8} y={v(m) + 4} textAnchor="end">{marca(m)}</text></g>))}
            {ativo !== null && (deitada
              ? <rect className="faixa-ativa" x={area.x0} y={inicio + ativo * banda} width={area.x1 - area.x0} height={banda} />
              : <rect className="faixa-ativa" x={inicio + ativo * banda} y={area.y0} width={banda} height={area.y1 - area.y0} />)}
            {rotulos.map((_, i) => {
              const c0 = inicio + (i + 0.5) * banda - larguraDoGrupo / 2;
              const pilha = { mais: 0, menos: 0 };
              const ultimo = (sinal: number) => series.findLastIndex((s) => (numero(s.data?.[i]) ?? 0) * sinal > 0);
              return series.map((s, n) => {
                const valor = numero(s.data?.[i]);
                if (!valor) return null;
                const lado = valor > 0 ? 'mais' : 'menos';
                const de = p.stack ? pilha[lado] : 0;
                if (p.stack) pilha[lado] += valor;
                const naPonta = !p.stack || ultimo(valor) === n;
                const [a, b] = [v(de), v(de + valor)];
                // Pedaço de baixo da pilha perde 2px na ponta: é o vão entre as cores.
                const fim = naPonta || Math.abs(b - a) <= VAO ? b : b - Math.sign(b - a) * VAO;
                const c = c0 + (p.stack ? 0 : n * (g + VAO));
                return (
                  <g key={`${i}/${n}`}>
                    <path d={forma(a, fim, c, g, deitada, naPonta)} fill={corDaSerie(n, p.colors)} />
                    {comValor && (deitada
                      ? <text className="valor" x={b + (valor < 0 ? -6 : 6)} y={c + g / 2 + 4} textAnchor={valor < 0 ? 'end' : 'start'}>{formatar(s.data?.[i], p)}</text>
                      : <text className="valor" x={c + g / 2} y={b + (valor < 0 ? 15 : -6)} textAnchor="middle">{formatar(s.data?.[i], p)}</text>)}
                  </g>
                );
              });
            })}
            {deitada
              ? rotulos.map((r, i) => (banda < 13 && i % Math.ceil(13 / banda) ? null : <text key={i} x={area.x0 - 8} y={inicio + (i + 0.5) * banda + 4} textAnchor="end">{r.length > letras ? `${r.slice(0, letras - 1)}…` : r}</text>))
              : <RotulosEmbaixo rotulos={rotulos} x={(i) => inicio + (i + 0.5) * banda} espaco={banda} y={altura - 7} />}
          </>
        );
      }}
    </GraficoDeSeries>
  );
}
