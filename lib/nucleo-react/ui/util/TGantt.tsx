// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Linha do tempo por recurso. Mover e esticar com o mouse ou com Alt e as setas (Shift muda só o fim).
import { useState, type KeyboardEvent, type MouseEvent, type PointerEvent } from 'react';
import { GRAVA, type Acao, type Filho, type No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { curta, diasEntre, hora, inicioDoDia, isoDia, isoHora, lerDia, minutosDoDia, nomeDoDia, nomeDoMes, somarDias } from '../../util/dia.ts';
import { corSegura, tintaSobre } from '../../util/estilo.ts';
import { puxar, puxarRolagem } from '../base/arrastar.ts';
import { useBalao, type Popover } from '../base/balao.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { Filhos } from '../Desenho.tsx';
import { emRaias } from './agenda.ts';
import { _t } from '../../util/idioma.ts';

interface EventoDoServidor { id: string | number; row_id: string | number; title?: string; start_time: string; end_time: string; color?: string; percent?: number | null; popover?: Popover | null }
interface Evento extends EventoDoServidor { ini: Date; fim: Date }
interface Props {
  title?: string; time_title?: string; view_mode?: 'MODE_DAYS' | 'MODE_MONTHS' | 'MODE_DAYS_WITH_HOUR' | 'MODE_MONTHS_WITH_DAY'; size?: 'xs' | 'sm' | 'md' | 'lg'; start_date?: string; end_date?: string;
  rows?: { id: string | number; title: string }[]; events?: EventoDoServidor[]; header?: Filho[]; navigation?: { previous?: Acao; today?: Acao; next?: Acao } | null;
  full_hours?: boolean; striped_rows?: boolean; striped_months?: boolean; remove_space?: boolean; drag_scroll?: boolean;
  day_click_action?: Acao | null; event_click_action?: Acao | null; event_update_action?: Acao | null; minutes_step?: number;
}
const LARGURAS = { xs: 30, sm: 60, md: 120, lg: 240 };
const VEZES_COM_HORA = 4;
const DIA = 1440;
const diasNoMes = (d: Date) => new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate();

export function TGantt({ no }: { no: No }) {
  const { executar } = useMotor();
  const { prender, esconder, balao } = useBalao();
  const p = (no.props ?? {}) as Props;
  const [eventos, setEventos] = useState<Evento[]>(() => (p.events ?? []).flatMap((e) => {
    const [ini, fim] = [lerDia(e.start_time), lerDia(e.end_time)];
    return ini && fim ? [{ ...e, ini, fim }] : [];
  }));
  // Enquanto puxa: quanto a barra já andou ou esticou, em minutos.
  const [puxando, setPuxando] = useState<{ id: string | number; min: number; fim: boolean } | null>(null);

  const porMes = p.view_mode === 'MODE_MONTHS';
  const comHora = p.view_mode === 'MODE_DAYS_WITH_HOUR';
  const coluna = LARGURAS[p.size ?? 'md'] * (comHora ? VEZES_COM_HORA : 1);
  const pedido = lerDia(p.start_date) ?? inicioDoDia(new Date());
  const inicio = porMes ? new Date(pedido.getFullYear(), pedido.getMonth(), 1) : inicioDoDia(pedido);
  const ultimo = lerDia(p.end_date) ?? somarDias(inicio, porMes ? 60 : 14);
  const meses = (ultimo.getFullYear() - inicio.getFullYear()) * 12 + ultimo.getMonth() - inicio.getMonth() + 1;
  const colunas = Math.max(1, porMes ? meses : diasEntre(inicio, ultimo) + 1);
  const total = colunas * coluna;
  const diaDa = (i: number) => (porMes ? new Date(inicio.getFullYear(), inicio.getMonth() + i, 1) : somarDias(inicio, i));

  const posicao = (d: Date) => {
    const bruta = porMes
      ? ((d.getFullYear() - inicio.getFullYear()) * 12 + d.getMonth() - inicio.getMonth() + (d.getDate() - 1 + minutosDoDia(d) / DIA) / diasNoMes(d)) * coluna
      : (diasEntre(inicio, d) + minutosDoDia(d) / DIA) * coluna;
    return Math.max(0, Math.min(total, bruta));
  };
  const horasPorMarca = p.full_hours ? 1 : 6;
  /** Dia (ou hora) que fica debaixo do ponto. */
  const dataEm = (x: number) => {
    const i = Math.min(colunas - 1, Math.max(0, Math.floor(x / coluna)));
    const sobra = x / coluna - i;
    if (porMes) return somarDias(diaDa(i), Math.floor(sobra * diasNoMes(diaDa(i))));
    return comHora ? somarDias(diaDa(i), 0, Math.floor((sobra * 24) / horasPorMarca) * horasPorMarca * 60) : diaDa(i);
  };
  const passo = Number(p.minutes_step) || DIA;
  const minutosDe = (dx: number) => Math.round((dx / (porMes ? coluna / 30 : coluna)) * DIA / passo) * passo;

  const mudar = (e: Evento, min: number, soFim: boolean) => {
    const [ini, fim] = [soFim ? e.ini : somarDias(e.ini, 0, min), somarDias(e.fim, 0, min)];
    if (!min || !p.event_update_action || fim <= ini) return;
    setEventos((lista) => lista.map((x) => (x.id === e.id ? { ...x, ini, fim } : x)));
    void executar({ ...p.event_update_action, ...GRAVA, params: { ...p.event_update_action.params, id: e.id, key: e.id, start_time: isoHora(ini), end_time: isoHora(fim) } });
  };
  const pegarBarra = (e: Evento, soFim: boolean) => (ev: PointerEvent) => {
    if (!p.event_update_action) return;
    ev.stopPropagation();
    puxar(ev, {
      mover: (dx) => { esconder(); setPuxando({ id: e.id, min: minutosDe(dx), fim: soFim }); },
      soltar: (dx) => { setPuxando(null); mudar(e, minutosDe(dx), soFim); },
    });
  };
  const teclar = (e: Evento) => (ev: KeyboardEvent) => {
    const lado = { ArrowLeft: -1, ArrowRight: 1 }[ev.key];
    if (!ev.altKey || !lado || !p.event_update_action) return;
    ev.preventDefault();
    mudar(e, lado * passo, ev.shiftKey);
  };
  const clicarNoVazio = (linha: { id: string | number; title: string }) => (ev: MouseEvent<HTMLElement>) => {
    if (!p.day_click_action || (ev.target as HTMLElement).closest('.gantt-evento')) return;
    const quando = dataEm(ev.clientX - ev.currentTarget.getBoundingClientRect().left);
    void executar({ ...p.day_click_action, params: { ...p.day_click_action.params, start_time: isoHora(quando), group_id: linha.id, group_title: linha.title } });
  };
  const barra = (e: Evento) => {
    const solto = puxando?.id === e.id ? puxando : null;
    return [solto && !solto.fim ? somarDias(e.ini, 0, solto.min) : e.ini, solto ? somarDias(e.fim, 0, solto.min) : e.fim] as const;
  };

  const indices = Array.from({ length: colunas }, (_, i) => i);
  const mesEAno = (d: Date) => `${nomeDoMes(d.getMonth()).slice(0, 3)} ${d.getFullYear()}`;
  const gruposDeMes = porMes ? [] : indices.reduce<{ d: Date; n: number; i: number }[]>((g, i) => {
    const d = diaDa(i);
    if (g.at(-1)?.d.getMonth() === d.getMonth()) g.at(-1)!.n++; else g.push({ d, n: 1, i });
    return g;
  }, []);
  const hoje = isoDia(new Date());
  const faixasDeMes = p.striped_months ? (porMes ? indices.map((i) => ({ d: diaDa(i), n: 1, i })) : gruposDeMes).filter(({ d }) => d.getMonth() % 2) : [];
  const nomeDaColuna = (d: Date) => (porMes ? mesEAno(d) : p.view_mode === 'MODE_MONTHS_WITH_DAY' || coluna < 60 ? String(d.getDate()) : `${nomeDoDia(d.getDay()).slice(0, 3)} ${d.getDate()}`);
  const vao = p.remove_space ? 0 : 4;
  const irPara = (acao: Acao | undefined, rotulo: string, icone: string) => acao && <button type="button" className="botao-icone" aria-label={rotulo} title={rotulo} onClick={() => void executar(acao)}><TIcon icone={icone} /></button>;

  return (
    <div id={no.id} className="gantt cartao">
      {(p.title || p.time_title || p.navigation || !!p.header?.length) && (
        <header className="cartao-topo">
          <h2>{p.title}</h2>
          {p.time_title && <span className="gantt-periodo">{p.time_title}</span>}
          <div className="acoes">
            <Filhos nos={p.header} />
            {irPara(p.navigation?.previous, _t('Período anterior'), 'fas:chevron-left')}
            {p.navigation?.today && <button type="button" className="botao" onClick={() => void executar(p.navigation!.today)}>{_t('Hoje')}</button>}
            {irPara(p.navigation?.next, _t('Próximo período'), 'fas:chevron-right')}
          </div>
        </header>
      )}
      <div className={`gantt-rolagem ${p.drag_scroll ? 'puxavel' : ''}`} onPointerDown={p.drag_scroll ? puxarRolagem : undefined} onScroll={esconder}>
        <div style={{ width: `calc(var(--gantt-nomes) + ${total}px)` }}>
          <div className="gantt-topo">
            <span />
            <div>
              {!porMes && <div>{gruposDeMes.map((g) => <span key={g.i} style={{ width: g.n * coluna }}><b>{mesEAno(g.d)}</b></span>)}</div>}
              <div>{indices.map((i) => <span key={i} className={!porMes && isoDia(diaDa(i)) === hoje ? 'hoje' : ''} style={{ width: coluna }}>{nomeDaColuna(diaDa(i))}</span>)}</div>
              {comHora && <div>{indices.flatMap((i) => Array.from({ length: 24 / horasPorMarca }, (_, h) => <span key={`${i}/${h}`} style={{ width: (coluna * horasPorMarca) / 24 }}>{coluna * horasPorMarca / 24 >= 18 && String(h * horasPorMarca).padStart(2, '0')}</span>))}</div>}
            </div>
          </div>
          {p.rows?.map((l, n) => {
            const visiveis = eventos.filter((e) => String(e.row_id) === String(l.id) && posicao(e.fim) > posicao(e.ini));
            const raias = emRaias(visiveis, (e) => e.ini.getTime(), (e) => e.fim.getTime());
            const quantas = Math.max(1, ...raias.map((r) => r.raias));
            return (
              <div key={l.id} className={`gantt-linha ${p.striped_rows && n % 2 ? 'listrada' : ''}`}>
                <span title={l.title}>{l.title}</span>
                <div data-linha={l.id} className={p.day_click_action ? 'clicavel' : undefined} onClick={clicarNoVazio(l)}
                  style={{ width: total, minHeight: quantas * (30 + vao) + vao, backgroundImage: `repeating-linear-gradient(90deg, var(--linha) 0 1px, transparent 1px ${coluna}px)` }}>
                  {faixasDeMes.map((g) => <i key={g.i} className="gantt-mes" style={{ left: g.i * coluna, width: g.n * coluna }} />)}
                  {raias.map(({ item: e, raia }) => {
                    const [ini, fim] = barra(e);
                    const [x0, x1] = [posicao(ini), posicao(fim)];
                    const cor = corSegura(e.color) ?? '#2b6cd0';
                    const quando = [ini, fim].map((d) => (comHora ? `${curta(d)} ${hora(d)}` : curta(d))).join(' a ');
                    const parte = e.percent === null || e.percent === undefined ? null : Math.max(0, Math.min(100, Number(e.percent) || 0));
                    return (
                      <button key={e.id} type="button" className={`gantt-evento ${p.event_update_action ? 'pegavel' : ''}`} aria-label={`${e.title ?? _t('Sem título')}, ${quando}${parte === null ? '' : `, ${parte}%`}`} title={e.popover ? undefined : `${e.title ?? ''} (${quando})`}
                        style={{ left: x0, width: Math.max(6, x1 - x0), top: vao + raia * (30 + vao), backgroundColor: cor, color: tintaSobre(cor) }} {...prender(e.popover)}
                        onPointerDown={pegarBarra(e, false)} onKeyDown={teclar(e)}
                        onClick={() => { if (p.event_click_action) void executar({ ...p.event_click_action, params: { ...p.event_click_action.params, id: e.id, key: e.id } }); }}>
                        <span>{e.title}{parte !== null && <small>{parte}%</small>}</span>
                        {parte !== null && <i className="gantt-parte" style={{ width: `${parte}%` }} />}
                        {p.event_update_action && <i className="esticar-lado" onPointerDown={pegarBarra(e, true)} />}
                      </button>
                    );
                  })}
                </div>
              </div>
            );
          })}
          {!p.rows?.length && <p className="vazio">{_t('Nada para mostrar neste período.')}</p>}
        </div>
      </div>
      {balao}
    </div>
  );
}
