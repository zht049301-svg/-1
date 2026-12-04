# Paper 运行时（P15）

> 日期：2026-12-04
> 模块：`src/baq_hft/paper_runtime.py`、`src/baq_hft/run_paper_session.py`
> 性质：执行/审计基础设施，**不是策略证据**

## 1. 能力

```text
策略无关：策略只需实现 on_book(view, context) -> Sequence[PaperOrder]
撮合：execution.taker_fill 逐档 VWAP + 手续费 + 滑点假设
账本：SQLite（sessions / decisions / fills / equity）
风控：单笔名义、持仓名义、日亏熔断、state/HALT kill switch
恢复：按 last_event_index 静默重放订单簿，不重复决策
对账：从 fills 重算 cash/position/equity，与账面比较
确定性：同快照、同事件序、同策略 → 同账本
```

## 2. 会计口径

```text
equity = cash + position_qty * mid
BUY : cash -= qty * vwap + fee
SELL: cash += qty * vwap - fee
```

这是“现金 + 有符号持仓盯市”口径，不建模保证金、强平、资金费与借币利息。
用于研究账本一致性，不等价于交易所账户权益。

## 3. 真实采集回放结果

数据：`data/capture_60s`，BTCUSDT，578 条 diff，快照 `lastUpdateId` 与首条 diff 对接。

| 会话 | 策略 | 事件 | 决策 | 成交 | 期末权益 | 对账 |
|---|---|---:|---:|---:|---:|---|
| `demo-no-trade` | `no-trade` | 578 | 578 EVAL | 0 | 100.0000 U | cash/position/equity 全部一致 |
| `demo-one-trade` | `DEMO_ONLY` | 578 | 578 | 2 | 99.9254 U | 全部一致 |

`demo-one-trade`：0.0005 BTC，约 26U 名义，买入后 50 个事件卖出；
手续费合计 `0.0206797 U`，净 `-0.0745793 U`。该数字只验证撮合与账本链路，
**不是策略收益**。

断点续跑：同一会话再次运行，`processed_events=0`，决策数保持 578，
成交保持 2，说明检查点与静默重放生效。

复现：

```powershell
.\.venv\Scripts\python.exe -m baq_hft.run_paper_session `
  --strategy no-trade --session demo-no-trade --db state/paper_runtime.sqlite3

.\.venv\Scripts\python.exe -m baq_hft.run_paper_session `
  --strategy demo-one-trade --qty 0.0005 --hold-events 50 `
  --session demo-one-trade --db state/paper_runtime.sqlite3

.\.venv\Scripts\python.exe -m baq_hft.run_paper_session `
  --session demo-one-trade --db state/paper_runtime.sqlite3 --reconcile-only
```

## 4. 明确不做

```text
不做交易所私有连接、不读 Key、不下真实订单
不建模队列位置（可见深度之外不可见）
不建模资金费/保证金/强平
不把 DEMO_ONLY 策略当候选策略
```

## 5. 与阶段门的关系

Paper 运行时通过只说明“账本、风控、恢复、对账”可用；
策略仍为 `NO-GO`，`MST_PASS=0`，Live 仍关闭。
