# TSMOM-1D-V1 Result

> 状态：`REJECTED`
> 日期：2026-12-04
> 规则：固定 20 日动量、只做多、次日开盘入场、持有 1 天、50U 名义、100U 资本、5bps/边。

## 固定规则

```text
lookback: 20 daily bars
entry: next daily open
exit: next-next daily open
side: LONG only
costs: 10bps round trip
```

未调参、未按结果更换 lookback、未使用杠杆。

## 时间切分

```text
train: 2021-01-01 .. 2023-12-31
validation: 2024-01-01 .. 2025-12-31
holdout: 2026-01-01 .. data end
```

## 结果

| 品种 | holdout 交易 | holdout 净额 | PF | holdout 最大回撤 |
|---|---:|---:|---:|---:|
| BTCUSDT | 153 | -1.3733U | 0.9741 | 13.1384U |
| ETHUSDT | 165 | -0.1169U | 0.9986 | 13.4112U |
| SOLUSDT | 151 | -0.1450U | 0.9982 | 20.6987U |

全样本中 SOL 看起来有利润，但这是训练段贡献；holdout 已经转负，不能算策略 PASS。

## 裁决

```text
REJECTED
原因：
1. holdout 净收益 <= 0
2. PF < 1.2
3. 最大回撤 > 5U
4. 不同品种方向不一致
```

不通过参数搜索、加杠杆或改用全样本指标救活。

证据：`reports/tsmom_1d_v1.json`
