"""Shared local files for the app and the offline evaluations."""

import hashlib
import json
import time
from pathlib import Path
from uuid import uuid4

HOME = Path(__file__).resolve().parents[1]
DATA = HOME / "data"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    temp = path.with_suffix(f".{uuid4().hex}.tmp")
    try:
        temp.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        for delay in (0.05, 0.1, 0.2, 0.4, 0.8, None):
            try:
                temp.replace(path)
                break
            except PermissionError as exc:
                if delay is None or getattr(exc, "winerror", None) not in (5, 32, 33):
                    raise
                time.sleep(delay)
    finally:
        try:
            temp.unlink(missing_ok=True)
        except PermissionError:
            pass  # A scanner can keep the uniquely named temp file locked briefly.


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
