"""Batch benchmark: manifest × models → metrics, JSON + CSV + Markdown.

    ik-bench probe [--models a,b]
    ik-bench run --manifest bench/datasets/v1/manifest.jsonl --models a,b --out bench/reports

Manifest lines (paths relative to the manifest):
    {"id": "001", "audio": "audio/001.wav", "reference": "Завтра встречаемся с Романом.",
     "language": "ru", "category": "names", "entities": ["Романом"]}

Every report carries audio/model hashes, runtime versions, host and the
normalisation version (ТЗ p.13 reproducibility).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import psutil

from . import audio as audio_mod
from . import metrics
from .config import load_config
from .registry import Registry
from .types import DecodeOptions


def _pct(xs: list[float], p: float):
    if not xs:
        return None
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))]


def _host() -> dict:
    return {
        "platform": platform.platform(), "machine": platform.machine(),
        "processor": platform.processor(), "cpus": psutil.cpu_count(logical=True),
        "ram_gb": round(psutil.virtual_memory().total / 2**30, 1), "python": sys.version.split()[0],
    }


def _model_files_hash(backend) -> str | None:
    """Hash of the weights actually loaded, when the backend exposes a path."""
    path = getattr(backend.spec, "path", None)
    if not path or not Path(path).exists():
        return None
    h = hashlib.sha256()
    for f in sorted(Path(path).rglob("*")) if Path(path).is_dir() else [Path(path)]:
        if f.is_file():
            h.update(f.name.encode())
            h.update(f.read_bytes())
    return h.hexdigest()


def _registry(models: str | None) -> Registry:
    cfg = load_config()
    if models:
        keep = [m.strip() for m in models.split(",") if m.strip()]
        missing = set(keep) - cfg.models.keys()
        if missing:
            sys.exit(f"unknown models: {sorted(missing)}")
        cfg.models = {k: cfg.models[k] for k in keep}
    return Registry(cfg)


def probe(args) -> int:
    reg = _registry(args.models)
    rc = 0
    for mid in reg.ids():
        try:
            reg.get(mid)
        except Exception as exc:
            rc = 1
            print(f"FAIL {mid}: {type(exc).__name__}: {exc}")
    print(json.dumps(reg.describe(), ensure_ascii=False, indent=2))
    return rc


def _bench_model(mid: str, manifest_path: str) -> tuple[list[dict], dict]:
    """One model in a fresh process: clean load time, own peak RSS, warm latency."""
    manifest = Path(manifest_path)
    items = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    reg = _registry(mid)
    proc = psutil.Process()
    rss_before = proc.memory_info().rss
    try:
        backend = reg.get(mid)
    except Exception as exc:
        print(f"[{mid}] load failed: {exc}", file=sys.stderr, flush=True)
        return [], {"model": mid, "error": f"{type(exc).__name__}: {exc}"}
    # load_ms includes a weights download when the cache is cold; reported as is,
    # with the flag below, never silently mixed with a warm load.
    load_ms = reg.describe()[0]["load_ms"]
    # Warm-up: the first decode pays graph/allocator setup; latency targets are warm.
    reg.transcribe(mid, np.zeros(16000, dtype=np.float32), DecodeOptions())
    peak = proc.memory_info().rss
    per_model = []
    for it in items:
        raw = (manifest.parent / it["audio"]).read_bytes()
        pcm = audio_mod.decode(raw)
        lang = it.get("language")
        spec_langs = backend.spec.languages
        if lang and spec_langs and "auto" not in spec_langs and lang not in spec_langs and lang != "mixed":
            continue  # model is not meant for this language
        tr = reg.transcribe(mid, pcm, DecodeOptions(language=lang if lang != "mixed" else None))
        peak = max(peak, proc.memory_info().rss)
        ref = it["reference"]
        row = {
            "model": mid, "sample": it["id"], "category": it.get("category"), "language": lang,
            "audio_sha256": audio_mod.sha256(raw), "duration": round(tr.duration, 3),
            "infer_ms": round(tr.infer_ms, 1), "rtf": round(tr.infer_ms / 1000 / tr.duration, 4) if tr.duration else None,
            "wer": round(metrics.wer(ref, tr.text), 4), "cer": round(metrics.cer(ref, tr.text), 4),
            "wer_cased": round(metrics.wer_cased(ref, tr.text), 4),
            "case_acc": metrics.case_accuracy(ref, tr.text),
            "punct_f1": metrics.punctuation_f1(ref, tr.text),
            "entity_acc": metrics.entity_accuracy(it.get("entities") or [], tr.text),
            "reference": ref, "hypothesis": tr.text,
        }
        per_model.append(row)
        print(f"[{mid}] {it['id']}: WER {row['wer']:.3f} RTF {row['rtf']} | {tr.text[:80]}", flush=True)

    def avg(key):
        vals = [r[key] for r in per_model if r[key] is not None]
        return round(statistics.mean(vals), 4) if vals else None

    audio_s = sum(r["duration"] for r in per_model)
    n_words = sum(len(metrics.normalize(r["reference"])) for r in per_model)
    summary = {
        "model": mid, "samples": len(per_model),
        "wer": round(sum(r["wer"] * len(metrics.normalize(r["reference"])) for r in per_model) / max(1, n_words), 4)
        if per_model else None,
        "cer_mean": avg("cer"), "wer_cased_mean": avg("wer_cased"), "case_acc_mean": avg("case_acc"),
        "punct_f1_mean": avg("punct_f1"), "entity_acc_mean": avg("entity_acc"),
        "rtf_total": round(sum(r["infer_ms"] for r in per_model) / 1000 / audio_s, 4) if audio_s else None,
        "latency_p50_ms": _pct([r["infer_ms"] for r in per_model], 0.5),
        "latency_p95_ms": _pct([r["infer_ms"] for r in per_model], 0.95),
        "load_ms": round(load_ms, 1) if load_ms else None,
        "model_rss_mb": round((peak - rss_before) / 2**20, 1),
        "peak_rss_mb": round(peak / 2**20, 1),
        "runtime": backend.runtime_info(), "weights_sha256": _model_files_hash(backend),
    }
    return per_model, summary


def run(args) -> int:
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor

    manifest = Path(args.manifest)
    ids = _registry(args.models).ids()
    out = Path(args.out) / time.strftime("%Y%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    rows, summary = [], []
    ctx = mp.get_context("spawn")
    for mid in ids:
        with ProcessPoolExecutor(max_workers=1, mp_context=ctx) as pool:
            r, s = pool.submit(_bench_model, mid, str(manifest)).result()
        rows += r
        summary.append(s)

    meta = {"host": _host(), "manifest": str(manifest), "normalization": metrics.NORMALIZATION_VERSION,
            "manifest_sha256": audio_mod.sha256(manifest.read_bytes())}
    (out / "results.json").write_text(json.dumps({"meta": meta, "summary": summary, "rows": rows},
                                                 ensure_ascii=False, indent=2), encoding="utf-8")
    if rows:
        with (out / "rows.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    cols = ["model", "samples", "wer", "cer_mean", "wer_cased_mean", "case_acc_mean", "punct_f1_mean",
            "entity_acc_mean", "rtf_total", "latency_p50_ms", "latency_p95_ms", "load_ms", "model_rss_mb"]
    md = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for s in summary:
        md.append("| " + " | ".join("" if s.get(c) is None else str(s.get(c)) for c in cols) + " |")
    (out / "summary.md").write_text(f"Host: {meta['host']}\n\n" + "\n".join(md) + "\n", encoding="utf-8")
    print(f"\nreport: {out}\n" + "\n".join(md))
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="ik-bench")
    sub = p.add_subparsers(dest="cmd", required=True)
    pp = sub.add_parser("probe", help="load models, print capabilities and load time")
    pp.add_argument("--models")
    pr = sub.add_parser("run", help="run a manifest through models")
    pr.add_argument("--manifest", required=True)
    pr.add_argument("--models")
    pr.add_argument("--out", default="reports")
    args = p.parse_args(argv)
    return probe(args) if args.cmd == "probe" else run(args)


if __name__ == "__main__":
    raise SystemExit(main())
