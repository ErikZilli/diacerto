// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// Parte comum de todo campo (TField): nome, valor, erro, dica, tamanho e acessibilidade.
import { useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react';
import type { No } from '../../engine/contrato.ts';
import { useForm } from './EstadoDoForm.tsx';

export interface PropsDeCampo {
  name: string;
  value?: unknown;
  label?: string;
  editable?: boolean;
  required?: boolean;
  size?: string | number;
  tip?: string;
  placeholder?: string;
}

export const texto = (v: unknown): string => (v === null || v === undefined ? '' : String(v));

export function idDoCampo(no: No, nomeDoForm?: string): string {
  return no.id ?? `${nomeDoForm ?? 'campo'}_${texto(no.props?.name)}`;
}

export function useCampo(no: No, { ler = texto, oculto = false }: { ler?: (v: unknown) => unknown; oculto?: boolean } = {}) {
  const p = (no.props ?? {}) as unknown as PropsDeCampo;
  const contexto = useForm();
  const form = contexto?.form;
  const id = idDoCampo(no, form?.nome);
  const [solto, setSolto] = useState(() => ler(p.value));
  const inicial = useRef(solto);

  // Registra antes da pintura para que comandos e ações já encontrem o campo.
  useLayoutEffect(
    () => form?.registrar(p.name, { valor: inicial.current, ler, id, oculto }),
    // eslint-disable-next-line react-hooks/exhaustive-deps -- ler é estável por componente
    [form, p.name, id, oculto],
  );

  const erros = form?.erros[p.name];
  const idDoErro = `${id}_erro`;
  return {
    p, id, erros, idDoErro, form,
    valor: texto(form?.campos.has(p.name) ? form.campos.get(p.name)!.valor : solto),
    mudar: (v: unknown) => { setSolto(v); form?.mudar(p.name, v); },
    travado: form?.travas[p.name] ?? p.editable === false,
    aria: {
      'aria-label': texto(no.props?.rotulo_aria) || undefined,
      'aria-required': p.required || undefined,
      'aria-invalid': erros ? true : undefined,
      'aria-describedby': erros ? idDoErro : undefined,
    },
  };
}

function tamanho(size: string | number | undefined): CSSProperties | undefined {
  if (size === undefined || size === null || size === '') return undefined;
  const t = String(size);
  return { width: /^\d+(\.\d+)?$/.test(t) ? `${t}px` : t, maxWidth: '100%' };
}

export function CaixaDoCampo({ p, erros, idDoErro, children }: { p: PropsDeCampo; erros?: string[]; idDoErro: string; children: ReactNode }) {
  return (
    <div className="campo" style={tamanho(p.size)} title={p.tip}>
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

