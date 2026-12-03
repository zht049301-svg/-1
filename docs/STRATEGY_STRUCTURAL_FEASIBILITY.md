# Strategy Structural Feasibility

> 日期：2026-12-04
> 结论：`NO-GO / FREEZE`
> 范围：50–100U、Binance USDⓈ-M、本地公共数据、无真实账户

## 1. 成本恒等式

设：

```text
mu_h   = 事件后预期毛收益（bps）
sigma_h = 该 horizon 的波动（bps）
c      = 20.0194bps 往返成本
L      = 名义/资本
```

净期望：

```text
E[net_bps] = L * (mu_h - c)
```

官方 VIP0 的 taker 费率约 4bps、maker 约 2bps；项目默认 5bps 成本模型是保守值。
即使按 4bps taker + 5bps slippage 重算，5–60s CostCoverage 仍全 FAIL。

资本从 50U 增加到 100U，只会改变绝对 U 数，不会改变 `mu_h - c`。杠杆 L
只会放大正负期望和回撤，不会把负 Edge 变成正 Edge。

## 2. 盈亏平衡胜率

若一次交易的盈利和亏损幅度都是 X bps，成本为 c：

```text
E = p*X - (1-p)*X - c
p_break_even = 0.5 + c/(2X)
```

代入 c=20.0194bps：

| 单笔盈亏幅度 X | 盈亏平衡胜率 |
|---:|---:|
| 20bps | 100.0% |
| 30bps | 83.4% |
| 50bps | 70.0% |
| 100bps | 60.0% |

这意味着“20bps 止盈、20bps 止损”在成本后需要接近 100% 胜率，结构上不可行。

## 3. 各 horizon 的现实约束

已测 BTCUSDT 1m sigma = 8.5035bps（30 天）：

| horizon | 估算 sigma | 20bps / sigma |
|---:|---:|---:|
| 5s | 2.45bps | 8.16x |
| 10s | 3.47bps | 5.77x |
| 30s | 6.01bps | 3.33x |
| 60s | 8.50bps | 2.35x |

短 horizon 不是“参数没调好”，而是典型波动本身不足以覆盖成本。
更高频只会增加交易次数和成本暴露，不会自动产生可预测的 20bps 边缘。

## 4. 已测方向的结构性结果

| 方向 | 结果 | 解释 |
|---|---|---|
| Taker 5–60s | NO-GO | 20bps 成本墙，延迟后更差 |
| Maker E3 | 证据不足 | L2 无法恢复队列位置；单路径利润不可复现 |
| 100U carry | 不具吸引力 | 365d BTC/ETH 约 +1.7/+1.1U，SOL 为负 |
| TSMOM-1D | REJECTED | 2026 holdout 三品种全负，PF<1 |
| XSREV-7D | REJECTED/RUINED | 训练期触发破产，holdout 负 |
| OI/taker | NO_SIGNAL | 29d IC 低于 family-wise 阈值 |
| RPI 双盘口 | NOT_CONFIRMED | 两段独立 300s，IC 符号翻转 |
| 强平级联 | NO-GO | 60min 数据；成本后主要 horizon 为负，K 线部分限流 |

## 5. 为什么继续测同类参数没有信息价值

```text
继续调 5–60s 阈值 -> 仍在 20bps 成本线下
继续加杠杆      -> 放大负期望和破产风险
继续换 lookback -> 已有固定预注册 OOS 失败
继续换币种      -> 固定宇宙/选择偏差，未解决成本结构
继续做单路径回测 -> 路径收益不等于 Edge
```

只有新增**独立信息源或结构性成本改善**，才值得重新开研究：

```text
1. L3/MBO 或可校准的 Maker 队列数据
2. 更长时间、多市场状态的前向样本
3. maker rebate / 更低费率 / 更低延迟执行
4. 新且可 PIT 的独立数据（链上、期权、跨场所）
```

## 6. 最终决定

```text
在现有 50–100U、公共数据、20bps 成本、无 L3 队列的条件下：
策略方向 NO-GO
保留研究基础设施
不保留交易候选
不接真实账户/Key/Testnet/订单
```

继续研究必须先提出新的、可独立验证的信息集，而不是继续寻找一个能在历史曲线上赚钱的参数。
