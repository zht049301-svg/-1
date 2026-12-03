# TSMOM-1D-V1 Pre-registration

> 状态：`PRE_REGISTERED_FIXED_PARAMETERS`
> 日期：2026-12-04
> 边界：公共 K 线、无账户、无订单、无付费数据。

## 单一假设

```text
BTC/ETH/SOL 的 20 日收盘动量方向，在次日开盘到再下一日开盘仍有延续性；
只做多，20 日动量为正才持仓，否则空仓。
```

## 固定参数

```text
lookback: 20 个日线
entry: 信号后下一根日线 open
exit: 再下一根日线 open
holding: 1 天
side: LONG only
capital: 100U
notional: 50U
fee: 5bps per side, 10bps round trip
leverage: 1x（不使用 10x）
```

不做参数搜索；20、50U、5bps 是固定规则，不因结果修改。

## 时间切分

```text
train: 2021-01-01 .. 2023-12-31
validation: 2024-01-01 .. 2025-12-31
holdout: 2026-01-01 .. 数据末尾
```

持有 1 天，训练/验证边界不共享同一条交易。

## Kill criteria

```text
样本外净收益 <= 0
PF < 1.2
最大回撤 > 5U（100U 资本）
收益集中在极少数交易
训练/验证/持有期方向不一致
```

## 结果标签

```text
PASS_RESEARCH 仅表示可进入下一轮预注册，
不等于 Live 或真实收益。
```
