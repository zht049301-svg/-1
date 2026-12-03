# Cost precheck

- symbol: BTCUSDT
- days: 30
- bars: 43200
- sigma 1m: 8.5035 bps
- spread: 0.0194 bps
- fee/slippage: 4.0/5.0 bps per side

| window | sigma bps | cost bps | coverage | verdict |
|---:|---:|---:|---:|---|
| 5s | 2.4547 | 18.0194 | 0.1362 | FAIL |
| 10s | 3.4715 | 18.0194 | 0.1927 | FAIL |
| 30s | 6.0129 | 18.0194 | 0.3337 | FAIL |
| 60s | 8.5035 | 18.0194 | 0.4719 | FAIL |

Estimates use 1m sigma scaled by sqrt(t); INFERRED, not tick truth.
