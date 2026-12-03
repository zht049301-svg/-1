# LIQ-CASCADE-V1 Pre-registration

> 状态：`EXPLORATORY_DERIVED / OBSERVATION_ONLY`
> 日期：2026-12-04
> 边界：公共数据、无账户、无订单、无付费支出。

## 1. 研究问题

短时集中强平之后，是否存在可重复的 1m/5m/15m 价格或流动性变化，且该变化不是单纯由市场方向造成？

## 2. 数据

```text
Binance UM public !forceOrder@arr
1 秒快照，非完整逐笔强平账本
至少需要多个不重叠的 15m 窗口，不能只用一个 5m capture
```

## 3. 事件定义

```text
按 1s 分桶
total_notional >= 20,000 USDT
记录 count、buy/sell notional、imbalance、symbol_count、top_symbol_share
```

20,000 USDT 来自探索样本，不作为已证实阈值；下一批数据必须冻结使用。

## 4. 输出

```text
事件后 1m/5m/15m 的 close-to-close bps
事件后 1m/5m 的盘口/成交数据（若同一采集可用）
按 BUY/SELL、BTC/ETH/SOL/其他分层
```

基准入场必须是**事件前最后一根已完成 K 线**，不能用事件后收盘价当入场。

## 5. 切分

```text
Discovery: 前 60% 非重叠事件窗口
Confirmation: 后 40% 非重叠事件窗口
Embargo: 至少 15m
```

同一 1s 簇视为一个事件，不把同簇多 symbol 当独立样本。

## 6. Kill criteria

```text
确认段方向翻转
置信区间包含 0
收益无法覆盖 20bps 成本
样本数不足
强平快照漏报无法解释
```

## 7. 当前状态

```text
300s capture: 106 events, 29 symbols
exploratory top windows: 5
exploratory 5m BUY liquidation mean: +33.62bps (14 observations)
15m: unavailable at observation time
```

这些数字只用于生成假设，不是策略 PASS，也不是可执行净收益。
