// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Agenda por mês, semana, dia e lista. Alt com as setas move o evento; com Shift junto, muda o fim.
import { useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties, type DragEvent, type KeyboardEvent, type ReactNode } from 'react';
import { GRAVA, type Acao, type No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { diaEMes, diasEntre, hora, inicioDoDia, isoDia, isoHora, lerDia, nomeDoDia, nomeDoMes, porExtenso, somarDias } from '../../util/dia.ts';
import { corSegura, tintaSobre } from '../../util/estilo.ts';
import { urlSegura } from '../../util/url.ts';
import { pegar, puxar, receber } from '../base/arrastar.ts';
import { useBalao } from '../base/balao.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { medida } from '../form/TField.tsx';
import { emRaias, horario, intervaloDe, lerEventos, minutosDe, nomeDoEvento, noDia, trecho, type Evento, type EventoDoServidor, type Visao } from './agenda.ts';
import { foraDeControle } from './TCardView.tsx';
import { _t } from '../../util/idioma.ts';

interface Props {
  current_date?: string; default_view?: Visao; min_time?: string; max_time?: string; enabled_days?: number[]; business_days?: number[]; height?: string | number; full_height?: boolean;
  movable?: boolean; resizable?: boolean; events?: EventoDoServidor[]; reload_action?: Acao | null; event_click_action?: Acao | null; day_click_action?: Acao | null; event_update_action?: Acao | null;
}
const VISOES: [Visao, string][] = [['month', 'Mês'], ['agendaWeek', 'Semana'], ['agendaDay', 'Dia'], ['listWeek', 'Lista']];
const [GRUPO, PASSO, ALTURA, NO_DIA] = ['agenda', 30, 24, 3]; // meia hora com 24px; 3 eventos por dia no mês

export function TFullCalendar({ no }: { no: No }) {
  const { executar, consultar } = useMotor();
  const { prender, esconder, balao } = useBalao();
  const p = (no.props ?? {}) as Props;
  const [data, setData] = useState(() => lerDia(p.current_date) ?? inicioDoDia(new Date()));
  const [visao, setVisao] = useState<Visao>(() => (VISOES.some(([v]) => v === p.default_view) ? p.default_view! : 'month'));
  const [eventos, setEventos] = useState(() => (p.reload_action ? [] : lerEventos(p.events)));
  const [arrastando, setArrastando] = useState(false);
  const caixa = useRef<HTMLDivElement>(null);
  const pegou = useRef(0); // minutos entre o começo do evento e o ponto em que foi pego
  const aFocar = useRef<string | null>(null);

  const [de, ate] = intervaloDe(visao, data);
  const [inicio, fim] = [isoDia(de), isoDia(ate)];
  const dias = useMemo(() => Array.from({ length: diasEntre(lerDia(inicio)!, lerDia(fim)!) }, (_, i) => somarDias(lerDia(inicio)!, i)).filter((d) => visao === 'agendaDay' || !p.enabled_days || p.enabled_days.includes(d.getDay())), [inicio, fim, visao, p.enabled_days]);
  const reload = p.reload_action;
  useEffect(() => {
    if (!reload) return;
    let vivo = true;
    void consultar({ ...reload, params: { ...reload.params, start: inicio, end: fim } }).then((lista) => { if (vivo) setEventos(lerEventos(lista)); });
    return () => { vivo = false; };
  }, [reload, inicio, fim, consultar]);

  // O evento movido pelo teclado muda de lugar na página: o foco vai junto.
  useLayoutEffect(() => {
    if (aFocar.current === null) return;
    caixa.current?.querySelector<HTMLElement>(`[data-evento="${CSS.escape(aFocar.current)}"]`)?.focus();
    aFocar.current = null;
  }, [eventos]);
  // Dia inteiro na tela: abre perto do começo do expediente.
  const [minimo, maximo] = [minutosDe(p.min_time, 0), minutosDe(p.max_time, 1440)];
  const comHoras = visao === 'agendaWeek' || visao === 'agendaDay';
  useLayoutEffect(() => {
    const rolagem = caixa.current?.querySelector('.agenda-horas');
    if (comHoras && rolagem) rolagem.scrollTop = Math.max(0, ((420 - minimo) / PASSO) * ALTURA);
  }, [comHoras, minimo]);

  const mudar = (e: Evento, ini: Date, novoFim: Date) => {
    if (!p.event_update_action || novoFim <= ini || (ini.getTime() === e.ini.getTime() && novoFim.getTime() === e.fim.getTime())) return;
    const iso = e.diaInteiro ? isoDia : isoHora;
    setEventos((lista) => lista.map((x) => (x.id === e.id ? { ...x, ini, fim: novoFim } : x)));
    void executar({ ...p.event_update_action, ...GRAVA, params: { ...p.event_update_action.params, id: e.id, key: e.id, start_time: iso(ini), end_time: iso(novoFim) } });
  };
  const podeMover = !!p.event_update_action && p.movable !== false;
  const podeEsticar = !!p.event_update_action && p.resizable !== false;
  const mover = (e: Evento, d: number, min = 0) => mudar(e, somarDias(e.ini, d, min), somarDias(e.fim, d, min));
  const teclar = (ev: KeyboardEvent, e: Evento) => {
    const [d, min] = ({ ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: comHoras ? [0, -PASSO] : [-7, 0], ArrowDown: comHoras ? [0, PASSO] : [7, 0] } as Record<string, [number, number]>)[ev.key] ?? [0, 0];
    if (!ev.altKey || (!d && !min) || (e.diaInteiro && min)) return;
    ev.preventDefault();
    if (ev.shiftKey ? !podeEsticar : !podeMover) return;
    aFocar.current = String(e.id);
    if (ev.shiftKey) mudar(e, e.ini, somarDias(e.fim, d, min)); else mover(e, d, min);
  };
  const clicarNoDia = (date: string) => void executar({ ...p.day_click_action, params: { ...p.day_click_action!.params, date, view: visao } });
  const verDia = (d: Date) => { setData(d); setVisao('agendaDay'); };

  const desenhar = (e: Evento, dia: Date, miolo: ReactNode, classe: string, estilo?: CSSProperties, puxador?: ReactNode) => {
    const cor = corSegura(e.color);
    const url = !p.event_click_action && urlSegura(e.url);
    const comum = {
      'data-evento': e.id, 'aria-label': nomeDoEvento(e), className: `evento ${classe}`, style: { background: cor, color: cor && tintaSobre(cor), ...estilo }, ...prender(e.popover), onKeyDown: (ev: KeyboardEvent) => teclar(ev, e),
    };
    const arraste = podeMover ? pegar(GRUPO, `${isoDia(dia)}|${e.id}`) : null;
    const puxavel = arraste && {
      ...arraste,
      onDragStart: (ev: DragEvent<HTMLElement>) => {
        arraste.onDragStart(ev);
        esconder();
        const r = ev.currentTarget.getBoundingClientRect();
        pegou.current = comHoras && !e.diaInteiro ? Math.max(0, Math.floor((ev.clientY - r.top) / ALTURA) * PASSO) : 0;
        setTimeout(() => setArrastando(true)); // mudar já cancelaria o arraste no Chrome
      },
      onDragEnd: () => { arraste.onDragEnd(); setArrastando(false); },
    };
    const chave = `${e.id}/${isoDia(dia)}`;
    if (url) return <a key={chave} href={url} target="_blank" rel="noopener noreferrer" {...comum} {...puxavel}>{miolo}{puxador}</a>;
    return <button key={chave} type="button" {...comum} {...puxavel} onClick={() => { if (p.event_click_action) void executar({ ...p.event_click_action, params: { ...p.event_click_action.params, id: e.id, key: e.id, view: visao } }); }}>{miolo}{puxador}</button>;
  };
  const achar = (chave: string) => { const [dia, ...id] = chave.split('|'); return { dia: lerDia(dia)!, e: eventos.find((x) => String(x.id) === id.join('|')) }; };
  const soltarNoDia = (d: Date) => receber([GRUPO], (_, chave) => { const { e, dia } = achar(chave); setArrastando(false); if (e) mover(e, diasEntre(dia, d)); });
  const hoje = isoDia(new Date());
  const classeDoDia = (d: Date) => `${isoDia(d) === hoje ? 'hoje' : ''} ${p.business_days && !p.business_days.includes(d.getDay()) ? 'folga' : ''}`;

  const mes = () => {
    const colunas = dias.length ? new Set(dias.map((d) => d.getDay())).size : 7;
    const semanas = Array.from({ length: Math.ceil(dias.length / colunas) }, (_, i) => dias.slice(i * colunas, (i + 1) * colunas));
    return (
      <table className="agenda-mes">
        <thead><tr>{semanas[0]?.map((d) => <th key={d.getDay()} scope="col" abbr={nomeDoDia(d.getDay())}>{nomeDoDia(d.getDay()).slice(0, 3)}</th>)}</tr></thead>
        <tbody>{semanas.map((s, i) => (
          <tr key={i}>{s.map((d) => {
            const doDia = eventos.filter((e) => noDia(e, d)).sort((a, b) => a.ini.getTime() - b.ini.getTime());
            const cabem = doDia.length > NO_DIA ? NO_DIA - 1 : NO_DIA;
            return (
              <td key={isoDia(d)} className={`dia-do-mes ${d.getMonth() === data.getMonth() ? '' : 'outro-mes'} ${classeDoDia(d)}`} onClick={p.day_click_action ? foraDeControle(() => clicarNoDia(isoDia(d))) : undefined} {...soltarNoDia(d)}>
                <button type="button" className="numero-do-dia" aria-label={porExtenso(d)} aria-current={isoDia(d) === hoje ? 'date' : undefined} onClick={() => (p.day_click_action ? clicarNoDia(isoDia(d)) : verDia(d))}>{d.getDate()}</button>
                {doDia.slice(0, cabem).map((e) => desenhar(e, d, <>{!e.diaInteiro && <small>{hora(e.ini)}</small>}{e.title}</>, `${e.ini < d ? 'continua' : ''} ${e.fim > somarDias(d, 1) ? 'segue' : ''}`))}
                {doDia.length > cabem && <button type="button" className="botao-texto" onClick={() => verDia(d)}>mais {doDia.length - cabem}</button>}
              </td>
            );
          })}</tr>
        ))}</tbody>
      </table>
    );
  };

  const horas = () => {
    const faixas = Array.from({ length: Math.ceil((maximo - minimo) / PASSO) }, (_, i) => minimo + i * PASSO);
    const inteiros = eventos.filter((e) => e.diaInteiro);
    const colunas = { gridTemplateColumns: `52px repeat(${dias.length}, minmax(${visao === 'agendaDay' ? 0 : 92}px, 1fr))` };
    const esticar = (e: Evento) => (ev: React.PointerEvent<HTMLElement>) => {
      ev.stopPropagation();
      const botao = ev.currentTarget.parentElement!;
      const altura = botao.offsetHeight;
      botao.draggable = false; // senão o navegador começa a arrastar o evento inteiro
      const passos = (dy: number) => Math.round(dy / ALTURA);
      // Vem antes do puxar: a altura antiga volta primeiro, e a nova, se houver, fica.
      const voltar = () => {
        for (const t of ['pointerup', 'pointercancel']) window.removeEventListener(t, voltar);
        botao.draggable = podeMover;
        botao.style.height = `${altura}px`;
      };
      for (const t of ['pointerup', 'pointercancel']) window.addEventListener(t, voltar);
      puxar(ev, {
        mover: (_, dy) => { botao.style.height = `${Math.max(ALTURA - 2, altura + passos(dy) * ALTURA)}px`; },
        soltar: (_, dy) => mudar(e, e.ini, somarDias(e.fim, 0, passos(dy) * PASSO)),
      });
    };
    return (
      <div className="agenda-horas" style={{ maxHeight: p.height || p.full_height ? undefined : 620 }}>
        <div className="agenda-topo" style={colunas}>
          <span />
          {dias.map((d) => <button key={isoDia(d)} type="button" className={classeDoDia(d)} aria-label={_t('Ver ^1', porExtenso(d))} onClick={() => verDia(d)}>{nomeDoDia(d.getDay()).slice(0, 3)} <b>{d.getDate()}</b></button>)}
          {inteiros.some((e) => dias.some((d) => noDia(e, d))) && <><small>dia todo</small>{dias.map((d) => <div key={isoDia(d)} className="agenda-inteiro" {...soltarNoDia(d)}>{inteiros.filter((e) => noDia(e, d)).map((e) => desenhar(e, d, e.title, ''))}</div>)}</>}
        </div>
        <div className={`agenda-grade ${arrastando ? 'arrastando' : ''}`} style={colunas}>
          <div>{faixas.map((m) => <small key={m} style={{ height: ALTURA }}>{m % 60 === 0 && `${String(m / 60).padStart(2, '0')}:00`}</small>)}</div>
          {dias.map((d) => (
            <div key={isoDia(d)} className={`agenda-coluna ${classeDoDia(d)}`}>
              {faixas.map((m) => {
                const quando = somarDias(d, 0, m);
                const alvo = { style: { height: ALTURA }, className: 'agenda-faixa', ...receber([GRUPO], (_, chave) => {
                  const { e, dia } = achar(chave);
                  setArrastando(false);
                  if (e && !e.diaInteiro) mover(e, diasEntre(dia, d), m - Math.floor(trecho(e, dia)[0] / PASSO) * PASSO - pegou.current);
                }) };
                return p.day_click_action
                  ? <button key={m} type="button" tabIndex={-1} aria-label={`${porExtenso(d)}, ${hora(quando)}`} {...alvo} onClick={() => clicarNoDia(isoHora(quando))} />
                  : <div key={m} {...alvo} />;
              })}
              {emRaias(eventos.filter((e) => !e.diaInteiro && noDia(e, d) && trecho(e, d)[1] > minimo && trecho(e, d)[0] < maximo), (e) => trecho(e, d)[0], (e) => trecho(e, d)[1]).map(({ item: e, raia, raias }) => {
                const [a, b] = [Math.max(minimo, trecho(e, d)[0]), Math.min(maximo, trecho(e, d)[1])];
                const estilo = { top: ((a - minimo) / PASSO) * ALTURA, height: Math.max(ALTURA - 2, ((b - a) / PASSO) * ALTURA - 2), left: `${(raia / raias) * 100}%`, width: `calc(${100 / raias}% - 3px)` };
                return desenhar(e, d, <><b>{e.title}</b><small>{horario(e)}</small></>, 'marcado', estilo, podeEsticar && e.fim <= somarDias(d, 1) && <i className="esticar" onPointerDown={esticar(e)} />);
              })}
            </div>
          ))}
        </div>
      </div>
    );
  };

  const listaDaSemana = () => {
    const comEventos = dias.map((d) => [d, eventos.filter((e) => noDia(e, d)).sort((a, b) => a.ini.getTime() - b.ini.getTime())] as const).filter(([, l]) => l.length);
    if (!comEventos.length) return <p className="vazio">{_t('Nada marcado nesta semana.')}</p>;
    return <div className="agenda-lista">{comEventos.map(([d, l]) => <section key={isoDia(d)}><h3>{nomeDoDia(d.getDay())}, {porExtenso(d)}</h3>{l.map((e) => desenhar(e, d, <><i style={{ background: corSegura(e.color) }} /><span>{horario(e)}</span><b>{e.title}</b></>, 'em-lista', { background: undefined, color: undefined }))}</section>)}</div>;
  };

  const andar = (n: number) => setData(visao === 'month' ? new Date(data.getFullYear(), data.getMonth() + n, 1) : somarDias(data, visao === 'agendaDay' ? n : n * 7));
  const ultimo = somarDias(ate, -1);
  const titulo = visao === 'month' ? `${nomeDoMes(data.getMonth())} ${data.getFullYear()}` : visao === 'agendaDay' ? `${nomeDoDia(data.getDay())}, ${porExtenso(data)}`
    : de.getMonth() === ultimo.getMonth() ? _t('^1 a ^2', de.getDate(), porExtenso(ultimo)) : _t('^1 a ^2', diaEMes(de), porExtenso(ultimo));
  return (
    <div id={no.id} ref={caixa} className="agenda cartao" style={{ height: medida(p.height) ?? (p.full_height ? 'max(500px, calc(100vh - 170px))' : undefined) }}>
      <header className="cartao-topo">
        <div className="junto">
          <button type="button" className="botao-icone" aria-label={_t('Anterior')} title={_t('Anterior')} onClick={() => andar(-1)}><TIcon icone="fas:chevron-left" /></button>
          <button type="button" className="botao-icone" aria-label={_t('Próximo')} title={_t('Próximo')} onClick={() => andar(1)}><TIcon icone="fas:chevron-right" /></button>
          <button type="button" className="botao" onClick={() => setData(inicioDoDia(new Date()))}>{_t('Hoje')}</button>
        </div>
        <h2 aria-live="polite">{titulo}</h2>
        <div className="agenda-visoes" role="group" aria-label={_t('Ver por')}>{VISOES.map(([v, r]) => <button key={v} type="button" aria-pressed={v === visao} onClick={() => setVisao(v)}>{_t(r)}</button>)}</div>
      </header>
      {visao === 'month' ? mes() : visao === 'listWeek' ? listaDaSemana() : horas()}
      {balao}
    </div>
  );
}
