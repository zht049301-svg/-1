# BAQ-HFT-LAB V1.0.1 — Development Audit

> 日期：2026-12-04
> 范围：P0–P8、G0-A..F、策略裁决、安全边界、可复现证据
> 结论：工程主线可交付；**策略裁决为 NO-GO**，不能进入真实交易。

## A. 隔离与边界

**PASS**

- 独立 repo：`E:\小新\BAQ-HFT-LAB`
- 独立 `.venv`、`data`、`reports`
- 原 BAQ：`E:\小新\baq_v1`，HEAD `663a958`；代码未改，仅按规则追加
  `MEMORY_ANCHOR.md` 台账；原策略仍为 NO-GO
- 无账户、无 Key、无 Testnet、无订单、无付费 API

## B. 数据与 G0

**PASS（受控故障注入）**

```text
capture: data/capture_60s
raw lines: 195,819
diff events: 578
trades: 35,452
G0-A..F: PASS
```

证据：

- `reports/g0_capture_60s.json`
- `reports/g0_capture_60s.md`
- `data/capture_60s/g0_resync_evidence.json`

限制：

```text
G0-D 为 CONTROLLED_FAULT_INJECTION，不是真实交易所断线观测。
G0-C 为本地接收 skew，不是交易所网络延迟。
```

## C. 执行模拟 P6/P7

**PASS（研究模式，非实盘）**

已实现：

- 可见深度逐档 VWAP
- `t+latency` 报价选择
- 固定 taker fee / slippage
- 部分成交比例
- Maker queue-ahead / trade-at-price
- 50U 保证金、5x 上限、minNotional=50
- ASSUMED / OBSERVED 标签

60s 路径的延迟感知 E1 结果：

| latency | net bps |
|---:|---:|
| 50ms | -20.57 |
| 100ms | -20.57 |
| 250ms | -17.44 |
| 500ms | -13.90 |

这不是策略收益；只是一次单路径执行诊断，说明延迟无法把成本墙变成正期望。

## D. 研究治理

**PARTIAL**

- 实验注册表 append-only，失败结果保留
- Purged Walk-Forward、Block Bootstrap、Reality Check、近似 DSR 已实现
- 15 项泄漏审计：10 covered / 1 protocol / 3 partial / 1 open
- 未闭合项：跨时段选择偏差，以及若干 `PARTIAL` 的状态/资金费/队列证据
- exact Hansen 2005 SPA 已实现（studentized + consistent/lower/upper recentering +
  stationary bootstrap + Politis-White 块长），IID 校准见 `reports/spa_calibration.md`；
  online feature daemon 仍未实现；DSR 已支持显式 trial variance，无 trial variance
  时仍标记为近似

因此不得把本项目的策略候选标成正式 PASS。

## E. 策略裁决

**NO-GO**

```text
TAKER-5-60S-V1 = NO-GO
TAKER-LATENCY-SIM-V1 = NO-GO
MAKER-QUEUE-V1 = INSUFFICIENT_EVIDENCE (60s probe run)
NO-TRADE-PAPER-V1 / 60S = CONTROL_ONLY PASS
CARRY-100U-V1 = NOT_ATTRACTIVE
TSMOM-1D-V1 = REJECTED
XSREV-7D-V1 = REJECTED / RUINED
OI-FLOW-29D-V1 = NO_SIGNAL
RPI-DUAL-BOOK-V1 = NOT_CONFIRMED
LIQ-CASCADE-V1 = NO-GO / INSUFFICIENT_EVENT_ALIGNMENT
```

核心原因：

```text
20bps 往返成本 + 极短窗口波动不足
60s latency-aware E1 亦全部为负
Maker 60s E3 探测有 364 个往返、+20.54U，但同一路径买入持有约
+173.1bps 且入场重叠；没有队列证据，不得用 E3 包装为通过。
```

## F. Paper

**PASS（控制组）**

```text
60s 前向 Paper: 570 个决策, 0 交易
报文字段: no account, no key, no Testnet, no order, no fill
```

证据：`reports/forward_paper_60s.json`

## G. 安全与可复现性

**PASS with caveats**

- `git diff --check`、ruff、compileall、pytest：全绿
- 108 测试（当前 108）
- 无 Key/账户/下单路径
- 报告包含 SHA-256、replay digest、feature digest
- 采集数据被 `.gitignore` 排除；报告中的哈希用于定位本地 capture，不能脱离本地数据独立重建

## H. 未完成 / 不得声称

```text
实盘、Testnet、真实资金：NO-GO
策略 PASS：0
Maker 队列校准：NOT_RUN
真实断线观测：NOT_OBSERVED
长时间跨时段 1–10s 样本：NOT_ENOUGH
SPA：PASS（IID 校准）；DSR：PARTIAL（trial variance 可选）
泄漏审计：1 项 OPEN
```

## 最终裁决

```text
ENGINEERING: PASS_WITH_LIMITS
RPI: VERIFIED_AND_IMPLEMENTED
DATA_G0: PASS_CONTROLLED
PAPER: NO_TRADE_CONTROL_PASS
STRATEGY: NO-GO
LIVE: NOT_AUTHORIZED
```

本项目到此**结束在研究与模拟边界内**，不自动进入真实交易。
