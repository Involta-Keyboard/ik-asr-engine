"""Deterministic audio decoding to 16 kHz mono float32 (ТЗ p.13)."""
from __future__ import annotations

import hashlib
import io
import shutil
import subprocess
import wave

import numpy as np

SAMPLE_RATE = 16000


class AudioError(ValueError):
    pass


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def pcm16_to_float(data: bytes) -> np.ndarray:
    return np.frombuffer(data, dtype="<i2").astype(np.float32) / 32768.0


def decode(data: bytes) -> np.ndarray:
    """Any container → float32 mono 16 kHz. Fast path for 16 kHz PCM WAV."""
    try:
        with wave.open(io.BytesIO(data)) as wav:
            if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) == (SAMPLE_RATE, 1, 2):
                return pcm16_to_float(wav.readframes(wav.getnframes()))
    except (wave.Error, EOFError):
        pass
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise AudioError("not a 16 kHz mono PCM WAV and ffmpeg is not installed")
    proc = subprocess.run(
        [ffmpeg, "-nostdin", "-loglevel", "error", "-i", "pipe:0",
         "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "s16le", "pipe:1"],
        input=data, capture_output=True, check=False,
    )
    if proc.returncode != 0 or not proc.stdout:
        raise AudioError(f"ffmpeg could not decode audio: {proc.stderr.decode(errors='replace')[:300]}")
    return pcm16_to_float(proc.stdout)


def slice_seconds(audio: np.ndarray, start: float, end: float) -> np.ndarray:
    a = max(0, int(start * SAMPLE_RATE))
    b = min(len(audio), int(end * SAMPLE_RATE))
    return audio[a:b]
