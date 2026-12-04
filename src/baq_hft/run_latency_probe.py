"""CLI: measure public-endpoint RTT and clock offset (no key, no orders)."""

from __future__ import annotations

import argparse
import json
import urllib.error
from datetime import datetime
from pathlib import Path

from baq_hft.latency import FAPI_TIME_URL, run_probe


def report_markdown(result: dict, *, generated_at: str) -> str:
    if result.get("status") != "OK":
        return "\n".join(
            [
                "# 公共端点延迟实测（未取得样本）",
                "",
                f"> 生成时间：{generated_at}（本地时钟）",
                f"> 端点：`{result.get('endpoint', FAPI_TIME_URL)}`",
                f"> 状态：`{result.get('status')}`",
                f"> 详情：{result.get('detail', '')}",
                "",
                "## 结论",
                "",
                "- 本机出口未能从该公共端点取得时间戳样本，因此没有 RTT 数据可报告。",
                "- 不重试轰炸、不伪造数值；R-030 保持部分未闭合。",
                "- 换网络/换时段后可重新运行 `python -m baq_hft.run_latency_probe`。",
                "",
            ]
        )
    rtt = result["rtt_ms"]
    offset = result["clock_offset_ms"]
    return "\n".join(
        [
            "# 公共端点延迟实测",
            "",
            f"> 生成时间：{generated_at}（本地时钟）",
            f"> 端点：`{result['endpoint']}`，样本数：{result['samples']}",
            "> 性质：只读公共接口，无 Key、无账户、无订单。",
            "",
            "## 客户端到边缘 RTT（毫秒）",
            "",
            "| 统计量 | 值 |",
            "|---|---:|",
            f"| min | {rtt['min']:.2f} |",
            f"| p50 | {rtt['p50']:.2f} |",
            f"| p90 | {rtt['p90']:.2f} |",
            f"| p99 | {rtt['p99']:.2f} |",
            f"| max | {rtt['max']:.2f} |",
            f"| mean | {rtt['mean']:.2f} |",
            "",
            "## 本机时钟偏移估计（毫秒，正数表示本机慢于服务器）",
            "",
            f"- |offset| p50：{offset['p50']:.2f}",
            f"- 有符号范围：{offset['min_signed']:.2f} ~ {offset['max_signed']:.2f}",
            "",
            "## 测量边界",
            "",
            "- 这是 HTTPS 请求的客户端↔边缘 RTT，包含 TLS/HTTP 开销与本地调度噪声。",
            "- 交易所内部撮合延迟、订单确认延迟、私有 WS 延迟均为 `UNKNOWN`；",
            "  没有订单路径就无法测量，不能把本表当作执行延迟承诺。",
            "- 结果受当前网络、运营商、时段影响，单次样本不代表长期分布。",
            "",
        ]
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=30)
    parser.add_argument("--interval", type=float, default=0.25)
    parser.add_argument(
        "--output", type=Path, default=Path("reports/latency_probe.json")
    )
    args = parser.parse_args(argv)
    try:
        result = run_probe(args.samples, args.interval)
        result["status"] = "OK"
    except urllib.error.HTTPError as exc:
        result = {
            "endpoint": FAPI_TIME_URL,
            "samples": 0,
            "status": f"HTTP_{exc.code}",
            "detail": f"{exc.reason}（场馆侧拒绝，未重试）",
        }
    except OSError as exc:
        result = {
            "endpoint": FAPI_TIME_URL,
            "samples": 0,
            "status": "NETWORK_ERROR",
            "detail": str(exc),
        }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    markdown = args.output.with_suffix(".md")
    markdown.write_text(
        report_markdown(result, generated_at=datetime.now().isoformat(timespec="seconds")),
        encoding="utf-8",
    )
    if result.get("status") == "OK":
        print(
            f"rtt_ms p50={result['rtt_ms']['p50']:.2f} p99={result['rtt_ms']['p99']:.2f} "
            f"-> {markdown}"
        )
    else:
        print(f"status={result['status']} -> {markdown}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
