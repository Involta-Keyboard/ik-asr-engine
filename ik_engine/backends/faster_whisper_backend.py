"""faster-whisper (CTranslate2): Whisper small / turbo with beam, prompt, hotwords."""
from __future__ import annotations

import numpy as np

from .. import hub
from ..audio import SAMPLE_RATE
from ..types import Capabilities, DecodeOptions, Transcript, Word
from .base import Backend


class FasterWhisperBackend(Backend):
    def __init__(self, spec):
        super().__init__(spec)
        import ctranslate2
        from faster_whisper import WhisperModel

        self._ct2_version = ctranslate2.__version__
        compute = spec.quantization or ("float16" if spec.device == "cuda" else "int8")
        source = spec.path or (_pinned(spec) if spec.repo else spec.model)
        self._model = WhisperModel(
            source, device=spec.device, compute_type=compute,
            cpu_threads=spec.threads or 0,
        )
        self._compute = compute

    def capabilities(self) -> Capabilities:
        return Capabilities(
            timestamps=True, beam=True, hotwords=True, prompt=True,
            punctuation=True, confidence=True, languages=list(self.spec.languages),
        )

    def runtime_info(self) -> dict:
        return {
            "backend": "faster-whisper", "ctranslate2": self._ct2_version,
            "device": self.spec.device, "compute_type": self._compute,
            "repo": self.spec.repo, "revision": self.spec.revision,
        }

    def transcribe(self, audio: np.ndarray, opts: DecodeOptions) -> Transcript:
        segments, info = self._model.transcribe(
            audio,
            language=opts.language,
            beam_size=opts.beam_size or 5,
            initial_prompt=opts.prompt,
            hotwords=" ".join(opts.hotwords) or None,
            word_timestamps=True,
            vad_filter=len(audio) / SAMPLE_RATE > 30,
            condition_on_previous_text=True,
        )
        words: list[Word] = []
        texts: list[str] = []
        for seg in segments:
            texts.append(seg.text.strip())
            for w in seg.words or []:
                words.append(Word(w.word.strip(), float(w.start), float(w.end),
                                  float(np.log(max(w.probability, 1e-9)))))
        return Transcript(
            text=" ".join(t for t in texts if t), words=[w for w in words if w.text],
            language=info.language, duration=len(audio) / SAMPLE_RATE,
        )


def _pinned(spec) -> str:
    from pathlib import Path

    from faster_whisper.utils import download_model

    try:
        path = download_model(spec.repo, revision=spec.revision, local_files_only=True)
    except Exception:
        path = download_model(spec.repo, revision=spec.revision)
    if spec.revision and Path(path).name != spec.revision:
        raise hub.PinMismatch(f"{spec.repo}: resolved {Path(path).name}, pinned {spec.revision}")
    return path
