"""In-memory dictation sessions: audio + final transcript, for re-decoding.

Stand only. Bounded by count and TTL; nothing is written to disk (ТЗ p.16:
audio lives only until the session ends).
"""
from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from .types import Transcript

TTL_SECONDS = 3600
MAX_SESSIONS = 64


@dataclass
class Session:
    id: str
    audio: np.ndarray
    model_id: str
    language: Optional[str] = None
    transcript: Optional[Transcript] = None
    created: float = field(default_factory=time.time)


class SessionStore:
    def __init__(self):
        self._items: dict[str, Session] = {}
        self._lock = threading.Lock()

    def put(self, audio: np.ndarray, model_id: str, language: Optional[str],
            transcript: Optional[Transcript] = None) -> Session:
        s = Session(uuid.uuid4().hex, audio, model_id, language, transcript)
        with self._lock:
            self._evict()
            self._items[s.id] = s
        return s

    def get(self, sid: str) -> Optional[Session]:
        with self._lock:
            self._evict()
            return self._items.get(sid)

    def _evict(self):
        now = time.time()
        for sid in [k for k, v in self._items.items() if now - v.created > TTL_SECONDS]:
            del self._items[sid]
        while len(self._items) >= MAX_SESSIONS:
            del self._items[min(self._items, key=lambda k: self._items[k].created)]
