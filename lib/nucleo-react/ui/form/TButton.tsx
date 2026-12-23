// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import type { Acao, No } from '../../engine/contrato.ts';
import { chamarFuncao } from '../../engine/funcoes.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { EstadoDoForm, useForm } from './EstadoDoForm.tsx';

interface Props { name?: string; label?: string; icon?: string; class?: string; action?: Acao; function?: string; tip?: string; form?: string; close_window?: boolean; principal?: boolean }

export function TButton({ no }: { no: No }) {
  const { executar, obterForm, fecharJanela } = useMotor();
  const contexto = useForm();
  const p = (no.props ?? {}) as Props;
  const clicar = () => {
    if (p.function) chamarFuncao(p.function);
    // Os dados são lidos em executar, antes de a janela sair da tela.
    if (p.action) enviar(p.action);
    if (p.close_window) fecharJanela();
  };
  const enviar = (acao: Acao) => {
    const form = p.form ? obterForm(p.form) : contexto?.form;
    if (acao.post && form instanceof EstadoDoForm) form.limparErros();
    void executar(acao, form);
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
