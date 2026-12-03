# Strategy Idea Register — 2026-12-04

> 目标：扩大研究方向，但每个方向先过数据、成本、执行、样本外证据四道门。
> 边界：公共数据、无 Key、无订单、无 Testnet、无付费源。

## 1. 研究筛选标准

| 门 | 要求 |
|---|---|
| 数据 | 官方公开、可复查、可保存哈希；没有就标 `BLOCKED` |
| 成本 | 50/100U 下可计算手续费、滑点、资金费、最小名义 |
| 执行 | 不把 L2 当 L3；不把 touch 当成交；Maker 必须标队列风险 |
| 证据 | 预注册、样本外、Purged WF、多重检验；单路径不升级 |

## 2. 方向矩阵

| 方向 | 数据 | 成本/执行 | 外部证据 | 本地前置结论 | 优先级 |
|---|---|---|---|---|---|
| 强平级联事件 | Binance 公共 `!forceOrder@arr`；无历史回补 | UM 过滤后事件频率、冲击、延迟未定 | 多篇研究强调 cascade 非线性、流动性反馈 | 300s 106 条；600s UM 240/CM 2，仍不足 | **P0：继续 3 段 60 分钟前向采集 + 事件后收益研究** |
| 资金费/基差 carry | 官方 fundingRate + klines；可下载 | 双腿、手续费、基差、保证金 | BIS、Fundamentals of Perpetual Futures | 新复现 365d：BTC/ETH 约 +1.7/+1.1U，SOL -0.09U；不具吸引力 | **CLOSED：100U NO-GO** |
| 长周期时序动量 | 官方 klines；免费 | 低频、换手低，成本可控 | 文献支持但状态依赖 | TSMOM-1D-V1：holdout 全负、PF<1、DD 远超 5U | **CLOSED：REJECTED** |
| 横截面短反转 | 官方 klines；免费 | 多币、换手、最小名义 | 文献有 1d/周级反转证据，含选择偏差 | XSREV-7D-V1：固定 6 币、holdout 负、全期破产 | **CLOSED：REJECTED/RUINED** |
| OI + taker flow | Binance Vision metrics；免费 | 5m/1h 级别，成本中等 | 有微观结构证据但弱 | 29d 三币 max abs IC < 0.1205 多重检验线，NO_SIGNAL | **CLOSED：NO_SIGNAL（29d）** |
| RPI/OFI 微观 | 已有同步 normal+RPI 60s/300s book | 1–60s，20bps 成本墙 | OFI 短期预测有文献；RPI 研究较少 | 两段独立 300s：IC 不复现，5s/30s mid 符号翻转 | **CLOSED：NOT_CONFIRMED** |
| Maker 队列 | 只有 L2，缺 queue position | E3 不可作通过；逆向选择 | 公开 LOB 模拟强调队列竞速 | 60s Maker probe 路径 +173bps，不能称 Alpha | P4：需要 L3/成交校准 |
| 新闻/情绪 | 需付费或不可 PIT | 延迟、污染、许可 | 不满足公共可复查 | 不采用 | HOLD |

## 3. 首个新实验：LIQ-CASCADE-V1

### 假设

```text
短时集中强平（高 notional + 高同向占比 + 多币联动）
之后存在可重复的波动/流动性状态变化；
但不是“看到 SELL 强平就反手做多”的简单规则。
```

### 数据

```text
官方公共流：!forceOrder@arr
采样：前向 5–30 分钟，逐步扩到多小时
字段：symbol, side, qty, avg_price, trade_time, E
```

### 先做观察，不做交易

```text
1s/10s/60s 窗口的强平笔数、名义额、买卖失衡、symbol 数
每个事件后的 mid/return/volatility/spread 变化
分 BTC、ETH、SOL 与全市场
```

### Kill criteria

```text
事件后方向不稳定
换市场/换时段符号翻转
冲击无法覆盖 20bps 成本
样本不足或强平流漏报无法解释
```

已写：`docs/PREREGISTRATION_LIQ_CASCADE_V1.md`

## 4. 第二实验：FUND-CARRY-100U

只做 100U 级别的资金费/基差复现：

```text
现货多头 + 永续空头，或反向
按 8h funding events 结算
计双边手续费、基差、保证金、最小名义
比较 30d/90d 净收益、回撤、资金占用
```

旧 BAQ 对 50U 的结论是收益过小，本实验只回答 100U 是否改变量级，不直接升级策略。

## 5. 第三实验：低频时序/横截面

只允许：

```text
预注册 1 个动量 + 1 个反转
时间切分 2021–2023 train、2024–2025 validation、2026 holdout
Purged/Embargo
全试验记录，不保留最佳参数
```

禁止：

```text
把旧 BAQ 的 30/15 参数拿回来继续扫
用全样本挑币
用不同资本/不同杠杆硬比收益率
```

## 6. 外部参考

- Binance USDⓈ-M Liquidation Streams: <https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/ws-streams/market>
- Binance Vision terms (CC BY-NC-SA 4.0): <https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf>
- BIS crypto carry: <https://www.bis.org/publ/work1087.pdf>
- Fundamentals of Perpetual Futures: <https://arxiv.org/html/2212.06888v7>
- Crypto time-series/cross-sectional momentum and reversal:
  - <https://link.springer.com/article/10.1007/s42521-023-00085-x>
  - <https://era.ed.ac.uk/bitstream/handle/1842/43608/Luo2025.pdf?sequence=1&isAllowed=y>
- Order flow / VPIN:
  - <https://www.sciencedirect.com/science/article/pii/S0275531925004192>

### 开源实现与许可边界

| 项目 | 许可 | 可借 | 不借 |
|---|---|---|---|
| Binance connectors / public data | MIT | 官方字段、校验、下载方式 | 不把示例策略当 Alpha |
| ccxt | MIT | 多交易所公共接口抽象 | 不在本项目引入私有交易路径 |
| freqtrade | GPL-3.0 | 工程结构思想 | 不复制代码；不接 live |
| nautilus_trader | LGPL-3.0 | 事件驱动/状态机设计 | 不复制受限代码；不接账户 |
| vectorbt 社区版 | Apache-2.0 + Commons Clause | 研究思路 | Commons Clause/付费边界不适合直接集成 |
| backtesting.py | AGPL-3.0 | 只读研究参考 | 不复制到本项目 |

## 7. 当前决定

```text
不继续优化 5–60s Taker
不把 10x 当策略
不把 60s Maker 路径收益当 Edge
先补强平前向样本；再决定是否做事件策略
```
