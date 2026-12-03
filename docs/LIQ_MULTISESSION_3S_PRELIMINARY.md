# LIQ-CASCADE-V1 Three-Session Preliminary

> 状态：`INSUFFICIENT_CAPTURE_DURATION / NO_CANDIDATE`
> 日期：2026-12-04
> 有效采集：30 分钟（3 个 10 分钟时段）

## 质量

```text
session_1: raw 242, UM 240, CM 2, PASS
session_2: raw 80,  UM 80,  CM 0, PASS
session_3: raw 136, UM 135, CM 1, PASS
```

## 非重叠窗口

规则：时间顺序、窗口间隔至少 15 分钟、1s 窗口名义额至少 20,000U。

```text
selected windows: 3
events: 3 symbol-window observations
```

## 成本后结果

20bps 成本已单列，结果：

| horizon | gross mean bps | net mean bps |
|---|---:|---:|
| 1m | +13.43 | -6.57 |
| 5m | +4.00 | -16.00 |
| 15m | -50.10（2 个样本） | -70.10 |

## 裁决

```text
NO_CANDIDATE
1m/5m 在 20bps 后为负
15m 为负
3 个事件不足以做稳定性裁决
有效采集仅 30 分钟，未达到 60 分钟目标
```

仍需补足 30 分钟有效采集；不得降低阈值或缩短间隔。

证据：`reports/liq_multisession_1_3.json`
