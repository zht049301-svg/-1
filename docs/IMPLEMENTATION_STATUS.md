# BAQ-HFT-LAB 实现状态

> 日期：2026-12-04
> 依据：`BAQ-HFT-LAB-DESIGN-V1.0.1` + 本项目实测
> 原则：未测就是 UNKNOWN，不以测试数量替代策略证据。

## P0–P8

| 阶段 | 状态 | 证据 |
|---|---|---|
| P0 隔离/事件/OBR/特征原语 | PASS | 独立 Git repo、`68` 测试、无 Key/账户/下单 |
| P1 公共 WS 采集 | PASS | `/public` + `/market` 双连接；60s 采集 195,819 条原始消息 |
| P2 Snapshot + Diff / DataValidity | PASS | `U/u/pu`、六状态、缺口 INVALID、重同步受控注入 |
| P3 Parquet + 确定性回放 | PASS | 同输入同 digest；`reports/g0_capture_60s.md`；`recover-store` 验证 |
| P3.5 成本预检 | PASS / 策略 NO-GO | 5/10/30/60s Taker CostCoverage 全部 FAIL |
| P4 H01–H09 | IMPLEMENTED | H01/H02/H04/H05/H06/H08/H09 + H03/H07 `NEW_PROPOSAL` 组合定义；1/5/10/30/60s 窗口 |
| P4 parity | PASS | `parity_60s_event/arrival`：streaming vs direct book/feature digest 相同 |
| P5 实验/统计 | PARTIAL | IC、Purged WF、Block Bootstrap、Reality Check、SPA-style、DSR（可选试验方差）、注册表结果记录；exact Hansen SPA 未实现 |
| P6 Taker 模拟 | PASS（研究） | 逐档 VWAP、固定延迟情景、部分成交、费用、50U 保证金、最小名义 |
| P7 压力测试 | PASS（假设） | spread/slippage/depth/latency/partial 六情景，全部标 `ASSUMED` |
| P7.5 Maker 探测 | INSUFFICIENT_EVIDENCE | 60s E3：364 往返、+20.54U，但路径买入持有 +173.1bps；不能称 Alpha |
| P8 本地 Paper | PASS（控制组） | 60s 前向 570 个决策、0 交易；研究动作未转为订单 |

## G0

```text
capture: data/capture_60s
overall: PASS
raw lines: 195,819
diff events: 578
trades: 35,452
G0-A PASS  raw JSONL + manifest SHA-256
G0-B PASS  LIVE_VALID, last_update_id=12325011889816
G0-C PASS  receive skew p99 ~1,944ms; local clock offset, not exchange latency
G0-D PASS  controlled disconnect/reconnect + resync injection
G0-E PASS  same replay digest
G0-F PASS  same feature digest, 570 vectors
```

注意：G0-D 是 `CONTROLLED_FAULT_INJECTION`，不是“真实交易所断线已观测”。

## 官方数据源

| 项 | 状态 |
|---|---|
| 普通 diff depth | VERIFIED |
| RPI diff depth WS + REST snapshot | VERIFIED / IMPLEMENTED |
| BTCUSDT filters | VERIFIED：tick 0.1 / minQty 0.001 / step 0.001 / minNotional 50 USDT |
| 独立 RPI 是否可重建 | VERIFIED，已 9 events 实测 |

## 策略裁决

```text
V1 Taker 5s/10s/30s/60s = NO-GO
原因：20bps 往返成本显著高于典型短窗口波动
当前 Paper = NO_TRADE 控制组
没有一个策略被标记为 PASS
60s latency-aware E1 sim: 50/100/250/500ms 全部净负 (-13.9 ~ -20.6bps)
60s E3 Maker probe: 364 rounds, +20.54U; path buy-hold +173.1bps; INSUFFICIENT
```

## 仍未证明

```text
长时间跨时段 1–10s 真实样本（当前 60s 路径，已明显长于冒烟但不足以研究）
真实网络断线而非受控注入
RPI 的独立 Alpha
Maker 队列校准和逆向选择
更长 horizon 的预注册实验
长期 Paper 的 30/100 笔证据
```
