# BAQ-HFT-LAB

独立于 BAQ 的秒级 Binance USDⓈ-M 研究实验室。

## 边界

- 只读公共行情
- 无账户、无 Key、无 Testnet、无订单
- 50 USDT 模拟资金基准
- 默认无下单模块

## 当前阶段

P0：仓库隔离、事件模型、订单簿状态机、特征原语、测试基线。

## 运行

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File .\run_ci.ps1
```
