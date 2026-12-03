# OI/Taker Flow 29d Result

> 状态：`NO_SIGNAL / OBSERVATION_ONLY`
> 日期：2026-12-04
> 数据：Binance 公共 5m OI、5m taker ratio、1h perp K 线
> 窗口：请求 30 天，接口实际可用 29 天

## 方法

```text
OI 过去 1h 变化
taker buy/sell ratio 最近值
未来 1h / 4h close-to-close bps
Spearman IC
12 次 family-wise tests
alpha 0.05
```

## 结果

| 品种 | samples | max abs IC | family-wise threshold | 状态 |
|---|---:|---:|---:|---|
| BTCUSDT | 565 | 0.1069 | 0.1205 | NO_SIGNAL |
| ETHUSDT | 565 | 0.0731 | 0.1205 | NO_SIGNAL |
| SOLUSDT | 565 | 0.0705 | 0.1205 | NO_SIGNAL |

## 裁决

```text
29 天样本内所有 OI/taker IC 低于多重检验噪声线
不能据此做 OI 过滤器或交易策略
样本重叠、时段短、未覆盖 2021-2026 全周期
```

证据：`reports/oi_flow_29d.json`

不能用更长样本自动宣布有效；下一轮必须重新预注册并使用独立时段。
