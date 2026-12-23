// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Estado de um formulário na tela: valores, erros, campos travados e itens de combo trocados pelo servidor.
import { createContext, useContext, useEffect, useMemo, useReducer, useRef, type ReactNode, type RefObject } from 'react';
import type { ComandoDeLista, EstadoDeCampo, ItemDeCombo } from '../../engine/contrato.ts';
import { useMotor, type ControleDoForm } from '../../engine/Motor.tsx';
import { aplicarMascara } from '../../util/mascara.ts';
import { primeiraEscolha } from './grupos.tsx';

/** O que só alguns campos sabem fazer. Fica em ref para o formulário usar sempre a versão do último desenho. */
export interface Extras {
  itens?: ItemDeCombo[];
  rotulo?: string;
  /** TSortList: os itens que aparecem são o próprio valor. */
  itensSaoValor?: boolean;
  limite?: number;
  mudou?: () => void;
  chaves?: () => string[];
  inserir?: (conteudo: string) => void;
  /** TFieldList: monta o valor a partir das linhas, troca todas, e acha o campo de "itens.0.valor". */
  obter?: () => unknown;
  aplicar?: (valor: unknown) => void;
  traduzir?: (resto: string) => string | undefined;
  comandar?: (comando: ComandoDeLista) => void;
}

interface Campo {
  valor: unknown;
  /** Converte o valor vindo do servidor para o que aparece na tela (ex.: data ISO na máscara). */
  ler: (valor: unknown) => unknown;
  id: string;
  oculto: boolean;
  /** Campo de uma linha de TFieldList: quem envia é a lista. */
  interno?: boolean;
  extras?: RefObject<Extras>;
}

const vazioDe = (campo: Campo) => (Array.isArray(campo.valor) ? [] : typeof campo.valor === 'object' ? null : '');

export class EstadoDoForm implements ControleDoForm {
  campos = new Map<string, Campo>();
  erros: Record<string, string[]> = {};
  travas: Record<string, boolean> = {};
  itens: Record<string, { itens: ItemDeCombo[]; opcaoVazia?: string | false }> = {};
  sugestoes: Record<string, string[]> = {};
  mascaras: Record<string, string> = {};
  /** Campos que estão fora da vista. Os de uma mesma linha somem e voltam juntos. */
  escondidos: Record<string, boolean> = {};
  private linhas = new Set<string[]>();
  /** Campo que deve receber o foco. As abas usam para saber qual abrir. */
  foco: { campo: string; vez: number } | null = null;
  /** Arquivos subindo agora. Enquanto houver, não dá para gravar. */
  espera = 0;

  constructor(readonly nome: string, private avisar: () => void) {}

  registrar(nome: string, campo: Campo): () => void {
    this.campos.set(nome, campo);
    return () => { if (this.campos.get(nome) === campo) this.campos.delete(nome); };
  }
  registrarLinha(nomes: string[], escondida: boolean): () => void {
    this.linhas.add(nomes);
    if (escondida) for (const n of nomes) this.escondidos[n] ??= true;
    return () => { this.linhas.delete(nomes); };
  }
  tem(nome: string): boolean {
    return this.campos.has(nome);
  }
  mudar(nome: string, valor: unknown): void {
    const campo = this.campos.get(nome);
    if (campo) campo.valor = valor;
    this.avisar();
  }
  dados(): Record<string, unknown> {
    return Object.fromEntries([...this.campos].filter(([, c]) => !c.interno).map(([nome, c]) => [nome, c.extras?.current.obter ? c.extras.current.obter() : c.valor]));
  }
  aplicar(dados: Record<string, unknown>): void {
    for (const [nome, valor] of Object.entries(dados)) {
      const campo = this.campos.get(nome);
      if (campo?.extras?.current.aplicar) campo.extras.current.aplicar(valor);
      else if (campo) campo.valor = campo.ler(valor);
    }
    this.avisar();
  }
  esperar(quantos: number): void {
    this.espera += quantos;
    this.avisar();
  }
  limparErros(): void {
    this.erros = {};
    this.avisar();
  }
  /** "itens.0.valor" (posição, do servidor) vira "itens.<linha>.valor" (nome do campo na tela). */
  private nomeNaTela(nome: string): string {
    const lista = this.campos.get(nome.split('.')[0]!);
    return lista?.extras?.current.traduzir?.(nome.slice(nome.indexOf('.') + 1)) ?? nome;
  }
  mostrarErros(recebidos: Record<string, string[]>): string[] {
    const erros = Object.fromEntries(Object.entries(recebidos).map(([nome, textos]) => [this.nomeNaTela(nome), textos]));
    const naTela = (nome: string) => this.campos.get(nome)?.oculto === false && !this.escondidos[nome];
    this.erros = Object.fromEntries(Object.entries(erros).filter(([nome]) => naTela(nome)));
    // O primeiro com erro na ordem da tela, não na ordem em que o servidor respondeu.
    const primeiro = [...this.campos.keys()].find((nome) => this.erros[nome]);
    if (primeiro) this.foco = { campo: primeiro, vez: (this.foco?.vez ?? 0) + 1 };
    this.avisar();
    return Object.entries(erros).filter(([nome]) => !naTela(nome)).flatMap(([, textos]) => textos);
  }
  estado(nome: string, estado: EstadoDeCampo): void {
    const campo = this.campos.get(nome);
    if (estado === 'clear') { if (campo) this.aplicar({ [nome]: vazioDe(campo) }); }
    else if (estado === 'check_all' || estado === 'check_none') this.mudar(nome, estado === 'check_all' ? (campo?.extras?.current.chaves?.() ?? []) : []);
    else if (estado === 'show' || estado === 'hide') {
      for (const n of [...this.linhas].find((l) => l.includes(nome)) ?? [nome]) this.escondidos[n] = estado === 'hide';
      this.avisar();
    } else { this.travas[nome] = estado === 'disable'; this.avisar(); }
  }
  inserir(nome: string, conteudo: string): void {
    this.campos.get(nome)?.extras?.current.inserir?.(conteudo);
  }
  trocarSugestoes(nome: string, textos: string[]): void {
    this.sugestoes[nome] = textos;
    this.avisar();
  }
  trocarMascara(nome: string, mascara: string): void {
    this.mascaras[nome] = mascara;
    const campo = this.campos.get(nome);
    if (campo && mascara) campo.valor = aplicarMascara(String(campo.valor ?? ''), mascara);
    this.avisar();
  }
  comandarLista(comando: ComandoDeLista): void {
    this.campos.get(comando.field)?.extras?.current.comandar?.(comando);
  }
  /** Itens de um campo, já com a troca feita por reload_combo. */
  itensDe(nome: string): ItemDeCombo[] {
    return this.itens[nome]?.itens ?? this.campos.get(nome)?.extras?.current.itens ?? [];
  }
  recarregarCombo(nome: string, itens: ItemDeCombo[], opcaoVazia?: string | false): void {
    this.itens[nome] = { itens, opcaoVazia };
    // O item escolhido pode não existir mais na lista nova.
    const campo = this.campos.get(nome);
    const chaves = itens.map(([k]) => String(k));
    if (campo && Array.isArray(campo.valor)) {
      campo.valor = campo.extras?.current.itensSaoValor ? chaves : campo.valor.filter((v) => chaves.includes(v));
    } else if (campo && !chaves.includes(String(campo.valor))) {
      campo.valor = opcaoVazia === false ? primeiraEscolha(itens) : '';
    }
    this.avisar();
  }
}

const Contexto = createContext<{ form: EstadoDoForm; versao: number } | null>(null);
export const useForm = () => useContext(Contexto);

export function ProvedorDoForm({ nome, className, children }: { nome: string; className?: string; children: ReactNode }) {
  const { registrarForm } = useMotor();
  const [versao, avisar] = useReducer((n: number) => n + 1, 0);
  const estado = useRef<EstadoDoForm>(null);
  estado.current ??= new EstadoDoForm(nome, avisar);
  const form = estado.current;

  useEffect(() => registrarForm(form), [registrarForm, form]);
  useEffect(() => {
    if (form.foco) document.getElementById(form.campos.get(form.foco.campo)?.id ?? '')?.focus();
  }, [form, form.foco]);

  const valor = useMemo(() => ({ form, versao }), [form, versao]);
  return (
    <Contexto.Provider value={valor}>
      <form className={className} name={nome} noValidate onSubmit={(e) => e.preventDefault()}>{children}</form>
    </Contexto.Provider>
  );
}

/** Dentro de outro formulário não abre <form> novo: os campos pertencem ao de fora. */
export function Formulario({ nome, className, children }: { nome: string; className?: string; children: ReactNode }) {
  return useForm() ? <div className={className}>{children}</div> : <ProvedorDoForm nome={nome} className={className}>{children}</ProvedorDoForm>;
}
