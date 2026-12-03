# Multi-Direction Research Closure

> 日期：2026-12-04
> 性质：研究管线收口，不是盈利证明
> 结论：`NO_CANDIDATE / NO_LIVE`

## 已完成的方向

| 方向 | 主要证据 | 最终状态 |
|---|---|---|
| Taker 5–60s | 20bps 成本墙、E1 延迟模拟全负 | `NO-GO` |
| Maker queue | 60s E3 探测；路径买入持有 +173bps | `INSUFFICIENT_EVIDENCE` |
| 100U carry | 365d BTC +1.70U、ETH +1.09U、SOL -0.09U | `NOT_ATTRACTIVE` |
| TSMOM-1D | 2026 holdout 三品种全负、PF<1、DD>5U | `REJECTED` |
| XSREV-7D | 训练期 3 笔破产、holdout 负 | `REJECTED / RUINED` |
| OI/taker | 29d max abs IC < family-wise 0.1205 | `NO_SIGNAL` |
| RPI dual-book | 两段独立 300s，IC 不复现、5s/30s 符号翻转 | `NOT_CONFIRMED` |
| 强平级联 | 300s 106 events；5m BUY +33.62bps exploratory | `EXPLORATORY` |

## 已有外部对标

- Binance UM Diff/RPI/Liquidation 官方 WS 与 REST；
- Binance Vision 许可与非商业边界；
- White Reality Check、Hansen SPA、DSR 论文；
- BIS crypto carry、Perpetual Futures、crypto momentum/reversal、order-flow 研究；
- 开源框架的 GPL/LGPL/AGPL/Commons Clause 许可边界。

详见 `docs/STRATEGY_IDEA_REGISTER_2026-12-04.md` 与
`docs/EXTERNAL_BENCHMARK_2026-12-04.md`。

## 保留的候选

```text
策略候选：0
Paper 可交易候选：0
Live 候选：0
```

这不是“研究失败”，而是没有把弱 IC、单一路径、单次回测或杠杆收益包装成 PASS。

## 唯一未闭合的数据事项

```text
多小时、不重叠的 UM 强平事件样本
```

它需要未来时间采集，当前 300s 样本不足以做策略裁决。

## 总边界

```text
无真实账户
无 API Key
无 Testnet 下单
无真实订单
无付费数据
```

研究管线到此结束；后续只有在出现新独立数据或新的预注册假设时，才重新开启。
