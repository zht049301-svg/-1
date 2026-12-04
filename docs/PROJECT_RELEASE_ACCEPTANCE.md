# BAQ-HFT-LAB Project Release Acceptance

> 日期：2026-12-04
> 版本：`1.0.0`
> 发布级别：`ENGINEERING_RELEASE_WITH_LIMITS`
> 策略级别：`NO-GO`

## 1. 交付检查

| 项 | 结果 | 证据 |
|---|---|---|
| 独立仓库 | PASS | `E:\小新\BAQ-HFT-LAB` |
| 公共 WS/OBR/回放 | PASS | P0–P4 reports |
| G0-A..F | PASS_CONTROLLED | `reports/g0_capture_60s.md` |
| H01–H09 | IMPLEMENTED | `src/baq_hft/features.py` |
| 实验注册 | PASS | `reports/experiments.jsonl` |
| Taker/Maker/压力 | PASS_RESEARCH | `reports/cost_precheck*.json`、`stress_*.json` |
| Paper 控制 | PASS_CONTROL | `reports/forward_paper_60s.json` |
| 多方向研究 | CLOSED_NO_CANDIDATE | `docs/MULTI_DIRECTION_RESEARCH_CLOSURE.md` |
| 强平最终裁决 | NO-GO | `docs/LIQ_CASCADE_V1_VERDICT.md` |
| 统计收口 | PASS | `hansen_spa_exact` + `reports/spa_calibration.md`（拒真率 4.5%–8.0%） |
| Paper 运行时 | PASS_CONTROL | `docs/PAPER_RUNTIME.md`；578 事件、对账一致、断点续跑 0 重复 |
| 延迟探针 | TOOL_READY | 本机出口 HTTP 418，无样本；`reports/latency_probe.md` |
| 安全边界 | PASS | 无账户/Key/Testnet/订单/付费数据 |

## 2. 质量结果

```text
tests: 108 passed
ruff: 0
experiment records: 29
RTM: 36 implemented/documented, 3 declared partial
```

## 3. 仍为 PARTIAL/OPEN

```text
R-019 跨时段选择偏差仍 OPEN；另有 3 项泄漏证据为 PARTIAL
R-021 exact Hansen 2005 SPA 已实现并通过 IID 校准；不覆盖厚尾/波动聚集
R-028 真实 L3/容量仍未测；本地 CPU/RSS/long-run/双连接已测
R-030 交易 RTT 探针已就绪，但本机出口 418 无样本；交易所内部/订单确认延迟仍 UNKNOWN
```

这些限制不能通过文档改写消失，发布保持 `WITH_LIMITS`。

## 4. 策略候选

```text
TAKER 5–60s: NO-GO
MAKER E3: INSUFFICIENT_EVIDENCE
CARRY 100U: NOT_ATTRACTIVE
TSMOM-1D: REJECTED
XSREV-7D: REJECTED / RUINED
OI/taker: NO_SIGNAL
RPI: NOT_CONFIRMED
强平: NO-GO / alignment incomplete
保留候选: 0
```

Paper 运行时是**执行/审计基础设施**，不是策略证据；`demo-one-trade` 仅用于验证
成交、费用、账本与对账链路，明确标记 `DEMO_ONLY`。

## 5. 发布边界

```text
不接真实账户
不读取/保存 Key
不启动 Testnet 下单
不发送真实订单
不产生付费行情支出
```

## 最终结论

```text
ENGINEERING: PASS_WITH_LIMITS
DATA: G0 PASS_CONTROLLED
STRATEGY: NO-GO
TRADING: NOT_AUTHORIZED
```
