// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Parte comum de todo campo (TField): nome, valor, erro, dica, tamanho e acessibilidade.
import { createContext, useCallback, useContext, useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react';
import type { Acao, ItemDeCombo, No } from '../../engine/contrato.ts';
import { chamarFuncao } from '../../engine/funcoes.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { useForm, type EstadoDoForm, type Extras } from './EstadoDoForm.tsx';

export interface PropsDeCampo {
  name: string;
  value?: unknown;
  label?: string;
  editable?: boolean;
  required?: boolean;
  size?: string | number;
  tip?: string;
  placeholder?: string;
  change_action?: Acao;
  exit_action?: Acao;
  /** Nome de função registrada no cliente. Recebe o valor do campo. */
  change_function?: string;
  exit_function?: string;
}

export const texto = (v: unknown): string => (v === null || v === undefined ? '' : String(v));
export const lista = (v: unknown): string[] => (Array.isArray(v) ? v.map(String) : texto(v) ? [String(v)] : []);
export const medida = (v: string | number | null | undefined): string | undefined =>
  (v === null || v === undefined || v === '' ? undefined : /^\d+(\.\d+)?$/.test(String(v)) ? `${v}px` : String(v));

/** Linha de TFieldList em volta do campo: muda o nome interno e conta às ações de qual linha elas saíram. */
export const ContextoDaLinha = createContext<{ prefixo: string; params: () => Record<string, unknown> } | null>(null);

export function idDoCampo(no: No, nomeDoForm?: string): string {
  return no.id ?? `${nomeDoForm ?? 'campo'}_${texto(no.props?.name)}`;
}

/** Executa a ação de um campo dizendo ao servidor de onde ela veio. */
export function useAcionar(nome: string) {
  const { executar } = useMotor();
  const form = useForm()?.form;
  const linha = useContext(ContextoDaLinha);
  return useCallback((acao: Acao | null | undefined, extra?: Record<string, unknown>) => {
    if (acao) void executar({ ...acao, params: { ...acao.params, _field_name: nome, ...linha?.params(), ...extra } }, form);
  }, [executar, form, linha, nome]);
}

interface Opcoes { ler?: (v: unknown) => unknown; oculto?: boolean; extras?: Extras }

export function useCampo(no: No, { ler = texto, oculto = false, extras }: Opcoes = {}) {
  const p = (no.props ?? {}) as unknown as PropsDeCampo;
  const linha = useContext(ContextoDaLinha);
  const nome = linha ? `${linha.prefixo}.${p.name}` : p.name;
  const form = useForm()?.form;
  const id = linha ? `${form?.nome}_${nome}` : idDoCampo(no, form?.nome);
  const [solto, setSolto] = useState(() => ler(p.value));
  const inicial = useRef(solto);
  const ultimo = useRef(solto);
  const refExtras = useRef<Extras>({});
  refExtras.current = extras ?? {};
  const interno = !!linha;

  // Registra antes da pintura para que comandos e ações já encontrem o campo.
  useLayoutEffect(
    () => form?.registrar(nome, { valor: inicial.current, ler, id, oculto, interno, extras: refExtras }),
    // eslint-disable-next-line react-hooks/exhaustive-deps -- ler é estável por componente
    [form, nome, id, oculto, interno],
  );

  const acionar = useAcionar(p.name);
  // Lê na hora: quem chama acabou de mudar o valor, e a tela ainda não foi redesenhada.
  const avisar = (acao: Acao | undefined, funcao: string | undefined) => {
    acionar(acao);
    if (funcao) chamarFuncao(funcao, [form?.campos.has(nome) ? form.campos.get(nome)!.valor : ultimo.current]);
  };

  const erros = form?.erros[nome];
  const idDoErro = `${id}_erro`;
  const bruto = form?.campos.has(nome) ? form.campos.get(nome)!.valor : solto;
  return {
    p, id, nome, erros, idDoErro, form, bruto,
    valor: texto(bruto),
    valores: lista(bruto),
    itens: (padrao: ItemDeCombo[] | undefined) => form?.itens[nome]?.itens ?? padrao ?? [],
    mudar: (v: unknown) => { ultimo.current = v; setSolto(v); form?.mudar(nome, v); },
    acionar,
    aoMudar: () => avisar(p.change_action, p.change_function),
    aoSair: () => avisar(p.exit_action, p.exit_function),
    travado: form?.travas[nome] ?? p.editable === false,
    rotulo: texto(no.props?.nome_do_rotulo) || p.label,
    aria: {
      // Fora do construtor de formulário não há rótulo ligado ao campo: vale o label dele.
      'aria-label': texto(no.props?.rotulo_aria) || (no.props?.nome_do_rotulo ? undefined : p.label),
      'aria-required': p.required || undefined,
      'aria-invalid': erros ? true : undefined,
      'aria-describedby': erros ? idDoErro : undefined,
    },
  };
}

export function CaixaDoCampo({ p, nome, form, erros, idDoErro, children }: { p: PropsDeCampo; nome: string; form?: EstadoDoForm; erros?: string[]; idDoErro: string; children: ReactNode }) {
  const largura = medida(p.size);
  const estilo: CSSProperties | undefined = largura ? { width: largura, maxWidth: '100%' } : undefined;
  return (
    <div className="campo" style={estilo} title={p.tip} hidden={form?.escondidos[nome]}>
      {children}
      {erros && <p className="campo-erro" id={idDoErro}>{erros.join(' ')}</p>}
    </div>
  );
}

/** Mantém o cursor no lugar quando a máscara reescreve o valor no meio da digitação. */
export function useCursor(valor: string) {
  const ref = useRef<HTMLInputElement>(null);
  const doFim = useRef<number | null>(null);
  useLayoutEffect(() => {
    const el = ref.current;
    if (el && doFim.current !== null && document.activeElement === el) {
      const pos = Math.max(0, el.value.length - doFim.current);
      el.setSelectionRange(pos, pos);
    }
    doFim.current = null;
  }, [valor]);
  return { ref, guardar: (el: HTMLInputElement) => { doFim.current = el.value.length - (el.selectionStart ?? el.value.length); } };
}
