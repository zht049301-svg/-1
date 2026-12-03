"""Event data layer primitives: append-only JSONL sink."""

from __future__ import annotations

import json
from pathlib import Path


class JsonlSink:
    def __init__(self, path: Path, fsync_every: int = 100) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._handle = self.path.open("a", encoding="utf-8")
        self._fsync_every = max(1, fsync_every)
        self._count = 0

    def write(self, record: dict) -> None:
        self._handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
        self._count += 1
        if self._count % self._fsync_every == 0:
            self._handle.flush()

    def close(self) -> None:
        self._handle.flush()
        self._handle.close()
