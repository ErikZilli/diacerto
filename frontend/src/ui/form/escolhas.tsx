// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// Campos de escolha: TCombo, TSelect, TMultiCombo, TMultiEntry, TMultiSearch, TUniqueSearch, TCheckButton, TCheckGroup e TRadioGroup.
import { useMemo } from 'react';
import type { Acao, ItemDeCombo, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { Seletor } from './Seletor.tsx';
import { CaixaDoCampo, lista, medida, texto, useCampo } from './TField.tsx';

interface PropsDeLista { items?: ItemDeCombo[]; default_option?: string | false; change_action?: Acao; search?: boolean }

export function TCombo({ no }: { no: No }) {
  const p = (no.props ?? {}) as PropsDeLista;
  // Sem opção vazia o navegador mostra o primeiro item, então é ele que precisa ser enviado.
  const ler = useMemo(() => (v: unknown) => texto(v) || (p.default_option === false ? texto(p.items?.[0]?.[0]) : ''), [p]);
  const c = useCampo(no, { ler });
  const itens = c.itens(p.items);
  const vazia = c.form?.itens[c.nome]?.opcaoVazia ?? p.default_option ?? '';
  const mudar = (v: string) => { c.mudar(v); c.acionar(p.change_action); };
  if (p.search) {
    return (
      <CaixaDoCampo {...c}>
        <Seletor id={c.id} aria={c.aria} travado={c.travado} itens={itens} valores={c.valor ? [c.valor] : []} mudar={([v = '']) => mudar(v)}
          placeholder={c.p.placeholder ?? (vazia || undefined)} semLimpar={vazia === false} />
      </CaixaDoCampo>
    );
  }
  return (
    <CaixaDoCampo {...c}>
      <select id={c.id} name={c.nome} className="entrada" value={c.valor} disabled={c.travado} {...c.aria} onChange={(e) => mudar(e.target.value)}>
        {vazia !== false && <option value="">{vazia}</option>}
        {itens.map(([k, r]) => <option key={k} value={String(k)}>{r}</option>)}
      </select>
    </CaixaDoCampo>
  );
}

export function TSelect({ no }: { no: No }) {
  const p = (no.props ?? {}) as PropsDeLista & { height?: number | string; multiple?: boolean };
  const multiplo = p.multiple !== false;
  const c = useCampo(no, { ler: multiplo ? lista : texto });
  const itens = c.itens(p.items);
  const mudar = (v: string[]) => { c.mudar(multiplo ? v : v[0] ?? ''); c.acionar(p.change_action); };
  return (
    <CaixaDoCampo {...c}>
      {p.search
        ? <Seletor id={c.id} aria={c.aria} travado={c.travado} itens={itens} valores={c.valores} mudar={mudar} multiplo={multiplo} placeholder={c.p.placeholder} />
        : (
          <select id={c.id} name={c.nome} className="entrada lista-alta" size={multiplo ? undefined : 5} multiple={multiplo} style={{ height: medida(p.height) }} disabled={c.travado}
            value={multiplo ? c.valores : c.valor} {...c.aria} onChange={(e) => mudar([...e.target.selectedOptions].map((o) => o.value))}>
            {typeof p.default_option === 'string' && <option value="">{p.default_option}</option>}
            {itens.map(([k, r]) => <option key={k} value={String(k)}>{r}</option>)}
          </select>
        )}
    </CaixaDoCampo>
  );
}

export function TMultiCombo({ no }: { no: No }) {
  const p = (no.props ?? {}) as PropsDeLista;
  const c = useCampo(no, { ler: lista });
  return (
    <CaixaDoCampo {...c}>
      <Seletor id={c.id} aria={c.aria} travado={c.travado} itens={c.itens(p.items)} valores={c.valores} multiplo placeholder={c.p.placeholder ?? 'Escolha'}
        mudar={(v) => { c.mudar(v); c.acionar(p.change_action); }} />
    </CaixaDoCampo>
  );
}

const SEM_ITENS: ItemDeCombo[] = [];
export function TMultiEntry({ no }: { no: No }) {
  const p = (no.props ?? {}) as { max_size?: number; change_action?: Acao };
  const c = useCampo(no, { ler: lista });
  return (
    <CaixaDoCampo {...c}>
      <Seletor id={c.id} aria={c.aria} travado={c.travado} itens={SEM_ITENS} valores={c.valores} multiplo livre maximo={p.max_size} placeholder={c.p.placeholder ?? 'Digite e aperte Enter'}
        mudar={(v) => { c.mudar(v); c.acionar(p.change_action); }} />
    </CaixaDoCampo>
  );
}

interface PropsDeBusca { items?: ItemDeCombo[]; service?: Acao; min_length?: number; max_size?: number; allow_clear?: boolean; allow_search?: boolean; change_action?: Acao }
function CampoDeBusca({ no, multiplo }: { no: No; multiplo: boolean }) {
  const { consultar } = useMotor();
  const p = (no.props ?? {}) as PropsDeBusca;
  const c = useCampo(no, { ler: multiplo ? lista : texto });
  const { service } = p;
  const buscar = service && (async (q: string) => {
    const r = await consultar({ ...service, params: { ...service.params, value: q } });
    return Array.isArray(r) ? (r as ItemDeCombo[]) : [];
  });
  return (
    <CaixaDoCampo {...c}>
      <Seletor id={c.id} aria={c.aria} travado={c.travado} itens={c.itens(p.items)} buscar={buscar} minimo={p.min_length ?? 1} valores={c.valores} multiplo={multiplo} maximo={p.max_size}
        semLimpar={p.allow_clear === false} semBusca={p.allow_search === false} placeholder={c.p.placeholder ?? 'Buscar'}
        mudar={(v) => { c.mudar(multiplo ? v : v[0] ?? ''); c.acionar(p.change_action); }} />
    </CaixaDoCampo>
  );
}
export const TMultiSearch = ({ no }: { no: No }) => <CampoDeBusca no={no} multiplo />;
export const TUniqueSearch = ({ no }: { no: No }) => <CampoDeBusca no={no} multiplo={false} />;

export function TCheckButton({ no }: { no: No }) {
  const p = (no.props ?? {}) as { index_value?: string | number; use_switch?: boolean; caption?: string; change_action?: Acao };
  const marcado = String(p.index_value ?? 'on');
  // Valor diferente do index_value é o mesmo que desmarcado.
  const ler = useMemo(() => (v: unknown) => (texto(v) === marcado ? marcado : ''), [marcado]);
  const c = useCampo(no, { ler });
  return (
    <CaixaDoCampo {...c}>
      <span className="marcador">
        <input type="checkbox" role={p.use_switch ? 'switch' : undefined} className={p.use_switch ? 'chave' : undefined} id={c.id} name={c.nome} checked={c.valor === marcado} disabled={c.travado} {...c.aria}
          onChange={(e) => { c.mudar(e.target.checked ? marcado : ''); c.acionar(p.change_action); }} />
        {p.caption && <span onClick={() => document.getElementById(c.id)?.click()}>{p.caption}</span>}
      </span>
    </CaixaDoCampo>
  );
}

interface PropsDeGrupo { items?: ItemDeCombo[]; layout?: 'vertical' | 'horizontal'; break_items?: number; use_button?: boolean; use_switch?: boolean; check_all?: boolean; change_action?: Acao }
const classeDoGrupo = (p: PropsDeGrupo) => `opcoes ${p.use_button ? 'em-botoes' : ''} ${p.layout === 'horizontal' || p.use_button ? 'horizontal' : ''} ${p.break_items ? 'em-colunas' : ''}`;
const colunasDoGrupo = (p: PropsDeGrupo) => (p.break_items ? { gridTemplateColumns: `repeat(${p.break_items}, minmax(0, auto))` } : undefined);

export function TCheckGroup({ no }: { no: No }) {
  const p = (no.props ?? {}) as PropsDeGrupo;
  const c = useCampo(no, { ler: lista, extras: { chaves: () => chaves } });
  const itens = c.itens(p.items);
  const chaves = itens.map(([k]) => String(k));
  // Sai na ordem dos itens, não na ordem dos cliques.
  const mudar = (v: string[]) => { c.mudar(chaves.filter((k) => v.includes(k))); c.acionar(p.change_action); };
  const todos = chaves.length > 0 && chaves.every((k) => c.valores.includes(k));
  const classe = p.use_switch ? 'chave' : undefined;
  return (
    <CaixaDoCampo {...c}>
      <div role="group" id={c.id} tabIndex={-1} className={classeDoGrupo(p)} style={colunasDoGrupo(p)} aria-label={c.rotulo} aria-describedby={c.aria['aria-describedby']}>
        {p.check_all && <label className="marcador"><input type="checkbox" className={classe} checked={todos} disabled={c.travado} onChange={() => mudar(todos ? [] : chaves)} />Marcar todos</label>}
        {itens.map(([k, r]) => {
          const chave = String(k);
          const marcado = c.valores.includes(chave);
          return (
            <label key={chave} className="marcador">
              <input type="checkbox" className={classe} name={c.nome} value={chave} checked={marcado} disabled={c.travado}
                onChange={() => mudar(marcado ? c.valores.filter((v) => v !== chave) : [...c.valores, chave])} />{r}
            </label>
          );
        })}
      </div>
    </CaixaDoCampo>
  );
}

export function TRadioGroup({ no }: { no: No }) {
  const p = (no.props ?? {}) as PropsDeGrupo;
  const c = useCampo(no);
  return (
    <CaixaDoCampo {...c}>
      <div role="radiogroup" id={c.id} tabIndex={-1} className={classeDoGrupo(p)} style={colunasDoGrupo(p)} aria-label={c.rotulo} aria-required={c.p.required} aria-invalid={c.aria['aria-invalid']} aria-describedby={c.aria['aria-describedby']}>
        {c.itens(p.items).map(([k, r]) => (
          <label key={k} className="marcador">
            <input type="radio" name={`${c.form?.nome}_${c.nome}`} value={String(k)} checked={c.valor === String(k)} disabled={c.travado}
              onChange={() => { c.mudar(String(k)); c.acionar(p.change_action); }} />{r}
          </label>
        ))}
      </div>
    </CaixaDoCampo>
  );
}
