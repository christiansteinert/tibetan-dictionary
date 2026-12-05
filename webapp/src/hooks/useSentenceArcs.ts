import { useEffect, type RefObject } from 'react';
import { drawSentenceArcs } from '@/utils/sentenceStructure/arcs';

/**
 * (Re)draws the verb → argument arcs of example sentences whenever the layout may change:
 * resize, fonts loaded, or the definition HTML being re-inserted (which removes the arcs).
 */
export function useSentenceArcs(elementRef: RefObject<HTMLElement | null>, html: string | null | undefined): void {
  useEffect(() => {
    const el = elementRef.current;
    if (!el || !html || typeof ResizeObserver === 'undefined') return;

    const draw = () => drawSentenceArcs(el);
    draw();

    document.fonts?.ready.then(draw);

    const resize = new ResizeObserver(draw);
    resize.observe(el);

    const content = new MutationObserver(draw);   // direct children only: our own SVGs are deeper
    content.observe(el, { childList: true });

    return () => { resize.disconnect(); content.disconnect(); };
  }, [elementRef, html]);
}
