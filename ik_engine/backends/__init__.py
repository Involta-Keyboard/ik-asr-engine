"""Backend registry: `backend:` value in models.yaml → implementation."""
from __future__ import annotations

from .base import Backend


def create(spec) -> Backend:
    if spec.backend == "onnx-asr":
        from .onnx_asr_backend import OnnxAsrBackend
        return OnnxAsrBackend(spec)
    if spec.backend == "faster-whisper":
        from .faster_whisper_backend import FasterWhisperBackend
        return FasterWhisperBackend(spec)
    if spec.backend == "sherpa-onnx":
        from .sherpa_onnx_backend import SherpaOnnxBackend
        return SherpaOnnxBackend(spec)
    if spec.backend == "whisper-cpp":
        from .whisper_cpp_backend import WhisperCppBackend
        return WhisperCppBackend(spec)
    raise ValueError(f"unknown backend {spec.backend!r} for model {spec.id}")


__all__ = ["Backend", "create"]
