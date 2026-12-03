# Cost precheck

- symbol: BTCUSDT
- days: 30
- bars: 43200
- sigma 1m: 8.5035 bps
- spread: 0.0194 bps
- fee/slippage: 5.0/5.0 bps per side

| window | sigma bps | cost bps | coverage | verdict |
|---:|---:|---:|---:|---|
| 5s | 2.4547 | 20.0194 | 0.1226 | FAIL |
| 10s | 3.4715 | 20.0194 | 0.1734 | FAIL |
| 30s | 6.0129 | 20.0194 | 0.3004 | FAIL |
| 60s | 8.5035 | 20.0194 | 0.4248 | FAIL |

Estimates use 1m sigma scaled by sqrt(t); INFERRED, not tick truth.
