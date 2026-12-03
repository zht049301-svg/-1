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
