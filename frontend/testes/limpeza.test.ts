import { describe, expect, it } from 'vitest';
import { limparHtml } from '../src/util/html.ts';

describe('HTML do editor', () => {
  it('mantém formatação e tira o que é perigoso', () => {
    expect(limparHtml('<p><b>oi</b> <a href="https://x.com">x</a></p>')).toContain('<b>oi</b>');
    const ruim = limparHtml('<img src=x onerror="alert(1)"><script>alert(1)</script><p style="position:fixed" onclick="x()">a</p><a href="javascript:alert(1)">b</a><iframe src="//x"></iframe>');
    expect(ruim).not.toMatch(/onerror|script|style|onclick|iframe/i);
    expect(ruim).toContain('<p>a</p>');
  });
});
