#!/usr/bin/env python3
"""Convert "A Visual Dictionary of Tibetan Verb Valency: Data" (Lexicography in Motion, SOAS,
Zenodo 10.5281/zenodo.5596064, CC BY 4.0) into the dictionary input format  WylieTerm|Definition.

    ./lim-convert.py [--with-translations] [--out 69-LIM-Valency]

Downloads the JSON data and its documentation into download/ (once), then writes one entry per
verb: senses, corpus frequency per period, the most frequent argument patterns, one corpus
example per frequent pattern (Tibetan in {Wylie}, with the words filling the arguments), and
semantically related verbs.  Homographs (Hill's numbering, ལྟ་√1 / ལྟ་√2) become separate entries
of the same headword, marked "Homograph 1".

English translations of the examples come from published translations (see README.md); they
are only included with --with-translations.

Dependency: pyewts (Unicode Tibetan -> Wylie):  pip install pyewts
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

import pyewts

HERE = Path(__file__).resolve().parent
ZENODO = "https://zenodo.org/api/records/5596064/files/"
FILES = {
    "data": "LIM_TibetanVerbValencyDictionary_data.json",
    "doc": "LIM_TibetanVerbValencyDictionary_documentation.md",
}
PERIODS = ("Old", "Classical", "Contemporary")
MAX_PATTERNS = 8          # argument patterns listed per verb
MAX_EXAMPLES = 5          # examples per verb (one per frequent pattern)
MAX_SENSES = 12
MAX_RELATED = 8
MAX_CITATION = 70         # Tibetan characters (≈ 160 Wylie characters)
ARG_KEYS = ("arg1", "arg2", "arg2:hon", "arg2:lvc", "arg3", "argcl", "obl", "obl:arg", "obl:adv",
            "aux", "aux:lvc", "aux:redup", "cop")
POST_VERB_ROLES = {"aux", "aux:lvc", "aux:redup", "cop"}   # these follow the verb, all others precede it
NOMINALIZERS = {"པ", "བ", "པོ", "བོ"}

converter = pyewts.pyewts()


def download(dest: Path) -> dict[str, Path]:
    dest.mkdir(exist_ok=True)
    paths = {}
    for key, name in FILES.items():
        p = dest / name
        if not p.exists():
            print(f"downloading {name} ...", file=sys.stderr)
            with urllib.request.urlopen(f"{ZENODO}{name}/content", timeout=300) as r:
                p.write_bytes(r.read())
        paths[key] = p
    return paths


# affix particles the corpus writes as separate tokens (ང འི་ = ངའི་, ལྷ་མོ ས་ = ལྷ་མོས་)
AFFIXES = {"འི", "ས", "ར", "འོ", "འམ", "འང", "འུ", "འིས"}


def join_tokens(tib: str) -> str:
    """Corpus citations are tokenised with spaces; Tibetan is written without them.  Affix
    particles attach to the previous token, otherwise a missing tsheg is inserted."""
    out = ""
    for tok in tib.split():
        if not out or out.endswith(("་", "།")) or tok.rstrip("་") in AFFIXES:
            out += tok
        else:
            out += "་" + tok
    return out


def wylie(tib: str, strip_shad: bool = True) -> str:
    """Unicode Tibetan -> Wylie (for use inside {...} in a definition).  `strip_shad=False` for
    parts of a sentence, where a shad at the end of a part must be kept."""
    tib = re.sub(r"</?b>", "", tib)
    tib = re.sub(r"√[^\s་]*", "", tib)             # lemma marks of argument words: ཁྱོད་√p
    w = converter.toWylie(join_tokens(tib))
    w = re.sub(r"\s*\[[^\]]*\]\s*", " / ", w)    # pyewts: [,] for non-Tibetan punctuation
    w = re.sub(r"\s+", " ", w.replace("*", " ")).strip()
    if strip_shad:
        w = w.strip("/").strip()
    return w.replace("{", "(").replace("}", ")").replace("|", "/")


# ─── Sentence structure markup ─────────────────────────────────────────────────────────────
#
# Examples are written as
#     [sentence=PATTERN {plain} [role=arg1 {word}] {plain} [role=verb {verb}] {plain}]
# i.e. the words filling the arguments of the headword verb (and the verb itself) are marked
# inline, so the frontend can draw labelled arcs from the verb to its arguments.  The corpus
# only gives the *words* filling each role (sometimes in their dictionary form), not their
# position, so they are located in the tokenised citation here.

class Syl:
    """One syllable of a citation.  `affix` = written as a separate corpus token but attached
    to the previous syllable without tsheg (ང འི་ = ངའི་);  `tok` = index of the corpus token."""
    __slots__ = ("text", "bold", "affix", "tok")

    def __init__(self, text: str, bold: bool, affix: bool, tok: int):
        self.text, self.bold, self.affix, self.tok = text, bold, affix, tok


def syllables(citation: str) -> list[Syl]:
    out: list[Syl] = []
    prev = ""
    for ti, tok in enumerate(citation.split()):
        plain = re.sub(r"</?b>", "", tok)
        # same rule as join_tokens(): an affix only attaches to a token without final tsheg/shad
        affix = bool(prev) and not prev.endswith(("་", "།")) and plain.rstrip("་") in AFFIXES
        prev = plain
        bold, cur, cur_bold = False, "", False
        sylls: list[tuple[str, bool]] = []
        for part in re.split(r"(</?b>|་)", tok):
            if part == "<b>":
                bold = True
            elif part == "</b>":
                bold = False
            elif part == "་":
                if cur:
                    sylls.append((cur, cur_bold))
                cur, cur_bold = "", False
            elif part:
                cur += part
                cur_bold = cur_bold or bold
        if cur:
            sylls.append((cur, cur_bold))
        for i, (s, b) in enumerate(sylls):
            out.append(Syl(s, b, affix and i == 0, ti))
    return out


def tib_text(sylls: list[Syl]) -> str:
    """Re-assemble syllables into written Tibetan (tsheg between syllables, affixes attached)."""
    out = ""
    for s in sylls:
        out += s.text if (not out or s.affix or out.endswith("།") or s.text.startswith("།")) \
            else "་" + s.text
    return out


_ASPIRATES = str.maketrans({"ཕ": "པ", "ཁ": "ཀ", "ཐ": "ཏ", "ཆ": "ཅ", "ཚ": "ཙ", "ྀ": "ི", "ཱ": ""})


def _loose(s: str, first: bool) -> str:
    """Old Tibetan spelling variation: aspirated/unaspirated, reversed gigu, prefix letters,
    final འ before a separately written affix (མཐ ར་ = མཐར་)."""
    s = s.translate(_ASPIRATES).rstrip("འ")
    if first and len(s) > 1 and s[0] in "འགདབམ":
        s = s[1:]
    return s


def word_sylls(word: str) -> list[str]:
    return [s for s in re.sub(r"√[^\s་]*", "", word).split("་") if s]


def find_word(word: str, forms: set[str], sylls: list[Syl]) -> list[tuple[int, int, int]]:
    """All occurrences (start, end, quality) of a role word; quality 3 = exact, 2 = an
    inflected form of the verb (from the corpus), 1 = loose spelling match."""
    hits = []
    variants = [(word_sylls(word), 3)] + [(word_sylls(f), 2) for f in forms]
    texts = [s.text.rstrip("།") for s in sylls]
    for ws, q in variants:
        n = len(ws)
        if not n:
            continue
        for i in range(len(sylls) - n + 1):
            if sylls[i].affix:                 # a word never starts with a case/affix particle
                continue
            seg = texts[i:i + n]
            if seg == ws:
                hits.append((i, i + n, q))
            elif q == 3 and [_loose(x, k == 0) for k, x in enumerate(seg)] == \
                    [_loose(x, k == 0) for k, x in enumerate(ws)]:
                hits.append((i, i + n, 1))
    return hits


def extend(sylls: list[Syl], start: int, end: int) -> int:
    """Extend a marked word over a nominalizer of the same corpus token (སྤྱོད་པ་) and over
    following affixes (བྲམ་ཟེ ས་ → bram zes), so the marked text is a complete written word."""
    if end < len(sylls) and sylls[end].tok == sylls[end - 1].tok and sylls[end].text in NOMINALIZERS \
            and (end + 1 == len(sylls) or sylls[end + 1].tok != sylls[end].tok):
        end += 1
    while end < len(sylls) and sylls[end].affix:
        end += 1
    return end


def place_roles(e: dict, sylls: list[Syl], verb_forms: dict[str, set[str]]):
    """Locate the headword verb and the words of each role.  Returns (spans, unplaced) where
    spans = [(start, end, role)] (non-overlapping) and unplaced = [(role, word)]."""
    groups, i = [], 0                          # bold runs = occurrences of the headword verb
    while i < len(sylls):
        if sylls[i].bold:
            j = i
            while j < len(sylls) and sylls[j].bold and sylls[j].tok == sylls[i].tok:   # one corpus token each
                j += 1
            groups.append((i, j))
            i = j
        else:
            i += 1
    if not groups:
        return [], [(r, w) for r in ARG_KEYS if e.get(r) for w in e[r].split()]

    # The corpus bolds the first occurrence of the verb form, which is not always the annotated
    # one (སྟག་ བཀུམ་ ནི་ ཟུ་ཚེས་ བཀུམ་): later unbolded occurrences are candidates as well.
    texts = [s.text.rstrip("།") for s in sylls]
    candidates = [(g, 0) for g in groups]
    for g in groups:
        form, n = texts[g[0]:g[1]], g[1] - g[0]
        for i in range(len(sylls) - n + 1):
            if texts[i:i + n] == form and not any(c[0][0] < i + n and i < c[0][1] for c in candidates):
                candidates.append(((i, i + n), 5))

    best = None
    for head, penalty in candidates:
        used = set(range(*head))
        spans, unplaced, cost = [(head[0], head[1], "verb")], [], penalty
        # aux:redup = another (adjacent) occurrence of the bold verb form
        roles = [(r, w) for r in ARG_KEYS if e.get(r) for w in e[r].split()]
        for r, w in roles:
            if r == "aux:redup":
                others = [c[0] for c in candidates if c[0] != head and not used & set(range(*c[0]))]
                if others:
                    g = min(others, key=lambda g: (g[0] < head[0], abs(g[0] - head[1])))
                    spans.append((g[0], g[1], r))
                    used |= set(range(*g))
                    cost += abs(g[0] - head[1])
                    continue
            hits = [h for h in find_word(w, verb_forms.get(w, set()), sylls)
                    if not used & set(range(h[0], h[1]))]
            if not hits:
                unplaced.append((r, w))
                cost += 1000
                continue

            def score(h):
                after = h[0] >= head[1]
                wrong_side = after != (r in POST_VERB_ROLES)
                dist = h[0] - head[1] if after else head[0] - h[1]
                return (-h[2], wrong_side, dist)
            h = min(hits, key=score)
            spans.append((h[0], h[1], r))
            used |= set(range(h[0], h[1]))
            cost += score(h)[2] + 50 * score(h)[1] + 10 * (3 - h[2])
        if best is None or cost < best[0]:
            best = (cost, spans, unplaced)
    _, spans, unplaced = best
    # extend over nominalizers/affixes without running into the next marked word
    spans.sort()
    out = []
    for k, (s, t, r) in enumerate(spans):
        limit = spans[k + 1][0] if k + 1 < len(spans) else len(sylls)
        out.append((s, min(extend(sylls, s, t), limit), r))
    return out, unplaced


def sentence_markup(pattern: str, e: dict, verb_forms: dict[str, set[str]]) -> tuple[str, list]:
    sylls = syllables(e["Citation"])
    spans, unplaced = place_roles(e, sylls, verb_forms)
    segs: list[tuple[str | None, str]] = []    # (role or None for plain text, Wylie)
    pos = 0
    for s, t, r in spans:
        if s > pos:
            segs.append((None, wylie(tib_text(sylls[pos:s]), False)))
        segs.append((r, wylie(tib_text(sylls[s:t]), False)))
        pos = t
    if pos < len(sylls):
        segs.append((None, wylie(tib_text(sylls[pos:]), False)))
    if segs:                                   # no shad at the very start or end of the sentence
        segs[0] = (segs[0][0], segs[0][1].lstrip("/ "))
        segs[-1] = (segs[-1][0], segs[-1][1].rstrip("/ "))
    parts = [f"[role={r} {{{w}}}]" if r else f"{{{w}}}" for r, w in segs if w]
    return f"[sentence={pattern} {' '.join(parts)}]", unplaced


def collect_verb_forms(data: dict) -> dict[str, set[str]]:
    """Inflected forms of each verb as attested in the corpus (the bold verb forms of its
    examples).  Needed because roles filled by verbs (aux, argcl, ...) give the dictionary form
    (གཏོང་) while the citation contains e.g. the past stem (བཏང་)."""
    forms: dict[str, set[str]] = {}
    for lemma_id, v in data.items():
        lemma = re.sub(r"√.*", "", lemma_id)
        for exs in (v.get("Examples") or {}).values():
            for e in exs:
                for f in re.findall(r"<b>(.*?)</b>", e.get("Citation", "")):
                    f = f.strip()
                    if f:
                        forms.setdefault(lemma_id, set()).add(f)
                        forms.setdefault(lemma, set()).add(f)
    return forms


def headword(lemma_id: str) -> tuple[str, str]:
    """'ལྟ་√1' -> ('lta', '1');  'བདེ་བ་' -> ('bde ba', '')"""
    tib, _, hom = lemma_id.partition("√")
    return wylie(tib), (hom if hom.isdigit() else "")


def by_period(item: dict) -> str:
    parts = [f"{p} {item[p]}" for p in PERIODS if item.get(p)]
    return f" ({', '.join(parts)})" if parts else ""


def clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", s).replace("|", "/").strip()


def pick_example(examples: list[dict], with_translations: bool) -> dict | None:
    """Prefer short citations (whole paragraphs are hard to read in a dictionary), then Classical,
    Old, Contemporary Tibetan; translated ones if translations are wanted; then the corpus' "good
    example" score (Gdex)."""
    order = {"Classical": 0, "Old": 1, "Contemporary": 2}

    def key(e):
        translated = e.get("Translation", "not available") != "not available"
        cit = e.get("Citation", "")
        too_long = len(re.sub(r"\s+", "", cit)) > MAX_CITATION
        gaps = "[" in cit                         # lacunae / editorial brackets ([---], [ཁོག])
        return (too_long or gaps, order.get(e.get("Period"), 9), not (with_translations and translated),
                -float(e.get("Gdex") or 0))
    examples = [e for e in examples if "[" not in e.get("Citation", "")]   # would garble in {Wylie}
    return min(examples, key=key) if examples else None


STATS = {"roles": 0, "unplaced": 0}


def entry(lemma_id: str, v: dict, hom: str, with_translations: bool,
          verb_forms: dict[str, set[str]]) -> str:
    lines = []
    hw, _ = headword(lemma_id)
    if hom:
        lines.append(f"Homograph {hom} of {{{hw}}}")
    senses = [clean_text(s) for s in v.get("Senses") or [] if s and "not available" not in s]
    if senses:
        lines.append("Senses: " + "; ".join(dict.fromkeys(senses[:MAX_SENSES])))
    freq = (v.get("VerbFrequency") or [{}])[0]
    if freq.get("TotalFreq"):
        lines.append(f"LIM Corpus frequency: {freq['TotalFreq']}{by_period(freq)}")
    pats = sorted(v.get("ArgumentPatterns") or [], key=lambda p: -p.get("TotalFreq", 0))
    if pats:
        lines.append("Argument patterns:")
        lines += [f"• {p['Pattern']}: {p['TotalFreq']}{by_period(p)}" for p in pats[:MAX_PATTERNS]]
    examples = []
    for p in pats:
        e = pick_example((v.get("Examples") or {}).get(p["Pattern"]) or [], with_translations)
        if e:
            examples.append((p["Pattern"], e))
        if len(examples) >= MAX_EXAMPLES:
            break
    if examples:
        lines.append("Examples:")
        for pat, e in examples:
            meta = ", ".join(x for x in (e.get("Source", ""), e.get("Period", "")) if x)
            sentence, unplaced = sentence_markup(pat, e, verb_forms)
            line = f"• {sentence}"
            STATS["roles"] += sum(len(e[k].split()) for k in ARG_KEYS if e.get(k))
            STATS["unplaced"] += len(unplaced)
            if unplaced:                       # role words that could not be located in the sentence
                line += "; " + ", ".join(f"{r} {{{wylie(w)}}}" for r, w in unplaced)
            if meta:
                line += f" ({meta})"
            lines.append(line)
            tr = e.get("Translation")
            if with_translations and tr and tr != "not available":
                lines.append(f"  “{clean_text(tr)}”")
    related: dict[str, list[str]] = {}          # shared sense -> related verbs
    for r in (v.get("SemanticallyRelatedVerbs") or [])[:MAX_RELATED]:
        if isinstance(r, dict) and r.get("RelatedVerb"):
            rw, rh = headword(r["RelatedVerb"])
            verbs = related.setdefault(clean_text(r.get("SharedSense", "")) or "?", [])
            label = f"{{{rw}}}{f' [{rh}]' if rh else ''}"
            if label not in verbs:
                verbs.append(label)
    if related:
        lines.append("Related verbs: " + "; ".join(f"{s} — {', '.join(vs)}" for s, vs in related.items()))
    return "\\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=HERE / "69-LIM-Valency")
    ap.add_argument("--with-translations", action="store_true",
                    help="include the English translations of the examples (published translations)")
    args = ap.parse_args()
    data = json.loads(download(HERE / "download")["data"].read_text(encoding="utf-8"))
    verb_forms = collect_verb_forms(data)
    rows = []
    for lemma_id, v in data.items():
        hw, hom = headword(lemma_id)
        if not re.search(r"[a-zA-Z]", hw):      # annotation noise: a numeral (༥༠) tagged as verb
            continue
        text = entry(lemma_id, v, hom, args.with_translations, verb_forms)
        if text:
            rows.append((hw, hom, text))
    rows.sort(key=lambda r: (r[0], r[1]))
    with args.out.open("w", encoding="utf-8") as f:
        for hw, _, text in rows:
            f.write(f"{hw}|{text}\n")
    print(f"{len(rows)} entries ({len({r[0] for r in rows})} headwords) -> {args.out}", file=sys.stderr)
    print(f"role words in examples: {STATS['roles']}, not located in the sentence: {STATS['unplaced']}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
