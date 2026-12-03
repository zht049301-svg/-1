# Liquidation Data Spec

> 状态：`VERIFIED_STREAM / OBSERVATION_ONLY`
> 日期：2026-12-04

## 官方流

```text
WS: wss://fstream.binance.com/market/stream?streams=!forceOrder@arr
Stream: !forceOrder@arr
Speed: 1000ms snapshot
```

官方说明：每个 symbol 在 1000ms 内最多推送一条最近强平订单；没有强平则不推送。
这是一条**快照流**，不是完整逐笔强平账本，不能假设事件之间没有遗漏。

实际采集还发现：`!forceOrder@arr` 会合并 UM 与 CM；UM 的 `st=1`，
CM 的 `st=2`，且 `st` 可能出现在 `payload.o.st`。本项目只把 UM 写入正式
分析集，CM 明确跳过并计入 `cm_skipped`。

## 字段

```text
e forceOrder, E event time
o.s symbol, o.S side, o.o order type, o.f time-in-force
o.q original qty, o.p price, o.ap average price
o.X status, o.l last filled qty, o.z accumulated qty
o.T trade time
ps pair symbol, st 1=UM / 2=CM
```

## 本地实现

- `events.parse_liquidation`
- `ParquetEventStore.write_liquidations/read_liquidations`
- `run_capture_liquidations`
- `liquidation.aggregate_liquidations`
- `run_liquidation_paper`

## 2026-12-04 冒烟

```text
60 seconds
raw events: 4
liquidation events: 4
sides: buy 499.27161U / sell 972.7949448U
Paper: OBSERVATION_ONLY, 0 trades
```

证据：`data/liquidations_60s/`、`reports/liquidation_paper.json`

## 300 秒扩展观察

```text
raw events: 106
normalized events: 106
quality: PASS
symbols: 29
windows: 69
total liquidations: 474,086.36U
largest 1s window: 119,965.25U
Paper: OBSERVATION_ONLY, 0 trades
```

证据：`data/liquidations_300s/`、`reports/liquidation_quality_300s.json`、
`reports/liquidation_paper_300s.json`

## 600 秒 UM 会话

```text
raw events: 242
UM events: 240
CM skipped: 2
quality: PASS
Paper: OBSERVATION_ONLY, 0 trades
```

证据：`data/liq_session_1/`、`reports/liq_session_1_quality.json`

两段预览（session_1 + session_2）：

```text
2 个非重叠窗口
BUY 1m gross +21.97bps；扣 20bps 后 +1.97bps
BUY 5m/15m 为负
状态：INCOMPLETE，不晋级
```

证据：`reports/liq_multisession_1_2.json`、
`docs/LIQ_MULTISESSION_PRELIMINARY.md`

三段预览（session_1..3）：

```text
3 个非重叠窗口，3 个 symbol-window
1m gross +13.43bps，20bps 后 -6.57bps
5m gross +4.00bps，20bps 后 -16.00bps
15m gross -50.10bps（2 样本）
状态：INSUFFICIENT_CAPTURE_DURATION / NO_CANDIDATE
```

证据：`reports/liq_multisession_1_3.json`、
`docs/LIQ_MULTISESSION_3S_PRELIMINARY.md`

## 边界

```text
不能把 4 条事件用于策略结论
不能把强平方向直接当反手信号
不能用 1s 快照声称完整覆盖所有强平
不能接账户/下单/Live
下一步必须做多小时/多市场前向采集，再做预注册事件研究
```

## 事件研究

`run_liquidation_event_study` 取事件前 5 分钟和事件后最多 20 分钟的 1m K 线。
入场基准固定为事件前最后一根已完成 K 线收盘，避免用事件后收盘价造成前视。

```text
300s 探索：5 个重叠窗口、16 个 symbol-window
BUY 强平 5m：14 个观察，均值 +33.62bps，正比例 92.9%
SELL 强平样本过少
15m：采集时尚未成熟
状态：EXPLORATORY / OBSERVATION_ONLY
```

规则已写入 `docs/PREREGISTRATION_LIQ_CASCADE_V1.md`；下一批数据才算确认。
