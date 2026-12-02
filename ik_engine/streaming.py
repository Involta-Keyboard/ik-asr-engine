"""Pseudo-streaming over non-streaming models (ТЗ p.12).

The models on the candidate list decode whole utterances. Streaming is
emulated: every `step` seconds the uncommitted audio tail is re-decoded;
words that two consecutive hypotheses agree on (LocalAgreement-2) become
stable (black), the rest is the partial tail (grey). Stable words far enough
behind the live edge are committed and their audio dropped, so a decode
never covers more than `max_window` seconds.

On stop the whole session is decoded once more (finalisation, ТЗ p.12); the
editor gets that final transcript with word timestamps.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from .audio import SAMPLE_RATE
from .types import Word


def _norm(w: str) -> str:
    return w.lower().strip(".,!?;:«»\"'()—-")


@dataclass
class StreamState:
    step: float = 0.8
    max_window: float = 15.0
    commit_margin: float = 2.0
    audio: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=np.float32))
    window_start: float = 0.0          # seconds of `audio` already committed
    committed: list[Word] = field(default_factory=list)
    prev_hyp: list[Word] = field(default_factory=list)
    last_decode_at: float = 0.0        # audio seconds at last decode
    started_at: float = field(default_factory=time.perf_counter)
    first_text_ms: Optional[float] = None

    @property
    def duration(self) -> float:
        return len(self.audio) / SAMPLE_RATE

    def feed(self, chunk: np.ndarray) -> bool:
        """Append PCM; True when a decode is due."""
        self.audio = np.concatenate([self.audio, chunk])
        return self.duration - self.last_decode_at >= self.step

    def window(self) -> np.ndarray:
        return self.audio[int(self.window_start * SAMPLE_RATE):]

    def _overlap_with_committed(self, hyp: list[Word], max_k: int = 3) -> int:
        """Leading hyp words that repeat the committed tail (ТЗ p.12 dedup).

        The window is cut at a committed word's end, and that end comes from
        token emission times, which are only approximate: the last committed
        word is often heard again at the start of the next window (live run:
        «…прототип до До конца недели»).
        """
        tail = [_norm(w.text) for w in self.committed[-max_k:]]
        head = [_norm(w.text) for w in hyp[:max_k]]
        for k in range(min(len(tail), len(head)), 0, -1):
            if tail[-k:] == head[:k]:
                return k
        return 0

    def first_text_for(self, final_text: str) -> Optional[float]:
        """first_text_ms as reported with the final: a session whose final text has
        no real word (silence, punctuation only) has no first text."""
        return self.first_text_ms if any(_norm(w) for w in final_text.split()) else None

    def apply(self, hyp_words: list[Word]) -> dict:
        """Merge a decode of `window()` (timestamps relative to window_start)."""
        self.last_decode_at = self.duration
        hyp = [Word(w.text, w.start + self.window_start, w.end + self.window_start, w.logprob)
               for w in hyp_words]
        hyp = hyp[self._overlap_with_committed(hyp):]
        agreed = 0
        for a, b in zip(self.prev_hyp, hyp):
            if _norm(a.text) != _norm(b.text):
                break
            agreed += 1
        stable, partial = hyp[:agreed], hyp[agreed:]
        self.prev_hyp = hyp

        live_edge = self.duration - self.commit_margin
        commit = [w for w in stable if w.end <= live_edge]
        too_long = self.duration - self.window_start > self.max_window
        if commit and (too_long or len(commit) >= 8):
            self.committed += commit
            self.window_start = commit[-1].end
            self.prev_hyp = self.prev_hyp[len(commit):]
            stable = stable[len(commit):]

        # First text = the first decode that shows a real word; a silent run whose
        # decodes return nothing (or punctuation only) has no first text.
        if self.first_text_ms is None and any(_norm(w.text) for w in self.committed + hyp):
            self.first_text_ms = (time.perf_counter() - self.started_at) * 1000
        return {
            "type": "partial",
            "stable": " ".join(w.text for w in self.committed + stable),
            "partial": " ".join(w.text for w in partial),
            "audio_seconds": round(self.duration, 2),
            "first_text_ms": self.first_text_ms,
        }
