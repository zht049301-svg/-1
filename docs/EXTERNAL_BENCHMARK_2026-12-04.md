# External Benchmark — 2026-12-04

本轮实现前的外部对标。只使用公开设计思想，不复制受限代码。

| 问题 | 别人怎么做 | 可借 | 不可借 / 失败模式 | 证据等级 |
|---|---|---|---|---|
| Binance UM diff book 如何同步 | 官方规定 `<symbol>@depth@100ms` 等增量流；REST snapshot 的 `lastUpdateId` 与 `U/u/pu` 对齐；缺口必须重新取 snapshot | 先缓存 WS diff，再取 REST snapshot；`pu == previous u`；缺口进入 INVALID 并重同步 | 不能把“收到一条盘口更新”当作完整订单簿；不能忽略 `pu` | 官方 |
| Binance RPI 是否可见 | 2026 官方文档提供 `@rpiDepth@500ms`，REST `/fapi/v1/rpiDepth`；RPI 包含在流中，普通 depth 不含 RPI | RPI 与普通盘口分离、独立 snapshot、独立有效性；可计算 `rpi_diff` | 不能把 RPI 直接混入普通 OBI/OFI；交叉价格档位不可见；只有 500ms | 官方 |
| 序列缺口如何处理 | Coinbase Prime 等交易场所公开要求跟踪序列号，发现缺口立即断开并重新取 snapshot | 明确 INVALID/RESYNC 状态、缺口计数、受控故障注入 | 缺口后继续用旧盘口生成信号 | 官方（跨场所对照） |
| 撮合延迟/队列如何建模 | 公开 LOB 模拟研究强调 queue position、latency race、部分成交和自身冲击；只有可见 L2 时无法恢复真实队列 | 固定/情景延迟、逐档吃单、queue-ahead、部分成交、压力矩阵 | 不能声称回放等于真实延迟；不能把 touch 当 maker 全成交；不能用 E3 作为通过依据 | 学术 / 工程 |
| 数据质量如何证明 | 交易场所与工程实践把 sequence、duplicate、crossed book、skew、manifest/hash 作为独立检查 | A–F 分门、UNKNOWN 不升级为 PASS、受控故障注入与真实采集分开 | 只看“总行数”或“程序没报错”就宣称数据合格 | 工程 |
| 多重检验如何报告 | White Reality Check 用 bootstrap 最大统计量；Hansen SPA 对弱策略再中心化；DSR 用试验次数/Sharpe 方差/偏度/峰度惩罚 | 保留族的最大统计量、再中心化、明确 `exact_hansen_2005=False` | 不能把 SPA-style 或近似 DSR 冒充正式 Hansen/DSR | 学术 |
| 强平级联如何研究 | Binance 提供 `!forceOrder@arr` 公共快照流；每个 symbol 1s 内最多一条；研究文献强调 cascade 非线性、流动性和事件异质性 | 独立采集、按 1s 簇聚合、只做观察和前向 Wrapper | 不能把快照当完整逐笔账本；不能把强平方向当反手信号 | 官方 / 学术 |

## Sources

- Binance USDⓈ-M Diff Book Depth: <https://developers.binance.info/docs/zh-CN/derivatives/usds-margined-futures/websocket-market-streams/Diff-Book-Depth-Streams>
- Binance USDⓈ-M RPI Diff Book Depth: <https://developers.binance.com/legacy-docs/derivatives/usds-margined-futures/websocket-market-streams/Diff-Book-Depth-Streams-RPI>
- Binance RPI REST depth: <https://developers.binance.com/legacy-docs/zh-CN/derivatives/usds-margined-futures/market-data/rest-api/Order-Book-RPI>
- Binance public WS catalog: <https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/ws-streams/public>
- Coinbase Prime market data sequence guidance: <https://docs.cdp.coinbase.com/prime/concepts/trading/market-data>
- “Bridging the Reality Gap in Limit Order Book Simulation” (2026): <https://ar5iv.labs.arxiv.org/html/2603.24137>
- White (2000), “A Reality Check for Data Snooping”: <https://doi.org/10.1111/1468-0262.00152>
- Hansen (2005), “A Test for Superior Predictive Ability”: <https://doi.org/10.1198/073500105000000063>
- Bailey & López de Prado, Deflated Sharpe Ratio: <https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf>
- Binance All Market Liquidation Order Streams: <https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/ws-streams/market>

## 结论

1. 原先标为 `BLOCKED` 的独立 RPI 数据流已被官方文档证实，可以进入实现；但不能因此跳过 RPI 独立性验证。
2. G0-D 的真实断线重连与受控故障注入必须分开写；当前报告只把后者作为实现证据。
3. P6/P7 的所有延迟、滑点、队列和维护保证金参数都标为 `ASSUMED`，不能包装成实测。
