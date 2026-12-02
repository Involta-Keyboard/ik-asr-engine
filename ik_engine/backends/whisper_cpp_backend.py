"""whisper.cpp (pywhispercpp): the FUTO Keyboard voice-input baseline (ТЗ p.11, Q4).

Decoding mirrors FUTO's JNI (`org_futo_voiceinput_WhisperGGML.cpp` @ 0246cbe2):
greedy best_of=1 (beam when asked), dynamic `audio_ctx` from the clip length —
the point of ACFT, without it the model loops on short clips — no temperature
fallback, `suppress_blank=false`, 256 tokens, no segment timestamps under 25 s.
FUTO vendors a patched whisper.cpp (allowed-language lists); pywhispercpp ships
upstream whisper.cpp, so this is FUTO's model and parameters, not FUTO's binary.

With FUTO's `no_timestamps` (every clip under 25 s) whisper.cpp yields no usable
token times (DTW does not run with the reduced audio_ctx either), so the backend
reports `timestamps=False` and every word spans the whole clip. Word timing in
the drum and pseudo-streaming then degrades to whole-clip re-decoding.
"""
from __future__ import annotations

import math
import os
import threading
from pathlib import Path

import numpy as np

from .. import hub
from ..audio import SAMPLE_RATE
from ..types import Capabilities, DecodeOptions, Transcript, Word
from .base import Backend


def futo_audio_ctx(n_samples: int) -> int:
    return max(160, min(1500, math.ceil(n_samples / 320.0) + 32))


class WhisperCppBackend(Backend):
    def __init__(self, spec):
        super().__init__(spec)
        import _pywhispercpp as pw
        from importlib.metadata import version
        from pywhispercpp.model import Model

        self._pw = pw
        self._version = version("pywhispercpp")
        if spec.path:
            path = Path(spec.path)
        elif spec.url:
            path = hub.url_file(spec.url, spec.sha256, spec.model)
        else:
            raise ValueError(f"{spec.id}: whisper-cpp needs `url` + `sha256` or `path`")
        self._file = path
        threads = spec.threads or min(6, os.cpu_count() or 1)  # FUTO: all cores; capped on a shared box
        # The macOS wheel would pick Metal by itself; the stand measures what the registry says.
        self._gpu = spec.device != "cpu"
        self._model = Model(str(path), n_threads=threads, redirect_whispercpp_logs_to=None,
                            print_progress=False, print_realtime=False,
                            context_params={"use_gpu": self._gpu})
        self._threads = threads
        self._lock = threading.Lock()  # pywhispercpp params live on the model object

    def capabilities(self) -> Capabilities:
        return Capabilities(timestamps=False, beam=True, prompt=True, confidence=True,
                            punctuation=self.spec.punctuation, languages=list(self.spec.languages))

    def runtime_info(self) -> dict:
        return {
            "backend": "whisper-cpp", "pywhispercpp": self._version,
            "device": "gpu" if self._gpu else "cpu",
            "quantization": self.spec.quantization, "file": self._file.name,
            "sha256": self.spec.sha256, "threads": self._threads,
        }

    def transcribe(self, audio: np.ndarray, opts: DecodeOptions) -> Transcript:
        n = len(audio)
        beam = opts.beam_size if opts.beam_size and opts.beam_size > 1 else None
        params = dict(
            language=opts.language or "auto", initial_prompt=opts.prompt or "",
            audio_ctx=futo_audio_ctx(n), temperature_inc=0.0, suppress_blank=False,
            max_tokens=256, no_timestamps=n < SAMPLE_RATE * 25, token_timestamps=True,
            beam_search={"beam_size": beam or -1, "patience": -1.0},
            greedy={"best_of": beam or 1},
        )
        kind = self._pw.whisper_sampling_strategy
        params["strategy"] = kind.WHISPER_SAMPLING_BEAM_SEARCH if beam else kind.WHISPER_SAMPLING_GREEDY
        with self._lock:
            self._model.transcribe(audio.astype(np.float32), **params)
            text, words, lang = self._collect(n / SAMPLE_RATE, timed=not params["no_timestamps"])
        return Transcript(text=text, words=words, language=lang, duration=n / SAMPLE_RATE,
                          decoding={"method": "beam_search" if beam else "greedy",
                                    "beam": beam, "audio_ctx": params["audio_ctx"]})

    def _collect(self, duration: float, timed: bool):
        """Words from token bytes (a Cyrillic letter can span tokens), times and probabilities."""
        pw, ctx = self._pw, self._model._ctx
        eot = pw.whisper_token_eot(ctx)
        words: list[Word] = []
        texts: list[str] = []
        cur, start, end, lps = b"", None, 0.0, []

        def flush():
            nonlocal cur, start, lps
            t = cur.decode("utf-8", errors="replace").strip()
            if t:
                words.append(Word(t, start if start is not None else 0.0, end, float(np.mean(lps)) if lps else None))
            cur, start, lps = b"", None, []

        def clip(t):
            return min(max(t, 0.0), duration)

        for i in range(pw.whisper_full_n_segments(ctx)):
            texts.append(_as_text(pw.whisper_full_get_segment_text(ctx, i)).strip())
            seg = (clip(pw.whisper_full_get_segment_t0(ctx, i) / 100.0), clip(pw.whisper_full_get_segment_t1(ctx, i) / 100.0))
            if not timed:
                seg = (0.0, duration)
            for j in range(pw.whisper_full_n_tokens(ctx, i)):
                data = pw.whisper_full_get_token_data(ctx, i, j)
                if data.id >= eot:  # special and timestamp tokens
                    continue
                piece = pw.whisper_token_to_bytes(ctx, data.id)
                if piece.startswith(b" ") and cur.strip():
                    flush()
                t0, t1 = (clip(data.t0 / 100.0), clip(data.t1 / 100.0)) if timed and data.t0 >= 0 else seg
                if start is None and piece.strip():
                    start = t0
                cur += piece
                end = max(end, t1)
                lps.append(math.log(max(float(data.p), 1e-9)))
        flush()
        lang_id = pw.whisper_full_lang_id(ctx)
        lang = _as_text(pw.whisper_lang_str(lang_id)) if lang_id >= 0 else None
        return " ".join(t for t in texts if t), words, lang


def _as_text(x) -> str:
    return x.decode("utf-8", errors="replace") if isinstance(x, bytes) else str(x)
