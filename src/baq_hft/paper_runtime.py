"""Strategy-agnostic offline paper runtime with a SQLite ledger.

Accounting model: cash plus signed position marked at the current mid
(``equity = cash + position * mid``).  Buys reduce cash, sells increase it,
fees are deducted from cash.  Fills are simulated against visible depth with
``execution.taker_fill``; latency is an explicit assumption, not modelled
inside the engine.

The engine is deterministic: the same snapshot, event order, strategy and
limits produce the same ledger rows.
"""

from __future__ import annotations

import json
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Protocol, Sequence

from baq_hft.events import DiffDepth
from baq_hft.execution import BookSnapshot, taker_fill
from baq_hft.obr import BookState, BookView, OrderBook, SequenceGap

DAY_NS = 86_400_000_000_000


@dataclass(frozen=True)
class RiskLimits:
    starting_equity_u: float = 100.0
    max_order_notional_u: float = 50.0
    max_position_notional_u: float = 50.0
    max_daily_loss_u: float = 5.0
    taker_fee_bps: float = 4.0
    slippage_bps: float = 5.0
    depth_levels: int = 5

    def __post_init__(self) -> None:
        if self.starting_equity_u <= 0:
            raise ValueError("starting_equity_u must be positive")
        if min(self.max_order_notional_u, self.max_position_notional_u) <= 0:
            raise ValueError("notional limits must be positive")
        if self.max_daily_loss_u <= 0:
            raise ValueError("max_daily_loss_u must be positive")
        if not 0 <= self.taker_fee_bps < 10_000 or not 0 <= self.slippage_bps < 10_000:
            raise ValueError("fee/slippage must be in [0, 10000) bp")
        if self.depth_levels <= 0:
            raise ValueError("depth_levels must be positive")


@dataclass(frozen=True)
class PaperOrder:
    side: str
    qty: float
    reason: str = ""

    def __post_init__(self) -> None:
        if self.side.upper() not in {"LONG", "SHORT"}:
            raise ValueError("side must be LONG or SHORT")
        if not self.qty > 0:
            raise ValueError("qty must be positive")


@dataclass(frozen=True)
class PaperContext:
    session_id: str
    event_index: int
    ts_ns: int
    cash_u: float
    position_qty: float
    mid: float
    equity_u: float
    day_start_equity_u: float


class PaperStrategy(Protocol):
    def on_book(
        self, view: BookView, context: PaperContext
    ) -> Sequence[PaperOrder]: ...


class NoTradeStrategy:
    """Control strategy: records decisions but never sends an order."""

    def on_book(
        self, view: BookView, context: PaperContext
    ) -> Sequence[PaperOrder]:
        return ()


class OneTradeDemoStrategy:
    """DEMO ONLY: buy once, then sell after ``hold_events`` valid books.

    Exists to exercise fills, ledger writes and reconciliation in tests and in
    the CLI demo.  It is not a trading strategy and has no expected edge.
    """

    def __init__(self, qty: float, hold_events: int = 50) -> None:
        if qty <= 0 or hold_events <= 0:
            raise ValueError("qty/hold_events must be positive")
        self.qty = qty
        self.hold_events = hold_events
        self.entry_index: int | None = None
        self.done = False

    def on_book(
        self, view: BookView, context: PaperContext
    ) -> Sequence[PaperOrder]:
        if self.done or view.state is not BookState.LIVE_VALID:
            return ()
        if self.entry_index is None:
            self.entry_index = context.event_index
            return (PaperOrder("LONG", self.qty, "demo_entry"),)
        if context.event_index - self.entry_index >= self.hold_events:
            self.done = True
            return (PaperOrder("SHORT", self.qty, "demo_exit"),)
        return ()


class PaperLedger:
    """Append-only SQLite ledger for paper sessions."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA journal_mode=WAL")
        self._create_schema()

    def _create_schema(self) -> None:
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS sessions(
                session_id TEXT PRIMARY KEY,
                symbol TEXT NOT NULL,
                started_at_ns INTEGER NOT NULL,
                status TEXT NOT NULL,
                last_event_index INTEGER NOT NULL,
                last_ts_ns INTEGER NOT NULL,
                cash_u REAL NOT NULL,
                position_qty REAL NOT NULL,
                equity_u REAL NOT NULL,
                day_key INTEGER NOT NULL,
                day_start_equity_u REAL NOT NULL,
                starting_equity_u REAL NOT NULL,
                config_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS decisions(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                event_index INTEGER NOT NULL,
                ts_ns INTEGER NOT NULL,
                action TEXT NOT NULL,
                reason TEXT NOT NULL,
                detail TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS fills(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                event_index INTEGER NOT NULL,
                ts_ns INTEGER NOT NULL,
                side TEXT NOT NULL,
                qty REAL NOT NULL,
                vwap REAL NOT NULL,
                fee_u REAL NOT NULL,
                cash_after REAL NOT NULL,
                position_after REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS equity(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                event_index INTEGER NOT NULL,
                ts_ns INTEGER NOT NULL,
                cash_u REAL NOT NULL,
                position_qty REAL NOT NULL,
                mid REAL NOT NULL,
                equity_u REAL NOT NULL
            );
            """
        )
        self.connection.commit()

    def create_session(
        self,
        session_id: str,
        symbol: str,
        config: dict,
        limits: RiskLimits,
        now_ns: int,
    ) -> None:
        self.connection.execute(
            """
            INSERT INTO sessions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                session_id,
                symbol,
                now_ns,
                "RUNNING",
                -1,
                now_ns,
                limits.starting_equity_u,
                0.0,
                limits.starting_equity_u,
                now_ns // DAY_NS,
                limits.starting_equity_u,
                limits.starting_equity_u,
                json.dumps(config, sort_keys=True),
            ),
        )
        self.connection.commit()

    def session(self, session_id: str) -> sqlite3.Row | None:
        cursor = self.connection.execute(
            "SELECT * FROM sessions WHERE session_id = ?", (session_id,)
        )
        return cursor.fetchone()

    def record_decision(
        self,
        session_id: str,
        event_index: int,
        ts_ns: int,
        action: str,
        reason: str,
        detail: str,
    ) -> None:
        self.connection.execute(
            "INSERT INTO decisions(session_id,event_index,ts_ns,action,reason,detail)"
            " VALUES(?,?,?,?,?,?)",
            (session_id, event_index, ts_ns, action, reason, detail),
        )

    def record_fill(
        self,
        session_id: str,
        event_index: int,
        ts_ns: int,
        side: str,
        qty: float,
        vwap: float,
        fee_u: float,
        cash_after: float,
        position_after: float,
    ) -> None:
        self.connection.execute(
            "INSERT INTO fills(session_id,event_index,ts_ns,side,qty,vwap,fee_u,"
            "cash_after,position_after) VALUES(?,?,?,?,?,?,?,?,?)",
            (
                session_id,
                event_index,
                ts_ns,
                side,
                qty,
                vwap,
                fee_u,
                cash_after,
                position_after,
            ),
        )

    def record_equity(
        self,
        session_id: str,
        event_index: int,
        ts_ns: int,
        cash_u: float,
        position_qty: float,
        mid: float,
        equity_u: float,
    ) -> None:
        self.connection.execute(
            "INSERT INTO equity(session_id,event_index,ts_ns,cash_u,position_qty,"
            "mid,equity_u) VALUES(?,?,?,?,?,?,?)",
            (session_id, event_index, ts_ns, cash_u, position_qty, mid, equity_u),
        )

    def checkpoint(
        self,
        session_id: str,
        *,
        status: str,
        event_index: int,
        ts_ns: int,
        cash_u: float,
        position_qty: float,
        equity_u: float,
        day_key: int,
        day_start_equity_u: float,
    ) -> None:
        self.connection.execute(
            "UPDATE sessions SET status=?, last_event_index=?, last_ts_ns=?, cash_u=?,"
            " position_qty=?, equity_u=?, day_key=?, day_start_equity_u=?"
            " WHERE session_id=?",
            (
                status,
                event_index,
                ts_ns,
                cash_u,
                position_qty,
                equity_u,
                day_key,
                day_start_equity_u,
                session_id,
            ),
        )
        self.connection.commit()

    def commit(self) -> None:
        self.connection.commit()

    def counts(self, session_id: str) -> dict:
        row = self.connection.execute(
            "SELECT (SELECT COUNT(*) FROM decisions WHERE session_id=?) AS decisions,"
            " (SELECT COUNT(*) FROM fills WHERE session_id=?) AS fills,"
            " (SELECT COUNT(*) FROM equity WHERE session_id=?) AS marks",
            (session_id, session_id, session_id),
        ).fetchone()
        return dict(row)

    def reconcile(self, session_id: str) -> dict:
        session = self.session(session_id)
        if session is None:
            raise KeyError(f"unknown session: {session_id}")
        cash = float(session["starting_equity_u"])
        position = 0.0
        fees = 0.0
        for fill in self.connection.execute(
            "SELECT side,qty,vwap,fee_u FROM fills WHERE session_id=? ORDER BY id",
            (session_id,),
        ):
            delta = float(fill["qty"]) if fill["side"] == "LONG" else -float(fill["qty"])
            cash -= delta * float(fill["vwap"])
            cash -= float(fill["fee_u"])
            fees += float(fill["fee_u"])
            position += delta
        last_mark = self.connection.execute(
            "SELECT mid,equity_u FROM equity WHERE session_id=? ORDER BY id DESC LIMIT 1",
            (session_id,),
        ).fetchone()
        if last_mark is None:
            expected_equity = cash + position * 0.0
            mark_mid = None
        else:
            mark_mid = float(last_mark["mid"])
            expected_equity = cash + position * mark_mid
        stored_equity = float(session["equity_u"])
        stored_cash = float(session["cash_u"])
        stored_position = float(session["position_qty"])
        return {
            "session_id": session_id,
            "fills": self.counts(session_id)["fills"],
            "fees_u": fees,
            "recomputed_cash_u": cash,
            "stored_cash_u": stored_cash,
            "recomputed_position_qty": position,
            "stored_position_qty": stored_position,
            "recomputed_equity_u": expected_equity,
            "stored_equity_u": stored_equity,
            "cash_match": abs(cash - stored_cash) <= 1e-6,
            "position_match": abs(position - stored_position) <= 1e-9,
            "equity_match": abs(expected_equity - stored_equity) <= 1e-6,
            "mark_mid": mark_mid,
        }


class PaperEngine:
    def __init__(
        self,
        *,
        session_id: str,
        symbol: str,
        book: OrderBook,
        strategy: PaperStrategy,
        ledger: PaperLedger,
        limits: RiskLimits | None = None,
        kill_switch: Path | None = None,
        mark_every: int = 200,
    ) -> None:
        if mark_every <= 0:
            raise ValueError("mark_every must be positive")
        self.session_id = session_id
        self.symbol = symbol
        self.book = book
        self.strategy = strategy
        self.ledger = ledger
        self.limits = limits or RiskLimits()
        self.kill_switch = kill_switch
        self.mark_every = mark_every
        self.cash_u = self.limits.starting_equity_u
        self.position_qty = 0.0
        self.equity_u = self.limits.starting_equity_u
        self.day_key = 0
        self.day_start_equity_u = self.limits.starting_equity_u
        self.status = "RUNNING"
        self.last_index = -1
        self.last_ts_ns = 0

    def start_or_resume(self, *, now_ns: int | None = None) -> str:
        row = self.ledger.session(self.session_id)
        if row is None:
            self.ledger.create_session(
                self.session_id,
                self.symbol,
                {"limits": self.limits.__dict__, "mark_every": self.mark_every},
                self.limits,
                now_ns if now_ns is not None else time.time_ns(),
            )
            return "CREATED"
        self.cash_u = float(row["cash_u"])
        self.position_qty = float(row["position_qty"])
        self.equity_u = float(row["equity_u"])
        self.day_key = int(row["day_key"])
        self.day_start_equity_u = float(row["day_start_equity_u"])
        self.status = str(row["status"])
        self.last_index = int(row["last_event_index"])
        self.last_ts_ns = int(row["last_ts_ns"])
        return "RESUMED"

    def _mid(self, view: BookView) -> float | None:
        if view.best_bid is None or view.best_ask is None:
            return None
        return (view.best_bid + view.best_ask) / 2.0

    def _mark(self, event_index: int, ts_ns: int, mid: float, *, persist: bool) -> None:
        self.equity_u = self.cash_u + self.position_qty * mid
        if persist:
            self.ledger.record_equity(
                self.session_id,
                event_index,
                ts_ns,
                self.cash_u,
                self.position_qty,
                mid,
                self.equity_u,
            )

    def _halt(self, event_index: int, ts_ns: int, mid: float, reason: str) -> None:
        self.status = reason
        self.ledger.record_decision(
            self.session_id, event_index, ts_ns, "HALT", reason, ""
        )
        self._mark(event_index, ts_ns, mid, persist=True)
        self._save(event_index, ts_ns)

    def _save(self, event_index: int, ts_ns: int) -> None:
        self.ledger.checkpoint(
            self.session_id,
            status=self.status,
            event_index=event_index,
            ts_ns=ts_ns,
            cash_u=self.cash_u,
            position_qty=self.position_qty,
            equity_u=self.equity_u,
            day_key=self.day_key,
            day_start_equity_u=self.day_start_equity_u,
        )

    def _execute(
        self, order: PaperOrder, view: BookView, mid: float, event_index: int, ts_ns: int
    ) -> None:
        notional = order.qty * mid
        if notional > self.limits.max_order_notional_u + 1e-9:
            self.ledger.record_decision(
                self.session_id,
                event_index,
                ts_ns,
                "REJECT",
                "order_notional_limit",
                f"{order.qty}@{mid} = {notional:.4f}U",
            )
            return
        delta = order.qty if order.side.upper() == "LONG" else -order.qty
        projected = abs(self.position_qty + delta) * mid
        if projected > self.limits.max_position_notional_u + 1e-9:
            self.ledger.record_decision(
                self.session_id,
                event_index,
                ts_ns,
                "REJECT",
                "position_notional_limit",
                f"projected {projected:.4f}U",
            )
            return
        bids, asks = self.book.depth(self.limits.depth_levels)
        snapshot = BookSnapshot.from_levels(
            ts_ns, bids, asks, source="PAPER_VISIBLE_DEPTH"
        )
        fill = taker_fill(
            snapshot,
            order.side.upper(),
            order.qty,
            fee_bps=self.limits.taker_fee_bps,
            slippage_bps=self.limits.slippage_bps,
            source="PAPER_TAKER",
        )
        if fill.filled_qty <= 0 or fill.vwap is None:
            self.ledger.record_decision(
                self.session_id,
                event_index,
                ts_ns,
                "NO_FILL",
                fill.reason,
                order.reason,
            )
            return
        direction = 1.0 if order.side.upper() == "LONG" else -1.0
        self.cash_u -= direction * fill.filled_qty * fill.vwap
        self.cash_u -= fill.fee_quote
        self.position_qty += direction * fill.filled_qty
        self.ledger.record_fill(
            self.session_id,
            event_index,
            ts_ns,
            order.side.upper(),
            fill.filled_qty,
            fill.vwap,
            fill.fee_quote,
            self.cash_u,
            self.position_qty,
        )
        self.ledger.record_decision(
            self.session_id,
            event_index,
            ts_ns,
            "FILL",
            order.reason or "strategy_order",
            f"{order.side.upper()} {fill.filled_qty}@{fill.vwap}",
        )

    def run(
        self, diffs: Iterable[DiffDepth], *, max_events: int | None = None
    ) -> dict:
        processed = 0
        started_at = self.last_index
        for index, diff in enumerate(diffs):
            if max_events is not None and processed >= max_events:
                break
            try:
                self.book.apply_diff(
                    diff.U, diff.u, diff.pu, list(diff.bids), list(diff.asks)
                )
            except SequenceGap as exc:
                self.status = "DATA_INVALID"
                self.ledger.record_decision(
                    self.session_id,
                    index,
                    diff.E * 1_000_000,
                    "HALT",
                    "sequence_gap",
                    str(exc),
                )
                break
            if index <= self.last_index:
                # Silent book replay for resume: rebuild state without new
                # decisions or ledger rows.
                continue
            if self.kill_switch is not None and self.kill_switch.exists():
                self.status = "KILL_SWITCH"
                self.ledger.record_decision(
                    self.session_id, index, diff.E * 1_000_000, "HALT", "kill_switch", ""
                )
                break
            view = self.book.view()
            ts_ns = diff.E * 1_000_000
            self.last_index = index
            self.last_ts_ns = ts_ns
            mid = self._mid(view)
            day_key = ts_ns // DAY_NS
            if day_key != self.day_key:
                self.day_key = day_key
                self.day_start_equity_u = self.equity_u
            if mid is None:
                self.ledger.record_decision(
                    self.session_id, index, ts_ns, "SKIP", "empty_book", ""
                )
                processed += 1
                continue
            if view.state is not BookState.LIVE_VALID:
                self.ledger.record_decision(
                    self.session_id,
                    index,
                    ts_ns,
                    "SKIP",
                    f"book_{view.state.value.lower()}",
                    "",
                )
                processed += 1
                continue
            context = PaperContext(
                session_id=self.session_id,
                event_index=index,
                ts_ns=ts_ns,
                cash_u=self.cash_u,
                position_qty=self.position_qty,
                mid=mid,
                equity_u=self.cash_u + self.position_qty * mid,
                day_start_equity_u=self.day_start_equity_u,
            )
            orders = self.strategy.on_book(view, context)
            if not orders:
                self.ledger.record_decision(
                    self.session_id, index, ts_ns, "EVAL", "no_order", ""
                )
            for order in orders:
                self._execute(order, view, mid, index, ts_ns)
                self._mark(index, ts_ns, mid, persist=False)
                if (
                    self.equity_u - self.day_start_equity_u
                    <= -self.limits.max_daily_loss_u
                ):
                    self._halt(index, ts_ns, mid, "HALTED_DAILY_LOSS")
                    break
            processed += 1
            if self.mark_every and processed % self.mark_every == 0:
                self._mark(index, ts_ns, mid, persist=True)
                self._save(index, ts_ns)
            if self.status != "RUNNING":
                break
        if self.status == "RUNNING":
            view = self.book.view()
            mid = self._mid(view)
            if mid is not None and self.last_index >= 0:
                self._mark(self.last_index, self.last_ts_ns, mid, persist=True)
        self._save(self.last_index, self.last_ts_ns)
        counts = self.ledger.counts(self.session_id)
        return {
            "session_id": self.session_id,
            "symbol": self.symbol,
            "status": self.status,
            "started_from_index": started_at,
            "last_event_index": self.last_index,
            "processed_events": processed,
            "decisions": counts["decisions"],
            "fills": counts["fills"],
            "marks": counts["marks"],
            "cash_u": self.cash_u,
            "position_qty": self.position_qty,
            "equity_u": self.equity_u,
            "starting_equity_u": self.limits.starting_equity_u,
            "net_pnl_u": self.equity_u - self.limits.starting_equity_u,
        }
