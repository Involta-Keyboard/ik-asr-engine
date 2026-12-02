"""Drum candidates for one word of a finished transcript (ТЗ p.15).

Sources are selectable per request, so the stand can compare them:

- ``asr:<model_id>`` — re-decode a short audio slice around the word with
  another (or the same) model and take the words aligned to its time range
  (source 02 of ТЗ p.15). Different models make different mistakes; that
  disagreement is the cheapest source of real alternatives.
- ``case`` — case variants (роман / Роман), never applied automatically.
- ``dictionary`` — personal words and replacement rules (source 03),
  matched by spelling similarity.

Decoder n-best (source 01) is not here yet: none of the wired runtimes
returns it (see the private docs, ask the owner). The response carries per-source timing
so the ≤100 ms drum target can be checked per source.
"""
from __future__ import annotations

import difflib
import time
from dataclasses import dataclass, field
from typing import Optional

from .audio import slice_seconds
from .registry import Registry
from .sessions import Session
from .types import DecodeOptions, Word

PAD_SECONDS = 0.6
MAX_CANDIDATES = 5


@dataclass
class DictEntry:
    word: str                     # canonical form, e.g. "GitHub"
    heard: list[str] = field(default_factory=list)  # recognised forms, e.g. ["гит хаб"]
    weight: float = 1.0


@dataclass
class Candidate:
    text: str
    score: float
    sources: list[str]


def _key(s: str) -> str:
    return s.lower().strip(".,!?;:«»\"'()").replace("ё", "е")


def _punct(word: str) -> tuple[str, str]:
    core = word.strip(".,!?;:«»\"'()")
    i = word.find(core) if core else 0
    return word[:i], word[i + len(core):]


def _aligned(words: list[Word], start: float, end: float) -> str:
    """Words of a re-decode that belong to the target range.

    A word counts when its midpoint lies inside the range. Overlap alone is
    not enough: a 80 ms preposition next to the target overlaps it by most of
    its length (live run: «с романом в» for «Романом»). With no midpoint
    inside, the single word with the largest overlap. The padding around the
    slice is acoustic context, not a licence to collect neighbours.
    """
    def overlap(w: Word) -> float:
        return max(0.0, min(w.end, end) - max(w.start, start))

    picked = [w for w in words if start <= (w.start + w.end) / 2 <= end]
    if not picked:
        best = max(words, key=overlap, default=None)
        picked = [best] if best is not None and overlap(best) > 0 else []
    return " ".join(w.text for w in picked)


def _aligned_by_text(context: list[Word], pos: int, hyp: list[Word]) -> Optional[str]:
    """What the re-decode put in place of context[pos], by word diff.

    Token timestamps in these runtimes are emission times, not word starts,
    and drift differently in a short clip, so time alone mis-assigns
    neighbours. The re-decode and the original cover the same audio: align
    their normalised words and take the hyp span opposite the target.
    None when the alignment cannot say (target sits in an insertion run).
    """
    ref = [_key(w.text) for w in context]
    out = [_key(w.text) for w in hyp]
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ref, out, autojunk=False).get_opcodes():
        if not i1 <= pos < i2:
            continue
        if tag == "equal":
            return hyp[j1 + (pos - i1)].text
        if tag == "replace":
            if i2 - i1 == j2 - j1:          # one-to-one substitution run
                return hyp[j1 + (pos - i1)].text
            return " ".join(w.text for w in hyp[j1:j2])
        return ""                           # the re-decode dropped the word
    return None


def suggest(registry: Registry, session: Session, index: int, sources: list[str],
            dictionary: Optional[list[DictEntry]] = None) -> dict:
    words = session.transcript.words if session.transcript else []
    if not 0 <= index < len(words):
        raise IndexError(f"word index {index} out of range 0..{len(words) - 1}")
    target = words[index]
    lead, trail = _punct(target.text)
    pool: dict[str, Candidate] = {}
    timings: dict[str, float] = {}
    errors: dict[str, str] = {}

    def add(text: str, source: str, score: float):
        text = text.strip()
        if not text:
            return
        k = text  # case matters: «Романом» ≠ «романом»
        c = pool.setdefault(k, Candidate(text, 0.0, []))
        c.score += score
        if source not in c.sources:
            c.sources.append(source)

    for src in sources:
        t0 = time.perf_counter()
        try:
            if src.startswith("asr:"):
                model_id = src[4:]
                a = max(0.0, target.start - PAD_SECONDS)
                b = target.end + PAD_SECONDS
                clip = slice_seconds(session.audio, a, b)
                hyp = registry.transcribe(model_id, clip, DecodeOptions(language=session.language))
                context = [w for w in words if a <= (w.start + w.end) / 2 <= b]
                pos = next((k for k, w in enumerate(context) if w is target), None)
                text = _aligned_by_text(context, pos, hyp.words) if pos is not None else None
                if text is None:
                    shifted = [Word(w.text, w.start + a, w.end + a) for w in hyp.words]
                    text = _aligned(shifted, target.start, target.end)
                # A model without punctuation would offer «офисе» for «офисе.»:
                # keep the target's punctuation, the candidate is about the word.
                c_lead, c_trail = _punct(text) if text else ("", "")
                if text and not c_trail and trail:
                    text += trail
                if text and not c_lead and lead:
                    text = lead + text
                add(text, src, 1.0)
            elif src == "case":
                core = target.text.strip(".,!?;:«»\"'()")
                for v in {core.lower(), core[:1].upper() + core[1:].lower()}:
                    add(lead + v + trail, src, 0.3)
            elif src == "dictionary":
                core = _key(target.text)
                for e in dictionary or []:
                    forms = [_key(e.word)] + [_key(h) for h in e.heard]
                    best = max(difflib.SequenceMatcher(None, core, f).ratio() for f in forms)
                    if best >= 0.7:
                        add(lead + e.word + trail, src, best * e.weight)
            else:
                raise ValueError(f"unknown suggestion source {src!r}")
        except Exception as exc:  # one broken source must not empty the drum
            errors[src] = f"{type(exc).__name__}: {exc}"
        timings[src] = round((time.perf_counter() - t0) * 1000, 1)

    original = target.text
    ranked = sorted((c for c in pool.values() if c.text != original),
                    key=lambda c: (-len(c.sources), -c.score))
    return {
        "index": index,
        "word": original,
        "start": target.start,
        "end": target.end,
        "candidates": [c.__dict__ for c in ranked[:MAX_CANDIDATES]],
        "timings_ms": timings,
        "errors": errors,
    }
