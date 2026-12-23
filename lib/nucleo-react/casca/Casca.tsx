// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import { useEffect, useState, useSyncExternalStore, type ReactNode } from 'react';
import { GRAVA } from '../engine/contrato.ts';
import type { Casca as DadosDaCasca, Migalha } from '../engine/contrato.ts';
import { useMotor } from '../engine/Motor.tsx';
import { LinkDeAcao } from '../ui/base/LinkDeAcao.tsx';
import { TIcon } from '../ui/base/TIcon.tsx';
import { Filhos } from '../ui/Desenho.tsx';
import { caminhoNoMenu, Menu } from './Menu.tsx';
import { BarraDeAbas, QuadrosDasAbas, usePaginasEmAbas } from './PaginasEmAbas.tsx';
import { Avisador, Suspenso } from './Suspenso.tsx';
import type { Modo, useTema } from './tema.ts';
import { _t } from '../util/idioma.ts';

const LARGURA_CELULAR = 820;

function useCelular() {
  return useSyncExternalStore(
    (mudou) => { window.addEventListener('resize', mudou); return () => window.removeEventListener('resize', mudou); },
    () => window.innerWidth <= LARGURA_CELULAR,
  );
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

export function Trilha({ casca }: { casca: DadosDaCasca }) {
  const pagina = useMotor().pagina!;
  let itens: Migalha[] | null | undefined = pagina.breadcrumb;
  if (!itens) {
    const titulo = { label: pagina.title ?? pagina.class };
    const caminho = caminhoNoMenu(casca.menu, pagina.class);
    const ultimo = caminho?.at(-1);
    const propria = ultimo?.action?.class === pagina.class;
    itens = caminho && ultimo
      ? [...caminho.slice(0, -1).map(({ label }) => ({ label })), propria ? { label: ultimo.label } : { label: ultimo.label, action: ultimo.action }, ...(propria ? [] : [titulo])]
      : [titulo];
  }
  return (
    <nav aria-label={_t('Você está em')}>
      <ol className="trilha">
        {itens.map((m, i) => <li key={i}>{m.action ? <LinkDeAcao acao={m.action}>{m.label}</LinkDeAcao> : m.label}</li>)}
      </ol>
    </nav>
  );
}

export function Casca({ casca, tema, abrirTrace, children }: { casca: DadosDaCasca; tema: ModoDaTela; abrirTrace: () => void; children: ReactNode }) {
  const { executar, pagina } = useMotor();
  const celular = useCelular();
  // No computador o menu começa aberto; no celular ele abre por cima da página.
  const [recolhido, setRecolhido] = useState(false);
  const [gaveta, setGaveta] = useState(false);
  useEffect(() => setGaveta(false), [pagina?.chave]);
  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') setGaveta(false); };
    document.addEventListener('keydown', esc);
    return () => document.removeEventListener('keydown', esc);
  }, []);
  const alternar = () => (celular ? setGaveta(!gaveta) : setRecolhido(!recolhido));
  const { company, messages, notice, notifications, shortcuts, user, footer, layout } = casca;
  const paginas = usePaginasEmAbas(casca, pagina?.chave);
  const comMenu = !layout?.only_top_menu;
  // Com o menu mestre, as ações da pessoa descem para o pé da faixa. No celular a barra continua com elas.
  const naFaixa = comMenu && !!layout?.master_menu && !celular;

  const acoes = (
    <>
      {messages && <Avisador rotulo={_t('Mensagens')} icone="fas:envelope" vazio={_t('Nenhuma mensagem nova.')} dados={messages} />}
      {notifications && <Avisador rotulo={_t('Avisos')} icone="fas:bell" vazio={_t('Nenhum aviso.')} dados={notifications} />}
      {shortcuts?.map((a) => <span key={a.label} className="so-grande"><button type="button" className="barra-botao" aria-label={a.label} title={a.label} onClick={() => void executar(a.action)}><TIcon icone={a.icon} /></button></span>)}
      {casca.theme?.main_mode_switch && <ModoEscuro modo={tema.tela} rotulo={_t('Modo escuro')} campo="main_mode" trocar={(tela) => tema.trocar({ tela })} />}
      {user && (
        <Suspenso rotulo={_t('Usuário ^1', user.name)} className="estreito"
          botao={<>{user.photo ? <span className="foto-da-pessoa"><img className="imagem" src={user.photo} alt="" /></span> : <TIcon icone="fas:circle-user" />}<span className="usuario">{user.name}</span><TIcon icone="fas:caret-down" className="usuario" /></>}>
          <p>{naFaixa && <><b>{user.name}</b><br /></>}{user.email}{user.role && <><br />{user.role}</>}</p>
          {!!user.menu?.length && <hr />}
          {user.menu?.map((m) => <button key={m.label} type="button" onClick={() => void executar(m.action)}><TIcon icone={m.icon} /> {m.label}</button>)}
        </Suspenso>
      )}
    </>
  );

  return (
    <div className={`casca ${recolhido ? 'recolhida' : ''} ${gaveta ? 'gaveta' : ''} ${layout?.header === 'hidden' ? 'sem-barra' : ''}`}>
      {comMenu && (
        <aside className={`lateral ${layout?.master_menu ? 'mestre' : ''}`}>
          <Menu casca={casca} classe={paginas.classe ?? pagina?.class ?? ''} acoes={naFaixa && acoes} abrirEmAba={paginas.ligadas && !celular ? paginas.abrir : undefined}
            aoEscolher={() => { if (layout?.always_collapse) setRecolhido(true); }}
            modo={casca.theme?.menu_mode_switch && <ModoEscuro modo={tema.menu} rotulo={_t('Menu escuro')} campo="menu_mode" trocar={(menu) => tema.trocar({ menu })} />} />
        </aside>
      )}
      <div className="veu" onClick={() => setGaveta(false)} />
      <div className="area">
        <header className="barra">
          {comMenu && <button type="button" className="barra-botao" aria-label={_t('Abrir ou fechar o menu')} onClick={alternar}><TIcon icone="fas:bars" /></button>}
          <span className="empresa">{company?.name}{company?.subtitle && <small>{company.subtitle}</small>}</span>
          {!!casca.toolbar?.length && <span className="ferramentas"><Filhos nos={casca.toolbar} /></span>}
          {!naFaixa && acoes}
        </header>
        {notice && (
          <section className={`aviso-da-casca ${notice.always ? 'sempre' : ''}`} aria-label={_t('Aviso')}>
            <TIcon icone={notice.icon} /><span>{notice.text}</span>
            {notice.action && <button type="button" onClick={() => void executar(notice.action!.action)}>{notice.action.label}</button>}
          </section>
        )}
        {paginas.ligadas && !!paginas.abas.length && <BarraDeAbas paginas={paginas} titulo={pagina?.title ?? _t('Início')} />}
        <div className="tela" hidden={paginas.ativa !== null}>{children}</div>
        {paginas.ligadas && <QuadrosDasAbas paginas={paginas} />}
        {footer && layout?.footer !== 'hidden' && <footer className="rodape"><b>{footer.left}</b>{layout?.trace && <button type="button" className="hide-mobile trace-abrir" onClick={abrirTrace}><TIcon icone="fas:magnifying-glass" /> Trace</button>}{!!footer.items?.length && <nav aria-label={_t('Atalhos')}><Filhos nos={footer.items} /></nav>}{footer.right && <span>{footer.right}</span>}</footer>}
      </div>
    </div>
  );
}
