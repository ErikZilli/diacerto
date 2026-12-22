// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import type { Acao, No } from '../../engine/contrato.ts';
import { chamarFuncao } from '../../engine/funcoes.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { EstadoDoForm, useForm } from './EstadoDoForm.tsx';

interface Props { name?: string; label?: string; icon?: string; class?: string; action?: Acao; function?: string; tip?: string; form?: string; principal?: boolean }

export function TButton({ no }: { no: No }) {
  const { executar, obterForm } = useMotor();
  const contexto = useForm();
  const p = (no.props ?? {}) as Props;
  const clicar = () => {
    if (p.function) chamarFuncao(p.function);
    if (!p.action) return;
    const form = p.form ? obterForm(p.form) : contexto?.form;
    if (p.action.post && form instanceof EstadoDoForm) form.limparErros();
    void executar(p.action, form);
  };
  const travado = p.action?.disabled || (!!p.action?.post && !!contexto?.form.espera) || (p.name ? contexto?.form.travas[p.name] : false);
  return (
    // O principal é type=submit para o Enter funcionar em qualquer campo.
    <button id={no.id} type={p.principal ? 'submit' : 'button'} className={`botao ${p.class ?? ''}`} title={p.tip} disabled={travado}
      aria-label={p.label ? undefined : p.tip} onClick={clicar}>
      <TIcon icone={p.icon} />{p.label}
    </button>
  );
}
