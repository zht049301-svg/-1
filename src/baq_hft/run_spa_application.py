"""Apply exact Hansen SPA to a recorded experiment's daily returns.

Post-hoc multiple-testing check only: it can reject a family of strategies,
it cannot rescue one or convert a failed experiment into a candidate.
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from baq_hft.validation import hansen_spa_exact


def daily_returns(trades: list[dict], field: str = "net_u") -> dict[str, float]:
    """Aggregate per-trade PnL into UTC exit-date buckets."""
    buckets: dict[str, float] = {}
    for trade in trades:
        day = datetime.fromtimestamp(trade["exit_ms"] / 1000, UTC).date().isoformat()
        buckets[day] = buckets.get(day, 0.0) + float(trade[field])
    return buckets


def aligned_matrix(
    results: list[dict],
    field: str = "net_u",
    *,
    since: str | None = None,
    until: str | None = None,
) -> tuple[list[str], list[str], list[list[float]]]:
    series = {
        item["symbol"]: daily_returns(item["trades"], field) for item in results
    }
    if since is not None or until is not None:
        series = {
            symbol: {
                day: value
                for day, value in values.items()
                if (since is None or day >= since) and (until is None or day <= until)
            }
            for symbol, values in series.items()
        }
    common = sorted(set.intersection(*(set(values) for values in series.values())))
    symbols = list(series)
    matrix = [[series[symbol][day] for day in common] for symbol in symbols]
    return symbols, common, matrix


def report_markdown(payload: dict) -> str:
    result = payload["spa"]
    lines = [
        "# exact Hansen SPA：TSMOM-1D 家族复核",
        "",
        "> 性质：`POST_HOC_MULTIPLE_TESTING_CHECK`；只用于否决，不用于救活策略。",
        f"> 数据：`{payload['source']}`，按 UTC 平仓日对齐。",
        f"> 策略数 K={payload['strategies']}，共同交易日 T={payload['observations']}。",
        "",
        "| 指标 | 值 |",
        "|---|---:|",
        f"| SPA 统计量 | {result['statistic']:.3f} |",
        f"| p (consistent) | {result['p_value']:.4f} |",
        f"| p (lower) | {result['p_value_lower']:.4f} |",
        f"| p (upper) | {result['p_value_upper']:.4f} |",
        f"| 期望块长 | {result['expected_block_length']:.2f} |",
        f"| 有效策略数 | {result['valid_strategies']} |",
        "",
        "## 裁决",
        "",
    ]
    if result["pass"]:
        lines.append(
            "- 结果在 5% 水平拒绝“全体不优于 0”，但这只是单次 post-hoc 检验，"
            "不能覆盖此前的样本外、回撤与成本结论；不构成候选。"
        )
    else:
        lines.append("- 未能在 5% 水平拒绝原假设：没有证据表明家族中存在超额收益。")
    lines += [
        "",
        "## 边界",
        "",
        "- 这是已关闭实验的事后多重检验，不是新预注册实验。",
        "- 不含资金费、滑点变化与容量；不能替代执行级证据。",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="reports/tsmom_1d_v1.json")
    parser.add_argument("--iterations", type=int, default=2000)
    parser.add_argument("--output", default="reports/spa_tsmom_1d.json")
    parser.add_argument("--since", default=None, help="inclusive YYYY-MM-DD")
    parser.add_argument("--until", default=None, help="inclusive YYYY-MM-DD")
    args = parser.parse_args(argv)
    payload = json.loads(Path(args.source).read_text(encoding="utf-8"))
    symbols, days, matrix = aligned_matrix(
        payload["results"], since=args.since, until=args.until
    )
    result = hansen_spa_exact(matrix, iterations=args.iterations, seed=20261204)
    record = {
        "source": args.source,
        "symbols": symbols,
        "strategies": len(symbols),
        "observations": len(days),
        "first_day": days[0] if days else None,
        "last_day": days[-1] if days else None,
        "spa": result,
        "kind": "POST_HOC_MULTIPLE_TESTING_CHECK",
        "window": {"since": args.since, "until": args.until},
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    markdown = output.with_suffix(".md")
    markdown.write_text(report_markdown(record), encoding="utf-8")
    print(
        f"K={len(symbols)} T={len(days)} p={result['p_value']:.4f} "
        f"stat={result['statistic']:.2f} -> {markdown}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
