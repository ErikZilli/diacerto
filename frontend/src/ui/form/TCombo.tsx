// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import { useMemo } from 'react';
import type { Acao, ItemDeCombo, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { CaixaDoCampo, texto, useCampo } from './TField.tsx';

interface Props { items?: ItemDeCombo[]; default_option?: string | false; change_action?: Acao }

export function TCombo({ no }: { no: No }) {
  const { executar } = useMotor();
  const p = (no.props ?? {}) as Props;
  // Sem opção vazia o navegador mostra o primeiro item, então é ele que precisa ser enviado.
  const ler = useMemo(() => (v: unknown) => texto(v) || (p.default_option === false ? texto(p.items?.[0]?.[0]) : ''), [p]);
  const c = useCampo(no, { ler });
  const trocado = c.form?.itens[c.p.name];
  const itens = trocado?.itens ?? p.items ?? [];
  const vazia = trocado?.opcaoVazia ?? p.default_option ?? '';
  return (
    <CaixaDoCampo {...c}>
      <select id={c.id} name={c.p.name} className="entrada" value={c.valor} disabled={c.travado} {...c.aria}
        onChange={(e) => { c.mudar(e.target.value); if (p.change_action) void executar(p.change_action, c.form); }}>
        {vazia !== false && <option value="">{vazia}</option>}
        {itens.map(([chave, rotulo]) => <option key={chave} value={String(chave)}>{rotulo}</option>)}
      </select>
    </CaixaDoCampo>
  );
}
