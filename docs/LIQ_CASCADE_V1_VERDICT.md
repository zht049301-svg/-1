# LIQ-CASCADE-V1 Final Verdict

> 日期：2026-12-04
> 裁决：`NO-GO / INSUFFICIENT_EVENT_ALIGNMENT`
> 边界：公共数据；无账户、Key、Testnet、订单、付费支出。

## 已完成证据

```text
6 个独立 10 分钟会话
有效采集：60 分钟
UM 事件：954
质量门：6/6 PASS
CM：明确过滤
```

选择规则：

```text
1s 窗口 >= 20,000 USDT
窗口时间顺序
相邻窗口 >= 15 分钟
```

```text
selected non-overlapping windows: 5
```

## 事件对齐限制

Binance K 线接口返回 HTTP 418，3 个窗口的 1m/5m/15m 数据缺失。
不能把缺失数据补 0，也不能用其他市场/其他时段替代。

可完成的部分：

```text
1m net mean: -6.57bps
5m net mean: -16.00bps
15m net mean: -70.10bps（2 样本）
```

另有可用两段预览：

```text
BUY 1m net: +2.07bps
BUY 5m net: -44.50bps
SELL 1m net: -27.76bps
SELL 5m net: -61.04bps
```

## 裁决

```text
NO-GO
原因：
1. 扣 20bps 后主要 horizon 为负
2. 事件对齐覆盖不完整
3. 没有稳定的样本外正收益
4. 不能把探索性 1m 正号当 Edge
```

不保留策略候选，不接真实账户，不进入实盘。

证据：

- `data/liq_session_1` .. `data/liq_session_6`
- `reports/liq_multisession_1_6.json`
- `reports/liq_multisession_1_3.json`
- `docs/LIQ_MULTISESSION_6S_RATE_LIMIT.md`
