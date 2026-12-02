"""Registry config: models.yaml with ${VAR:-default} expansion."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

_ENV = re.compile(r"\$\{([A-Z0-9_]+)(?::-([^}]*))?\}")
DEFAULT_PATH = Path(__file__).resolve().parent.parent / "models.yaml"


def _expand(text: str) -> str:
    return _ENV.sub(lambda m: os.environ.get(m.group(1), m.group(2) or ""), text)


@dataclass
class ModelSpec:
    id: str
    backend: str
    model: str
    quantization: Optional[str] = None
    languages: list[str] = field(default_factory=list)
    punctuation: bool = False
    device: str = "cpu"
    threads: int = 0
    path: Optional[str] = None
    # Where the weights come from. `repo`@`revision` is downloaded at exactly that
    # commit; `url` is accepted only if its sha256 equals `sha256`.
    repo: Optional[str] = None
    revision: Optional[str] = None
    url: Optional[str] = None
    sha256: Optional[str] = None
    # Attribution, shown by /v1/models and the stand (research 03).
    license: Optional[str] = None
    license_url: Optional[str] = None
    upstream: Optional[str] = None
    # sherpa-onnx: nemo_transducer | nemo_ctc; tokenizer for hotwords (bpe.vocab).
    model_type: Optional[str] = None
    bpe_model: Optional[dict] = None


@dataclass
class EngineConfig:
    models: dict[str, ModelSpec]
    device: str
    threads: int


def load_config(path: Optional[str | Path] = None) -> EngineConfig:
    path = Path(path or os.environ.get("IK_MODELS_FILE") or DEFAULT_PATH)
    raw = yaml.safe_load(_expand(path.read_text(encoding="utf-8"))) or {}
    defaults = raw.get("defaults") or {}
    device = str(defaults.get("device") or "cpu")
    threads = int(defaults.get("threads") or 0)
    models: dict[str, ModelSpec] = {}
    for entry in raw.get("models") or []:
        entry = {"device": device, "threads": threads, **entry}
        spec = ModelSpec(**entry)
        if spec.id in models:
            raise ValueError(f"duplicate model id in {path}: {spec.id}")
        models[spec.id] = spec
    enabled = os.environ.get("IK_ENABLED_MODELS")
    if enabled:
        keep = {m.strip() for m in enabled.split(",") if m.strip()}
        unknown = keep - models.keys()
        if unknown:
            raise ValueError(f"IK_ENABLED_MODELS names unknown models: {sorted(unknown)}")
        models = {k: v for k, v in models.items() if k in keep}
    return EngineConfig(models=models, device=device, threads=threads)
