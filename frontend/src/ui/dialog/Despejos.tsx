// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// Saída do a_dump em modo debug. Texto puro, nunca HTML.
import { useMotor } from '../../engine/Motor.tsx';
import { _t } from '../../util/idioma.ts';

export function Despejos() {
  const { despejos, tirarDespejos } = useMotor();
  return despejos.length > 0 && (
    <section className="despejos" aria-label={_t('Depuração')}>
      <header><b>{_t('Depuração')}</b><button type="button" className="botao" onClick={tirarDespejos}>{_t('Limpar')}</button></header>
      {despejos.map((d) => <div key={d.chave}><small>{d.time} {d.title}</small><pre>{d.text}</pre></div>)}
    </section>
  );
}
