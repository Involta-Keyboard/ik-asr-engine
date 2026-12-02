"""Fixed text normalisation and the stand's metrics (ТЗ p.13).

Normalisation is frozen here: changing it changes every historical number,
so a change is a version bump of NORMALIZATION_VERSION.
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher

NORMALIZATION_VERSION = "1"
_PUNCT = ".,!?;:…"
_STRIP = re.compile(r"[^\w\s'-]+", re.UNICODE)


def normalize(text: str) -> list[str]:
    text = text.lower().replace("ё", "е")
    text = _STRIP.sub(" ", text)
    return [t.strip("-'") for t in text.split() if t.strip("-'")]


def _edits(ref: list, hyp: list) -> int:
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        cur = [i] + [0] * len(hyp)
        for j, h in enumerate(hyp, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h))
        prev = cur
    return prev[-1]


def wer(ref: str, hyp: str) -> float:
    r = normalize(ref)
    return _edits(r, normalize(hyp)) / max(1, len(r))


def cer(ref: str, hyp: str) -> float:
    r = " ".join(normalize(ref))
    return _edits(list(r), list(" ".join(normalize(hyp)))) / max(1, len(r))


def wer_cased(ref: str, hyp: str) -> float:
    """WER over raw tokens: case and attached punctuation count as errors."""
    r = ref.split()
    return _edits(r, hyp.split()) / max(1, len(r))


def _aligned_pairs(ref: str, hyp: str):
    r_raw, h_raw = ref.split(), hyp.split()
    r_n = [" ".join(normalize(t)) for t in r_raw]
    h_n = [" ".join(normalize(t)) for t in h_raw]
    sm = SequenceMatcher(None, r_n, h_n, autojunk=False)
    for block in sm.get_matching_blocks():
        for k in range(block.size):
            yield r_raw[block.a + k], h_raw[block.b + k]


def case_accuracy(ref: str, hyp: str) -> float | None:
    """Share of correctly cased words among words both sides recognised."""
    pairs = [(a, b) for a, b in _aligned_pairs(ref, hyp) if any(c.isalpha() for c in a)]
    if not pairs:
        return None
    ok = sum(a.strip(_PUNCT + "«»\"'()") == b.strip(_PUNCT + "«»\"'()") for a, b in pairs)
    return ok / len(pairs)


def punctuation_f1(ref: str, hyp: str) -> float | None:
    """F1 of trailing punctuation marks on aligned words."""
    tp = fp = fn = 0
    for a, b in _aligned_pairs(ref, hyp):
        pa = a[-1] if a and a[-1] in _PUNCT else None
        pb = b[-1] if b and b[-1] in _PUNCT else None
        if pa and pa == pb:
            tp += 1
        else:
            fp += pb is not None
            fn += pa is not None
    if tp + fp + fn == 0:
        return None
    return 2 * tp / (2 * tp + fp + fn)


def entity_accuracy(entities: list[str], hyp: str) -> float | None:
    """Case-sensitive presence of each reference entity in the hypothesis."""
    if not entities:
        return None
    hyp_tokens = " " + " ".join(t.strip(_PUNCT + "«»\"'()") for t in hyp.split()) + " "
    return sum(f" {e} " in hyp_tokens for e in entities) / len(entities)


def _bare(token: str) -> str:
    return token.strip(_PUNCT + "«»\"'()").replace("ё", "е").replace("Ё", "Е")


def word_diff(ref: str, hyp: str) -> list[dict]:
    """The hypothesis as the stand shows it against the reference.

    Words are compared case-sensitively with punctuation stripped, so a
    "романом" for "Романом" is marked (the case error the ТЗ's example calls
    out) while a missing comma is left to ``punct_f1``. Each entry is
    ``{"op": "equal"|"replace"|"insert"|"delete", "hyp": str|None, "ref": str|None}``.
    """
    r_raw, h_raw = ref.split(), hyp.split()
    sm = SequenceMatcher(None, [_bare(t) for t in r_raw], [_bare(t) for t in h_raw], autojunk=False)
    out: list[dict] = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            out += [{"op": "equal", "hyp": h_raw[j1 + k], "ref": r_raw[i1 + k]} for k in range(i2 - i1)]
        elif op == "delete":
            out += [{"op": "delete", "hyp": None, "ref": t} for t in r_raw[i1:i2]]
        elif op == "insert":
            out += [{"op": "insert", "hyp": t, "ref": None} for t in h_raw[j1:j2]]
        else:
            rs, hs = r_raw[i1:i2], h_raw[j1:j2]
            for k in range(max(len(rs), len(hs))):
                out.append({"op": "replace" if k < len(rs) and k < len(hs) else ("insert" if k >= len(rs) else "delete"),
                            "hyp": hs[k] if k < len(hs) else None, "ref": rs[k] if k < len(rs) else None})
    return out


def score(ref: str, hyp: str, entities: list[str] | None = None) -> dict:
    """Every per-sample metric of the stand, under one normalisation version."""
    return {
        "normalization": NORMALIZATION_VERSION,
        "wer": round(wer(ref, hyp), 4),
        "cer": round(cer(ref, hyp), 4),
        "wer_cased": round(wer_cased(ref, hyp), 4),
        "case_acc": case_accuracy(ref, hyp),
        "punct_f1": punctuation_f1(ref, hyp),
        "entity_acc": entity_accuracy(entities or [], hyp),
        "ref_words": len(normalize(ref)),
        "diff": word_diff(ref, hyp),
    }
