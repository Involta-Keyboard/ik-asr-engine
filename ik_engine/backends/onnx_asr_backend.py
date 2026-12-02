"""onnx-asr: GigaAM v2/v3 (+e2e), Parakeet, Canary, T-one, Vosk, Whisper-ORT.

Greedy decoding only: no beam, n-best or hotwords in this runtime. Alternatives
for those models come from re-decoding (suggest.py), not from the decoder.
"""
from __future__ import annotations

import os

import numpy as np

from .. import hub
from ..audio import SAMPLE_RATE
from ..types import Capabilities, DecodeOptions, Transcript
from .base import Backend, last_word_end, words_from_tokens

# Above this length the audio is cut by Silero VAD first: GigaAM/Parakeet
# encoders are trained on short utterances and degrade (or OOM) on long input.
VAD_THRESHOLD_SECONDS = float(os.environ.get("IK_VAD_THRESHOLD_SECONDS", "20"))
_MULTILINGUAL = ("whisper", "canary")


class OnnxAsrBackend(Backend):
    def __init__(self, spec):
        super().__init__(spec)
        import onnx_asr
        import onnxruntime as ort

        self._ort_version = ort.__version__
        providers = ["CPUExecutionProvider"]
        if spec.device == "cuda":
            providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
        sess = ort.SessionOptions()
        if spec.threads:
            sess.intra_op_num_threads = spec.threads
        self._path = spec.path or (_pinned_snapshot(spec) if spec.repo else None)
        self._model = onnx_asr.load_model(
            spec.model, self._path, quantization=spec.quantization,
            providers=providers, sess_options=sess,
        ).with_timestamps()
        self._vad_model = None
        self._onnx_asr = onnx_asr
        self._providers = providers

    def _vad(self):
        if self._vad_model is None:
            from .vad import SILERO_REPO, SILERO_REVISION

            vad = self._onnx_asr.load_vad("silero", hub.snapshot(SILERO_REPO, SILERO_REVISION),
                                          providers=self._providers)
            self._vad_model = self._onnx_asr.load_model(
                self.spec.model, self._path, quantization=self.spec.quantization,
                providers=self._providers,
            ).with_vad(vad).with_timestamps()
        return self._vad_model

    def capabilities(self) -> Capabilities:
        return Capabilities(
            timestamps=True, punctuation=self.spec.punctuation,
            languages=list(self.spec.languages),
        )

    def runtime_info(self) -> dict:
        return {
            "backend": "onnx-asr", "onnxruntime": self._ort_version,
            "device": self.spec.device, "quantization": self.spec.quantization,
            "repo": self.spec.repo, "revision": self.spec.revision,
        }

    def _kwargs(self, opts: DecodeOptions) -> dict:
        if opts.language and any(k in self.spec.model for k in _MULTILINGUAL):
            return {"language": opts.language}
        return {}

    def transcribe(self, audio: np.ndarray, opts: DecodeOptions) -> Transcript:
        duration = len(audio) / SAMPLE_RATE
        if duration > VAD_THRESHOLD_SECONDS:
            words, texts = [], []
            for seg in self._vad().recognize(audio, sample_rate=SAMPLE_RATE, **self._kwargs(opts)):
                texts.append(seg.text.strip())
                # Segment token timestamps are relative to the segment start.
                words += words_from_tokens(seg.tokens, seg.timestamps, seg.logprobs,
                                           offset=seg.start,
                                           tail_end=last_word_end(seg.timestamps, seg.start, seg.end))
            text = " ".join(t for t in texts if t)
        else:
            res = self._model.recognize(audio, sample_rate=SAMPLE_RATE, **self._kwargs(opts))
            text = res.text.strip()
            words = words_from_tokens(res.tokens, res.timestamps, res.logprobs,
                                      offset=0.0, tail_end=last_word_end(res.timestamps, 0.0, duration))
        return Transcript(text=text, words=words, language=opts.language, duration=duration)


def _pinned_snapshot(spec):
    """The files onnx-asr would fetch from `main`, fetched at the pinned commit instead."""
    from pathlib import Path

    from onnx_asr.loader import create_asr_resolver

    files = list(create_asr_resolver(spec.model).model_type._get_model_files(spec.quantization).values())
    files += [f.removeprefix("**/") for f in files if f.startswith("**/")]
    files += [str(Path(f).with_suffix(".onnx?data")) for f in files if Path(f).suffix == ".onnx"]
    return hub.snapshot(spec.repo, spec.revision, ["config.json", "config.yaml", *files])
