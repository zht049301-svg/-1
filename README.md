# BAQ-HFT-LAB

独立于 BAQ 的秒级 Binance USDⓈ-M 研究实验室。

## 边界

- 只读公共行情
- 无账户、无 Key、无 Testnet、无订单
- 50 USDT 模拟资金基准
- 默认无下单模块

## 当前阶段

```text
P0 仓库隔离、事件模型、订单簿状态机、特征原语
P1 双 WebSocket 公共采集
P2 REST snapshot + Diff Depth 同步、DataValidity、缺口重同步
P3 Parquet 事件存储、确定性回放、实时捕获验收
P3.5 成本预检（5/10/30/60s taker 全部 FAIL）
P4 H01/H02、标签、实验注册表
P4.5 第一轮裁决：Taker 5–60s NO-GO
P5 IC / Purged Walk-Forward / Block Bootstrap
P6 Taker-Taker 模拟
P7 滑点压力测试
P8 No-trade Paper 控制（Taker NO-GO 下 0 笔）
P4–P8 扩展：H01–H09、Reality Check/近似 DSR、逐档撮合、RPI 独立盘口
当前测试：70 passed；G0/RPI/性能/Paper/Maker/Parity/Recovery/Funding 均有报告。
```

## 运行

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File .\run_ci.ps1
```

## 证据入口

```text
reports/g0_capture.md           G0 数据质量门
reports/g0_rpi.md               RPI 官方流 G0
reports/performance.md          本地性能
reports/stress_g0.json          E2 压力情景（ASSUMED）
reports/execution_sim_60s.json  t+latency E1 执行时间线
reports/maker_study_60s.json    E3 Maker 队列探测（INSUFFICIENT_EVIDENCE）
reports/parity_60s_event.json   在线/离线事件顺序 parity
reports/parity_60s_arrival.json 在线/离线到达顺序 parity
reports/event_store_recovery.json 事件存储崩溃恢复检查
reports/forward_paper.json      P8 前向 Paper（0 交易）
docs/IMPLEMENTATION_STATUS.md   当前实现与未证明项
```

安全边界：无真实账户、无 Key、无 Testnet、无订单；所有策略结论必须由
预注册实验和样本外证据决定。
