"""Speech spans for long audio: Silero VAD (onnx-asr build), pinned revision."""
from __future__ import annotations

import threading

import numpy as np

from .. import hub
from ..audio import SAMPLE_RATE

SILERO_REPO = "istupakov/silero-vad-onnx"
SILERO_REVISION = "b3e3ee3cce4c11ceb63b1a0b229d916069c1ddf6"

_vad = None
_lock = threading.Lock()


def load():
    global _vad
    with _lock:
        if _vad is None:
            import onnx_asr

            _vad = onnx_asr.load_vad("silero", hub.snapshot(SILERO_REPO, SILERO_REVISION))
        return _vad


def speech_spans(audio: np.ndarray) -> list[tuple[int, int]]:
    vad = load()
    batch = audio[None, :].astype(np.float32)
    lens = np.array([len(audio)], dtype=np.int64)
    spans = next(iter(vad.segment_batch(batch, lens, SAMPLE_RATE)))
    return [(int(a), int(b)) for a, b in spans]
