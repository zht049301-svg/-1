# External Evidence Update

> 日期：2026-12-04
> 目的：核对全网公开资料是否足以改变当前 `NO-GO` 结论
> 边界：官方公开资料、论文、开源仓库；无账户/Key/订单/付费数据

## 官方费率与合约规则

VIP0 USDⓈ-M Futures 当前公开费率约为：

```text
maker: 0.02% = 2bps
taker: 0.04% = 4bps
BTCUSDT min notional: 50 USDT
```

来源：

- [Binance Futures fee page](https://www.binance.com/en/fee/futureFee)
- [Binance Futures fee structure](https://www.binance.com/en/support/faq/detail/360033544231)
- [BTCUSDT/BTCUSDC min notional 50](https://www.binance.com/en/support/announcement/detail/10999fd17dc045de801c0c78ab29e6fc)

费率会随 VIP、活动和账户类型变化；研究不能假设比 VIP0 更好的费率。

## 按官方 VIP0 费率重算

之前使用 5bps fee + 5bps slippage 的保守模型。改为：

```text
4bps taker fee + 5bps slippage per side
往返成本 18.0194bps
```

结果仍全部 FAIL：

| window | CostCoverage |
|---:|---:|
| 5s | 0.1362 |
| 10s | 0.1927 |
| 30s | 0.3337 |
| 60s | 0.4719 |

证据：`reports/cost_precheck_vip0.json`

## 这会改变策略结论吗

不会：

```text
降低 1bps 费率不能弥补短窗口 2.45–8.50bps 的典型波动
Maker 只有 2bps/边，但需要队列位置、逆向选择和部分成交校准
L3 数据不足，Maker 仍不能做正式 PASS
50U min notional 不改变短周期成本比例
```

## 其他外部对标结论

| 来源 | 结论 |
|---|---|
| BIS crypto carry | carry 有风险溢价，但 50–100U 的绝对收益很小 |
| Perpetual Futures 论文 | funding 机制和 basis 不是无风险套利 |
| Crypto momentum/reversal 论文 | 结果依赖样本和状态，项目 OOS 已否决固定规则 |
| OFI/VPIN 研究 | 有短期预测证据，但成本/延迟下不能直接交易 |
| Binance liquidation stream | 1s 快照，不是完整逐笔账本；项目多段样本成本后为负 |
| RPI 官方流 | 500ms 独立盘口；项目两段样本 IC 未复现 |
| 开源许可 | freqtrade GPL、nautilus LGPL、backtesting.py AGPL、vectorbt Commons Clause；只借设计不复制 |

## 最终结论

```text
官方费率更有利 1bps，但不足以推翻成本墙
当前仍无策略候选
唯一值得继续的是新 L3/队列数据或新的独立信息源
```
