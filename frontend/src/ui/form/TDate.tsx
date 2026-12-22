// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import { useMemo, useRef } from 'react';
import type { Acao, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { aplicarMascara, dataParaIso, isoParaData, mascaraDaData } from '../../util/mascara.ts';
import { TIcon } from '../base/TIcon.tsx';
import { CaixaDoCampo, texto, useCampo, useCursor } from './TField.tsx';

interface Props { mask?: string; change_action?: Acao; exit_action?: Acao }

export function TDate({ no }: { no: No }) {
  const { executar } = useMotor();
  const p = (no.props ?? {}) as Props;
  const formato = p.mask ?? 'dd/mm/yyyy';
  // O servidor manda ISO; a tela mostra e devolve na máscara.
  const ler = useMemo(() => (v: unknown) => {
    const iso = /^(\d{4}-\d{2}-\d{2})(T.*)?$/.exec(texto(v))?.[1];
    return iso ? isoParaData(iso, formato) : texto(v);
  }, [formato]);
  const c = useCampo(no, { ler });
  const cursor = useCursor(c.valor);
  const nativo = useRef<HTMLInputElement>(null);
  const avisado = useRef(c.valor);

  const mudar = (v: string) => {
    c.mudar(v);
    // Só avisa com data completa ou campo vazio, e não a cada tecla.
    if (p.change_action && v !== avisado.current && (!v || dataParaIso(v, formato))) {
      avisado.current = v;
      void executar(p.change_action, c.form);
    }
  };
  return (
    <CaixaDoCampo {...c}>
      <span className="com-icone right">
        <input ref={cursor.ref} id={c.id} name={c.p.name} type="text" inputMode="numeric" autoComplete="off" className="entrada" value={c.valor}
          placeholder={c.p.placeholder} disabled={c.travado} {...c.aria}
          onChange={(e) => { cursor.guardar(e.target); mudar(aplicarMascara(e.target.value, mascaraDaData(formato))); }}
          onBlur={() => { if (p.exit_action) void executar(p.exit_action, c.form); }} />
        <input ref={nativo} type="date" className="data-nativa" tabIndex={-1} aria-hidden="true" disabled={c.travado}
          value={dataParaIso(c.valor, formato)} onChange={(e) => mudar(isoParaData(e.target.value, formato))} />
        <button type="button" className="botao-interno" aria-label="Abrir calendário" disabled={c.travado} onClick={() => nativo.current?.showPicker?.()}>
          <TIcon icone="far:calendar" />
        </button>
      </span>
    </CaixaDoCampo>
  );
}
