"""Event data layer: JSONL sink and Parquet diff event store."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from baq_hft.events import DiffDepth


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


def _diff_row(diff: DiffDepth) -> dict:
    return {
        "symbol": diff.symbol,
        "E": diff.E,
        "T": diff.T,
        "U": diff.U,
        "u": diff.u,
        "pu": diff.pu,
        "bids": json.dumps(diff.bids),
        "asks": json.dumps(diff.asks),
    }


class ParquetEventStore:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)

    def write_diffs(self, diffs: list[DiffDepth]) -> list[Path]:
        paths = []
        by_partition: dict[tuple[str, str], list[DiffDepth]] = {}
        for diff in diffs:
            day = datetime.fromtimestamp(diff.E / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
            by_partition.setdefault((diff.symbol, day), []).append(diff)
        for (symbol, day), values in by_partition.items():
            directory = self.root / f"symbol={symbol}" / f"date={day}"
            directory.mkdir(parents=True, exist_ok=True)
            path = directory / "diffs.parquet"
            frame = pd.DataFrame([_diff_row(diff) for diff in values])
            frame.to_parquet(path, engine="fastparquet", index=False)
            paths.append(path)
        return paths

    def read_diffs(self, symbol: str | None = None) -> list[DiffDepth]:
        pattern = "symbol=*/*/diffs.parquet"
        frames = []
        for path in sorted(self.root.glob(pattern)):
            if symbol and f"symbol={symbol}" not in str(path):
                continue
            frames.append(pd.read_parquet(path, engine="fastparquet"))
        if not frames:
            return []
        frame = pd.concat(frames, ignore_index=True).sort_values(["E", "U"])
        return [
            DiffDepth(
                symbol=str(row["symbol"]),
                E=int(row["E"]),
                U=int(row["U"]),
                u=int(row["u"]),
                pu=int(row["pu"]),
                bids=tuple(tuple(level) for level in json.loads(row["bids"])),
                asks=tuple(tuple(level) for level in json.loads(row["asks"])),
                T=int(row["T"]) if pd.notna(row["T"]) else None,
            )
            for _, row in frame.iterrows()
        ]

    def manifest(self) -> dict:
        files = []
        for path in sorted(self.root.rglob("*.parquet")):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            files.append(
                {
                    "path": str(path.relative_to(self.root)),
                    "sha256": digest,
                    "size": path.stat().st_size,
                }
            )
        payload = {"files": files, "count": len(files)}
        (self.root / "manifest.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return payload
