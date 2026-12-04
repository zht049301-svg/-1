# Stage Gate Matrix

> 每个阶段对应可执行测试/证据。`PASS` 只描述该阶段交付，不描述策略盈利能力。

| 阶段 | 门 | 证据 | 状态 |
|---|---|---|---|
| P0 | 隔离/单元测试 | `pytest` 108 passed; no key/account/order module | PASS |
| P1 | G0-A | 195,819 raw lines; depth/bookTicker/aggTrade counts match normalized | PASS |
| P2 | G0-B/G0-D | 578 diffs; `LIVE_VALID`; controlled reconnect/resync | PASS_CONTROLLED |
| P3 | G0-E + recovery | replay digest repeat equality; 570 live feature vectors; recover-store | PASS |
| P3.5 | cost precheck | 5/10/30/60s CostCoverage < 1 | NO-GO |
| P4 | G0-F + parity | feature digest repeat equality; streaming/direct parity | PASS |
| P5 | experiment protocol | registry, purge/embargo, bootstrap, RC, DSR(optional trial variance), exact Hansen SPA + IID calibration | PASS |
| P6 | E1 execution | t+latency depth-walk; 50/100/250/500ms all negative | NO-GO_FOR_TAKER |
| P7 | E2 stress | 6 ASSUMED scenarios + 50U account check | PASS_ASSUMPTION |
| P7.5 | E3 Maker probe | 60s queue probe; +20.54U vs +173.1bps path baseline | INSUFFICIENT_EVIDENCE |
| P8 | E4 Paper control | 570 decisions, 0 trades, zero order path | PASS_CONTROL |
| P9 | liquidation observation | 300s `!forceOrder@arr`, 106 events; 5m exploratory study, post-selection warning | EXPLORATORY |
| P15 | paper runtime | SQLite ledger, risk gates, kill switch, resume, reconciliation; 578 events, 2-fill demo reconciled | PASS_CONTROL |
| P15 | latency probe | public time endpoint; local egress HTTP 418, no sample; exchange-internal latency UNKNOWN | TOOL_READY |
| 最终 | strategy | Taker NO-GO; Maker not run; no strategy PASS | NO-GO |

## Hard boundaries

```text
No real account
No API key
No Testnet order
No live order
No paid data
```
