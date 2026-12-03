# LIQ-CASCADE-V1 Six-Session Partial

> 状态：`PARTIAL_RATE_LIMITED / NO_CANDIDATE`
> 日期：2026-12-04

## 采集完成

```text
6 sessions × 600s = 60 分钟
all session quality: PASS
```

## 非重叠窗口

```text
selected windows: 5
selected sessions: 1, 2, 3, 4, 6
```

## 未完成部分

K 线请求触发 Binance HTTP 418，导致部分窗口的 1m 数据未取到：

```text
errors: 3
completed event returns: 2
```

这不能用于策略裁决，也没有把缺失窗口补成零或伪造收益。

当前已有结果仅为 `OBSERVATION_ONLY`，状态 `PARTIAL_RATE_LIMITED`。
