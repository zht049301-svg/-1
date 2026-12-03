# LIQ-CASCADE-V1 Two-Session Preliminary

> 状态：`INCOMPLETE / OBSERVATION_ONLY`
> 日期：2026-12-04
> 范围：session_1 + session_2，不含 session_3

## 质量

```text
session_1: raw 242, UM 240, CM skipped 2, PASS
session_2: raw 80,  UM 80,  CM skipped 0, PASS
```

## 非重叠窗口

按时间顺序选择、窗口间隔至少 15 分钟、名义额至少 20,000U：

```text
selected windows: 2
session_1: 23,820U BUY window, BTCUSDT
session_2: 25,367U BUY window, ETHUSDT
```

## 观察

```text
BUY post_1m gross mean: +21.97bps
BUY post_1m after 20bps: +1.97bps
BUY post_5m: negative (1 observation)
BUY post_15m: negative (1 observation)
```

## 裁决

```text
INCOMPLETE
不能升级
原因：
1. 只有 2 个非重叠窗口
2. 1m 税后仅约 +1.97bps
3. 5m/15m 方向不成立
4. session_3 尚未完成
```

证据：`reports/liq_multisession_1_2.json`
