"""Contract tests on a fake backend: no model downloads."""
import io
import wave

import numpy as np
import pytest
from fastapi.testclient import TestClient

from ik_engine import metrics
from ik_engine.backends.base import Backend, words_from_tokens
from ik_engine.config import EngineConfig, ModelSpec
from ik_engine.registry import Registry
from ik_engine.server import create_app
from ik_engine.streaming import StreamState
from ik_engine.types import Capabilities, Transcript, Word

TEXT = {"fake-a": "завтра встречаемся с романом", "fake-b": "завтра встречаемся с Романом"}


class FakeBackend(Backend):
    def capabilities(self):
        return Capabilities(timestamps=True, languages=["ru"])

    def transcribe(self, audio, opts):
        dur = len(audio) / 16000
        toks = TEXT[self.spec.id].split()
        if dur < 3:  # a re-decode slice: only the word in the middle is audible
            return Transcript(text=toks[-1], words=[Word(toks[-1], 0.5, dur - 0.5)], duration=dur)
        step = dur / len(toks)
        words = [Word(t, i * step, (i + 1) * step) for i, t in enumerate(toks)]
        return Transcript(text=" ".join(toks), words=words, duration=dur)


def _wav(seconds=4.0) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes((np.zeros(int(16000 * seconds))).astype("<i2").tobytes())
    return buf.getvalue()


@pytest.fixture
def client():
    specs = {m: ModelSpec(id=m, backend="fake", model=m, languages=["ru"]) for m in TEXT}
    reg = Registry(EngineConfig(models=specs, device="cpu", threads=0), factory=FakeBackend)
    return TestClient(create_app(reg))


def test_openai_dialect_and_session(client):
    r = client.post("/v1/audio/transcriptions", files={"file": ("a.wav", _wav(), "audio/wav")},
                    data={"model": "fake-a", "language": "ru"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["text"] == TEXT["fake-a"]
    assert [w["word"] for w in body["words"]] == TEXT["fake-a"].split()
    assert body["x_ik"]["session_id"] and body["x_ik"]["audio_sha256"]


def test_unknown_model_is_404(client):
    r = client.post("/v1/audio/transcriptions", files={"file": ("a.wav", _wav(), "audio/wav")},
                    data={"model": "nope"})
    assert r.status_code == 404


def test_suggest_mixes_redecode_case_and_dictionary(client):
    sid = client.post("/v1/audio/transcriptions", files={"file": ("a.wav", _wav(4), "audio/wav")},
                      data={"model": "fake-a"}).json()["x_ik"]["session_id"]
    client.put("/v1/dictionary", json=[{"word": "Роман", "heard": ["роман"]}])
    r = client.post(f"/v1/sessions/{sid}/suggest", json={"index": 3, "sources": ["case", "dictionary", "asr:fake-b"]})
    assert r.status_code == 200, r.text
    body = r.json()
    texts = [c["text"] for c in body["candidates"]]
    assert body["word"] == "романом"
    assert "Романом" in texts            # from case AND from re-decode by fake-b
    assert "Роман" in texts              # from dictionary
    top = body["candidates"][0]
    assert top["text"] == "Романом" and set(top["sources"]) == {"case", "asr:fake-b"}
    assert "романом" not in texts        # the current word is not a candidate
    assert set(body["timings_ms"]) == {"case", "dictionary", "asr:fake-b"}


def test_suggest_bad_source_reported_not_fatal(client):
    sid = client.post("/v1/audio/transcriptions", files={"file": ("a.wav", _wav(), "audio/wav")},
                      data={"model": "fake-a"}).json()["x_ik"]["session_id"]
    body = client.post(f"/v1/sessions/{sid}/suggest", json={"index": 0, "sources": ["case", "bogus"]}).json()
    assert "bogus" in body["errors"]


def test_stream_ws_partial_then_final(client):
    pcm = (np.zeros(16000 * 3)).astype("<i2").tobytes()
    with client.websocket_connect("/v1/stream?model=fake-a&step=0.5") as ws:
        assert ws.receive_json()["type"] == "ready"
        for i in range(0, len(pcm), 3200):
            ws.send_bytes(pcm[i:i + 3200])
        ws.send_text('{"type": "stop"}')
        msgs = []
        while True:
            m = ws.receive_json()
            msgs.append(m)
            if m["type"] in ("final", "error"):
                break
    assert msgs[-1]["type"] == "final", msgs[-1]
    assert msgs[-1]["text"] == TEXT["fake-a"] and msgs[-1]["session_id"]


def test_local_agreement_marks_stable_prefix():
    s = StreamState()
    s.audio = np.zeros(16000 * 3, dtype=np.float32)
    first = s.apply([Word("завтра", 0, .5), Word("встре", .5, 1)])
    assert first["stable"] == "" and first["partial"] == "завтра встре"
    second = s.apply([Word("Завтра", 0, .5), Word("встречаемся", .5, 1.2)])
    assert second["stable"] == "Завтра" and second["partial"] == "встречаемся"


def test_words_from_sentencepiece_tokens():
    words = words_from_tokens(["▁за", "втра", "▁в", "▁офи", "се"], [0.0, 0.2, 0.5, 0.7, 0.9], None, 0.0, 1.2)
    assert [w.text for w in words] == ["завтра", "в", "офисе"]
    assert words[0].start == 0.0 and words[0].end == 0.5 and words[-1].end == 1.2


def test_metrics():
    ref, hyp = "Завтра встречаемся с Романом в офисе.", "завтра встречаемся с романом в офисе"
    assert metrics.wer(ref, hyp) == 0.0
    assert metrics.wer_cased(ref, hyp) > 0
    assert metrics.case_accuracy(ref, hyp) == pytest.approx(4 / 6)
    assert metrics.punctuation_f1(ref, hyp) == 0.0
    assert metrics.entity_accuracy(["Романом"], hyp) == 0.0
    assert metrics.entity_accuracy(["Романом"], "с Романом.") == 1.0


def test_alignment_skips_short_neighbours():
    """Live regression: re-decode of «Романом» returned «с романом в»."""
    from ik_engine.suggest import _aligned
    words = [Word("с", 1.20, 1.28), Word("романом", 1.28, 1.80), Word("в", 1.80, 1.88)]
    assert _aligned(words, 1.28, 1.80) == "романом"
    # Re-decode timestamps drift a little: still the one word whose middle is inside.
    drift = [Word("с", 1.15, 1.30), Word("романом", 1.30, 1.86), Word("в", 1.86, 1.95)]
    assert _aligned(drift, 1.28, 1.80) == "романом"


def test_text_alignment_takes_the_word_opposite_the_target():
    from ik_engine.suggest import _aligned_by_text
    ctx = [Word("с", 0, 0), Word("Романом", 0, 0), Word("в", 0, 0)]
    assert _aligned_by_text(ctx, 1, [Word("с", 0, 0), Word("романом", 0, 0), Word("в", 0, 0)]) == "романом"
    assert _aligned_by_text(ctx, 1, [Word("с", 0, 0), Word("Ромой", 0, 0), Word("в", 0, 0)]) == "Ромой"
    assert _aligned_by_text(ctx, 1, [Word("с", 0, 0), Word("ром", 0, 0), Word("ном", 0, 0), Word("в", 0, 0)]) == "ром ном"
    assert _aligned_by_text(ctx, 1, [Word("с", 0, 0), Word("в", 0, 0)]) == ""


def test_stream_dedups_word_repeated_after_commit():
    """Live regression: «…прототип до До конца недели» after a window cut."""
    s = StreamState()
    s.audio = np.zeros(16000 * 10, dtype=np.float32)
    s.committed = [Word("прототип", 3.0, 3.6), Word("до", 3.6, 3.8)]
    s.window_start = 3.8
    s.prev_hyp = [Word("конца", 3.8, 4.2), Word("недели,", 4.2, 4.8)]
    msg = s.apply([Word("До", 0.0, 0.1), Word("конца", 0.1, 0.4), Word("недели,", 0.4, 1.0), Word("а", 1.0, 1.1)])
    assert msg["stable"] == "прототип до конца недели,"
    assert msg["partial"] == "а"


def test_word_diff_marks_the_case_error_the_spec_calls_out():
    ref = "Завтра встречаемся с Романом в офисе."
    diff = metrics.word_diff(ref, "Завтра встречаемся с романом в офисе.")
    assert [d["op"] for d in diff] == ["equal", "equal", "equal", "replace", "equal", "equal"]
    assert diff[3] == {"op": "replace", "hyp": "романом", "ref": "Романом"}
    # punctuation alone is not a word error here (punct_f1 counts it)
    assert all(d["op"] == "equal" for d in metrics.word_diff(ref, "Завтра встречаемся с Романом в офисе"))
    ops = [d["op"] for d in metrics.word_diff("a b c", "a c d")]
    assert ops.count("delete") == 1 and ops.count("insert") == 1


def test_score_endpoint(client):
    r = client.post("/v1/score", json={"reference": "Завтра встречаемся с Романом в офисе.",
                                       "hypothesis": "Завтра встречаемся с романом в офисе.",
                                       "entities": ["Романом"]})
    assert r.status_code == 200
    body = r.json()
    assert body["wer"] == 0.0 and body["wer_cased"] > 0
    assert body["entity_acc"] == 0.0
    assert body["normalization"] == metrics.NORMALIZATION_VERSION
    assert body["ref_words"] == 6
    assert sum(d["op"] != "equal" for d in body["diff"]) == 1


def test_last_word_ends_shortly_after_its_last_token():
    """Same rule as WordGrouping.lastWordEnd on Android."""
    from ik_engine.backends.base import last_word_end

    assert last_word_end([0.1, 0.9], 0.0, 4.0) == pytest.approx(1.4)
    assert last_word_end([0.1, 3.8], 0.0, 4.0) == 4.0           # never past the window
    assert last_word_end([0.2], 10.0, 15.0) == pytest.approx(10.7)
    assert last_word_end([], 0.0, 4.0) == 4.0


def test_trailing_silence_does_not_hold_the_window_open():
    """Android regression: with the last word ending at the window end, a pause kept
    it uncommitted and the window grew to 21 s. It must commit once behind the edge."""
    from ik_engine.backends.base import last_word_end

    def decode(window_s):  # speech in the first 2.8 s of the window, silence after
        toks = ["▁раз", "▁два", "▁три", "▁четыре", "▁пять", "▁шесть", "▁семь", "▁восемь"]
        ts = [i * 0.35 for i in range(len(toks))]
        return words_from_tokens(toks, ts, None, 0.0, last_word_end(ts, 0.0, window_s))

    s = StreamState(max_window=15.0, commit_margin=2.0)
    for _ in range(8):  # 6.4 s: 2.8 s of speech, then silence
        s.feed(np.zeros(int(16000 * 0.8), dtype=np.float32))
        s.apply(decode(s.duration - s.window_start))
    assert len(s.committed) == 8 and s.window_start == pytest.approx(2.45 + 0.5)
    assert s.duration - s.window_start < 4.0

    # The old rule (last word ends at the window end) never commits it in a pause.
    old = StreamState(max_window=15.0, commit_margin=2.0)
    for _ in range(8):
        old.feed(np.zeros(int(16000 * 0.8), dtype=np.float32))
        w = old.duration - old.window_start
        toks = ["▁раз", "▁два", "▁три", "▁четыре", "▁пять", "▁шесть", "▁семь", "▁восемь"]
        old.apply(words_from_tokens(toks, [i * 0.35 for i in range(8)], None, 0.0, w))
    assert old.committed == []


def test_first_text_needs_a_real_word():
    s = StreamState()
    s.audio = np.zeros(16000 * 2, dtype=np.float32)
    s.apply([])
    s.apply([Word(".", 0.0, 0.2)])
    assert s.first_text_ms is None
    s.apply([Word("да", 0.0, 0.3)])
    assert s.first_text_ms is not None
    assert s.first_text_for("") is None and s.first_text_for(" . ") is None
    assert s.first_text_for("Да.") == s.first_text_ms
