// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// TQRCodeDisplay e TBarcodeDisplay em SVG. As bibliotecas só são baixadas quando a tela usa.
import { useEffect, useState } from 'react';
import type { No } from '../../engine/contrato.ts';
import { texto } from '../form/TField.tsx';
import { _t } from '../../util/idioma.ts';

interface Desenhado { largura: number; altura: number; tracos: string }
const FORMATOS: Record<string, string> = { ean13: 'EAN13', code128: 'CODE128', code39: 'CODE39', inter25: 'ITF', codabar: 'codabar', upca: 'UPC', pharma: 'pharmacode' };
const MARGEM = 4; // zona branca que o leitor precisa em volta do QR

/** Junta os quadros pretos vizinhos em um traço só. */
function tracos(linha: string, y: number, altura: number, x0: number): string {
  return [...linha.matchAll(/1+/g)].map((m) => `M${m.index + x0} ${y}h${m[0].length}v${altura}h-${m[0].length}z`).join('');
}

async function desenharQr(valor: string): Promise<Desenhado> {
  const { default: qrcode } = await import('qrcode-generator');
  qrcode.stringToBytes = (s: string) => [...new TextEncoder().encode(s)];
  const qr = qrcode(0, 'M');
  qr.addData(valor);
  qr.make();
  const n = qr.getModuleCount();
  const linha = (y: number) => Array.from({ length: n }, (_, x) => (qr.isDark(y, x) ? '1' : '0')).join('');
  return { largura: n + MARGEM * 2, altura: n + MARGEM * 2, tracos: Array.from({ length: n }, (_, y) => tracos(linha(y), y + MARGEM, 1, MARGEM)).join('') };
}

async function desenharBarras(valor: string, tipo: string): Promise<Desenhado> {
  const { default: JsBarcode } = await import('jsbarcode');
  const alvo: { encodings?: { data: string }[] } = {};
  let vale = true;
  JsBarcode(alvo, valor, { format: FORMATOS[tipo], valid: (v) => { vale = v; } });
  if (!vale || !FORMATOS[tipo] || !alvo.encodings) throw new Error('inválido');
  const linha = alvo.encodings.map((e) => e.data).join('').replace(/^0+|0+$/g, ''); // o EAN reserva espaço para o texto
  return { largura: linha.length + 20, altura: 1, tracos: tracos(linha, 0, 1, 10) };
}

function Codigo({ no, nome, tipo, altura, desenhar }: { no: No; nome: string; tipo: string; altura: number; desenhar: (valor: string) => Promise<Desenhado> }) {
  const valor = texto(no.props?.value);
  const [estado, setEstado] = useState<{ valor: string; tipo: string; desenho: Desenhado | null } | null>(null);
  useEffect(() => {
    let vivo = true;
    if (valor) void desenhar(valor).then((d) => d, () => null).then((desenho) => { if (vivo) setEstado({ valor, tipo, desenho }); });
    return () => { vivo = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- desenhar depende só do tipo
  }, [valor, tipo]);
  if (!valor || estado?.valor !== valor || estado.tipo !== tipo) return null;
  const d = estado.desenho;
  if (!d) return <p id={no.id} className="campo-erro">O valor "{valor}" não serve para {tipo}.</p>;
  return (
    <svg id={no.id} className="codigo-de-leitura" role="img" aria-label={`${nome}: ${valor}`} viewBox={`0 0 ${d.largura} ${d.altura}`} height={altura} width={d.altura === 1 ? d.largura * 2 : altura}
      preserveAspectRatio={d.altura === 1 ? 'none' : undefined} shapeRendering="crispEdges"><rect width="100%" height="100%" fill="#fff" /><path d={d.tracos} fill="#000" /></svg>
  );
}

export const TQRCodeDisplay = ({ no }: { no: No }) => <Codigo no={no} nome="QR Code" tipo="QR Code" altura={Number(no.props?.height) || 400} desenhar={desenharQr} />;

export function TBarcodeDisplay({ no }: { no: No }) {
  const tipo = texto(no.props?.barcode_type) || 'code128';
  return <Codigo no={no} nome={_t('Código de barras')} tipo={tipo} altura={Number(no.props?.height) || 100} desenhar={(v) => desenharBarras(v, tipo)} />;
}
