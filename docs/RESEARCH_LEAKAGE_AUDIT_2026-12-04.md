# Research Leakage Audit — 2026-12-04

依据设计基线第 15 项：关键泄漏必须使实验 `INVALID`，不能静默修正历史。

| # | 检查项 | 状态 | 证据 / 说明 |
|---:|---|---|---|
| 1 | 特征是否用未来信息 | COVERED | `test_future_truncation_does_not_change_prefix_features`；特征只用当前及回看窗口 |
| 2 | 标签是否与训练重叠 | COVERED_BY_PROTOCOL | `purged_walk_forward` 有 purge/embargo；正式实验需按最大标签窗口配置 |
| 3 | 标准化是否泄漏测试集 | COVERED | `TrainOnlyScaler` 只在训练集 fit；`test_scaler_is_fit_on_train_only` |
| 4 | 测试集是否被反复调参 | PARTIAL | 注册表保留尝试；但本项目只有 4 个成本窗口，不足以替代完整研究账本 |
| 5 | 失败实验是否保留 | COVERED | `ExperimentRegistry` append-only，失败结果不被删除 |
| 6 | 时段选择偏差 | OPEN | 5s capture 只能做质量冒烟，不能作为跨时段策略证据 |
| 7 | 事后规则 | PARTIAL | Taker 结论为预先成本预检方向；Maker 仅预注册未运行 |
| 8 | 未来盘口 | COVERED | 回放按事件顺序；`OrderBook` 只应用当前 diff |
| 9 | 跨连接因果错误 | COVERED | `/public` 与 `/market` 独立连接；普通/RPI 盘口独立 |
| 10 | 缺失数据错误处理 | COVERED | 非 LIVE_VALID 不进特征；G0 UNKNOWN/FAIL 不升级 |
| 11 | 未知深度当零 | PARTIAL | 可见深度之外按不可见处理；E3 队列位置仍未知 |
| 12 | 成交价格提前 | COVERED | `run_forward_paper` 只用 `T <= diff.E` 的成交 |
| 13 | 重复扣成本 | COVERED | 标签与执行模型显式分项；测试验证 fees 只扣一次 |
| 14 | 资金费错误 | COVERED | `funding_pnl_quote` 按 8h FundingEvent 结算；测试覆盖多空方向与边界 |
| 15 | 合约规则版本不匹配 | COVERED | `exchange_filters.json` 记录 live `BTCUSDT` 过滤器；策略仍需每次启动复核 |

## 结论

```text
COVERED: 10
COVERED_BY_PROTOCOL: 1
PARTIAL: 3
OPEN: 1
```

因第 6 项（跨时段选择偏差）仍未闭合，任何新正式实验必须在实验记录中写入
`leakage_status=INVALID/INCOMPLETE`，不得进入 PASS 名单。

## 闭合协议（2026-12-04 补充，不改变现有状态）

本轮新增 exact SPA 与 Paper 运行时，但没有新增跨时段样本，因此第 6 项
**保持 OPEN**，第 4/7/11 项**保持 PARTIAL**。为避免“文档改写冒充关闭”，
下面写清每项的关闭条件与证据形式。

### 第 6 项：跨时段选择偏差 → OPEN

关闭条件（全部满足）：

```text
1. >= 20 个独立采集时段，覆盖 >= 5 个 UTC 日、>= 3 个波动率分层；
2. 每个时段独立快照 + 连续 diff，质量门 PASS，且不因结果好坏挑选时段；
3. 时段清单在查看策略结果前预注册并写入 experiments.jsonl；
4. 报告同时给出全时段合并与逐时段结果，不允许只报最好时段；
5. 结论对时段删除（leave-one-session-out）稳健。
```

现有证据：60s 主采集、5s 冒烟、RPI 两段 300s、强平 6×600s。数量与分层
均不满足，故不升级。

### 第 4 项：测试集反复调参 → PARTIAL

关闭条件：每个候选记录完整尝试序列（含失败参数），并报告 PBO/DSR 或
等价选择偏差惩罚；仅“注册表存在”不足以关闭。

### 第 7 项：事后规则 → PARTIAL

关闭条件：规则在查看对应样本前写入预注册文件并锁定 SHA-256；
Maker E3 目前只有预注册、未运行，因此不能事后补裁决。

### 第 11 项：未知深度当零 → PARTIAL

关闭条件：取得 L3/MBO 或可校准的队列位置数据，验证“可见深度之外不可见”
假设对成交概率的影响；Paper 运行时只按可见档位撮合，不改变该限制。

### 本轮可复核的新增证据

```text
src/baq_hft/validation.py::hansen_spa_exact
src/baq_hft/paper_runtime.py
reports/spa_calibration.md
docs/PAPER_RUNTIME.md
```

这些是工具与校准证据，不是策略证据，也不改变泄漏状态计数。
