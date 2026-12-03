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
```

## 运行

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File .\run_ci.ps1
```
