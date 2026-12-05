/**
 * Renders a parsed sentence as HTML (the arcs are added later on the page, see arcs.ts):
 *
 *   <span class="tib ss-sentence">
 *     <span class="ss-plain">…</span>
 *     <span class="ss-role" data-role="arg1">
 *       <span id="ss3-1" class="ss-word">…</span>                         becomes a link if in the dictionary
 *       <span class="ss-label tooltip" data-tooltip-html="…">arg1</span>  shown if no arc is drawn
 *     </span>
 *     …
 *   </span>
 */
import { WylieConverter } from '../wylieConverter';
import type { InlineTibetanSection } from '../definitionFormatter';
import type { Sentence } from './parse';

export interface RenderOptions {
  unicode: boolean;
  /** Tooltip text for a role label (e.g. from the dictionary's abbreviations) */
  roleTitle: (role: string) => string | undefined;
  /** Prefix for the ids of the role words */
  idPrefix: string;
}

let converter: WylieConverter | null = null;

const escape = (s: string) =>
  s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

/** The parts were split at syllable boundaries: in Tibetan script they are joined by a tsheg. */
function separator(prev: string, next: string, unicode: boolean): string {
  if (!unicode || prev.endsWith('།') || next.startsWith('།')) return ' ';
  return prev.endsWith('་') ? '' : '་';
}

export function renderSentence(sentence: Sentence, opts: RenderOptions):
  { html: string; sections: Record<string, InlineTibetanSection> } {
  const conv = (converter ??= new WylieConverter());
  const sections: Record<string, InlineTibetanSection> = {};
  let html = '';
  let prev = '';

  sentence.parts.forEach(({ wylie, role }, i) => {
    const text = opts.unicode ? conv.wylieToUni(conv.normalizeWylie(wylie)).trim() : conv.normalizeWylie(wylie);
    if (i > 0) html += separator(prev, text, opts.unicode);
    prev = text;

    if (!role) {
      html += `<span class="ss-plain">${escape(text)}</span>`;
      return;
    }
    const id = `${opts.idPrefix}-${i}`;
    const sectionWylie = conv.normalizeWylieWhitespace(wylie);
    const title = escape(`{${sectionWylie}}`);
    sections[id] = { id, wylie: sectionWylie, content: escape(text), title };

    const tooltip = opts.roleTitle(role);
    const label = role === 'verb' ? '' : tooltip
      ? `<span class="ss-label tooltip" data-tooltip-html="${escape(tooltip)}">${escape(role)}</span>`
      : `<span class="ss-label">${escape(role)}</span>`;
    html += `<span class="ss-role" data-role="${escape(role)}">`
      + `<span id="${id}" class="ss-word" title="${title}">${escape(text)}</span>${label}</span>`;
  });

  return { html: `<span class="tib ss-sentence">${html}</span>`, sections };
}
