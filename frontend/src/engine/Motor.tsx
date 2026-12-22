// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// Motor da tela: executa ações, troca a página e roda os comandos que o servidor devolve.
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { urlSegura } from '../util/url.ts';
import { buscarCasca, chamarEngine, type DadosDoForm } from './cliente.ts';
import type { Acao, Casca, Comando, ItemDeCombo, Pagina, Resposta } from './contrato.ts';
import { acaoDaUrl, urlDaAcao } from './endereco.ts';
import { chamarFuncao } from './funcoes.ts';

export interface ControleDoForm {
  nome: string;
  dados(): Record<string, unknown>;
  aplicar(dados: Record<string, unknown>): void;
  /** Mostra os erros e devolve os textos que não têm campo na tela. */
  mostrarErros(campos: Record<string, string[]>): string[];
  estado(campo: string, estado: 'enable' | 'disable' | 'clear'): void;
  recarregarCombo(campo: string, itens: ItemDeCombo[], opcaoVazia?: string | false): void;
}

type ComandoDeDialogo = Extract<Comando, { command: 'message' | 'question' }>;
export interface Dialogo { chave: number; comando: ComandoDeDialogo; fechar: (acao?: Acao | null) => void }
export type Aviso = Extract<Comando, { command: 'toast' }> & { chave: number };
export type Despejo = Extract<Comando, { command: 'dump' }> & { chave: number };

interface Motor {
  executar(acao: Acao | null | undefined, form?: ControleDoForm | null): Promise<void>;
  registrarForm(controle: ControleDoForm): () => void;
  obterForm(nome: string | undefined): ControleDoForm | undefined;
  tirarAviso(chave: number): void;
  tirarDespejos(): void;
  ocupado: boolean;
  casca: Casca | null;
  pagina: (Pagina & { chave: number }) | null;
  dialogo: Dialogo | null;
  avisos: Aviso[];
  despejos: Despejo[];
}

const Contexto = createContext<Motor | null>(null);

export function useMotor(): Motor {
  const motor = useContext(Contexto);
  if (!motor) throw new Error('useMotor precisa estar dentro de <ProvedorDoMotor>');
  return motor;
}

type Historico = 'novo' | 'troca' | 'nenhum';
interface Pedido { acao: Acao; form: DadosDoForm | null; historico: Historico; doEndereco?: boolean }

export function ProvedorDoMotor({ buscar, children }: { buscar?: typeof fetch; children: ReactNode }) {
  const [casca, setCasca] = useState<Casca | null>(null);
  const [tela, setTela] = useState<{ pagina: Pagina & { chave: number }; comandos: Comando[] } | null>(null);
  const [dialogos, setDialogos] = useState<Dialogo[]>([]);
  const [avisos, setAvisos] = useState<Aviso[]>([]);
  const [despejos, setDespejos] = useState<Despejo[]>([]);
  const [pendentes, setPendentes] = useState(0);

  const formularios = useRef(new Map<string, ControleDoForm>());
  const chave = useRef(0);
  const filaDeDialogos = useRef<Promise<void>>(Promise.resolve());
  const emCurso = useRef<{ post: boolean; controle: AbortController } | null>(null);
  const estaticasEmCurso = useRef(new Set<string>());
  const pedidoDaTela = useRef<Pedido | null>(null);
  const layoutAtual = useRef<string | null>(null);
  const comandosDaChave = useRef(0);

  const abrirDialogo = useCallback((comando: ComandoDeDialogo) => {
    filaDeDialogos.current = Promise.all([filaDeDialogos.current, new Promise<void>((feito) => {
      const k = ++chave.current;
      const fechar = (acao?: Acao | null) => {
        setDialogos((d) => d.filter((x) => x.chave !== k));
        if (acao) void executarRef.current(acao);
        feito();
      };
      setDialogos((d) => [...d, { chave: k, comando, fechar }]);
    })]).then(() => undefined);
  }, []);

  const pedir = useCallback(async (pedido: Pedido) => {
    const { acao, form, historico, doEndereco } = pedido;
    const controle = new AbortController();
    const assinatura = JSON.stringify([acao, form]);
    if (acao.static) {
      // A mesma ação estática com os mesmos dados não sai duas vezes (clique duplo).
      if (estaticasEmCurso.current.has(assinatura)) return;
      estaticasEmCurso.current.add(assinatura);
    } else {
      // Quem está gravando não é interrompido. Uma leitura mais nova substitui a anterior.
      if (emCurso.current?.post && historico !== 'nenhum') return;
      emCurso.current?.controle.abort();
      emCurso.current = { post: !!acao.post, controle };
    }
    setPendentes((n) => n + 1);
    try {
      const resposta = await chamarEngine(acao, form, { buscar, sinal: controle.signal, doEndereco });
      if (!controle.signal.aborted) receberRef.current(resposta, pedido);
    } catch (e) {
      if (controle.signal.aborted) return;
      abrirDialogo({ command: 'message', kind: 'error', text: e instanceof Error ? e.message : String(e) });
    } finally {
      if (acao.static) estaticasEmCurso.current.delete(assinatura);
      else if (emCurso.current?.controle === controle) emCurso.current = null;
      setPendentes((n) => n - 1);
    }
  }, [buscar, abrirDialogo]);

  const executar = useCallback(async (acao: Acao | null | undefined, form?: ControleDoForm | null) => {
    if (!acao || acao.disabled || !acao.class) return;
    const dados = acao.post && form ? { name: form.nome, data: form.dados() } : null;
    await pedir({ acao, form: dados, historico: acao.post || acao.register_state === false ? 'troca' : 'novo' });
  }, [pedir]);

  const rodar = useCallback((comandos: Comando[]) => {
    for (const c of comandos) {
      const depoisDosDialogos = (fn: () => void) => void filaDeDialogos.current.then(fn);
      switch (c.command) {
        case 'message': case 'question': abrirDialogo(c); break;
        case 'toast': { const k = ++chave.current; setAvisos((a) => [...a, { ...c, chave: k }]); break; }
        case 'dump': { const k = ++chave.current; setDespejos((d) => [...d, { ...c, chave: k }]); break; }
        case 'load_page': depoisDosDialogos(() => void executar(c.action, c.form ? formularios.current.get(c.form) : null)); break;
        case 'redirect': { const url = urlSegura(c.url); if (url) depoisDosDialogos(() => location.assign(url)); break; }
        case 'reload': depoisDosDialogos(() => {
          const p = pedidoDaTela.current;
          if (p) void pedir({ ...p, historico: 'troca' });
        }); break;
        case 'send_data': formularios.current.get(c.form)?.aplicar(c.data); break;
        case 'reload_combo': formularios.current.get(c.form)?.recarregarCombo(c.field, c.items, c.default_option); break;
        case 'field_state': formularios.current.get(c.form)?.estado(c.field, c.state); break;
        case 'script': chamarFuncao(c.function, c.args); break;
        default: console.warn('Comando desconhecido do servidor:', c);
      }
    }
  }, [abrirDialogo, executar, pedir]);

  const carregarCasca = useCallback(async () => {
    try {
      const nova = await buscarCasca(buscar);
      setCasca(nova);
      return nova;
    } catch (e) {
      abrirDialogo({ command: 'message', kind: 'error', text: e instanceof Error ? e.message : String(e) });
      return null;
    }
  }, [buscar, abrirDialogo]);

  const receber = (r: Resposta, { acao, form, historico, doEndereco }: Pedido) => {
    if (r.errors) {
      const { fields, form: nome } = r.errors;
      const soltos = formularios.current.get(nome)?.mostrarErros(fields) ?? Object.values(fields).flat();
      if (soltos.length) abrirDialogo({ command: 'message', kind: 'error', text: soltos.join('\n') });
    }
    if (!r.page) return rodar(r.commands);

    const pagina = r.page;
    // Recarregar repete só leitura: depois de gravar, volta para a classe, sem reenviar o formulário.
    pedidoDaTela.current = acao.post
      ? { acao: { class: pagina.class }, form: null, historico: 'troca' }
      : { acao, form, historico: 'troca', doEndereco };
    const url = urlDaAcao(acao.post ? { class: pagina.class } : acao);
    if (historico === 'novo' && url !== location.pathname + location.search) history.pushState(null, '', url);
    else if (historico !== 'nenhum') history.replaceState(null, '', url);

    const layout = pagina.layout ?? 'shell';
    if (layoutAtual.current === 'blank' && layout === 'shell') void carregarCasca();
    layoutAtual.current = layout;
    setTela({ pagina: { ...pagina, layout, chave: ++chave.current }, comandos: r.commands });
  };

  // As funções acima se chamam em círculo; as refs quebram o ciclo sem recriar tudo a cada render.
  const executarRef = useRef(executar);
  const receberRef = useRef(receber);
  executarRef.current = executar;
  receberRef.current = receber;

  // Os formulários da página nova já se registraram aqui: efeito de filho roda antes do efeito do pai.
  useEffect(() => {
    if (!tela || comandosDaChave.current === tela.pagina.chave) return;
    comandosDaChave.current = tela.pagina.chave;
    rodar(tela.comandos);
  }, [tela, rodar]);

  const iniciou = useRef(false);
  useEffect(() => {
    const abrirDoEndereco = (home: Acao | undefined) => {
      const acao = acaoDaUrl(location.search);
      if (acao) void pedir({ acao, form: null, historico: 'nenhum', doEndereco: true });
      else if (home) void pedir({ acao: home, form: null, historico: 'nenhum' });
    };
    if (!iniciou.current) {
      iniciou.current = true;
      void carregarCasca().then((c) => abrirDoEndereco(c?.home));
    }
    const voltar = () => abrirDoEndereco(casca?.home);
    window.addEventListener('popstate', voltar);
    return () => window.removeEventListener('popstate', voltar);
  }, [pedir, carregarCasca, casca]);

  const registrarForm = useCallback((c: ControleDoForm) => {
    formularios.current.set(c.nome, c);
    return () => { if (formularios.current.get(c.nome) === c) formularios.current.delete(c.nome); };
  }, []);
  const obterForm = useCallback((nome: string | undefined) => (nome ? formularios.current.get(nome) : undefined), []);
  const tirarAviso = useCallback((k: number) => setAvisos((a) => a.filter((x) => x.chave !== k)), []);
  const tirarDespejos = useCallback(() => setDespejos([]), []);

  const motor = useMemo<Motor>(() => ({
    executar, registrarForm, obterForm, tirarAviso, tirarDespejos,
    ocupado: pendentes > 0, casca, pagina: tela?.pagina ?? null, dialogo: dialogos[0] ?? null, avisos, despejos,
  }), [executar, registrarForm, obterForm, tirarAviso, tirarDespejos, pendentes, casca, tela, dialogos, avisos, despejos]);

  return <Contexto.Provider value={motor}>{children}</Contexto.Provider>;
}
