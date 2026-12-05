/**
 * Draws labelled arcs from the verb to its arguments above rendered sentences (see render.ts):
 *
 *     ┌──arg1─────────┐
 *     │      ┌─obl─┐  │
 *     ▼      ▼     │  │
 *    word   word   verb
 *
 * The sentences are inline (they wrap like text), so the arcs are drawn on an SVG layer over the
 * enclosing block.  Only words on the verb's line get an arc; the others keep their label below
 * the word.  Call again whenever the layout may have changed (resize, fonts loaded).
 */
import './sentenceStructure.css';

const SVG_NS = 'http://www.w3.org/2000/svg';

interface Box { x: number; y: number; width: number; height: number }   // x: centre, y: top

export function drawSentenceArcs(root: HTMLElement): void {
  root.querySelectorAll('.ss-arcs').forEach(layer => layer.remove());
  root.querySelectorAll<HTMLElement>('.ss-sentence').forEach(drawArcs);
}

function drawArcs(sentence: HTMLElement): void {
  const host = sentence.parentElement;
  const roles = Array.from(sentence.querySelectorAll<HTMLElement>('.ss-role'));
  const verbIndex = roles.findIndex(r => r.dataset.role === 'verb');
  if (!host || verbIndex < 0) return;

  // Arguments nearer to the verb get lower arcs: level = number of role words in between.
  // First make room above the lines (CSS), then measure.
  const levels = Math.max(verbIndex, roles.length - 1 - verbIndex);
  sentence.style.setProperty('--ss-levels', String(levels));
  if (getComputedStyle(host).position === 'static') host.style.position = 'relative';

  const origin = host.getBoundingClientRect();
  const boxOf = (role: HTMLElement): Box => {
    const r = role.querySelector('.ss-word')!.getBoundingClientRect();
    return { x: r.left + r.width / 2 - origin.left, y: r.top - origin.top, width: r.width, height: r.height };
  };
  const verb = boxOf(roles[verbIndex]);
  const step = parseFloat(getComputedStyle(sentence).getPropertyValue('--ss-step'));

  const svg = document.createElementNS(SVG_NS, 'svg');
  svg.setAttribute('class', 'ss-arcs');
  svg.setAttribute('width', String(origin.width));
  svg.setAttribute('height', String(origin.height));

  roles.forEach((role, i) => {
    if (i === verbIndex) return;
    const word = boxOf(role);
    const onVerbLine = Math.abs(word.y - verb.y) < verb.height / 2;
    role.classList.toggle('ss-has-arc', onVerbLine);    // hides the label below the word (CSS)
    if (onVerbLine) svg.appendChild(arc(verb, word, Math.abs(i - verbIndex) - 1, step, role));
  });
  host.appendChild(svg);
}

function arc(verb: Box, word: Box, level: number, step: number, role: HTMLElement): SVGGElement {
  const dir = Math.sign(word.x - verb.x);
  // higher arcs start further out from the verb's centre, so that nested arcs do not cross
  const x0 = verb.x - dir * Math.min(2 + 4 * level, verb.width / 2 - 1);
  const top = Math.min(verb.y, word.y) - (level + 1) * step;

  const g = document.createElementNS(SVG_NS, 'g');
  g.setAttribute('class', 'ss-arc');
  g.dataset.role = role.dataset.role;                   // colour (CSS)
  g.innerHTML =
    `<path d="M${x0},${verb.y} V${top} H${word.x} V${word.y - 6}"/>`
    + `<path class="ss-head" d="M${word.x - 3},${word.y - 6} H${word.x + 3} L${word.x},${word.y} Z"/>`
    + `<text x="${(x0 + word.x) / 2}" y="${top}"></text>`;

  // the label, with the tooltip of the (now hidden) label below the word
  const text = g.querySelector('text')!;
  text.textContent = role.dataset.role ?? '';
  const tooltip = role.querySelector('.ss-label')?.getAttribute('data-tooltip-html');
  if (tooltip) {
    text.setAttribute('class', 'tooltip');
    text.setAttribute('data-tooltip-html', tooltip);
  }
  return g;
}
