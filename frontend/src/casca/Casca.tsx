import { useEffect, useRef, useState, type ReactNode } from 'react';
import { GRAVA } from '../engine/contrato.ts';
import type { Avisador as DadosDoAvisador, Casca as DadosDaCasca, Migalha } from '../engine/contrato.ts';
import { useMotor } from '../engine/Motor.tsx';
import { LinkDeAcao } from '../ui/base/LinkDeAcao.tsx';
import { useRecolher } from '../ui/base/movimento.ts';
import { TIcon } from '../ui/base/TIcon.tsx';
import { Filhos } from '../ui/Desenho.tsx';
import { semAcento } from '../util/texto.ts';
import { Marca } from './Marca.tsx';
import type { Modo, useTema } from './tema.ts';

const LARGURA_CELULAR = 820;

function achar(casca: DadosDaCasca, classe: string) {
  for (const grupo of casca.menu) {
    const item = grupo.items.find((i) => i.action.class === classe) ?? grupo.items.find((i) => i.related?.includes(classe));
    if (item) return { grupo, item };
  }
  return null;
}

function Submenu({ aberto, children }: { aberto: boolean; children: ReactNode }) {
  return <ul {...useRecolher<HTMLUListElement>(aberto)}>{children}</ul>;
}

type ModoDaTela = ReturnType<typeof useTema>;

/** Liga e desliga o modo escuro, da tela ou do menu, e grava na pessoa. */
function ModoEscuro({ modo, rotulo, campo, trocar }: { modo: Modo; rotulo: string; campo: 'main_mode' | 'menu_mode'; trocar: (novo: Modo) => void }) {
  const { executar } = useMotor();
  const mudar = () => {
    const novo = modo === 'dark' ? 'light' : 'dark';
    trocar(novo);
    void executar({ class: 'SystemThemeController', method: 'on_save', params: { [campo]: novo }, ...GRAVA });
  };
  return <button type="button" role="switch" aria-checked={modo === 'dark'} aria-label={rotulo} title={rotulo} className="barra-botao modo" onClick={mudar}><TIcon icone="fas:circle-half-stroke" /></button>;
}

function Menu({ casca, classe, tema }: { casca: DadosDaCasca; classe: string; tema: ModoDaTela }) {
  const [busca, setBusca] = useState('');
  const [fechados, setFechados] = useState<Record<string, boolean>>({});
  const ativo = achar(casca, classe)?.item;
  const q = semAcento(busca.trim());
  const grupos = casca.menu
    .map((g) => ({ ...g, items: q ? g.items.filter((i) => semAcento(i.label).includes(q)) : g.items }))
    .filter((g) => g.items.length);
  return (
    <>
      <div className="menu-titulo"><p>MENU</p>{casca.theme?.menu_mode_switch && <ModoEscuro modo={tema.menu} rotulo="Menu escuro" campo="menu_mode" trocar={(menu) => tema.trocar({ menu })} />}</div>
      <label className="menu-busca">
        <TIcon icone="fas:magnifying-glass" />
        <input type="search" placeholder="Buscar no menu" aria-label="Buscar no menu" value={busca} onChange={(e) => setBusca(e.target.value)} />
      </label>
      <nav aria-label="Principal">
        {grupos.map((g) => {
          const aberto = !!q || !fechados[g.label];
          return (
            <div className="menu-grupo" key={g.label}>
              <button type="button" aria-expanded={aberto} onClick={() => setFechados({ ...fechados, [g.label]: aberto })}>
                <TIcon icone={g.icon} />{g.label}<TIcon icone="fas:chevron-down" className="seta" />
              </button>
              <Submenu aberto={aberto}>{g.items.map((i) => (
                <li key={i.label}>
                  <LinkDeAcao acao={i.action} aria-current={i === ativo ? 'page' : undefined}><TIcon icone={i.icon} />{i.label}</LinkDeAcao>
                </li>
              ))}</Submenu>
            </div>
          );
        })}
        {!grupos.length && !!q && <p className="menu-nota">Nada com esse nome.</p>}
      </nav>
      {casca.menu_note && <p className="menu-nota">{casca.menu_note}</p>}
    </>
  );
}

/** Botão da barra que abre um cartão. Fecha com Esc, clique fora ou ao escolher um item. */
function Suspenso({ rotulo, botao, className, children }: { rotulo: string; botao: ReactNode; className?: string; children: ReactNode }) {
  const [aberto, setAberto] = useState(false);
  const caixa = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    if (!aberto) return;
    const fora = (e: Event) => { if (!caixa.current?.contains(e.target as Node)) setAberto(false); };
    const esc = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return;
      setAberto(false);
      caixa.current?.querySelector('button')?.focus();
    };
    document.addEventListener('pointerdown', fora);
    document.addEventListener('keydown', esc);
    return () => { document.removeEventListener('pointerdown', fora); document.removeEventListener('keydown', esc); };
  }, [aberto]);
  return (
    <span className="suspenso" ref={caixa}>
      <button type="button" className="barra-botao" aria-label={rotulo} aria-expanded={aberto} onClick={() => setAberto(!aberto)}>{botao}</button>
      {aberto && <div className={className} onClick={(e) => { if ((e.target as HTMLElement).closest('button')) setAberto(false); }}>{children}</div>}
    </span>
  );
}

function Avisador({ rotulo, icone, vazio, dados }: { rotulo: string; icone: string; vazio: string; dados: DadosDoAvisador }) {
  const { executar } = useMotor();
  return (
    <Suspenso rotulo={`${rotulo}: ${dados.count}`} botao={<><TIcon icone={icone} />{dados.count > 0 && <span className="contador">{dados.count}</span>}</>}>
      {dados.items.map((n, i) => (
        <button key={i} type="button" onClick={() => void executar(n.action)}><TIcon icone={n.icon} /><b>{n.label}</b>{n.text && <><br /><small>{n.text}</small></>}</button>
      ))}
      {!dados.items.length && <p>{vazio}</p>}
      {!!dados.actions?.length && <hr />}
      {dados.actions?.map((a) => <button key={a.label} type="button" onClick={() => void executar(a.action)}><TIcon icone={a.icon} /> {a.label}</button>)}
    </Suspenso>
  );
}

export function Trilha({ casca }: { casca: DadosDaCasca }) {
  const pagina = useMotor().pagina!;
  let itens: Migalha[] | null | undefined = pagina.breadcrumb;
  if (!itens) {
    const lugar = achar(casca, pagina.class);
    const propria = lugar?.item.action.class === pagina.class;
    itens = lugar
      ? [{ label: lugar.grupo.label }, propria ? { label: lugar.item.label } : lugar.item, ...(propria ? [] : [{ label: pagina.title ?? pagina.class }])]
      : [{ label: pagina.title ?? pagina.class }];
  }
  return (
    <nav aria-label="Você está em">
      <ol className="trilha">
        {itens.map((m, i) => <li key={i}>{m.action ? <LinkDeAcao acao={m.action}>{m.label}</LinkDeAcao> : m.label}</li>)}
      </ol>
    </nav>
  );
}

export function Casca({ casca, tema, children }: { casca: DadosDaCasca; tema: ModoDaTela; children: ReactNode }) {
  const { executar, pagina } = useMotor();
  // No computador o menu começa aberto; no celular ele abre por cima da página.
  const [recolhido, setRecolhido] = useState(false);
  const [gaveta, setGaveta] = useState(false);
  useEffect(() => setGaveta(false), [pagina?.chave]);
  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') setGaveta(false); };
    document.addEventListener('keydown', esc);
    return () => document.removeEventListener('keydown', esc);
  }, []);
  const alternar = () => (window.innerWidth <= LARGURA_CELULAR ? setGaveta(!gaveta) : setRecolhido(!recolhido));
  const { company, messages, notice, notifications, user, footer } = casca;

  return (
    <div className={`casca ${recolhido ? 'recolhida' : ''} ${gaveta ? 'gaveta' : ''}`}>
      <aside className="lateral">
        <div className="marca"><Marca />{casca.app.name}</div>
        <Menu casca={casca} classe={pagina?.class ?? ''} tema={tema} />
      </aside>
      <div className="veu" onClick={() => setGaveta(false)} />
      <div className="area">
        <header className="barra">
          <button type="button" className="barra-botao" aria-label="Abrir ou fechar o menu" onClick={alternar}><TIcon icone="fas:bars" /></button>
          <span className="empresa">{company?.name}{company?.subtitle && <small>{company.subtitle}</small>}</span>
          {!!casca.toolbar?.length && <span className="ferramentas"><Filhos nos={casca.toolbar} /></span>}
          {messages && <Avisador rotulo="Mensagens" icone="fas:envelope" vazio="Nenhuma mensagem nova." dados={messages} />}
          {notifications && <Avisador rotulo="Avisos" icone="fas:bell" vazio="Nenhum aviso." dados={notifications} />}
          {casca.theme?.main_mode_switch && <ModoEscuro modo={tema.tela} rotulo="Modo escuro" campo="main_mode" trocar={(tela) => tema.trocar({ tela })} />}
          {user && (
            <Suspenso rotulo={`Usuário ${user.name}`} className="estreito"
              botao={<>{user.photo ? <span className="foto-da-pessoa"><img className="imagem" src={user.photo} alt="" /></span> : <TIcon icone="fas:circle-user" />}<span className="usuario">{user.name}</span><TIcon icone="fas:caret-down" className="usuario" /></>}>
              <p>{user.email}{user.role && <><br />{user.role}</>}</p>
              {!!user.menu?.length && <hr />}
              {user.menu?.map((m) => <button key={m.label} type="button" onClick={() => void executar(m.action)}><TIcon icone={m.icon} /> {m.label}</button>)}
            </Suspenso>
          )}
        </header>
        {notice && (
          <section className="aviso-da-casca" aria-label="Aviso">
            <TIcon icone={notice.icon} /><span>{notice.text}</span>
            {notice.action && <button type="button" onClick={() => void executar(notice.action!.action)}>{notice.action.label}</button>}
          </section>
        )}
        {children}
        {footer && <footer className="rodape"><b>{footer.left}</b>{!!footer.items?.length && <nav aria-label="Atalhos"><Filhos nos={footer.items} /></nav>}{footer.right && <span>{footer.right}</span>}</footer>}
      </div>
    </div>
  );
}

