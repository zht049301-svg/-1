# XSREV-7D-V1 Pre-registration

> 状态：`PRE_REGISTERED_FIXED_PARAMETERS`
> 日期：2026-12-04
> 边界：公共日线、无账户、无订单、无付费数据。

## 单一假设

```text
固定 6 个 USDⓈ-M 永续在过去 7 日出现横截面过度反应；
做多过去 7 日最弱 1 个、做空最强 1 个，下一周出现反转。
```

## 冻结参数

```text
universe: BTCUSDT, ETHUSDT, BNBUSDT, SOLUSDT, XRPUSDT, DOGEUSDT
lookback: 7 daily bars
rebalance: every 7 days
entry: next daily open
exit: 7 days later at daily open
legs: long worst / short best, 50U each
capital: 100U
fee: 5bps per side
leverage: 1x for the test; no 10x
```

不增加替代宇宙、不改变 lookback、不按结果选币。

## 切分

```text
train: 2021-01-01 .. 2023-12-31
validation: 2024-01-01 .. 2025-12-31
holdout: 2026-01-01 .. data end
```

## Kill criteria

```text
holdout 净收益 <= 0
PF < 1.2
最大回撤 > 5U
收益依赖单个币或单个周
训练/验证/留出期方向不一致
```

## 边界

固定宇宙存在幸存者偏差风险；本项目把它作为研究限制明示，不把结果上升为通用 Alpha。
