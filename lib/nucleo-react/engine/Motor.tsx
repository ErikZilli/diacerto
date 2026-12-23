// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Motor da tela: executa ações, troca a página e roda os comandos que o servidor devolve.
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { urlSegura } from '../util/url.ts';
import { buscarCasca, chamarEngine, enviarArquivo, type DadosDoForm } from './cliente.ts';
import type { Acao, Casca, Comando, ComandoDeGrade, ComandoDeLista, EstadoDeCampo, ItemDeCombo, Pagina, Resposta } from './contrato.ts';
import { acaoDaUrl, urlDaAcao } from './endereco.ts';
import { chamarFuncao, registrarFuncao } from './funcoes.ts';
import { usarIdioma } from '../util/idioma.ts';

export interface ControleDoForm {
  nome: string;
  dados(): Record<string, unknown>;
  aplicar(dados: Record<string, unknown>): void;
  /** Mostra os erros e devolve os textos que não têm campo na tela. */
  mostrarErros(campos: Record<string, string[]>): string[];
  estado(campo: string, estado: EstadoDeCampo): void;
  inserir(campo: string, conteudo: string): void;
  tem(campo: string): boolean;
  trocarSugestoes(campo: string, textos: string[]): void;
  trocarMascara(campo: string, mascara: string): void;
  comandarLista(comando: ComandoDeLista): void;
  recarregarCombo(campo: string, itens: ItemDeCombo[], opcaoVazia?: string | false): void;
}

type ComandoDeDialogo = Extract<Comando, { command: 'message' | 'question' }>;
export interface Dialogo { chave: number; comando: ComandoDeDialogo; fechar: (acao?: Acao | null) => void }
export type Aviso = Extract<Comando, { command: 'toast' }> & { chave: number };
export type Despejo = Extract<Comando, { command: 'dump' }> & { chave: number };

export type Janela = Pagina & { chave: number };

interface Motor {
  executar(acao: Acao | null | undefined, form?: ControleDoForm | null): Promise<void>;
  registrarForm(controle: ControleDoForm): () => void;
  /** O datagrid com id recebe os comandos grid_row. */
  registrarGrade(id: string, receber: (comando: ComandoDeGrade) => void): () => void;
  obterForm(nome: string | undefined): ControleDoForm | undefined;
  /** Chama um serviço e devolve o `data`, sem trocar a tela. Recusa vira null, com a mensagem do servidor na tela. */
  consultar(acao: Acao): Promise<unknown>;
  enviar(servico: Acao, nome: string, arquivo: File): Promise<unknown>;
  fecharJanela(classe?: string): void;
  janelas: Janela[];
  tirarAviso(chave: number): void;
  tirarDespejos(): void;
  ocupado: boolean;
  casca: Casca | null;
  pagina: Janela | null;
  dialogo: Dialogo | null;
  avisos: Aviso[];
  despejos: Despejo[];
  /** Último pedido feito ao servidor, para o painel Trace. */
  rastro: { acao: Acao; form: DadosDoForm | null } | null;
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
  const [pagina, setPagina] = useState<Janela | null>(null);
  const [janelas, setJanelas] = useState<Janela[]>([]);
  // Comandos que esperam a página ou janela nova ser desenhada.
  const [aRodar, setARodar] = useState<{ chave: number; comandos: Comando[] } | null>(null);
  const [dialogos, setDialogos] = useState<Dialogo[]>([]);
  const [avisos, setAvisos] = useState<Aviso[]>([]);
  const [despejos, setDespejos] = useState<Despejo[]>([]);
  const [rastro, setRastro] = useState<Motor['rastro']>(null);
  const [pendentes, setPendentes] = useState(0);

  const formularios = useRef(new Map<string, ControleDoForm>());
  const grades = useRef(new Map<string, (comando: ComandoDeGrade) => void>());
  const chave = useRef(0);
  const filaDeDialogos = useRef<Promise<void>>(Promise.resolve());
  const emCurso = useRef<{ post: boolean; controle: AbortController } | null>(null);
  const estaticasEmCurso = useRef(new Set<string>());
  const pedidoDaTela = useRef<Pedido | null>(null);
  const pilhaDeJanelas = useRef<{ janela: Janela; pedido: Pedido }[]>([]);
  const layoutAtual = useRef<string | null>(null);
  const comandosDaChave = useRef(0);

  const trocarJanelas = useCallback((pilha: { janela: Janela; pedido: Pedido }[]) => {
    pilhaDeJanelas.current = pilha;
    setJanelas(pilha.map((p) => p.janela));
  }, []);
  /** Recarregar a janela repete só leitura: depois de gravar, volta para a classe dela. */
  const abrirJanela = useCallback((pagina: Pagina, pedido: Pedido | null, comandos: Comando[]) => {
    const k = ++chave.current;
    const pilha = pilhaDeJanelas.current;
    const mesma = pilha.findIndex((p) => p.janela.class === pagina.class);
    const leitura = pedido && !pedido.acao.post ? pedido : { acao: { class: pagina.class }, form: null, historico: 'troca' as const };
    trocarJanelas([...pilha.slice(0, mesma < 0 ? undefined : mesma), { janela: { ...pagina, chave: k }, pedido: leitura }]);
    setARodar({ chave: k, comandos });
  }, [trocarJanelas]);
  const fecharJanela = useCallback((classe?: string) => {
    const pilha = pilhaDeJanelas.current;
    trocarJanelas(classe ? pilha.filter((p) => p.janela.class !== classe) : pilha.slice(0, -1));
  }, [trocarJanelas]);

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
      setRastro({ acao, form });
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

  const formDoCampo = (nome: string | null | undefined, campo: string) => (nome ? formularios.current.get(nome) : [...formularios.current.values()].find((f) => f.tem(campo)));

  const rodar = useCallback((comandos: Comando[]) => {
    for (const [i, c] of comandos.entries()) {
      const depoisDosDialogos = (fn: () => void) => void filaDeDialogos.current.then(fn);
      switch (c.command) {
        case 'message': case 'question': abrirDialogo(c); break;
        case 'toast': { const k = ++chave.current; setAvisos((a) => [...a, { ...c, chave: k }]); break; }
        case 'dump': { const k = ++chave.current; setDespejos((d) => [...d, { ...c, chave: k }]); break; }
        case 'load_page': depoisDosDialogos(() => void executar(c.action, c.form ? formularios.current.get(c.form) : null)); break;
        case 'redirect': { const url = urlSegura(c.url); if (url) depoisDosDialogos(() => location.assign(url)); break; }
        case 'reload': depoisDosDialogos(() => {
          const p = pilhaDeJanelas.current.at(-1)?.pedido ?? pedidoDaTela.current;
          if (p) void pedir({ ...p, historico: 'troca' });
        }); break;
        case 'send_data': formularios.current.get(c.form)?.aplicar(c.data); break;
        case 'reload_combo': formularios.current.get(c.form)?.recarregarCombo(c.field, c.items, c.default_option); break;
        case 'field_state': formularios.current.get(c.form)?.estado(c.field, c.state); break;
        case 'insert_content': formularios.current.get(c.form)?.inserir(c.field, c.content); break;
        case 'reload_completion': formDoCampo(c.form, c.field)?.trocarSugestoes(c.field, c.items); break;
        case 'change_mask': formDoCampo(c.form, c.field)?.trocarMascara(c.field, c.mask); break;
        case 'field_list': formDoCampo(c.form, c.field)?.comandarLista(c); break;
        case 'grid_row': grades.current.get(c.grid)?.(c); break;
        // O resto espera a janela ser desenhada: pode ser para um formulário dela.
        case 'open_window': abrirJanela(c.page, null, comandos.slice(i + 1)); return;
        case 'close_window': if (c.all) trocarJanelas([]); else fecharJanela(c.class); break;
        case 'script': chamarFuncao(c.function, c.args); break;
        default: console.warn('Comando desconhecido do servidor:', c);
      }
    }
  }, [abrirDialogo, executar, pedir, abrirJanela, fecharJanela, trocarJanelas]);

  const carregarCasca = useCallback(async () => {
    try {
      const nova = await buscarCasca(buscar);
      await usarIdioma(nova.language);
      setCasca(nova);
      return nova;
    } catch (e) {
      abrirDialogo({ command: 'message', kind: 'error', text: e instanceof Error ? e.message : String(e) });
      return null;
    }
  }, [buscar, abrirDialogo]);

  useEffect(() => registrarFuncao('reload_shell', () => void carregarCasca()), [carregarCasca]);

  const receber = (r: Resposta, { acao, form, historico, doEndereco }: Pedido) => {
    if (r.errors) {
      const { fields, form: nome } = r.errors;
      const soltos = formularios.current.get(nome)?.mostrarErros(fields) ?? Object.values(fields).flat();
      if (soltos.length) abrirDialogo({ command: 'message', kind: 'error', text: soltos.join('\n') });
    }
    if (!r.page) return rodar(r.commands);

    const pagina = r.page;
    // Aberta pelo endereço não há tela atrás: a cortina vira a própria tela.
    if (pagina.target === 'window' || (pagina.container === 'adianti_right_panel' && pedidoDaTela.current)) return abrirJanela(pagina, { acao, form, historico }, r.commands);
    const k = ++chave.current;
    trocarJanelas([]);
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
    setPagina({ ...pagina, layout, chave: k });
    setARodar({ chave: k, comandos: r.commands });
  };

  // As funções acima se chamam em círculo; as refs quebram o ciclo sem recriar tudo a cada render.
  const executarRef = useRef(executar);
  const receberRef = useRef(receber);
  executarRef.current = executar;
  receberRef.current = receber;

  // Os formulários da página nova já se registraram aqui: efeito de filho roda antes do efeito do pai.
  useEffect(() => {
    if (!aRodar || comandosDaChave.current === aRodar.chave) return;
    comandosDaChave.current = aRodar.chave;
    rodar(aRodar.comandos);
  }, [aRodar, rodar]);

  const iniciou = useRef(false);
  useEffect(() => {
    const abrirDoEndereco = (home: Acao | undefined) => {
      const acao = acaoDaUrl(location.search, location.pathname);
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
  const registrarGrade = useCallback((id: string, receber: (comando: ComandoDeGrade) => void) => {
    grades.current.set(id, receber);
    return () => { if (grades.current.get(id) === receber) grades.current.delete(id); };
  }, []);
  const obterForm = useCallback((nome: string | undefined) => (nome ? formularios.current.get(nome) : undefined), []);
  const servico = useCallback(async (chamada: () => Promise<Resposta>) => {
    try {
      const r = await chamada();
      rodar(r.commands);
      return r.data ?? null;
    } catch (e) {
      abrirDialogo({ command: 'message', kind: 'error', text: e instanceof Error ? e.message : String(e) });
      return null;
    }
  }, [rodar, abrirDialogo]);
  const consultar = useCallback((acao: Acao) => servico(() => chamarEngine({ ...acao, static: true }, null, { buscar })), [servico, buscar]);
  const enviar = useCallback((s: Acao, nome: string, arquivo: File) => servico(() => enviarArquivo(s, nome, arquivo, buscar)), [servico, buscar]);
  const tirarAviso = useCallback((k: number) => setAvisos((a) => a.filter((x) => x.chave !== k)), []);
  const tirarDespejos = useCallback(() => setDespejos([]), []);

  const motor = useMemo<Motor>(() => ({
    executar, registrarForm, registrarGrade, obterForm, tirarAviso, tirarDespejos, consultar, enviar, fecharJanela,
    ocupado: pendentes > 0, casca, pagina, janelas, dialogo: dialogos[0] ?? null, avisos, despejos, rastro,
  }), [executar, registrarForm, registrarGrade, obterForm, tirarAviso, tirarDespejos, consultar, enviar, fecharJanela, pendentes, casca, pagina, janelas, dialogos, avisos, despejos, rastro]);

  return <Contexto.Provider value={motor}>{children}</Contexto.Provider>;
}
