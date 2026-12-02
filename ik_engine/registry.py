"""Lazy model registry: load on first use, one inference at a time per model.

Serialising per model keeps latency numbers clean (no hidden contention) and
bounds RAM on a CPU-only box; parallelism across different models is allowed.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

import numpy as np

from . import backends
from .config import EngineConfig, ModelSpec
from .types import DecodeOptions, Transcript


class UnknownModel(KeyError):
    pass


@dataclass
class _Slot:
    spec: ModelSpec
    backend: Optional[backends.Backend] = None
    load_ms: Optional[float] = None
    error: Optional[str] = None
    lock: threading.Lock = field(default_factory=threading.Lock)


class Registry:
    def __init__(self, config: EngineConfig, factory: Callable = backends.create):
        self.config = config
        self._factory = factory
        self._slots = {mid: _Slot(spec) for mid, spec in config.models.items()}
        self._load_lock = threading.Lock()

    def ids(self) -> list[str]:
        return list(self._slots)

    def _slot(self, model_id: str) -> _Slot:
        try:
            return self._slots[model_id]
        except KeyError:
            raise UnknownModel(model_id) from None

    def get(self, model_id: str) -> backends.Backend:
        slot = self._slot(model_id)
        if slot.backend is None:
            with self._load_lock:
                if slot.backend is None:
                    t0 = time.perf_counter()
                    try:
                        slot.backend = self._factory(slot.spec)
                        slot.error = None
                    except Exception as exc:  # surfaced in /v1/models, re-raised to caller
                        slot.error = f"{type(exc).__name__}: {exc}"
                        raise
                    slot.load_ms = (time.perf_counter() - t0) * 1000
        return slot.backend

    def transcribe(self, model_id: str, audio: np.ndarray, opts: DecodeOptions) -> Transcript:
        backend = self.get(model_id)
        slot = self._slot(model_id)
        with slot.lock:
            t0 = time.perf_counter()
            result = backend.transcribe(audio, opts)
            result.infer_ms = (time.perf_counter() - t0) * 1000
        result.model_id = model_id
        return result

    def describe(self) -> list[dict]:
        out = []
        for mid, slot in self._slots.items():
            item = {
                "id": mid, "backend": slot.spec.backend, "model": slot.spec.model,
                "quantization": slot.spec.quantization, "device": slot.spec.device,
                "languages": slot.spec.languages, "loaded": slot.backend is not None,
                "load_ms": slot.load_ms, "error": slot.error,
                "license": slot.spec.license, "license_url": slot.spec.license_url,
                "upstream": slot.spec.upstream, "repo": slot.spec.repo, "revision": slot.spec.revision,
            }
            if slot.backend is not None:
                item["capabilities"] = slot.backend.capabilities().__dict__
                item["runtime"] = slot.backend.runtime_info()
            out.append(item)
        return out
