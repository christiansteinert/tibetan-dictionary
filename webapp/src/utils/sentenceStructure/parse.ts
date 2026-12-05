/**
 * Sentence structure markup of example sentences (LIM verb valency data):
 *
 *   [sentence=arg1+obl {de nas} [role=arg1 {bram zes}] {yul} [role=verb {song}] {song bas}]
 *
 * "arg1+obl" is the sentence's argument pattern, `{…}` parts are Wylie, and `[role=ROLE {…}]`
 * marks the headword verb ("verb") or a word filling one of its arguments (arg1, obl:arg, aux, …).
 */

export interface SentencePart {
  wylie: string;
  role?: string;
}

export interface Sentence {
  pattern: string;
  parts: SentencePart[];
}

// a part: {wylie} or [role=ROLE {wylie}]
const PART_RE = /\{([^{}]*)\}|\[role=([^\s\]]+) \{([^{}]*)\}\]/g;
// a complete sentence: "[sentence=PATTERN", one or more parts (each after whitespace), "]"
const SENTENCE_RE = /\[sentence=([^{}[\]]*?)((?:\s+(?:\{[^{}]*\}|\[role=[^\s\]]+ \{[^{}]*\}\]))+)\]/g;

export function parseSentence(pattern: string, body: string): Sentence {
  const parts = Array.from(body.matchAll(PART_RE), ([, plain, role, word]) =>
    role ? { role, wylie: word } : { wylie: plain });
  return { pattern, parts };
}

/** Replace each complete sentence in `text` by `replace(sentence)`. */
export function replaceSentences(text: string, replace: (sentence: Sentence) => string): string {
  return text.replace(SENTENCE_RE, (_, pattern: string, body: string) => replace(parseSentence(pattern, body)));
}

/**
 * Remove the markup and keep the plain `{…}` parts — for text where it cannot be rendered,
 * e.g. fragments cut off in fulltext search snippets.  Other brackets stay untouched.
 */
export function stripSentenceMarkup(text: string): string {
  text = replaceSentences(text, s => s.parts.map(p => `{${p.wylie}}`).join(' '))
    // what remains are fragments of sentences:
    .replace(/\[role=[^\s\]]+ (\{[^{}]*\})\]/g, '$1')                         // complete roles
    .replace(/\[(?:sentence=[^{}[\]]*?|role=[^\s\]]+) (?=\{|\[role=)/g, '');  // openers whose end was cut off

  // A sentence whose start was cut off can only be at the start of a snippet: its closing
  // brackets ("}]", "}]]") are then the only "]" before the first "[".
  const start = text.split('[', 1)[0];
  return start.replace(/\}\]+/g, '}') + text.slice(start.length);
}
