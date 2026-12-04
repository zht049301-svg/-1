# Changelog

## 1.0.0 — 2026-12-04

### Added

- `validation.hansen_spa_exact`：Hansen (2005) SPA 检验
  - studentized statistic，stationary bootstrap
  - lower / consistent / upper 三种 recentering
  - consistent 使用 `log log T` 阈值筛选被 recenter 的策略
  - bootstrap 内重新估计长期方差
  - Politis-White 自动块长（中位数聚合，防单序列异常）
- `run_spa_calibration`：IID 零均值拒真率校准与 Markdown/JSON 报告
- `latency` + `run_latency_probe`：公共端点 RTT / 时钟偏移探针（无 Key）
- `paper_runtime`：策略无关离线 Paper
  - SQLite 账本（sessions/decisions/fills/equity）
  - 单笔/持仓名义限制、日亏熔断、kill switch
  - 断点恢复（静默重放订单簿）
  - fills → cash/position/equity 对账
- `run_paper_session`：回放本地采集数据运行 Paper 会话
- `docs/PAPER_RUNTIME.md`、`reports/spa_calibration.md`、`reports/latency_probe.md`

### Changed

- 包版本 `0.1.0` → `1.0.0`
- IMPLEMENTATION_STATUS：P5 统计由 `PARTIAL` 升为 `PASS`；新增 P15
- RTM：R-021 关闭为 `IMPLEMENTED_TESTED`；新增 R-039/R-040
- 泄漏审计新增“闭合协议”，第 6 项保持 `OPEN`，不虚报关闭

### Fixed

- Politis-White 块长量纲错误（G 使用自协方差而非归一化 ACF）
- stationary bootstrap 索引生成由 Python 逐块循环改为向量化

### Unchanged

- 策略候选 0，`NO-GO`
- 无 Key、无账户、无 Testnet、无真实订单、无付费数据
- R-028（真实 L3/容量）与 R-030（交易所内部/订单确认延迟）仍部分未闭合
