// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// Estado de um formulário na tela: valores, erros, campos travados e itens de combo trocados pelo servidor.
import { createContext, useContext, useEffect, useMemo, useReducer, useRef, type ReactNode, type RefObject } from 'react';
import type { EstadoDeCampo, ItemDeCombo } from '../../engine/contrato.ts';
import { useMotor, type ControleDoForm } from '../../engine/Motor.tsx';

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
  /** Campo que deve receber o foco. As abas usam para saber qual abrir. */
  foco: { campo: string; vez: number } | null = null;
  /** Arquivos subindo agora. Enquanto houver, não dá para gravar. */
  espera = 0;

  constructor(readonly nome: string, private avisar: () => void) {}

  registrar(nome: string, campo: Campo): () => void {
    this.campos.set(nome, campo);
    return () => { if (this.campos.get(nome) === campo) this.campos.delete(nome); };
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
    const naTela = (nome: string) => this.campos.get(nome)?.oculto === false;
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
    else { this.travas[nome] = estado === 'disable'; this.avisar(); }
  }
  inserir(nome: string, conteudo: string): void {
    this.campos.get(nome)?.extras?.current.inserir?.(conteudo);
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
      campo.valor = opcaoVazia === false && itens[0] ? String(itens[0][0]) : '';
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
