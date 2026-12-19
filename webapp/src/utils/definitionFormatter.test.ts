import { describe, it, expect } from 'vitest';
import { formatDefinition } from './definitionFormatter';
import type { DictEntry } from '@/config/dictlist';

const dict: DictEntry = { label: 'Test', public: true, language: ['tib', '<->', 'en'] };

function format(definition: string): string {
  return formatDefinition(definition, 'term', false, dict, null).html;
}

describe('formatDefinition – numbered sections', () => {
  it('breaks numbered definitions into sections', () => {
    const html = format('Meaning: 1) first meaning 2) second meaning');
    expect(html).toMatch(/<\/p>\n<p>1\)\s+first meaning/);
    expect(html).toMatch(/<\/p>\n<p>2\)\s+second meaning/);
  });

  it('does not tear a trailing number off a URL followed by ")"', () => {
    const html = format(
      'Stūpa: \\n1) A shrine.\\n2) A reliquary.\\n\\n'
      + '(Original glossary entry: https://scholar.84000.co/authority/afd53560-1ef9-48eb-bc29-be21235d2c16)'
      + '\\n\\nSynonym: {mchod rten}'
    );
    expect(html).toContain(
      'href="https://scholar.84000.co/authority/afd53560-1ef9-48eb-bc29-be21235d2c16">'
      + 'scholar.84000.co/authority/afd53560-1ef9-48eb-bc29-be21235d2c16</a>)'
    );
    expect(html).not.toMatch(/2c\s*<\/a>|\n16\)/);
  });

  it('does not tear a number off a URL followed by "."', () => {
    const html = format('1) see http://example.org/page12. 2) other');
    expect(html).toContain('href="http://example.org/page12.">example.org/page12.</a>');
  });
});
