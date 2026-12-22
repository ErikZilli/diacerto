// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// Estado de um formulário na tela: valores, erros, campos travados e itens de combo trocados pelo servidor.
import { createContext, useContext, useEffect, useMemo, useReducer, useRef, type ReactNode } from 'react';
import type { ItemDeCombo } from '../../engine/contrato.ts';
import { useMotor, type ControleDoForm } from '../../engine/Motor.tsx';

interface Campo {
  valor: unknown;
  /** Converte o valor vindo do servidor para o que aparece na tela (ex.: data ISO na máscara). */
  ler: (valor: unknown) => unknown;
  id: string;
  oculto: boolean;
}

export class EstadoDoForm implements ControleDoForm {
  campos = new Map<string, Campo>();
  erros: Record<string, string[]> = {};
  travas: Record<string, boolean> = {};
  itens: Record<string, { itens: ItemDeCombo[]; opcaoVazia?: string | false }> = {};
  /** Campo que deve receber o foco. As abas usam para saber qual abrir. */
  foco: { campo: string; vez: number } | null = null;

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
    return Object.fromEntries([...this.campos].map(([nome, c]) => [nome, c.valor]));
  }
  aplicar(dados: Record<string, unknown>): void {
    for (const [nome, valor] of Object.entries(dados)) {
      const campo = this.campos.get(nome);
      if (campo) campo.valor = campo.ler(valor);
    }
    this.avisar();
  }
  limparErros(): void {
    this.erros = {};
    this.avisar();
  }
  mostrarErros(erros: Record<string, string[]>): string[] {
    const naTela = (nome: string) => this.campos.get(nome)?.oculto === false;
    this.erros = Object.fromEntries(Object.entries(erros).filter(([nome]) => naTela(nome)));
    // O primeiro com erro na ordem da tela, não na ordem em que o servidor respondeu.
    const primeiro = [...this.campos.keys()].find((nome) => this.erros[nome]);
    if (primeiro) this.foco = { campo: primeiro, vez: (this.foco?.vez ?? 0) + 1 };
    this.avisar();
    return Object.entries(erros).filter(([nome]) => !naTela(nome)).flatMap(([, textos]) => textos);
  }
  estado(nome: string, estado: 'enable' | 'disable' | 'clear'): void {
    if (estado === 'clear') this.mudar(nome, '');
    else { this.travas[nome] = estado === 'disable'; this.avisar(); }
  }
  recarregarCombo(nome: string, itens: ItemDeCombo[], opcaoVazia?: string | false): void {
    this.itens[nome] = { itens, opcaoVazia };
    // O item escolhido pode não existir mais na lista nova.
    const campo = this.campos.get(nome);
    if (campo && !itens.some(([k]) => String(k) === campo.valor)) {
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
