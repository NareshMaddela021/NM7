import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import OutItem from './OutItem';

const html = (item) => renderToStaticMarkup(<OutItem item={item} n={1} t={(k) => k} />);

describe('OutItem', () => {
  it('an empty printed line keeps its height (print("\\nText") shows a blank line, then Text)', () => {
    expect(html({ stream: 'stdout', text: '' })).toBe('<div class="pg-line"><br/></div>');
    expect(html({ stream: 'stdout', text: 'Text' })).toBe('<div class="pg-line">Text</div>');
    expect(html({ stream: 'stdout', text: '\nText' })).toBe('<div class="pg-line">\nText</div>');
  });
  it('pictures and tables', () => {
    expect(html({ kind: 'image', src: 'data:image/png;base64,AA==' })).toContain('alt="pg.figure"');
    expect(html({ kind: 'table', columns: ['a'], rows: [[null]], total: 1 })).toContain('<td>NULL</td>');
  });
});
