"""Contract tests for the sherpa-onnx and whisper-cpp backends and the registry pins.

Fakes stand in for the runtimes; tests marked `live` load real weights and are
skipped unless those weights are already in the local cache (no downloads in CI).
"""
import json
import re
import sys
import types
from pathlib import Path

import numpy as np
import pytest

from ik_engine import hub
from ik_engine.config import EngineConfig, ModelSpec, load_config
from ik_engine.registry import Registry
from ik_engine.types import DecodeOptions

ROOT = Path(__file__).resolve().parents[1]
SMOKE = ROOT / "bench" / "datasets" / "smoke-tts"
SHA = re.compile(r"^[0-9a-f]{40}$")


# --- registry metadata ---------------------------------------------------------------

def test_every_entry_carries_licence_and_pins(monkeypatch):
    monkeypatch.delenv("IK_ENABLED_MODELS", raising=False)
    cfg = load_config(ROOT / "models.yaml")
    for spec in cfg.models.values():
        assert spec.license and spec.license_url and spec.upstream, spec.id
        assert spec.revision and SHA.match(spec.revision), spec.id
        if spec.backend in ("onnx-asr", "faster-whisper", "sherpa-onnx"):
            assert spec.repo, f"{spec.id}: Hub download without a repo pin"
        if spec.backend == "whisper-cpp":
            assert spec.url and re.match(r"^[0-9a-f]{64}$", spec.sha256 or ""), spec.id
        if spec.bpe_model:
            assert SHA.match(spec.bpe_model["revision"]), spec.id
    for mid in ("gigaam-v4-e2e-rnnt", "gigaam-v3-e2e-rnnt-sherpa", "parakeet-tdt-0.6b-v3-sherpa",
                "futo-whisper-base-acft", "futo-whisper-small-acft"):
        assert mid in cfg.models


def test_models_endpoint_shows_licence():
    from fastapi.testclient import TestClient

    from ik_engine.server import create_app
    from test_engine import FakeBackend

    spec = ModelSpec(id="fake-a", backend="fake", model="x", license="MIT", license_url="https://l",
                     upstream="org/model@abc", repo="org/model-onnx", revision="abc")
    reg = Registry(EngineConfig(models={"fake-a": spec}, device="cpu", threads=0), factory=FakeBackend)
    item = TestClient(create_app(reg)).get("/v1/models").json()["data"][0]
    assert item["license"] == "MIT" and item["license_url"] == "https://l"
    assert item["upstream"] == "org/model@abc" and item["revision"] == "abc"


# --- pinned downloads ----------------------------------------------------------------

def test_url_download_refuses_wrong_sha256(tmp_path, monkeypatch):
    monkeypatch.setenv("IK_CACHE_DIR", str(tmp_path / "cache"))
    src = tmp_path / "w.bin"
    src.write_bytes(b"weights")
    good = hub.sha256_file(src)
    with pytest.raises(hub.PinMismatch):
        hub.url_file(src.as_uri(), "0" * 64)
    got = hub.url_file(src.as_uri(), good)
    assert got.read_bytes() == b"weights"
    assert not list((tmp_path / "cache").rglob("*.part"))


# --- sherpa-onnx (fake runtime) ------------------------------------------------------

class _Result:
    def __init__(self, text, tokens, timestamps, logprobs):
        self.text, self.tokens, self.timestamps, self.ys_log_probs = text, tokens, timestamps, logprobs


class _Stream:
    def __init__(self, hotwords=None):
        self.hotwords, self.samples, self.result = hotwords, 0, None

    def accept_waveform(self, sr, samples):
        assert sr == 16000
        self.samples = len(samples)


class _Recognizer:
    built: list = []

    def __init__(self, kind, kwargs):
        self.kind, self.kwargs = kind, kwargs
        _Recognizer.built.append(self)
        self.streams = []

    @classmethod
    def from_transducer(cls, **kw):
        return cls("transducer", kw)

    @classmethod
    def from_nemo_ctc(cls, **kw):
        return cls("ctc", kw)

    def create_stream(self, hotwords=None):
        s = _Stream(hotwords)
        self.streams.append(s)
        return s

    def decode_stream(self, s):
        boosted = s.hotwords and "Involta" in s.hotwords
        word = [" In", "vol", "ta"] if boosted else [" ин", "вол", "та"]
        s.result = _Result(("Привет " + ("Involta" if boosted else "инволта")),
                           [" При", "вет", *word], [0.1, 0.3, 0.6, 0.8, 0.9], [-0.1, -0.2, -0.3, -0.4, -0.5])


@pytest.fixture
def fake_sherpa(monkeypatch, tmp_path):
    mod = types.ModuleType("sherpa_onnx")
    mod.OfflineRecognizer = _Recognizer
    mod.__version__ = "fake"
    monkeypatch.setitem(sys.modules, "sherpa_onnx", mod)
    monkeypatch.setenv("IK_CACHE_DIR", str(tmp_path / "cache"))
    _Recognizer.built = []
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    for f in ("encoder.int8.onnx", "decoder.onnx", "joiner.onnx", "model.int8.onnx"):
        (pkg / f).write_bytes(b"")
    pieces = ["<unk>", "▁При", "вет", "▁In", "vol", "ta", "▁ин", "вол", "та"]
    (pkg / "tokens.txt").write_text("".join(f"{p} {i}\n" for i, p in enumerate(pieces + ["<blk>"])), encoding="utf-8")
    tok = {"model": {"type": "BPE", "vocab": {p: i for i, p in enumerate(pieces)}, "merges": []},
           "added_tokens": [{"content": "<unk>", "special": True}]}
    (pkg / "tokenizer.json").write_text(json.dumps(tok), encoding="utf-8")
    monkeypatch.setattr(hub, "hub_file", lambda repo, rev, name: pkg / name)
    return pkg


def _sherpa(pkg, kind="nemo_transducer", bpe=True):
    from ik_engine.backends.sherpa_onnx_backend import SherpaOnnxBackend

    return SherpaOnnxBackend(ModelSpec(
        id="s", backend="sherpa-onnx", model="pkg", path=str(pkg), model_type=kind, quantization="int8",
        languages=["ru", "en"], punctuation=True,
        bpe_model={"repo": "org/tok", "revision": "r", "file": "tokenizer.json"} if bpe else None))


def test_sherpa_greedy_by_default_with_words_and_logprobs(fake_sherpa):
    b = _sherpa(fake_sherpa)
    caps = b.capabilities()
    assert caps.beam and caps.hotwords and caps.timestamps and caps.confidence and not caps.nbest
    assert b._greedy.kwargs["encoder"].endswith("encoder.int8.onnx")
    tr = b.transcribe(np.zeros(16000, dtype=np.float32), DecodeOptions())
    assert tr.decoding["method"] == "greedy_search"
    assert [w.text for w in tr.words] == ["Привет", "инволта"]
    assert tr.words[1].start == pytest.approx(0.6) and tr.words[1].end == pytest.approx(1.0)
    assert tr.words[0].logprob == pytest.approx(-0.15)


def test_sherpa_hotwords_switch_to_beam_per_request(fake_sherpa):
    b = _sherpa(fake_sherpa)
    tr = b.transcribe(np.zeros(16000, dtype=np.float32), DecodeOptions(hotwords=["Involta", "a/b"]))
    assert tr.text == "Привет Involta"
    assert tr.decoding == {"method": "modified_beam_search", "beam": 4, "hotwords": 2}
    beam = b._beam
    assert beam.kwargs["decoding_method"] == "modified_beam_search"
    assert beam.kwargs["modeling_unit"] == "bpe" and beam.kwargs["bpe_vocab"].endswith(".vocab")
    assert beam.streams[-1].hotwords == "Involta/a b"   # "/" separates phrases in sherpa
    vocab = Path(beam.kwargs["bpe_vocab"]).read_text(encoding="utf-8").splitlines()
    assert vocab[0] == "<unk>\t0.0" and vocab[1] == "▁При\t-1.0" and len(vocab) == 9
    # beam without hotwords; a different width rebuilds the beam recognizer
    tr = b.transcribe(np.zeros(16000, dtype=np.float32), DecodeOptions(beam_size=8))
    assert tr.decoding == {"method": "modified_beam_search", "beam": 8, "hotwords": 0}
    assert b._beam.kwargs["max_active_paths"] == 8


def test_sherpa_bpe_vocab_must_match_tokens(fake_sherpa):
    (fake_sherpa / "tokens.txt").write_text("<unk> 0\n▁Другое 1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="does not match tokens.txt"):
        _sherpa(fake_sherpa)


def test_sherpa_ctc_is_greedy_only(fake_sherpa):
    b = _sherpa(fake_sherpa, kind="nemo_ctc", bpe=False)
    caps = b.capabilities()
    assert not caps.beam and not caps.hotwords
    tr = b.transcribe(np.zeros(16000, dtype=np.float32), DecodeOptions(beam_size=4, hotwords=["Involta"]))
    assert tr.decoding["method"] == "greedy_search" and tr.decoding["hotwords"] == 0
    assert _Recognizer.built[0].kind == "ctc"


def test_sentencepiece_vocab_export(tmp_path):
    spm = pytest.importorskip("sentencepiece")
    from ik_engine.backends.sherpa_onnx_backend import _pieces_from_tokenizer

    corpus = tmp_path / "c.txt"
    corpus.write_text("завтра встречаемся с романом в офисе\n" * 50, encoding="utf-8")
    spm.SentencePieceTrainer.train(input=str(corpus), model_prefix=str(tmp_path / "m"), vocab_size=30,
                                   model_type="bpe", minloglevel=2)
    pieces = _pieces_from_tokenizer(tmp_path / "m.model")
    sp = spm.SentencePieceProcessor(model_file=str(tmp_path / "m.model"))
    assert len(pieces) == sp.get_piece_size()
    assert all(pieces[i] == (sp.id_to_piece(i), sp.get_score(i)) for i in range(len(pieces)))


# --- whisper-cpp ---------------------------------------------------------------------

def test_futo_audio_ctx_matches_futo_formula():
    from ik_engine.backends.whisper_cpp_backend import futo_audio_ctx

    assert futo_audio_ctx(16000) == 160            # 50 + 32 → floor 160
    assert futo_audio_ctx(16000 * 5) == 282        # 250 + 32
    assert futo_audio_ctx(16000 * 60) == 1500      # ceiling


# --- ONNX Runtime telemetry ----------------------------------------------------------

def test_sherpa_bundled_onnxruntime_predates_1ds_telemetry():
    """sherpa-onnx loads its own libonnxruntime, which ORT_DISABLE_TELEMETRY does not
    govern. 1DS telemetry is on by default from ORT 1.29 (research 03): a sherpa bump
    that bundles >= 1.29 must fail here and be re-audited."""
    sherpa = pytest.importorskip("sherpa_onnx")
    import ctypes

    libs = sorted((Path(sherpa.__file__).parent / "lib").glob("libonnxruntime*"))
    assert libs, "sherpa-onnx wheel without a bundled onnxruntime: re-check which ORT it uses"

    class Base(ctypes.Structure):
        _fields_ = [("GetApi", ctypes.c_void_p), ("GetVersionString", ctypes.CFUNCTYPE(ctypes.c_char_p))]

    lib = ctypes.CDLL(str(libs[0]))
    lib.OrtGetApiBase.restype = ctypes.POINTER(Base)
    version = lib.OrtGetApiBase().contents.GetVersionString().decode()
    assert tuple(int(x) for x in version.split(".")[:2]) < (1, 29), version
    assert b"ORT_DISABLE_TELEMETRY" not in libs[0].read_bytes()


# --- live (real weights, local cache only) -------------------------------------------

def _cached_spec(mid):
    cfg = load_config(ROOT / "models.yaml")
    spec = cfg.models[mid]
    if spec.backend == "sherpa-onnx":
        pytest.importorskip("sherpa_onnx")
        from huggingface_hub import snapshot_download
        try:
            snapshot_download(spec.repo, revision=spec.revision, local_files_only=True,
                              allow_patterns=["*.onnx", "tokens.txt"])
            if spec.bpe_model:
                b = spec.bpe_model
                snapshot_download(b["repo"], revision=b["revision"], local_files_only=True, allow_patterns=[b["file"]])
        except Exception:
            pytest.skip(f"{mid} weights are not cached")
    if spec.backend == "whisper-cpp":
        pytest.importorskip("pywhispercpp")
        cached = hub.cache_dir() / "files" / spec.sha256[:16] / spec.model
        if not cached.is_file():
            pytest.skip(f"{mid} weights are not cached")
    return spec


def _smoke(sample_id):
    from ik_engine import audio

    item = next(json.loads(line) for line in (SMOKE / "manifest.jsonl").read_text(encoding="utf-8").splitlines()
                if line.strip() and json.loads(line)["id"] == sample_id)
    return audio.decode((SMOKE / item["audio"]).read_bytes()), item


@pytest.mark.live
def test_live_gigaam_v4_sherpa():
    from ik_engine.backends import create

    b = create(_cached_spec("gigaam-v4-e2e-rnnt"))
    pcm, item = _smoke("001")
    tr = b.transcribe(pcm, DecodeOptions(language="ru"))
    assert "Романом" in tr.text, tr.text
    assert [w.text for w in tr.words][:2] == ["Завтра", "встречаемся"]
    assert all(a.start <= b.start for a, b in zip(tr.words, tr.words[1:]))
    assert all(w.logprob is not None for w in tr.words)
    beam = b.transcribe(pcm, DecodeOptions(language="ru", hotwords=["Involta"]))
    assert beam.decoding["method"] == "modified_beam_search"
    assert "Involta" not in beam.text   # a hotword that is not in the audio stays out


@pytest.mark.live
def test_live_futo_base_whisper_cpp():
    from ik_engine.backends import create

    b = create(_cached_spec("futo-whisper-base-acft"))
    pcm, item = _smoke("001")
    tr = b.transcribe(pcm, DecodeOptions(language="ru"))
    assert tr.text and tr.language == "ru" and tr.words
    from ik_engine.backends.whisper_cpp_backend import futo_audio_ctx
    assert tr.decoding == {"method": "greedy", "beam": None, "audio_ctx": futo_audio_ctx(len(pcm))}


def test_sherpa_explicit_decoding_field(fake_sherpa):
    b = _sherpa(fake_sherpa)
    pcm = np.zeros(16000, dtype=np.float32)
    tr = b.transcribe(pcm, DecodeOptions(decoding="modified_beam_search"))
    assert tr.decoding == {"method": "modified_beam_search", "beam": 4, "hotwords": 0}
    tr = b.transcribe(pcm, DecodeOptions(decoding="greedy_search", hotwords=["Involta"]))
    assert tr.decoding == {"method": "greedy_search", "beam": None, "hotwords": 0}
    assert tr.text == "Привет инволта"


def test_decoding_form_field_is_declared_and_validated():
    from fastapi.testclient import TestClient

    from test_engine import FakeBackend, _wav
    from ik_engine.server import create_app

    spec = ModelSpec(id="fake-a", backend="fake", model="x", languages=["ru"])
    client = TestClient(create_app(Registry(EngineConfig(models={"fake-a": spec}, device="cpu", threads=0),
                                            factory=FakeBackend)))
    schema = json.dumps(client.get("/openapi.json").json())
    assert '"decoding"' in schema and "modified_beam_search" in schema
    files = {"file": ("a.wav", _wav(), "audio/wav")}
    ok = client.post("/v1/audio/transcriptions", files=files,
                     data={"model": "fake-a", "decoding": "modified_beam_search", "hotwords": ""})
    assert ok.status_code == 200, ok.text
    bad = client.post("/v1/audio/transcriptions", files=files, data={"model": "fake-a", "decoding": "viterbi"})
    assert bad.status_code == 422
