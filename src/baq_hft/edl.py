"""Event data layer: raw JSONL archive and Parquet event store.

Each Parquet partition is written through a temporary file and atomically
replaced.  Existing partitions are merged and de-duplicated so a crash before
manifest publication cannot silently discard a previous batch.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from baq_hft.events import AggTrade, DiffDepth, LiquidationOrder


def liquidation_events_dir(capture: str | Path) -> Path:
    base = Path(capture)
    preferred = base / "events_um"
    return preferred if preferred.exists() else base / "events"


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

    def manifest(self) -> dict:
        digest = hashlib.sha256(self.path.read_bytes()).hexdigest()
        with self.path.open(encoding="utf-8") as handle:
            lines = sum(1 for line in handle if line.strip())
        payload = {
            "path": self.path.name,
            "sha256": digest,
            "size": self.path.stat().st_size,
            "lines": lines,
            "schema_version": "hft-event-v2",
        }
        (self.path.parent / "raw_manifest.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return payload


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
        "ps": diff.ps,
        "st": diff.st,
        "recv_wall_ns": diff.recv_wall_ns,
        "recv_mono_ns": diff.recv_mono_ns,
        "connection_id": diff.connection_id,
        "stream_type": diff.stream_type,
        "is_rpi": diff.is_rpi,
        "schema_version": diff.schema_version,
    }


def _trade_row(trade: AggTrade) -> dict:
    return {
        "symbol": trade.symbol,
        "E": trade.E,
        "T": trade.T,
        "a": trade.a,
        "p": trade.p,
        "q": trade.q,
        "nq": trade.nq,
        "f": trade.f,
        "l": trade.l,
        "m": trade.m,
        "recv_wall_ns": trade.recv_wall_ns,
        "recv_mono_ns": trade.recv_mono_ns,
        "connection_id": trade.connection_id,
        "stream_type": trade.stream_type,
        "schema_version": trade.schema_version,
    }


def _liquidation_row(order: LiquidationOrder) -> dict:
    return {
        "symbol": order.symbol,
        "side": order.side,
        "order_type": order.order_type,
        "time_in_force": order.time_in_force,
        "qty": order.qty,
        "price": order.price,
        "average_price": order.average_price,
        "status": order.status,
        "last_filled_qty": order.last_filled_qty,
        "accumulated_qty": order.accumulated_qty,
        "trade_time": order.trade_time,
        "E": order.E,
        "ps": order.ps,
        "st": order.st,
        "recv_wall_ns": order.recv_wall_ns,
        "recv_mono_ns": order.recv_mono_ns,
        "connection_id": order.connection_id,
        "stream_type": order.stream_type,
        "schema_version": order.schema_version,
    }


def _atomic_parquet(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    frame.to_parquet(temporary, engine="fastparquet", index=False)
    os.replace(temporary, path)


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
            if path.exists():
                old = pd.read_parquet(path, engine="fastparquet")
                frame = pd.concat([old, frame], ignore_index=True)
            if {"E", "U", "u"}.issubset(frame.columns):
                frame = frame.drop_duplicates(subset=["E", "U", "u"], keep="last")
                frame = frame.sort_values(["E", "U"], kind="stable").reset_index(drop=True)
            _atomic_parquet(frame, path)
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
                ps=str(row["ps"]) if "ps" in frame.columns and pd.notna(row["ps"]) else None,
                st=int(row["st"]) if "st" in frame.columns and pd.notna(row["st"]) else None,
                recv_wall_ns=(
                    int(row["recv_wall_ns"])
                    if "recv_wall_ns" in frame.columns and pd.notna(row["recv_wall_ns"])
                    else None
                ),
                recv_mono_ns=(
                    int(row["recv_mono_ns"])
                    if "recv_mono_ns" in frame.columns and pd.notna(row["recv_mono_ns"])
                    else None
                ),
                connection_id=(
                    str(row["connection_id"])
                    if "connection_id" in frame.columns and pd.notna(row["connection_id"])
                    else None
                ),
                stream_type=(
                    str(row["stream_type"])
                    if "stream_type" in frame.columns and pd.notna(row["stream_type"])
                    else None
                ),
                is_rpi=bool(row["is_rpi"]) if "is_rpi" in frame.columns else False,
            )
            for _, row in frame.iterrows()
        ]

    def write_trades(self, trades: list[AggTrade]) -> list[Path]:
        paths = []
        by_partition: dict[tuple[str, str], list[AggTrade]] = {}
        for trade in trades:
            day = datetime.fromtimestamp(trade.E / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
            by_partition.setdefault((trade.symbol, day), []).append(trade)
        for (symbol, day), values in by_partition.items():
            directory = self.root / f"symbol={symbol}" / f"date={day}"
            directory.mkdir(parents=True, exist_ok=True)
            path = directory / "trades.parquet"
            frame = pd.DataFrame([_trade_row(trade) for trade in values])
            if path.exists():
                old = pd.read_parquet(path, engine="fastparquet")
                frame = pd.concat([old, frame], ignore_index=True)
            frame = frame.drop_duplicates(subset=["E", "a"], keep="last")
            frame = frame.sort_values(["E", "a"], kind="stable").reset_index(drop=True)
            _atomic_parquet(frame, path)
            paths.append(path)
        return paths

    def read_trades(self, symbol: str | None = None) -> list[AggTrade]:
        pattern = "symbol=*/*/trades.parquet"
        frames = []
        for path in sorted(self.root.glob(pattern)):
            if symbol and f"symbol={symbol}" not in str(path):
                continue
            frames.append(pd.read_parquet(path, engine="fastparquet"))
        if not frames:
            return []
        frame = pd.concat(frames, ignore_index=True).sort_values(["E", "a"])
        return [
            AggTrade(
                symbol=str(row["symbol"]),
                E=int(row["E"]),
                T=int(row["T"]),
                a=int(row["a"]),
                p=float(row["p"]),
                q=float(row["q"]),
                nq=float(row["nq"]) if pd.notna(row["nq"]) else None,
                f=int(row["f"]),
                l=int(row["l"]),
                m=bool(row["m"]),
                recv_wall_ns=(
                    int(row["recv_wall_ns"])
                    if "recv_wall_ns" in frame.columns and pd.notna(row["recv_wall_ns"])
                    else None
                ),
                recv_mono_ns=(
                    int(row["recv_mono_ns"])
                    if "recv_mono_ns" in frame.columns and pd.notna(row["recv_mono_ns"])
                    else None
                ),
                connection_id=(
                    str(row["connection_id"])
                    if "connection_id" in frame.columns and pd.notna(row["connection_id"])
                    else None
                ),
                stream_type=(
                    str(row["stream_type"])
                    if "stream_type" in frame.columns and pd.notna(row["stream_type"])
                    else None
                ),
            )
            for _, row in frame.iterrows()
        ]

    def write_liquidations(self, orders: list[LiquidationOrder]) -> list[Path]:
        paths = []
        by_partition: dict[tuple[str, str], list[LiquidationOrder]] = {}
        for order in orders:
            day = datetime.fromtimestamp(order.E / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
            by_partition.setdefault((order.symbol, day), []).append(order)
        for (symbol, day), values in by_partition.items():
            directory = self.root / f"symbol={symbol}" / f"date={day}"
            directory.mkdir(parents=True, exist_ok=True)
            path = directory / "liquidations.parquet"
            frame = pd.DataFrame([_liquidation_row(order) for order in values])
            if path.exists():
                old = pd.read_parquet(path, engine="fastparquet")
                frame = pd.concat([old, frame], ignore_index=True)
            frame = frame.drop_duplicates(
                subset=["E", "symbol", "side", "trade_time", "st"], keep="last"
            )
            frame = frame.sort_values(["E", "trade_time"], kind="stable").reset_index(drop=True)
            _atomic_parquet(frame, path)
            paths.append(path)
        return paths

    def read_liquidations(
        self,
        symbol: str | None = None,
        *,
        um_only: bool = False,
    ) -> list[LiquidationOrder]:
        pattern = "symbol=*/*/liquidations.parquet"
        frames = []
        for path in sorted(self.root.glob(pattern)):
            if symbol and f"symbol={symbol}" not in str(path):
                continue
            frames.append(pd.read_parquet(path, engine="fastparquet"))
        if not frames:
            return []
        frame = pd.concat(frames, ignore_index=True).sort_values(["E", "trade_time"])
        orders = [
            LiquidationOrder(
                symbol=str(row["symbol"]),
                side=str(row["side"]),
                order_type=str(row["order_type"]),
                time_in_force=str(row["time_in_force"]),
                qty=float(row["qty"]),
                price=float(row["price"]),
                average_price=float(row["average_price"]),
                status=str(row["status"]),
                last_filled_qty=float(row["last_filled_qty"]),
                accumulated_qty=float(row["accumulated_qty"]),
                trade_time=int(row["trade_time"]),
                E=int(row["E"]),
                ps=str(row["ps"]) if pd.notna(row["ps"]) else None,
                st=int(row["st"]) if pd.notna(row["st"]) else None,
                recv_wall_ns=(
                    int(row["recv_wall_ns"])
                    if pd.notna(row["recv_wall_ns"])
                    else None
                ),
                recv_mono_ns=(
                    int(row["recv_mono_ns"])
                    if pd.notna(row["recv_mono_ns"])
                    else None
                ),
                connection_id=(
                    str(row["connection_id"])
                    if pd.notna(row["connection_id"])
                    else None
                ),
                stream_type=(
                    str(row["stream_type"])
                    if pd.notna(row["stream_type"])
                    else None
                ),
            )
            for _, row in frame.iterrows()
        ]
        if um_only:
            return [order for order in orders if order.st == 1]
        return orders

    def recover(self) -> dict:
        """Recover safe temporary partitions and rebuild the manifest.

        A valid ``*.parquet.tmp`` whose final partition is missing is promoted
        with an atomic replace.  Corrupt temporaries are moved to a local
        ``quarantine/`` directory, never silently deleted.  Existing final
        partitions are never overwritten by recovery.
        """
        quarantine = self.root / "quarantine"
        promoted = []
        quarantined = []
        invalid_final = []
        for temporary in sorted(self.root.rglob("*.parquet.tmp")):
            final = temporary.with_name(temporary.name.removesuffix(".tmp"))
            try:
                pd.read_parquet(temporary, engine="fastparquet")
            except Exception as exc:  # pragma: no cover - engine-specific text
                quarantine.mkdir(parents=True, exist_ok=True)
                target = quarantine / f"{temporary.name}.{time.time_ns()}.corrupt"
                os.replace(temporary, target)
                quarantined.append({"path": str(temporary), "reason": str(exc)})
                continue
            if final.exists():
                quarantine.mkdir(parents=True, exist_ok=True)
                target = quarantine / f"{temporary.name}.{time.time_ns()}.duplicate"
                os.replace(temporary, target)
                quarantined.append({"path": str(temporary), "reason": "final already exists"})
                continue
            os.replace(temporary, final)
            promoted.append(str(final))
        for path in sorted(self.root.rglob("*.parquet")):
            try:
                pd.read_parquet(path, engine="fastparquet")
            except Exception as exc:  # pragma: no cover - engine-specific text
                invalid_final.append({"path": str(path), "reason": str(exc)})
        manifest = self.manifest() if self.root.exists() else {"files": [], "count": 0}
        return {
            "promoted": promoted,
            "quarantined": quarantined,
            "invalid_final": invalid_final,
            "manifest": manifest,
        }

    def manifest(self) -> dict:
        files = []
        for path in sorted(self.root.rglob("*")):
            if path.suffix not in {".parquet", ".jsonl"} or not path.is_file():
                continue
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
