# RPI Dual-Book Capture Result

> 状态：`OBSERVATION_ONLY`
> 日期：2026-12-04
> 数据：同一次 60 秒公共采集，普通 `@depth@100ms` + RPI `@rpiDepth@500ms`

## 采集

```text
normal diff events: 585
RPI diff events: 119
raw lines: 704
normal state: LIVE_VALID
RPI state: LIVE_VALID
normal lastUpdateId: 12325785298009
RPI lastUpdateId: 12325785278144
```

两本盘口分开重建，不把 RPI 混入普通 OBI/OFI。

## 对齐观察

```text
样本：574
mid diff bps：median 0.0000，mean 0.0088，min -4.2384，max +8.000
普通 spread bps：median 0.0192，max 0.5569
RPI spread bps：median 0.0192，max 0.0192
普通 top5 depth USD：median 307,303
RPI top5 depth USD：median 310,647
普通 OBI：median 0.0728
RPI OBI：median 0.0262
```

## 300 秒扩展

```text
normal diff events: 2938
RPI diff events: 597
raw lines: 3535
aligned samples: 2928
RPI age: median 250ms, mean 249.78ms
mid diff bps: median 0.0000, mean -0.0210, min -6.2298, max +8.5105
normal spread median: 0.01919 bps
RPI spread median: 0.01919 bps
normal top5 depth median: 268,921U
RPI top5 depth median: 268,212U
```

证据：`data/capture_dual_book_300s/`、`reports/rpi_compare_300s.json`

## 预测 IC（探索阶段）

以未来普通盘口 mid 收益为标签，使用 9 个 family-wise tests：

| horizon | mid_diff IC | rpi_obi IC | max abs IC | 阈值 | 状态 |
|---:|---:|---:|---:|---:|---|
| 1s | -0.0680 | +0.0377 | 0.0680 | 0.0513 | EXPLORATORY_SIGNAL |
| 5s | -0.0920 | +0.0362 | 0.0920 | 0.0517 | EXPLORATORY_SIGNAL |
| 30s | -0.0421 | -0.0638 | 0.0638 | 0.0540 | EXPLORATORY_SIGNAL |

这不是策略通过：标签重叠、只有 300 秒、没有计入 20bps 成本和成交延迟。
必须用第二段独立 300 秒确认；若方向翻转或无法覆盖成本，直接关闭。

## 第二段独立 300 秒确认

第二段采集：

```text
普通 2,938 / RPI 597 events
对齐样本：2,924
两边均 LIVE_VALID
```

两段 IC 对比：

| horizon | feature | first IC | second IC | 结果 |
|---:|---|---:|---:|---|
| 1s | mid_diff | -0.0680 | -0.0111 | 未过阈值 |
| 5s | mid_diff | -0.0920 | +0.0302 | 符号翻转 |
| 30s | mid_diff | -0.0421 | +0.0372 | 符号翻转 |
| 30s | rpi_obi | -0.0638 | -0.0312 | 未过阈值 |

最终：

```text
NOT_CONFIRMED
RPI 方向关闭
不进入策略或 Maker 实现
```

证据：`reports/rpi_compare_300s_b.json`、`reports/rpi_oos_300s.json`

## 解释

```text
60/300 秒样本内 RPI 没有稳定改变顶层 mid；spread 仅小幅不同
偶发 mid 差必须结合 RPI 500ms 更新延迟（中位 age 250ms）和普通 100ms 更新解释
不能把 RPI 当成独立 Alpha
不能把两侧盘口直接混算 OBI/OFI
```

后续需要多小时同步采集，并在同一时间戳、同一事件年龄约束下比较。

证据：`data/capture_dual_book/`、`reports/rpi_compare_60s.json`
