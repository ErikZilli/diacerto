// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Lista de campos (mestre e detalhe). Cada linha registra os seus campos no formulário como "lista.<linha>.campo", e o envio monta uma lista de objetos.
import { useEffect, useMemo, useRef, useState } from 'react';
import type { Acao, ComandoDeLista, No } from '../../engine/contrato.ts';
import { chamarFuncao } from '../../engine/funcoes.ts';
import { lerNumero, numeroDaMascara, type MascaraNumerica } from '../../util/mascara.ts';
import { moverPara, pegar, receber } from '../base/arrastar.ts';
import { TIcon } from '../base/TIcon.tsx';
import { Desenho } from '../Desenho.tsx';
import { CaixaDoCampo, ContextoDaLinha, medida, texto, useCampo } from './TField.tsx';
import { _t } from '../../util/idioma.ts';

type Dados = Record<string, unknown>;
interface CampoDaLista { label?: string; width?: string | number; sum?: boolean; uniqid?: boolean; field: No }
interface Props {
  fields?: CampoDaLista[]; rows?: Dados[]; sortable?: boolean; removable?: boolean; clonable?: boolean; header?: boolean; height?: string | number | null;
  row_actions?: { title: string; icon?: string; action?: Acao; function?: string }[]; remove_action?: Acao | null; sort_action?: Acao | null; clone_action?: Acao | null; total_update_action?: Acao | null;
}
interface Linha { id: string; dados: Dados }

const MASCARA: MascaraNumerica = { decimals: 2, decimal_separator: ',', thousand_separator: '.' };
const ESPERA_DO_TOTAL = 400;
let contador = 0;
const novaLinha = (dados: Dados): Linha => ({ id: `l${++contador}`, dados });
const lerLinhas = (v: unknown): Dados[] => (Array.isArray(v) ? v.filter((x): x is Dados => typeof x === 'object' && x !== null) : []);
const nomeDe = (f: CampoDaLista) => texto(f.field.props?.name);
const codigoUnico = () => crypto.randomUUID().replaceAll('-', '').slice(0, 16);

export function TFieldList({ no }: { no: No }) {
  const p = (no.props ?? {}) as Props;
  const campos = p.fields ?? [];
  const visiveis = campos.filter((f) => f.field.type !== 'THidden');
  const ocultos = campos.filter((f) => f.field.type === 'THidden');
  const [linhas, setLinhas] = useState(() => lerLinhas(p.rows).map(novaLinha));
  // Em ref para o envio enxergar a troca antes do próximo desenho.
  const atuais = useRef(linhas);
  const trocar = (novas: Linha[]) => { atuais.current = novas; setLinhas(novas); };

  const dadosDe = (l: Linha): Dados => Object.fromEntries(campos.map((f) => {
    const campo = c.form?.campos.get(`${c.nome}.${l.id}.${nomeDe(f)}`);
    return [nomeDe(f), campo ? (campo.extras?.current.obter?.() ?? campo.valor) : l.dados[nomeDe(f)] ?? ''];
  }));
  const c = useCampo(no, {
    ler: lerLinhas,
    extras: {
      comandar: (comando) => comandar(comando),
      obter: () => atuais.current.map(dadosDe),
      aplicar: (v) => trocar(lerLinhas(v).map(novaLinha)),
      traduzir: (resto) => {
        const m = /^(\d+)\.(.+)$/.exec(resto);
        const linha = m && atuais.current[Number(m[1])];
        return linha ? `${c.nome}.${linha.id}.${m![2]}` : undefined;
      },
    },
  });

  const paramsDe = (id: string) => {
    const i = atuais.current.findIndex((l) => l.id === id);
    return { _row_id: id, _row_index: i, _row_data: i < 0 ? {} : dadosDe(atuais.current[i]!) };
  };
  const comUnico = (dados: Dados): Dados => ({ ...dados, ...Object.fromEntries(campos.filter((f) => f.uniqid).map((f) => [nomeDe(f), codigoUnico()])) });
  const focar = useRef<string | null>(null);
  const adicionar = () => {
    const nova = novaLinha(comUnico({}));
    focar.current = nova.id;
    trocar([...atuais.current, nova]);
  };
  useEffect(() => {
    if (!focar.current) return;
    const primeiro = visiveis[0] && c.form?.campos.get(`${c.nome}.${focar.current}.${nomeDe(visiveis[0])}`);
    focar.current = null;
    if (primeiro) document.getElementById(primeiro.id)?.focus();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- só depois de incluir linha
  }, [linhas]);
  const comandar = ({ op, start = 0, length = 0, rows = 1 }: ComandoDeLista) => {
    const linhas = atuais.current;
    const vazia = () => novaLinha(comUnico({}));
    if (op === 'add_rows') return trocar([...linhas, ...Array.from({ length: rows }, vazia)]);
    // Como na origem: length 0 vai até o fim, e quem apaga até o fim deixa uma linha vazia.
    const fim = length ? start + length : linhas.length;
    trocar([...linhas.filter((_, i) => i < start || i >= fim), ...(fim >= linhas.length ? [vazia()] : [])]);
  };
  const clonar = (i: number) => {
    const origem = atuais.current[i]!;
    const nova = novaLinha(comUnico(dadosDe(origem)));
    trocar(atuais.current.toSpliced(i + 1, 0, nova));
    c.acionar(p.clone_action, paramsDe(nova.id));
  };
  const tirar = (id: string) => {
    const params = paramsDe(id);
    trocar(atuais.current.filter((l) => l.id !== id));
    c.acionar(p.remove_action, params);
  };
  const ordenar = (de: number, para: number) => {
    if (de < 0 || de === para) return;
    const { id } = atuais.current[de]!;
    trocar(moverPara(atuais.current, de, para));
    c.acionar(p.sort_action, paramsDe(id));
  };

  const totais = visiveis.map((f) => {
    if (!f.sum) return null;
    const m = (f.field.props?.numeric_mask as MascaraNumerica | undefined) ?? MASCARA;
    const soma = linhas.reduce((t, l) => t + numeroDaMascara(lerNumero(dadosDe(l)[nomeDe(f)], m), m), 0);
    return lerNumero(soma.toFixed(m.decimals), m);
  });
  const temTotal = totais.some((t) => t !== null);
  const assinatura = totais.join('|');
  const avisado = useRef<string | null>(null);
  useEffect(() => {
    // Na primeira pintura os campos ainda estão se registrando: esse total é o ponto de partida.
    if (avisado.current === null || avisado.current === assinatura) { avisado.current = assinatura; return; }
    const t = setTimeout(() => { avisado.current = assinatura; c.acionar(p.total_update_action); }, ESPERA_DO_TOTAL);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- só quando o total muda
  }, [assinatura]);

  const mexe = !c.travado;
  const temAcoes = mexe && (p.removable !== false || p.clonable || p.sortable || !!p.row_actions?.length);
  const colunas = visiveis.length + (mexe && p.sortable ? 1 : 0) + (temAcoes ? 1 : 0);
  return (
    <CaixaDoCampo {...c}>
      <div id={c.id} tabIndex={-1} role="group" aria-label={c.rotulo} className="grade-rolagem lista-de-campos" style={{ maxHeight: medida(p.height) }}>
        <table className="tabela">
          {p.header !== false && (
            <thead><tr>
              {mexe && p.sortable && <th className="grade-marca" />}
              {visiveis.map((f) => <th key={nomeDe(f)} scope="col" style={{ width: medida(f.width) }} className={f.sum || f.field.type === 'TNumeric' ? 'al-right' : f.field.type === 'TSpinner' ? 'al-center' : 'al-left'}>{f.label}</th>)}
              {temAcoes && <th className="grade-acoes"><span className="so-leitor">{_t('Ações')}</span></th>}
            </tr></thead>
          )}
          <tbody>
            {linhas.map((l, i) => (
              <LinhaDaLista key={l.id} nome={c.nome} linha={l} params={paramsDe} visiveis={visiveis} ocultos={ocultos} travada={!mexe}
                soltar={mexe && p.sortable ? receber([c.nome], (_, id) => ordenar(atuais.current.findIndex((x) => x.id === id), i)) : {}}
                alca={mexe && p.sortable && <td className="grade-marca"><span className="alca" title={_t('Arraste para mudar a ordem')} {...pegar(c.nome, l.id)}><TIcon icone="fas:grip-vertical gray" /></span></td>}
                acoes={temAcoes && (
                  <td className="grade-acoes">
                    {p.sortable && (
                      <>
                        <button type="button" className="botao-icone" aria-label={_t('Subir linha')} title={_t('Subir linha')} disabled={i === 0} onClick={() => ordenar(i, i - 1)}><TIcon icone="fas:chevron-up" /></button>
                        <button type="button" className="botao-icone" aria-label={_t('Descer linha')} title={_t('Descer linha')} disabled={i === linhas.length - 1} onClick={() => ordenar(i, i + 1)}><TIcon icone="fas:chevron-down" /></button>
                      </>
                    )}
                    {p.row_actions?.map((a) => <button key={a.title} type="button" className="botao-icone" aria-label={a.title} title={a.title} onClick={() => {
                      if (a.function) chamarFuncao(a.function, [{ _field_name: c.nome, ...paramsDe(l.id) }]);
                      c.acionar(a.action, paramsDe(l.id));
                    }}><TIcon icone={a.icon} /></button>)}
                    {p.clonable && <button type="button" className="botao-icone" aria-label={_t('Copiar linha')} title={_t('Copiar linha')} onClick={() => clonar(i)}><TIcon icone="far:copy" /></button>}
                    {p.removable !== false && <button type="button" className="botao-icone" aria-label={_t('Tirar linha')} title={_t('Tirar linha')} onClick={() => tirar(l.id)}><TIcon icone="fas:xmark red" /></button>}
                  </td>
                )} />
            ))}
            {!linhas.length && <tr><td className="vazio" colSpan={colunas}>{_t('Nenhum item.')}</td></tr>}
          </tbody>
          {temTotal && (
            <tfoot><tr>
              {mexe && p.sortable && <td />}
              {totais.map((t, i) => <td key={i} className="al-right">{t}</td>)}
              {temAcoes && <td />}
            </tr></tfoot>
          )}
        </table>
      </div>
      {mexe && <button type="button" className="botao adicionar" onClick={adicionar}><TIcon icone="fas:plus green" />{_t('Adicionar linha')}</button>}
    </CaixaDoCampo>
  );
}

interface PropsDaLinha {
  nome: string; linha: Linha; params: (id: string) => Dados; visiveis: CampoDaLista[]; ocultos: CampoDaLista[]; travada: boolean;
  soltar: object; alca: React.ReactNode; acoes: React.ReactNode;
}
function LinhaDaLista({ nome, linha, params, visiveis, ocultos, travada, soltar, alca, acoes }: PropsDaLinha) {
  const refParams = useRef(params);
  refParams.current = params;
  const contexto = useMemo(() => ({ prefixo: `${nome}.${linha.id}`, params: () => refParams.current(linha.id) }), [nome, linha.id]);
  const desenhar = (f: CampoDaLista) => (
    <Desenho key={nomeDe(f)} no={{ ...f.field, props: { ...f.field.props, size: undefined, value: linha.dados[nomeDe(f)] ?? f.field.props?.value, rotulo_aria: f.label || f.field.props?.label, nome_do_rotulo: f.label, ...(travada && { editable: false }) } }} />
  );
  return (
    <ContextoDaLinha.Provider value={contexto}>
      <tr {...soltar}>
        {alca}
        {visiveis.map((f, i) => <td key={nomeDe(f)}>{desenhar(f)}{i === 0 && ocultos.map(desenhar)}</td>)}
        {acoes}
      </tr>
    </ContextoDaLinha.Provider>
  );
}
