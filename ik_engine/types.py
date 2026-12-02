"""Plain data shapes shared by backends, the server and the bench."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Optional


@dataclass
class Word:
    text: str
    start: float
    end: float
    logprob: Optional[float] = None


@dataclass
class Transcript:
    text: str
    words: list[Word] = field(default_factory=list)
    language: Optional[str] = None
    duration: float = 0.0
    # What actually ran — copied into every report (ТЗ p.13 reproducibility).
    model_id: str = ""
    infer_ms: float = 0.0
    # Decoder actually used for this request (method, beam, hotwords count).
    decoding: Optional[dict] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Capabilities:
    """What a backend really returns; the UI renders only these knobs."""

    timestamps: bool = False
    nbest: bool = False
    beam: bool = False
    hotwords: bool = False
    prompt: bool = False
    true_streaming: bool = False
    punctuation: bool = False
    confidence: bool = False      # per-word log-probabilities in the result
    languages: list[str] = field(default_factory=list)


@dataclass
class DecodeOptions:
    language: Optional[str] = None
    beam_size: Optional[int] = None
    hotwords: list[str] = field(default_factory=list)
    prompt: Optional[str] = None
    # Transducer decoder: greedy_search | modified_beam_search; None = backend default
    # (greedy, or beam when beam_size > 1 or hotwords are given).
    decoding: Optional[str] = None
