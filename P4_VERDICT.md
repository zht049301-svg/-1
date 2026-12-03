# P4.5 第一轮策略裁决

> 日期：2026-12-04
> 依据：P3.5 成本预检 + H01/H02 实现

## 1. 成本预检结果

```text
BTCUSDT 30 天 / 43,200 根 1m
5s  CostCoverage 0.123 FAIL
10s CostCoverage 0.173 FAIL
30s CostCoverage 0.300 FAIL
60s CostCoverage 0.425 FAIL
```

## 2. 特征状态

```text
H01 OFI 原语        已实现（单档/多档可用）
H02 TBI_q/TBI_nq    已实现
标签（forward/long/short）已实现
实验注册表          已实现
```

但尚未积累足够的 1–10s 成交/盘口样本做正式 IC。

## 3. 裁决

```text
V1 Taker 5s/10s/30s/60s：NO-GO
原因：20bps 往返成本 > 典型波动
```

```text
不进入 Taker-Taker 模拟；
不进入前瞻 Paper；
保留特征与采集能力，供未来 Maker/更长 horizon 研究。
```

## 4. 例外

```text
Maker 成交或更长 horizon 需要新的预注册；
不能用降低门槛或加杠杆让 Taker 线通过。
```

## 5. 后续补充（不改变裁决）

```text
P6 Taker 模拟器已实现，用于证明逐档成本/延迟/部分成交下的不可行性，
不是为了把 Taker NO-GO 包装成可交易。

P8 已跑 5s 本地前向控制组：33 个特征决策、0 交易。
LONG_RESEARCH/SHORT_RESEARCH 只是研究标签，不是订单。

60s 复验：570 个特征决策、0 交易；延迟感知 E1 报价选择
50/100/250/500ms 的净收益全部为负（约 -13.9 到 -20.6bps）。

60s E3 Maker 队列探测：364 个完成往返，净 +20.54U，
但同一路径的买入持有基准约 +173.1bps；这是上涨路径与重叠入场，
状态仍是 INSUFFICIENT_EVIDENCE，不构成 Maker PASS。
```
