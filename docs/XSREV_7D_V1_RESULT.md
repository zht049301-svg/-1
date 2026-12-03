# XSREV-7D-V1 Result

> 状态：`REJECTED / RUINED`
> 日期：2026-12-04
> 固定宇宙：BTC、ETH、BNB、SOL、XRP、DOGE
> 规则：7 日反转、每周再平衡、多最弱/空最强、50U/腿、5bps/边、100U 资本。

## 结果

| 期段 | 交易数 | 净额 | PF | 最大回撤 |
|---|---:|---:|---:|---:|
| train | 3（触发破产） | -100.00U | 0.0000 | 100.00U |
| validation | 104 | +28.28U | 1.1547 | 54.29U |
| holdout | 47 | -5.94U | 0.9062 | 32.03U |

按 100U 资本和权益下限 0 处理：

```text
full-period result: ruin
holdout: negative
PF: < 1.2
最大回撤: > 5U
```

## 裁决

```text
REJECTED
不调 universe、不调 7 天、不调多空腿数、不加杠杆救活。
```

固定宇宙本身还有幸存者偏差，不能把 validation 的正区间当 Alpha。

证据：`reports/xsrev_7d_v1.json`
