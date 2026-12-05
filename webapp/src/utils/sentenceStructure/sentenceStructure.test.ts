import { describe, expect, test } from 'vitest';
import { replaceSentences, stripSentenceMarkup, type Sentence } from './parse';
import { renderSentence } from './render';
import { formatDefinition } from '../definitionFormatter';
import { DICTLIST } from '@/config/dictlist';
import { ABBREVIATIONS } from '@/config/abbreviations';

const EXAMPLE = '[sentence=obl:arg solo {lha mos /} [role=obl:arg {ra lpags}] {de tsho} [role=verb {btsong}] {na}]';

describe('parse', () => {
  const sentencesIn = (text: string) => {
    const found: Sentence[] = [];
    const rest = replaceSentences(text, s => { found.push(s); return '[found]'; });
    return { found, rest };
  };

  test('parses pattern and parts', () => {
    expect(sentencesIn('[sentence=arg1 solo [role=arg1 {nga}] {ni} [role=verb {bltas}]]').found).toEqual([{
      pattern: 'arg1 solo',
      parts: [{ role: 'arg1', wylie: 'nga' }, { wylie: 'ni' }, { role: 'verb', wylie: 'bltas' }],
    }]);
  });

  test('finds complete sentences only', () => {
    const { found, rest } = sentencesIn(`• ${EXAMPLE} (wink, Contemporary)\\n• [sentence=arg1 {cut off`);
    expect(found).toHaveLength(1);
    expect(rest).toBe('• [found] (wink, Contemporary)\\n• [sentence=arg1 {cut off');
  });

  test('strips markup, also from fragments', () => {
    expect(stripSentenceMarkup(`${EXAMPLE}; arg1 {mi}`)).toBe('{lha mos /} {ra lpags} {de tsho} {btsong} {na}; arg1 {mi}');
    expect(stripSentenceMarkup('{de tsho} [role=verb {btsong}] {na')).toBe('{de tsho} {btsong} {na');
    expect(stripSentenceMarkup('{btsong}] {na}] (wink)')).toBe('{btsong} {na} (wink)');
  });

  test('leaves other brackets alone', () => {
    expect(stripSentenceMarkup(`[see {ra lpags}] ${EXAMPLE} [cf. {btsong}]`))
      .toBe('[see {ra lpags}] {lha mos /} {ra lpags} {de tsho} {btsong} {na} [cf. {btsong}]');
  });
});

const sentencesOf = (text: string) => {
  const found: Sentence[] = [];
  replaceSentences(text, s => { found.push(s); return ''; });
  return found;
};

describe('render', () => {
  const render = (unicode: boolean) => renderSentence(sentencesOf(EXAMPLE)[0], {
    unicode, roleTitle: role => `${role}: explanation`, idPrefix: 'ss',
  });

  test('re-inserts tsheg between parts, but not next to a shad', () => {
    const text = render(true).html.replace(/<span class="ss-label[^>]*>[^<]*<\/span>/g, '').replace(/<[^>]+>/g, '');
    expect(text).toBe('ལྷ་མོས། ར་ལྤགས་དེ་ཚོ་བཙོང་ན་');
  });

  test('marks roles with their label', () => {
    const { html, sections } = render(false);
    expect(html).toContain('<span class="ss-role" data-role="obl:arg">');
    expect(html).toContain('<span class="ss-label tooltip" data-tooltip-html="obl:arg: explanation">obl:arg</span>');
    expect(Object.values(sections).map(s => s.wylie)).toEqual(['ra lpags', 'btsong']);
  });
});

describe('formatDefinition integration', () => {
  test('sentences are rendered, the rest of the line is formatted as usual', () => {
    const { html, inlineSections } = formatDefinition(
      `Examples:\\n• ${EXAMPLE} (wink, Contemporary)`, 'btsong', true,
      DICTLIST['LIM-Valency'], ABBREVIATIONS['LIM-Valency']);
    expect(html).toContain('<span class="tib ss-sentence">');
    expect(html).not.toContain('[sentence=');
    expect(html).toMatch(/<span class="tooltip" title="wink: Wink[^"]*">wink<\/span>/);
    expect(Object.keys(inlineSections)).toHaveLength(2);
  });
});
