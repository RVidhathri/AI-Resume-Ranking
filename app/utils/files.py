from __future__ import annotations

import os
from pathlib import Path


def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def write_bytes_secure(path: str | Path, data: bytes) -> None:
    p = Path(path)
    ensure_dir(p.parent)
    p.write_bytes(data)
    os.chmod(p, 0o600)
