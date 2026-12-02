"""sherpa-onnx: the Android runtime (ТЗ p.16) on the stand.

Offline NeMo transducer (GigaAM RNNT, Parakeet TDT) and NeMo CTC. Transducers
decode with greedy_search, or modified_beam_search when the request asks for a
beam or hotwords; hotwords are per request (`create_stream(hotwords)`, the same
call the Kotlin API has) and need a `bpe.vocab`, generated here from the
model's tokenizer because the sherpa packages do not ship one. CTC is greedy
only. n-best is not exposed by sherpa-onnx 2.0.3 (research 04 §2.1).
"""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path

import numpy as np

from .. import hub
from ..audio import SAMPLE_RATE
from ..types import Capabilities, DecodeOptions, Transcript
from .base import Backend, last_word_end, words_from_tokens

VAD_THRESHOLD_SECONDS = float(os.environ.get("IK_VAD_THRESHOLD_SECONDS", "20"))
DEFAULT_BEAM = 4
HOTWORDS_SCORE = float(os.environ.get("IK_HOTWORDS_SCORE", "1.5"))
TRANSDUCER = "nemo_transducer"
CTC = "nemo_ctc"


class SherpaOnnxBackend(Backend):
    def __init__(self, spec):
        super().__init__(spec)
        import sherpa_onnx

        self._sherpa = sherpa_onnx
        self._kind = spec.model_type or TRANSDUCER
        if self._kind not in (TRANSDUCER, CTC):
            raise ValueError(f"{spec.id}: sherpa-onnx model_type {self._kind!r} is not wired")
        self._dir = Path(spec.path) if spec.path else hub.snapshot(
            spec.repo or spec.model, spec.revision, ["*.onnx", "tokens.txt"])
        self._threads = spec.threads or min(4, os.cpu_count() or 1)
        if self._kind == TRANSDUCER:
            self._files = {k: self._pick(k) for k in ("encoder", "decoder", "joiner")}
        else:
            self._files = {"model": self._pick("model")}
        self._tokens = self._dir / "tokens.txt"
        self._bpe_vocab = self._make_bpe_vocab() if self._kind == TRANSDUCER and spec.bpe_model else None
        self._greedy = self._build("greedy_search")
        self._beam = None
        self._beam_paths = 0
        self._beam_lock = threading.Lock()
        self._vad = None

    # --- construction -----------------------------------------------------------------

    def _pick(self, stem: str) -> Path:
        """Prefer the quantization the registry asks for; fall back to what the package has."""
        order = [f"{stem}.int8.onnx", f"{stem}.onnx"]
        if self.spec.quantization != "int8":
            order.reverse()
        for name in order:
            if (self._dir / name).is_file():
                return self._dir / name
        raise FileNotFoundError(f"{self.spec.id}: none of {order} in {self._dir}")

    def _build(self, method: str, paths: int = DEFAULT_BEAM):
        R = self._sherpa.OfflineRecognizer
        common = dict(tokens=str(self._tokens), num_threads=self._threads, decoding_method=method,
                      provider="cuda" if self.spec.device == "cuda" else "cpu")
        if self._kind == CTC:
            return R.from_nemo_ctc(model=str(self._files["model"]), **common)
        extra = {}
        if method == "modified_beam_search":
            extra = dict(max_active_paths=paths, hotwords_score=HOTWORDS_SCORE)
            if self._bpe_vocab:
                extra.update(modeling_unit="bpe", bpe_vocab=str(self._bpe_vocab))
        return R.from_transducer(
            encoder=str(self._files["encoder"]), decoder=str(self._files["decoder"]),
            joiner=str(self._files["joiner"]), model_type="nemo_transducer", **common, **extra,
        )

    def _make_bpe_vocab(self) -> Path:
        """bpe.vocab ("piece<TAB>score" per id) as sherpa's scripts/export_bpe_vocab.py writes it.

        Source is a SentencePiece `.model`, or a Hugging Face `tokenizer.json` with a
        BPE model (Parakeet ships only that): there the merge rank is the id order, so
        score = -id reproduces SentencePiece BPE priorities. Either way every piece
        must match tokens.txt id for id, otherwise hotwords would bias wrong tokens.
        """
        b = self.spec.bpe_model
        src = hub.hub_file(b["repo"], b.get("revision"), b["file"])
        out = hub.cache_dir() / "bpe" / f"{hub.sha256_file(src)[:16]}-{self._tokens_digest()}.vocab"
        if out.is_file():
            return out
        pieces = _pieces_from_tokenizer(src)
        table = _read_tokens(self._tokens)
        bad = [(i, p, table.get(i)) for i, (p, _) in enumerate(pieces) if i in table and table[i] != p]
        # tokens.txt may carry one extra id at the end: the transducer blank.
        if bad or len(table) - len(pieces) not in (0, 1):
            raise ValueError(f"{self.spec.id}: tokenizer {b['file']} does not match tokens.txt "
                             f"({len(pieces)} vs {len(table)} pieces, first mismatches {bad[:3]})")
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".part")
        tmp.write_text("".join(f"{p}\t{s}\n" for p, s in pieces), encoding="utf-8")
        os.replace(tmp, out)
        return out

    def _tokens_digest(self) -> str:
        return hub.sha256_file(self._tokens)[:8]

    def _beam_recognizer(self, paths: int):
        with self._beam_lock:
            if self._beam is None or self._beam_paths != paths:
                self._beam = None  # free the old one before loading the next
                self._beam = self._build("modified_beam_search", paths)
                self._beam_paths = paths
            return self._beam

    # --- contract ---------------------------------------------------------------------

    def capabilities(self) -> Capabilities:
        transducer = self._kind == TRANSDUCER
        return Capabilities(
            timestamps=True, beam=transducer, hotwords=transducer and self._bpe_vocab is not None,
            confidence=True, punctuation=self.spec.punctuation, languages=list(self.spec.languages),
        )

    def runtime_info(self) -> dict:
        import sherpa_onnx

        return {
            "backend": "sherpa-onnx", "sherpa_onnx": getattr(sherpa_onnx, "__version__", None),
            "onnxruntime": _bundled_ort_version(), "device": self.spec.device,
            "quantization": self.spec.quantization, "model_type": self._kind,
            "files": {k: v.name for k, v in self._files.items()},
            "repo": self.spec.repo, "revision": self.spec.revision,
            "bpe_vocab": self._bpe_vocab.name if self._bpe_vocab else None,
        }

    def transcribe(self, audio: np.ndarray, opts: DecodeOptions) -> Transcript:
        duration = len(audio) / SAMPLE_RATE
        hotwords = [h.replace("/", " ").strip() for h in opts.hotwords if h.replace("/", " ").strip()]
        caps = self.capabilities()
        hotwords = hotwords if caps.hotwords else []
        beam = opts.beam_size if opts.beam_size and opts.beam_size > 1 else None
        if opts.decoding == "greedy_search":
            use_beam = False
        elif opts.decoding == "modified_beam_search":
            use_beam = caps.beam
        else:
            use_beam = caps.beam and bool(beam or hotwords)
        hotwords = hotwords if use_beam else []
        paths = (beam or DEFAULT_BEAM) if use_beam else 0
        rec = self._beam_recognizer(paths) if use_beam else self._greedy
        decoding = {"method": "modified_beam_search" if use_beam else "greedy_search",
                    "beam": paths or None, "hotwords": len(hotwords)}

        spans = self._segments(audio) if duration > VAD_THRESHOLD_SECONDS else [(0, len(audio))]
        texts, words = [], []
        for a, b in spans:
            stream = rec.create_stream("/".join(hotwords)) if hotwords else rec.create_stream()
            stream.accept_waveform(SAMPLE_RATE, audio[a:b])
            rec.decode_stream(stream)
            res = stream.result
            texts.append(res.text.strip())
            words += words_from_tokens(list(res.tokens), list(res.timestamps), list(res.ys_log_probs) or None,
                                       offset=a / SAMPLE_RATE,
                                       tail_end=last_word_end(list(res.timestamps), a / SAMPLE_RATE, b / SAMPLE_RATE))
        return Transcript(text=" ".join(t for t in texts if t), words=words, language=opts.language,
                          duration=duration, decoding=decoding)

    def _segments(self, audio: np.ndarray) -> list[tuple[int, int]]:
        """Speech spans for long input (Silero VAD, pinned); encoders degrade past ~20 s."""
        from .vad import speech_spans

        return speech_spans(audio) or [(0, len(audio))]


def _read_tokens(path: Path) -> dict[int, str]:
    table = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        piece, _, idx = line.rpartition(" ")
        table[int(idx)] = piece
    return table


def _pieces_from_tokenizer(src: Path) -> list[tuple[str, float]]:
    if src.suffix == ".json":
        tok = json.loads(src.read_text(encoding="utf-8"))
        model = tok["model"]
        if model.get("type") != "BPE":
            raise ValueError(f"{src.name}: only BPE tokenizer.json is supported, got {model.get('type')}")
        special = {t["content"] for t in tok.get("added_tokens", []) if t.get("special")}
        by_id = sorted(model["vocab"].items(), key=lambda kv: kv[1])
        return [(p, 0.0 if p in special else -float(i)) for p, i in by_id]
    import sentencepiece as spm

    sp = spm.SentencePieceProcessor(model_file=str(src))
    return [(sp.id_to_piece(i), sp.get_score(i)) for i in range(sp.get_piece_size())]


def _bundled_ort_version():
    """Version of the libonnxruntime the sherpa-onnx wheel ships (not the pip onnxruntime)."""
    import ctypes

    import sherpa_onnx

    libs = sorted((Path(sherpa_onnx.__file__).parent / "lib").glob("libonnxruntime*"))
    if not libs:
        return None

    class _Base(ctypes.Structure):
        _fields_ = [("GetApi", ctypes.c_void_p), ("GetVersionString", ctypes.CFUNCTYPE(ctypes.c_char_p))]

    try:
        lib = ctypes.CDLL(str(libs[0]))
        lib.OrtGetApiBase.restype = ctypes.POINTER(_Base)
        return lib.OrtGetApiBase().contents.GetVersionString().decode()
    except (OSError, AttributeError):
        return None
