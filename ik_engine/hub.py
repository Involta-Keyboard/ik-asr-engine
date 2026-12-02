"""Pinned weight downloads: a Hub repo at a commit, or a URL checked by sha256.

Every entry in models.yaml names what it loads; these helpers make the pin
binding, so a report's `revision` is what actually ran, not what the Hub's
`main` happened to be that day.
"""
from __future__ import annotations

import hashlib
import os
import tempfile
import urllib.request
from pathlib import Path
from typing import Optional, Sequence


class PinMismatch(RuntimeError):
    pass


def cache_dir() -> Path:
    """Engine-owned cache (generated vocabularies, URL downloads)."""
    root = os.environ.get("IK_CACHE_DIR")
    if not root:
        hf = os.environ.get("HF_HOME")
        root = str(Path(hf).parent / "ik") if hf else str(Path.home() / ".cache" / "ik-engine")
    path = Path(root)
    path.mkdir(parents=True, exist_ok=True)
    return path


def snapshot(repo: str, revision: Optional[str], allow_patterns: Optional[Sequence[str]] = None) -> Path:
    """Local directory with `repo` at `revision` (cached by huggingface_hub)."""
    from huggingface_hub import snapshot_download

    kwargs = dict(repo_id=repo, revision=revision, allow_patterns=list(allow_patterns) if allow_patterns else None)
    try:
        path = snapshot_download(local_files_only=True, **kwargs)
    except Exception:
        path = snapshot_download(**kwargs)
    if revision and Path(path).name != revision:
        raise PinMismatch(f"{repo}: resolved {Path(path).name}, pinned {revision}")
    return Path(path)


def hub_file(repo: str, revision: Optional[str], filename: str) -> Path:
    return snapshot(repo, revision, [filename]) / filename


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def url_file(url: str, sha256: str, name: Optional[str] = None) -> Path:
    """Download `url` once into the cache; refuse a file whose sha256 differs."""
    if not sha256:
        raise PinMismatch(f"{url}: a URL download needs a sha256 pin")
    dest = cache_dir() / "files" / sha256[:16] / (name or url.rsplit("/", 1)[-1])
    if dest.exists():
        if sha256_file(dest) == sha256:
            return dest
        dest.unlink()
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=dest.parent, suffix=".part")
    os.close(fd)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ik-engine"})
        with urllib.request.urlopen(req, timeout=60) as resp, open(tmp, "wb") as out:
            while chunk := resp.read(1 << 20):
                out.write(chunk)
        got = sha256_file(Path(tmp))
        if got != sha256:
            raise PinMismatch(f"{url}: sha256 {got}, pinned {sha256}")
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return dest
