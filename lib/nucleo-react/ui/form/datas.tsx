// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// TDate, TDateTime e TTime: texto com máscara e o seletor do próprio navegador no botão.
import { useMemo, useRef } from 'react';
import type { No } from '../../engine/contrato.ts';
import { aplicarMascara, dataParaIso, isoParaData, mascaraDaData } from '../../util/mascara.ts';
import { TIcon } from '../base/TIcon.tsx';
import { CaixaDoCampo, texto, useCampo, useCursor } from './TField.tsx';
import { _t } from '../../util/idioma.ts';

interface Props { mask?: string }
const ISO = /^(\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}.*)?|\d{2}:\d{2}(:\d{2}.*)?)$/;

function CampoDeData({ no, padrao }: { no: No; padrao: string }) {
  const p = (no.props ?? {}) as Props;
  const formato = p.mask ?? padrao;
  // O servidor manda ISO; a tela mostra e devolve na máscara.
  const ler = useMemo(() => (v: unknown) => (ISO.test(texto(v)) ? isoParaData(texto(v), formato) : texto(v)), [formato]);
  const c = useCampo(no, { ler });
  const cursor = useCursor(c.valor);
  const nativo = useRef<HTMLInputElement>(null);
  const avisado = useRef(c.valor);
  const [temData, temHora] = [formato.includes('d'), formato.includes('h')];

  const mudar = (v: string) => {
    c.mudar(v);
    // Só avisa com o valor completo ou vazio, e não a cada tecla.
    if (v !== avisado.current && (!v || dataParaIso(v, formato))) {
      avisado.current = v;
      c.aoMudar();
    }
  };
  return (
    <CaixaDoCampo {...c}>
      <span className="com-icone right">
        <input ref={cursor.ref} id={c.id} name={c.nome} type="text" inputMode="numeric" autoComplete="off" className="entrada" value={c.valor}
          placeholder={c.p.placeholder} disabled={c.travado} {...c.aria}
          onChange={(e) => { cursor.guardar(e.target); mudar(aplicarMascara(e.target.value, mascaraDaData(formato))); }}
          onBlur={() => c.aoSair()} />
        <input ref={nativo} type={temData ? (temHora ? 'datetime-local' : 'date') : 'time'} className="data-nativa" tabIndex={-1} aria-hidden="true" disabled={c.travado}
          value={dataParaIso(c.valor, formato)} onChange={(e) => mudar(isoParaData(e.target.value, formato))} />
        <button type="button" className="botao-interno" aria-label={temData ? _t('Abrir calendário') : _t('Abrir relógio')} disabled={c.travado} onClick={() => nativo.current?.showPicker?.()}>
          <TIcon icone={temData ? 'far:calendar' : 'far:clock'} />
        </button>
      </span>
    </CaixaDoCampo>
  );
}
export const TDate = ({ no }: { no: No }) => <CampoDeData no={no} padrao="dd/mm/yyyy" />;
export const TDateTime = ({ no }: { no: No }) => <CampoDeData no={no} padrao="dd/mm/yyyy hh:ii" />;
export const TTime = ({ no }: { no: No }) => <CampoDeData no={no} padrao="hh:ii" />;
