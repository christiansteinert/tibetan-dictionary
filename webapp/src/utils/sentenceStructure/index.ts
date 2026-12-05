/**
 * Sentence structure display (verb → argument arcs) for dictionaries with `sentenceStructure`.
 *
 * The formatter takes the sentences out of the definition before its own formatting, leaving
 * `[sentence=N]` placeholders, and puts them back rendered at the end — so the general
 * formatting (escaping, Wylie sections, highlighting, abbreviations) never sees the markup.
 * The arcs are drawn on the page by drawSentenceArcs() (see useSentenceArcs).
 */
import type { AbbreviationSet } from '@/config/abbreviations';
import type { InlineTibetanSection } from '../definitionFormatter';
import { replaceSentences, stripSentenceMarkup, type Sentence } from './parse';
import { renderSentence } from './render';

export { stripSentenceMarkup };

let sentenceCounter = 0;   // for unique ids of the role words

export function extractSentences(definition: string) {
  const sentences: Sentence[] = [];
  // incomplete markup (e.g. in a cut-off search snippet) is shown as plain text
  const text = stripSentenceMarkup(replaceSentences(definition, s => `[sentence=${sentences.push(s) - 1}]`));

  /** Replace the placeholders in the formatted HTML with the rendered sentences. */
  function restore(html: string, unicode: boolean, abbreviations: AbbreviationSet | null) {
    const sections: Record<string, InlineTibetanSection> = {};
    const roleTitle = (role: string) => explainRole(role, abbreviations);
    html = html.replace(/\[sentence=(\d+)\]/g, (_, n: string) => {
      const r = renderSentence(sentences[Number(n)], { unicode, roleTitle, idPrefix: `ss${sentenceCounter++}` });
      Object.assign(sections, r.sections);
      return r.html;
    });
    return { html, sections };
  }

  return { text, restore };
}

/** Abbreviations are keyed as displayed in definitions, i.e. "obl: arg" for obl:arg. */
function explainRole(role: string, abbreviations: AbbreviationSet | null): string | undefined {
  const text = abbreviations?.items[role] ?? abbreviations?.items[role.replace(':', ': ')];
  return text && `${role}: ${text}`;
}
