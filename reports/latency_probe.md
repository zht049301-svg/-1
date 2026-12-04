# 公共端点延迟实测（未取得样本）

> 生成时间：2026-12-04T08:27:55（本地时钟）
> 端点：`https://fapi.binance.com/fapi/v1/time`
> 状态：`HTTP_418`
> 详情：I'm a teapot（场馆侧拒绝，未重试）

## 结论

- 本机出口未能从该公共端点取得时间戳样本，因此没有 RTT 数据可报告。
- 不重试轰炸、不伪造数值；R-030 保持部分未闭合。
- 换网络/换时段后可重新运行 `python -m baq_hft.run_latency_probe`。
