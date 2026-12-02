"""HTTP/WS surface of the engine.

- ``POST /v1/audio/transcriptions`` — OpenAI ``verbose_json`` dialect, so
  stapel-agent's built-in ``whisper-http`` STT adapter talks to it unchanged
  (``WHISPER_BASE_URL=http://engine:8090/v1``, ``model`` = registry id).
- ``WS /v1/stream`` — pseudo-streaming dictation for the playground.
- ``POST /v1/sessions/{id}/suggest`` — drum candidates for one word.
- ``POST /v1/score`` — the stand's metrics for a hypothesis vs a reference.
- ``GET /`` — the playground (editor imitation from the ТЗ, no keyboard).
"""
from __future__ import annotations

import asyncio
import json
import os
import secrets
import time
from pathlib import Path
from typing import Literal, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from . import audio as audio_mod
from . import metrics
from .config import load_config
from .registry import Registry, UnknownModel
from .sessions import SessionStore
from .streaming import StreamState
from .suggest import DictEntry, suggest
from .types import DecodeOptions

STATIC = Path(__file__).resolve().parent / "static"


def _check_key(request: Request):
    key = os.environ.get("IK_API_KEY")
    if not key:
        return
    got = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    if not secrets.compare_digest(got, key):
        raise HTTPException(401, "bad api key")


class SuggestRequest(BaseModel):
    index: int = Field(ge=0)
    sources: list[str] = Field(default_factory=lambda: ["case", "dictionary"], max_length=8)


class ScoreRequest(BaseModel):
    reference: str = Field(max_length=20000)
    hypothesis: str = Field(max_length=20000)
    entities: list[str] = Field(default_factory=list, max_length=50)


class DictEntryIn(BaseModel):
    word: str = Field(min_length=1, max_length=100)
    heard: list[str] = Field(default_factory=list, max_length=20)
    weight: float = Field(default=1.0, ge=0, le=10)


def create_app(registry: Optional[Registry] = None) -> FastAPI:
    app = FastAPI(title="ik-engine", version="0.1.0")
    reg = registry or Registry(load_config())
    store = SessionStore()
    dictionary: list[DictEntry] = []
    app.state.registry, app.state.sessions = reg, store

    def model_or_404(model_id: str):
        if model_id not in reg.ids():
            raise HTTPException(404, f"unknown model {model_id!r}; see GET /v1/models")

    @app.get("/health")
    def health():
        return {"status": "ok", "models": len(reg.ids())}

    @app.get("/")
    def playground():
        return FileResponse(STATIC / "playground.html")

    @app.get("/v1/models", dependencies=[Depends(_check_key)])
    def models():
        return {"object": "list", "data": reg.describe()}

    @app.post("/v1/models/{model_id}/load", dependencies=[Depends(_check_key)])
    async def load(model_id: str):
        model_or_404(model_id)
        try:
            await run_in_threadpool(reg.get, model_id)
        except Exception as exc:
            raise HTTPException(500, f"load failed: {type(exc).__name__}: {exc}") from exc
        return next(m for m in reg.describe() if m["id"] == model_id)

    @app.post("/v1/score", dependencies=[Depends(_check_key)])
    def score(body: ScoreRequest):
        """Metrics of one hypothesis against its reference (ТЗ p.13), so every
        consumer scores under the engine's one normalisation version."""
        return metrics.score(body.reference, body.hypothesis, body.entities)

    @app.post("/v1/audio/transcriptions", dependencies=[Depends(_check_key)])
    async def transcriptions(
        file: UploadFile = File(...),
        model: str = Form(...),
        language: Optional[str] = Form(None),
        prompt: Optional[str] = Form(None),
        beam_size: Optional[int] = Form(None),
        hotwords: Optional[str] = Form(None),
        decoding: Optional[Literal["greedy_search", "modified_beam_search"]] = Form(None),
        response_format: str = Form("verbose_json"),
    ):
        model_or_404(model)
        data = await file.read()
        try:
            pcm = await run_in_threadpool(audio_mod.decode, data)
        except audio_mod.AudioError as exc:
            raise HTTPException(400, str(exc)) from exc
        opts = DecodeOptions(language=language, prompt=prompt, beam_size=beam_size, decoding=decoding or None,
                             hotwords=[h.strip() for h in (hotwords or "").split(",") if h.strip()])
        try:
            tr = await run_in_threadpool(reg.transcribe, model, pcm, opts)
        except UnknownModel:
            raise HTTPException(404, model)
        session = store.put(pcm, model, language, tr)
        if response_format == "text":
            return tr.text
        backend = reg.get(model)
        return {
            "text": tr.text,
            "language": tr.language or language,
            "duration": tr.duration,
            "words": [{"word": w.text, "start": w.start, "end": w.end} for w in tr.words],
            "segments": [{"text": tr.text, "start": 0.0, "end": tr.duration}] if tr.text else [],
            "x_ik": {
                "session_id": session.id,
                "model_id": model,
                "infer_ms": round(tr.infer_ms, 1),
                "rtf": round(tr.infer_ms / 1000 / tr.duration, 4) if tr.duration else None,
                "audio_sha256": audio_mod.sha256(data),
                "runtime": backend.runtime_info(),
                "logprobs": [w.logprob for w in tr.words],
                "decoding": tr.decoding,
            },
        }

    @app.post("/v1/sessions/{sid}/suggest", dependencies=[Depends(_check_key)])
    async def session_suggest(sid: str, body: SuggestRequest):
        session = store.get(sid)
        if session is None:
            raise HTTPException(404, "session expired or unknown")
        for src in body.sources:
            if src.startswith("asr:"):
                model_or_404(src[4:])
        try:
            return await run_in_threadpool(suggest, reg, session, body.index, body.sources, list(dictionary))
        except IndexError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.get("/v1/dictionary", dependencies=[Depends(_check_key)])
    def get_dictionary():
        return [e.__dict__ for e in dictionary]

    @app.put("/v1/dictionary", dependencies=[Depends(_check_key)])
    def put_dictionary(entries: list[DictEntryIn]):
        dictionary[:] = [DictEntry(**e.model_dump()) for e in entries[:500]]
        return [e.__dict__ for e in dictionary]

    @app.websocket("/v1/stream")
    async def stream(ws: WebSocket):
        """Binary frames: PCM16 LE mono 16 kHz. Text frame {"type":"stop"} ends."""
        key = os.environ.get("IK_API_KEY")
        if key and not secrets.compare_digest(ws.query_params.get("key", ""), key):
            await ws.close(code=4401)
            return
        model = ws.query_params.get("model", "")
        language = ws.query_params.get("language") or None
        await ws.accept()
        if model not in reg.ids():
            await ws.send_json({"type": "error", "error": f"unknown model {model!r}"})
            await ws.close()
            return
        state = StreamState(step=float(ws.query_params.get("step", 0.8)))
        opts = DecodeOptions(language=language)
        decoding: Optional[asyncio.Task] = None

        async def decode_tail():
            window = state.window()
            if len(window) < audio_mod.SAMPLE_RATE * 0.3:
                return
            tr = await run_in_threadpool(reg.transcribe, model, window, opts)
            msg = state.apply(tr.words)
            msg["infer_ms"] = round(tr.infer_ms, 1)
            await ws.send_json(msg)

        try:
            await run_in_threadpool(reg.get, model)
            # Latency clock starts when the client may speak, not before the model load.
            state.started_at = time.perf_counter()
            await ws.send_json({"type": "ready", "model": model})
            while True:
                frame = await ws.receive()
                if frame.get("type") == "websocket.disconnect":
                    return
                if frame.get("bytes"):
                    due = state.feed(audio_mod.pcm16_to_float(frame["bytes"]))
                    # Skip a step rather than queue decodes: a slow model shows
                    # up as a laggy tail, which is exactly what we measure.
                    if due and (decoding is None or decoding.done()):
                        decoding = asyncio.create_task(decode_tail())
                elif frame.get("text"):
                    if json.loads(frame["text"]).get("type") == "stop":
                        break
            if decoding is not None:
                await decoding
            final = await run_in_threadpool(reg.transcribe, model, state.audio, opts)
            session = store.put(state.audio, model, language, final)
            await ws.send_json({
                "type": "final",
                "session_id": session.id,
                "text": final.text,
                "words": [{"word": w.text, "start": w.start, "end": w.end, "logprob": w.logprob}
                          for w in final.words],
                "duration": final.duration,
                "finalize_ms": round(final.infer_ms, 1),
                "first_text_ms": state.first_text_for(final.text),
            })
            await ws.close()
        except WebSocketDisconnect:
            return
        except Exception as exc:
            await ws.send_json({"type": "error", "error": f"{type(exc).__name__}: {exc}"})
            await ws.close()

    return app


def main():
    import uvicorn

    uvicorn.run("ik_engine.server:create_app", factory=True,
                host=os.environ.get("IK_HOST", "127.0.0.1"), port=int(os.environ.get("IK_PORT", "8090")))


if __name__ == "__main__":
    main()
