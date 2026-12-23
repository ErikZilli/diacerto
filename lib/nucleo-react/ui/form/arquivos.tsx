// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// TFile e TMultiFile: o arquivo sobe assim que é escolhido; no formulário vai só o código que o servidor devolveu.
import { useState } from 'react';
import type { Acao, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { urlDoSistema } from '../../util/url.ts';
import { useBalao, type Popover } from '../base/balao.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { CaixaDoCampo, medida, useCampo } from './TField.tsx';
import { _t } from '../../util/idioma.ts';

interface Arquivo { file_name: string; file_id?: string; upload_id?: string; url?: string; previa?: string }
interface Props { popover?: Popover | null; service?: Acao; extensions?: string[]; limit_size?: number; gallery?: { width?: number | string; height?: number | string } | null; complete_action?: Acao; error_action?: Acao }

const ehArquivo = (v: unknown): v is Arquivo => typeof v === 'object' && v !== null && 'file_name' in v;
const lerVarios = (v: unknown) => (Array.isArray(v) ? v.filter(ehArquivo) : []);
const lerUm = (v: unknown) => (ehArquivo(v) ? v : null);
const paraEnviar = ({ file_name, file_id, upload_id }: Arquivo) => (upload_id ? { file_name, upload_id } : { file_id, file_name });
const ehImagem = (nome: string) => /\.(png|jpe?g|gif|webp|avif)$/i.test(nome);

function CampoDeArquivo({ no, varios }: { no: No; varios: boolean }) {
  const { enviar } = useMotor();
  const p = (no.props ?? {}) as Props;
  const [subindo, setSubindo] = useState<string[]>([]);
  const [recusa, setRecusa] = useState('');
  const { prender, esconder, balao } = useBalao();
  const atual = (): unknown => (c.form ? c.form.campos.get(c.nome)?.valor : c.bruto);
  const obter = () => (varios ? lerVarios(atual()).map(paraEnviar) : atual() ? paraEnviar(atual() as Arquivo) : null);
  const c = useCampo(no, { ler: varios ? lerVarios : lerUm, extras: { obter } });
  const arquivos = varios ? lerVarios(c.bruto) : [lerUm(c.bruto)].filter((a) => a !== null);
  const extensoes = p.extensions?.map((e) => e.replace(/^\./, '').toLowerCase());

  const motivo = (f: File): string => {
    if (extensoes?.length && !extensoes.includes(f.name.split('.').pop()!.toLowerCase())) return _t('^1: tipo não aceito. Só aceita: ^2.', f.name, extensoes.join(', '));
    if (p.limit_size && f.size > p.limit_size * 1024 * 1024) return _t('^1: passa do limite de ^2 MB.', f.name, p.limit_size);
    return '';
  };
  const subir = async (f: File) => {
    setSubindo((s) => [...s, f.name]);
    c.form?.esperar(1);
    const r = p.service ? await enviar(p.service, c.p.name, f) : null;
    c.form?.esperar(-1);
    setSubindo((s) => s.filter((_, i) => i !== s.indexOf(f.name)));
    if (!ehArquivo(r) || !r.upload_id) {
      if (!p.service) setRecusa(_t('Este campo está sem serviço de envio.'));
      c.acionar(p.error_action);
      return;
    }
    const novo: Arquivo = { file_name: r.file_name, upload_id: r.upload_id, ...((p.gallery || p.popover) && ehImagem(f.name) && { previa: URL.createObjectURL(f) }) };
    c.mudar(varios ? [...lerVarios(atual()), novo] : novo);
    c.acionar(p.complete_action);
  };
  const escolher = (lista: File[]) => {
    const recusados = lista.map(motivo).filter(Boolean);
    setRecusa(recusados.join(' '));
    for (const f of lista) if (!motivo(f)) void subir(f);
  };
  const tirar = (a: Arquivo) => { if (a.previa) URL.revokeObjectURL(a.previa); esconder(); c.mudar(varios ? lerVarios(atual()).filter((x) => x !== a) : null); };

  return (
    <CaixaDoCampo {...c}>
      {!c.travado && (
        <div className="soltar">
          <input id={c.id} type="file" multiple={varios} accept={extensoes?.map((e) => `.${e}`).join(',')} {...c.aria}
            onChange={(e) => { const lista = [...(e.target.files ?? [])]; e.target.value = ''; escolher(varios ? lista : lista.slice(0, 1)); }} />
          <TIcon icone="fas:upload" /><span><b>{!varios && arquivos.length ? _t('Trocar arquivo') : varios ? _t('Escolher arquivos') : _t('Escolher arquivo')}</b> {_t('ou solte aqui')}</span>
        </div>
      )}
      {(!!arquivos.length || !!subindo.length) && (
        <ul className={p.gallery ? 'arquivos galeria' : 'arquivos'}>
          {arquivos.map((a, i) => {
            const url = urlDoSistema(a.url);
            const foto = ehImagem(a.file_name) ? a.previa ?? url : undefined;
            const imagem = p.gallery && foto;
            return (
              <li key={a.upload_id ?? a.file_id ?? i} {...prender(foto && p.popover, <img src={foto} alt={a.file_name} />)}>
                {imagem ? <img src={imagem} alt="" style={{ width: medida(p.gallery!.width) ?? '120px', height: medida(p.gallery!.height) ?? '90px' }} /> : <TIcon icone="far:file-lines" />}
                {url ? <a href={url} target="_blank" rel="noopener noreferrer">{a.file_name}</a> : <span>{a.file_name}</span>}
                {!c.travado && <button type="button" aria-label={_t('Tirar ^1', a.file_name)} title={_t('Tirar')} onClick={() => tirar(a)}><TIcon icone="fas:xmark" /></button>}
              </li>
            );
          })}
          {subindo.map((n, i) => <li key={`${n}${i}`} role="status"><TIcon icone="fas:spinner fa-spin" /><span>Enviando {n}</span></li>)}
        </ul>
      )}
      {balao}
      {recusa && <p className="campo-erro" role="alert">{recusa}</p>}
    </CaixaDoCampo>
  );
}
export const TFile = ({ no }: { no: No }) => <CampoDeArquivo no={no} varios={false} />;
export const TMultiFile = ({ no }: { no: No }) => <CampoDeArquivo no={no} varios />;
