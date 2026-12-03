# Zero-Edge Leverage Sweep

- initial equity: 100.00U
- trades/trial: 50
- gross mean: 0.0 bps (ASSUMED)
- sigma: 8.5035 bps
- round-trip cost: 20.0194 bps

| leverage | median terminal U | p05 U | ruin probability | median max DD |
|---:|---:|---:|---:|---:|
| 0x | 100.00 | 100.00 | 0.0% | 0.0% |
| 1x | 90.46 | 89.54 | 0.0% | 9.5% |
| 2x | 81.81 | 80.15 | 0.0% | 18.2% |
| 3x | 73.97 | 71.72 | 0.0% | 26.0% |
| 5x | 60.43 | 57.38 | 0.0% | 39.6% |
| 10x | 36.30 | 32.69 | 0.0% | 63.7% |
| 20x | 12.89 | 10.35 | 2.9% | 87.1% |

> Zero-edge model, not a market forecast or live trading permission.
> Any positive leverage on a negative-expectancy strategy magnifies expected loss.
