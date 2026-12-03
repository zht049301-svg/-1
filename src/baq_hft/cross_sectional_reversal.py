"""Fixed-universe weekly cross-sectional reversal research."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class XSRevConfig:
    lookback_days: int = 7
    hold_days: int = 7
    notional_per_leg: float = 50.0
    capital_u: float = 100.0
    fee_bps_per_side: float = 5.0


def _max_drawdown(equity: list[float]) -> float:
    peak = equity[0]
    worst = 0.0
    for value in equity:
        peak = max(peak, value)
        worst = max(worst, peak - value)
    return worst


def align_panel(
    series: dict[str, list[tuple[int, float, float, float, float, float, int]]],
) -> tuple[list[int], dict[int, dict[str, tuple[float, ...]]]]:
    by_time: dict[int, dict[str, tuple[float, ...]]] = {}
    for symbol, rows in series.items():
        for row in rows:
            by_time.setdefault(row[0], {})[symbol] = row
    common = sorted(
        timestamp
        for timestamp, values in by_time.items()
        if set(values) == set(series)
    )
    return common, by_time


def run_xsrev(
    series: dict[str, list[tuple[int, float, float, float, float, float, int]]],
    *,
    config: XSRevConfig = XSRevConfig(),
) -> dict:
    common, by_time = align_panel(series)
    if len(common) <= config.lookback_days + config.hold_days + 2:
        raise ValueError("not enough aligned bars")
    symbols = sorted(series)
    trades = []
    for index in range(
        config.lookback_days,
        len(common) - config.hold_days - 1,
        config.hold_days,
    ):
        signal_time = common[index]
        entry_time = common[index + 1]
        exit_time = common[index + 1 + config.hold_days]
        momentum = {
            symbol: by_time[signal_time][symbol][4]
            / by_time[common[index - config.lookback_days]][symbol][4]
            - 1
            for symbol in symbols
        }
        long_symbol = min(momentum, key=momentum.get)
        short_symbol = max(momentum, key=momentum.get)
        if long_symbol == short_symbol:
            continue
        long_entry = by_time[entry_time][long_symbol][1]
        long_exit = by_time[exit_time][long_symbol][1]
        short_entry = by_time[entry_time][short_symbol][1]
        short_exit = by_time[exit_time][short_symbol][1]
        long_ret = long_exit / long_entry - 1
        short_ret = short_exit / short_entry - 1
        gross_u = config.notional_per_leg * (long_ret - short_ret)
        fees = config.notional_per_leg * config.fee_bps_per_side * 4 / 10_000
        net_u = gross_u - fees
        trades.append(
            {
                "signal_ms": signal_time,
                "entry_ms": entry_time,
                "exit_ms": exit_time,
                "long_symbol": long_symbol,
                "short_symbol": short_symbol,
                "long_momentum": momentum[long_symbol],
                "short_momentum": momentum[short_symbol],
                "gross_u": gross_u,
                "fees_u": fees,
                "net_u": net_u,
                "net_bps_on_capital": net_u / config.capital_u * 10_000,
            }
        )
    equity = [config.capital_u]
    for trade in trades:
        next_equity = equity[-1] + trade["net_u"]
        if next_equity <= 0:
            equity.append(0.0)
            break
        equity.append(next_equity)
    executed = trades[: max(0, len(equity) - 1)]
    wins = sum(trade["net_u"] > 0 for trade in executed)
    gross_profit = sum(max(trade["net_u"], 0) for trade in executed)
    gross_loss = -sum(min(trade["net_u"], 0) for trade in executed)
    return {
        "config": config.__dict__,
        "trades": trades,
        "metrics": {
            "trade_count": max(0, len(equity) - 1),
            "final_equity_u": equity[-1],
            "net_u": equity[-1] - config.capital_u,
            "win_rate": wins / len(executed) if executed else 0.0,
            "profit_factor": gross_profit / gross_loss if gross_loss > 0 else None,
            "max_drawdown_u": _max_drawdown(equity),
            "ruined": any(value <= 0 for value in equity),
            "avg_net_bps_on_capital": (
                sum(t["net_bps_on_capital"] for t in executed) / len(executed)
                if executed
                else 0.0
            ),
        },
    }


def split_xsrev(
    trades: list[dict],
    *,
    capital_u: float,
    train_end_ms: int,
    validation_end_ms: int,
) -> dict:
    def metrics(subset: list[dict]) -> dict:
        equity = [capital_u]
        for trade in subset:
            next_equity = equity[-1] + trade["net_u"]
            if next_equity <= 0:
                equity.append(0.0)
                break
            equity.append(next_equity)
        executed = subset[: max(0, len(equity) - 1)]
        wins = sum(trade["net_u"] > 0 for trade in executed)
        gp = sum(max(trade["net_u"], 0) for trade in executed)
        gl = -sum(min(trade["net_u"], 0) for trade in executed)
        return {
            "trade_count": max(0, len(equity) - 1),
            "net_u": equity[-1] - capital_u,
            "win_rate": wins / len(executed) if executed else 0.0,
            "profit_factor": gp / gl if gl > 0 else None,
            "max_drawdown_u": _max_drawdown(equity),
            "ruined": any(value <= 0 for value in equity),
        }

    return {
        "train": metrics([t for t in trades if t["entry_ms"] < train_end_ms]),
        "validation": metrics(
            [t for t in trades if train_end_ms <= t["entry_ms"] < validation_end_ms]
        ),
        "holdout": metrics([t for t in trades if t["entry_ms"] >= validation_end_ms]),
    }


def timestamp_ms(year: int) -> int:
    return int(datetime(year, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
