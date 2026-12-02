"""Backend contract: load once, decode float32 16 kHz mono arrays."""
from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np

from ..config import ModelSpec
from ..types import Capabilities, DecodeOptions, Transcript, Word


class Backend(ABC):
    def __init__(self, spec: ModelSpec):
        self.spec = spec

    @abstractmethod
    def capabilities(self) -> Capabilities: ...

    @abstractmethod
    def transcribe(self, audio: np.ndarray, opts: DecodeOptions) -> Transcript: ...

    def runtime_info(self) -> dict:
        """Runtime name/version + device actually used, for reports."""
        return {"backend": self.spec.backend, "device": self.spec.device}


#: Seconds the last word is held open after its last token (Android: WordGrouping.LAST_WORD_PAD).
LAST_WORD_PAD = 0.5


def last_word_end(timestamps, offset: float, window_end: float) -> float:
    """End of the last word: shortly after its last token, not at the window end.

    Ending it at the window end kept the last word uncommitted through trailing
    silence in pseudo-streaming (it never fell behind the live edge), so the
    window grew through every pause (Android port: 21 s windows). Same rule as
    WordGrouping.lastWordEnd in the Android app.
    """
    if not timestamps:
        return window_end
    return min(window_end, offset + float(timestamps[-1]) + LAST_WORD_PAD)


def words_from_tokens(tokens, timestamps, logprobs, offset: float, tail_end: float) -> list[Word]:
    """Group sub-word tokens into words.

    A token opening a word starts with a space or SentencePiece's '▁'. A word ends
    where the next one starts; the last word ends at `tail_end`.
    """
    words: list[Word] = []
    cur, start, lps = "", None, []
    for i, tok in enumerate(tokens or []):
        ts = (timestamps[i] if timestamps and i < len(timestamps) else 0.0) + offset
        opens = tok.startswith((" ", "▁"))
        piece = tok.replace("▁", " ")
        if opens and cur.strip():
            words.append(Word(cur.strip(), start, ts, _mean(lps)))
            cur, start, lps = "", None, []
        if start is None and piece.strip():
            start = ts
        cur += piece
        if logprobs and i < len(logprobs) and logprobs[i] is not None:
            lps.append(float(logprobs[i]))
    if cur.strip():
        words.append(Word(cur.strip(), start if start is not None else offset, tail_end, _mean(lps)))
    for a, b in zip(words, words[1:]):
        a.end = min(a.end, b.start) if b.start >= a.start else a.end
    return words


def _mean(xs):
    return sum(xs) / len(xs) if xs else None
